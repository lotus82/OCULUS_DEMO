"""
Окно набора сырых данных для датасета.
"""
import os
import subprocess
import re
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from PIL import ImageFont, Image, ImageDraw, ImageTk
import cv2
import numpy as np
import threading
import time
import datetime
import math
import json

from mpl_tools.place_ax import anchor_axes
from interface.tk.ui_scaling import ScalingManager
from sympy import expand
from interface.tk.dataset_viewer_window import DatasetViewerWindow


class DatasetCollectorWindow:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return DatasetCollectorWindow.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.root = kwargs['master']
        self.theme = kwargs['theme']
        self.images = kwargs['images']
        # Инициализация системы масштабирования
        ScalingManager.initialize(self.root)

        # Получаем функции масштабирования для удобства
        self.scale = ScalingManager.scale
        self.scale_font = ScalingManager.scale_font_size
        self.scale_factor_ui = ScalingManager.get_scale_factor()

        # Переменные для камеры
        self.params = kwargs['params']
        self.commands = kwargs['commands']
        self.pixel = tk.PhotoImage(width=1, height=1)
        self.capabilities = {}
        self.video_label_text = ''
        self.camera_index = None
        self.is_camera_on = False
        self.is_recording = False
        self.recording_start_time = None
        self.video_writer = None
        self.recording_thread = None
        self.current_frame = None
        self.recording_paused = False
        self.recording_pause_start_time = None  # Время начала паузы
        self.total_pause_duration = 0.0  # Общая длительность всех пауз
        self.recording_fps = 30.0
        self.frame_delay = 1.0 / 30.0

        # Переменные для масштабирования и позиционирования
        self.scale_factor = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.is_dragging = False

        # Переменные для отображения изображения
        self.current_frame = None
        self.display_image = None
        self.photo_image = None

        # Режим отображения информации в info_text: "list" (список датасетов) или "details" (информация о датасете)
        self.info_mode = "list"
        
        # Переменные для обновления времени записи
        self.recording_timer_id = None

        self.create_widgets()

        # Загрузка параметров и режимов камеры
        self.load_camera_params()
        self.get_cameras()

    def create_widgets(self):
        # Масштабированные константы
        main_pad = self.scale(10)
        panel_width = self.scale(270)
        title_font_size = self.scale_font(20)
        label_font_size = self.scale_font(12)

        # Главный фрейм
        main_frame = tk.Frame(self.root, bg=self.theme.window_bg)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=main_pad, pady=main_pad)

        # Заголовок
        #title_frame = tk.Frame(main_frame, bg=self.theme.window_bg)
        #title_frame.pack(fill=tk.X, pady=(0, 0))
        #title_label = tk.Label(title_frame, text="📼 НАБОР СЫРЫХ ДАННЫХ ДЛЯ ДАТАСЕТА", font=('Arial', title_font_size, 'bold'),
        #                       fg=self.theme.header, bg=self.theme.window_bg)
        #title_label.pack()

        # Основной контент
        self.content_frame = tk.Frame(main_frame, bg=self.theme.window_bg)
        self.content_frame.pack(fill=tk.BOTH, expand=True)
        self.content_frame.option_add("*TCombobox*Listbox*Font", tk.font.Font(family="Arial", size=12))

        self.content_frame.option_add("*TCombobox*Listbox.background", self.theme.header)
        self.content_frame.option_add("*TCombobox*Listbox.selectBackground", self.theme.active)

        self.content_frame.option_add("*TCombobox*Listbox.foreground", self.theme.header_text)
        self.content_frame.option_add("*TCombobox*Listbox.selectForeground", self.theme.header_text)

        # self.content_frame.option_add("*TCombobox*Listbox.padding", (5, 3, 5, 3))

        style = ttk.Style()
        style.theme_use('clam')

        # Настройка стиля для основного виджета Combobox
        style.configure('Custom.TCombobox',
                        # background="#FFFF00",  # Цвет квадратика по умолчанию
                        foreground=self.theme.header_text,  # Цвет текста
                        fieldbackground=self.theme.active,  # Цвет фона области текста
                        selectbackground=self.theme.active,  # Цвет фона выделенного текста
                        selectforeground=self.theme.header_text,  # Цвет выделенного текста
                        arrowsize=self.scale(20),
                        # arrowcolor=self.theme.header_text,
                        borderwidth=1,
                        relief='flat',
                        padding=(self.scale(5), self.scale(3), self.scale(3), self.scale(3))  # Отступы внутри поля
                        )

        # Настройка стрелки (кнопки раскрытия)
        style.map('Custom.TCombobox',
                  background=[('active', self.theme.active), ('readonly', self.theme.main)],
                  # цвет квадратика [(при наведении мышки), (по умолчанию)]
                  fieldbackground=[('readonly', self.theme.active)],  # цвет полоски с текстом
                  foreground=[('disabled', self.theme.header_text)],  # цвет текста в полоске
                  arrowcolor=[('pressed', self.theme.header_text), ('active', self.theme.header_text),
                              ('!disabled', self.theme.header)],
                  )

        ################################################################################################################
        # Левая панель - настройки
        ################################################################################################################
        self.left_panel = tk.Frame(self.content_frame, bg=self.theme.window_bg, width=panel_width)
        self.left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, self.scale(10)), pady=(0, 0))
        self.left_panel.pack_propagate(False)

        # Управление параметрами камеры
        self.params_frame = tk.LabelFrame(self.left_panel, text="🎛 Параметры камеры", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        self.params_frame.pack(fill=tk.BOTH, expand=True, padx=(0, 0), pady=(self.scale(10), self.scale(10)))

        self.__create_params_controls()

        # Кнопка загрузки параметров по умолчанию
        default_btn = tk.Button(self.params_frame, image=self.pixel, text="🔄 По умолчанию", bg='#FF9800', fg='white', width=self.scale(240), height=self.scale(32), font=('Arial', self.scale(16), 'bold'), relief=tk.RAISED, bd=2, cursor='hand2', compound='c')
        default_btn.place(x=self.scale(10), y=self.scale(860))

        ################################################################################################################
        # Правая панель
        ################################################################################################################
        second_frame = tk.Frame(self.content_frame, bg=self.theme.window_bg)
        second_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, anchor='n', padx=(0, 0), pady=(self.scale(10), self.scale(10)))

        # =========================== видео панель =====================================================================
        middle_panel = tk.Frame(second_frame, bg=self.theme.window_bg)
        middle_panel.pack(side=tk.TOP, fill=tk.NONE, expand=False, anchor='n', padx=(0, 0), pady=(0, 0))

        # ----------------------------панель правого глаза (располагается слева)----------------------------------------
        self.M_FRAME_1 = tk.LabelFrame(middle_panel, text=' ПРАВЫЙ ГЛАЗ (OD) 👁 ', labelanchor=tk.NE, font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg, bd=3)
        self.M_FRAME_1.pack(side="left", fill="both", expand=False, padx=(0,0), pady=(0, 0), ipady=0)
        self.FRAME_VIDEO_R = tk.Frame(self.M_FRAME_1, width=self.scale(800), height=self.scale(600), bg=self.theme.window_bg)
        self.FRAME_VIDEO_R.pack(anchor='n', side='top', fill='none', expand=False, padx=(0, 0), pady=(self.scale(10), 0), ipady=0)
        self.FRAME_VIDEO_R.pack_propagate(False)
        self.PANEL_R = tk.Label(self.FRAME_VIDEO_R, font=('Arial', self.scale(250)), fg=self.theme.main, bg=self.theme.header, relief=tk.FLAT)
        self.PANEL_R.pack(anchor='n', side='top', fill='both', expand=True, padx=(0, 0), pady=(0, 0), ipady=0)
        # Привязка событий мыши для перетаскивания изображения
        self.PANEL_R.bind("<Button-1>", lambda event, arg='left': self.start_drag(event))
        self.PANEL_R.bind("<B1-Motion>", lambda event, arg='left': self.drag(event))
        self.PANEL_R.bind("<ButtonRelease-1>", lambda event, arg='left': self.stop_drag(event))
        # Привязка колесика мыши для масштабирования (Windows и Linux)
        self.PANEL_R.bind("<MouseWheel>", lambda event, arg='left': self.on_mousewheel(event))
        # Linux: Button-4 (вверх) и Button-5 (вниз)
        self.PANEL_R.bind("<Button-4>", lambda event, arg='left': self.on_mousewheel_linux_up(event))
        self.PANEL_R.bind("<Button-5>", lambda event, arg='left': self.on_mousewheel_linux_down(event))
        self.current_focus_right = 512
        self.FOCUS_FRAME_R = tk.Frame(self.M_FRAME_1, bg=self.theme.window_bg)
        self.FOCUS_FRAME_R.pack(side='top', fill='both', expand=False, pady=(0, 0))
        # Создаем фрейм для отображения значения над ползунком
        self.FOCUS_VALUE_FRAME_R = tk.Frame(self.FOCUS_FRAME_R, bg=self.theme.window_bg)
        self.FOCUS_VALUE_FRAME_R.pack(side='top', fill='both', expand=False, pady=(0, 0))
        # Создаем лейбл для отображения текущего значения
        self.FOCUS_LABEL_R = tk.Label(self.FOCUS_VALUE_FRAME_R, text=str(self.current_focus_right), bg=self.theme.window_bg, fg=self.theme.header, font=('Arial', self.scale(14), 'bold'))
        self.FOCUS_LABEL_R.pack(anchor='s', side='top', fill='x', expand=False, padx=(0, 0), pady=(0, 0), ipady=0)
        self.FRAME_FOCUS_R = tk.Frame(self.FOCUS_FRAME_R, bg=self.theme.window_bg)
        self.FRAME_FOCUS_R.pack(anchor='n', side='top', fill='x', expand=False, padx=(0, 0), pady=(0, 0), ipady=0)
        self.BTN_FOCUS_MINUS_R = tk.Button(self.FRAME_FOCUS_R, bg=self.theme.header, border=0, font=('Arial', self.scale(14), 'bold'), fg=self.theme.header_text, text="➖", image=self.pixel, height=self.scale(12), width=self.scale(12), compound="c", command=lambda eye="right": self.commands['__decrease_focus_click'](eye))
        self.BTN_FOCUS_MINUS_R.pack(anchor='sw', side='left', fill='x', expand=False, padx=(0, self.scale(10)), pady=(0, 0), ipady=0)
        self.SCALE_FOCUS_R = ttk.Scale(self.FRAME_FOCUS_R, orient='horizontal', from_=0.0, to=1023.0, value=512, command=lambda e, eye="right": self.commands['__on_focus_change'](eye, e))
        self.SCALE_FOCUS_R.pack(anchor='sw', side='left', fill='x', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.BTN_FOCUS_PLUS_R = tk.Button(self.FRAME_FOCUS_R, bg=self.theme.header, border=0, font=('Arial', self.scale(14), 'bold'), fg=self.theme.header_text, text="➕", image=self.pixel, height=self.scale(12), width=self.scale(12), compound="c", command=lambda eye="right": self.commands['__increase_focus_click'](eye))
        self.BTN_FOCUS_PLUS_R.pack(anchor='se', side='right', fill='x', expand=False, padx=(self.scale(10), 0), pady=(0, 0), ipady=0)


        # ----------------------------панель левого глаза (располагается справа)----------------------------------------
        self.M_FRAME_3 = tk.LabelFrame(middle_panel, text=' 👁 ЛЕВЫЙ ГЛАЗ (OS) ', font=('Arial',  self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg, relief=tk.GROOVE, bd=3)
        self.M_FRAME_3.pack(side="left", fill="both", expand=False, padx=(self.scale(5),0), pady=(0, 0), ipady=0)
        self.FRAME_VIDEO_L = tk.Frame(self.M_FRAME_3, width=self.scale(800), height=self.scale(600), bg=self.theme.window_bg, bd=0)
        self.FRAME_VIDEO_L.pack(anchor='n', side='top', fill='none', expand=False, padx=(0, 0), pady=(self.scale(10), 0), ipady=0)
        self.FRAME_VIDEO_L.pack_propagate(False)
        self.PANEL_L = tk.Label(self.FRAME_VIDEO_L, font=('Arial', self.scale(250)), fg=self.theme.main, bg=self.theme.header)
        self.PANEL_L.pack(anchor='n', side='top', fill='both', expand=True, padx=(0, 0), pady=(0, 0), ipady=0)
        # Привязка событий мыши для перетаскивания изображения
        self.PANEL_L.bind("<Button-1>", lambda event, arg='left': self.start_drag(event))
        self.PANEL_L.bind("<B1-Motion>", lambda event, arg='left': self.drag(event))
        self.PANEL_L.bind("<ButtonRelease-1>", lambda event, arg='left': self.stop_drag(event))
        # Привязка колесика мыши для масштабирования (Windows и Linux)
        self.PANEL_L.bind("<MouseWheel>", lambda event, arg='left': self.on_mousewheel(event))
        # Linux: Button-4 (вверх) и Button-5 (вниз)
        self.PANEL_L.bind("<Button-4>", lambda event, arg='left': self.on_mousewheel_linux_up(event))
        self.PANEL_L.bind("<Button-5>", lambda event, arg='left': self.on_mousewheel_linux_down(event))
        self.current_focus_left = 512
        self.FOCUS_FRAME_L = tk.Frame(self.M_FRAME_3, bg=self.theme.window_bg)
        self.FOCUS_FRAME_L.pack(side='top', fill='both', expand=False, pady=(0, 0))
        # Создаем фрейм для отображения значения над ползунком
        self.FOCUS_VALUE_FRAME_L = tk.Frame(self.FOCUS_FRAME_L, bg=self.theme.window_bg)
        self.FOCUS_VALUE_FRAME_L.pack(side='top', fill='x', expand=False, pady=(0, 0))
        # Создаем лейбл для отображения текущего значения
        self.FOCUS_LABEL_L = tk.Label(self.FOCUS_VALUE_FRAME_L, text=str(self.current_focus_left), bg=self.theme.window_bg, fg=self.theme.header, font=('Arial', self.scale(14), 'bold'))
        self.FOCUS_LABEL_L.pack(anchor='s', side='top', fill='x', expand=False, padx=(0, 0), pady=(0, 0), ipady=0)
        self.FRAME_FOCUS_L = tk.Frame(self.FOCUS_FRAME_L, bg=self.theme.window_bg)
        self.FRAME_FOCUS_L.pack(anchor='n', side='top', fill='x', expand=True, padx=(0, 0), pady=(0, 0), ipady=0)
        self.BTN_FOCUS_MINUS_L = tk.Button(self.FRAME_FOCUS_L, background=self.theme.header, border=0, font=('Arial', self.scale(14), 'bold'), foreground=self.theme.header_text, text="➖", image=self.pixel, height=self.scale(12), width=self.scale(12), compound="c", command=lambda eye="left": self.commands['__decrease_focus_click'](eye))
        self.BTN_FOCUS_MINUS_L.pack(anchor='sw', side='left', fill='x', expand=False, padx=(0, self.scale(10)), pady=(0, 0), ipady=0)
        self.SCALE_FOCUS_L = ttk.Scale(self.FRAME_FOCUS_L, orient='horizontal', from_=0.0, to=1023.0, value=512, command=lambda e, eye="left": self.commands['__on_focus_change'](eye, e))
        self.SCALE_FOCUS_L.pack(anchor='sw', side='left', fill='x', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.BTN_FOCUS_PLUS_L = tk.Button(self.FRAME_FOCUS_L, background=self.theme.header, border=0, font=('Arial', self.scale(14), 'bold'), foreground=self.theme.header_text, text="➕", image=self.pixel, height=self.scale(12), width=self.scale(12), compound="c", command=lambda eye="left": self.commands['__increase_focus_click'](eye))
        self.BTN_FOCUS_PLUS_L.pack(anchor='se', side='right', fill='x', expand=False, padx=(self.scale(10), 0), pady=(0, 0), ipady=0)
        # ==============================================================================================================


        # =========================== панель управления ================================================================
        right_panel = tk.Frame(second_frame, bg=self.theme.window_bg)
        right_panel.pack(side=tk.TOP, fill=tk.BOTH, expand=True, anchor='n', padx=(0, 0), pady=(self.scale(20), 0))
        #right_panel.pack_propagate(False)



        # Управление камерой
        control_frame = tk.LabelFrame(right_panel, labelanchor="n", text="⚙️ Управление", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        control_frame.pack(side=tk.LEFT, fill=tk.BOTH, anchor='n', padx=(0, self.scale(20)), pady=(0, 0))

        # Кнопки управления
        button_style = {
            'font': ('Arial', self.scale(16), 'bold'),
            'width': self.scale(20),
            'height': 1,
            'relief': tk.RAISED,
            'bd': 2,
            'cursor': 'hand2'
        }

        cam_panel = tk.Frame(control_frame, bg=self.theme.window_bg)
        cam_panel.pack(fill=tk.X, padx=(self.scale(10), self.scale(10)), pady=(self.scale(10), self.scale(10)))

        # Выпадающий список камер
        cam_list_label = tk.Label(cam_panel, text="Cam:", font=('Arial', self.scale(12)), fg=self.theme.header, bg=self.theme.window_bg)
        cam_list_label.grid(row=0, column=0, padx=(0, 2), sticky=tk.W)

        self.camera_combo = ttk.Combobox(cam_panel, state="readonly", width=self.scale(12), font=('Arial', self.scale(12), 'bold'), style='Custom.TCombobox')
        self.camera_combo.grid(row=0, column=1, pady=(0, 5))
        self.camera_combo.bind("<<ComboboxSelected>>", self.on_camera_selected)

        # Кнопка обновления списка камер
        # refresh_btn = tk.Button(cam_panel, text="🔄", fg=self.theme.header, bg=self.theme.window_bg, font=('Arial', 6, 'bold'), height=1)
        # refresh_btn.grid(row=0, column=2, padx=(self.scale(10), 0), sticky=tk.E)

        # Формат сжатия
        cam_format_label = tk.Label(cam_panel, text="Format:", fg=self.theme.header, bg=self.theme.window_bg, font=('Arial', self.scale(12)))
        cam_format_label.grid(row=1, column=0, padx=(0, 2), sticky=tk.W)

        self.format_combo = ttk.Combobox(cam_panel, state="readonly", width=self.scale(12), font=('Arial', self.scale(12), 'bold'), style='Custom.TCombobox')
        self.format_combo.grid(row=1, column=1, columnspan=2, padx=(0, 0), pady=(0, 5), sticky=tk.E)
        self.format_combo.bind("<<ComboboxSelected>>", self.on_format_selected)

        # Разрешение
        cam_size_label = tk.Label(cam_panel, text="Size:", fg=self.theme.header, bg=self.theme.window_bg, font=('Arial', self.scale(12)))
        cam_size_label.grid(row=2, column=0, padx=(0, 2), sticky=tk.W)

        self.resolution_combo = ttk.Combobox(cam_panel, state="readonly", width=self.scale(12), font=('Arial', self.scale(12), 'bold'), style='Custom.TCombobox')
        self.resolution_combo.grid(row=2, column=1, columnspan=2, padx=(0, 0), pady=(0, 5), sticky=tk.E)
        self.resolution_combo.bind("<<ComboboxSelected>>", self.on_resolution_selected)

        # FPS
        cam_fps_label = tk.Label(cam_panel, text="FPS:", fg=self.theme.header, bg=self.theme.window_bg, font=('Arial', self.scale(12)))
        cam_fps_label.grid(row=3, column=0, padx=(0, 2), sticky=tk.W)

        self.fps_combo = ttk.Combobox(cam_panel, state="readonly", width=self.scale(12), font=('Arial', self.scale(12), 'bold'), style='Custom.TCombobox')
        self.fps_combo.grid(row=3, column=1, columnspan=2, padx=(0, 0), pady=(0, 2), sticky=tk.E)
        self.fps_combo.bind("<<ComboboxSelected>>", self.on_fps_selected)

        # Кнопка включения/выключения камеры
        self.camera_btn = tk.Button(control_frame, image=self.pixel, text="📹 Включить", command=self.toggle_camera, bg=self.theme.info, fg=self.theme.header_text, activebackground='#45a049', font=('Arial', self.scale(16), 'bold'), width=self.scale(110), height=self.scale(32), relief=tk.RAISED, bd=2, cursor='hand2', compound='c')
        self.camera_btn.pack(pady=5, padx=10, fill=tk.X)

        # ==============================================================================================================

        # Информация о камере / датасетах
        info_frame = tk.LabelFrame(right_panel, labelanchor="n", text="ℹ️ Информация", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, anchor='n', padx=(0, self.scale(20)), pady=(0, 0))

        self.info_text = tk.Text(info_frame, height=9, width=46, fg=self.theme.window_bg, bg=self.theme.header, font=('Consolas', self.scale(12)), relief=tk.FLAT)
        self.info_text.pack(padx=self.scale(10), pady=self.scale(10))
        self.info_text.configure(state=tk.DISABLED)

        # Заполняем список датасетов и настраиваем обработчик ОДИНАРНОГО клика
        self.refresh_datasets_list()
        self.info_text.bind("<Button-1>", self.on_dataset_click)
        # Подсветка и курсор-рука при наведении на строки с именами датасетов
        self.info_text.tag_configure("dataset_hover", background=self.theme.active, foreground=self.theme.header_text)
        self.info_text.bind("<Motion>", self.on_dataset_mouse_move)
        self.info_text.bind("<Leave>", self.on_dataset_mouse_leave)

        # Кнопка открыть записи и фото
        self.explorer_btn = tk.Button(info_frame, image=self.pixel, text="📂 Открыть", bg='#FF9800', fg='#FFFFFF', activebackground='#F57C00', font=('Arial', self.scale(16), 'bold'), width=self.scale(210), height=self.scale(32), relief=tk.RAISED, bd=2, cursor='hand2', compound='c', command=self.on_explorer_click)
        self.explorer_btn.pack(pady=(self.scale(5), self.scale(10)), padx=self.scale(10), fill=tk.X)

        # ==============================================================================================================

        # Управление записью
        record_frame = tk.LabelFrame(right_panel, labelanchor="n", text="🎥 Запись/Снимки", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        record_frame.pack(side=tk.LEFT, fill=tk.BOTH, anchor='n', padx=(0, self.scale(20)), pady=(0, 0))

        # Кнопка съемки фото
        self.photo_btn = tk.Button(record_frame, image=self.pixel, text="📸", command=self.take_photo, bg='#2196F3', fg='#FFFFFF', activebackground='#1976D2', font=('Arial', self.scale(16), 'bold'), width=self.scale(210), height=self.scale(32), relief=tk.RAISED, bd=2, cursor='hand2', compound='c')
        self.photo_btn.pack(side=tk.TOP, pady=(self.scale(10), self.scale(5)), padx=self.scale(10), fill=tk.X)

        frame_rec_btns = tk.Frame(record_frame, bg=self.theme.window_bg)
        frame_rec_btns.pack(side=tk.TOP, fill=tk.X, expand=False)
        # Кнопка записи видео
        self.record_btn = tk.Button(frame_rec_btns, image=self.pixel, text="🔴", command=self.start_recording, bg=self.theme.danger, fg='#FFFFFF', activebackground='#d32f2f', font=('Arial', self.scale(16), 'bold'), width=self.scale(100), height=self.scale(32), relief=tk.RAISED, bd=2, cursor='hand2', compound='c')
        self.record_btn.pack(side=tk.LEFT, anchor=tk.N, pady=self.scale(5), padx=(self.scale(10), self.scale(10)), fill=tk.X)

        # Кнопка остановки записи
        self.stop_btn = tk.Button(frame_rec_btns, image=self.pixel, text="⏹", command=self.stop_recording, bg='#00FF00', fg='#FFFFFF', activebackground='#F57C00', font=('Arial', self.scale(16), 'bold'), width=self.scale(100), height=self.scale(32), relief=tk.RAISED, bd=2, cursor='hand2', compound='c')
        self.stop_btn.pack(side=tk.RIGHT, anchor=tk.N, pady=self.scale(5), padx=(self.scale(0), self.scale(10)), fill=tk.X)

        # Метка времени записи
        self.recording_time_label = tk.Label(record_frame, text="", fg=self.theme.header, bg=self.theme.window_bg, font=('Arial', self.scale(14), 'bold'))
        self.recording_time_label.pack(side=tk.TOP, pady=(self.scale(5), self.scale(10)), padx=(self.scale(0), self.scale(0)), fill=tk.X)

        # ==============================================================================================================

        # Освещение
        led_frame = tk.LabelFrame(right_panel, text="🔦 Освещение", labelanchor="n", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        led_frame.pack(side=tk.LEFT, fill=tk.BOTH, anchor='n', padx=(0, self.scale(0)), pady=(0, 0))

        self.B_FRAME_2 = tk.Frame(led_frame)
        self.B_FRAME_2.pack(side="left", fill="none", expand=False)

        self.B_FRAME_2_0 = tk.Frame(self.B_FRAME_2)
        self.B_FRAME_2_0.pack(side="left", fill="none", expand=False)
        self.B_FRAME_2_0.configure(background="#fff")

        self.B_FRAME_2_1 = tk.Frame(self.B_FRAME_2_0)
        self.B_FRAME_2_1.pack(side="left", fill="none", expand=False)
        self.B_FRAME_2_1.configure(background="#fff")

        # кнопка "БЕЛЫЙ" 🔆 💡 🔦 ☀ 🗲 🌟 ⭕ 💥 ✨
        self.BTN_WHITE = tk.Button(self.B_FRAME_2_1, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(18)), text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.BTN_WHITE.grid(row=0, column=0, padx=(10, 30), pady=5)
        self.BTN_WHITE.bind('<Button-1>', lambda e, color="white": self.commands['__led_cam_click'](e, color))
        self.BTN_WHITE.setvar('color', 'none')
        # кнопка "КРАСНЫЙ"
        self.BTN_RED = tk.Button(self.B_FRAME_2_1, bg=self.theme.window_bg, fg="#FF0000", font=('Arial', self.scale(18)), text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.BTN_RED.grid(row=1, column=0, padx=(10, 30), pady=5)
        self.BTN_RED.bind('<Button-1>', lambda e, color="red": self.commands['__led_cam_click'](e, color))
        self.BTN_RED.setvar('color', 'none')
        # кнопка "ЗЕЛЕНЫЙ"
        self.BTN_GREEN = tk.Button(self.B_FRAME_2_1, bg=self.theme.window_bg, fg="#00FF00", font=('Arial', self.scale(18)), text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.BTN_GREEN.grid(row=2, column=0, padx=(10, 30), pady=5)
        self.BTN_GREEN.bind('<Button-1>', lambda e, color="green": self.commands['__led_cam_click'](e, color))
        self.BTN_GREEN.setvar('color', 'none')
        # кнопка "СИНИЙ"
        self.BTN_BLUE = tk.Button(self.B_FRAME_2_1, bg=self.theme.window_bg, fg="#0000FF", font=('Arial', self.scale(18)), text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.BTN_BLUE.grid(row=3, column=0, padx=(10, 30), pady=5)
        self.BTN_BLUE.bind('<Button-1>', lambda e, color="blue": self.commands['__led_cam_click'](e, color))
        self.BTN_BLUE.setvar('color', 'none')

        self.B_FRAME_2_2 = tk.Frame(self.B_FRAME_2_0)
        self.B_FRAME_2_2.pack(side="left", fill="none", expand=False)
        self.B_FRAME_2_2.configure(background="#fff")

        # ----------------------------кнопки кольца---------------------------------------------------------------------
        self.btn_off = tk.Button(self.B_FRAME_2_2, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                                 text='', image=self.images['btn_img_off'], border=0, height=48, width=48, compound='c')
        self.btn_off.grid(row=2, column=2, padx=0, pady=0, sticky=tk.W + tk.E)
        self.btn_off.bind('<Button-1>', lambda e, angle="off": self.commands['__led_angle_click'](e, angle))
        self.btn_off.setvar('angle', 'none')
        self.btn_0 = tk.Button(self.B_FRAME_2_2, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                               text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.btn_0.grid(row=0, column=2, padx=0, pady=(0, 48), rowspan=2, sticky=tk.N + tk.S)
        self.btn_0.bind('<Button-1>', lambda e, angle="0": self.commands['__led_angle_click'](e, angle))
        self.btn_0.setvar('angle', 'none')
        self.btn_45 = tk.Button(self.B_FRAME_2_2, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                                text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.btn_45.grid(row=1, column=3, padx=(10, 0), pady=0, columnspan=2, sticky=tk.W)
        self.btn_45.bind('<Button-1>', lambda e, angle="45": self.commands['__led_angle_click'](e, angle))
        self.btn_45.setvar('angle', 'none')
        self.btn_90 = tk.Button(self.B_FRAME_2_2, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                                text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.btn_90.grid(row=2, column=4, padx=(38, 0), pady=0, sticky=tk.E)
        self.btn_90.bind('<Button-1>', lambda e, angle="90": self.commands['__led_angle_click'](e, angle))
        self.btn_90.setvar('angle', 'none')
        self.btn_135 = tk.Button(self.B_FRAME_2_2, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                                 text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.btn_135.grid(row=3, column=3, padx=(10, 0), pady=0, columnspan=2, sticky=tk.W)
        self.btn_135.bind('<Button-1>', lambda e, angle="135": self.commands['__led_angle_click'](e, angle))
        self.btn_135.setvar('angle', 'none')
        self.btn_180 = tk.Button(self.B_FRAME_2_2, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                                 text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.btn_180.grid(row=3, column=2, padx=0, pady=(48, 0), rowspan=2, sticky=tk.N + tk.S)
        self.btn_180.bind('<Button-1>', lambda e, angle="180": self.commands['__led_angle_click'](e, angle))
        self.btn_180.setvar('angle', 'none')
        self.btn_225 = tk.Button(self.B_FRAME_2_2, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                                 text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.btn_225.grid(row=3, column=0, padx=(0, 10), pady=(0, 0), columnspan=2, sticky=tk.E)
        self.btn_225.bind('<Button-1>', lambda e, angle="225": self.commands['__led_angle_click'](e, angle))
        self.btn_225.setvar('angle', 'none')
        self.btn_270 = tk.Button(self.B_FRAME_2_2, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                                 text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.btn_270.grid(row=2, column=0, padx=(0, 38), pady=0, sticky=tk.W)
        self.btn_270.bind('<Button-1>', lambda e, angle="270": self.commands['__led_angle_click'](e, angle))
        self.btn_270.setvar('angle', 'none')
        self.btn_315 = tk.Button(self.B_FRAME_2_2, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                                 text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.btn_315.grid(row=1, column=0, padx=(0, 10), pady=0, columnspan=2, sticky=tk.E)
        self.btn_315.bind('<Button-1>', lambda e, angle="315": self.commands['__led_angle_click'](e, angle))
        self.btn_315.setvar('angle', 'none')

        self.B_FRAME_2_3 = tk.Frame(self.B_FRAME_2_0)
        self.B_FRAME_2_3.pack(side="right", fill="none", expand=False)
        self.B_FRAME_2_3.configure(background="#fff")

        # кнока "ИНФРАКРАСНЫЙ"
        self.BTN_IR = tk.Button(self.B_FRAME_2_3, bg=self.theme.window_bg, fg="#000000", font=('Arial', self.scale(20)),
                                text='💡', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.BTN_IR.grid(row=1, column=0, padx=(30, 10), pady=5)
        self.BTN_IR.bind('<Button-1>', lambda e, color="ir": self.commands['__led_cam_click'](e, color))
        self.BTN_IR.setvar('color', 'none')
        # кнопка "ВСПЫШКА"
        self.BTN_FLASH = tk.Button(self.B_FRAME_2_3, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(22)),
                                   text='🗲', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.BTN_FLASH.grid(row=2, column=0, padx=(30, 10), pady=5)
        self.BTN_FLASH.bind('<Button-1>', lambda e, color="flash": self.commands['__led_cam_click'](e, color))
        self.BTN_FLASH.setvar('color', 'none')
        # кнопка "КОЛЬЦО"
        self.BTN_RING = tk.Button(self.B_FRAME_2_3, bg=self.theme.window_bg, fg="#FFFFFF", font=('Arial', self.scale(20)),
                                  text='⭕', image=self.images['btn_img_angle_disable'], border=0, height=48, width=48, compound='c')
        self.BTN_RING.grid(row=3, column=0, padx=(30, 10), pady=5)
        self.BTN_RING.bind('<Button-1>', lambda e, color="ring": self.commands['__led_cam_click'](e, color))
        self.BTN_RING.setvar('color', 'none')

        # Инициализация состояния кнопок
        self.update_button_states()

    def __create_params_controls(self):
        """Создание ползунков управления параметрами камеры"""

        x = 10
        y = 30
        dy = 63

        # Яркость
        self.__create_control_slider(
            self.params_frame, x, y + 0 * dy,
            "ЯРКОСТЬ", "brightness",
            -64, 64, self.params.get('brightness', 0),
            self.commands['__set_brightness']
        )

        # Контраст
        self.__create_control_slider(
            self.params_frame, x, y + 1 * dy,
            "КОНТРАСТ", "contrast",
            0, 95, self.params.get('contrast', 0),
            self.commands['__set_contrast']
        )

        # Усиление
        self.__create_control_slider(
            self.params_frame, x, y + 2 * dy,
            "УСИЛЕНИЕ", "gain",
            0, 255, self.params.get('gain', 0),
            self.commands['__set_gain']
        )

        # Насыщенность
        self.__create_control_slider(
            self.params_frame, x, y + 3 * dy,
            "НАСЫЩЕННОСТЬ", "saturation",
            0, 100, self.params.get('saturation', 0),
            self.commands['__set_saturation']
        )

        # Оттенок
        self.__create_control_slider(
            self.params_frame, x, y + 4 * dy,
            "ОТТЕНОК", "hue",
            -2000, 2000, self.params.get('hue', 0),
            self.commands['__set_hue']
        )

        # Гамма
        self.__create_control_slider(
            self.params_frame, x, y + 5 * dy,
            "ГАММА", "gamma",
            100, 300, self.params.get('gamma', 0),
            self.commands['__set_gamma']
        )

        # Автонастройка цветовой температуры (переключатель)
        self.__create_control_slider(
            self.params_frame, x, y + 6 * dy,
            "АВТО ЦВЕТОВОЙ ТЕМПЕРАТУРЫ", "wbt_auto",
            0, 1, self.params.get('white_balance_temperature_auto', 0),
            self.commands['__set_wbt_auto']
        )

        # Цветовая температура
        self.__create_control_slider(
            self.params_frame, x, y + 7 * dy,
            "ЗНАЧЕНИЕ ЦВЕТОВОЙ ТЕМПЕРАТУРЫ", "temperature",
            2800, 6500, self.params.get('white_balance_temperature', 0),
            self.commands['__set_wbt']
        )

        # Резкость
        self.__create_control_slider(
            self.params_frame, x, y + 8 * dy,
            "РЕЗКОСТЬ", "sharpness",
            0, 7, self.params.get('sharpness', 0),
            self.commands['__set_sharpness']
        )

        # Автонастройка экспозиции
        self.__create_control_slider(
            self.params_frame, x, y + 9 * dy,
            "АВТОНАСТРОЙКА ЭКСПОЗИЦИИ", "exposure_auto",
            0, 3, self.params.get('exposure_auto', 0),
            self.commands['__set_exposure_auto']
        )

        # Экспозиция
        self.__create_control_slider(
            self.params_frame, x, y + 10 * dy,
            "ЗНАЧЕНИЕ ЭКСПОЗИЦИИ", "exposure",
            1, math.floor(10000 / 60 + 100), self.params.get('exposure_absolute', 0),
            self.commands['__set_exposure_absolute']
        )

        # Компенсация засветки
        self.__create_control_slider(
            self.params_frame, x, y + 11 * dy,
            "КОМПЕНСАЦИЯ ЗАСВЕТКИ", "backlight_comp",
            0, 100, self.params.get('backlight_compensation', 0),
            self.commands['__set_backlight_compensation']
        )

    def __create_control_slider(self, parent, x, y, label_text, param_name, from_val, to_val, current_val, command_func):
        """Создание отдельного ползунка с меткой"""

        # Метка
        label = tk.Label(
            parent,
            text=label_text,
            bg=self.theme.window_bg,
            fg=self.theme.header,  # self.theme.header,
            font=("Arial", self.scale(10), "bold"),
            justify="center"
        )
        label.place(x=x, y=y - self.scale(17), width=self.scale(256))

        # Ползунок
        scale = tk.Scale(
            parent,
            from_=from_val,
            to=to_val,
            length=240,
            width=10,
            orient=tk.HORIZONTAL,
            command=lambda e,: command_func(self.camera_index, e),
            bg=self.theme.window_bg,
            fg=self.theme.header,
            highlightbackground="#1a1a1a",
            troughcolor=self.theme.header,
            activebackground="#44AEEB"
        )
        scale.place(x=x, y=y)
        scale.set(int(current_val))

        # сохраняем ссылку на ползунок для доступа к значениям
        setattr(self, f"SCALE_{param_name.upper()}", scale)

        # привязываем событие отпускания кнопки мыши для сохранения параметров
        scale.bind("<ButtonRelease-1>", lambda e: self.save_camera_params())



    # ==================================================================================================================
    # Работа со списком датасетов ======================================================================================
    # ==================================================================================================================

    def refresh_datasets_list(self):
        """
        Обновляет текстовый список датасетов в info_text.
        """
        info_text_content = self.commands['__get_datasets_names']()
        self.info_text.configure(state=tk.NORMAL)
        self.info_text.delete("1.0", tk.END)
        self.info_text.insert("1.0", info_text_content)
        # Режим списка датасетов
        self.info_mode = "list"
        # Сбрасываем подсветку и курсор
        self.info_text.tag_remove("dataset_hover", "1.0", tk.END)
        self.info_text.configure(cursor="xterm")
        self.info_text.configure(state=tk.DISABLED)

    def on_dataset_mouse_move(self, event):
        """
        Подсветка строки и курсор \"рука\" при наведении на имя датасета.
        """
        # Определяем строку под курсором
        index = self.info_text.index(f"@{event.x},{event.y}")
        line = int(index.split('.')[0])
        line_start = f"{line}.0"
        line_end = f"{line}.end"

        # Считываем текст строки
        line_text = self.info_text.get(line_start, line_end).strip()

        # Режим подробной информации: подсвечиваем только строку "назад к списку"
        if self.info_mode == "details":
            last_index = self.info_text.index("end-1c")
            last_line = int(last_index.split('.')[0])
            back_text = self.info_text.get(f"{last_line}.0", f"{last_line}.end").strip()

            if line != last_line or back_text != "❮❮ НАЗАД К СПИСКУ":
                # Очищаем подсветку и возвращаем стандартный курсор
                self.info_text.configure(cursor="xterm")
                self.info_text.configure(state=tk.NORMAL)
                self.info_text.tag_remove("dataset_hover", "1.0", tk.END)
                self.info_text.configure(state=tk.DISABLED)
                return

            # Подсвечиваем строку "назад к списку" и меняем курсор
            self.info_text.configure(cursor="hand2")
            self.info_text.configure(state=tk.NORMAL)
            self.info_text.tag_remove("dataset_hover", "1.0", tk.END)
            self.info_text.tag_add("dataset_hover", f"{last_line}.0", f"{last_line}.end")
            self.info_text.configure(state=tk.DISABLED)
            return

        # Режим списка датасетов: подсвечиваются строки с названиями датасетов
        # Проверяем, является ли строка названием датасета
        if not line_text or line_text.startswith("СПИСОК ДАТАСЕТОВ"):
            # Очищаем подсветку и возвращаем стандартный курсор
            self.info_text.configure(cursor="xterm")
            self.info_text.configure(state=tk.NORMAL)
            self.info_text.tag_remove("dataset_hover", "1.0", tk.END)
            self.info_text.configure(state=tk.DISABLED)
            return

        # Подсвечиваем текущую строку и меняем курсор
        self.info_text.configure(cursor="hand2")
        self.info_text.configure(state=tk.NORMAL)
        self.info_text.tag_remove("dataset_hover", "1.0", tk.END)
        self.info_text.tag_add("dataset_hover", line_start, line_end)
        self.info_text.configure(state=tk.DISABLED)

    def on_dataset_mouse_leave(self, event):
        """
        Сброс подсветки и курсора при выходе курсора из виджета.
        """
        self.info_text.configure(cursor="xterm")
        self.info_text.configure(state=tk.NORMAL)
        self.info_text.tag_remove("dataset_hover", "1.0", tk.END)
        self.info_text.configure(state=tk.DISABLED)

    def show_dataset_info(self, info):
        """
        Отображает подробную информацию о выбранном датасете
        и строку \"назад к списку\" в самом низу.
        """
        details_lines = []
        if info:
            name = info.get("name") or "-"
            path = info.get("path") or "-"
            status = info.get("status", {})

            details_lines = [
                f"ТЕКУЩИЙ ДАТАСЕТ",
                "",
                f"Название: {name}",
                f"Видео: {status.get('count_videos', 0)}",
                f"Изображения: {status.get('count_images', 0)}",
                f"Данные: {status.get('count_data', 0)}",
                f"Размер: {status.get('size', 0.0)} МБ",
            ]

        # Добавляем строку "назад к списку" в самом низу
        if details_lines:
            text = "\n".join(details_lines) + "\n\n❮❮ НАЗАД К СПИСКУ"
        else:
            text = "Информация о датасете недоступна\n\n❮❮ НАЗАД К СПИСКУ"

        self.info_text.configure(state=tk.NORMAL)
        self.info_text.delete("1.0", tk.END)
        self.info_text.insert("1.0", text)
        self.info_text.configure(state=tk.DISABLED)

        # Переключаемся в режим подробной информации
        self.info_mode = "details"
        self.info_text.configure(cursor="xterm")

    def on_dataset_click(self, event):
        """
        Обработчик ОДИНАРНОГО клика по info_text.
        В режиме списка выбирает датасет, в режиме подробной информации
        реагирует только на строку \"назад к списку\".
        """
        # Получаем позицию курсора и номер строки
        index = self.info_text.index(f"@{event.x},{event.y}")
        line = int(index.split('.')[0])

        # Считываем текст строки
        line_text = self.info_text.get(f"{line}.0", f"{line}.end").strip()

        # Режим подробной информации: реагируем только на последнюю строку "назад к списку"
        if self.info_mode == "details":
            last_index = self.info_text.index("end-1c")
            last_line = int(last_index.split('.')[0])
            back_text = self.info_text.get(f"{last_line}.0", f"{last_line}.end").strip()

            if line == last_line and back_text == "❮❮ НАЗАД К СПИСКУ":
                # Возвращаемся к списку датасетов
                self.refresh_datasets_list()
            return

        # Режим списка: пропускаем заголовок и пустые строки
        if not line_text or line_text.startswith("СПИСОК ДАТАСЕТОВ"):
            return

        dataset_name = line_text[2:]

        # Устанавливаем текущий датасет
        set_ok = self.commands['__set_current_dataset'](dataset_name)
        if not set_ok:
            messagebox.showerror("Ошибка", f"Не удалось выбрать датасет: {dataset_name}")
            return

        # Получаем информацию о датасете
        get_info_func = self.commands['__get_dataset_info']()
        info = get_info_func() if callable(get_info_func) else None

        # Отображаем подробную информацию и строку "назад к списку"
        self.show_dataset_info(info)

    def update_dataset_info_if_selected(self):
        """
        Обновляет информацию о датасете, если он выбран и мы находимся в режиме подробной информации.
        Вызывается после сохранения снимков или видео.
        """
        # Обновляем информацию только если мы в режиме подробной информации
        if self.info_mode == "details":
            # Сначала обновляем статистику датасета
            self.commands['__refresh_dataset_status']()
            # Затем получаем обновленную информацию
            get_info_func = self.commands['__get_dataset_info']()
            info = get_info_func() if callable(get_info_func) else None
            if info:
                self.show_dataset_info(info)



    # ==================================================================================================================
    # МАСШТАБИРОВАНИЕ КАДРОВ ===========================================================================================
    # ==================================================================================================================

    def start_drag(self, event):
        """Начинает перетаскивание"""
        if self.scale_factor > 1.0:  # Перетаскивание только при увеличении
            self.is_dragging = True
            self.drag_start_x = event.x
            self.drag_start_y = event.y
            self.PANEL_R.config(cursor="hand2")
            self.PANEL_L.config(cursor="hand2")

    def drag(self, event):
        """Обрабатывает перетаскивание"""
        if self.is_dragging and self.scale_factor > 1.0:
            dx = event.x - self.drag_start_x
            dy = event.y - self.drag_start_y

            self.offset_x += dx
            self.offset_y += dy

            # Ограничиваем смещения в допустимых границах
            self._clamp_offsets()

            self.drag_start_x = event.x
            self.drag_start_y = event.y

    def stop_drag(self, event):
        """Завершает перетаскивание"""
        self.is_dragging = False
        self.PANEL_R.config(cursor="")
        self.PANEL_L.config(cursor="")

    def on_mousewheel(self, event):
        """Обрабатывает колесико мыши для масштабирования (Windows)"""
        # Windows: event.delta (положительное вверх, отрицательное вниз)
        if hasattr(event, 'delta'):
            if event.delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()

    def on_mousewheel_linux_up(self, event):
        """Обрабатывает прокрутку вверх на Linux (Button-4)"""
        self.zoom_in()

    def on_mousewheel_linux_down(self, event):
        """Обрабатывает прокрутку вниз на Linux (Button-5)"""
        self.zoom_out()

    def update_zoom_label(self):
        """Обновляет метку значения масштаба"""
        if hasattr(self, 'ZOOM_LABEL'):
            self.ZOOM_LABEL.config(text=f'{self.scale_factor:.2f}x')

    def on_zoom_scale_changed(self, value):
        """Обработчик изменения ползунка масштаба (обратное направление)"""
        try:
            # Конвертируем обратное значение ползунка в нормальный масштаб
            # Ползунок: 10.0 (внизу) = масштаб 1.0, 1.0 (вверху) = масштаб 10.0
            slider_value = float(value)
            prev_max_x, prev_max_y = self._get_max_offsets()
            # Обратная линейная зависимость: scale = 6 - slider (1..5 -> 5..1)
            self.scale_factor = max(1.0, min(5.0, 6.0 - slider_value))
            # Пересчитываем смещения пропорционально доступным границам
            self._rescale_and_clamp_offsets(prev_max_x, prev_max_y)
            self.update_zoom_label()
        except:
            pass

    def zoom_in(self):
        """Увеличивает масштаб"""
        if self.scale_factor < 4.9:
            prev_max_x, prev_max_y = self._get_max_offsets()
            self.scale_factor = min(5.0, self.scale_factor * 1.1)
            self._rescale_and_clamp_offsets(prev_max_x, prev_max_y)
            # Обновляем ползунок и метку (конвертируем в обратное значение)
            if hasattr(self, 'SCALE_ZOOM'):
                # slider = 6 - scale
                slider_value = 6.0 - self.scale_factor
                self.SCALE_ZOOM.set(slider_value)
            self.update_zoom_label()

    def zoom_out(self):
        """Уменьшает масштаб"""
        if self.scale_factor > 1.0:
            prev_max_x, prev_max_y = self._get_max_offsets()
            self.scale_factor = max(1.0, self.scale_factor / 1.1)
            self._rescale_and_clamp_offsets(prev_max_x, prev_max_y)
            # Обновляем ползунок и метку (конвертируем в обратное значение)
            if hasattr(self, 'SCALE_ZOOM'):
                # slider = 6 - scale
                slider_value = 6.0 - self.scale_factor
                self.SCALE_ZOOM.set(slider_value)
            self.update_zoom_label()

    # -------------------------- ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ДЛЯ ПАНОРАМИРОВАНИЯ/МАСШТАБА ---------------------------------
    def _get_panel_size(self):
        try:
            w = int(self.PANEL_R.winfo_width())
            h = int(self.PANEL_R.winfo_height())
            # На ранней инициализации могут быть нули
            if w <= 0 or h <= 0:
                w, h = 800, 600
            return w, h
        except Exception:
            return 800, 600

    def _get_max_offsets(self):
        """Возвращает максимально допустимые смещения по X/Y при текущем масштабе."""
        panel_w, panel_h = self._get_panel_size()
        if self.scale_factor <= 1.0:
            return 0, 0
        margin_x = int((panel_w * (self.scale_factor - 1.0)) / 2.0)
        margin_y = int((panel_h * (self.scale_factor - 1.0)) / 2.0)
        return margin_x, margin_y

    def _clamp_offsets(self):
        max_x, max_y = self._get_max_offsets()
        if max_x == 0 and max_y == 0:
            self.offset_x = 0
            self.offset_y = 0
            return
        if self.offset_x > max_x:
            self.offset_x = max_x
        if self.offset_x < -max_x:
            self.offset_x = -max_x
        if self.offset_y > max_y:
            self.offset_y = max_y
        if self.offset_y < -max_y:
            self.offset_y = -max_y

    def _rescale_and_clamp_offsets(self, prev_max_x, prev_max_y):
        """Сохраняем относительную позицию при изменении масштаба и ограничиваем по новым границам."""
        new_max_x, new_max_y = self._get_max_offsets()
        if prev_max_x > 0 and new_max_x >= 0:
            ratio_x = self.offset_x / prev_max_x
            self.offset_x = int(ratio_x * new_max_x)
        else:
            self.offset_x = 0
        if prev_max_y > 0 and new_max_y >= 0:
            ratio_y = self.offset_y / prev_max_y
            self.offset_y = int(ratio_y * new_max_y)
        else:
            self.offset_y = 0
        self._clamp_offsets()

    # сохранение параметров камеры в файл
    def save_camera_params(self):
        """Сохранение параметров камеры в файл"""

        params = {
            "brightness": self.SCALE_BRIGHTNESS.get(),
            "contrast": self.SCALE_CONTRAST.get(),
            "saturation": self.SCALE_SATURATION.get(),
            "hue": self.SCALE_HUE.get(),
            "gamma": self.SCALE_GAMMA.get(),
            "gain": self.SCALE_GAIN.get(),
            "white_balance_temperature_auto": self.SCALE_WBT_AUTO.get(),
            "white_balance_temperature": self.SCALE_TEMPERATURE.get(),
            "sharpness": self.SCALE_SHARPNESS.get(),
            "exposure_auto": self.SCALE_EXPOSURE_AUTO.get(),
            "exposure_absolute": self.SCALE_EXPOSURE.get(),
            "backlight_compensation": self.SCALE_BACKLIGHT_COMP.get()
        }

        # self.commands['__save_camera_params'](params)

    # загрузка параметров камеры из файла
    def load_camera_params(self):
        """Загрузка параметров камеры из файла"""
        params = self.commands['__load_camera_params']()

        # Устанавливаем значения ползунков
        if hasattr(self, 'SCALE_BRIGHTNESS'):
            self.SCALE_BRIGHTNESS.set(params.get('brightness', 0))
        if hasattr(self, 'SCALE_CONTRAST'):
            self.SCALE_CONTRAST.set(params.get('contrast', 0))
        if hasattr(self, 'SCALE_SATURATION'):
            self.SCALE_SATURATION.set(params.get('saturation', 0))
        if hasattr(self, 'SCALE_HUE'):
            self.SCALE_HUE.set(params.get('hue', 0))
        if hasattr(self, 'SCALE_GAMMA'):
            self.SCALE_GAMMA.set(params.get('gamma', 100))
        if hasattr(self, 'SCALE_GAIN'):
            self.SCALE_GAIN.set(params.get('gain', 0))
        if hasattr(self, 'SCALE_WBT_AUTO'):
            self.SCALE_WBT_AUTO.set(params.get('white_balance_temperature_auto', 0))
        if hasattr(self, 'SCALE_TEMPERATURE'):
            self.SCALE_TEMPERATURE.set(params.get('white_balance_temperature', 4600))
        if hasattr(self, 'SCALE_SHARPNESS'):
            self.SCALE_SHARPNESS.set(params.get('sharpness', 0))
        if hasattr(self, 'SCALE_EXPOSURE_AUTO'):
            self.SCALE_EXPOSURE_AUTO.set(params.get('exposure_auto', 0))
        if hasattr(self, 'SCALE_EXPOSURE'):
            self.SCALE_EXPOSURE.set(params.get('exposure_absolute', 100))
        if hasattr(self, 'SCALE_BACKLIGHT_COMP'):
            self.SCALE_BACKLIGHT_COMP.set(params.get('backlight_compensation', 0))

        print("✅ Параметры камеры загружены из файла")
        return True

    # Обновление состояния кнопок в зависимости от состояния камеры
    def update_button_states(self):
        """Обновление состояния кнопок в зависимости от состояния камеры"""
        if self.is_camera_on:
            self.photo_btn.config(state=tk.NORMAL)
            self.record_btn.config(state=tk.NORMAL)
        else:
            self.photo_btn.config(state=tk.DISABLED)
            self.record_btn.config(state=tk.DISABLED)

        if self.is_recording:
            if self.recording_paused:
                self.record_btn.config(text="▶️", bg='#4CAF50')
            else:
                self.record_btn.config(text="⏸", bg='#FFFF00', fg='#1a1a1a')

            self.stop_btn.config(state=tk.NORMAL)
            self.explorer_btn.config(state=tk.DISABLED)
            if hasattr(self, 'photo_explorer_btn'):
                self.photo_explorer_btn.config(state=tk.DISABLED)
            self.stop_btn.config(bg='#f44336')
        else:
            self.record_btn.config(text="🔴", bg=self.theme.danger, fg='#FFFFFF')
            self.stop_btn.config(bg='#00FF00')
            self.stop_btn.config(state=tk.DISABLED)
            self.explorer_btn.config(state=tk.NORMAL)
            # Скрываем метку времени, если запись не идет
            if hasattr(self, 'recording_time_label'):
                self.recording_time_label.config(text="")

        if not self.is_camera_on:
            self.stop_btn.config(state=tk.DISABLED)

    # очистка параметров камеры
    def clear_camera_params(self):
        """Очистка параметров камеры при ошибке"""
        self.resolution_combo['values'] = []
        self.format_combo['values'] = []
        self.fps_combo['values'] = []
        self.resolution_combo.set("")
        self.format_combo.set("")
        self.fps_combo.set("")

    # снимок
    def take_photo(self):
        """Съемка фото"""
        if not self.is_camera_on:
            return
        
        # Проверяем, выбран ли датасет
        try:
            get_info_func = self.commands.get('__get_dataset_info')
            if not get_info_func:
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            # Получаем функцию get_info
            get_info = get_info_func()
            if not callable(get_info):
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            # Вызываем функцию для получения информации о датасете
            info = get_info()
            if not info:
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            # Проверяем наличие имени датасета
            dataset_name = info.get("name")
            if not dataset_name or (isinstance(dataset_name, str) and dataset_name.strip() == ""):
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
                
        except Exception:
            messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
            return
        
        # Если проверка прошла успешно, делаем снимок
        self.commands['__make_snapshot'](num_shots=7)

    def start_recording(self):
        """Начало записи видео"""
        if not self.is_camera_on:
            return
        
        # Проверяем, выбран ли датасет
        try:
            get_info_func = self.commands.get('__get_dataset_info')
            if not get_info_func:
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            get_info = get_info_func()
            if not callable(get_info):
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            info = get_info()
            if not info:
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            dataset_name = info.get("name")
            if not dataset_name or (isinstance(dataset_name, str) and dataset_name.strip() == ""):
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
                
        except Exception:
            messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
            return
        
        # Если запись уже идет, обрабатываем паузу/возобновление
        if self.is_recording:
            if self.recording_paused:
                # Возобновляем запись
                self.resume_recording()
            else:
                # Ставим на паузу
                self.pause_recording()
            return
        
        # Генерируем имя файла для видео
        video_filename = self.commands['__generate_dataset_video_filename']('both', 'mp4')
        
        # Устанавливаем флаг записи
        self.is_recording = True
        self.recording_paused = False
        self.recording_start_time = time.time()
        self.total_pause_duration = 0.0
        self.recording_pause_start_time = None
        
        # Запускаем обновление времени записи
        self.update_recording_time()
        
        # Обновляем состояние кнопок
        self.update_button_states()
        
        # Запускаем запись через команду
        self.commands['__start_dataset_video_recording'](video_filename)

    def pause_recording(self):
        """Пауза записи видео"""
        if not self.is_recording or self.recording_paused:
            return
        
        self.recording_paused = True
        self.recording_pause_start_time = time.time()
        
        # Останавливаем обновление времени (таймер продолжит работать, но время не будет обновляться)
        # Обновляем состояние кнопок
        self.update_button_states()
        
        # Ставим запись на паузу через команду
        self.commands['__pause_dataset_video_recording']()

    def resume_recording(self):
        """Возобновление записи видео"""
        if not self.is_recording or not self.recording_paused:
            return
        
        # Вычисляем длительность текущей паузы и добавляем к общей
        if self.recording_pause_start_time:
            pause_duration = time.time() - self.recording_pause_start_time
            self.total_pause_duration += pause_duration
            self.recording_pause_start_time = None
        
        self.recording_paused = False
        
        # Обновляем состояние кнопок
        self.update_button_states()
        
        # Возобновляем запись через команду
        self.commands['__resume_dataset_video_recording']()

    def stop_recording(self):
        """Остановка записи видео"""
        if not self.is_recording:
            return
        
        # Если была пауза, завершаем её
        if self.recording_paused and self.recording_pause_start_time:
            pause_duration = time.time() - self.recording_pause_start_time
            self.total_pause_duration += pause_duration
        
        self.is_recording = False
        self.recording_paused = False
        self.recording_pause_start_time = None
        self.total_pause_duration = 0.0
        
        # Останавливаем обновление времени
        if self.recording_timer_id:
            self.root.after_cancel(self.recording_timer_id)
            self.recording_timer_id = None
        
        # Скрываем метку времени
        self.recording_time_label.config(text="")
        
        # Останавливаем запись через команду
        self.commands['__stop_dataset_video_recording']()
        
        # Обновляем информацию о датасете после сохранения
        self.commands['__update_dataset_info']()
        
        # Обновляем состояние кнопок
        self.update_button_states()

    def update_recording_time(self):
        """Обновление отображения времени записи"""
        if not self.is_recording or not self.recording_start_time:
            return
        
        # Вычисляем прошедшее время с учетом пауз
        current_time = time.time()
        elapsed = current_time - self.recording_start_time - self.total_pause_duration
        
        # Если запись на паузе, вычитаем время текущей паузы
        if self.recording_paused and self.recording_pause_start_time:
            elapsed -= (current_time - self.recording_pause_start_time)
        
        # Убеждаемся, что время не отрицательное
        elapsed = max(0, elapsed)
        
        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)
        milliseconds = int((elapsed % 1) * 1000)
        
        # Форматируем время: мин:сек:миллисек
        time_str = f"{minutes:02d}:{seconds:02d}:{milliseconds:03d}"
        
        # Добавляем индикатор паузы, если запись на паузе
        if self.recording_paused:
            time_str = f"⏸ {time_str}"
        else:
            time_str = f"⏱ {time_str}"
        
        self.recording_time_label.config(text=time_str)
        
        # Планируем следующее обновление через 10 мс для плавности
        self.recording_timer_id = self.root.after(10, self.update_recording_time)

    # получение списка доступных камер
    def get_cameras(self):
        """Обновление списка доступных камер"""
        print("🔄 Обновление списка камер...")
        cameras = self.commands['__get_cameras']()
        if cameras:
            camera_names = [f"Камера {i}" for i in cameras]
            # camera_names = [f"Камера {i} ({self.v4l2_devices.get(i, {}).get('name', 'Unknown')})" for i in cameras]

            self.camera_combo['values'] = camera_names
            self.camera_combo.set(camera_names[0])
            print(f"✅ Найдено камер: {len(cameras)}")
            self.on_camera_selected(None)
        else:
            self.camera_combo['values'] = ["Камеры не найдены"]
            self.camera_combo.set("Камеры не найдены")
            self.clear_camera_params()
            print("❌ Камеры не найдены")

    # обработка выбора камеры
    def on_camera_selected(self, event):
        """Обработка выбора камеры"""
        if not self.camera_combo.get() or "не найдены" in self.camera_combo.get():
            return

        self.camera_index = int(self.camera_combo.get().split()[1])
        print(f"📷 Получение возможностей камеры {self.camera_index}...")

        self.capabilities = self.commands['__get_camera_capabilities'](self.camera_index)

        if self.capabilities:
            # Заполняем выпадающие списки
            formats = list(self.capabilities.keys())
            self.format_combo['values'] = formats
            if len(formats) > 0:
                self.format_combo.set(formats[0])

            # if str(self.format_combo.get()) ==
            resolutions = list(self.capabilities[str(self.format_combo.get())].keys())
            self.resolution_combo['values'] = resolutions
            if len(resolutions) > 0:
                self.resolution_combo.set(resolutions[0])

            fps_lst = self.capabilities[str(self.format_combo.get())][str(self.resolution_combo.get())]
            self.fps_combo['values'] = fps_lst
            if len(fps_lst) > 0:
                self.fps_combo.set(fps_lst[0])

            print(f"✅ Возможности камеры {self.camera_index} получены")

            # Сохраняем режимы камеры
            # self.save_camera_modes()
        else:
            self.clear_camera_params()
            print(f"❌ Не удалось получить возможности камеры {self.camera_index}")

    # обработка выбора
    def on_format_selected(self, event):
        """Обработка выбора """
        if not self.format_combo.get():
            return

        if self.capabilities:
            # Заполняем выпадающие списки
            resolutions = list(self.capabilities[str(self.format_combo.get())].keys())
            self.resolution_combo['values'] = resolutions
            if len(resolutions) > 0:
                self.resolution_combo.set(resolutions[0])

            fps_lst = self.capabilities[str(self.format_combo.get())][str(self.resolution_combo.get())]
            self.fps_combo['values'] = fps_lst
            if len(fps_lst) > 0:
                self.fps_combo.set(fps_lst[0])
        else:
            self.clear_camera_params()

    #
    def on_resolution_selected(self, event):
        """Обработка выбора """
        if not self.resolution_combo.get() or not self.format_combo.get():
            return

        if self.capabilities:
            # Заполняем выпадающие списки
            fps_lst = self.capabilities[str(self.format_combo.get())][str(self.resolution_combo.get())]
            if len(fps_lst) > 0:
                self.fps_combo['values'] = fps_lst
                self.fps_combo.set(fps_lst[0])

        else:
            self.clear_camera_params()

    #
    def on_fps_selected(self, event):
        """Обработка выбора """
        if not self.resolution_combo.get() or not self.format_combo.get() or self.fps_combo.get():
            return

        self.params.update({'fps': str(self.fps_combo.get())})

    #
    def toggle_camera(self):
        """Включение/выключение камеры"""
        if not self.is_camera_on:
            # Получаем параметры из выпадающих списков
            self.camera_index = int(self.camera_combo.get().split()[1])
            format_type = self.format_combo.get()
            resolution = self.resolution_combo.get()
            fps = self.fps_combo.get()

            if not all([format_type, resolution, fps]):
                messagebox.showerror("Ошибка", "Не все параметры камеры выбраны")
                return
            fps_value = float(fps)
            if self.params['type'] == 'stereo':
                width = int(resolution.lower().split('x')[0]) // 2
            else:
                width = int(resolution.lower().split('x')[0])
            height = int(resolution.lower().split('x')[1])
            config = {
                "index": self.camera_index,
                "format": format_type,
                "width": width,
                "height": height,
                "fps": fps_value
            }
            self.commands['__cam_config'](config)
            self.is_camera_on = True

            # Сброс параметров масштабирования
            self.scale_factor = 1.0
            self.offset_x = 0
            self.offset_y = 0
            #self.SCALE_ZOOM.set(10.0)  # Устанавливаем вниз (значение 1.0 после конвертации)
            #self.update_zoom_label()

            self.camera_btn.config(text="📹 Выключить", bg=self.theme.danger)
            self.update_button_states()
        else:
            self.is_camera_on = False
            self.camera_btn.config(text="📹 Включить", bg=self.theme.info)
            self.update_button_states()
            self.info_text.config(state=tk.NORMAL)
            self.info_text.delete(1.0, tk.END)
            self.info_text.config(state=tk.DISABLED)

    # обновление информации о камере
    def update_camera_info(self, camera_info):
        """Обновление информации о камере"""
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)
        info_text = f"""Сжатие: {camera_info['format']}
Разрешение: {camera_info['width']}x{camera_info['height']}
FPS: {camera_info['fps']:.1f}"""
        self.info_text.insert(tk.END, info_text)
        self.info_text.config(state=tk.DISABLED)

    def on_explorer_click(self):
        """
        Обработчик клика по кнопке "Открыть".
        Открывает окно просмотра датасета.
        """
        # Проверяем, выбран ли датасет
        try:
            get_info_func = self.commands.get('__get_dataset_info')
            if not get_info_func:
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            get_info = get_info_func()
            if not callable(get_info):
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            info = get_info()
            if not info:
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            dataset_path = info.get('path')
            if not dataset_path or not os.path.exists(dataset_path):
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
        except Exception:
            messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
            return
        
        # Проверяем, не открыто ли уже окно просмотра
        if hasattr(self, '_dataset_viewer_window') and self._dataset_viewer_window:
            try:
                # Проверяем, существует ли окно
                if self._dataset_viewer_window.window.winfo_exists():
                    # Возвращаем фокус к существующему окну
                    self._dataset_viewer_window.window.lift()
                    self._dataset_viewer_window.window.focus_force()
                    return
            except (tk.TclError, AttributeError):
                # Окно было закрыто, очищаем ссылку
                self._dataset_viewer_window = None
        
        # Создаем новое окно просмотра датасета
        viewer = DatasetViewerWindow(
            master=self.root,
            dataset_path=dataset_path,
            theme=self.theme,
            commands=self.commands,
            scale=self.scale,
            scale_font=self.scale_font
        )
        # Сохраняем ссылку на окно
        self._dataset_viewer_window = viewer
    
    def open_dataset_folder(self, dataset_path):
        """
        Открывает папку датасета в проводнике системы.
        """
        try:
            if os.path.exists(dataset_path):
                if os.name == 'nt':  # Windows
                    subprocess.Popen(f'explorer "{dataset_path}"')
                elif os.name == 'posix':  # Linux/Mac
                    subprocess.Popen(['xdg-open', dataset_path])
                else:
                    messagebox.showwarning("Предупреждение", "Не удалось открыть папку: неподдерживаемая операционная система")
            else:
                messagebox.showwarning("Предупреждение", "Папка датасета не найдена")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка открытия папки: {str(e)}")

    def extract_video_frames(self):
        """
        Раскадровка видеофайла: сохранение каждого кадра отдельно в папку images датасета.
        Качество изображения максимальное (PNG без сжатия), нумерация как при сохранении фото.
        """
        # Проверяем, выбран ли датасет
        try:
            get_info_func = self.commands.get('__get_dataset_info')
            if not get_info_func:
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            get_info = get_info_func()
            if not callable(get_info):
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            info = get_info()
            if not info:
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
            
            dataset_name = info.get("name")
            if not dataset_name or (isinstance(dataset_name, str) and dataset_name.strip() == ""):
                messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
                return
                
        except Exception:
            messagebox.showwarning("Предупреждение", "Сначала выберите датасет")
            return
        
        # Получаем путь к датасету через команду
        # Нужно получить путь к папке videos датасета
        # Для этого используем информацию о датасете или получаем путь через команды
        try:
            # Получаем путь к датасету из info
            dataset_path = info.get('path')
            if not dataset_path or not os.path.exists(dataset_path):
                messagebox.showerror("Ошибка", "Не удалось определить путь к датасету")
                return
            
            # Путь к папке videos
            videos_folder = os.path.join(dataset_path, 'videos')
            
            # Открываем диалог выбора видеофайла
            initial_dir = videos_folder if os.path.exists(videos_folder) else dataset_path
            
            video_file = filedialog.askopenfilename(
                title="Выберите видеофайл для раскадровки",
                initialdir=initial_dir,
                filetypes=[
                    ("Видео файлы", "*.mp4 *.avi *.mov *.mkv *.wmv *.flv"),
                    ("Все файлы", "*.*")
                ]
            )
            
            if not video_file or not os.path.exists(video_file):
                return
            
            # Определяем путь к папке images датасета
            images_folder = os.path.join(dataset_path, 'images')
            
            # Создаем папку images, если её нет
            os.makedirs(images_folder, exist_ok=True)
            
            # Открываем видео
            cap = cv2.VideoCapture(video_file)
            if not cap.isOpened():
                messagebox.showerror("Ошибка", f"Не удалось открыть видеофайл: {video_file}")
                return
            
            # Получаем информацию о видео
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            if total_frames == 0:
                messagebox.showerror("Ошибка", "Видеофайл не содержит кадров")
                cap.release()
                return
            
            # Определяем, является ли видео стерео (ширина примерно в 2 раза больше высоты)
            is_stereo = width >= height * 1.5
            
            # Подтверждение перед началом обработки
            if is_stereo:
                msg = f"Видео будет разделено на левый и правый кадры.\n\nВсего кадров: {total_frames}\nБудет сохранено: {total_frames * 2} изображений\n\nПродолжить?"
            else:
                msg = f"Видео будет сохранено как отдельные кадры.\n\nВсего кадров: {total_frames}\nБудет сохранено: {total_frames} изображений\n\nПродолжить?"
            
            if not messagebox.askyesno("Подтверждение", msg):
                cap.release()
                return
            
            # Обрабатываем кадры
            frame_count = 0
            saved_count = 0
            
            try:
                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break
                    
                    if is_stereo:
                        # Разделяем стерео-кадр на левый и правый
                        # Логика соответствует frame_getter.py:
                        # Левая половина кадра = правый глаз (OD)
                        # Правая половина кадра = левый глаз (OS)
                        h, w = frame.shape[:2]
                        mid = w // 2
                        
                        # Левая половина = правый глаз (OD)
                        right_frame = frame[:, :mid]
                        # Правая половина = левый глаз (OS)
                        left_frame = frame[:, mid:]
                        
                        # Сохраняем правый кадр (левая половина)
                        right_filename = self.commands['__generate_dataset_filename']('right', 'png')
                        right_path = os.path.join(images_folder, right_filename)
                        if cv2.imwrite(right_path, right_frame, [cv2.IMWRITE_PNG_COMPRESSION, 0]):
                            saved_count += 1
                        else:
                            print(f"Ошибка сохранения кадра: {right_path}")
                        
                        # Сохраняем левый кадр (правая половина)
                        left_filename = self.commands['__generate_dataset_filename']('left', 'png')
                        left_path = os.path.join(images_folder, left_filename)
                        if cv2.imwrite(left_path, left_frame, [cv2.IMWRITE_PNG_COMPRESSION, 0]):
                            saved_count += 1
                        else:
                            print(f"Ошибка сохранения кадра: {left_path}")
                    else:
                        # Сохраняем полный кадр (для моно-видео)
                        # Определяем, какой глаз использовать (по умолчанию 'right')
                        filename = self.commands['__generate_dataset_filename']('right', 'png')
                        frame_path = os.path.join(images_folder, filename)
                        if cv2.imwrite(frame_path, frame, [cv2.IMWRITE_PNG_COMPRESSION, 0]):
                            saved_count += 1
                        else:
                            print(f"Ошибка сохранения кадра: {frame_path}")
                    
                    frame_count += 1
                    
                    # Обновляем прогресс каждые 10 кадров
                    if frame_count % 10 == 0:
                        self.root.update_idletasks()
            
            except Exception as e:
                messagebox.showerror("Ошибка", f"Произошла ошибка при обработке видео:\n{str(e)}")
            finally:
                cap.release()
            
            # Обновляем информацию о датасете
            self.commands['__refresh_dataset_status']()
            self.update_dataset_info_if_selected()
            
            # Показываем результат
            messagebox.showinfo("Готово", f"Раскадровка завершена!\n\nОбработано кадров: {frame_count}\nСохранено изображений: {saved_count}")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при раскадровке видео:\n{str(e)}")







