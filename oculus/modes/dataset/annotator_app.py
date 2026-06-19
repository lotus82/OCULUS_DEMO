import os
from datetime import datetime, timedelta
import tkinter as tk
from annotator_ui import AnnotatorUi
import cv2
import numpy as np
import json
from annotator_drawer import AnnotatorDrawer
import math
from threading import Thread, Event

class AnnotatorApp(tk.Frame):

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return AnnotatorApp.instance

    # инициализация
    def __init__(self, **kwargs):
        super().__init__()
        self.images = kwargs['imgs']
        self.master = kwargs['master']
        self.BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))  # директория запуска риложения
        self.current_folder = None
        self.flag_save = False
        self.flag_saved_result = False
        self.init_ui()
        self.drawer = AnnotatorDrawer() # создаем рисовальщик
        self.file_name = os.path.join(self.BASE_FOLDER, 'interface', 'tk', 'images', 'fon_1600.png')
        self.file_names = []
        self.img = self.get_image(self.file_name, self.BASE_FOLDER)
        self.imgs = []
        self.annotations = []
        self.img_number = 0
        self.flag_line = True
        self.flag_obb_1 = False
        self.flag_obb_2 = False
        self.start_point = None
        self.end_point = None
        self.obb_1_point = None
        self.obb_2_point = None
        self.obb_3_point = None
        self.obb_4_point = None

    def get_image(self, img_path, dirname):
        os.chdir(dirname)
        #img = cv2.imread(img_path)
        file = open(img_path, "rb")
        bytes = bytearray(file.read())
        numpyarray = np.asarray(bytes, dtype=np.uint8)
        img = cv2.imdecode(numpyarray, cv2.IMREAD_UNCHANGED)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = cv2.resize(img, (1600, 900), interpolation=cv2.INTER_AREA)
        return img

    # инициализация интерфейса
    def init_ui(self):
        self._commands = {'on_exit': self.on_exit,
                            'exit_click': self.exit_click,
                            'save_click': self.save_click,
                            'open_folder_click': self.open_folder_click,
                            'drawing_start': self.drawing_start,
                            'drawing_end': self.drawing_end,
                            'drawing_moving': self.drawing_moving,
                            'next_click': self.next_click,
                            'prev_click': self.prev_click,
                            'drawing': self.drawing
                            }
        self.ui = AnnotatorUi(master=self.master, images=self.images, commands=self._commands, base_folder=self.BASE_FOLDER)

    # вызов "завершения программы"
    def exit_click(self):
        self.on_exit()

    # открытие папки
    def open_folder_click(self, dirname):
        self.annotations = []
        self.imgs = []
        self.img_number = 0
        self.current_folder = dirname
        files = os.listdir(dirname)  # список всех файлов в папке
        if len(files) > 0:
            for f in files:
                ext = os.path.splitext(f)[-1].lower()
                if ext in ['.png', '.jpg', '.jpeg', 'bmp']: # m.lower().endswith(('.png', '.jpg', '.jpeg')) #
                    _img = self.get_image(f, dirname)
                    self.file_names.append(f)
                    self.imgs.append(_img)
                    file_path = os.path.join(dirname, str(os.path.splitext(f)[0]) + '.txt')
                    if os.path.exists(file_path):
                        with open(file_path, 'r') as anfile:
                            pnts = []
                            for line in anfile:
                                pnts.append(tuple(map(lambda x: int(int(x)//1.2), line.strip().split(','))))
                            self.annotations.append(pnts)
                    else:
                        self.annotations.append(None)
            if len(self.imgs) > 0:
                self.file_name = self.file_names[self.img_number]
                if self.annotations[self.img_number] is not None:
                    self.img = self.drawer.drawing(self.imgs[self.img_number], 'obb_2',
                                                   self.annotations[self.img_number][0],
                                                   self.annotations[self.img_number][1],
                                                   self.annotations[self.img_number][2],
                                                   self.annotations[self.img_number][3],
                                                   self.annotations[self.img_number][4],
                                                   self.annotations[self.img_number][5])
                else:
                    self.img = self.imgs[self.img_number]
            else:
                self.file_name = os.path.join(self.BASE_FOLDER, 'interface', 'tk', 'images', 'fon_1600.png')
                self.img = self.get_image(os.path.join(self.BASE_FOLDER, 'interface', 'tk', 'images', 'fon_1600.png'), self.BASE_FOLDER)
        else:
            self.file_name = os.path.join(self.BASE_FOLDER, 'interface', 'tk', 'images', 'fon_1600.png')
            self.img = self.get_image(os.path.join(self.BASE_FOLDER, 'interface', 'tk', 'images', 'fon_1600.png'), self.BASE_FOLDER)
        print(self.annotations)
        return (self.img, self.file_name, len(self.imgs), dirname, len(list(filter(None, self.annotations))))

    # открытие файла
    def open_file_click(self, filepath, dirname):
        self.img = self.get_image(filepath, dirname)
        return self.img

    # переход к следующей картинке
    def next_click(self):
        self.img_number += 1
        if self.img_number > len(self.imgs)-1:
            self.img_number = 0
        if self.annotations[self.img_number] is not None:
            self.img = self.drawer.drawing(self.imgs[self.img_number], 'obb_2',
                                           self.annotations[self.img_number][0],
                                           self.annotations[self.img_number][1],
                                           self.annotations[self.img_number][2],
                                           self.annotations[self.img_number][3],
                                           self.annotations[self.img_number][4],
                                           self.annotations[self.img_number][5])
        else:
            self.img = self.imgs[self.img_number]
        #self.img = self.imgs[self.img_number]
        self.file_name = self.file_names[self.img_number]
        return (self.img, self.img_number+1, self.file_name)

    # переход к предыдущей картинке
    def prev_click(self):
        self.img_number -= 1
        if self.img_number < 0:
            self.img_number = len(self.imgs) - 1
        if self.annotations[self.img_number] is not None:
            self.img = self.drawer.drawing(self.imgs[self.img_number], 'obb_2',
                                           self.annotations[self.img_number][0],
                                           self.annotations[self.img_number][1],
                                           self.annotations[self.img_number][2],
                                           self.annotations[self.img_number][3],
                                           self.annotations[self.img_number][4],
                                           self.annotations[self.img_number][5])
        else:
            self.img = self.imgs[self.img_number]
        #self.img = self.imgs[self.img_number]
        self.file_name = self.file_names[self.img_number]
        return (self.img, self.img_number+1, self.file_name)

    # сохранение снимков
    def save_click(self, mode):
        file_path = os.path.join(self.current_folder, os.path.splitext(self.file_name)[0] + '.txt')
        if mode == 'end':
            start_point = (int(self.start_point[0] * 1.2), int(self.start_point[1] * 1.2))
            end_point = (int(self.end_point[0] * 1.2), int(self.end_point[1] * 1.2))
            obb_1_point = (int(self.obb_1_point[0] * 1.2), int(self.obb_1_point[1] * 1.2))
            obb_2_point = (int(self.obb_2_point[0] * 1.2), int(self.obb_2_point[1] * 1.2))
            obb_3_point = (int(self.obb_3_point[0] * 1.2), int(self.obb_3_point[1] * 1.2))
            obb_4_point = (int(self.obb_4_point[0] * 1.2), int(self.obb_4_point[1] * 1.2))
            with open(file_path, 'w') as f:
                f.write(str(start_point)[1:-1] + '\n' + str(end_point)[1:-1] + '\n' + str(obb_1_point)[1:-1] + '\n' + str(obb_2_point)[1:-1] + '\n' + str(obb_3_point)[1:-1] + '\n' + str(obb_4_point)[1:-1])
        self.annotations[self.img_number] = [tuple(map(lambda x: int(x//1.2), start_point)),
                                             tuple(map(lambda x: int(x//1.2), end_point)),
                                             tuple(map(lambda x: int(x//1.2), obb_1_point)),
                                             tuple(map(lambda x: int(x//1.2), obb_2_point)),
                                             tuple(map(lambda x: int(x//1.2), obb_3_point)),
                                             tuple(map(lambda x: int(x//1.2), obb_4_point))]
        return len(list(filter(None, self.annotations)))





    # начало рисования
    def drawing_start(self, mode):
        return self.img

    # рисование, пока левая кнопка мыши нажата
    def drawing(self, mode, start_point, end_point):
        return self.drawer.drawing(self.img, mode, start_point, end_point)

    # конец рисования, когда левая кнопка мыши отпущена
    def drawing_end(self, mode, start_point, end_point):
        pass

    #
    def drawing_moving(self, mode, start_point, end_point, cursor_point):
        if mode == 'obb_1':
            self.start_point = start_point
            self.end_point = end_point
            if cursor_point[1] < self.end_point[1]:
                self.delta_y = abs(self.end_point[1] - cursor_point[1])
                a = abs(self.start_point[0] - self.end_point[0])
                b = abs(self.start_point[1] - self.end_point[1])
                c = math.sqrt(a * a + b * b)
                alpha = math.asin(b / c)
                self.delta_x = abs(int(math.tan(alpha) * self.delta_y))
                if self.start_point[0] < self.end_point[0] and self.start_point[1] < self.end_point[1]:
                    self.obb_1_point = (self.start_point[0] + self.delta_x, self.start_point[1] - self.delta_y)
                    self.obb_2_point = (self.end_point[0] + self.delta_x, self.end_point[1] - self.delta_y)
                    return self.drawer.drawing(self.img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point)
                if self.start_point[0] < self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_1_point = (self.start_point[0] - self.delta_x, self.start_point[1] - self.delta_y)
                    self.obb_2_point = (self.end_point[0] - self.delta_x, self.end_point[1] - self.delta_y)
                    return self.drawer.drawing(self.img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point)
                if self.start_point[0] > self.end_point[0] and self.start_point[1] < self.end_point[1]:
                    self.obb_1_point = (self.start_point[0] - self.delta_x, self.start_point[1] - self.delta_y)
                    self.obb_2_point = (self.end_point[0] - self.delta_x, self.end_point[1] - self.delta_y)
                    return self.drawer.drawing(self.img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point)
                if self.start_point[0] > self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_1_point = (self.start_point[0] + self.delta_x, self.start_point[1] - self.delta_y)
                    self.obb_2_point = (self.end_point[0] + self.delta_x, self.end_point[1] - self.delta_y)
                    return self.drawer.drawing(self.img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point)
        if mode == 'obb_2':
            self.start_point = start_point
            self.end_point = end_point
            if cursor_point[1] > self.end_point[1]:
                self.delta_y = abs(cursor_point[1] - self.end_point[1])
                a = abs(self.start_point[0] - self.end_point[0])
                b = abs(self.start_point[1] - self.end_point[1])
                c = math.sqrt(a * a + b * b)
                alpha = math.asin(b / c)
                self.delta_x = abs(int(math.tan(alpha) * self.delta_y))
                if self.start_point[0] < self.end_point[0] and self.start_point[1] < self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] - self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] - self.delta_x, self.end_point[1] + self.delta_y)
                    return self.drawer.drawing(self.img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point, self.obb_3_point, self.obb_4_point)
                if self.start_point[0] < self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] + self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] + self.delta_x, self.end_point[1] + self.delta_y)
                    return self.drawer.drawing(self.img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point, self.obb_3_point, self.obb_4_point)
                if self.start_point[0] > self.end_point[0] and self.start_point[1] < self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] + self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] + self.delta_x, self.end_point[1] + self.delta_y)
                    return self.drawer.drawing(self.img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point, self.obb_3_point, self.obb_4_point)
                if self.start_point[0] > self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] - self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] - self.delta_x, self.end_point[1] + self.delta_y)
                    return self.drawer.drawing(self.img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point, self.obb_3_point, self.obb_4_point)





    #
    def get_file_name(self):
        return self.file_name

    # завершение программы
    def on_exit(self):
        quit()