import os
import tkinter as tk
from PIL import ImageFont, Image, ImageDraw, ImageTk, ImageFilter
import datetime

class EditWindow():

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return EditWindow.instance

    # инициализация
    def __init__(self, *args, **kwargs):

        self.root = kwargs['master']
        self.commands = kwargs['commands']
        self.images = kwargs['images']
        #self.result = self.commands['get_result']()
        self.img = ImageTk.PhotoImage(Image.open(kwargs['img_path']).resize((1600, 900)))  # /1.2

        self.FRAME = tk.Frame(self.root)
        self.FRAME.pack(anchor='n', side="left", fill="none", expand=False, padx=(10, 0), pady=(20, 0), ipady=0)
        self.FRAME.configure(background="#fff")
        self.PANEL = tk.Label(self.FRAME, image=self.img, bg='#000', border=2)
        self.PANEL.image = self.img
        self.PANEL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.PANEL.bind('<B1-Motion>', lambda e, img=self.img: self.commands['__drawing'](e, kwargs['img_path']))
        self.PANEL.bind('<Button-1>', lambda e, img=self.img: self.commands['__drawing_start'](e, kwargs['img_path']))
        self.PANEL.bind('<ButtonRelease-1>', lambda e, img=self.img: self.commands['__drawing_end'](e, ))
        self.PANEL.bind('<Motion>', lambda e: self.commands['__drawing_moving'](e, ))

        self.FRAME_R = tk.Frame(self.root, bg='#000', border=2)
        self.FRAME_R.pack(anchor='n', side="right", fill="both", expand=True, padx=(10, 10), pady=(20, 16), ipady=0)
        self.PANEL_R = tk.Label(self.FRAME_R, bg='#EEE', border=2)
        self.PANEL_R.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)

        self.BTN_IRIS = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_iris_disable'], border=0, height=56, width=56)
        self.BTN_IRIS.grid(row=0, column=0, padx=(10, 0), pady=(10, 0))
        self.BTN_IRIS.bind('<Button-1>', lambda e, mode="iris": self.commands['__iris_click'](e, kwargs['img_path'], kwargs['eye']))
        self.BTN_IRIS.setvar('flag_iris', False)

        self.BTN_PUPIL = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_pupil_disable'], border=0, height=56, width=56)
        self.BTN_PUPIL.grid(row=0, column=1, padx=(10, 0), pady=(10, 0))
        self.BTN_PUPIL.bind('<Button-1>', lambda e, mode="pupil": self.commands['__pupil_click'](e, kwargs['img_path'], kwargs['eye']))
        self.BTN_PUPIL.setvar('flag_pupil', False)

        self.BTN_FISSURE = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_fissure_disable'], border=0, height=56, width=56)
        self.BTN_FISSURE.grid(row=0, column=2, padx=(10, 0), pady=(10, 0))
        self.BTN_FISSURE.bind('<Button-1>', lambda e, mode="fissure": self.commands['__fissure_click'](e, kwargs['img_path'], kwargs['eye']))
        self.BTN_FISSURE.setvar('flag_fissure', False)

        self.BTN_VESSELS = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_fissure_disable'], border=0, height=56, width=56)
        self.BTN_VESSELS.grid(row=0, column=3, padx=(10, 0), pady=(10, 0))
        self.BTN_VESSELS.bind('<Button-1>', lambda e, mode="vessels": self.commands['__vessels_click'](e, kwargs['img_path'], kwargs['eye']))
        self.BTN_VESSELS.setvar('flag_vessels', False)

        self.BTN_IRIS_EDIT = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_iris_edit_disable'], border=0, height=56, width=56)
        self.BTN_IRIS_EDIT.grid(row=1, column=0, padx=(10, 0), pady=(10, 0))
        self.BTN_IRIS_EDIT.bind('<Button-1>', lambda e, mode="iris_edit": self.commands['__iris_edit_click'](e, kwargs['img_path'], kwargs['eye']))
        self.BTN_IRIS_EDIT.setvar('flag_iris_edit', False)

        self.BTN_PUPIL_EDIT = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_pupil_edit_disable'], border=0, height=56, width=56)
        self.BTN_PUPIL_EDIT.grid(row=1, column=1, padx=(10, 0), pady=(10, 0))
        self.BTN_PUPIL_EDIT.bind('<Button-1>', lambda e, mode="pupil_edit": self.commands['__pupil_edit_click'](e, kwargs['img_path'], kwargs['eye']))
        self.BTN_PUPIL_EDIT.setvar('flag_pupil_edit', False)

        self.BTN_FISSURE_WIDTH_EDIT = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_fissure_width_edit_disable'], border=0, height=56, width=56)
        self.BTN_FISSURE_WIDTH_EDIT.grid(row=1, column=2, padx=(10, 0), pady=(10, 0))
        self.BTN_FISSURE_WIDTH_EDIT.bind('<Button-1>', lambda e, mode="fissure_width_edit": self.commands['__fissure_width_edit_click'](e, kwargs['img_path'], kwargs['eye']))
        self.BTN_FISSURE_WIDTH_EDIT.setvar('flag_fissure_width_edit', False)

        if '_odg_' in kwargs['img_path']:
            self.BTN_RESULT_SYMMETRY = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_result_symmetry_disable'], border=0, height=56, width=56)
            self.BTN_RESULT_SYMMETRY.grid(row=1, column=3, padx=(10, 0), pady=(10, 0))
            self.BTN_RESULT_SYMMETRY.bind('<Button-1>', lambda e, mode="result_symmetry": self.commands['__result_symmetry_click'](e, kwargs['img_path'], kwargs['eye']))
            self.BTN_RESULT_SYMMETRY.setvar('flag_result_symmetry', False)
        else:
            self.BTN_FISSURE_LENGHT_EDIT = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_fissure_lenght_edit_disable'], border=0, height=56, width=56)
            self.BTN_FISSURE_LENGHT_EDIT.grid(row=1, column=3, padx=(10, 0), pady=(10, 0))
            self.BTN_FISSURE_LENGHT_EDIT.bind('<Button-1>', lambda e, mode="fissure_lenght_edit": self.commands['__fissure_lenght_edit_click'](e, kwargs['img_path'], kwargs['eye']))
            self.BTN_FISSURE_LENGHT_EDIT.setvar('flag_fissure_lenght_edit', False)

        self.BTN_SAVE = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_save'], border=0, height=56, width=56)
        self.BTN_SAVE.grid(row=2, column=0, padx=(10, 0), pady=(10, 0))
        self.BTN_SAVE.bind('<Button-1>', lambda e, mode="save": self.commands['__save_result_click'](e, kwargs['eye']))

    # создание пустого бланка
    def __create_empty_blank(self):
        image = Image.new(mode="RGB", size=(1600, 900), color=(255, 255, 255))
        return image