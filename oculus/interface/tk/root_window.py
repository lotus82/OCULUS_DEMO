"""
Главное окно приложения OCULUS (контейнер и каркас UI).
"""
import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont
from PIL import ImageFont
from PIL.ImageOps import expand
from interface.tk.ui_scaling import ScalingManager
from interface.tk.ui_theme import ui_theme
import os


class RootWindow:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return RootWindow.instance

    def __init__(self, *args, **kwargs):
        self.master = kwargs['master']
        self.theme = kwargs['theme']
        self.master.configure(bg=self.theme.window_bg)
        self.commands = kwargs['commands']
        self.images = kwargs['images']
        self.pixel = tk.PhotoImage(width=1, height=1)
        self.scale_factor = 1.0
        # Инициализация системы масштабирования
        ScalingManager.initialize(self.master)
        
        # Получаем функции масштабирования для удобства
        self.scale = ScalingManager.scale
        self.scale_font = ScalingManager.scale_font_size

        # Переменные для масштабирования и позиционирования
        self.scale_factor = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.is_dragging = False
        
        # Масштабированные базовые размеры
        self.btn_size = self.scale(60)
        self.btn_padx = self.scale(10)
        self.btn_pady = self.scale(10)
        # Размер шрифта для эмодзи в кнопках (пропорционален размеру кнопки)
        self.btn_emoji_font_size = self.scale_font(40)
        # Обновляем размер emoji шрифта в соответствии с масштабированием
        if hasattr(self, 'emoji_font'):
            self.emoji_font.configure(size=self.btn_emoji_font_size)
        # ==============================================================================================================
        # -----------------------------------МЕНЮ-----------------------------------------------------------------------
        # ==============================================================================================================
        #self.menubar = tk.Menu(self.master)
        #self.fileMenu = tk.Menu(self.master, tearoff=0)
        #self.fileMenu.add_command(label="Выход", command=self.commands['on_exit'])
        #self.inspectionMenu = tk.Menu(self.master, tearoff=0)
        #self.inspectionMenu.add_command(label="Новое обследование", command=partial(self.new_inspect_win))
        #self.settingsMenu = tk.Menu(self.master, tearoff=0)
        #self.settingsMenu.add_command(label="Камеры", command=partial(self.settings_cams_win))
        #self.settingsMenu.add_command(label="Осветители", command=partial(self.settings_leds_win))
        #self.helpMenu = tk.Menu(self.master, tearoff=0)
        #self.helpMenu.add_command(label="О программе")
        #self.menubar.add_cascade(label="ФАЙЛ", menu=self.fileMenu)
        #self.menubar.add_cascade(label="ОБСЛЕДОВАНИЕ", menu=self.inspectionMenu)
        #self.menubar.add_cascade(label="НАСТРОЙКИ", menu=self.settingsMenu)
        #self.menubar.add_cascade(label="СПРАВКА", menu=self.helpMenu)
        #self.master.config(menu=self.menubar)
        #self.pack(fill="both", expand=True)


        # ==============================================================================================================
        # ----------------------------ВЕРХНИЕ ЭЛЕМЕНТЫ------------------------------------------------------------------
        # ==============================================================================================================
        self.TOP_FRAME = tk.Frame(self.master)
        self.TOP_FRAME.pack(side="top", fill="x", expand=False)
        self.TOP_FRAME.configure(background=self.theme.top_bg)

        self.label_info_1_text = tk.StringVar()
        self.label_info_1_text.set(f"СЕРВЕР: ...ожидание ответа")
        #self.label_info_1 = tk.Label(self.TOP_FRAME, textvariable=self.label_info_1_text, fg="#fff", bg="#777", font=("Arial", 14, ""), anchor='w')
        #self.label_info_1.pack(side="top", fill="both", padx=115, pady=0, expand=True)

        # надпись для отображения информации
        self.label_info_2_text = tk.StringVar()
        self.label_info_2_text.set(" ◉ Не авторизовано")
        font_size = self.scale_font(14)
        #self.label_info_2 = tk.Label(self.TOP_FRAME, textvariable=self.label_info_2_text, fg="#fff", bg="#1a1a1a", font=("Arial", font_size, ""), anchor='w')
        #self.label_info_2.pack(side="top", fill="both", padx=self.scale(115), pady=0, expand=True)

        self.label_info_3_text = tk.StringVar()
        self.label_info_3_text.set(" ☛ Выполните авторизацию")
        #self.label_info_3 = tk.Label(self.TOP_FRAME, textvariable=self.label_info_3_text, fg="#000", bg="#ddd", font=("Arial", font_size, ""), anchor='w')
        #self.label_info_3.pack(side="bottom", fill="both", padx=self.scale(115), pady=0, expand=True)


        # ==============================================================================================================
        # ----------------------------СРЕДНИЕ (ПО ВЕРТИКАЛИ) ЭЛЕМЕНТЫ---------------------------------------------------
        # ==============================================================================================================
        self.MIDDLE_FRAME = tk.Frame(self.master)
        self.MIDDLE_FRAME.pack(side="top", fill="both", expand=False, padx=0, pady=(self.btn_pady * 2, 0), ipady=0)
        self.MIDDLE_FRAME.configure(background=self.theme.window_bg)



        # =============================ЛЕВЫЙ ФРЕЙМ======================================================================

        # ----------------------------кнопки видеопотка-----------------------------------------------------------------
        self.M_FRAME_1_1 = tk.Frame(self.MIDDLE_FRAME, width=self.btn_size)
        self.M_FRAME_1_1.pack(anchor='e', side="left", fill="both", expand=True, padx=self.btn_padx, pady=(self.scale(18), 0), ipady=0)
        self.M_FRAME_1_1.configure(background=self.theme.window_bg)
        self.M_FRAME_1_1.pack_propagate(False)
        # кнопка "ЛОГИН"
        self.BTN_LOGIN = tk.Button(self.M_FRAME_1_1, text=self.theme.button_texts["login"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, compound="c")
        self.BTN_LOGIN.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.BTN_LOGIN.bind('<Button-1>', lambda e, mode="login": self.commands['__login_click'](e, ))
        self.BTN_LOGIN.setvar('flag_login', False)
        self.theme.style_button(self.BTN_LOGIN, kind="free")
        self.BTN_LOGIN.configure(width=self.btn_size)

        print(f'ширина и высота BTN_LOGIN {self.BTN_LOGIN.winfo_width()} x {self.BTN_LOGIN.winfo_height()}')
        # кнопка "ДЕМО" 🎬
        self.BTN_DEMO = tk.Button(self.M_FRAME_1_1, bg="#2a2a2a", text=self.theme.button_texts["demo"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', state="disabled", compound="c")
        #self.BTN_DEMO.pack(anchor='n', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        #self.BTN_DEMO.bind('<Button-1>', lambda e, mode="demo": self.commands['__demo_click'](e, ))
        self.BTN_DEMO.setvar('flag_demo', False)
        self.theme.style_button(self.BTN_DEMO, kind="secondary")
        # кнопка "РУЧНОЙ РЕЖИМ"
        self.BTN_MANUAL = tk.Button(self.M_FRAME_1_1, bg="#2a2a2a", text=self.theme.button_texts["manual"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        #self.BTN_MANUAL.pack(anchor='n', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        self.BTN_MANUAL.bind('<Button-1>', lambda e, mode="manual": self.commands['__manual_click'](e, ))
        self.BTN_MANUAL.setvar('flag_manual', False)
        self.theme.style_button(self.BTN_MANUAL, kind="secondary")
        # кнопка "ОБСЛЕДОВАНИЯ"
        self.BTN_INSPECTIONS = tk.Button(self.M_FRAME_1_1, bg="#2a2a2a", text=self.theme.button_texts["inspections"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        #self.BTN_INSPECTIONS.pack(anchor='n', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        self.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="inspections": self.commands['__inspections_click'](e, ))
        self.BTN_INSPECTIONS.setvar('flag_inspections', False)
        #self.theme.style_button(self.BTN_INSPECTIONS, kind="primary")
        # кнопка "НАСТРОЙКИ"
        self.BTN_SETTINGS = tk.Button(self.M_FRAME_1_1, bg=self.theme.main, text=self.theme.button_texts["settings"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        #self.BTN_SETTINGS.pack(anchor='n', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        self.BTN_SETTINGS.bind('<Button-1>', lambda e, mode="settings": self.commands['__settings_click'](e, ))
        self.BTN_SETTINGS.setvar('flag_settings', False)
        #self.theme.style_button(self.BTN_SETTINGS, kind="secondary")
        # кнопка "ДАТАСЕТ"
        self.BTN_DATASET = tk.Button(self.M_FRAME_1_1, bg=self.theme.main, text=self.theme.button_texts["dataset"],
                                      image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3,
                                      relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff',
                                      compound="c")
        # self.BTN_DATASET.pack(anchor='n', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        self.BTN_DATASET.bind('<Button-1>', lambda e, mode="dataset": self.commands['__dataset_click'](e, ))
        self.BTN_DATASET.setvar('flag_dataset', False)
        # кнопка "ВЫХОД"
        self.BTN_EXIT = tk.Button(self.M_FRAME_1_1, bg="#2a2a2a", text=self.theme.button_texts["exit"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        self.BTN_EXIT.pack(anchor='s', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
        self.BTN_EXIT.bind('<Button-1>', lambda e, mode="exit": self.commands['__exit_click'](e, ))
        self.BTN_EXIT.setvar('flag_exit', False)
        self.theme.style_button(self.BTN_EXIT, kind="danger")
        # ----------------------------панель правого глаза (располагается слева)----------------------------------------
        label_font_size = self.scale_font(24)
        focus_font_size = self.scale_font(12)
        focus_btn_font_size = self.scale_font(12)
        panel_font_size = self.scale_font(250)
        panel_mini_font_size = self.scale_font(150)
        
        self.M_FRAME_1 = tk.LabelFrame(self.MIDDLE_FRAME, text=' ПРАВЫЙ ГЛАЗ (OD) 👁 ', labelanchor=tk.NE, font=('Arial', label_font_size, 'bold'), fg=self.theme.header, bg=self.theme.window_bg, bd=3)
        self.M_FRAME_1.pack(side="left", fill="both", expand=False, padx=0, pady=(0, 0), ipady=0)
        self.FRAME_VIDEO_R = tk.Frame(self.M_FRAME_1, width=self.scale(800), height=self.scale(600), bg=self.theme.window_bg)
        self.FRAME_VIDEO_R.pack(anchor='n', side='top', fill='both', expand=True, padx=(0, 0), pady=(self.scale(10), 0), ipady=0)
        self.FRAME_VIDEO_R.pack_propagate(False)
        self.PANEL_R = tk.Label(self.FRAME_VIDEO_R, font=('Arial', panel_font_size), fg=self.theme.main, bg=self.theme.header, relief=tk.FLAT)
        self.PANEL_R.pack(anchor='n', side='top', fill='both', expand=True, padx=(0, 0), pady=(0, 0), ipady=0)
        # Привязка событий мыши для перетаскивания изображения
        self.PANEL_R.bind("<Button-1>", lambda event, arg='left': self.start_drag(event, arg))
        self.PANEL_R.bind("<B1-Motion>", lambda event, arg='left': self.drag(event, arg))
        self.PANEL_R.bind("<ButtonRelease-1>", lambda event, arg='left': self.stop_drag(event, arg))
        # Привязка колесика мыши для масштабирования (Windows и Linux)
        self.PANEL_R.bind("<MouseWheel>", lambda event, arg='left': self.on_mousewheel(event, arg))
        # Linux: Button-4 (вверх) и Button-5 (вниз)
        self.PANEL_R.bind("<Button-4>", lambda event, arg='left': self.on_mousewheel_linux_up(event, arg))
        self.PANEL_R.bind("<Button-5>", lambda event, arg='left': self.on_mousewheel_linux_down(event, arg))

        self.current_focus_right = 512

        self.FOCUS_FRAME_R = tk.Frame(self.M_FRAME_1, bg=self.theme.window_bg)
        #self.FOCUS_FRAME_R.pack(side='top', fill='both', expand=False, pady=(0, 0))
        # Создаем фрейм для отображения значения над ползунком
        self.FOCUS_VALUE_FRAME_R = tk.Frame(self.FOCUS_FRAME_R, bg=self.theme.window_bg)
        self.FOCUS_VALUE_FRAME_R.pack(side='top', fill='both', expand=False, pady=(0, 0))
        # Создаем лейбл для отображения текущего значения
        self.FOCUS_LABEL_R = tk.Label(self.FOCUS_VALUE_FRAME_R, text=str(self.current_focus_right), bg=self.theme.window_bg, fg=self.theme.header, font=('Arial', focus_font_size, 'bold'))
        self.FOCUS_LABEL_R.pack(anchor='s', side='top', fill='x', expand=False, padx=(0, 0), pady=(0, 0), ipady=0)
        #self.FOCUS_LABEL_R.place(x=self.scale(50), y=0)

        self.FRAME_FOCUS_R = tk.Frame(self.FOCUS_FRAME_R, bg=self.theme.window_bg)
        self.FRAME_FOCUS_R.pack(anchor='n', side='top', fill='x', expand=False, padx=(0, 0), pady=(0, 0), ipady=0)

        self.BTN_FOCUS_MINUS_R = tk.Button(self.FRAME_FOCUS_R, bg=self.theme.header, border=0, font=('Arial', focus_btn_font_size, 'bold'), fg=self.theme.header_text, text="➖", image=self.pixel, height=self.scale(12), width=self.scale(12), compound="c", command = lambda eye="right": self.commands['__decrease_focus_click'](eye))
        self.BTN_FOCUS_MINUS_R.pack(anchor='sw', side='left', fill='x', expand=False, padx=(0, self.scale(10)), pady=(0, 0), ipady=0)
        self.SCALE_FOCUS_R = ttk.Scale(self.FRAME_FOCUS_R, orient='horizontal', from_=0.0, to=1023.0, value=512, command = lambda e, eye="right": self.commands['__on_focus_change'](eye, e))
        self.SCALE_FOCUS_R.pack(anchor='sw', side='left', fill='x', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.BTN_FOCUS_PLUS_R = tk.Button(self.FRAME_FOCUS_R, bg=self.theme.header, border=0, font=('Arial', focus_btn_font_size, 'bold'), fg=self.theme.header_text, text="➕", image=self.pixel, height=self.scale(12), width=self.scale(12), compound="c", command = lambda eye="right": self.commands['__increase_focus_click'](eye))
        self.BTN_FOCUS_PLUS_R.pack(anchor='se', side='right', fill='x', expand=False, padx=(self.scale(10), 0), pady=(0, 0), ipady=0)


        # =============================СРЕДНИЙ ФРЕЙМ=====================================================================

        self.M_FRAME_2 = tk.Frame(self.MIDDLE_FRAME, width=self.btn_size)
        self.M_FRAME_2.pack(anchor='e', side="left", fill="both", expand=True, padx=self.btn_padx, pady=(self.scale(18), 0), ipady=0)
        self.M_FRAME_2.configure(background=self.theme.window_bg)
        self.M_FRAME_2.pack_propagate(False)
        # кнопка "ЗАПОЛНИТЕЛЬ"
        self.BTN_FILL = tk.Frame(self.M_FRAME_2,  bg=self.theme.window_bg, border=3, height=self.btn_size, width=self.btn_size, relief=tk.FLAT)
        #self.BTN_FILL = tk.Button(self.M_FRAME_2, bg=self.theme.window_bg, text=' ', image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, borderwidth=0, height=self.btn_size, width=self.btn_size, fg=self.theme.window_bg, compound="c")
        self.BTN_FILL.pack(anchor='n', side='top', fill='none', expand=True, padx=(self.btn_padx, self.btn_padx), pady=(0, 0), ipady=0)
        self.BTN_FILL.pack_propagate(False)
        #label_fill = tk.Label(self.BTN_FILL, text=' ')
        #label_fill.pack(anchor='n', side='top', fill='both', expand=True)
        # кнопка "КАМЕРА"
        self.BTN_CAM = tk.Button(self.M_FRAME_2, text=self.theme.button_texts["cam"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        #self.BTN_CAM.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.BTN_CAM.bind('<Button-1>', lambda e, mode="cam": self.commands['__cam_click'](e, ))
        self.BTN_CAM.setvar('flag_cam', False)
        #self.theme.style_button(self.BTN_CAM, kind="free")

        # кнопка "УРОВЕНЬ ПОКРАСНЕНИЯ"
        self.BTN_REDNESS = tk.Button(self.M_FRAME_2, text=self.theme.button_texts["redness"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        # self.BTN_REDNESS.pack(anchor='n', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        self.BTN_REDNESS.bind('<Button-1>', lambda e, mode="redness": self.commands['__redness_click'](e, ))
        self.BTN_REDNESS.setvar('flag_redness', False)
        #self.theme.style_button(self.BTN_REDNESS, kind="secondary")
        # кнопка "ЗРАЧКОВЫЕ РЕАКЦИИ"
        self.BTN_PUPIL = tk.Button(self.M_FRAME_2, bg="#2a2a2a", text=self.theme.button_texts["pupil"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        # self.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        self.BTN_PUPIL.bind('<Button-1>', lambda e, mode="pupil": self.commands['__pupilometry_click'](e, ))
        self.BTN_PUPIL.setvar('flag_pupil', False)
        #self.theme.style_button(self.BTN_PUPIL, kind="secondary")
        # кнопка "НИСТАГМ"
        self.BTN_NYSTAGMUS = tk.Button(self.M_FRAME_2, bg="#2a2a2a", text=self.theme.button_texts["nystagmus"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', state='disabled', compound="c")
        # self.BTN_NYSTAGMUS.pack(anchor='n', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        self.BTN_NYSTAGMUS.bind('<Button-1>', lambda e, mode="nistagm": self.commands['__nystagmus_click'](e, ))
        self.BTN_NYSTAGMUS.setvar('flag_nystagmus', False)
        self.theme.style_button(self.BTN_NYSTAGMUS, kind="secondary")
        #self.theme.update_state(self.BTN_NYSTAGMUS, kind="secondary", enabled=False, active=False)
        # кнопка "ОБЪЕМ ДВИЖЕНИЯ ГЛАЗ"
        self.BTN_ODG = tk.Button(self.M_FRAME_2, bg="#2a2a2a", text=self.theme.button_texts["odg"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        # self.BTN_ODG.pack(anchor='n', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        self.BTN_ODG.bind('<Button-1>', lambda e, mode="odg": self.commands['__odg_click'](e, ))
        self.BTN_ODG.setvar('flag_odg', False)
        #self.theme.style_button(self.BTN_ODG, kind="secondary")
        # кнопка "ПРЕРВАТЬ ОБСЛЕДОВАНИЕ"
        self.BTN_BREAK = tk.Button(self.M_FRAME_2, bg="#2a2a2a", text=self.theme.button_texts["break"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        # self.BTN_BREAK.pack(anchor='s', side='top', fill='none', expand=False, padx=(self.btn_padx, self.btn_padx), pady=(self.btn_pady, 0), ipady=0)
        self.BTN_BREAK.bind('<Button-1>', lambda e, mode="break": self.commands['__break_click'](e, ))
        self.BTN_BREAK.setvar('flag_break', False)
        self.theme.style_button(self.BTN_BREAK, kind="danger")





        # =============================ПРАВЫЙ ФРЕЙМ=====================================================================

        self.M_FRAME_3 = tk.LabelFrame(self.MIDDLE_FRAME, text=' 👁 ЛЕВЫЙ ГЛАЗ (OS) ', font=('Arial', label_font_size, 'bold'), fg=self.theme.header, bg=self.theme.window_bg, relief=tk.GROOVE, bd=3)
        self.M_FRAME_3.pack(side="left", fill="both", expand=False, padx=0, pady=(0, 0), ipady=0)
        # ----------------------------панель левого глаза (располагается справа)----------------------------------------
        self.FRAME_VIDEO_L = tk.Frame(self.M_FRAME_3, width=self.scale(800), height=self.scale(600), bg=self.theme.window_bg, bd=0)
        self.FRAME_VIDEO_L.pack(anchor='n', side='top', fill='none', expand=False, padx=(0, 0), pady=(self.scale(10), 0), ipady=0)
        self.FRAME_VIDEO_L.pack_propagate(False)
        self.PANEL_L = tk.Label(self.FRAME_VIDEO_L, font=('Arial', panel_font_size), fg=self.theme.main, bg=self.theme.header)
        self.PANEL_L.pack(anchor='n', side='top', fill='both', expand=True, padx=(0, 0), pady=(0, 0), ipady=0)
        # Привязка событий мыши для перетаскивания изображения
        self.PANEL_L.bind("<Button-1>", lambda event, arg='left': self.start_drag(event, arg))
        self.PANEL_L.bind("<B1-Motion>", lambda event, arg='left': self.drag(event, arg))
        self.PANEL_L.bind("<ButtonRelease-1>", lambda event, arg='left': self.stop_drag(event, arg))
        # Привязка колесика мыши для масштабирования (Windows и Linux)
        self.PANEL_L.bind("<MouseWheel>", lambda event, arg='left': self.on_mousewheel(event, arg))
        # Linux: Button-4 (вверх) и Button-5 (вниз)
        self.PANEL_L.bind("<Button-4>", lambda event, arg='left': self.on_mousewheel_linux_up(event, arg))
        self.PANEL_L.bind("<Button-5>", lambda event, arg='left': self.on_mousewheel_linux_down(event, arg))

        self.current_focus_left = 512
        self.FOCUS_FRAME_L = tk.Frame(self.M_FRAME_3, bg=self.theme.window_bg)
        #self.FOCUS_FRAME_L.pack(side='top', fill='both', expand=False, pady=(0, 0))
        # Создаем фрейм для отображения значения над ползунком
        self.FOCUS_VALUE_FRAME_L = tk.Frame(self.FOCUS_FRAME_L, bg=self.theme.window_bg)
        self.FOCUS_VALUE_FRAME_L.pack(side='top', fill='x', expand=False, pady=(0, 0))
        # Создаем лейбл для отображения текущего значения
        self.FOCUS_LABEL_L = tk.Label(self.FOCUS_VALUE_FRAME_L, text=str(self.current_focus_left), bg=self.theme.window_bg, fg=self.theme.header, font=('Arial', focus_font_size, 'bold'))
        self.FOCUS_LABEL_L.pack(anchor='s', side='top', fill='x', expand=False, padx=(0, 0), pady=(0, 0), ipady=0)

        self.FRAME_FOCUS_L = tk.Frame(self.FOCUS_FRAME_L, bg=self.theme.window_bg)
        self.FRAME_FOCUS_L.pack(anchor='n', side='top', fill='x', expand=True, padx=(0, 0), pady=(0, 0), ipady=0)
        self.BTN_FOCUS_MINUS_L = tk.Button(self.FRAME_FOCUS_L, background=self.theme.header, border=0, font=('Arial', focus_btn_font_size, 'bold'), foreground=self.theme.header_text, text="➖",image=self.pixel, height=self.scale(12), width=self.scale(12), compound="c", command = lambda eye="left": self.commands['__decrease_focus_click'](eye))
        self.BTN_FOCUS_MINUS_L.pack(anchor='sw', side='left', fill='x', expand=False, padx=(0, self.scale(10)), pady=(0, 0), ipady=0)
        self.SCALE_FOCUS_L = ttk.Scale(self.FRAME_FOCUS_L, orient='horizontal', from_=0.0, to=1023.0, value=512, command=lambda e, eye="left": self.commands['__on_focus_change'](eye, e))
        self.SCALE_FOCUS_L.pack(anchor='sw', side='left', fill='x', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.BTN_FOCUS_PLUS_L = tk.Button(self.FRAME_FOCUS_L, background=self.theme.header, border=0, font=('Arial', focus_btn_font_size, 'bold'), foreground=self.theme.header_text, text="➕",image=self.pixel, height=self.scale(12), width=self.scale(12), compound="c", command = lambda eye="left": self.commands['__increase_focus_click'](eye))
        self.BTN_FOCUS_PLUS_L.pack(anchor='se', side='right', fill='x', expand=False, padx=(self.scale(10), 0), pady=(0, 0), ipady=0)



        # ----------------------------кнопки работы с данными-----------------------------------------------------------
        self.M_FRAME_3_2 = tk.Frame(self.MIDDLE_FRAME, width=self.btn_size)
        self.M_FRAME_3_2.pack(anchor='e', side="left", fill="both", expand=True, padx=self.btn_padx, pady=(self.scale(18), 0), ipady=0)
        self.M_FRAME_3_2.configure(background=self.theme.window_bg)
        self.M_FRAME_3_2.pack_propagate(False)

        # кнопка "ЗАПОЛНИТЕЛЬ"
        self.BTN_FILL_R = tk.Frame(self.M_FRAME_3_2, bg=self.theme.window_bg, border=0, height=self.btn_size, width=self.btn_size, relief=tk.FLAT)
        self.BTN_FILL_R.pack(anchor='n', side='top', fill='none', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.BTN_FILL_R.pack_propagate(False)
        # кнопка "ИДЕНТИФИКАЦИЯ ВРУЧНУЮ"
        self.BTN_MANUAL_ID = tk.Button(self.M_FRAME_3_2, bg="#2a2a2a", text=self.theme.button_texts["manual_id"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        #self.BTN_MANUAL_ID.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.BTN_MANUAL_ID.bind('<Button-1>', lambda e, mode="manual_id": self.commands['__manual_id_click'](e, ))
        #self.BTN_MANUAL_ID.setvar('flag_manual_id', False)
        self.theme.style_button(self.BTN_MANUAL_ID, kind="free")
        # кнопка "БУХГАЛТЕРИЯ"
        self.BTN_ACCOUNTING = tk.Button(self.M_FRAME_3_2, bg="#2a2a2a", text=self.theme.button_texts["accounting"], image=self.pixel, font=('Arial', self.btn_emoji_font_size, 'bold'), border=3, relief=tk.RAISED, height=self.btn_size, width=self.btn_size, fg='#ffffff', compound="c")
        # self.BTN_ACCOUNTING.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
        self.BTN_ACCOUNTING.bind('<Button-1>', lambda e, mode="accounting": self.commands['__report_click'](e, ))
        self.BTN_ACCOUNTING.setvar('flag_accounting', False)
        self.theme.style_button(self.BTN_ACCOUNTING, kind="secondary")

        # ----------------------------слайдер зума----------------------------------------------------------------------
        self.ZOOM_PANEL = tk.Frame(self.M_FRAME_3_2, bg=self.theme.window_bg, relief=tk.SUNKEN, width=self.btn_size, bd=3)
        #self.ZOOM_PANEL.pack(anchor='s', side='bottom', fill='y', expand=True, padx=0, pady=(self.btn_pady, 0), ipady=0)
        self.BTN_ZOOM_PLUS = tk.Button(self.ZOOM_PANEL, bg=self.theme.header, border=0, font=('Arial', self.scale(14), 'bold'), text="➕", image=self.pixel, command=self.zoom_in, relief=tk.RAISED, height=self.btn_size // 2, width=self.btn_size // 2, fg=self.theme.header_text, compound="c")
        self.BTN_ZOOM_PLUS.pack(anchor='n', side='top', fill='y', expand=False, padx=(self.btn_padx // 2, self.btn_padx // 2), pady=(self.btn_pady // 2, self.btn_pady // 2), ipady=0)
        #self.theme.style_button(self.BTN_ZOOM_PLUS, kind="primary")
        # Фрейм для ползунка и метки значения
        zoom_slider_frame = tk.Frame(self.ZOOM_PANEL, bg=self.theme.window_bg)
        zoom_slider_frame.pack(side='top', fill='y', expand=True, padx=(self.btn_padx, self.btn_padx), pady=(0, 0))
        # Метка для отображения значения масштаба (сверху от ползунка)
        self.ZOOM_LABEL = tk.Label(zoom_slider_frame, text=f'{self.scale_factor:.2f}x', bg=self.theme.window_bg, fg=self.theme.header, font=('Arial', self.scale(10), 'bold'))
        self.ZOOM_LABEL.pack(side='top', fill='x', expand=False, pady=(5, 0))
        # Ползунок с обратным направлением (снизу вверх)
        # value=5 соответствует масштабу 1.0 (внизу ползунка)
        self.SCALE_ZOOM = ttk.Scale(zoom_slider_frame, orient='vertical', from_=1.0, to=5.0, value=5, command=self.on_zoom_scale_changed)
        self.SCALE_ZOOM.pack(anchor='center', side='top', fill='y', expand=True, padx=(0, 0), pady=(0, 0))
        self.BTN_ZOOM_MINUS = tk.Button(self.ZOOM_PANEL, bg=self.theme.header, border=0, font=('Arial', self.scale(14), 'bold'), text="➖", image=self.pixel, command=self.zoom_out, relief=tk.RAISED, height=self.btn_size // 2, width=self.btn_size // 2, fg=self.theme.header_text, compound="c")
        self.BTN_ZOOM_MINUS.pack(anchor='s', side='bottom', fill='y', expand=False, padx=(10, 10), pady=(10, 10), ipady=0)
        #self.theme.style_button(self.BTN_ZOOM_MINUS, kind="primary")
        self.ZOOM_PANEL.update()
        # Начальная синхронизация ползунка и метки с текущим масштабом
        try:
            self.SCALE_ZOOM.set(6.0 - float(self.scale_factor))
            self.update_zoom_label()
        except Exception:
            pass




        # ==============================================================================================================
        # ----------------------------НИЖНИЕ ЭЛЕМЕНТЫ-------------------------------------------------------------------
        # ==============================================================================================================

        self.BOTTOM_FRAME = tk.Frame(self.master)
        self.BOTTOM_FRAME.pack(side="bottom", anchor='s', fill="x", expand=True, pady=(0, self.scale(20)))
        self.BOTTOM_FRAME.configure(background=self.theme.window_bg)
        # =============================ЛЕВЫЙ ФРЕЙМ======================================================================
        self.B_FRAME_1 = tk.Frame(self.BOTTOM_FRAME)
        self.B_FRAME_1.pack(side="left", fill="none", expand=True)
        self.B_FRAME_1.configure(background=self.theme.window_bg)
        # -----------------------малая панель правого глаза-------------------------------------------------------------
        self.B_FRAME_1_1 = tk.Frame(self.B_FRAME_1, border=2)
        self.B_FRAME_1_1.pack(side="top", fill="none", expand=True)
        self.B_FRAME_1_1.configure(background=self.theme.window_bg)

        self.FRAME_VIDEO_R_MINI = tk.Frame(self.B_FRAME_1_1, width=self.scale(400), height=self.scale(300), bg=self.theme.window_bg, relief=tk.SUNKEN, bd=3)
        self.FRAME_VIDEO_R_MINI.pack(side="left", fill="both", expand=True, padx=(0, 0), pady=(self.scale(13), 0))
        self.FRAME_VIDEO_R_MINI.pack_propagate(False)

        self.PANEL_R_MINI = tk.Label(self.FRAME_VIDEO_R_MINI, bg=self.theme.main, border=2, font=('Arial', panel_mini_font_size), fg=self.theme.header_text)
        self.PANEL_R_MINI.pack(side="left", fill="both", expand=True)
        # ----------------------------кнопки подсветки камер------------------------------------------------------------
        self.B_FRAME_1_2 = tk.Frame(self.B_FRAME_1)
        #self.B_FRAME_1_2.pack(side="bottom", fill="none", expand=True)
        self.B_FRAME_1_2.configure(background=self.theme.window_bg)

        # =============================СРЕДНИЙ ФРЕЙМ====================================================================
        info_header_font_size = self.scale_font(18)
        self.B_FRAME_2 = tk.LabelFrame(self.BOTTOM_FRAME, text=' ℹ Информация ', font=('Arial', info_header_font_size, 'bold'), fg=self.theme.header, bg=self.theme.window_bg, relief=tk.SUNKEN, bd=3)
        self.B_FRAME_2.pack(side="left", fill="none", expand=False, padx=(0, 0), pady=(0, 0))

        self.B_FRAME_2_0 = tk.Frame(self.B_FRAME_2, width=self.scale(636), height=self.scale(278), bg=self.theme.window_bg)
        self.B_FRAME_2_0.pack(side="left", fill="none", expand=False)
        self.B_FRAME_2_0.pack_propagate(False)

        info_text_font_size = self.scale_font(16)
        self.INFO_TEXT = tk.Text(self.B_FRAME_2_0, height=11, width=self.scale(600), bg=self.theme.header, fg=self.theme.header_text, font=('Consolas', info_text_font_size), state=tk.DISABLED, relief=tk.FLAT)
        self.INFO_TEXT.pack(padx=10, pady=10)

        self.INFO_TEXT.config(state=tk.NORMAL)
        self.INFO_TEXT.delete(1.0, tk.END)
        info_text = self.label_info_1_text.get() + '\n' + self.label_info_2_text.get() + '\n' + self.label_info_3_text.get()
        self.INFO_TEXT.insert(tk.END, info_text)
        self.INFO_TEXT.config(state=tk.DISABLED)



        # =============================ПРАВЫЙ ФРЕЙМ=====================================================================
        self.B_FRAME_3 = tk.Frame(self.BOTTOM_FRAME)
        self.B_FRAME_3.pack(side="right", fill="none", expand=True)
        self.B_FRAME_3.configure(background=self.theme.window_bg)
        # -----------------------малая панель левого глаза--------------------------------------------------------------
        self.B_FRAME_3_1 = tk.Frame(self.B_FRAME_3, border=2)
        self.B_FRAME_3_1.pack(side="top", fill="none", expand=True)
        self.B_FRAME_3_1.configure(background=self.theme.window_bg)

        self.FRAME_VIDEO_L_MINI = tk.Frame(self.B_FRAME_3_1, width=self.scale(400), height=self.scale(300), bg=self.theme.window_bg, relief=tk.SUNKEN, bd=3)
        self.FRAME_VIDEO_L_MINI.pack(side="left", fill="both", expand=True, padx=(0, 0), pady=(self.scale(13), 0))
        self.FRAME_VIDEO_L_MINI.pack_propagate(False)

        self.PANEL_L_MINI = tk.Label(self.FRAME_VIDEO_L_MINI, bg=self.theme.main, font=('Arial', panel_mini_font_size), fg=self.theme.header_text)
        self.PANEL_L_MINI.pack(side="right", fill="both", expand=True)
        # ----------------------------кнопки режимов--------------------------------------------------------------------
        self.B_FRAME_3_2 = tk.Frame(self.MIDDLE_FRAME)
        #self.B_FRAME_3_2.pack(side="bottom", fill="none", expand=True)
        self.B_FRAME_3_2.configure(background=self.theme.window_bg)

        # Sync initial button visual states with flags
        self.theme.update_by_flag(self.BTN_LOGIN, kind="free", flag_name='flag_login')
        self.theme.update_by_flag(self.BTN_DEMO, kind="secondary", flag_name='flag_demo')
        self.theme.update_by_flag(self.BTN_MANUAL, kind="secondary", flag_name='flag_manual')
        self.theme.update_by_flag(self.BTN_INSPECTIONS, kind="secondary", flag_name='flag_inspections')
        self.theme.update_by_flag(self.BTN_SETTINGS, kind="secondary", flag_name='flag_settings')
        self.theme.update_by_flag(self.BTN_CAM, kind="free", flag_name='flag_cam')
        self.theme.update_by_flag(self.BTN_REDNESS, kind="free", flag_name='flag_redness')
        self.theme.update_by_flag(self.BTN_PUPIL, kind="secondary", flag_name='flag_pupil')
        self.theme.update_by_flag(self.BTN_NYSTAGMUS, kind="secondary", flag_name='flag_nystagmus')
        self.theme.update_by_flag(self.BTN_ODG, kind="secondary", flag_name='flag_odg')
        self.theme.update_by_flag(self.BTN_BREAK, kind="danger", flag_name='flag_break')
        self.theme.update_by_flag(self.BTN_MANUAL_ID, kind="free", flag_name='flag_manual_id')
        self.theme.update_by_flag(self.BTN_ACCOUNTING, kind="secondary", flag_name='flag_accounting')

    def start_drag(self, event, eye):
        """Начинает перетаскивание"""
        if self.scale_factor > 1.0:  # Перетаскивание только при увеличении
            self.is_dragging = True
            self.drag_start_x = event.x
            self.drag_start_y = event.y
            self.PANEL_L.config(cursor="hand2")
            self.PANEL_R.config(cursor="hand2")

    def drag(self, event, eye):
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

    def stop_drag(self, event, eye):
        """Завершает перетаскивание"""
        self.is_dragging = False
        self.PANEL_L.config(cursor="")
        self.PANEL_R.config(cursor="")
        print(f'*** [stop_drag]: scale_factor={self.scale_factor} | offset_x={self.offset_x} | offset_y={self.offset_y} ***')

    def on_mousewheel(self, event, eye):
        """Обрабатывает колесико мыши для масштабирования (Windows)"""
        # Windows: event.delta (положительное вверх, отрицательное вниз)
        if hasattr(event, 'delta'):
            if event.delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()
    
    def on_mousewheel_linux_up(self, event, eye):
        """Обрабатывает прокрутку вверх на Linux (Button-4)"""
        self.zoom_in()
    
    def on_mousewheel_linux_down(self, event, eye):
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
            # Ползунок: 5.0 (внизу) = масштаб 1.0, 1.0 (вверху) = масштаб 5.0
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
            print(f'*** [zoom_in]: scale_factor={self.scale_factor} | offset_x={self.offset_x} | offset_y={self.offset_y} ***')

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
            print(f'*** [zoom_out]: scale_factor={self.scale_factor} | offset_x={self.offset_x} | offset_y={self.offset_y} ***')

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