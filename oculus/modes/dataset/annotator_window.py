import os
import tkinter as tk
from PIL import ImageFont, Image, ImageDraw, ImageTk, ImageFilter
import datetime

class AnnotatorWindow:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return AnnotatorWindow.instance

    # инициализация
    def __init__(self, *args, **kwargs):

        self.root = kwargs['master']
        self.commands = kwargs['commands']
        self.images = kwargs['images']
        self.img_path = os.path.join(kwargs['base_folder'], 'interface', 'tk', 'images', 'fon_1600.png')
        self.img = None
        self.fon = self.images['fon_1600']

        self.FRAME = tk.Frame(self.root)
        self.FRAME.pack(anchor='n', side="left", fill="none", expand=False, padx=(10, 0), pady=(20, 0), ipady=0)
        self.FRAME.configure(background="#fff")
        self.PANEL = tk.Label(self.FRAME, image=self.fon, bg='#000', border=2)
        self.PANEL.image = self.fon
        self.PANEL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.PANEL.bind('<B1-Motion>', lambda e: self.commands['__drawing'](e, ))
        self.PANEL.bind('<Button-1>', lambda e: self.commands['__drawing_start'](e, ))
        self.PANEL.bind('<ButtonRelease-1>', lambda e, : self.commands['__drawing_end'](e, ))
        self.PANEL.bind('<Motion>', lambda e: self.commands['__drawing_moving'](e, ))

        self.FRAME_R = tk.Frame(self.root, bg='#000', border=2)
        self.FRAME_R.pack(anchor='n', side="right", fill="both", expand=True, padx=(10, 10), pady=(20, 16), ipady=0)
        self.PANEL_R = tk.Label(self.FRAME_R, bg='#EEE', border=2)
        self.PANEL_R.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)



        self.BTN_OPEN = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_open_folder_disable'], border=0, height=56, width=56)
        self.BTN_OPEN.grid(row=0, column=0, padx=(10, 0), pady=(10, 0))
        self.BTN_OPEN.bind('<Button-1>', lambda e, mode="open": self.commands['__open_folder_click'](e, ))
        self.BTN_OPEN.setvar('flag_open_folder', False)

        self.BTN_DELETE = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_delete_disable'], border=0, height=56, width=56)
        self.BTN_DELETE.grid(row=0, column=1, padx=(10, 0), pady=(10, 0))
        self.BTN_DELETE.bind('<Button-1>', lambda e, mode="delete": self.commands['__delete_click'](e, ))
        self.BTN_DELETE.setvar('flag_delete', False)

        # кнопка "ВЫХОД"
        self.BTN_EXIT = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_exit_disable'], border=0, height=56, width=56)
        self.BTN_EXIT.grid(row=0, column=2, padx=(10, 0), pady=(10, 0))
        self.BTN_EXIT.bind('<Button-1>', lambda e, mode="exit": self.commands['__exit_click'](e, ))
        self.BTN_EXIT.setvar('flag_exit', False)


        self.BTN_PREV = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_prev_disable'], border=0, height=56, width=56)
        self.BTN_PREV.grid(row=1, column=0, padx=(10, 0), pady=(10, 0))
        self.BTN_PREV.bind('<Button-1>', lambda e, mode="prev": self.commands['__prev_click'](e, ))
        self.BTN_PREV.setvar('flag_prev', False)

        self.BTN_NEXT = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_next_disable'], border=0, height=56, width=56)
        self.BTN_NEXT.grid(row=1, column=1, padx=(10, 0), pady=(10, 0))
        self.BTN_NEXT.bind('<Button-1>', lambda e, mode="next": self.commands['__next_click'](e, ))
        self.BTN_NEXT.setvar('flag_next', False)


        self.BTN_SAVE = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_save'], border=0, height=56, width=56)
        self.BTN_SAVE.grid(row=2, column=0, padx=(10, 0), pady=(10, 0))
        self.BTN_SAVE.bind('<Button-1>', lambda e, mode="save": self.commands['__save_click'](e, ))

        self.BTN_CLEAR = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_clear_disable'], border=0, height=56, width=56)
        self.BTN_CLEAR.grid(row=2, column=1, padx=(10, 0), pady=(10, 0))
        self.BTN_CLEAR.bind('<Button-1>', lambda e, mode="clear": self.commands['__drawing_clear'](e, ))

        self.label_dirname_header = tk.Label(self.PANEL_R, text='Путь к папке:', fg="#000", bg="#EEE", font=("Arial", 14, ""))
        self.label_dirname_header.place(x=10, y=270)

        self.dirname_text = tk.StringVar()
        self.dirname_text.set('--')
        self.label_dirname = tk.Label(self.PANEL_R, textvariable=self.dirname_text, fg="#000", bg="#EEE", font=("Arial",10,""))
        self.label_dirname.place(x=10, y=310)

        self.label_filename_header = tk.Label(self.PANEL_R, text='Файл:', fg="#000", bg="#EEE", font=("Arial", 14, ""))
        self.label_filename_header.place(x=10, y=360)

        self.filename_text = tk.StringVar()
        self.filename_text.set('--')
        self.label_filename = tk.Label(self.PANEL_R, textvariable=self.filename_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.label_filename.place(x=10, y=400)

        self.label_counter_header = tk.Label(self.PANEL_R, text='Обработано:', fg="#000", bg="#EEE", font=("Arial", 14, ""))
        self.label_counter_header.place(x=10, y=450)

        self.counter_text = tk.StringVar()
        self.counter_text.set('--')
        self.label_counter = tk.Label(self.PANEL_R, textvariable=self.counter_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.label_counter.place(x=10, y=490)