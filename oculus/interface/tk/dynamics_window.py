import os
import tkinter as tk
from tkinter import *
from tkinter import font
from tkinter import ttk
from PIL import ImageFont, Image, ImageDraw, ImageTk, ImageFilter
import datetime

class DynamicsWindow():

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return DynamicsWindow.instance

    # инициализация
    def __init__(self, *args, **kwargs):

        self.root = kwargs['master']
        self.images = kwargs['images']
        self.cas_rows = [
            'Спонтанная ретробульбарная больспонтанная ретробульбарная боль',
            'Боль при взгляде вверх или вниз.',
            'Покраснение век',
            'Инъекция конъюнктивы',
            'Отек век',
            'Хемоз',
            'Покраснение и отек полулунной складки и слезного мясца',
            'Увеличение экзофтальма более чем на 2 мм за последние 2 мес',
            'Уменьшение подвижности глаза более чем на 8˚ в любом направлении за последние 2 мес',
            'Снижение зрения более чем на 1 /10 остроты за последние 2 мес']
        self.brovkina_rows = [
            'Присутствуют жалобы ',
            'Состояние периорбитальных тканей',
            'Изменение положения век',
            'Степень смыкания глазной щели',
            'Степень экзофтальма',
            'Состояние ЭОМ ',
            'Репозиция глаза',
            'Состояние бульбарной конъюнктивы',
            'Состояние роговицы',
            'Состояние глазного дна и ДЗН',
            'Уровень ВГД']
        self.brovkina_comments = ['опросник (0-4 балла)',
                                  'отек век (0-2 балла)',
                                  'ретракция верхнего века (0-3 балла)',
                                  'несмыкание глазной щели (0-1 балл)',
                                  'уровень экзофтальма (0-4 балла)',
                                  'ограничение ОДГ вверх, вниз, внутрь, наружу (0-4 балла)',
                                  'ограничение ОДГ вверх, вверх-внутрь, внутрь (0-2 балла)',
                                  'уровень покраснения (0-4 балла)',
                                  'уровень отека роговицы (0-3 балла)',
                                  'изменение ДЗН (0-3 балла)',
                                  'от 18 до 32 мм рт. ст. (0-2 балла)']
        self.FRAME_L = tk.Frame(self.root, bg='#ccc', border=0)
        self.FRAME_L.pack(anchor='n', side="left", fill="y", expand=False, padx=(20, 20), pady=(20, 20), ipady=0)
        self.FRAME_L_TOP = tk.Frame(self.FRAME_L, bg='#000', border=2)
        self.FRAME_L_TOP.pack(anchor='n', side="top", fill="y", expand=True, padx=(0, 0), pady=(0, 20), ipady=0)
        self.PANEL_L_TOP_CONTAINER = tk.Label(self.FRAME_L_TOP, bg='#eee', border=0)
        self.PANEL_L_TOP_CONTAINER.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_L_1 = tk.Label(self.PANEL_L_TOP_CONTAINER, bg='#eee', border=2)
        self.PANEL_L_1.pack(anchor='n', side='top', fill='both', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_L_2 = tk.Label(self.PANEL_L_TOP_CONTAINER, bg='#eee', border=2)
        self.PANEL_L_2.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.FRAME_L_BOTTOM = tk.Frame(self.FRAME_L, bg='#000', border=2)
        self.FRAME_L_BOTTOM.pack(anchor='s', side="bottom", fill="both", expand=True, padx=(0, 0), pady=(0, 0), ipady=0)
        self.PANEL_L_BOTTOM_CONTAINER = tk.Label(self.FRAME_L_BOTTOM, bg='#eee', border=0)
        self.PANEL_L_BOTTOM_CONTAINER.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_L_BOTTOM_1 = tk.Label(self.PANEL_L_BOTTOM_CONTAINER, bg='#eee', border=2)
        self.PANEL_L_BOTTOM_1.pack(anchor='n', side='top', fill='both', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_L_BOTTOM_2 = tk.Label(self.PANEL_L_BOTTOM_CONTAINER, bg='#eee', border=2)
        self.PANEL_L_BOTTOM_2.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)

        self.LABEL_CAS_1 = tk.Label(self.PANEL_L_1, font=font.Font(size=14, weight='bold'), anchor='center', justify='center', text='ШКАЛА КЛИНИЧЕСКОЙ АКТИВНОСТИ CAS', bg='#47bac1', fg='#fff')
        self.LABEL_CAS_1.pack(fill=BOTH, expand=True, pady=(0, 10))
        self.cas_checks = CheckGrid(self.PANEL_L_2, self.cas_rows)

        self.LABEL_BROVKINA_1 = tk.Label(self.PANEL_L_BOTTOM_1, font=font.Font(size=14, weight='bold'), anchor='center', justify='center', text='ОЦЕНКА КЛИНИЧЕСКОГО ТЕЧЕНИЯ ЭОП БРОВКИНОЙ А.Ф.', bg='#47bac1', fg='#fff')
        self.LABEL_BROVKINA_1.pack(fill=BOTH, expand=True, pady=(0, 10))
        x = 0
        for s, c in zip(self.brovkina_rows, self.brovkina_comments):
            w = tk.Label(self.PANEL_L_BOTTOM_2, font=font.Font(size=12, weight='bold'), text=str(x + 1), anchor='w', justify='left', bg='#eee', fg='#000')
            w.grid(row=x, column=0, sticky=EW, padx=(10, 0))
            w = tk.Label(self.PANEL_L_BOTTOM_2, font=font.Font(size=12), text=s, anchor='w', justify='left', bg='#eee', fg='#000')
            w.grid(row=x, column=1, sticky=EW, padx=(0, 10))
            _to = 4
            if x == 3:
                _to = 1
            if x in [1, 6, 10]:
                _to = 2
            if x in [2, 8, 9]:
                _to = 3
            w = ttk.Spinbox(self.PANEL_L_BOTTOM_2, from_=0.0, to=_to, width=2)
            w.set(0)
            w.grid(row=x, column=2, sticky=EW)
            w = tk.Label(self.PANEL_L_BOTTOM_2, font=font.Font(size=12, weight='normal'), text=c, anchor='w', justify='left', bg='#eee', fg='#000')
            w.grid(row=x, column=3, sticky=EW, padx=(10, 10))
            x += 1

class CheckGrid(object):

    def __init__(self, master_win, text_rows):
        for x, t in enumerate(text_rows):
            b = tk.Checkbutton(master_win)
            b.pos = (x, 0)
            b.var = tk.IntVar()
            func = lambda w=b: self.check_cb(w)
            b.config(variable=b.var, command=func)
            b.grid(row=x, column=0, padx=(10, 0))
            w = tk.Label(master_win, font=font.Font(size=12, weight='bold'), text=str(x + 1), anchor='w', justify='left', bg='#eee', fg='#000')
            w.grid(row=x, column=1, sticky=EW)
            w = tk.Label(master_win, font=font.Font(size=12), text=t, anchor='w', justify='left', bg='#eee', fg='#000')
            w.grid(row=x, column=2, sticky=EW, padx=(0, 10))
        self.check_state = len(text_rows) * [0]

    def check_cb(self, button):
        state = button.var.get()
        print(state)
        x, y = button.pos
        if state == 1:
            self.check_state[x] += 1
        else:
            self.check_state[x] -= 1
        print(self.check_state)