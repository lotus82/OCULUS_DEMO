import tkinter as tk
from tkinter import StringVar

class ManualIdentificationWindow:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return ManualIdentificationWindow.instance

    def __init__(self, *args, **kwargs):
        self.root = kwargs['master']
        self.commands = kwargs['commands']
        self.images = kwargs['images']
        self.FRAME = tk.Frame(self.root)
        self.FRAME.place(height=300, width=320, x=0, y=0)
        self.FRAME.configure(background="#ccc")

        self.label_phone_string_var = StringVar()
        self.label_phone_string_var.set('Номер')
        self.LABEL_PHONE = tk.Label(self.FRAME, textvariable=self.label_phone_string_var, bg="#ccc", fg="#000", font="Arial 18")
        self.LABEL_PHONE.place(width=220, x=50, y=20)

        self.LABEL_PLUS = tk.Label(self.FRAME, text='+', bg="#ccc", fg="#000", font="Arial 26")
        self.LABEL_PLUS.place(width=20, x=25, y=50)

        self.TEXTBOX_PHONE = tk.Text(self.FRAME, font="Arial 26", border=3)
        self.TEXTBOX_PHONE.place(width=255, height=56, x=50, y=50)

        self.label_info_string_var = StringVar()
        self.label_info_string_var.set('')
        self.LABEL_INFO = tk.Label(self.FRAME, textvariable=self.label_info_string_var, bg="#ccc", fg="#F00", font="Arial 18")
        self.LABEL_INFO.place(width=280, x=20, y=116)

        self.BTN_MANUAL_IDENTIFICATION_WINDOW = tk.Button(self.FRAME, bg='#44AEEB', fg='#FFF', text='ВОЙТИ', font='Arial 18', border=2)
        self.BTN_MANUAL_IDENTIFICATION_WINDOW.place(width=300, height=56, x=10, y=230)
        self.BTN_MANUAL_IDENTIFICATION_WINDOW.bind('<Button-1>', lambda e: self.commands['__manual_identification_window_click'](e, ))
        #phone=self.TEXTBOX_PHONE.get("1.0", "end-1c")
