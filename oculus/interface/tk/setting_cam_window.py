"""
Окно настроек камеры и параметров захвата.
"""
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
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


class SettingCamWindow:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return SettingCamWindow.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.root = kwargs['master']
        self.theme = kwargs['theme']
        # Инициализация системы масштабирования
        ScalingManager.initialize(self.root)
        
        # Получаем функции масштабирования для удобства
        self.scale = ScalingManager.scale
        self.scale_font = ScalingManager.scale_font_size
        self.scale_factor_ui = ScalingManager.get_scale_factor()

        # Переменные для камеры
        self.params = kwargs['params']
        self.commands = kwargs['commands']
        self.capabilities = {}
        self.video_label_text = ''
        self.camera_index = None
        self.is_camera_on = False
        self.is_led_on = False
        self.is_recording = False
        self.recording_start_time = None
        self.video_writer = None
        self.recording_thread = None
        self.current_frame = None
        self.recording_paused = False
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

        self.create_widgets()

        # Загрузка параметров и режимов камеры
        self.load_camera_params()
        self.get_cameras()

    def create_widgets(self):
        # Масштабированные константы
        main_pad = self.scale(15)
        panel_width = self.scale(280)
        title_font_size = self.scale_font(20)
        label_font_size = self.scale_font(12)
        
        # Главный фрейм
        main_frame = tk.Frame(self.root, bg=self.theme.window_bg)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=main_pad, pady=main_pad)

        # Заголовок
        title_frame = tk.Frame(main_frame, bg=self.theme.window_bg)
        title_frame.pack(fill=tk.X, pady=(0, 0))
        title_label = tk.Label(title_frame, text="🎥 КАЛИБРАТОР КАМЕРЫ", font=('Arial', title_font_size, 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        title_label.pack()

        # Основной контент
        self.content_frame = tk.Frame(main_frame, bg=self.theme.window_bg)
        self.content_frame.pack(fill=tk.BOTH, expand=True)
        self.content_frame.option_add("*TCombobox*Listbox*Font", tk.font.Font(family="Arial", size=12))

        self.content_frame.option_add("*TCombobox*Listbox.background", self.theme.header)
        self.content_frame.option_add("*TCombobox*Listbox.selectBackground", self.theme.active)

        self.content_frame.option_add("*TCombobox*Listbox.foreground", self.theme.header_text)
        self.content_frame.option_add("*TCombobox*Listbox.selectForeground", self.theme.header_text)

        #self.content_frame.option_add("*TCombobox*Listbox.padding", (5, 3, 5, 3))

        style = ttk.Style()
        style.theme_use('clam')

        # Настройка стиля для основного виджета Combobox
        style.configure('Custom.TCombobox',
                        #background="#FFFF00",  # Цвет квадратика по умолчанию
                        foreground=self.theme.header_text,  # Цвет текста
                        fieldbackground=self.theme.active,  # Цвет фона области текста
                        selectbackground=self.theme.active,  # Цвет фона выделенного текста
                        selectforeground=self.theme.header_text,  # Цвет выделенного текста
                        arrowsize=self.scale(20),
                        #arrowcolor=self.theme.header_text,
                        borderwidth=1,
                        relief='flat',
                        padding=(self.scale(5), self.scale(3), self.scale(3), self.scale(3))  # Отступы внутри поля
                        )

        # Настройка стрелки (кнопки раскрытия)
        style.map('Custom.TCombobox',
                  background=[('active', self.theme.active), ('readonly', self.theme.main)], # цвет квадратика [(при наведении мышки), (по умолчанию)]
                  fieldbackground=[('readonly', self.theme.active)], # цвет полоски с текстом
                  foreground=[('disabled', self.theme.header_text)], # цвет текста в полоске
                  arrowcolor=[('pressed', self.theme.header_text), ('active', self.theme.header_text), ('!disabled', self.theme.header)],
                  )


        ################################################################################################################
        # Левая панель - настройки
        ################################################################################################################
        self.left_panel = tk.Frame(self.content_frame, bg=self.theme.window_bg, width=panel_width)
        self.left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, self.scale(10)))
        self.left_panel.pack_propagate(False)

        # Управление параметрами камеры
        self.params_frame = tk.LabelFrame(self.left_panel, text="🎛️ Параметры камеры", font=('Arial', label_font_size, 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        self.params_frame.pack(fill=tk.BOTH, expand=True, pady=(0, self.scale(20)))

        self.__create_params_controls()

        # Кнопка загрузки параметров по умолчанию
        btn_font_size = self.scale_font(13)
        default_btn = tk.Button(self.params_frame, text="🔄 Сброс к умолчанию", bg='#FF9800', fg='white', font=('Arial', btn_font_size, 'bold'), relief=tk.RAISED, bd=2, cursor='hand2')
        default_btn.place(x=self.scale(10), y=self.scale(860), width=self.scale(256), height=self.scale(40))

        ################################################################################################################
        # Средняя панель - видео
        ################################################################################################################
        middle_panel = tk.Frame(self.content_frame, bg=self.theme.window_bg)
        middle_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 0), pady=(self.scale(10), self.scale(20)))

        # Видео дисплей
        self.video_container = tk.Frame(middle_panel, bg=self.theme.header, width=self.scale(1280), height=self.scale(870), relief=tk.GROOVE, bd=3)
        self.video_container.pack(side='top', anchor='n',fill=tk.BOTH, expand=True)
        self.video_container.pack_propagate(False)
        video_label_font_size = self.scale_font(250)
        self.video_label = tk.Label(self.video_container, text="📹", font=('Arial', video_label_font_size), fg=self.theme.header_text, bg=self.theme.header, width=self.scale(70), height=self.scale(25))
        self.video_label.pack(expand=True, fill=tk.BOTH, padx=(0,0), pady=(0,0))
        
        # Привязка событий мыши для перетаскивания изображения
        self.video_label.bind("<Button-1>", self.start_drag)
        self.video_label.bind("<B1-Motion>", self.drag)
        self.video_label.bind("<ButtonRelease-1>", self.stop_drag)
        # Привязка колесика мыши для масштабирования (Windows и Linux)
        self.video_label.bind("<MouseWheel>", self.on_mousewheel)
        # Linux: Button-4 (вверх) и Button-5 (вниз)
        self.video_label.bind("<Button-4>", self.on_mousewheel_linux_up)
        self.video_label.bind("<Button-5>", self.on_mousewheel_linux_down)

        self.current_focus = 512
        self.FOCUS_FRAME = tk.Frame(middle_panel, bg=self.theme.window_bg, relief=tk.SUNKEN, bd=3)
        self.FOCUS_FRAME.pack(side='bottom', anchor='s', fill='x', expand=True, pady=(0, 0), padx=(0, 0))
        self.FRAME_FOCUS = tk.Frame(self.FOCUS_FRAME, width=800, bg=self.theme.window_bg)
        self.FRAME_FOCUS.pack(anchor='n', side='bottom', fill='x', expand=True, padx=(0, 0), pady=(0, 0), ipady=0)
        self.BTN_FOCUS_MINUS = tk.Button(self.FRAME_FOCUS, background='#0a0a0a', border=0, font=('Arial', 14, 'bold'), foreground='#888888', text="➖", command=lambda : self.commands['__decrease_focus_click'](self.camera_index))
        self.BTN_FOCUS_MINUS.pack(anchor='nw', side='left', fill='x', expand=False, padx=(10, 10), pady=(0, 10), ipady=0)
        self.SCALE_FOCUS = ttk.Scale(self.FRAME_FOCUS, orient='horizontal', length=700, from_=1.0, to=1000.0, value=500, command=lambda e, : self.commands['__on_focus_change'](self.camera_index, e))
        self.SCALE_FOCUS.pack(anchor='center', side='left', fill='x', expand=True, padx=0, pady=(0, 10), ipady=0)
        self.BTN_FOCUS_PLUS = tk.Button(self.FRAME_FOCUS, background='#0a0a0a', border=0, font=('Arial', 14, 'bold'), foreground='#888888', text="➕", command=lambda : self.commands['__increase_focus_click'](self.camera_index))
        self.BTN_FOCUS_PLUS.pack(anchor='ne', side='right', fill='x', expand=False, padx=(10, 10), pady=(0, 10), ipady=0)
        # Создаем фрейм для отображения значения над ползунком
        self.FOCUS_VALUE_FRAME = tk.Frame(self.FOCUS_FRAME, bg=self.theme.window_bg)
        self.FOCUS_VALUE_FRAME.pack(side='bottom', fill='x', expand=False, pady=(0, 0))
        # Создаем лейбл для отображения текущего значения
        self.FOCUS_LABEL = tk.Label(self.FOCUS_VALUE_FRAME, text=str(self.current_focus), bg=self.theme.window_bg, fg='#888888', font=('Arial', 12, 'bold'))
        self.FOCUS_LABEL.pack(anchor='n', side='top', fill='x', expand=False, padx=(0, 0), pady=(0, 0), ipady=0)

        middle_panel_2 = tk.Frame(self.content_frame, bg=self.theme.window_bg, relief=tk.SUNKEN, bd=3)
        middle_panel_2.pack(side='left', fill='y', anchor='ne', expand=True, padx=(10, 0), pady=(10,20))
        self.BTN_ZOOM_PLUS = tk.Button(middle_panel_2, background='#0a0a0a', border=0, font=('Arial', 14, 'bold'), foreground='#888888', text="➕", command=self.zoom_in)
        self.BTN_ZOOM_PLUS.pack(anchor='ne', side='top', fill='y', expand=False, padx=(10, 10), pady=(10, 10), ipady=0)
        
        # Фрейм для ползунка и метки значения
        zoom_slider_frame = tk.Frame(middle_panel_2, bg=self.theme.window_bg)
        zoom_slider_frame.pack(side='top', fill='y', expand=True, padx=(10, 10), pady=(0, 0))
        
        # Метка для отображения значения масштаба (сверху от ползунка)
        self.ZOOM_LABEL = tk.Label(zoom_slider_frame, text=f'{self.scale_factor:.2f}x', bg=self.theme.window_bg, fg=self.theme.header, font=('Arial', self.scale(10), 'bold'))
        self.ZOOM_LABEL.pack(side='top', fill='x', expand=False, pady=(5, 0))
        
        # Ползунок с обратным направлением (снизу вверх)
        # value=10 соответствует масштабу 1.0 (внизу ползунка)
        self.SCALE_ZOOM = ttk.Scale(zoom_slider_frame, orient='vertical', length=680, from_=1.0, to=5.0, value=5, command=self.on_zoom_scale_changed)
        self.SCALE_ZOOM.pack(anchor='center', side='top', fill='y', expand=True, padx=0, pady=(0, 0))
        
        self.BTN_ZOOM_MINUS = tk.Button(middle_panel_2, background='#0a0a0a', border=0, font=('Arial', 14, 'bold'), foreground='#888888', text="➖", command=self.zoom_out)
        self.BTN_ZOOM_MINUS.pack(anchor='ne', side='bottom', fill='y', expand=False, padx=(10, 10), pady=(10, 10), ipady=0)

        try:
            self.SCALE_ZOOM.set(6.0 - float(self.scale_factor))
            self.update_zoom_label()
        except Exception:
            pass




        ################################################################################################################
        # Правая панель - управление
        ################################################################################################################

        right_panel = tk.Frame(self.content_frame, bg=self.theme.window_bg, width=self.scale(230))
        right_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        right_panel.pack_propagate(False)

        # ===============================================================================================================

        # Управление камерой
        control_frame = tk.LabelFrame(right_panel, text="⚙️ Управление", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        control_frame.pack(fill=tk.X, pady=(0, self.scale(15)))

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
        self.camera_combo.grid(row=0, column=1, pady=(0, 2))
        self.camera_combo.bind("<<ComboboxSelected>>", self.on_camera_selected)

        # Кнопка обновления списка камер
        #refresh_btn = tk.Button(cam_panel, text="🔄", fg=self.theme.header, bg=self.theme.window_bg, font=('Arial', 6, 'bold'), height=1)
        #refresh_btn.grid(row=0, column=2, padx=(self.scale(10), 0), sticky=tk.E)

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
        self.camera_btn = tk.Button(control_frame, text="📹 Включить", command=self.toggle_camera, bg=self.theme.info, fg=self.theme.header_text, activebackground='#45a049', **button_style)
        self.camera_btn.pack(pady=5, padx=10, fill=tk.X)

        # ==============================================================================================================

        # Информация о камере
        info_frame = tk.LabelFrame(right_panel, text="ℹ️ Информация", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        info_frame.pack(fill=tk.X, pady=(0, self.scale(15)))

        self.info_text = tk.Text(info_frame, height=3, width=35, fg=self.theme.window_bg, bg=self.theme.header, font=('Consolas', self.scale(9)), relief=tk.FLAT, state=tk.DISABLED)
        self.info_text.pack(padx=10, pady=10)

        # ==============================================================================================================

        # Управление записью
        record_frame = tk.LabelFrame(right_panel, text="🎥 Запись / Снимки", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        record_frame.pack(fill=tk.X, pady=(0, self.scale(15)))

        # Кнопка съемки фото
        self.photo_btn = tk.Button(record_frame, text="📸 Сделать фото", command=self.take_photo, bg='#2196F3', fg='white', activebackground='#1976D2', **button_style)
        self.photo_btn.pack(pady=(self.scale(10), self.scale(5)), padx=self.scale(10), fill=tk.X)

        # Кнопка записи видео
        self.record_btn = tk.Button(record_frame, text="🔴 Начать запись", bg=self.theme.danger, fg=self.theme.header_text, activebackground='#d32f2f', **button_style)
        self.record_btn.pack(pady=self.scale(5), padx=self.scale(10), fill=tk.X)

        # Кнопка остановки записи
        self.stop_btn = tk.Button(record_frame, text="⏹ Остановить", bg='#00FF00', fg='white', activebackground='#F57C00', **button_style)
        self.stop_btn.pack(pady=self.scale(5), padx=self.scale(10), fill=tk.X)

        # Кнопка открыть записи и фото
        self.explorer_btn = tk.Button(record_frame, text="📂 Открыть", bg='#FF9800', fg='white', activebackground='#F57C00', **button_style)
        self.explorer_btn.pack(pady=(self.scale(5), self.scale(10)), padx=self.scale(10), fill=tk.X)

        # Кнопка открыть папку с фото
        self.photo_explorer_btn = tk.Button(record_frame, text="📸 Открыть фото", bg='#9C27B0', fg='white', activebackground='#7B1FA2', **button_style)
        # self.photo_explorer_btn.pack(pady=self.scale(5), padx=self.scale(10), fill=tk.X)

        # ==============================================================================================================

        # Статус записи
        status_frame = tk.LabelFrame(right_panel, text="📺 Статус", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        status_frame.pack(fill=tk.X, pady=(0, self.scale(15)))

        # Индикатор записи
        self.recording_indicator = tk.Label(status_frame, text="", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        self.recording_indicator.pack(pady=self.scale(5))

        # Таймер записи
        self.timer_label = tk.Label(status_frame, text="", font=('Arial', self.scale(14)), fg=self.theme.header, bg=self.theme.window_bg)
        self.timer_label.pack(pady=self.scale(5))

        # Информация о FPS
        self.fps_label = tk.Label(status_frame, text="", font=('Arial', self.scale(12)), fg=self.theme.header, bg=self.theme.window_bg)
        self.fps_label.pack(pady=self.scale(5))

        # Качество синхронизации
        self.sync_label = tk.Label(status_frame, text="", font=('Arial', self.scale(10)), fg=self.theme.header, bg=self.theme.window_bg)
        self.sync_label.pack(pady=self.scale(5))

        # Статус
        self.status_label = tk.Label(status_frame, text="Готов к работе", font=('Arial', self.scale(10)), fg=self.theme.header, bg=self.theme.window_bg)
        self.status_label.pack(pady=self.scale(5))

        # Прогресс бар записи
        self.progress_bar = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress_bar.pack(fill=tk.X, padx=self.scale(10), pady=self.scale(5))

        # ==============================================================================================================

        # Освещение
        led_frame = tk.LabelFrame(right_panel, text="💡 Освещение", font=('Arial', self.scale(16), 'bold'), fg=self.theme.header, bg=self.theme.window_bg)
        led_frame.pack(fill=tk.X, pady=(0, 0))

        # Кнопка открыть записи и фото
        self.led_btn = tk.Button(led_frame, text="💡 Выключено", command=self.toggle_led, bg='#555555', fg='#cccccc', activebackground='#00ff00', **button_style)
        self.led_btn.pack(pady=self.scale(5), padx=self.scale(10), fill=tk.X)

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
            fg=self.theme.header, #self.theme.header,
            font=("Arial", self.scale(10), "bold"),
            justify="center"
        )
        label.place(x=x, y=y - self.scale(17), width=self.scale(256))

        # Ползунок
        scale = tk.Scale(
            parent,
            from_=from_val,
            to=to_val,
            length=250,
            width=10,
            orient=tk.HORIZONTAL,
            command=lambda e, : command_func(self.camera_index, e),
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
    # МАСШТАБИРОВАНИЕ КАДРОВ ===========================================================================================
    # ==================================================================================================================

    def start_drag(self, event):
        """Начинает перетаскивание"""
        if self.scale_factor > 1.0:  # Перетаскивание только при увеличении
            self.is_dragging = True
            self.drag_start_x = event.x
            self.drag_start_y = event.y
            self.video_label.config(cursor="hand2")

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
        self.video_label.config(cursor="")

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

        #self.commands['__save_camera_params'](params)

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
                self.record_btn.config(text="▶️ Продолжить", bg='#4CAF50')
            else:
                self.record_btn.config(text="⏸ Пауза", bg='#FFFF00', fg='#1a1a1a')

            self.stop_btn.config(state=tk.NORMAL)
            self.explorer_btn.config(state=tk.DISABLED)
            self.photo_explorer_btn.config(state=tk.DISABLED)
            self.stop_btn.config(bg='#f44336')
        else:
            self.record_btn.config(text="🔴 Начать запись", bg='#f44336', fg='#ffffff')
            self.stop_btn.config(bg='#00FF00')
            self.stop_btn.config(state=tk.DISABLED)
            self.explorer_btn.config(state=tk.NORMAL)
            self.photo_explorer_btn.config(state=tk.NORMAL)

        if not self.is_camera_on:
            self.stop_btn.config(state=tk.DISABLED)

        if self.is_led_on:
            self.led_btn.config(text="💡 Включено", bg='#ffffff', fg='#222222')
        else:
            self.led_btn.config(text="❌ Выключено", bg='#555555', fg='#cccccc')

    # очистка параметров камеры
    def clear_camera_params(self):
        """Очистка параметров камеры при ошибке"""
        self.resolution_combo['values'] = []
        self.format_combo['values'] = []
        self.fps_combo['values'] = []
        self.resolution_combo.set("")
        self.format_combo.set("")
        self.fps_combo.set("")

    # Включение/выключение подсветки
    def toggle_led(self):
        """Включение/выключение подсветки"""
        if not self.is_led_on:
            self.is_led_on = True
        else:
            self.is_led_on = False
        self.update_button_states()

    # снимок
    def take_photo(self):
        """Съемка фото"""
        if not self.is_camera_on:
            return
        self.commands['__make_snapshot'](num_shots=7)

    # получение списка доступных камер
    def get_cameras(self):
        """Обновление списка доступных камер"""
        print("🔄 Обновление списка камер...")
        cameras = self.commands['__get_cameras']()
        if cameras:
            camera_names = [f"Камера {i}" for i in cameras]
            #camera_names = [f"Камера {i} ({self.v4l2_devices.get(i, {}).get('name', 'Unknown')})" for i in cameras]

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

            #if str(self.format_combo.get()) ==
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
            #self.save_camera_modes()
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
            self.SCALE_ZOOM.set(10.0)  # Устанавливаем вниз (значение 1.0 после конвертации)
            self.update_zoom_label()

            self.camera_btn.config(text="📹 Выключить", bg=self.theme.danger)
            self.status_label.config(text="Камера включена")
            self.sync_label.config(text="Готов к записи")
            self.update_button_states()
            self.progress_bar.start()
        else:
            self.is_camera_on = False
            self.camera_btn.config(text="📹 Включить", bg=self.theme.info)
            self.status_label.config(text="Камера выключена")
            self.fps_label.config(text="")
            self.sync_label.config(text="")
            #self.video_label.config(text="📹", image="", bg='#0a0a0a')
            self.update_button_states()
            self.progress_bar.stop()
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

    #
    def __fit_rectangle(self, width1, height1, width2, height2):
        """
        Рассчитывает параметры для вписывания второго прямоугольника в первый с сохранением пропорций.

        Параметры:
        width1, height1 (float): Ширина и высота первого (внешнего) прямоугольника.
        width2, height2 (float): Ширина и высота второго (внутреннего) прямоугольника.

        Возвращает:
        tuple: Кортеж из трех элементов:
            - (new_width, new_height): Новые размеры второго прямоугольника после масштабирования.
            - (h_margin, v_margin): Горизонтальный и вертикальный отступы для центрирования.
            - scale: Коэффициент масштабирования.
        """
        # Обработка невалидных размеров
        if width1 <= 0 or height1 <= 0 or width2 <= 0 or height2 <= 0:
            new_width = new_height = 0.0
            h_margin = width1 / 2 if width1 > 0 else 0.0
            v_margin = height1 / 2 if height1 > 0 else 0.0
            scale = 0.0
            return (new_width, new_height), (h_margin, v_margin), scale

        # Рассчет коэффициента масштабирования
        scale = min(width1 / width2, height1 / height2)

        # Новые размеры второго прямоугольника
        new_width = width2 * scale
        new_height = height2 * scale

        # Расчет отступов для центрирования
        h_margin = (width1 - new_width) / 2
        v_margin = (height1 - new_height) / 2

        return (int(new_width), int(new_height)), (int(h_margin), int(v_margin)), scale


