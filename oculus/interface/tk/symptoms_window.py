import os
import tkinter as tk
from tkinter import *
from tkinter import font
from PIL import ImageFont, Image, ImageDraw, ImageTk, ImageFilter
import datetime
import re

class CheckGrid(object):

    def __init__(self, master_win, text_rows, get_form):
        self.get_form = get_form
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
        x, y = button.pos
        if state == 1:
            self.check_state[x] += 1
        else:
            self.check_state[x] -= 1
        self.get_form(self.check_state)


class SymptomsWindow():

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return SymptomsWindow.instance

    # инициализация
    def __init__(self, *args, **kwargs):

        self.root = kwargs['master']
        self.date_answers = kwargs['date_answers']
        self.answers = kwargs['answers']
        self.form_exo = kwargs['form_exo']
        self.images = kwargs['images']
        self.commands = kwargs['commands']
        self.symptoms_rows = [
            'Гифферда-Энроса. Отек век.\nМаксимальный утром, к вечеру уменьшается. Не грыжа ретробульбарной клетчатки!',
            'Еллинека. Пигментация век различной степени выраженности.',
            'Роденбаха. Дрожание век.\nНапряжение и дрожание верхнего века при повороте взора вниз и смыкании век',
            'Дальримпля. Широко раскрытые глазные щели вследствие ретракции век',
            'Грефе.\nПри движении глаз книзу, при истинной ретракции верхнего века, обнажается склеральная полоска',
            'Похина. Загибание век при их закрытии',
            'Мебиуса-Грефе-Минза. Отсутствие координации движений глазных яблок',
            'Кохера.\nПоявление видимого участка склеры между верхним веком и радужкой при взгляде вниз',
            'Штельвага. Редкое мигание',
            'Крауса. Отметить усиленный блеск глаз',
            'Мебиуса. Слабость конвергенции',
            'Бостона.\nОпускание верхнего века при взгляде вниз рывком после начальной задержки',
            'Зенгера. Мягкая подушкообразная припухлость верхнего века',
            'Жоффруа. Отсутствие морщин на лбу при взгляде вверх',
            'Светобоязнь. Боязнь яркого света',
            'Слезотечение. Выделение слезной жидкости',
            'Инъецированность конъюнктивы',
            'Спонтанная боль. Спонтанная боль в орбите или боль при движении глаз']
        self.add_rows = [
            'Глазная щель не закрывается полностью',
            'Кератопатия или язва роговицы',
            'Оптическая нейропатия',
            'Внутриглазное давление при взгляде вверх повышается на 36 мм рт.ст.',
            'Пристальный взгляд',
            'Экофтальм']
        self.measurements_rows = [
            'Ширина глазной щели OS:',
            'Ширина глазной щели OD:',
            'Длина глазной щели OS:',
            'Длина глазной щели OD:',
            'Площадь глазной щели OS:',
            'Площадь глазной щели OD:',
            'Ретракция OS:',
            'Ретракция OD:',
            'ОДГ OS:',
            'ОДГ OD:',
            'Покраснение OS:',
            'Покраснение OD:',
            'Частота морганий:']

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

        self.FRAME_M = tk.Frame(self.root, bg='#ccc', border=0)
        self.FRAME_M.pack(anchor='n', side="left", fill="both", expand=True, padx=(20, 20), pady=(20, 20), ipady=0)
        self.PANEL_M_TOP = tk.Label(self.FRAME_M, bg='#000', border=2)
        self.PANEL_M_TOP.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 20), ipady=0)
        self.PANEL_M_TOP_CONTAINER = tk.Label(self.PANEL_M_TOP, bg='#eee', border=0)
        self.PANEL_M_TOP_CONTAINER.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_M_TOP_1 = tk.Label(self.PANEL_M_TOP_CONTAINER, bg='#eee', border=2)
        self.PANEL_M_TOP_1.pack(anchor='n', side='top', fill='both', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_M_TOP_2 = tk.Label(self.PANEL_M_TOP_CONTAINER, bg='#eee', border=2)
        self.PANEL_M_TOP_2.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_M_BOTTOM = tk.Label(self.FRAME_M, bg='#000', border=2)
        self.PANEL_M_BOTTOM.pack(anchor='s', side='bottom', fill='both', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_M_BOTTOM_CONTAINER = tk.Label(self.PANEL_M_BOTTOM, bg='#eee', border=0)
        self.PANEL_M_BOTTOM_CONTAINER.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_M_BOTTOM_1 = tk.Label(self.PANEL_M_BOTTOM_CONTAINER, bg='#eee', border=2)
        self.PANEL_M_BOTTOM_1.pack(anchor='n', side='top', fill='both', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_M_BOTTOM_2 = tk.Label(self.PANEL_M_BOTTOM_CONTAINER, bg='#eee', border=2)
        self.PANEL_M_BOTTOM_2.pack(anchor='n', side='top', fill='both', expand=False, padx=0, pady=(20, 20), ipady=0)
        self.PANEL_M_BOTTOM_3 = tk.Label(self.PANEL_M_BOTTOM_CONTAINER, bg='#eee', border=2)
        self.PANEL_M_BOTTOM_3.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)

        self.FRAME_R = tk.Frame(self.root, bg='#000', border=2)
        self.FRAME_R.pack(anchor='n', side="right", fill="both", expand=False, padx=(20, 20), pady=(20, 20), ipady=0)
        self.PANEL_R_TOP_1 = tk.Label(self.FRAME_R, bg='#eee', border=2)
        self.PANEL_R_TOP_1.pack(anchor='n', side='top', fill='both', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_R_2_TOP_CONTAINER = tk.Label(self.FRAME_R, bg='#ddd', border=2)
        self.PANEL_R_2_TOP_CONTAINER.pack(anchor='n', side='top', fill='both', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_R_TOP_2 = tk.Label(self.PANEL_R_2_TOP_CONTAINER, bg='#ddd', border=2)
        self.PANEL_R_TOP_2.pack(anchor='s', side='bottom', fill='both', expand=False, padx=0, pady=(10, 10), ipadx=0)
        self.PANEL_R_TOP_3_CONTAINER = tk.Label(self.FRAME_R, bg='#EEE', border=2)
        self.PANEL_R_TOP_3_CONTAINER.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.PANEL_R_TOP_3 = tk.Label(self.PANEL_R_TOP_3_CONTAINER, bg='#EEE', border=2)
        self.PANEL_R_TOP_3.pack(anchor='s', side='top', fill='both', expand=False, padx=0, pady=(10, 10), ipadx=0)

        self.LABEL_ANSWER_1 = tk.Label(self.PANEL_R_TOP_1, font=font.Font(size=14, weight='bold'), anchor='center', justify='center', text='РЕЗУЛЬТАТЫ ОПРОСНИКА', bg='#47bac1', fg='#fff')
        self.LABEL_ANSWER_1.pack(fill=BOTH, expand=True)
        self.LABEL_ANSWER_2 = tk.Label(self.PANEL_R_TOP_2, font=font.Font(size=12), text='Дата опросника:', anchor='w', bg='#ddd', justify='left')
        self.LABEL_ANSWER_2.grid(row=0, column=0, sticky=EW)
        self.LABEL_ANSWER_3 = tk.Label(self.PANEL_R_TOP_2, font=font.Font(size=10), text=self.date_answers, anchor='w', bg='#ddd', justify='left')
        self.LABEL_ANSWER_3.configure(font=font.Font(size=11, slant="italic"))
        self.LABEL_ANSWER_3.grid(row=0, column=1, sticky=EW)
        self.LABEL_ANSWER_4 = tk.Label(self.PANEL_R_TOP_2, font=font.Font(size=12), text='Предположительная форма:', anchor='w', bg='#ddd', justify='left')
        self.LABEL_ANSWER_4.grid(row=1, column=0, sticky=EW)
        self.LABEL_ANSWER_5 = tk.Label(self.PANEL_R_TOP_2, font=font.Font(size=10), text=self.form_exo, anchor='w', bg='#ddd', justify='left')
        self.LABEL_ANSWER_5.configure(font=font.Font(size=11, weight="bold"))
        self.LABEL_ANSWER_5.grid(row=1, column=1, sticky=EW)
        self.LABEL_ANSWER_6 = tk.Label(self.PANEL_R_TOP_2, font=font.Font(size=12), text='(только на основании ответов опросника!)', anchor='w', bg='#ddd', fg='#f00', justify='left')
        self.LABEL_ANSWER_6.configure(font=font.Font(size=11, slant="italic"))
        self.LABEL_ANSWER_6.grid(row=2, column=0, columnspan=2, sticky=EW)

        self._answers = []
        self._numbers = []
        self._questions = []

        i = 1
        for key, value in self.answers.items():
            self._numbers.append(i)
            i += 1
            self._questions.append(re.sub(r'[^a-zA-Z а-яА-Я()]', '', key.rstrip()))
            if value.rstrip() == '✅':
                self._answers.append('нет')
            if value.rstrip() == '⚠️':
                self._answers.append('слабо выраженно')
            if value.rstrip() == '🚩':
                self._answers.append('умеренно')
            if value.rstrip() == '⛔':
                self._answers.append('выраженно')

        data = [self._numbers, self._questions, self._answers]
        for y, content in enumerate(data):
            for x, t in enumerate(content):
                if y == 2:
                    if t == 'нет':
                        w = tk.Label(self.PANEL_R_TOP_3, font=font.Font(size=12), text=t, anchor='w', justify='left')
                        w.configure(background='#0f0')
                    if t == 'слабо выраженно':
                        w = tk.Label(self.PANEL_R_TOP_3, font=font.Font(size=12), text=t, anchor='w', justify='left')
                        w.configure(background='#ff0')
                    if t == 'умеренно':
                        w = tk.Label(self.PANEL_R_TOP_3, font=font.Font(size=12), text=t, anchor='w', justify='left')
                        w.configure(background='#ffa420')
                    if t == 'выраженно':
                        w = tk.Label(self.PANEL_R_TOP_3, font=font.Font(size=12), text=t, anchor='w', justify='left')
                        w.configure(background='#f00')
                else:
                    w = tk.Label(self.PANEL_R_TOP_3, font=font.Font(size=12), text=t, anchor='w', justify='left')
                if y == 0:
                    w.configure(font=font.Font(weight="bold"))
                w.grid(row=x, column=y, sticky=EW)

        self.LABEL_SYMPTOMS_1 = tk.Label(self.PANEL_L_1, font=font.Font(size=14, weight='bold'), anchor='center', justify='center', text='СИМПТОМЫ ЭНДОКРИННОЙ ОФТАЛЬМОПАТИИ', bg='#47bac1', fg='#fff')
        self.LABEL_SYMPTOMS_1.pack(fill=BOTH, expand=True)
        self.symptoms_checks = CheckGrid(self.PANEL_L_2, self.symptoms_rows, self.commands['__symptom_check_click'])

        self.LABEL_ADD_1 = tk.Label(self.PANEL_L_BOTTOM_1, font=font.Font(size=14, weight='bold'), anchor='center', justify='center', text='ДОПОЛНИТЕЛЬНАЯ ИНФОРМАЦИЯ', bg='#47bac1', fg='#fff')
        self.LABEL_ADD_1.pack(fill=BOTH, expand=True)
        self.add_checks = CheckGrid(self.PANEL_L_BOTTOM_2, self.add_rows, self.commands['__add_check_click'])

        self.LABEL_MEASUREMENTS_1 = tk.Label(self.PANEL_M_TOP_1, font=font.Font(size=14, weight='bold'), anchor='center', justify='center', text='ЦИФРОВАЯ БИОМИКРОСКОПИЯ', bg='#47bac1', fg='#fff')
        self.LABEL_MEASUREMENTS_1.pack(fill=BOTH, expand=False)

        for x, t in enumerate(self.measurements_rows):
            w_n = tk.Label(self.PANEL_M_TOP_2, font=font.Font(size=12), text=str(x + 1), anchor='w', justify='left')
            w_n.configure(font=font.Font(weight="bold"))
            w_n.grid(row=x, column=0, sticky=EW)
            w = tk.Label(self.PANEL_M_TOP_2, font=font.Font(size=12), text=t, anchor='w', justify='left')
            w.grid(row=x, column=1, sticky=EW)

        self.LABEL_CONCLUSION_1 = tk.Label(self.PANEL_M_BOTTOM_1, font=font.Font(size=14, weight='bold'), anchor='center', justify='center', text='ЗАКЛЮЧЕНИЕ', bg='#44aeeb', fg='#fff')
        self.LABEL_CONCLUSION_1.pack(fill=BOTH, expand=False)

        self.LABEL_CONCLUSION_2 = tk.Label(self.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='normal'), anchor='w', justify='left', text='диагноз:')
        self.LABEL_CONCLUSION_2.grid(row=0, column=0, padx=(0, 0), pady=(0, 0))
        self.LABEL_CONCLUSION_3 = tk.Label(self.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='normal'), anchor='w', justify='left', text='форма:')
        self.LABEL_CONCLUSION_3.grid(row=1, column=0, padx=(0, 0), pady=(0, 0))
        self.LABEL_CONCLUSION_4 = tk.Label(self.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='normal'), anchor='w', justify='left', text='стадия:')
        self.LABEL_CONCLUSION_4.grid(row=2, column=0, padx=(0, 0), pady=(0, 0))
        self.LABEL_CONCLUSION_2_ANS = tk.Label(self.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='bold'), anchor='w', justify='left', text='')
        self.LABEL_CONCLUSION_2_ANS.grid(row=0, column=1, padx=(0, 0), pady=(0, 0))
        self.LABEL_CONCLUSION_3_ANS = tk.Label(self.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='bold'), anchor='w', justify='left', text=self.form_exo)
        self.LABEL_CONCLUSION_3_ANS.grid(row=1, column=1, padx=(0, 0), pady=(0, 0))
        self.LABEL_CONCLUSION_4_ANS = tk.Label(self.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='bold'), anchor='w', justify='left', text='')
        self.LABEL_CONCLUSION_4_ANS.grid(row=2, column=1, padx=(0, 0), pady=(0, 0))

        self.BTN_SAVE = tk.Button(self.PANEL_M_BOTTOM_3, bg="#47bac1", image=self.images['btn_img_save'], border=0, height=56, width=56)
        self.BTN_SAVE.grid(row=0, column=0, padx=(10, 0), pady=(10, 66))
        # self.BTN_SAVE.bind('<Button-1>', lambda e, mode="iris": self.commands['__iris_click'](e, kwargs['img_path'], kwargs['eye']))
        self.BTN_HELP = tk.Button(self.PANEL_M_BOTTOM_3, bg="#47bac1", image=self.images['btn_img_help_disable'], border=0, height=56, width=56)
        self.BTN_HELP.grid(row=0, column=1, padx=(10, 0), pady=(10, 66))
        # self.BTN_HELP.bind('<Button-1>', lambda e, mode="iris": self.commands['__iris_click'](e, kwargs['img_path'], kwargs['eye']))
        self.BTN_DYNAMICS = tk.Button(self.PANEL_M_BOTTOM_3, bg="#47bac1", image=self.images['btn_img_dynamics_disable'], border=0, height=56, width=56)
        self.BTN_DYNAMICS.grid(row=0, column=2, padx=(10, 0), pady=(10, 66))
        self.BTN_DYNAMICS.bind('<Button-1>', lambda e: self.commands['__dynamics_click'](e, ))

    def get_form(self, t):
        self.LABEL_CONCLUSION_3.configure(text=t)



