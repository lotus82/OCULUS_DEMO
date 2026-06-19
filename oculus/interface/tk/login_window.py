import tkinter as tk
from tkinter import StringVar
import os

class LoginWindow:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return LoginWindow.instance

    def __init__(self, *args, **kwargs):
        self.root = kwargs['master']
        self.commands = kwargs['commands']
        self.images = kwargs['images']
        self.FRAME = tk.Frame(self.root)
        self.FRAME.place(height=300, width=300, x = 0, y = 0)
        self.FRAME.configure(background="#ccc")

        self.label_login_string_var = StringVar()
        self.label_login_string_var.set('Логин')
        self.LABEL_LOGIN = tk.Label(self.FRAME, textvariable = self.label_login_string_var, bg="#ccc", fg="#000", font="Arial 18")
        self.LABEL_LOGIN.place(width=280, x=10, y=20)

        self.TEXTBOX_LOGIN = tk.Text(self.FRAME, font="Arial 26", border=3)
        self.TEXTBOX_LOGIN.place(width=200, height=56, x=50, y=50)
        self.TEXTBOX_LOGIN.focus()

        self.LABEL_PASSWORD = tk.Label(self.FRAME, text='Пароль', bg="#ccc", fg="#000", font="Arial 18")
        self.LABEL_PASSWORD.place(width=200, x=50, y=116)

        self.TEXTBOX_PASSWORD = tk.Entry(self.FRAME, font="Arial 26", border=3)
        self.TEXTBOX_PASSWORD.place(width=200, height=56, x=50, y=146)
        self.TEXTBOX_PASSWORD.config(show="*")

        self.BTN_LOGIN_WINDOW = tk.Button(self.FRAME, bg='#44AEEB', fg='#FFF', text='ВОЙТИ', font='Arial 18', border=2)
        self.BTN_LOGIN_WINDOW.place(width=200, height=56, x = 50, y = 230)
        self.BTN_LOGIN_WINDOW.bind('<Button-1>', lambda e, mode="login_window": self.commands['__login_window_click'](e, ))
        self.BTN_LOGIN_WINDOW.setvar('flag_login_window', False)

