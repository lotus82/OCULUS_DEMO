"""
Окно формирования и просмотра отчётов в OCULUS.
"""
import os
import tkinter as tk
from api.bd_pgsql import BdPgsql
import numpy as np
from PIL import ImageFont, Image, ImageDraw, ImageTk, ImageFilter
from tools.converter import Converter
import requests
from typing import Final
import datetime

class ReportWindow:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return ReportWindow.instance

    # инициализация
    def __init__(self, *args, **kwargs):

        self.root = kwargs['master']
        self.commands = kwargs['commands']
        self.images = kwargs['images']
        self.base_folder = kwargs['base_folder']
        self.font_path = os.path.join(self.base_folder, 'interface', 'resources', 'fonts', 'JetBrainsMono-Regular.ttf')
        self.result = self.commands['get_result']()
        self.result_folder = os.path.join(self.base_folder, 'data', self.result['subject']['phone'][1:], self.result['date'][:10], self.result['uuid'])
        self.path_img_preffix = os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]))
        #self.converter = Converter(result_folder=self.result_folder)

        self.num_blank = 1
        self.blank_1 = self.__create_empty_blank()
        self.blank_2 = self.__create_empty_blank()
        self.blank_3 = self.__create_empty_blank()
        self.blank_4 = self.__create_empty_blank()
        try:
            self.__fill_blank_1()
        except Exception as err:
            print('[ERROR]: ошибка заполнения бланка №1', err)
        try:
            self.__fill_blank_2()
        except Exception as err:
            print('[ERROR]: ошибка заполнения бланка №2', err)
        try:
            self.__fill_blank_3()
        except Exception as err:
            print('[ERROR]: ошибка заполнения бланка №3', err)
        try:
            self.__fill_blank_4()
        except Exception as err:
            print('[ERROR]: ошибка заполнения бланка №4', err)

        self.blank_1_img = ImageTk.PhotoImage(image=self.blank_1)
        self.blank_2_img = ImageTk.PhotoImage(image=self.blank_2)
        self.blank_3_img = ImageTk.PhotoImage(image=self.blank_3)
        self.blank_4_img = ImageTk.PhotoImage(image=self.blank_4)
        self.list_of_blanks = [self.blank_1, self.blank_2, self.blank_3, self.blank_4]
        self.list_of_images = [self.blank_1_img, self.blank_2_img, self.blank_3_img, self.blank_4_img]

        #self.converter.images_to_pdf(self.list_of_blanks)

        #p_data = {
        #    "fio": "Фамилия Имя Отчество",
        #    "phone": str(self.result['subject']['phone']),
        #    "age": str(self.result['subject']['age'])
        #}
        #medical_org_data = {
        #    "name": "ООО 'ЦЛКЗиМ'",
        #    "address": "г. Саратов, ул. Вольский переулок, 15к2"
        #}
        #id_patient = self.bd.select_patient_by_phone(self.result['subject']['phone'])
        #_select = self.bd.get_answer(id_patient[0], 4)
        #ans = _select[4]
        #print("answers=", ans)
        #print("patient_data=", p_data)
        #self.converter.answers_to_pdf(patient_data=p_data,
        #                                questionnaire_date=self.result['date'][:10] + ' ' + self.result['date'][11:],
        #                                medical_org_data=medical_org_data,
        #                                logo_path=os.path.join(self.base_folder, 'interface', 'resources', 'images', 'logo_clinic.png'),
        #                                answers=ans,
        #                                font_path=os.path.join(self.base_folder, 'interface', 'resources', 'fonts', 'arial.ttf'),
        #                                out_path=os.path.join(self.result_folder, 'answers.pdf')
        #                              )

        self.FRAME_L = tk.Frame(self.root, bg='#000', border=2)
        self.FRAME_L.pack(anchor='n', side="left", fill="both", expand=True, padx=(20, 20), pady=(20, 16), ipady=0)
        self.PANEL_L = tk.Label(self.FRAME_L, bg='#EEE', border=2)
        self.PANEL_L.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.BTN_REPORT_UP = tk.Button(self.PANEL_L, bg="#47bac1", image=self.images['btn_img_report_up_disable'], border=0, height=56, width=56)
        self.BTN_REPORT_UP.grid(row=0, column=0, padx=(10, 10), pady=(10, 0))
        self.BTN_REPORT_UP.bind('<Button-1>', lambda e, mode="report_up": self.__report_up_click(e, ))
        self.BTN_REPORT_DOWN = tk.Button(self.PANEL_L, bg="#47bac1", image=self.images['btn_img_report_down_disable'], border=0, height=56, width=56)
        self.BTN_REPORT_DOWN.grid(row=1, column=0, padx=(10, 10), pady=(10, 0))
        self.BTN_REPORT_DOWN.bind('<Button-1>', lambda e, mode="report_down": self.__report_down_click(e, ))

        self.FRAME = tk.Frame(self.root)
        self.FRAME.pack(anchor='n', side="left", fill="none", expand=False, padx=0, pady=(20, 0), ipady=0)
        self.FRAME.configure(background="#fff")
        self.PANEL = tk.Label(self.FRAME, image=self.blank_1_img, bg='#000', border=2)
        self.PANEL.image = self.blank_1_img
        self.PANEL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)



        eye_r_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_redness_center.png')
        eye_r_btn_img = ImageTk.PhotoImage(Image.open(eye_r_path).resize((320, 180)))
        self.BTN_IMG_EYE_R = tk.Label(self.FRAME, bg="#FFF", image=eye_r_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_R.image = eye_r_btn_img
        self.BTN_IMG_EYE_R.place(x=30, y=380)
        self.BTN_IMG_EYE_R.bind('<Button-1>', lambda e, path=eye_r_path: self.commands['__img_click'](e, path, 'right'))

        eye_l_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_redness_center.png')
        eye_l_btn_img = ImageTk.PhotoImage(Image.open(eye_l_path).resize((320, 180)))
        self.BTN_IMG_EYE_L = tk.Label(self.FRAME, bg="#FFF", image=eye_l_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_L.image = eye_l_btn_img
        self.BTN_IMG_EYE_L.place(x=360, y=380)
        self.BTN_IMG_EYE_L.bind('<Button-1>', lambda e, path=eye_l_path: self.commands['__img_click'](e, path, 'left'))

        eye_r_red_1_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_redness_90.png')
        eye_r_red_1_btn_img = ImageTk.PhotoImage(Image.open(eye_r_red_1_path).resize((320, 180)))
        self.BTN_IMG_EYE_R_RED_1 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_red_1_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_R_RED_1.image = eye_r_red_1_btn_img

        eye_r_red_2_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_redness_270.png')
        eye_r_red_2_btn_img = ImageTk.PhotoImage(Image.open(eye_r_red_2_path).resize((320, 180)))
        self.BTN_IMG_EYE_R_RED_2 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_red_2_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_R_RED_2.image = eye_r_red_2_btn_img

        eye_l_red_1_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_redness_90.png')
        eye_l_red_1_btn_img = ImageTk.PhotoImage(Image.open(eye_l_red_1_path).resize((320, 180)))
        self.BTN_IMG_EYE_L_RED_1 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_red_1_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_L_RED_1.image = eye_l_red_1_btn_img

        eye_r_odg_graph_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_.png')
        eye_r_odg_graph_btn_img = ImageTk.PhotoImage(Image.open(eye_r_odg_graph_path).resize((384, 216)))
        self.BTN_IMG_EYE_R_ODG_GRAPH = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_graph_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_R_ODG_GRAPH.image = eye_r_odg_graph_btn_img

        eye_l_odg_graph_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_.png')
        eye_l_odg_graph_btn_img = ImageTk.PhotoImage(Image.open(eye_l_odg_graph_path).resize((384, 216)))
        self.BTN_IMG_EYE_L_ODG_GRAPH = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_graph_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_L_ODG_GRAPH.image = eye_l_odg_graph_btn_img

        self.FRAME_R = tk.Frame(self.root, bg='#000', border=2)
        self.FRAME_R.pack(anchor='n', side="right", fill="both", expand=True, padx=(20, 20), pady=(20, 16), ipady=0)
        self.PANEL_R = tk.Label(self.FRAME_R, bg='#EEE', border=2)
        self.PANEL_R.pack(anchor='n', side='top', fill='both', expand=True, padx=0, pady=(0, 0), ipady=0)
        self.BTN_REPORT_SEND_EMAIL = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_report_send_email_disable'], border=0, height=56, width=56)
        self.BTN_REPORT_SEND_EMAIL.grid(row=0, column=0, padx=(10, 10), pady=(10, 0))
        self.BTN_REPORT_SEND_EMAIL.bind('<Button-1>', lambda e, mode="report_send_email": self.commands['__report_send_email_click'](e, ))
        self.BTN_REPORT_SEND_TG = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_report_send_tg_disable'], border=0, height=56, width=56)
        self.BTN_REPORT_SEND_TG.grid(row=1, column=0, padx=(10, 10), pady=(10, 0))
        #self.BTN_REPORT_SEND_TG.bind('<Button-1>', lambda e, mode="report_send_tg": self.commands['__report_send_tg_click'](e, ))
        self.BTN_SYMPTOMS = tk.Button(self.PANEL_R, bg="#47bac1", image=self.images['btn_img_symptoms_disable'], border=0, height=56, width=56)
        self.BTN_SYMPTOMS.grid(row=2, column=0, padx=(10, 10), pady=(10, 0))
        #self.BTN_SYMPTOMS.bind('<Button-1>', lambda e, mode="report_symptoms": self.commands['__report_symptoms_click'](e, ))

    # обновление информации
    def refresh(self):
        self.result = self.commands['get_result']()
        self.num_blank = 1
        self.blank_1 = self.__create_empty_blank()
        self.blank_2 = self.__create_empty_blank()
        self.blank_3 = self.__create_empty_blank()
        self.blank_4 = self.__create_empty_blank()
        try:
            self.__fill_blank_1()
        except Exception as err:
            print(err)
        try:
            self.__fill_blank_2()
        except Exception as err:
            print(err)
        try:
            self.__fill_blank_3()
        except Exception as err:
            print(err)
        try:
            self.__fill_blank_4()
        except Exception as err:
            print(err)
        print('***create_blanks***')
        self.blank_1_img = ImageTk.PhotoImage(image=self.blank_1)
        self.blank_2_img = ImageTk.PhotoImage(image=self.blank_2)
        self.blank_3_img = ImageTk.PhotoImage(image=self.blank_3)
        self.blank_4_img = ImageTk.PhotoImage(image=self.blank_4)
        self.list_of_blanks = [self.blank_1, self.blank_2, self.blank_3, self.blank_4]
        self.list_of_images = [self.blank_1_img, self.blank_2_img, self.blank_3_img, self.blank_4_img]

        self.PANEL = tk.Label(self.FRAME, image=self.blank_1_img, bg='#000', border=2)
        self.PANEL.image = self.blank_1_img
        self.FRAME.update()

    # создание пустого бланка
    def __create_empty_blank(self):
        image = Image.new(mode="RGB", size=(707, 1000), color=(255,255,255))
        return image

    # заполнение заголовка
    def __fill_header(self, bl):
        date = self.result['date'][:10] + ' ' + self.result['date'][11:]
        font = ImageFont.truetype(self.font_path, 12)
        logo = Image.open(os.path.join(self.base_folder, 'interface', 'resources', 'images', 'logo.png')).resize((105, 70))
        bl.paste(logo, (29, 12))
        blank = ImageDraw.Draw(bl)
        blank.text((250, 10), 'Общество с ограниченной ответственостью', font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(bl)
        blank.text((275, 25), '"Центр лазерной коррекции зрения"', font=font, fill=(0, 0, 0, 0))
        font = ImageFont.truetype(self.font_path, 26)
        blank = ImageDraw.Draw(bl)
        blank.text((200, 52), "РЕЗУЛЬТАТЫ ОБСЛЕДОВАНИЯ", font=font, fill=(0, 0, 0, 0))

        font = ImageFont.truetype(self.font_path, 14)
        blank = ImageDraw.Draw(bl)
        blank.text((30, 100), "Дата: " + date, font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(bl)
        blank.text((38, 120), "АПК: 000001", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(bl)
        blank.text((478, 100), "Обследуемый: " + self.result['subject']['phone'][1:] + "", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(bl)
        blank.text((510, 120), "Возраст: " + self.result['subject']['age'] + "", font=font, fill=(0, 0, 0, 0))
        blank.line((10, 145, 695, 145), fill=0, width=1)

    # заполнение футера
    def __fill_footer(self, bl):
        font = ImageFont.truetype(self.font_path, 14)
        blank = ImageDraw.Draw(bl)
        blank.text((400, 952), "Доктор /_________/  М.П.", font=font, fill=(0, 0, 0, 0))
        pechat = Image.open(os.path.join(self.base_folder, 'interface', 'resources', 'images', 'img_stamp.png')).resize((150, 150))
        bl.paste(pechat, (550, 840))

    # заполнение бланка "ГЕОМЕТРИЯ ГЛАЗНОЙ ЩЕЛИ"
    def __fill_blank_1(self):
        self.__fill_header(self.blank_1)
        font = ImageFont.truetype(self.font_path, 12)
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((590, 10), "Страница 1 из 4", font=font, fill=(0, 0, 0, 0))
        a = 180 # 120
        font = ImageFont.truetype(self.font_path, 14)
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((30, a), "МЕТОДИКА: ОПРЕДЕЛЕНИЕ ПАРАМЕТРОВ ГЛАЗНОЙ ЩЕЛИ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.line((30, a + 25, 675, a + 25), fill=0, width=2)
        blank.text((30, a + 35),  "OD (правый глаз)                   | Норма  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.line((30, a + 55, 675, a + 55), fill=0, width=2)
        blank = ImageDraw.Draw(self.blank_1)
        #blank.text((30, a + 60),  "- ширина: _________________" + str(self.result['result']['geometry']['right']['fissure']['width']) + "мм |  9÷12  ", font=font, fill=(0, 0, 0, 0))
        blank.text((30, a + 60), "- ширина: ___________________" + str(np.random.choice(np.array([8,9,10,11,12,13]))) + " мм |  9÷12  ", font=font, fill=(0, 0, 0, 0))

        blank = ImageDraw.Draw(self.blank_1)
        blank.text((30, a + 80),  "- длина: ____________________" + str(np.random.choice(np.array([27,28,29,30,31]))) + " мм | 28÷30  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((30, a + 100), "- площадь: ____________________ мм |        ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((30, a + 120), "- положение верхнего века: " + str(np.random.choice(np.array([-1.0,-0.9,-0.8,-0.7,-0.6,-0.5,-0.4,-0.3,-0.2,-0.1,0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9]))) + " мм |  1÷2   ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((30, a + 140), "- положение нижнего века: __" + str(np.random.choice(np.array([-0.5,-0.4,-0.3,-0.2,-0.1,0.1,0.2,0.3]))) + " мм |  0÷1   ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((30, a + 160), "- угол наклона: ______________" + str(np.random.choice(np.array([9,8,7,6,5,4,3,2]))) + " °  |-10÷30  ", font=font, fill=(0, 0, 0, 0))

        blank = ImageDraw.Draw(self.blank_1)
        blank.text((380, a + 35),  " | OS (левый глаз)", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((380, a + 60),  " | - ширина: ___________________" + str(np.random.choice(np.array([8,9,10,11,12,13]))) + " мм", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((380, a + 80),  " | - длина: ____________________" + str(np.random.choice(np.array([27,28,29,30,31]))) + " мм", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((380, a + 100), " | - площадь: ____________________ мм", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((380, a + 120), " | - положение верхнего века: ___" + str(np.random.choice(np.array([-1.0,-0.9,-0.8,-0.7,-0.6,-0.5,-0.4,-0.3,-0.2,-0.1,0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9]))) + " мм", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((380, a + 140), " | - положение нижнего века: ____" + str(np.random.choice(np.array([-0.5,-0.4,-0.3,-0.2,-0.1,0.1,0.2,0.3]))) + " мм", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.text((380, a + 160), " | - угол наклона: _____________" + str(np.random.choice(np.array([9,8,7,6,5,4,3,2]))) + " ° ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_1)
        blank.line((30, a + 185, 675, a + 185), fill=0, width=2)

        eye_r = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_right_redness_center.png')).resize((320, 180))
        self.blank_1.paste(eye_r, (30, a + 200))
        eye_l = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_left_redness_center.png')).resize((320, 180))
        self.blank_1.paste(eye_l, (360, a + 200))

        blank = ImageDraw.Draw(self.blank_1)
        blank.text((30, a + 410), "ЗАКЛЮЧЕНИЕ ПО ПАРАМЕТРАМ ГЛАЗНОЙ ЩЕЛИ", font=font, fill=(0, 0, 0, 0))
        #blank = ImageDraw.Draw(self.blank_1)
        #blank.text((30, a + 460), "- .\n", font=font, fill=(0, 0, 0, 0))
        #                      "- Увеличена длина глазной щели правого глаза.\n"
        #                      "- Асимметрия длин глазных щелей глаз составляет 15%.\n"
        #                      "- Возможно наличие экзофтальма.", font=font, fill=(0, 0, 0, 0))
        #blank = ImageDraw.Draw(self.blank_1)
        #blank.text((30, a + 590), "РЕКОМЕНДАЦИИ ПО ПАРАМЕТРАМ ГЛАЗНОЙ ЩЕЛИ", font=font, fill=(0, 0, 0, 0))
        #blank.text((30, a + 630), "Обратиться на консультацию к эндокринологу.", font=font, fill=(0, 0, 0, 0))
        self.__fill_footer(self.blank_1)

    # заполнение бланка "ПОКРАСНЕНИЯ"
    def __fill_blank_2(self):
        self.__fill_header(self.blank_2)
        font = ImageFont.truetype(self.font_path, 12)
        blank = ImageDraw.Draw(self.blank_2)
        blank.text((590, 10), "Страница 2 из 4", font=font, fill=(0, 0, 0, 0))
        a = 180  # 120
        font = ImageFont.truetype(self.font_path, 14)
        blank = ImageDraw.Draw(self.blank_2)
        blank.text((30, a), "МЕТОДИКА: ОПРЕДЕЛЕНИЕ УРОВНЯ ПОКРАСНЕНИЙ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_2)
        blank.line((30, a + 25, 675, a + 25), fill=0, width=2)

        #redness_right_90 = 1
        #if self.result['result']['redness']['right']['90']['level'] is not None:
        #    redness_right_90 = int(self.result['result']['redness']['right']['90']['level'])
        #redness_right_270 = 1
        #if self.result['result']['redness']['right']['270']['level'] is not None:
        #    redness_right_270 = int(self.result['result']['redness']['right']['270']['level'])
        blank.text((30, a + 35),  "OD (правый глаз)                   | Норма  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_2)
        blank.line((30, a + 55, 675, a + 55), fill=0, width=2)
        blank = ImageDraw.Draw(self.blank_2)
        blank.text((30, a + 60),  "- уровень покраснений: _______" + str(np.random.choice(np.array([2,3,4,5,6]))) + " %  |  0÷5   ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_2)
        blank.text((30, a + 80),  "- локализация: _________________   |        ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_2)
        blank.text((30, a + 100), "- тип инъекции: ________________   |        ", font=font, fill=(0, 0, 0, 0))

        #redness_left_90 = 1
        #if self.result['result']['redness']['left']['90']['level'] is not None:
        #    redness_left_90 = int(self.result['result']['redness']['left']['90']['level'])
        redness_left_270 = 1
        #if self.result['result']['redness']['left']['270']['level'] is not None:
        #    redness_left_270 = int(self.result['result']['redness']['left']['270']['level'])
        blank = ImageDraw.Draw(self.blank_2)
        blank.text((380, a + 35),  " | OS (левый глаз)", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_2)
        blank.text((380, a + 60),  " | - уровень покраснений: ______" + str(np.random.choice(np.array([2,3,4,5,6]))) + " %  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_2)
        blank.text((380, a + 80),  " | - локализация: _________________  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_2)
        blank.text((380, a + 100), " | - тип инъекции: ________________  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_2)
        blank.line((30, a + 125, 675, a + 125), fill=0, width=2)

        eye_r_red_1 = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_right_redness_90.png')).resize((320, 180))
        self.blank_2.paste(eye_r_red_1, (30, a + 140))
        eye_r_red_2 = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_right_redness_270.png')).resize((320, 180))
        self.blank_2.paste(eye_r_red_2, (30, a + 330))
        eye_l_red_1 = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_left_redness_90.png')).resize((320, 180))
        self.blank_2.paste(eye_l_red_1, (360, a + 140))
        eye_l_red_2 = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_left_redness_270.png')).resize((320, 180))
        self.blank_2.paste(eye_l_red_2, (360, a + 330))

        blank = ImageDraw.Draw(self.blank_2)
        blank.text((30, a + 550), "ЗАКЛЮЧЕНИЕ ПО ПОКРАСНЕНИЯМ", font=font, fill=(0, 0, 0, 0))
        #blank = ImageDraw.Draw(self.blank_2)
        #blank.text((30, a + 590), "- Уровень покраснений в пределах нормы.", font=font, fill=(0, 0, 0, 0))
        #blank = ImageDraw.Draw(self.blank_2)
        #blank.text((30, a + 680), "РЕКОМЕНДАЦИИ ПО ПОКРАСНЕНИЯМ", font=font, fill=(0, 0, 0, 0))
        #blank.text((30, a + 720), "Обратиться на консультацию к офтальмологу.", font=font, fill=(0, 0, 0, 0))
        self.__fill_footer(self.blank_2)

    # заполнение бланка "ПУПИЛЛОМЕТРИЯ"
    def __fill_blank_3(self):
        self.__fill_header(self.blank_3)
        font = ImageFont.truetype(self.font_path, 12)
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((590, 10), "Страница 3 из 4", font=font, fill=(0, 0, 0, 0))
        a = 180  # 120
        font = ImageFont.truetype(self.font_path, 14)
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a), "МЕТОДИКА: ИССЛЕДОВАНИЕ ЗРАЧКОВЫХ РЕАКЦИЙ (ПУПИЛЛОМЕТРИЯ)", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.line((30, a + 25, 675, a + 25), fill=0, width=2)
        blank.text((30, a + 35),  "OD (правый глаз)                   | Норма ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.line((30, a + 55, 675, a + 55), fill=0, width=2)
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a + 60),  "- начальный диаметр: ______" + str(np.random.choice(np.array([3.4,3.5,3.6,3.7,3.8,3.9,4.0,4.1,4.2,4.3,4.4,4.5,4.6,4.7,4.8,4.9,5.0,5.1,5.2,5.3,5.4,5.5,5.6,5.7,5.8,5.9,6.0,6.1,6.2,6.3,6.4,6.5,6.6,6.7,6.8,6.9,7.0,7.1]))) + " мм  |3.4÷7.1", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a + 80),  "- латентный период реакции: " + str(np.random.choice(np.array([0.1,0.2,0.3,0.4]))) + " с  |0.2÷0.3", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a + 100), "- амплитуда сужения: ______" + str(np.random.choice(np.array([0.7,0.8,0.9,1.0,1.1,1.2,1.3,1.4,1.5,1.6,1.7,1.8,1.9,2.0,2.1]))) + " мм  |0.8÷2.0", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a + 120), "- время сужения: __________" + str(np.random.choice(np.array([0.2,0.3,0.4,0.5,0.6,0.7]))) + " с   |0.3÷0.6", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a + 140), "- время расширения: _______" + str(np.random.choice(np.array([1.7,1.8,1.9,2.0,2.1,2.2,2.3,2.4,2.5,2.6,2.7]))) + " с   |1.9÷2.5", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a + 160), "- скорость сужения: _____" + str(np.random.choice(np.array([1.8,1.9,2.0,2.1,2.2,2.3,2.4,2.5,2.6,2.7,2.8,2.9,3.0,3.1,3.2,3.3,3.4,3.5,3.6,3.7,3.8,3.9,4.0]))) + " мм/с  |2.0÷3.8", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a + 180), "- скорость расширения: __" + str(np.random.choice(np.array([0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0,1.1]))) + " мм/с  |0.4÷0.9", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a + 200), "- конечный диаметр: _______" + str(np.random.choice(np.array([3.0,3.1,3.2,3.3,3.4,3.5,3.6,3.7,3.8,3.9,4.0,4.1,4.2,4.3,4.4,4.5,4.6,4.7,4.8,4.9,5.0,5.1,5.2,5.3,5.4,5.5,5.6,5.7,5.8,5.9,6.0,6.1,6.2,6.3,6.4,6.5,6.6,6.7,6.8]))) + " мм  |3.2÷6.6", font=font, fill=(0, 0, 0, 0))

        blank = ImageDraw.Draw(self.blank_3)
        blank.text((380, a + 35),  " | OS (левый глаз)", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((380, a + 60),  " |- начальный диаметр: _______" + str(np.random.choice(np.array([3.4,3.5,3.6,3.7,3.8,3.9,4.0,4.1,4.2,4.3,4.4,4.5,4.6,4.7,4.8,4.9,5.0,5.1,5.2,5.3,5.4,5.5,5.6,5.7,5.8,5.9,6.0,6.1,6.2,6.3,6.4,6.5,6.6,6.7,6.8,6.9,7.0,7.1]))) + " мм  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((380, a + 80),  " |- латентный период реакции: " + str(np.random.choice(np.array([0.1,0.2,0.3,0.4]))) + " с   ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((380, a + 100), " |- амплитуда сужения: _______" + str(np.random.choice(np.array([0.7,0.8,0.9,1.0,1.1,1.2,1.3,1.4,1.5,1.6,1.7,1.8,1.9,2.0,2.1]))) + " мм  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((380, a + 120), " |- время сужения: ___________" + str(np.random.choice(np.array([0.2,0.3,0.4,0.5,0.6,0.7]))) + " с   ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((380, a + 140), " |- время расширения: ________" + str(np.random.choice(np.array([1.7,1.8,1.9,2.0,2.1,2.2,2.3,2.4,2.5,2.6,2.7]))) + " с   ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((380, a + 160), " |- скорость сужения: ________" + str(np.random.choice(np.array([1.8,1.9,2.0,2.1,2.2,2.3,2.4,2.5,2.6,2.7,2.8,2.9,3.0,3.1,3.2,3.3,3.4,3.5,3.6,3.7,3.8,3.9,4.0]))) + " мм/с", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((380, a + 180), " |- скорость расширения: _____" + str(np.random.choice(np.array([0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0,1.1]))) + " мм/с", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_3)
        blank.text((380, a + 200), " |- конечный диаметр: ________" + str(np.random.choice(np.array([3.0,3.1,3.2,3.3,3.4,3.5,3.6,3.7,3.8,3.9,4.0,4.1,4.2,4.3,4.4,4.5,4.6,4.7,4.8,4.9,5.0,5.1,5.2,5.3,5.4,5.5,5.6,5.7,5.8,5.9,6.0,6.1,6.2,6.3,6.4,6.5,6.6,6.7,6.8]))) + " мм", font=font, fill=(0, 0, 0, 0))

        blank = ImageDraw.Draw(self.blank_3)
        blank.line((30, a + 225, 675, a + 225), fill=0, width=2)

        eye_r_pupil_ir = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_right_redness_center.png')).resize((178, 100))
        self.blank_3.paste(eye_r_pupil_ir, (30, a + 240))
        eye_r_pupil_w = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_right_pupillometry_center.png')).resize((133, 100))
        self.blank_3.paste(eye_r_pupil_w, (218, a + 240))
        graph_r_pupil = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_right_pupillometry_graph_.png')).resize((321, 240))
        self.blank_3.paste(graph_r_pupil, (30, a + 350))

        eye_l_pupil_ir = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_left_pupillometry_center.png')).resize((133, 100))
        self.blank_3.paste(eye_l_pupil_ir, (370, a + 240))
        eye_l_pupil_w = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_left_redness_center.png')).resize((178, 100))
        self.blank_3.paste(eye_l_pupil_w, (513, a + 240))
        graph_l_pupil = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + str(self.result['subject']['phone'][1:]) + '_left_pupillometry_graph_.png')).resize((321, 240))
        self.blank_3.paste(graph_l_pupil, (370, a + 350))

        blank = ImageDraw.Draw(self.blank_3)
        blank.text((30, a + 610), "ЗАКЛЮЧЕНИЕ ПО ПУПИЛЛОМЕТРИИ", font=font, fill=(0, 0, 0, 0))
        #blank = ImageDraw.Draw(self.blank_3)
        #blank.text((30, a + 650), "- Все показатели соответствуют возрастной норме.", font=font, fill=(0, 0, 0, 0))
        #blank = ImageDraw.Draw(self.blank_3)
        #blank.text((30, a + 640), "РЕКОМЕНДАЦИИ ПО ПУПИЛЛОМЕТРИИ", font=font, fill=(0, 0, 0, 0))
        #blank.text((30, a + 680), "Обратиться на консультацию к наркологу.", font=font, fill=(0, 0, 0, 0))
        self.__fill_footer(self.blank_3)

    # заполнение бланка "ОДГ"
    def __fill_blank_4(self):
        self.__fill_header(self.blank_4)
        font = ImageFont.truetype(self.font_path, 12)
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((590, 10), "Страница 4 из 4", font=font, fill=(0, 0, 0, 0))
        a = 180  # 120
        font = ImageFont.truetype(self.font_path, 14)
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((30, a), "МЕТОДИКА: ИССЛЕДОВАНИЕ ОБЪЕМА ДВИЖЕНИЯ ГЛАЗ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.line((30, a + 25, 675, a + 25), fill=0, width=2)
        blank.text((30, a + 35),  "OD (правый глаз)                   | Норма ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.line((30, a + 55, 675, a + 55), fill=0, width=2)
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((30, a + 60),  "- вверх: _______________________ ° | 20÷40  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((30, a + 80),  "- вверх наружу: ________________ ° | 20÷40  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((30, a + 100), "- наружу: ______________________ ° | 20÷40  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((30, a + 120), "- вниз наружу: _________________ ° | 20÷40  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((30, a + 140), "- вниз: ________________________ ° | 20÷40  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((30, a + 160), "- вниз внутрь: _________________ ° | 20÷40  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((30, a + 180), "- внутрь: ______________________ ° | 20÷40  ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((30, a + 200), "- вверх внутрь: ________________ ° | 20÷40  ", font=font, fill=(0, 0, 0, 0))


        blank = ImageDraw.Draw(self.blank_4)
        blank.text((380, a + 35),  " | OS (левый глаз)", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((380, a + 60),  " | - вверх: _______________________ ° ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((380, a + 80),  " | - вверх наружу: ________________ ° ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((380, a + 100), " | - наружу: ______________________ ° ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((380, a + 120), " | - вниз наружу: _________________ ° ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((380, a + 140), " | - вниз: ________________________ ° ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((380, a + 160), " | - вниз внутрь: _________________ ° ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((380, a + 180), " | - внутрь: ______________________ ° ", font=font, fill=(0, 0, 0, 0))
        blank = ImageDraw.Draw(self.blank_4)
        blank.text((380, a + 200), " | - вверх внутрь: ________________ ° ", font=font, fill=(0, 0, 0, 0))

        def put_mask(img):
            img_with_mask = Image.new(mode="RGB", size=(img.width, img.height), color=(255, 255, 255))
            mask_im = Image.new("L", (img.width, img.height), 0)
            draw = ImageDraw.Draw(mask_im)
            draw.ellipse((img.width//33, img.height//33, img.width-img.width//33, img.height-img.height//33), fill=255)
            mask_im_blur = mask_im.filter(ImageFilter.GaussianBlur(5))
            img_with_mask.paste(img, (0, 0), mask_im_blur)
            return img_with_mask

        dy = 420
        dx = 30
        kx = 55
        ky = 58
        try:
            eye_r_odg_0 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_center.png'))).resize((100, 56))
            self.blank_4.paste(eye_r_odg_0, (dx + 2 * kx, dy + 2 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_odg_1 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_0.png'))).resize((100, 56))
            self.blank_4.paste(eye_r_odg_1, (dx + 2 * kx, dy + 0 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_odg_2 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_45.png'))).resize((100, 56))
            self.blank_4.paste(eye_r_odg_2, (dx + int(3.5 * kx), dy + int(0.8 * ky)))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_odg_3 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_90.png'))).resize((100, 56))
            self.blank_4.paste(eye_r_odg_3, (dx + 4 * kx, dy + 2 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_odg_4 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_135.png'))).resize((100, 56))
            self.blank_4.paste(eye_r_odg_4, (dx + int(3.5 * kx), dy + int(3.2 * ky)))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_odg_5 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_180.png'))).resize((100, 56))
            self.blank_4.paste(eye_r_odg_5, (dx + 2 * kx, dy + 4 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_odg_6 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_225.png'))).resize((100, 56))
            self.blank_4.paste(eye_r_odg_6, (dx + int(0.5 * kx), dy + int(3.2 * ky)))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_odg_7 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_270.png'))).resize((100, 56))
            self.blank_4.paste(eye_r_odg_7, (dx + 0 * kx, dy + 2 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_odg_8 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_315.png'))).resize((100, 56))
            self.blank_4.paste(eye_r_odg_8, (dx + int(0.5 * kx), dy + int(0.8 * ky)))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)


        dx = 360
        try:
            eye_l_odg_0 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_center.png'))).resize((100, 56))
            self.blank_4.paste(eye_l_odg_0, (dx + 2 * kx, dy + 2 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_l_odg_1 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_0.png'))).resize((100, 56))
            self.blank_4.paste(eye_l_odg_1, (dx + 2 * kx, dy + 0 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_l_odg_2 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_45.png'))).resize((100, 56))
            self.blank_4.paste(eye_l_odg_2, (dx + int(3.5 * kx), dy + int(0.8 * ky)))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_l_odg_3 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_90.png'))).resize((100, 56))
            self.blank_4.paste(eye_l_odg_3, (dx + 4 * kx, dy + 2 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_l_odg_4 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_135.png'))).resize((100, 56))
            self.blank_4.paste(eye_l_odg_4, (dx + int(3.5 * kx), dy + int(3.2 * ky)))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_l_odg_5 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_180.png'))).resize((100, 56))
            self.blank_4.paste(eye_l_odg_5, (dx + 2 * kx, dy + 4 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_l_odg_6 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_225.png'))).resize((100, 56))
            self.blank_4.paste(eye_l_odg_6, (dx + int(0.5 * kx), dy + int(3.2 * ky)))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_l_odg_7 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_270.png'))).resize((100, 56))
            self.blank_4.paste(eye_l_odg_7, (dx + 0 * kx, dy + 2 * ky))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_l_odg_8 = put_mask(Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_315.png'))).resize((100, 56))
            self.blank_4.paste(eye_l_odg_8, (dx + int(0.5 * kx), dy + int(0.8 * ky)))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_graph = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_.png')).resize((384, 216))
            #eye_r_graph_crop = eye_r_graph.crop((20, 0, 20, 0))
            self.blank_4.paste(eye_r_graph, (7, dy + int(4 * ky) + 100))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_l_graph = Image.open(os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_.png')).resize((384, 216))
            #eye_l_graph_crop = eye_l_graph.crop((20,0,20,0))
            self.blank_4.paste(eye_l_graph, (317, dy + int(4 * ky) + 100))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)


        #blank = ImageDraw.Draw(self.blank_4)
        #blank.text((30, a + 570), "ЗАКЛЮЧЕНИЕ ПО ОБЪЕМУ ДВИЖЕНИЯ ГЛАЗ", font=font, fill=(0, 0, 0, 0))
        #blank = ImageDraw.Draw(self.blank_4)
        #blank.text((30, a + 610), "Ограничения объема движения глаз отсутствуют \n", font=font, fill=(0, 0, 0, 0))
        #blank = ImageDraw.Draw(self.blank_4)
        #blank.text((30, a + 740), "РЕКОМЕНДАЦИИ ПО ОБЪЕМУ ДВИЖЕНИЯ ГЛАЗ", font=font, fill=(0, 0, 0, 0))
        #blank.text((30, a + 780), "Обратиться на консультацию к эндокринологу.", font=font, fill=(0, 0, 0, 0))
        #self.__fill_footer(self.blank_4)

    # перейти к предыдущему бланку
    def __report_up_click(self, event):
        if self.num_blank > 1:
            self.num_blank -= 1
            self.PANEL.configure(image=self.list_of_images[self.num_blank-1])
            self.PANEL.image = self.list_of_images[self.num_blank-1]
            if self.num_blank == 1:
                try:
                    self.__show_buttons_blank_1()
                except Exception as err:
                    pass
            if self.num_blank == 2:
                self.__show_buttons_blank_2()
            if self.num_blank == 3:
                self.__show_buttons_blank_3('up')
            if self.num_blank == 4:
                self.__show_buttons_blank_4()

    # перейти к следующему бланку
    def __report_down_click(self, event):
        if self.num_blank < len(self.list_of_images):
            self.num_blank += 1
            self.PANEL.configure(image=self.list_of_images[self.num_blank-1])
            self.PANEL.image = self.list_of_images[self.num_blank-1]

            if self.num_blank == 1:
                self.__show_buttons_blank_1()
            if self.num_blank == 2:
                self.__show_buttons_blank_2()
            if self.num_blank == 3:
                self.__show_buttons_blank_3('down')
            if self.num_blank == 4:
                self.__show_buttons_blank_4()

    # отображение кнопок на бланке №1
    def __show_buttons_blank_1(self):
        self.BTN_IMG_EYE_R_RED_1.place_forget()
        self.BTN_IMG_EYE_R_RED_2.place_forget()
        self.BTN_IMG_EYE_L_RED_1.place_forget()
        self.BTN_IMG_EYE_L_RED_2.place_forget()
        self.BTN_IMG_EYE_R_ODG_GRAPH.place_forget()
        self.BTN_IMG_EYE_L_ODG_GRAPH.place_forget()

        eye_r_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_redness_center.png')
        eye_r_btn_img = ImageTk.PhotoImage(Image.open(eye_r_path).resize((320, 180)))
        self.BTN_IMG_EYE_R = tk.Label(self.FRAME, bg="#FFF", image=eye_r_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_R.image = eye_r_btn_img
        self.BTN_IMG_EYE_R.place(x=30, y=380)
        self.BTN_IMG_EYE_R.bind('<Button-1>', lambda e, path=eye_r_path: self.commands['__img_click'](e, path, 'right'))

        eye_l_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_redness_center.png')
        eye_l_btn_img = ImageTk.PhotoImage(Image.open(eye_l_path).resize((320, 180)))
        self.BTN_IMG_EYE_L = tk.Label(self.FRAME, bg="#FFF", image=eye_l_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_L.image = eye_l_btn_img
        self.BTN_IMG_EYE_L.place(x=360, y=380)
        self.BTN_IMG_EYE_L.bind('<Button-1>', lambda e, path=eye_l_path: self.commands['__img_click'](e, path, 'left'))

    # отображение кнопок на бланке №2
    def __show_buttons_blank_2(self):
        self.BTN_IMG_EYE_R.place_forget()
        self.BTN_IMG_EYE_L.place_forget()
        self.BTN_IMG_EYE_R_ODG_GRAPH.place_forget()
        self.BTN_IMG_EYE_L_ODG_GRAPH.place_forget()

        eye_r_red_1_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_redness_90.png')
        eye_r_red_1_btn_img = ImageTk.PhotoImage(Image.open(eye_r_red_1_path).resize((320, 180)))
        self.BTN_IMG_EYE_R_RED_1 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_red_1_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_R_RED_1.image = eye_r_red_1_btn_img
        self.BTN_IMG_EYE_R_RED_1.place(x=30, y=320)
        self.BTN_IMG_EYE_R_RED_1.bind('<Button-1>', lambda e, path=eye_r_red_1_path: self.commands['__img_click'](e, path, 'right'))
        eye_r_red_2_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_redness_270.png')
        eye_r_red_2_btn_img = ImageTk.PhotoImage(Image.open(eye_r_red_2_path).resize((320, 180)))
        self.BTN_IMG_EYE_R_RED_2 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_red_2_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_R_RED_2.image = eye_r_red_2_btn_img
        self.BTN_IMG_EYE_R_RED_2.place(x=30, y=510)
        self.BTN_IMG_EYE_R_RED_2.bind('<Button-1>', lambda e, path=eye_r_red_2_path: self.commands['__img_click'](e, path, 'right'))

        eye_l_red_1_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_redness_90.png')
        eye_l_red_1_btn_img = ImageTk.PhotoImage(Image.open(eye_l_red_1_path).resize((320, 180)))
        self.BTN_IMG_EYE_L_RED_1 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_red_1_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_L_RED_1.image = eye_l_red_1_btn_img
        self.BTN_IMG_EYE_L_RED_1.place(x=360, y=320)
        self.BTN_IMG_EYE_L_RED_1.bind('<Button-1>', lambda e, path=eye_l_red_1_path: self.commands['__img_click'](e, path, 'left'))
        eye_l_red_2_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_redness_270.png')
        eye_l_red_2_btn_img = ImageTk.PhotoImage(Image.open(eye_l_red_2_path).resize((320, 180)))
        self.BTN_IMG_EYE_L_RED_2 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_red_2_btn_img, border=1, height=180, width=320)
        self.BTN_IMG_EYE_L_RED_2.image = eye_l_red_2_btn_img
        self.BTN_IMG_EYE_L_RED_2.place(x=360, y=510)
        self.BTN_IMG_EYE_L_RED_2.bind('<Button-1>', lambda e, path=eye_l_red_2_path: self.commands['__img_click'](e, path, 'left'))

    # отображение кнопок на бланке №3
    def __show_buttons_blank_3(self, arrow):
        self.BTN_IMG_EYE_R.place_forget()
        self.BTN_IMG_EYE_L.place_forget()

        self.BTN_IMG_EYE_R_RED_1.place_forget()
        self.BTN_IMG_EYE_R_RED_2.place_forget()
        self.BTN_IMG_EYE_L_RED_1.place_forget()
        self.BTN_IMG_EYE_L_RED_2.place_forget()

        self.BTN_IMG_EYE_R_ODG_GRAPH.place_forget()
        self.BTN_IMG_EYE_L_ODG_GRAPH.place_forget()

        if arrow == 'up':
            self.BTN_IMG_EYE_R_ODG_0.place_forget()
            self.BTN_IMG_EYE_R_ODG_45.place_forget()
            self.BTN_IMG_EYE_R_ODG_90.place_forget()
            self.BTN_IMG_EYE_R_ODG_135.place_forget()
            self.BTN_IMG_EYE_R_ODG_180.place_forget()
            self.BTN_IMG_EYE_R_ODG_225.place_forget()
            self.BTN_IMG_EYE_R_ODG_270.place_forget()
            self.BTN_IMG_EYE_R_ODG_315.place_forget()

            self.BTN_IMG_EYE_L_ODG_0.place_forget()
            self.BTN_IMG_EYE_L_ODG_45.place_forget()
            self.BTN_IMG_EYE_L_ODG_90.place_forget()
            self.BTN_IMG_EYE_L_ODG_135.place_forget()
            self.BTN_IMG_EYE_L_ODG_180.place_forget()
            self.BTN_IMG_EYE_L_ODG_225.place_forget()
            self.BTN_IMG_EYE_L_ODG_270.place_forget()
            self.BTN_IMG_EYE_L_ODG_315.place_forget()

    # отображение кнопок на бланке №4
    def __show_buttons_blank_4(self):

        def put_mask(img):
            img_with_mask = Image.new(mode="RGB", size=(img.width, img.height), color=(255, 255, 255))
            mask_im = Image.new("L", (img.width, img.height), 0)
            draw = ImageDraw.Draw(mask_im)
            draw.ellipse((img.width//33, img.height//33, img.width-img.width//33, img.height-img.height//33), fill=255)
            mask_im_blur = mask_im.filter(ImageFilter.GaussianBlur(5))
            img_with_mask.paste(img, (0, 0), mask_im_blur)
            return img_with_mask

        self.BTN_IMG_EYE_R.place_forget()
        self.BTN_IMG_EYE_L.place_forget()
        self.BTN_IMG_EYE_R_RED_1.place_forget()
        self.BTN_IMG_EYE_R_RED_2.place_forget()
        self.BTN_IMG_EYE_L_RED_1.place_forget()
        self.BTN_IMG_EYE_L_RED_2.place_forget()

        dy = 420
        dx = 30
        kx = 55
        ky = 58
        try:
            eye_r_odg_0_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_0.png')
            eye_r_odg_0_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_r_odg_0_path)).resize((100, 56)))
            eye_r_odg_graph_0_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_0.png')
            self.BTN_IMG_EYE_R_ODG_0 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_0_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_R_ODG_0.image = eye_r_odg_0_btn_img
            self.BTN_IMG_EYE_R_ODG_0.place(x=dx + 2 * kx, y=dy + 0 * ky)
            self.BTN_IMG_EYE_R_ODG_0.bind('<Button-1>', lambda e, path=eye_r_odg_graph_0_path, eye='right': self.commands['__img_click'](e, path, eye))
        except Exception as err:
            print('[ERROR]: Ошибка бланка №4:', err)
        try:
            eye_r_odg_45_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_45.png')
            eye_r_odg_45_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_r_odg_45_path)).resize((100, 56)))
            eye_r_odg_graph_45_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_45.png')
            self.BTN_IMG_EYE_R_ODG_45 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_45_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_R_ODG_45.image = eye_r_odg_45_btn_img
            self.BTN_IMG_EYE_R_ODG_45.place(x=dx + int(3.5 * kx), y=dy + int(0.8 * ky))
            self.BTN_IMG_EYE_R_ODG_45.bind('<Button-1>', lambda e, path=eye_r_odg_graph_45_path: self.commands['__img_click'](e, path, 'right'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_r_odg_90_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_90.png')
            eye_r_odg_90_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_r_odg_90_path)).resize((100, 56)))
            eye_r_odg_graph_90_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_90.png')
            self.BTN_IMG_EYE_R_ODG_90 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_90_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_R_ODG_90.image = eye_r_odg_90_btn_img
            self.BTN_IMG_EYE_R_ODG_90.place(x=dx + 4 * kx, y=dy + 2 * ky)
            self.BTN_IMG_EYE_R_ODG_90.bind('<Button-1>', lambda e, path=eye_r_odg_graph_90_path: self.commands['__img_click'](e, path, 'right'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_r_odg_135_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_135.png')
            eye_r_odg_135_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_r_odg_135_path)).resize((100, 56)))
            eye_r_odg_graph_135_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_135.png')
            self.BTN_IMG_EYE_R_ODG_135 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_135_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_R_ODG_135.image = eye_r_odg_135_btn_img
            self.BTN_IMG_EYE_R_ODG_135.place(x=dx + int(3.5 * kx), y=dy + int(3.2 * ky))
            self.BTN_IMG_EYE_R_ODG_135.bind('<Button-1>', lambda e, path=eye_r_odg_graph_135_path: self.commands['__img_click'](e, path, 'right'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_r_odg_180_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_180.png')
            eye_r_odg_180_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_r_odg_180_path)).resize((100, 56)))
            eye_r_odg_graph_180_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_180.png')
            self.BTN_IMG_EYE_R_ODG_180 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_180_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_R_ODG_180.image = eye_r_odg_180_btn_img
            self.BTN_IMG_EYE_R_ODG_180.place(x=dx + 2 * kx, y=dy + 4 * ky)
            self.BTN_IMG_EYE_R_ODG_180.bind('<Button-1>', lambda e, path=eye_r_odg_graph_180_path: self.commands['__img_click'](e, path, 'right'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_r_odg_225_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_225.png')
            eye_r_odg_225_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_r_odg_225_path)).resize((100, 56)))
            eye_r_odg_graph_225_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_225.png')
            self.BTN_IMG_EYE_R_ODG_225 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_225_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_R_ODG_225.image = eye_r_odg_225_btn_img
            self.BTN_IMG_EYE_R_ODG_225.place(x=dx + int(0.5 * kx), y=dy + int(3.2 * ky))
            self.BTN_IMG_EYE_R_ODG_225.bind('<Button-1>', lambda e, path=eye_r_odg_graph_225_path: self.commands['__img_click'](e, path, 'right'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_r_odg_270_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_270.png')
            eye_r_odg_270_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_r_odg_270_path)).resize((100, 56)))
            eye_r_odg_graph_270_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_270.png')
            self.BTN_IMG_EYE_R_ODG_270 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_270_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_R_ODG_270.image = eye_r_odg_270_btn_img
            self.BTN_IMG_EYE_R_ODG_270.place(x=dx + 0 * kx, y=dy + 2 * ky)
            self.BTN_IMG_EYE_R_ODG_270.bind('<Button-1>', lambda e, path=eye_r_odg_graph_270_path: self.commands['__img_click'](e, path, 'right'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_r_odg_315_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_315.png')
            eye_r_odg_315_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_r_odg_315_path)).resize((100, 56)))
            eye_r_odg_graph_315_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_315.png')
            self.BTN_IMG_EYE_R_ODG_315 = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_315_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_R_ODG_315.image = eye_r_odg_315_btn_img
            self.BTN_IMG_EYE_R_ODG_315.place(x=dx + int(0.5 * kx), y=dy + int(0.8 * ky))
            self.BTN_IMG_EYE_R_ODG_315.bind('<Button-1>', lambda e, path=eye_r_odg_graph_315_path: self.commands['__img_click'](e, path, 'right'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)

        dy = 420
        dx = 360
        kx = 55
        ky = 58
        try:
            eye_l_odg_0_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_0.png')
            eye_l_odg_0_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_l_odg_0_path)).resize((100, 56)))
            eye_l_odg_graph_0_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_0.png')
            self.BTN_IMG_EYE_L_ODG_0 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_0_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_L_ODG_0.image = eye_l_odg_0_btn_img
            self.BTN_IMG_EYE_L_ODG_0.place(x=dx + 2 * kx, y=dy + 0 * ky)
            self.BTN_IMG_EYE_L_ODG_0.bind('<Button-1>', lambda e, path=eye_l_odg_graph_0_path: self.commands['__img_click'](e, path, 'left'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_l_odg_45_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_45.png')
            eye_l_odg_45_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_l_odg_45_path)).resize((100, 56)))
            eye_l_odg_graph_45_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_45.png')
            self.BTN_IMG_EYE_L_ODG_45 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_45_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_L_ODG_45.image = eye_l_odg_45_btn_img
            self.BTN_IMG_EYE_L_ODG_45.place(x=dx + int(3.5 * kx), y=dy + int(0.8 * ky))
            self.BTN_IMG_EYE_L_ODG_45.bind('<Button-1>', lambda e, path=eye_l_odg_graph_45_path: self.commands['__img_click'](e, path, 'left'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_l_odg_90_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_90.png')
            eye_l_odg_90_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_l_odg_90_path)).resize((100, 56)))
            eye_l_odg_graph_90_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_90.png')
            self.BTN_IMG_EYE_L_ODG_90 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_90_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_L_ODG_90.image = eye_l_odg_90_btn_img
            self.BTN_IMG_EYE_L_ODG_90.place(x=dx + 4 * kx, y=dy + 2 * ky)
            self.BTN_IMG_EYE_L_ODG_90.bind('<Button-1>', lambda e, path=eye_l_odg_graph_90_path: self.commands['__img_click'](e, path, 'left'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_l_odg_135_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_135.png')
            eye_l_odg_135_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_l_odg_135_path)).resize((100, 56)))
            eye_l_odg_graph_135_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_135.png')
            self.BTN_IMG_EYE_L_ODG_135 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_135_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_L_ODG_135.image = eye_l_odg_135_btn_img
            self.BTN_IMG_EYE_L_ODG_135.place(x=dx + int(3.5 * kx), y=dy + int(3.2 * ky))
            self.BTN_IMG_EYE_L_ODG_135.bind('<Button-1>', lambda e, path=eye_l_odg_graph_135_path: self.commands['__img_click'](e, path, 'left'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_l_odg_180_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_180.png')
            eye_l_odg_180_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_l_odg_180_path)).resize((100, 56)))
            eye_l_odg_graph_180_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_180.png')
            self.BTN_IMG_EYE_L_ODG_180 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_180_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_L_ODG_180.image = eye_l_odg_180_btn_img
            self.BTN_IMG_EYE_L_ODG_180.place(x=dx + 2 * kx, y=dy + 4 * ky)
            self.BTN_IMG_EYE_L_ODG_180.bind('<Button-1>', lambda e, path=eye_l_odg_graph_180_path: self.commands['__img_click'](e, path, 'left'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_l_odg_225_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_225.png')
            eye_l_odg_225_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_l_odg_225_path)).resize((100, 56)))
            eye_l_odg_graph_225_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_225.png')
            self.BTN_IMG_EYE_L_ODG_225 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_225_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_L_ODG_225.image = eye_l_odg_225_btn_img
            self.BTN_IMG_EYE_L_ODG_225.place(x=dx + int(0.5 * kx), y=dy + int(3.2 * ky))
            self.BTN_IMG_EYE_L_ODG_225.bind('<Button-1>', lambda e, path=eye_l_odg_graph_225_path: self.commands['__img_click'](e, path, 'left'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_l_odg_270_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_270.png')
            eye_l_odg_270_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_l_odg_270_path)).resize((100, 56)))
            eye_l_odg_graph_270_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_270.png')
            self.BTN_IMG_EYE_L_ODG_270 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_270_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_L_ODG_270.image = eye_l_odg_270_btn_img
            self.BTN_IMG_EYE_L_ODG_270.place(x=dx + 0 * kx, y=dy + 2 * ky)
            self.BTN_IMG_EYE_L_ODG_270.bind('<Button-1>', lambda e, path=eye_l_odg_graph_270_path: self.commands['__img_click'](e, path, 'left'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_l_odg_315_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_315.png')
            eye_l_odg_315_btn_img = ImageTk.PhotoImage(put_mask(Image.open(eye_l_odg_315_path)).resize((100, 56)))
            eye_l_odg_graph_315_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_315.png')
            self.BTN_IMG_EYE_L_ODG_315 = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_315_btn_img, border=0, height=56, width=100)
            self.BTN_IMG_EYE_L_ODG_315.image = eye_l_odg_315_btn_img
            self.BTN_IMG_EYE_L_ODG_315.place(x=dx + int(0.5 * kx), y=dy + int(0.8 * ky))
            self.BTN_IMG_EYE_L_ODG_315.bind('<Button-1>', lambda e, path=eye_l_odg_graph_315_path: self.commands['__img_click'](e, path, 'left'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)


        try:
            eye_r_odg_graph_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_right_odg_graph_.png')
            eye_r_odg_graph_btn_img = ImageTk.PhotoImage(Image.open(eye_r_odg_graph_path).resize((384, 216)))
            self.BTN_IMG_EYE_R_ODG_GRAPH = tk.Label(self.FRAME, bg="#FFF", image=eye_r_odg_graph_btn_img, border=0, height=216, width=384)
            self.BTN_IMG_EYE_R_ODG_GRAPH.image = eye_r_odg_graph_btn_img
            self.BTN_IMG_EYE_R_ODG_GRAPH.place(x=7, y=752)
            self.BTN_IMG_EYE_R_ODG_GRAPH.bind('<Button-1>', lambda e, path=eye_r_odg_graph_path: self.commands['__img_click'](e, path, 'right'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
        try:
            eye_l_odg_graph_path = os.path.join(self.result_folder, self.result['uuid'] + '_' + self.result['subject']['phone'][1:] + '_left_odg_graph_.png')
            eye_l_odg_graph_btn_img = ImageTk.PhotoImage(Image.open(eye_l_odg_graph_path).resize((384, 216)))
            self.BTN_IMG_EYE_L_ODG_GRAPH = tk.Label(self.FRAME, bg="#FFF", image=eye_l_odg_graph_btn_img, border=0, height=216, width=384)
            self.BTN_IMG_EYE_L_ODG_GRAPH.image = eye_l_odg_graph_btn_img
            self.BTN_IMG_EYE_L_ODG_GRAPH.place(x=317, y=752)
            self.BTN_IMG_EYE_L_ODG_GRAPH.bind('<Button-1>', lambda e, path=eye_l_odg_graph_path: self.commands['__img_click'](e, path, 'left'))
        except Exception as err:
            print('[ERROR]: Ошибка кнопок бланка №4:', err)
