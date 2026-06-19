"""
Главный класс приложения OCULUS для цифровой биомикроскопии глаза.
Отвечает за инициализацию устройства/камеры, GUI, обработку кадров, сохранение и взаимодействие с БД/API.
"""
import os
from tools.img_processor import ImgProcessor
if not os.name == 'nt':
    import psutil
import shutil
from datetime import datetime
import time
import tkinter as tk
import cv2
from PIL import Image
import numpy as np
import json
import requests
from typing import Final
import math
from threading import Thread
from copy import deepcopy
from device.device import Device
from device.checker import Checker
from subject.subject import Subject
from tools.frame_getter import FrameGetter
from tools.frame_saver import FrameSaver
from tools.img_processor import ImgProcessor
from tools.counter import Counter
from tools.drawer import Drawer
from tools.voiceover import Voiceover
from tools.converter import Converter
from tools.json_handler import JsonHandler
from modes.calibration.positioner import *
from modes.inspections.methods.pupillometry.pupillometry import Pupillometry
from modes.inspections.methods.pupillometry.pupillogram_analyzer import PupillogramAnalyzer
from modes.inspections.methods.odg.odg_analyzer import OdgAnalyzer
from modes.inspections.conclusions.eop_conclusion import Eop
from modes.inspections.inspection import Inspection
from modes.inspections.conclusions.features import Features
from modes.dataset.dataset import Dataset
from api.bd_mssql import BdMssql
from api.bd_pgsql import BdPgsql
from api.bd_sqlite import BdSqlite
from api.share import Share
from interface.tk.ui import Ui



class App(tk.Frame):
    """
    Ядро приложения и фасад для UI: управляет жизненным циклом съемки, обработкой,
    взаимодействием с устройством и внешними сервисами. Реализует множество команд,
    подключаемых в `Ui` через словарь `commands`.

    Ожидаемые аргументы инициализации (kwargs):
        master (tk.Tk): Корневое окно Tkinter.
        imgs (dict[str, ImageTk.PhotoImage]): Ресурсы интерфейса.
        conf (dict): Конфигурация приложения из `config.json`.
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return App.instance

    # инициализация
    def __init__(self, **kwargs):
        super().__init__()
        self.images = kwargs['imgs']
        self.config = kwargs['conf']
        print("[INFO]: Конфигурация программы:", self.config)
        self.master = kwargs['master']
        self.source = 'fon'
        self.BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))  # директория запуска риложения
        self.data_folder = os.path.join(self.BASE_FOLDER, 'data')
        self.json_handler = JsonHandler(os.path.join(self.data_folder, 'data.db'))
        self.current_folder = None
        self.path_img_prefix = ''
        self.fon_right = self.__get_fon('right')
        self.fon_left = self.__get_fon('left')
        self.report_images = []
        self.num_snap = 5
        self.previous_results = None
        self.frame_right_temp = None
        self.frame_left_temp = None
        self.frame_temp = None
        self.frame_r = None
        self.frame_l = None
        self.img_mini_right =None
        self.img_mini_left = None
        self.flag_auth = False
        self.flag_cam = False
        self.flag_player = False
        self.flag_play = False
        self.flag_stop = False
        self.flag_photo = False
        self.flag_save = False
        self.flag_rec = False
        self.flag_detect = False
        self.flag_swap = False
        self.flag_clahe = False
        self.flag_gray = False
        self.flag_saved_result = False
        self.obb_1_point = None
        self.obb_2_point = None
        self.obb_3_point = None
        self.obb_4_point = None
        self._ui_reconfiguring = False
        self.device = Device(self.config) # создаем устройство
        self.dataset = Dataset(path=os.path.join(self.BASE_FOLDER, 'data', 'datasets'), cam_params=self.config['config']['cam']['params']['default'])
        self.init_ui()
        # TODO: передача параметров через kwargs
        self.frame_getter = FrameGetter(self.device.cam) # создаем и запускаем получатель кадров
        self.frame_saver = FrameSaver('png', 'mp4') # создаем записыватель
        if os.name == 'nt':
            from tools.shapers.shaper_yolo_pt import ShaperYoloPt
            #from tools.shapers.shaper_gaze import ShaperGaze
            self.shaper_rknn = ShaperYoloPt(self.BASE_FOLDER) # создаем формирователь глаза на pt
            #self.shaper_gaze = ShaperGaze(self.BASE_FOLDER)
        else:
            from tools.shapers.shaper_yolo_rknn import ShaperYoloRknn
            #from tools.shapers.shaper_gaze import ShaperGaze
            #self.shaper_gaze = ShaperGaze(self.BASE_FOLDER) # создаем формирователь глаза на h5
            self.shaper_rknn = ShaperYoloRknn(self.BASE_FOLDER) # создаем формирователь глаза на rknn
            self.shaper_rknn.set_scale((self.config['config']['cam']['params']['default']['width'], self.config['config']['cam']['params']['default']['height']))
        self.subject = Subject() # создаем пациента
        f_ = EyeFrameGeometry(self.config['config']['cam']['params']['default']['width'], self.config['config']['cam']['params']['default']['height'])
        self.positioner = Positioner(f_, f_)
        self.inspection = Inspection(self.subject, self.device.led)  # создаем обследование
        # передаем инспекции источник кадров для ожидания готовности камеры
        try:
            self.inspection.set_frame_getter(self.frame_getter)
        except Exception:
            pass
        self.drawer = Drawer(base_folder = self.BASE_FOLDER) # создаем рисовальщик
        self.voiceover = Voiceover(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'sounds'))
        if (self.config['config']['api']['bd']['enable'] == 'true'):
            if (self.config['config']['api']['bd']['type'] == 'pgsql'):
                self.api_pgsql = BdPgsql(user=self.config['config']['api']['bd']['pgsql']['user'],
                                         password=self.config['config']['api']['bd']['pgsql']['password'],
                                         host=self.config['config']['api']['bd']['pgsql']['host'],
                                         port=self.config['config']['api']['bd']['pgsql']['port'],
                                         database=self.config['config']['api']['bd']['pgsql']['database'])
            elif (self.config['config']['api']['bd']['type'] == 'mssql'):
                self.api_mssql = BdMssql(dsn = self.config['config']['api']['bd']['mssql']['dsn'],
                                        user = self.config['config']['api']['bd']['mssql']['user'],
                                        password = self.config['config']['api']['bd']['mssql']['password'],
                                        database = self.config['config']['api']['bd']['mssql']['database'])
            elif (self.config['config']['api']['bd']['type'] == 'sqlite'):
                self.api_sqlite = BdSqlite(base_folder=self.BASE_FOLDER,
                                          database=self.config['config']['api']['bd']['sqlite']['database'])
        if (self.config['config']['api']['share']['enable'] == 'true'):
            self.share = Share(server = self.config['config']['api']['share']['server'],
                               share = self.config['config']['api']['share']['share'],
                               username = self.config['config']['api']['share']['username'],
                               password = self.config['config']['api']['share']['password'])
        if (self.config['config']['api']['tg']['enable'] == 'true'):
            self.bd_bot = BdPgsql(  user=os.environ.get('SQL_USER'),
                                    password=os.environ.get('SQL_PASSWORD'),
                                    host=os.environ.get('SQL_HOST'),
                                    port=os.environ.get('SQL_PORT'),
                                    database=os.environ.get('SQL_DATABASE'))
        self.counter = Counter()
        self.counter.start()
        self.show_frames()
        self.checker = Checker(config = self.config)
        self.checker.start_monitoring()
        self.get_server_status()

    # декоратор для замера времени выполнения
    #def time_counter(func_):
    #    def wraper(*args, **kwargs):
    #        print(f'*** начало {func.__name__} {datetime.now()}')
    #        start = time.time()
    #        result = func_(*args, **kwargs)
    #        end = time.time()
    #        print(f'*** завершение {func.__name__} {datetime.now()}, выполнена за {end - start:.4f} секунд')
    #       return result
    #   return wraper

    #
    def _notify_info(self, message: str):
        """Выводит сообщение в панель информации (label_info_2_text и INFO_TEXT)."""
        try:
            self.ui.root_window.label_info_2_text.set(message)
            self.ui.root_window.INFO_TEXT.config(state=tk.NORMAL)
            self.ui.root_window.INFO_TEXT.delete(1.0, tk.END)
            info_text = self.ui.root_window.label_info_1_text.get() + '\n\n' + self.ui.root_window.label_info_2_text.get() + '\n\n' + self.ui.root_window.label_info_3_text.get()
            self.ui.root_window.INFO_TEXT.insert(tk.END, info_text)
            self.ui.root_window.INFO_TEXT.config(state=tk.DISABLED)
        except Exception as err:
            print('[ERROR]: уведомление в панеле информации:', err)



    # ==================================================================================================================
    # ЗАПУСК ===========================================================================================================
    # ==================================================================================================================

    # получение фоновых картинок
    def __get_fon(self, eye):
        _fon = np.zeros((600, 800, 3), np.uint8)
        _fon[:, :] = (26, 26, 26)
        return _fon

    # инициализация интерфейса
    def init_ui(self):
        self._commands = {
                            'on_exit': self.on_exit,
                            'get_result': self.get_result,
                            'login_click': self.login_click,
                            'demo_click': self.demo_click,
                            'manual_click': self.manual_click,
                            'inspection_click': self.inspection_click,
                            'dataset_click': self.dataset_click,
                            'settings_click': self.settings_click,
                            'exit_click': self.exit_click,
                            'on_focus_change': self.on_focus_change,
                            'increase_focus_click': self.increase_focus_click,
                            'decrease_focus_click': self.decrease_focus_click,

                            'cam_click': self.cam_click,
                            'cam_config': self.cam_config,  #
                            'cam_on': self.cam_on,
                            'cam_off': self.cam_off,

                            # запуск методик обследования
                            'redness_click': self.redness_click,
                            'pupilometry_click': self.pupilometry_click,
                            'nystagmus_click': self.nystagmus_click,
                            'odg_click': self.odg_click,
                            'break_click': self.break_click,

                            # окно настроек камеры
                            'set_brightness': self.device.cam.set_brightness,
                            'set_contrast': self.device.cam.set_contrast,
                            'set_gain': self.device.cam.set_gain,
                            'set_saturation': self.device.cam.set_saturation,
                            'set_hue': self.device.cam.set_hue,
                            'set_gamma': self.device.cam.set_gamma,
                            'set_wbt_auto': self.device.cam.set_wbt_auto,
                            'set_wbt': self.device.cam.set_wbt,
                            'set_sharpness': self.device.cam.set_sharpness,
                            'set_exposure_auto': self.device.cam.set_exposure_auto,
                            'set_exposure_absolute': self.device.cam.set_exposure_absolute,
                            'set_backlight_compensation': self.device.cam.set_backlight_compensation,
                            'make_snapshot': self.make_snapshot, # снимок
                            'make_summshot': self.make_summshot,  # снимок
                            'cap_release': self.device.cam.cap_release, # отключение камеры
                            'get_cameras': self.device.cam.get_cameras, # получение списка доступных камер
                            'get_camera_capabilities': self.device.cam.get_camera_capabilities, # получение возможностей камеры
                            'save_camera_params': self.save_camera_params, # сохранение параметров камеры в файл
                            'load_camera_params': self.load_camera_params,  # загрузка параметров камеры из файла
                            'get_accurate_fps': self.device.cam.get_accurate_fps,  #
                            'get_camera_info': self.device.cam.get_camera_info, #
                            'get_current_frame': self.device.cam.get_current_frame, #

                            # набор датасетов
                            'get_datasets_names': self.dataset.get_names,
                            'get_dataset_tree': self.dataset.get_tree,
                            'get_dataset_tree_string': self.dataset.get_tree_string,
                            'get_dataset_info': self.dataset.get_info,
                            'refresh_dataset_status': self.dataset.refresh_status, # обновление статистики датасета
                            'generate_dataset_filename': self.dataset.generate_dataset_filename, # генерация имени файла для датасета
                            'generate_dataset_video_filename': self.dataset.generate_dataset_video_filename, # генерация имени видео файла для датасета
                            'start_dataset_video_recording': self.start_dataset_video_recording, # начало записи видео для датасета
                            'pause_dataset_video_recording': self.pause_dataset_video_recording, # пауза записи видео для датасета
                            'resume_dataset_video_recording': self.resume_dataset_video_recording, # возобновление записи видео для датасета
                            'stop_dataset_video_recording': self.stop_dataset_video_recording, # остановка записи видео для датасета
                            'set_current_dataset': self.set_current_dataset, # self.dataset.set_current_dataset,

                            'iris_id_click': self.iris_id_click,
                            'manual_id_click': self.manual_id_click,
                            'led_cam_click': self.led_cam_click,
                            'led_red': self.led_red,
                            'led_green': self.led_green,
                            'led_blue': self.led_blue,
                            'led_white': self.led_white,
                            'led_ir': self.led_ir,
                            'led_flash': self.led_flash,
                            'led_ring_all': self.led_ring_all,
                            'led_angle_click': self.led_angle_click,
                            'drawing_start': self.drawing_start,
                            'drawing': self.drawing,
                            'drawing_moving': self.drawing_moving,

                            'get_current_folder': self.get_current_folder,
                            'reset': self.reset,
                            'save_result_click': self.save_result_click,
                            'draw_results': self.draw_results,
                            'draw_odg': self.draw_odg,
                            'accounting_click': self.accounting_click,
                            'report_symptoms_click': self.report_symptoms_click,
                            'symptom_check_click': self.symptom_check_click,
                            'add_check_click': self.add_check_click
                          }
        self.ui = Ui(master=self.master, images=self.images, commands=self._commands, config=self.config, base_folder=self.BASE_FOLDER)

    # запуск потока функции отправки комманды получения статуса на сервер
    def get_server_status(self):
        thread_command = Thread(target=self.__thread_server_status, args=())
        thread_command.daemon = True
        thread_command.start()

    # отправка комманды получения статуса на сервер
    def __thread_server_status(self):
        try:
            self.ui.root_window.label_info_1_text.set(
                    f" 🕒 {self.checker.cache['time']}\n"
                    f" 🖧 {self.checker.cache['network']}\n" # 🖧 🔌 📶 🎞️ 📽️ 📷 🗃️ 💿
                    f" 🗃 {str(self.checker.cache['disk_space'])}\n"
                    f" 🌡 {str(self.checker.cache['cpu_temp'])}"

                    #f"    MSSQL: {self.checker.cache['mssql']}    |"
                    #f"    SMB: {self.checker.cache['smb']}    |"
                )
            self.ui.root_window.INFO_TEXT.config(state=tk.NORMAL)
            self.ui.root_window.INFO_TEXT.delete(1.0, tk.END)
            info_text = self.ui.root_window.label_info_1_text.get() + '\n\n' + self.ui.root_window.label_info_2_text.get() + '\n\n' + self.ui.root_window.label_info_3_text.get()
            self.ui.root_window.INFO_TEXT.insert(tk.END, info_text)
            self.ui.root_window.INFO_TEXT.config(state=tk.DISABLED)
        except Exception as err:
            print('[ERROR]: Ошибка получения статуса сервера:', err)
        finally:
            #print(server_status)
            self.master.after(1000, self.__thread_server_status)



    # ==================================================================================================================
    # ОТОБРАЖЕНИЕ ======================================================================================================
    # ==================================================================================================================

    # отображение кадров
    #@time_counter
    def show_frames(self):
        try:
            self.counter.increment()
            self.flag_cam_status = self.device.cam.get_status()
            if self.device.mode in ['manual', 'positioning', 'inspection', 'setting', 'dataset', 'demo'] and self.source == 'cam':
                # Безопасное чтение кадров с проверкой None
                fr = getattr(self.frame_getter, 'frame_right', None)
                fl = getattr(self.frame_getter, 'frame_left', None)
                ff = getattr(self.frame_getter, 'frame', None)
                frames_missing = (fr is None) or (fl is None) or (ff is None)

                if not frames_missing:
                    self.frame_r = fr.copy()
                    #print(f'*** правый кадр {self.frame_r.shape}')
                    self.frame_l = fl.copy()
                    self.frame = ff.copy()
                    #print(f'*** полный кадр {self.frame.shape}')
                else:
                    # если кадров нет — используем фон и включаем индикацию ошибки
                    self.frame_r = self.fon_right
                    self.frame_l = self.fon_left
                    self.frame = self.fon_right

                if self.flag_photo:
                    self.make_snapshot(self.num_snap)
                    #self.make_summshot(self.num_snap)
                    self.flag_photo = False
                if self.inspection.process is not None:
                    if self.inspection.process.status == 'in_process':
                        self.choice_eye()
                        #if self.subject.eye_left.iris.center[0] is not None and self.subject.eye_left.iris.center[1] is not None and self.subject.eye_right.iris.center[0] is not None and self.subject.eye_right.iris.center[1] is not None:
                        #    self.positioner.update(EyePosition(self.subject.eye_left.iris.center[0], self.subject.eye_left.iris.center[1]), EyePosition(self.subject.eye_right.iris.center[0], self.subject.eye_right.iris.center[1]))
                        self.draw_inspections()
                        if self.inspection.process.flag_snapshot:
                            self.make_snapshot(self.num_snap)
                            self.inspection.process.flag_snapshot = False
                            if self.inspection.method == 'redness':
                                if self.inspection.process.angle == 'ir':
                                    self.config['config']['mode']['redness']['cam'].update(self.config['config']['mode']['redness']['cam']['step_2'])
                                    self.cam_config(self.config['config']['mode']['redness']['cam'])
                                if self.inspection.process.angle == 'white':
                                    self.config['config']['mode']['redness']['cam'].update(self.config['config']['mode']['redness']['cam']['step_3'])
                                    self.cam_config(self.config['config']['mode']['redness']['cam'])
                                    self.voiceover.start('смотрите вправо.mp3')
                                if self.inspection.process.angle == '90':
                                    self.config['config']['mode']['redness']['cam'].update(self.config['config']['mode']['redness']['cam']['step_4'])
                                    self.cam_config(self.config['config']['mode']['redness']['cam'])
                                    self.voiceover.start('смотрите влево.mp3')
                        if self.inspection.method == 'odg':
                            if self.inspection.process.flag_voice:
                                if self.inspection.process.direction_voice == '90':
                                    self.voiceover.start('смотрите вправо.mp3')
                                if self.inspection.process.direction_voice == '270':
                                    self.voiceover.start('смотрите влево.mp3')
                                if self.inspection.process.direction_voice == '0':
                                    self.voiceover.start('смотрите вверх.mp3')
                                if self.inspection.process.direction_voice == '180':
                                    self.voiceover.start('смотрите вниз.mp3')
                                if self.inspection.process.direction_voice == 'counterclockwise':
                                    self.voiceover.start('против часовой стрелки.mp3')
                                if self.inspection.process.direction_voice == 'clockwise':
                                    self.voiceover.start('по часовой стрелке.mp3')
                            self.inspection.process.flag_voice = False
                    if self.inspection.process.status == 'finished':
                        if not self.flag_saved_result:
                            if self.inspection.method == 'redness':
                                self.inspection.status_redness = True
                            if self.inspection.method == 'pupillometry':
                                print('*****saving graph')
                                cv2.imwrite('graph.png', self.drawer.draw_graph(self.inspection.process.graph_right))
                                self.inspection.status_pupillometry = True
                                self.frame_saver.stop()
                                self.inspection.result["result"].update({self.inspection.method:
                                    {
                                        "raw": {
                                            "right":
                                                {
                                                    "graph": self.inspection.process.graph_right_full
                                                },
                                            "left":
                                                {
                                                    "graph": self.inspection.process.graph_left_full
                                                }
                                        },
                                        "analyzed": {}
                                    }
                                })
                            if self.inspection.method == 'odg':
                                self.inspection.status_odg = True
                                self.inspection.result["result"].update({self.inspection.method:
                                    {
                                        "raw": {
                                            "right":
                                                {
                                                    "graph": self.inspection.process.graph_right,
                                                    "center": [],
                                                    "ratio": "1"
                                                },
                                            "left":
                                                {
                                                    "graph": self.inspection.process.graph_left,
                                                    "center": [],
                                                    "ratio": "1"
                                                }
                                        },
                                        "analyzed": {}
                                    }})
                                if self.inspection.check_status():
                                    self.voiceover.start('обследование завершено.mp3')
                                    t_analyzer = Thread(target=self.analyze_results, args=())
                                    t_analyzer.daemon = True
                                    t_analyzer.start()
                            self.ui.break_ui()
                            self.flag_saved_result = True
                _text = ''
                _text_mini = ''
                img_r = ''
                img_l = ''
                img_ = ''
                if self.flag_cam_status == 'configuring':
                    _text = '⚙️'
                    self.ui.root_window.PANEL_R_MINI.configure(image='', text=_text_mini)
                    self.ui.root_window.PANEL_L_MINI.configure(image='', text=_text_mini)
                if self.flag_cam_status == 'error':
                    _text = '⛔'
                    self.ui.root_window.PANEL_R_MINI.configure(image='', text=_text_mini)
                    self.ui.root_window.PANEL_L_MINI.configure(image='', text=_text_mini)
                if self.device.mode in ['positioning', 'inspection']:
                    if self.flag_cam_status == 'ready':
                        _width = self.ui.root_window.PANEL_R.winfo_width()
                        _height = self.ui.root_window.PANEL_R.winfo_height()
                        _w = int(_width * self.ui.root_window.scale_factor)
                        _h = int(_height * self.ui.root_window.scale_factor)
                        _img_full_r = ImgProcessor.resize_aspect(self.drawer.draw_positioning(self.frame_r.copy(), (0,255,255), int(self.frame_r.shape[0]/600 + 0.5)), (_w, _h), self.ui.theme.header_dec)
                        _img_full_l = ImgProcessor.resize_aspect(self.drawer.draw_positioning(self.frame_l.copy(), (0,255,255), int(self.frame_l.shape[0]/600 + 0.5)), (_w, _h), self.ui.theme.header_dec)
                        if (_w >= _width):
                            x = int(((_w - _width) / 2) - self.ui.root_window.offset_x)
                            y = int(((_h - _height) / 2) - self.ui.root_window.offset_y)
                            # Защита границ кропа
                            x = max(0, min(x, int(_w) - int(_width)))
                            y = max(0, min(y, int(_h) - int(_height)))
                            img_full_r = ImgProcessor.crop_image(_img_full_r, x, y, _width, _height)
                            img_full_l = ImgProcessor.crop_image(_img_full_l, x, y, _width, _height)
                        else:
                            img_full_r = _img_full_r
                            img_full_l = _img_full_l
                        img_r = ImgProcessor.cv2_to_tk(img_full_r)
                        img_l = ImgProcessor.cv2_to_tk(img_full_l)
                    self.ui.root_window.PANEL_R.configure(image=img_r, text=_text)
                    self.ui.root_window.PANEL_R.image = img_r
                    self.ui.root_window.PANEL_L.configure(image=img_l, text=_text)
                    self.ui.root_window.PANEL_L.image = img_l
                    self.ui.root_window.MIDDLE_FRAME.update()
                if self.device.mode == 'setting':
                    if self.ui.setting_cam_win:
                        if self.ui.setting_cam_win.video_label:
                            if self.ui.setting_cam_win.is_camera_on:
                                if self.flag_cam_status == 'ready':
                                    _width = self.ui.setting_cam_win.video_container.winfo_width()
                                    _height = self.ui.setting_cam_win.video_container.winfo_height()
                                    _w = int(_width * self.ui.setting_cam_win.scale_factor)
                                    _h = int(_height * self.ui.setting_cam_win.scale_factor)
                                    _frame_full = None
                                    if self.config['config']['cam']['type'] == 'stereo':
                                        _frame_full = self.frame.copy()
                                    if self.config['config']['cam']['type'] == 'dual':
                                        if self.ui.setting_cam_win.camera_index == self.config['config']['cam']['params']['right']['index']:
                                            _frame_full = self.frame_r.copy()
                                        else:
                                            _frame_full = self.frame_l.copy()
                                    _img_full = ImgProcessor.resize_aspect(_frame_full, (_w, _h), self.ui.theme.header_dec)
                                    if (_w >= _width):
                                        x = int(((_w - _width) / 2) - self.ui.setting_cam_win.offset_x)
                                        y = int(((_h - _height) / 2) - self.ui.setting_cam_win.offset_y)
                                        img_full = ImgProcessor.crop_image(_img_full, x, y, _width, _height)
                                    else:
                                        img_full = _img_full
                                    img_ = ImgProcessor.cv2_to_tk(img_full)
                                self.ui.setting_cam_win.video_label.configure(background=self.ui.theme.header ,image=img_, text=_text)
                                self.ui.setting_cam_win.video_label.image = img_
                                self.ui.setting_cam_win.video_container.update()
                            else:
                                _text = '📹'
                                self.ui.setting_cam_win.video_label.configure(image='', text=_text)
                                self.ui.setting_cam_win.video_container.update()
                if self.device.mode == 'dataset':
                    if hasattr(self.ui, 'dataset_collector_win'):
                        if hasattr(self.ui.dataset_collector_win, 'PANEL_R') and hasattr(self.ui.dataset_collector_win, 'PANEL_L'):
                            if self.ui.dataset_collector_win.is_camera_on:
                                if self.flag_cam_status == 'ready':
                                    _width = self.ui.dataset_collector_win.FRAME_VIDEO_R.winfo_width()
                                    _height = self.ui.dataset_collector_win.FRAME_VIDEO_R.winfo_height()
                                    _w = int(_width * self.ui.dataset_collector_win.scale_factor)
                                    _h = int(_height * self.ui.dataset_collector_win.scale_factor)
                                    _img_full_r = ImgProcessor.resize_aspect(self.frame_r.copy(), (_w, _h), self.ui.theme.header_dec)
                                    _img_full_l = ImgProcessor.resize_aspect(self.frame_l.copy(), (_w, _h), self.ui.theme.header_dec)

                                    if (_w >= _width):
                                        x = int(((_w - _width) / 2) - self.ui.dataset_collector_win.offset_x)
                                        y = int(((_h - _height) / 2) - self.ui.dataset_collector_win.offset_y)
                                        # Защита границ кропа
                                        x = max(0, min(x, int(_w) - int(_width)))
                                        y = max(0, min(y, int(_h) - int(_height)))
                                        img_full_r = ImgProcessor.crop_image(_img_full_r, x, y, _width, _height)
                                        img_full_l = ImgProcessor.crop_image(_img_full_l, x, y, _width, _height)
                                    else:
                                        img_full_r = _img_full_r
                                        img_full_l = _img_full_l
                                    img_r = ImgProcessor.cv2_to_tk(img_full_r)
                                    img_l = ImgProcessor.cv2_to_tk(img_full_l)
                                self.ui.dataset_collector_win.PANEL_R.configure(image=img_r, text=_text)
                                self.ui.dataset_collector_win.PANEL_R.image = img_r
                                self.ui.dataset_collector_win.PANEL_L.configure(image=img_l, text=_text)
                                self.ui.dataset_collector_win.PANEL_L.image = img_l
                            else:
                                _text = '📹'
                                self.ui.dataset_collector_win.PANEL_R.configure(image='', text=_text)
                                self.ui.dataset_collector_win.PANEL_L.configure(image='', text=_text)
            else:
                self.frame_r = self.fon_right
                self.frame_l = self.fon_left
                _text = '📹'
                _text_mini = '📸'
                if self.device.mode == 'setting':
                    self.ui.setting_cam_win.video_label.configure(image='', text=_text)
                    self.ui.setting_cam_win.video_container.update()
                elif self.device.mode == 'dataset':
                    self.ui.dataset_collector_win.PANEL_R.configure(image='', text=_text)
                    self.ui.dataset_collector_win.PANEL_L.configure(image='', text=_text)
                else:
                    self.ui.root_window.PANEL_R.configure(image='', text=_text)
                    self.ui.root_window.PANEL_L.configure(image='', text=_text)
                    self.ui.root_window.PANEL_R_MINI.configure(image='', text=_text_mini)
                    self.ui.root_window.PANEL_L_MINI.configure(image='', text=_text_mini)
                    self.ui.root_window.MIDDLE_FRAME.update()
        except Exception as err:
            print('[ERROR]: Ошибка отображения:', err)
        finally:
            self.master.after(15, self.show_frames)

    # отрисовка глаз на кадрах
    def drawing_eyes(self, eye):
        if eye == 'right':
            self.frame_r = self.drawer.draw_iris(self.frame_r, self.subject.eye_right.iris.center,
                                                 self.subject.eye_right.iris.radiuses,
                                                 self.subject.eye_right.iris.angle_ellipse, (0, 255, 255), 2)
            self.frame_r = self.drawer.draw_pupil(self.frame_r, self.subject.eye_right.pupil.center,
                                                  self.subject.eye_right.pupil.radiuses,
                                                  self.subject.eye_right.pupil.angle_ellipse, (255, 255, 255),
                                                  (0, 0, 255), 2)
        if eye == 'left':
            self.frame_l = self.drawer.draw_iris(self.frame_l, self.subject.eye_left.iris.center,
                                                 self.subject.eye_left.iris.radiuses,
                                                 self.subject.eye_left.iris.angle_ellipse, (0, 255, 255), 2)
            self.frame_l = self.drawer.draw_pupil(self.frame_l, self.subject.eye_left.pupil.center,
                                                  self.subject.eye_left.pupil.radiuses,
                                                  self.subject.eye_left.pupil.angle_ellipse, (255, 255, 255),
                                                  (0, 0, 255), 2)
        if eye == 'both':
            self.frame_r = self.drawer.draw_iris(self.frame_r, self.subject.eye_right.iris.center,
                                                 self.subject.eye_right.iris.radiuses,
                                                 self.subject.eye_right.iris.angle_ellipse, (0, 255, 255), 2)
            self.frame_l = self.drawer.draw_iris(self.frame_l, self.subject.eye_left.iris.center,
                                                 self.subject.eye_left.iris.radiuses,
                                                 self.subject.eye_left.iris.angle_ellipse, (0, 255, 255), 2)
            self.frame_r = self.drawer.draw_pupil(self.frame_r, self.subject.eye_right.pupil.center,
                                                  self.subject.eye_right.pupil.radiuses,
                                                  self.subject.eye_right.pupil.angle_ellipse, (255, 255, 255),
                                                  (0, 0, 255), 2)
            self.frame_l = self.drawer.draw_pupil(self.frame_l, self.subject.eye_left.pupil.center,
                                                  self.subject.eye_left.pupil.radiuses,
                                                  self.subject.eye_left.pupil.angle_ellipse, (255, 255, 255),
                                                  (0, 0, 255), 2)

    # отрисовка realtime результатов обследований
    def draw_inspections(self):
        if self.source == 'cam':
            if self.inspection.method == 'pupillometry':
                self.img_mini_right_cv = self.drawer.draw_graph(self.inspection.process.graph_right)
                self.img_mini_left_cv = self.drawer.draw_graph(self.inspection.process.graph_left)
                _width = self.ui.root_window.PANEL_R_MINI.winfo_width()
                _height = self.ui.root_window.PANEL_R_MINI.winfo_height()
                self.img_mini_right = ImgProcessor.cv2_to_tk(ImgProcessor.resize_image(self.img_mini_right_cv, (int(_width), int(_height))))
                self.img_mini_left = ImgProcessor.cv2_to_tk(ImgProcessor.resize_image(self.img_mini_left_cv, (int(_width), int(_height))))
                self.ui.root_window.PANEL_R_MINI.configure(image=self.img_mini_right)
                self.ui.root_window.PANEL_R_MINI.image = self.img_mini_right
                self.ui.root_window.PANEL_L_MINI.configure(image=self.img_mini_left)
                self.ui.root_window.PANEL_L_MINI.image = self.img_mini_left
            elif self.inspection.method == 'odg':
                self.img_mini_right_cv = self.drawer.draw_graph_odg(self.inspection.process.graph_right)
                self.img_mini_left_cv = self.drawer.draw_graph_odg(self.inspection.process.graph_left)
                self.img_mini_right = ImgProcessor.cv2_to_tk(ImgProcessor.resize_image(self.img_mini_right_cv, (400, 300)))
                self.img_mini_left = ImgProcessor.cv2_to_tk(ImgProcessor.resize_image(self.img_mini_left_cv, (400, 300)))
                self.ui.root_window.PANEL_R_MINI.configure(image=self.img_mini_right)
                self.ui.root_window.PANEL_R_MINI.image = self.img_mini_right
                self.ui.root_window.PANEL_L_MINI.configure(image=self.img_mini_left)
                self.ui.root_window.PANEL_L_MINI.image = self.img_mini_left
            elif self.inspection.method == 'redness':
                # TODO: отображение маски сосудов
                self.img_mini_right = self.images['fon_mini']
                self.img_mini_left = self.images['fon_mini']
            else:
                self.img_mini_right = self.images['fon_mini']
                self.img_mini_left = self.images['fon_mini']

    # выбор обрабатываемого глаза
    def choice_eye(self):
        frame_r = deepcopy(self.frame_r)
        frame_l = deepcopy(self.frame_l)
        if self.inspection.method == 'pupillometry':
            self.subject.eye_right = self.shaper_rknn.get_data_by_detector(ImgProcessor.bgr_to_gray(ImgProcessor.clahe(frame_r)))
            self.subject.eye_left = self.shaper_rknn.get_data_by_detector(ImgProcessor.bgr_to_gray(ImgProcessor.clahe(frame_l)))
            self.drawing_eyes('both')
        if self.inspection.method == 'odg':
            self.subject.eye_right = self.shaper_rknn.get_data_by_detector(ImgProcessor.bgr_to_gray(ImgProcessor.clahe(frame_r)))
            self.subject.eye_left = self.shaper_rknn.get_data_by_detector(ImgProcessor.bgr_to_gray(ImgProcessor.clahe(frame_l)))
            self.drawing_eyes('both')

    # отображение снимков на малой панели
    def __update_mini_panel(self):
        if not self.inspection.method == 'odg':
            _width = self.ui.root_window.PANEL_R_MINI.winfo_width()
            _height = self.ui.root_window.PANEL_R_MINI.winfo_height()
            img_mini_r = ImgProcessor.cv2_to_tk(ImgProcessor.resize_aspect(self.frame_right_temp, (int(_width), int(_height)), self.ui.theme.header_dec))
            img_mini_l = ImgProcessor.cv2_to_tk(ImgProcessor.resize_aspect(self.frame_left_temp, (int(_width), int(_height)), self.ui.theme.header_dec))
            self.ui.root_window.PANEL_R_MINI.configure(image=img_mini_r)
            self.ui.root_window.PANEL_R_MINI.image = img_mini_r
            self.ui.root_window.PANEL_L_MINI.configure(image=img_mini_l)
            self.ui.root_window.PANEL_L_MINI.image = img_mini_l



    # ==================================================================================================================
    # ЛОГИКА ОБРАБОТКИ КОММАНД (КЛИКОВ) ================================================================================
    # ==================================================================================================================

    # **** управление фокусом камер ********************************************************************************

    def __resolve_camera_index(self, target):
        """
        Преобразует аргумент выбора камеры в числовой индекс.
        Поддерживает:
        - int/str-число: индекс камеры
        - 'right' / 'left' / 'stereo': сторона камеры из конфигурации
        - 'settings': попытка взять текущий индекс из конфигурации (если задан), иначе исключение
        """
        print(f'*** index_cam = {target}')
        # Числовой индекс
        if isinstance(target, int):
            return target
        # Строковый индекс
        if isinstance(target, str):
            key = target.strip().lower()
            if key.isdigit():
                return int(key)
            if key in ('right', 'left', 'stereo'):
                return int(self.config['config']['cam']['params'][key]['index'])
            if key == 'settings':
                # В окне настроек обычно передается уже числовой индекс.
                # На случай, если пришло 'settings', пробуем извлечь из 'current' или 'default'.
                try:
                    return int(self.config['config']['cam']['params']['current'].get('index'))
                except Exception:
                    try:
                        return int(self.config['config']['cam']['params']['default'].get('index'))
                    except Exception:
                        pass
        raise ValueError(f"Невозможно определить индекс камеры по аргументу: {target}")

    def __normalize_focus_value(self, value):
        """Нормализует значение фокуса к int."""
        return int(float(value))

    def on_focus_change(self, target, value):
        """Обработчик изменения значения ползунка (унифицирован для индекса и стороны)."""
        focus_value = self.__normalize_focus_value(value)
        cam_index = self.__resolve_camera_index(target)
        self.device.cam.schedule_focus_update(cam_index, focus_value)

    def increase_focus_click(self, target, value=None):
        """
        Установка фокуса при клике на кнопку увеличения (унифицировано).
        Если value передано — устанавливаем указанное; расчет инкремента выполняется на уровне UI.
        """
        if value is None:
            return
        focus_value = self.__normalize_focus_value(value)
        cam_index = self.__resolve_camera_index(target)
        self.device.cam.set_camera_focus(cam_index, focus_value)

    def decrease_focus_click(self, target, value=None):
        """
        Установка фокуса при клике на кнопку уменьшения (унифицировано).
        Если value передано — устанавливаем указанное; расчет декремента выполняется на уровне UI.
        """
        if value is None:
            return
        focus_value = self.__normalize_focus_value(value)
        cam_index = self.__resolve_camera_index(target)
        self.device.cam.set_camera_focus(cam_index, focus_value)



    # **** выбор режимов *******************************************************************************************

    # вызов "окна авторизации"
    def login_click(self, login, password):
        #user = self.api_sqlite.authenticate_user(login, password)

        if login == 'admin' and password == 'admin':
            self.device.mode = 'waiting'
            self.source = 'fon'
            self.flag_play = False
            self.flag_stop = False
            self.flag_photo = False
            self.flag_save = False
            self.flag_rec = False
            self.flag_detect = False
            self.flag_swap = False
            self.flag_clahe = False
            self.flag_gray = False
            # TODO: добавить проверку авторизации
            self.flag_auth = True
            print(f'self.flag_auth = {self.flag_auth}')
            self.device.led.l_waiting()
            return True
        else:
            return False

    # включение режима "ДЕМО"
    def demo_click(self):
        if self.device.mode == 'demo':
            self.device.mode = 'waiting'
        else:
            self.device.mode = 'demo'
        self.source = 'fon'
        self.flag_play = False
        self.flag_stop = False
        self.flag_photo = False
        self.flag_save = False
        self.flag_rec = False
        self.flag_detect = False
        self.flag_swap = False
        self.flag_clahe = False
        self.flag_gray = False

    # включение режима "РУЧНОЙ"
    def manual_click(self):
        if self.flag_auth:
            if self.device.mode == 'manual':
                self.device.mode = 'waiting'
            else:
                self.device.mode = 'manual'
            self.source = 'fon'
            self.flag_play = False
            self.flag_stop = False
            self.flag_photo = False
            self.flag_save = False
            self.flag_rec = False
            self.flag_detect = False
            self.flag_swap = False
            self.flag_clahe = False
            self.flag_gray = False

    # включение режима "ОБСЛЕДОВАНИЕ"
    def inspection_click(self):
        if self.flag_auth:
            if self.device.mode == 'inspection':
                self.device.mode = 'waiting'
            else:
                self.device.mode = 'inspection'
            self.source = 'fon'
            self.flag_play = False
            self.flag_stop = False
            self.flag_photo = False
            self.flag_save = False
            self.flag_rec = False
            self.flag_detect = False
            self.flag_swap = False
            self.flag_clahe = False
            self.flag_gray = False

    # включение режима "ДАТАСЕТ"
    def dataset_click(self):
        if self.flag_auth:
            if self.device.mode == 'dataset':
                self.device.mode = 'waiting'
                self.source = 'fon'
            else:
                self.current_folder = os.path.join(self.BASE_FOLDER, 'data', 'datasets')
                FrameSaver.check_folder(self.current_folder)
                self.frame_saver.path = self.current_folder
                self.device.mode = 'dataset'
                self.source = 'cam'
            self.flag_play = False
            self.flag_stop = False
            self.flag_photo = False
            self.flag_save = False
            self.flag_rec = False
            self.flag_detect = False
            self.flag_swap = False
            self.flag_clahe = False
            self.flag_gray = False

    # включение режима "НАСТРОЙКИ"
    def settings_click(self):
        if self.flag_auth:
            if self.device.mode == 'setting':
                self.device.mode = 'waiting'
                self.source = 'fon'
            else:
                self.current_folder = os.path.join(self.BASE_FOLDER, 'data', 'setting')
                FrameSaver.check_folder(self.current_folder)
                self.frame_saver.path = self.current_folder
                self.device.mode = 'setting'
                self.source = 'cam'
            self.flag_play = False
            self.flag_stop = False
            self.flag_photo = False
            self.flag_save = False
            self.flag_rec = False
            self.flag_detect = False
            self.flag_swap = False
            self.flag_clahe = False
            self.flag_gray = False
        #print('self.device.mode=', self.device.mode, 'self.source=', self.source)

    # вызов "завершения программы"
    def exit_click(self):
        self.on_exit()



    # **** управление обследуемым **********************************************************************************

    # идентификация по ID
    def manual_id_click(self, phone):
        if (self.config['config']['api']['bd']['type'] == 'pgsql'):
            if self.api_pgsql.check_patient_by_card(phone):
                patient = self.api_pgsql.select_patient_by_card(phone)
                print('patient=', patient)
                self.subject.id = patient[0]
                self.subject.sex = '' # patient[1]
                self.subject.date_of_birth = patient[1]
                self.subject.get_age()
                self.subject.sph = '' # patient[3]
                self.subject.phone = str(patient[0]) # self.subject.format_phone(patient[4])
                self.subject.additional = '' # patient[5]
                self.subject.date_of_registration = '' # patient[6]
                self.subject.chat_id = '' # patient[7]
                self.subject.name = str(patient[0])

                self.drawer.set_age_norm(Pupillometry.get_age_norm(int(self.subject.age)))
                # self.ui.root_window.label_info_text.set(f'Идентификация: {self.subject.phone} {self.subject.name}')
                print(f'Идентификация: {self.subject.phone} {self.subject.name}')
                FrameSaver.check_folder(os.path.join(self.BASE_FOLDER, 'data', str(self.subject.phone)))
                self.inspection.set_date_and_time()
                FrameSaver.check_folder(os.path.join(self.BASE_FOLDER, 'data', str(self.subject.phone), self.inspection.date[:10]))
                self.inspection.set_uuid()
                self.current_folder = os.path.join(self.BASE_FOLDER, 'data', str(self.subject.phone), self.inspection.date[:10], self.inspection.uuid)
                FrameSaver.check_folder(self.current_folder)
                self.path_img_prefix = os.path.join(self.current_folder, self.inspection.uuid + '_' + str(self.subject.phone))
                self.frame_saver.path = self.current_folder
                self.inspection.result.update({
                    'uuid': self.inspection.uuid,
                    'date': self.inspection.date,
                    'subject': {'id': self.subject.id, 'phone': self.subject.phone, 'age': self.subject.age},
                    'result': {}
                })
                self.device.led.l_begin()
                self.report_images = []
                self.previous_results = None
                print(self.subject)
                return {"id": str(self.subject.id), "name": str(self.subject.name), "age": str(self.subject.age), "phone": str(self.subject.phone)}
            else:
                return None
        elif (self.config['config']['api']['bd']['type'] == 'mssql'):
            if self.api_mssql.check_patient(phone):
                patient = self.api_mssql.select_patient(phone)
                self.subject.id = patient[0]
                self.subject.name = f"{patient[1]} {patient[3]} {patient[2]}"
                self.subject.date_of_birth = patient[4]
                self.subject.phone = '' # self.subject.format_phone(patient[5])
                self.subject.sex = patient[6]
                self.subject.get_age()
                if (self.config['config']['api']['tg']['enable'] == 'true'):
                    self.subject.chat_id = self.bd_bot.select_patient_by_phone(self.subject.phone)[7]
                self.drawer.set_age_norm(Pupillometry.get_age_norm(int(self.subject.age)))
                # self.ui.root_window.label_info_text.set(f'Идентификация: {self.subject.phone} {self.subject.name}')
                FrameSaver.check_folder(os.path.join(self.BASE_FOLDER, 'data', str(self.subject.id)))
                self.inspection.set_date_and_time()
                FrameSaver.check_folder(os.path.join(self.BASE_FOLDER, 'data', str(self.subject.id), self.inspection.date[:10]))
                self.inspection.set_uuid()
                self.current_folder = os.path.join(self.BASE_FOLDER, 'data', str(self.subject.id), self.inspection.date[:10], self.inspection.uuid)
                FrameSaver.check_folder(self.current_folder)
                self.path_img_prefix = os.path.join(self.current_folder, self.inspection.uuid + '_' + str(self.subject.phone))
                self.frame_saver.path = self.current_folder
                self.inspection.result.update({
                    'uuid': self.inspection.uuid,
                    'date': self.inspection.date,
                    'subject': {'id': self.subject.id, 'phone': self.subject.phone, 'age': self.subject.age},
                    'result': {}
                })
                self.device.led.l_begin()
                self.report_images = []
                self.previous_results = None
                print(self.subject)
                return {"id": str(self.subject.id), "name": str(self.subject.name), "age": str(self.subject.age), "phone": str(self.subject.phone)}
            else:
                return None
        elif (self.config['config']['api']['bd']['type'] == 'sqlite'):
            if self.api_sqlite.check_patient('+' + phone):
                patient = self.api_sqlite.select_patient_by_phone('+' + phone)
                print('patient=', patient)
                self.subject.id = patient['id']
                self.subject.sex = patient['sex']
                self.subject.date_of_birth = patient['date_of_birth']
                self.subject.get_age()
                self.subject.sph = ''
                self.subject.phone = self.subject.format_phone(patient['phone'])
                self.subject.additional = ''
                self.subject.date_of_registration = patient['created_at']
                self.subject.chat_id = ''
                self.subject.name = patient['first_name']
                self.drawer.set_age_norm(Pupillometry.get_age_norm(int(self.subject.age)))
                # self.ui.root_window.label_info_text.set(f'Идентификация: {self.subject.phone} {self.subject.name}')
                print(f'Идентификация: {self.subject.phone} {self.subject.name}')
                FrameSaver.check_folder(os.path.join(self.BASE_FOLDER, 'data', str(self.subject.phone)))
                self.inspection.set_date_and_time()
                FrameSaver.check_folder(os.path.join(self.BASE_FOLDER, 'data', str(self.subject.phone), self.inspection.date[:10]))
                self.inspection.set_uuid()
                self.current_folder = os.path.join(self.BASE_FOLDER, 'data', str(self.subject.phone), self.inspection.date[:10], self.inspection.uuid)
                FrameSaver.check_folder(self.current_folder)
                self.path_img_prefix = os.path.join(self.current_folder, self.inspection.uuid + '_' + str(self.subject.phone))
                self.frame_saver.path = self.current_folder
                self.inspection.result.update({
                    'uuid': self.inspection.uuid,
                    'date': self.inspection.date,
                    'subject': {'id': self.subject.id, 'phone': self.subject.phone, 'age': self.subject.age},
                    'result': {}
                })
                self.device.led.l_begin()
                self.report_images = []
                self.previous_results = None
                print(self.subject)
                return {"id": str(self.subject.id), "name": str(self.subject.name), "age": str(self.subject.age), "phone": str(self.subject.phone)}
            else:
                return None

    # вызов "идентификации по радужке"
    def iris_id_click(self):
        self.source = 'cam'
        # self.subject.eye_right.iris, self.subject.eye_left.iris
        self.identification.iris_id(self.frame_r, self.frame_l)
        print('id=', len(self.identification.embeddings_left), self.identification.embeddings_right)

    # вызов "регистрации по радужке"
    def iris_reg_click(self, event):
        pass



    # **** управление источниками кадров ***************************************************************************

    # переключение на источник: "камера"
    def cam_click(self):
        if not self.source == 'cam':
            self.source = 'cam'
            self.voiceover.start('начало.mp3')
        else:
            #if not self.device.mode == 'setting':
            self.source = 'fon'

    # конфигурация камер
    def cam_config(self, params):
        self.frame_getter.configure(params)

    #
    def cam_on(self):
        self.source = 'cam'

    #
    def cam_off(self):
        self.source = 'fon'

    # ожидание готовности камер после конфигурации
    def _wait_camera_ready_after_configure(self, timeout: float = 15.0):
        """
        Ожидание готовности камер после конфигурации.
        Проверяет статус камер и ждет когда он станет 'ready'.

        Args:
            timeout: Максимальное время ожидания в секундах

        Returns:
            bool: True если камеры готовы, False если таймаут или ошибка
        """
        start_time = time.time()
        # Даем время на то, чтобы статус мог измениться после configure()
        time.sleep(0.05)

        # Проверяем начальный статус
        initial_status = self.device.cam.get_status()

        # Если статус уже 'ready', проверяем стабильность (не переключится ли на 'configuring')
        if initial_status == 'ready':
            # Ждем немного чтобы убедиться что статус не изменится
            stable_check_time = 0.2
            stable_start = time.time()
            while (time.time() - stable_start) < stable_check_time:
                current_status = self.device.cam.get_status()
                if current_status == 'configuring':
                    # Началась переконфигурация, переходим к ожиданию
                    initial_status = 'configuring'
                    break
                elif current_status == 'error':
                    print(f'[ERROR]: Статус камеры: error при ожидании готовности')
                    return False
                time.sleep(0.05)
            # Если статус остался 'ready' - камеры готовы
            if initial_status == 'ready':
                return True

        # Если статус 'configuring' или 'error', ждем пока станет 'ready'
        if initial_status == 'configuring':
            while (time.time() - start_time) < timeout:
                current_status = self.device.cam.get_status()
                if current_status == 'ready':
                    # Даем еще немного времени для стабилизации
                    time.sleep(0.1)
                    # Проверяем еще раз что статус остался 'ready'
                    if self.device.cam.get_status() == 'ready':
                        return True
                elif current_status == 'error':
                    print(f'[ERROR]: Статус камеры: error при ожидании готовности')
                    return False
                time.sleep(0.05)
        elif initial_status == 'error':
            print(f'[ERROR]: Начальный статус камеры: error')
            return False

        # Таймаут
        print(f'[WARNING]: Таймаут ожидания готовности камер (>{timeout} сек)')
        return False



    # ***** запуск методик обследования ****************************************************************************

    # запуск методики "ПОКРАСНЕНИЯ"
    def redness_click(self):
        #self.device.cam._flag_configuring = True
        self.config['config']['mode']['redness']['cam'].update(self.config['config']['mode']['redness']['cam']['step_1'])
        self.cam_config(self.config['config']['mode']['redness']['cam']) # конфигурируем получатель кадров
        print(f'{datetime.now()}---------__redness_start--------------')
        thread_redness = Thread(target=self.__redness_start)
        thread_redness.daemon = True
        thread_redness.start()

    # поток ожидания готовности запуска методики "ПОКРАСНЕНИЯ"
    def __redness_start(self):
        if not os.name == 'nt':
            self.shaper_rknn.set_scale((self.config['config']['mode']['redness']['cam']['width'],
                                        self.config['config']['mode']['redness']['cam']['height']))

        # Ожидаем готовности камер после конфигурации
        if not self._wait_camera_ready_after_configure(timeout=15.0):
            print(f'[ERROR]: Камеры не готовы для запуска методики redness')
            return
        time.sleep(4.0)
        print(f'{datetime.now()}++++++++++__redness_start++++++++++++')
        self.voiceover.stop()
        self.voiceover.start('смотрите прямо.mp3')
        self.inspection.set_scenario(['redness'])
        self.inspection.start()
        self.flag_saved_result = False
        self.inspection.result['result'].update({self.inspection.method: {'right': {}, 'left': {}}, 'geometry': {'right': {}, 'left': {}} })

    # запуск методики "ПУПИЛЛОМЕТРИЯ"
    def pupilometry_click(self):
        #self.voiceover.stop()
        self.voiceover.start('смотрите прямо.mp3')
        self.cam_config(self.config['config']['mode']['pupillometry']['cam']) # конфигурируем получатель кадров
        print(f'{datetime.now()}---------__pupilometry_start--------------')
        thread_pupilometry = Thread(target=self.__pupilometry_start)
        thread_pupilometry.daemon = True
        thread_pupilometry.start()

    # поток ожидания готовности запуска методики "ПУПИЛЛОМЕТРИЯ"
    def __pupilometry_start(self):
        if not os.name == 'nt':
            self.shaper_rknn.set_scale((self.config['config']['mode']['pupillometry']['cam']['width'],
                                        self.config['config']['mode']['pupillometry']['cam']['height']))

        # Ожидаем готовности камер после конфигурации
        if not self._wait_camera_ready_after_configure(timeout=15.0):
            print(f'[ERROR]: Камеры не готовы для запуска методики pupillometry')
            return
        time.sleep(2.0)
        print(f'{datetime.now()}++++++++++__pupilometry_start++++++++++++')
        self.inspection.set_scenario(['pupillometry'])
        self.inspection.start()
        self.flag_saved_result = False
        self.inspection.result['result'].update({self.inspection.method: {'right': {}, 'left': {}}})
        time.sleep(3.0)
        self.frame_saver.start(self.frame_getter, self.inspection.uuid, self.subject.phone, 'both', self.inspection.method)

    # запуск методики "НИСТАГМОГРАФИЯ"
    def nystagmus_click(self):
        pass

    # запуск методики "ОБЪЕМ ДВИЖЕНИЯ ГЛАЗ"
    def odg_click(self):
        self.voiceover.stop()
        self.voiceover.start('смотрите прямо.mp3')
        self.cam_config(self.config['config']['mode']['odg']['cam'])  # конфигурируем получатель кадров
        print(f'{datetime.now()}---------__odg_start--------------')
        thread_odg = Thread(target=self.__odg_start)
        thread_odg.daemon = True
        thread_odg.start()

    # поток ожидания готовности запуска методики "ОБЪЕМ ДВИЖЕНИЯ ГЛАЗ"
    def __odg_start(self):
        if not os.name == 'nt':
            self.shaper_rknn.set_scale((self.config['config']['mode']['odg']['cam']['width'],
                                        self.config['config']['mode']['odg']['cam']['height']))

        # Ожидаем готовности камер после конфигурации
        if not self._wait_camera_ready_after_configure(timeout=15.0):
            print(f'[ERROR]: Камеры не готовы для запуска методики odg')
            return
        time.sleep(2.0)
        print(f'{datetime.now()}++++++++++__odg_start++++++++++++')
        self.inspection.set_scenario(['odg'])
        self.inspection.start()
        self.flag_saved_result = False
        self.inspection.result['result'].update({self.inspection.method: {'right': {}, 'left': {}}})

    # прерывание текущей методики
    def break_click(self):
        if self.inspection.process is not None:
            self.inspection.process.stop()





    def set_current_dataset(self, name):
        self.current_folder = os.path.join(self.BASE_FOLDER, 'data', 'datasets', name)
        FrameSaver.check_folder(self.current_folder)
        self.frame_saver.path = self.current_folder
        return self.dataset.set_current_dataset(name)

    def start_dataset_video_recording(self, filename):
        """
        Начало записи видео для датасета
        """
        if self.device.mode != 'dataset':
            return False
        
        # Запускаем запись через frame_saver
        self.frame_saver.start(
            self.frame_getter,
            '',  # guid не используется для dataset
            '',  # phone не используется для dataset
            'both',  # eye - записываем оба глаза
            'dataset',  # method
            angle='',  # angle не используется
            filename=filename  # передаем сгенерированное имя файла
        )
        return True

    def pause_dataset_video_recording(self):
        """
        Пауза записи видео для датасета
        """
        if self.device.mode != 'dataset':
            return False
        
        # Ставим запись на паузу
        self.frame_saver.pause()
        return True

    def resume_dataset_video_recording(self):
        """
        Возобновление записи видео для датасета
        """
        if self.device.mode != 'dataset':
            return False
        
        # Возобновляем запись
        self.frame_saver.resume()
        return True

    def stop_dataset_video_recording(self):
        """
        Остановка записи видео для датасета
        """
        if self.device.mode != 'dataset':
            return False
        
        # Останавливаем запись
        self.frame_saver.stop()
        
        # Обновляем информацию о датасете после сохранения
        self.master.after(100, lambda: self.ui.commands.get('__update_dataset_info', lambda: None)())
        
        return True


    # ***** управление осветителями ********************************************************************************

    # управление осветителями кольца
    def led_angle_click(self, angle):
        self.device.led.l_angle(angle)

    # красный
    def led_red(self):
        self.device.led.l_red()

    # зеленый
    def led_green(self):
        self.device.led.l_green()

    # синий
    def led_blue(self):
        self.device.led.l_blue()

    # белый
    def led_white(self):
        self.device.led.l_white()

    # инфракрасный
    def led_ir(self):
        print('** ir **')
        self.device.led.l_ir()

    # вспышка
    def led_flash(self, duration):
        print('** flash **')
        self.device.led.l_flash(duration)

    # все кольцо
    def led_ring_all(self):
        print('** ring **')
        self.device.led.l_ring_all()

    #
    def led_cam_click(self):
        pass



    # ***** рисование мышкой ***************************************************************************************

    # начало рисования (нажатие левой кнопки мыши)
    def drawing_start(self, img_path):
        img = cv2.imread(img_path)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = cv2.resize(img, (1600, 900), interpolation=cv2.INTER_AREA)
        return img

    #
    def drawing(self, img, mode, start_point, end_point, obb_1_point=None, obb_2_point=None, obb_3_point=None, obb_4_point=None):
        _img = self.drawer.drawing(img, mode, start_point, end_point, obb_1_point, obb_2_point, obb_3_point,
                                   obb_4_point)
        return _img

    # рисование (движение мышки с нажатой левой кнопкой)
    def drawing_moving(self, img, mode, start_point, end_point, cursor_point, eye='right'):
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
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point)
                if self.start_point[0] < self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_1_point = (self.start_point[0] - self.delta_x, self.start_point[1] - self.delta_y)
                    self.obb_2_point = (self.end_point[0] - self.delta_x, self.end_point[1] - self.delta_y)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point)
                if self.start_point[0] > self.end_point[0] and self.start_point[1] < self.end_point[1]:
                    self.obb_1_point = (self.start_point[0] - self.delta_x, self.start_point[1] - self.delta_y)
                    self.obb_2_point = (self.end_point[0] - self.delta_x, self.end_point[1] - self.delta_y)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point)
                if self.start_point[0] > self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_1_point = (self.start_point[0] + self.delta_x, self.start_point[1] - self.delta_y)
                    self.obb_2_point = (self.end_point[0] + self.delta_x, self.end_point[1] - self.delta_y)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point, self.obb_2_point)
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
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point,
                                               self.obb_2_point, self.obb_3_point, self.obb_4_point)
                if self.start_point[0] < self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] + self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] + self.delta_x, self.end_point[1] + self.delta_y)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point,
                                               self.obb_2_point, self.obb_3_point, self.obb_4_point)
                if self.start_point[0] > self.end_point[0] and self.start_point[1] < self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] + self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] + self.delta_x, self.end_point[1] + self.delta_y)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point,
                                               self.obb_2_point, self.obb_3_point, self.obb_4_point)
                if self.start_point[0] > self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] - self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] - self.delta_x, self.end_point[1] + self.delta_y)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point,
                                               self.obb_2_point, self.obb_3_point, self.obb_4_point)
        if mode == 'end':
            self.start_point = start_point
            self.end_point = end_point
            if cursor_point[1] > self.end_point[1]:
                self.delta_y = abs(cursor_point[1] - self.end_point[1])
                a = abs(self.start_point[0] - self.end_point[0])
                b = abs(self.start_point[1] - self.end_point[1])
                c = math.sqrt(a * a + b * b)
                alpha = math.asin(b / c)
                self.delta_x = abs(int(math.tan(alpha) * self.delta_y))
                self.fissure_temp = None
                if self.start_point[0] < self.end_point[0] and self.start_point[1] < self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] - self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] - self.delta_x, self.end_point[1] + self.delta_y)
                    self.fissure_temp = self.manual_get_fissure(
                        [self.start_point, self.end_point, self.obb_1_point, self.obb_2_point, self.obb_3_point,
                         self.obb_4_point], eye)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point,
                                               self.obb_2_point, self.obb_3_point, self.obb_4_point,
                                               self.fissure_temp['center'])
                if self.start_point[0] < self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] + self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] + self.delta_x, self.end_point[1] + self.delta_y)
                    self.fissure_temp = self.manual_get_fissure(
                        [self.start_point, self.end_point, self.obb_1_point, self.obb_2_point, self.obb_3_point,
                         self.obb_4_point], eye)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point,
                                               self.obb_2_point, self.obb_3_point, self.obb_4_point,
                                               self.fissure_temp['center'])
                if self.start_point[0] > self.end_point[0] and self.start_point[1] < self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] + self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] + self.delta_x, self.end_point[1] + self.delta_y)
                    self.fissure_temp = self.manual_get_fissure(
                        [self.start_point, self.end_point, self.obb_1_point, self.obb_2_point, self.obb_3_point,
                         self.obb_4_point], eye)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point,
                                               self.obb_2_point, self.obb_3_point, self.obb_4_point,
                                               self.fissure_temp['center'])
                if self.start_point[0] > self.end_point[0] and self.start_point[1] >= self.end_point[1]:
                    self.obb_3_point = (self.start_point[0] - self.delta_x, self.start_point[1] + self.delta_y)
                    self.obb_4_point = (self.end_point[0] - self.delta_x, self.end_point[1] + self.delta_y)
                    self.fissure_temp = self.manual_get_fissure(
                        [self.start_point, self.end_point, self.obb_1_point, self.obb_2_point, self.obb_3_point,
                         self.obb_4_point], eye)
                    return self.drawer.drawing(img, mode, self.start_point, self.end_point, self.obb_1_point,
                                               self.obb_2_point, self.obb_3_point, self.obb_4_point,
                                               self.fissure_temp['center'])

    #
    def draw_odg(self, img_path, eye, graph):
        _img = cv2.imread(img_path)
        _img = cv2.cvtColor(_img, cv2.COLOR_BGR2RGB)

        if '_odg_center' in img_path:
            img_path_center = img_path
        else:
            img_path_center = img_path[:img_path.find('_odg_') + 5] + 'center.png'  #
        _img_center = cv2.imread(img_path_center)
        eye_odg_center = self.shaper_rknn.get_data_by_detector(ImgProcessor.bgr_to_gray(ImgProcessor.clahe(_img_center.copy())))
        koef = eye_odg_center['iris']['radiuses'][0] / 5

        _img = self.drawer.get_alpha_image(_img, (255, 255, 255), eye_odg_center['pupil']['center'], koef)
        img_graph_odg = self.drawer.draw_result_graph_odg(graph, eye, eye_odg_center['pupil']['center'], _img, koef)
        return img_graph_odg

    #
    def draw_(self):
        pass

    # TODO: добавить чтение картинки opencv при создании edit_win
    #
    def draw_results(self, img_path, mode, eye):
        img_orig = cv2.imread(img_path)
        img = img_orig.copy()
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        if mode == 'iris':
            if eye == 'right':
                img = self.drawer.draw_iris_mask(img.copy(),
                     self.inspection.result['result']['geometry']['raw']['right']['iris']['center'],
                     self.inspection.result['result']['geometry']['raw']['right']['iris']['radiuses'],
                     self.inspection.result['result']['geometry']['raw']['right']['pupil']['center'],
                     self.inspection.result['result']['geometry']['raw']['right']['pupil']['radiuses'], 0, (0, 0, 0))
            else:
                img = self.drawer.draw_iris_mask(img.copy(),
                     self.inspection.result['result']['geometry']['raw']['left']['iris']['center'],
                     self.inspection.result['result']['geometry']['raw']['left']['iris']['radiuses'],
                     self.inspection.result['result']['geometry']['raw']['left']['pupil']['center'],
                     self.inspection.result['result']['geometry']['raw']['left']['pupil']['radiuses'], 0, (0, 0, 0))

        if mode == 'pupil':
            if eye == 'right':
                img = self.drawer.draw_pupil_mask(img.copy(),
                                  self.inspection.result['result']['geometry']['raw']['right']['pupil']['center'],
                                  self.inspection.result['result']['geometry']['raw']['right']['pupil']['radiuses'],
                                  0, (0, 0, 0))
            else:
                img = self.drawer.draw_pupil_mask(img.copy(),
                                  self.inspection.result['result']['geometry']['raw']['left']['pupil']['center'],
                                  self.inspection.result['result']['geometry']['raw']['left']['pupil']['radiuses'],
                                  0, (0, 0, 0))

        if mode == 'fissure':
            if eye == 'right':
                if '_right_redness_center' in img_path:
                    if self.inspection.result['result']['geometry']['right']['fissure']['mask'] is not None:
                        img = self.drawer.draw_sclera_mask(img.copy(),
                                                           self.inspection.result['result']['geometry']['right'][
                                                               'fissure']['mask'], (0, 0, 0))
                if '_right_redness_90' in img_path:
                    if self.inspection.result['result']['redness']['right']['90']['sclera']['mask'] is not None:
                        img = self.drawer.draw_sclera_mask(img.copy(),
                                                           self.inspection.result['result']['redness']['right'][
                                                               '90']['sclera']['mask'], (0, 0, 0))
                if '_right_redness_270' in img_path:
                    if self.inspection.result['result']['redness']['right']['270']['sclera']['mask'] is not None:
                        img = self.drawer.draw_sclera_mask(img.copy(),
                                                           self.inspection.result['result']['redness']['right'][
                                                               '270']['sclera']['mask'], (0, 0, 0))
            else:
                if '_left_redness_center' in img_path:
                    if self.inspection.result['result']['geometry']['left']['fissure']['mask'] is not None:
                        img = self.drawer.draw_sclera_mask(img.copy(),
                                                           self.inspection.result['result']['geometry']['left'][
                                                               'fissure']['mask'], (0, 0, 0))
                if '_left_redness_90' in img_path:
                    if self.inspection.result['result']['redness']['left']['90']['sclera']['mask'] is not None:
                        img = self.drawer.draw_sclera_mask(img.copy(),
                                                           self.inspection.result['result']['redness']['left'][
                                                               '90']['sclera']['mask'], (0, 0, 0))
                if '_left_redness_270' in img_path:
                    if self.inspection.result['result']['redness']['left']['270']['sclera']['mask'] is not None:
                        img = self.drawer.draw_sclera_mask(img.copy(),
                                                           self.inspection.result['result']['redness']['left'][
                                                               '270']['sclera']['mask'], (0, 0, 0))

        if mode == 'vessels':
            if eye == 'right':
                if '_right_redness_90' in img_path:
                    if self.inspection.result['result']['redness']['right']['90']['vessels']['mask'] is not None:
                        img = self.drawer.draw_vessels_mask(img.copy(),
                                                            self.inspection.result['result']['redness']['right'][
                                                                '90']['vessels']['mask'], (0, 0, 0))
                if '_right_redness_270' in img_path:
                    if self.inspection.result['result']['redness']['right']['270']['vessels']['mask'] is not None:
                        img = self.drawer.draw_vessels_mask(img.copy(),
                                                            self.inspection.result['result']['redness']['right'][
                                                                '270']['vessels']['mask'], (0, 0, 0))
            else:
                if '_left_redness_90' in img_path:
                    if self.inspection.result['result']['redness']['left']['90']['vessels']['mask'] is not None:
                        img = self.drawer.draw_vessels_mask(img.copy(),
                                                            self.inspection.result['result']['redness']['left'][
                                                                '90']['vessels']['mask'], (0, 0, 0))
                if '_left_redness_270' in img_path:
                    if self.inspection.result['result']['redness']['left']['270']['vessels']['mask'] is not None:
                        img = self.drawer.draw_vessels_mask(img.copy(),
                                                            self.inspection.result['result']['redness']['left'][
                                                                '270']['vessels']['mask'], (0, 0, 0))

        if mode == 'iris_pupil':
            if eye == 'right':
                img = self.drawer.draw_iris_pupil_mask(img.copy(),
                                                       self.inspection.result['result']['geometry']['right'][
                                                           'iris']['center'],
                                                       self.inspection.result['result']['geometry']['right'][
                                                           'iris']['radiuses'],
                                                       self.inspection.result['result']['geometry']['right'][
                                                           'pupil']['center'],
                                                       self.inspection.result['result']['geometry']['right'][
                                                           'pupil']['radiuses'], 0, (0, 0, 0))
            else:
                img = self.drawer.draw_iris_pupil_mask(img.copy(),
                                                       self.inspection.result['result']['geometry']['left']['iris'][
                                                           'center'],
                                                       self.inspection.result['result']['geometry']['left']['iris'][
                                                           'radiuses'],
                                                       self.inspection.result['result']['geometry']['left'][
                                                           'pupil']['center'],
                                                       self.inspection.result['result']['geometry']['left'][
                                                           'pupil']['radiuses'], 0, (0, 0, 0))

        if mode == 'iris_fissure':
            if eye == 'right':
                img = self.drawer.draw_iris_sclera_mask(img.copy(),
                                                        self.inspection.result['result']['geometry']['right'][
                                                            'iris']['center'],
                                                        self.inspection.result['result']['geometry']['right'][
                                                            'iris']['radiuses'],
                                                        self.inspection.result['result']['geometry']['right'][
                                                            'pupil']['center'],
                                                        self.inspection.result['result']['geometry']['right'][
                                                            'pupil']['radiuses'],
                                                        self.inspection.result['result']['geometry']['right'][
                                                            'fissure']['mask'], 0, (0, 0, 0))
            else:
                img = self.drawer.draw_iris_sclera_mask(img.copy(),
                                                        self.inspection.result['result']['geometry']['left'][
                                                            'iris']['center'],
                                                        self.inspection.result['result']['geometry']['left'][
                                                            'iris']['radiuses'],
                                                        self.inspection.result['result']['geometry']['left'][
                                                            'pupil']['center'],
                                                        self.inspection.result['result']['geometry']['left'][
                                                            'pupil']['radiuses'],
                                                        self.inspection.result['result']['geometry']['left'][
                                                            'fissure']['mask'], 0, (0, 0, 0))

        if mode == 'pupil_fissure':
            if eye == 'right':
                img = self.drawer.draw_pupil_sclera_mask(img.copy(),
                                                         self.inspection.result['result']['geometry']['right'][
                                                             'pupil']['center'],
                                                         self.inspection.result['result']['geometry']['right'][
                                                             'pupil']['radiuses'],
                                                         self.inspection.result['result']['geometry']['right'][
                                                             'fissure']['mask'], 0, (0, 0, 0))
            else:
                img = self.drawer.draw_pupil_sclera_mask(img.copy(),
                                                         self.inspection.result['result']['geometry']['left'][
                                                             'pupil']['center'],
                                                         self.inspection.result['result']['geometry']['left'][
                                                             'pupil']['radiuses'],
                                                         self.inspection.result['result']['geometry']['left'][
                                                             'fissure']['mask'], 0, (0, 0, 0))

        if mode == 'iris_pupil_fissure':
            if eye == 'right':
                img = self.drawer.draw_iris_pupil_sclera_mask(img.copy(),
                                                              self.inspection.result['result']['geometry']['right'][
                                                                  'iris']['center'],
                                                              self.inspection.result['result']['geometry']['right'][
                                                                  'iris']['radiuses'],
                                                              self.inspection.result['result']['geometry']['right'][
                                                                  'pupil']['center'],
                                                              self.inspection.result['result']['geometry']['right'][
                                                                  'pupil']['radiuses'],
                                                              self.inspection.result['result']['geometry']['right'][
                                                                  'fissure']['mask'], 0, (0, 0, 0))
            else:
                img = self.drawer.draw_iris_pupil_sclera_mask(img.copy(),
                                                              self.inspection.result['result']['geometry']['left'][
                                                                  'iris']['center'],
                                                              self.inspection.result['result']['geometry']['left'][
                                                                  'iris']['radiuses'],
                                                              self.inspection.result['result']['geometry']['left'][
                                                                  'pupil']['center'],
                                                              self.inspection.result['result']['geometry']['left'][
                                                                  'pupil']['radiuses'],
                                                              self.inspection.result['result']['geometry']['left'][
                                                                  'fissure']['mask'], 0, (0, 0, 0))

        if mode == 'symmetry':
            if eye == 'right':
                koeff_img = self.inspection.result['result']['odg']['raw']['left']['ratio']
                koeff_graph = 1000 / 24  # 1000 это диаметр графика, 24 это диаметр глаза
                scale = koeff_graph / koeff_img
                old_center = self.inspection.result['result']['odg']['raw']['left']['pupil']['center']
                img = self.drawer.draw_odg_symmetry(img, self.inspection.result['result']['odg']['raw']['left']['graph'],
                                                    old_center, scale)
            else:
                koeff_img = self.inspection.result['result']['odg']['raw']['right']['ratio']
                koeff_graph = 1000 / 24  # 1000 это диаметр графика, 24 это диаметр глаза
                scale = koeff_graph / koeff_img
                old_center = self.inspection.result['result']['odg']['raw']['right']['pupil']['center']
                img = self.drawer.draw_odg_symmetry(img, self.inspection.result['result']['odg']['raw']['right']['graph'],
                                                    old_center, scale)

        img = cv2.resize(img, (1600, 900), interpolation=cv2.INTER_AREA)
        return img

    #
    def manual_get_fissure(self, kpts, eye):
        if eye == 'right':
            dx = abs(kpts[1][0] - kpts[0][0])
            dy = abs(kpts[1][1] - kpts[0][1])
            tilt_angle = math.degrees(math.atan(dy / dx))
            width = math.hypot(dx, dy)
            dx = abs(kpts[5][0] - kpts[3][0])
            dy = abs(kpts[5][1] - kpts[3][1])
            height = math.hypot(dx, dy)
            # TODO: 0.2 - это доля длины слезного уголка в длине глазной щели + 0.4 - это половина глазного яблока, взять ее из сегментатора
            r = math.hypot(0.6 * width, 0.5 * height)
            betta_angle = math.degrees(math.atan((0.5 * height) / (0.6 * width)))
            gamma_angle = betta_angle + tilt_angle if kpts[0][1] >= kpts[1][1] else betta_angle - tilt_angle
            dx = abs(r * math.cos(math.radians(gamma_angle)))
            dy = abs(r * math.sin(math.radians(gamma_angle)))
            center = (int(kpts[4][0] + dx), int(kpts[4][1] - dy))
            return {'tilt_angle': int(tilt_angle), 'width': int(width), 'height': int(height), 'center': center}

    #
    def save_result_click(self, eye, mode):
        if mode == 'fissure_width':
            if eye == 'right':
                kpts = [self.start_point, self.end_point, self.obb_1_point, self.obb_2_point, self.obb_3_point,
                        self.obb_4_point]
                fissure = self.manual_get_fissure(kpts, eye)
                self.inspection.result['result']['geometry']['right']['fissure'].update({
                    'inner_corner': self.start_point,
                    'outer_corner': self.end_point,
                    'obb': [self.obb_1_point, self.obb_2_point, self.obb_3_point, self.obb_4_point],
                    'tilt_angle': fissure['tilt_angle'],
                    'width': fissure['width'],
                    'height': fissure['height'],
                    'center': fissure['center']})



    # ==================================================================================================================
    # ОБРАБОТКА РЕЗУЛЬТАТОВ ============================================================================================
    # ==================================================================================================================

    # обработка результатов обследований
    def analyze_results(self):
        #self.__get_previous_results()
        #self.__get_answers()
        self.__analyze_geometry()
        self.__analyze_pupillometry()
        self.__analyze_odg()
        self.__extract_features()
        self.__save_report_pdf()
        self.__save_report_json()
        self.__save_report_to_bd()
        self.__send_report_to_share()
        #self.__send_report_to_telegram()
        self.voiceover.start('результаты отправлены.mp3')

    # получение предыдущих результатов
    def __get_previous_results(self):
        self.previous_results = self.json_handler.read_json_from_sqlite("inspections", self.subject.id)
        #print(f'previous_results={self.previous_results}')

    # получение ответов на опросники из базы данных
    def __get_answers(self):
        try:
            #phone = self.subject.phone
            #id_patient = self.bd_bot.select_patient_by_phone(phone)[0]
            id_patient = 67 # ЦЛКЗ
            _select = self.bd_bot.get_answer(id_patient)
            if not _select is None:
                answers = _select[4]
                date_answers = _select[2]
                conclusion = _select[5]
                data = {'date_answers': date_answers, 'answers': answers, 'conclusion': conclusion}
                img_answers = self.drawer.draw_report_answers((1920, 1080), data, (255, 255, 255), (0, 0, 0))
                self.report_images.append(ImgProcessor.cv2_to_pil(img_answers))
        except Exception as err:
            print(f'[ERROR]: ошибка получения ответов на опросники из базы данных: {err}')

    # обработка результатов геометрии и покраснений
    def __analyze_geometry(self):
        try:
            _plug = np.zeros((600, 800, 3), np.uint8) # заглушка на случай отсутствия снимка
            _plug[:, :] = (255, 255, 255)
            _imgs_dict = {}
            fns_lst = [
                '_right_redness_ir.png',
                '_left_redness_ir.png',
                '_right_redness_white.png',
                '_left_redness_white.png',
                '_right_redness_90.png',
                '_right_redness_270.png',
                '_left_redness_90.png',
                '_left_redness_270.png'
            ]
            for fn in fns_lst:
                if os.path.exists(self.path_img_prefix + fn):
                    _img = cv2.imread(self.path_img_prefix + fn)
                    _imgs_dict.update({fn: _img})

            eye_r = self.shaper_rknn.get_data_by_detector(_imgs_dict.get('_right_redness_ir.png', _plug).copy())
            eye_l = self.shaper_rknn.get_data_by_detector(_imgs_dict.get('_left_redness_ir.png', _plug).copy())
            ratio_r = eye_r['iris']['radiuses'][0] / 5
            ratio_l = eye_l['iris']['radiuses'][0] / 5
            #fissure_right = self.shaper_gaze.get_data_by_detector(_img_r.copy())
            #fissure_left = self.shaper_gaze.get_data_by_detector(_img_l.copy())

            geometry = {}
            # _img_geometry_report = self.drawer.draw_report_text_geometry((1920, 1080), geometry, (255, 255, 255), (0, 0, 0))
            # self.report_images.append(ImgProcessor.cv2_to_pil(_img_geometry_report))
            self.report_images.append(ImgProcessor.cv2_to_pil(ImgProcessor.saturation(_imgs_dict.get('_right_redness_white.png', _plug))))
            self.report_images.append(ImgProcessor.cv2_to_pil(ImgProcessor.saturation(_imgs_dict.get('_left_redness_white.png', _plug))))

            # strabismus = {}
            # _img_strabismus_report = self.drawer.draw_report_text_strabismus((1920, 1080), strabismus, (255, 255, 255), (0, 0, 0))
            # self.report_images.append(_img_strabismus_report)
            _img_strabismus_eye = self.drawer.draw_strabismus((1920,1080), _imgs_dict.get('_right_redness_ir.png', _plug), _imgs_dict.get('_left_redness_ir.png', _plug), _imgs_dict.get('_right_redness_white.png', _plug), _imgs_dict.get('_left_redness_white.png', _plug))
            self.report_images.append(ImgProcessor.cv2_to_pil(_img_strabismus_eye))

            redness = {}
            # _img_redness_report = self.drawer.draw_report_text_redness((1920, 1080), redness, (255, 255, 255), (0, 0, 0))
            # self.report_images.append(ImgProcessor.cv2_to_pil(_img_redness_report))
            self.report_images.append(ImgProcessor.cv2_to_pil(ImgProcessor.saturation(_imgs_dict.get('_right_redness_90.png', _plug))))
            self.report_images.append(ImgProcessor.cv2_to_pil(ImgProcessor.saturation(_imgs_dict.get('_right_redness_270.png', _plug))))
            self.report_images.append(ImgProcessor.cv2_to_pil(ImgProcessor.saturation(_imgs_dict.get('_left_redness_90.png', _plug))))
            self.report_images.append(ImgProcessor.cv2_to_pil(ImgProcessor.saturation(_imgs_dict.get('_left_redness_270.png', _plug))))

            self.inspection.result["result"]["geometry"].update({
                "raw": {
                    "right": {
                        "iris": {"center": list(eye_r['iris']['center']), "radiuses": list(eye_r['iris']['radiuses'])},
                        "pupil": {"center": list(eye_r['pupil']['center']), "radiuses": list(eye_r['pupil']['radiuses'])},
                        "fissure": {},
                        "ratio": str(ratio_r),
                        "size": [self.config['config']['mode']['redness']['cam']['width'] // 2, self.config['config']['mode']['redness']['cam']['height']]
                    },
                    "left": {
                        "iris": {"center": list(eye_l['iris']['center']), "radiuses": list(eye_l['iris']['radiuses'])},
                        "pupil": {"center": eye_l['pupil']['center'], "radiuses": eye_l['pupil']['radiuses']},
                        "fissure": {},
                        "ratio": str(ratio_l),
                        "size": [int(self.config['config']['mode']['redness']['cam']['width'] // 2), int(self.config['config']['mode']['redness']['cam']['height'])]
                    }
                },
                "analyzed": geometry
            })
            self.inspection.result["result"]["redness"].update({
                "raw": {
                    "right": {
                        "90": {"vessels": {"mask": ""}, "sclera": {"mask": ""}},
                        "270": {"vessels": {"mask": ""}, "sclera": {"mask": ""}}
                    },
                    "left": {
                        "90": {"vessels": {"mask": ""}, "sclera": {"mask": ""}},
                        "270": {"vessels": {"mask": ""}, "sclera": {"mask": ""}}
                    }
                },
                "analyzed": redness
            })
        except Exception as err:
            print(f'[ERROR]: обработки результатов геометрии: {err}')

    # обработка результатов пупиллометрии
    def __analyze_pupillometry(self):
        try:
            _plug = np.zeros((600, 800, 3), np.uint8)  # заглушка на случай отсутствия снимка
            _plug[:, :] = (255, 255, 255)
            _imgs_dict = {}
            fns_lst = [
                '_right_pupillometry_ir.png',
                '_left_pupillometry_ir.png',
                '_right_redness_white.png',
                '_left_redness_white.png'
            ]
            for fn in fns_lst:
                if os.path.exists(self.path_img_prefix + fn):
                    _img = cv2.imread(self.path_img_prefix + fn)
                    _imgs_dict.update({fn: _img})

            try:
                pupillogram_right_old = self.previous_results['result']['pupillometry']['analyzed']['input_data'].get('graph_right', None)
                pupillogram_left_old = self.previous_results['result']['pupillometry']['analyzed']['input_data'].get('graph_left', None)
                params_right_old = self.previous_results['result']['pupillometry']['analyzed'].get('right_eye', {})
                params_left_old = self.previous_results['result']['pupillometry']['analyzed'].get('left_eye', {})
            except Exception as err:
                pupillogram_right_old = None
                pupillogram_left_old = None
                params_right_old = {}
                params_left_old = {}
                print(err)

            flash_time = 5.0 #len(self.inspection.result["result"]["pupillometry"]["raw"]["right"]["graph"]) // 4
            flash_time_ms = int(flash_time * 1000)
            pupillogram_analyzer = PupillogramAnalyzer(flash_time=flash_time,
                                age=int(self.subject.age),
                                graph_right=self.inspection.result["result"]["pupillometry"]["raw"]["right"]["graph"],
                                graph_left=self.inspection.result["result"]["pupillometry"]["raw"]["left"]["graph"],
                                params_right_old=params_right_old,
                                params_left_old=params_left_old)
            pupillometry_results = pupillogram_analyzer.get_results()
            pupillogram_right = pupillometry_results['input_data']['graph_right']
            pupillogram_left = pupillometry_results['input_data']['graph_left']
            norm = pupillometry_results['input_data']['age_norm']
            draw_params = {
                "bg_color": (0, 0, 0),  # цвет фона
                "graph_color": (255, 255, 255),  # цвет графика
                "opposite_color": (255, 255, 0),
                "norm_color": (255, 0, 0),  # цвет линий возрастной нормы
                "axes_color": (0, 255, 255),  # цвет осей
                "flash_color": (0, 255, 0),  # цвет линии вспышки
                "text_color": (255, 255, 0),  # цвет текста
                "size": (1920, 1080),  # размер изображения
            }

            similarity = pupillometry_results['similarity']

            img_pupillogram_text = self.drawer.draw_report_text_pupillometry((1920, 1080), pupillometry_results, (255, 255, 255), (0, 0, 0))
            img_pupillogram_eyes = self.drawer.draw_pupillogram_eyes((1920, 1080),
                                                                     _imgs_dict.get('_right_redness_white.png', _plug),
                                                                     _imgs_dict.get('_left_redness_white.png', _plug),
                                                                     _imgs_dict.get('_right_pupillometry_ir.png', _plug),
                                                                     _imgs_dict.get('_left_pupillometry_ir.png', _plug))
            img_pupillogram_right = self.drawer.draw_pupillogram(pupillogram_right, flash_time_ms, norm, 'right', draw_params)
            img_pupillogram_left = self.drawer.draw_pupillogram(pupillogram_left, flash_time_ms, norm, 'left', draw_params)
            img_pupillogram_similarity = self.drawer.draw_pupillogram_similarity(pupillogram_right, pupillogram_left, flash_time_ms, similarity, draw_params)
            _img_lst = [
                img_pupillogram_text,
                img_pupillogram_eyes,
                img_pupillogram_right,
                img_pupillogram_left,
                img_pupillogram_similarity
            ]
            for _img in _img_lst:
                self.report_images.append(ImgProcessor.cv2_to_pil(_img))

            if not pupillogram_right_old is None:
                img_pupillogram_right_dynamics = self.drawer.draw_pupillogram_dynamics('right', pupillogram_right, pupillogram_right_old, flash_time, draw_params)
                self.report_images.append(ImgProcessor.cv2_to_pil(img_pupillogram_right_dynamics))
            if not pupillogram_left_old is None:
                img_pupillogram_left_dynamics = self.drawer.draw_pupillogram_dynamics('left', pupillogram_left, pupillogram_left_old, flash_time, draw_params)
                self.report_images.append(ImgProcessor.cv2_to_pil(img_pupillogram_left_dynamics))

            '''
            self.frame_saver.img_save(img_pupillogram_text, self.inspection.uuid, self.subject.phone, 'both', 'pupillometry', angle='text')
            self.frame_saver.img_save(img_pupillogram_eyes, self.inspection.uuid, self.subject.phone, 'both', 'pupillometry', angle='eyes')
            self.frame_saver.img_save(img_pupillogram_right, self.inspection.uuid, self.subject.phone, 'right', 'pupillometry', angle='graph')
            self.frame_saver.img_save(img_pupillogram_left, self.inspection.uuid, self.subject.phone, 'left', 'pupillometry', angle='graph')
            self.frame_saver.img_save(img_pupillogram_similarity, self.inspection.uuid, self.subject.phone, 'both', 'pupillogram', angle='similarity')
            self.frame_saver.img_save(img_pupillogram_right_dynamics, self.inspection.uuid, self.subject.phone, 'right', 'pupillogram', angle='dynamics')
            self.frame_saver.img_save(img_pupillogram_left_dynamics, self.inspection.uuid, self.subject.phone, 'left', 'pupillogram', angle='dynamics')
            '''
            self.inspection.result["result"]["pupillometry"].update({"analyzed": pupillometry_results})
        except Exception as err:
            print(f'[ERROR]: ошибка обработки результатов пупиллометрии: {err}')

    # обработка результатов одг
    def __analyze_odg(self):
        try:
            _img_r_path = self.path_img_prefix + '_right_odg_center.png'
            _img_r = cv2.imread(_img_r_path)
            _img_l_path = self.path_img_prefix + '_left_odg_center.png'
            _img_l = cv2.imread(_img_l_path)
            eye_right = self.shaper_rknn.get_data_by_detector(ImgProcessor.bgr_to_gray(_img_r.copy()))
            ratio_right_current = eye_right['iris']['radiuses'][0] / 5
            center_right_current = eye_right['iris']['center']
            eye_left = self.shaper_rknn.get_data_by_detector(ImgProcessor.bgr_to_gray(_img_l.copy()))
            ratio_left_current = eye_left['iris']['radiuses'][0] / 5
            center_left_current = eye_left['iris']['center']
            try:
                ratio_right_old = self.previous_results['result']['odg']['raw']['right']['ratio']
                ratio_left_old = self.previous_results['result']['odg']['raw']['left']['ratio']
                graph_right_old = self.previous_results['result']['odg']['raw']['right']['graph']
                graph_left_old = self.previous_results['result']['odg']['raw']['left']['graph']
                center_right_old = self.previous_results['result']['odg']['raw']['right']['center']
                center_left_old = self.previous_results['result']['odg']['raw']['left']['center']
            except Exception as err:
                ratio_right_old = None
                ratio_left_old = None
                graph_right_old = None
                graph_left_old = None
                center_right_old = None
                center_left_old = None
                print(err)

            odg_analyzer = OdgAnalyzer(size=(800, 600), ratio_right_current=ratio_right_current,
                               ratio_left_current=ratio_left_current,
                               center_right_current=center_right_current,
                               center_left_current=center_left_current,
                               graph_right_current=self.inspection.result["result"]["odg"]["raw"]["right"]["graph"],
                               graph_left_current=self.inspection.result["result"]["odg"]["raw"]["left"]["graph"],
                               ratio_right_old=ratio_right_old,
                               ratio_left_old=ratio_left_old,
                               graph_right_old=graph_right_old,
                               graph_left_old=graph_left_old,
                               center_right_old=center_right_old,
                               center_left_old=center_left_old)
            odg_results = odg_analyzer.get_results()
            draw_params = {
                "bg_color": (0, 0, 0),  # цвет фона
                "graph_color": (0, 0, 255),  # цвет текущего графика
                "old_color": (255, 255, 0),  # цвет предыдущего графика
                "opposite_color": (255, 0, 0),  # цвет графика противоположного глаза
                "norm_color": (0, 255, 0),  # цвет линий возрастной нормы
                "mask_color": (255, 255, 255),  # цвет линий возрастной нормы
                "axes_color": (0, 255, 255),  # цвет осей
                "grid_color": (0, 0, 0),  # цвет осей
                "text_color": (255, 255, 0),  # цвет текста
                "size": (1920, 1080),  # размер изображения
                "radius_percent": 45  # радиус координатной окружности в процентах от размера изображения
            }
            odg_norm = odg_analyzer.NORM_RIGHT
            odg_fact_right = odg_results['right_eye']['angles']
            azimuths_right = odg_results['right_eye']['azimuths']
            arcs_right = odg_results['right_eye']['arc_lengths']
            assims_right = odg_results['asymmetry']
            dinamics_right = odg_results['right_eye']['dynamics']

            odg_fact_left = odg_results['left_eye']['angles']
            azimuths_left = odg_results['left_eye']['azimuths']
            arcs_left = odg_results['right_eye']['arc_lengths']
            assims_left = odg_results['asymmetry']
            dinamics_left = odg_results['left_eye']['dynamics']

            img_odg_text = self.drawer.draw_report_text_odg((1920, 1080), odg_results, (255, 255, 255), (0, 0, 0))

            img_odg_graph_right = self.drawer.draw_result_graph_odg(
                                                                ImgProcessor.bgr_to_gray(ImgProcessor.clahe(_img_r)),
                                                                self.inspection.process.graph_right,
                                                                'right',
                                                                center_right_current,
                                                                ratio_right_current,
                                                                draw_params,
                                                                odg_norm,
                                                                odg_fact_right,
                                                                azimuths_right,
                                                                arcs_right,
                                                                assims_right,
                                                                dinamics_right)

            img_odg_graph_left = self.drawer.draw_result_graph_odg(ImgProcessor.bgr_to_gray(ImgProcessor.clahe(_img_l)),
                                                                self.inspection.process.graph_left,
                                                                'left',
                                                                center_left_current,
                                                                ratio_left_current,
                                                                draw_params,
                                                                odg_norm,
                                                                odg_fact_left,
                                                                azimuths_left,
                                                                arcs_left,
                                                                assims_left,
                                                                dinamics_left)

            _img_lst = [
                img_odg_text,
                img_odg_graph_right,
                img_odg_graph_left
            ]
            for _img in _img_lst:
                self.report_images.append(ImgProcessor.cv2_to_pil(_img))

            #self.frame_saver.img_save(img_odg_graph_right, self.inspection.uuid, self.subject.phone, 'right', 'odg', angle='graph')
            #self.frame_saver.img_save(img_odg_graph_left, self.inspection.uuid, self.subject.phone, 'left', 'odg', angle='graph')

            self.inspection.result["result"]["odg"].update({"analyzed": odg_results})
            self.inspection.result["result"]["odg"]["raw"]["right"].update({"center": list(center_right_current)})
            self.inspection.result["result"]["odg"]["raw"]["right"].update({"ratio": str(ratio_right_current)})
            self.inspection.result["result"]["odg"]["raw"]["left"].update({"center": list(center_left_current)})
            self.inspection.result["result"]["odg"]["raw"]["left"].update({"ratio": str(ratio_left_current)})
        except Exception as err:
            print(f'[ERROR]: ошибка обработки результатов одг: {err}')

    # извлечение медицинских признаков из результатов обследований
    def __extract_features(self):
        try:
            pupillometry_result = self.inspection.result["result"]["pupillometry"]["analyzed"]
            odg_result = self.inspection.result["result"]["odg"]["analyzed"]
            redness_result = self.inspection.result["result"]["redness"]["analyzed"]
            geometry_result = self.inspection.result["result"]["geometry"]["analyzed"]
            features = Features(pupillometry_result, odg_result, redness_result, geometry_result)
            self.inspection.result["result"].update({"conclusions": {"features": features.results}})
            info = {"name": self.subject.name, "age": str(self.inspection.result['subject']['age']), "phone": self.inspection.result['subject']['phone'], "date": self.inspection.result['date']}
            _img_final_report = self.drawer.draw_report_text_final((1920, 1080), info, features.results, (255, 255, 255), (0, 0, 0))
            self.report_images.insert(0, ImgProcessor.cv2_to_pil(_img_final_report)) # на первую страницу
        except Exception as err:
            print(f'[ERROR]: ошибка извлечения медицинских признаков из результатов обследований: {err}')

    # сохранение результатов в pdf файл
    def __save_report_pdf(self):
        try:
            self.converter = Converter(result_folder=self.current_folder)
            self.converter.images_to_pdf(self.report_images)
        except Exception as err:
            print(f'[ERROR]: ошибка сохранения результата в pdf: {err}')

    # сохранение результатов в json файл
    def __save_report_json(self):
        try:
            self.json_handler.save_json_to_file(self.inspection.result, os.path.join(self.current_folder, 'result.json'))
            #result_json = convert_np(self.inspection.result)
            #with open(os.path.join(self.current_folder, 'result.json'), 'w') as f:
                #json.dump(result_json, f)
        except Exception as err:
            print(f'[ERROR]: ошибка сохранения результата в json: {err}')

    # сохранение результатов в базу данных
    def __save_report_to_bd(self):
        try:
            if (self.config['config']['api']['bd']['enable'] == 'true'):
                json_data = self.json_handler.read_json_from_file(os.path.join(self.current_folder, 'result.json'))
                if (self.config['config']['api']['bd']['type'] == 'sqlite'):
                    self.json_handler.save_json_to_sqlite(json_data, "inspections", self.inspection.result['uuid'], self.inspection.result['subject']['id'], self.inspection.result['date'])
                    print('*** saved results to SQLITE ***')
                if (self.config['config']['api']['bd']['type'] == 'pgsql'):
                    inspection_id = json_data['uuid']
                    id_patient = int(json_data['subject']['id'])
                    date_inspection = json_data['date']
                    conclusion = json_data['result']['conclusions']['features']['conclusion']
                    self.api_pgsql.insert_inspection(inspection_id, id_patient, date_inspection, conclusion)

                    # Маппинг параметров пупиллометрии
                    pupillometry_params = {
                        9: 'D_initial',      # Начальный диаметр зрачка
                        10: 'A_contraction',  # Амплитуда сужения зрачка
                        11: 'D_final'        # Конечный диаметр зрачка
                    }

                    # Маппинг параметров ODG (объемы движения)
                    odg_params = {
                        12: 'вверх',              # Объем движения вверх
                        13: 'наружу-вверх',       # Объем движения вверх наружу
                        14: 'наружу',             # Объем движения наружу
                        15: 'наружу-вниз',        # Объем движения вниз наружу
                        16: 'вниз',               # Объем движения вниз
                        17: 'внутрь-вниз',        # Объем движения вниз внутрь
                        18: 'внутрь',             # Объем движения внутрь
                        19: 'внутрь-вверх'        # Объем движения вверх внутрь
                    }

                    # Маппинг глаза: 'right' -> 0, 'left' -> 1
                    eye_mapping = {'right': 0, 'left': 1}

                    inspection_details = []

                    # Извлечение данных пупиллометрии
                    pupillometry_analyzed = json_data.get('result', {}).get('pupillometry', {}).get('analyzed', {})
                    if pupillometry_analyzed:
                        for eye_name, eye_id in eye_mapping.items():
                            eye_data = pupillometry_analyzed.get(f'{eye_name}_eye', {})
                            if not eye_data:
                                # Попытка альтернативного пути (если данные в другом формате)
                                eye_data = pupillometry_analyzed.get(eye_name, {})

                            for param_id, param_key in pupillometry_params.items():
                                param_value = eye_data.get(param_key)
                                if param_value is not None:
                                    inspection_details.append({
                                        'eye': eye_id,
                                        'id_parameter': param_id,
                                        'value_parameter': str(param_value)
                                    })
                                    print(f'[DEBUG] Пупиллометрия: глаз={eye_id}, параметр={param_id}, значение={param_value}')

                    # Извлечение данных ODG
                    odg_analyzed = json_data.get('result', {}).get('odg', {}).get('analyzed', {})
                    if odg_analyzed:
                        for eye_name, eye_id in eye_mapping.items():
                            eye_data = odg_analyzed.get(f'{eye_name}_eye', {})
                            if not eye_data:
                                # Попытка альтернативного пути
                                eye_data = odg_analyzed.get(eye_name, {})

                            angles = eye_data.get('angles', {})
                            if not angles:
                                print(f'[WARNING] Не найдены углы для глаза {eye_name} в ODG данных')
                                continue

                            for param_id, direction_key in odg_params.items():
                                angle_value = angles.get(direction_key)
                                if angle_value is not None:
                                    inspection_details.append({
                                        'eye': eye_id,
                                        'id_parameter': param_id,
                                        'value_parameter': str(angle_value)
                                    })
                                    print(f'[DEBUG] ODG: глаз={eye_id}, параметр={param_id} ({direction_key}), значение={angle_value}')
                                else:
                                    print(f'[WARNING] Не найден параметр ODG: {direction_key} для глаза {eye_name}')

                    print(f'*** inspection_details = {inspection_details}')
                    # Сохранение деталей обследования в БД
                    if inspection_details:
                        # Открываем соединение один раз для всех операций
                        if not self.api_pgsql.connection or self.api_pgsql.connection.closed:
                            self.api_pgsql.make_connection()
                        
                        for detail in inspection_details:
                            self.api_pgsql.insert_inspection_details(
                                inspection_id,
                                detail['eye'],
                                detail['id_parameter'],
                                detail['value_parameter']
                            )
                        
                        # Закрываем соединение после всех операций
                        if self.api_pgsql.connection and not self.api_pgsql.connection.closed:
                            self.api_pgsql.connection.close()

                    print(f'*** saved results to PGSQL *** (добавлено {len(inspection_details)} деталей)')
        except Exception as err:
            print(f'[ERROR]: {err}')

    # отправка результатов на сетевой рессурс
    def __send_report_to_share(self):
        if (self.config['config']['api']['share']['enable'] == 'true'):
            try:
                file_path_local = os.path.join(self.current_folder, 'result.pdf')
                file_name_remote = f"{self.subject.id} {str(datetime.now().strftime('%d%m%Y'))}.pdf"
                self.share.send_linux_to_windows(file_path_local, file_name_remote)
            except Exception as err:
                print(f'[ERROR]: Ошибка отправки результатов в на сетевой рессурс: {err}')

    # отправка результатов в телеграм
    def __send_report_to_telegram(self):
        try:
            print('отправка результатов в телеграм')
            token: Final = os.getenv('TG_TOKEN')
            message = 'Обследование пройдено. За заключением обратитесь к доктору.'
            self.mess = f"Дата: {datetime.now().strftime('%d-%m-%Y')}\nВремя: {datetime.now().strftime('%H:%M:%S')}\n{message}"
            pdf_url = os.path.join(self.current_folder, 'result.pdf')
            video_fn = self.inspection.uuid + '_' + self.subject.phone + '_both_pupillometry_center.avi'
            video_url = os.path.join(self.current_folder, video_fn)
            url = f"https://api.telegram.org/bot{token}/sendMessage?chat_id={self.subject.chat_id}&text={self.mess}"
            ur = requests.get(url).json()
            pdf_file = {'document': open(pdf_url, 'rb')}
            avi_file = {'document': open(video_url, 'rb')}
            url = f"https://api.telegram.org/bot{token}/sendDocument?chat_id={self.subject.chat_id}"
            requests.post(url, files=pdf_file)
            requests.post(url, files=avi_file)
        except Exception as err:
            print(f'[ERROR]: Ошибка отправки результатов в телеграм: {err}')

    # отправкf результатов в базу данных
    def __send_report_to_bd(self):
        # self.api_pgsql.insert_result({'GUID': self.inspection.result['uuid'], 'DATE': self.inspection.result['date'], 'PATIENT_ID': self.inspection.result['subject']['id'], 'RESULT': json.dumps(self.inspection.result)})
        try:
            # print(self.inspection.result)
            # id, id_patient, id_doctor, date_inspection, conclusion, recommendations, id_profile
            # id, eye, id_parameter, value_parameter
            # data = {'inspection': [(uuid.UUID(self.inspection.result['uuid']), int(self.subject.id), 1, self.inspection.date, 'Норма', 'Профилактика', 2),],
            #        'details': [(uuid.UUID(self.inspection.result['uuid']), 0, 1, self.inspection.result['result']['geometry']['right']['fissure']['width']),
            #                    (uuid.UUID(self.inspection.result['uuid']), 1, 1, self.inspection.result['result']['geometry']['left']['fissure']['width'])]}
            # self.api_mssql.insert_result(data)
            data = {
                "uuid": "7ad17de65ce24616bb96e53319a0e250",
                "date": "30-05-2025 17:37:47",
                "doctor": "1",
                "subject": {
                    "id": "123",
                    "phone": "123",
                    "age": "35"
                },
                "result": {
                    "redness": {
                        "right": "2.0",
                        "left": "2.1"
                    },
                    "geometry": {
                        "right": {
                            "width": "9.6",
                            "lenght": "19.8",
                            "area": "183.2",
                            "angle": "4.0"
                        },
                        "left": {
                            "width": "9.5",
                            "lenght": "19.9",
                            "area": "184.1",
                            "angle": "4.2"
                        }
                    },
                    "pupillometry": {
                        "right": {
                            "d_begin": "6.8",
                            "d_min": "3.1",
                            "d_end": "7.1"
                        },
                        "left": {
                            "d_begin": "6.8",
                            "d_min": "3.1",
                            "d_end": "7.1"
                        }
                    },
                    "odg": {
                        "right": {
                            "up": "23.1",
                            "up_outer": "21.2",
                            "outer": "35.4",
                            "down_outer": "26.1",
                            "down": "22.5",
                            "down_inner": "24.6",
                            "inner": "33.9",
                            "up_inner": "31.7"
                        },
                        "left": {
                            "up": "23.1",
                            "up_outer": "21.2",
                            "outer": "35.4",
                            "down_outer": "26.1",
                            "down": "22.5",
                            "down_inner": "24.6",
                            "inner": "33.9",
                            "up_inner": "31.7"
                        }
                    },
                    "nystagmus": {
                        "right": {
                            "type": "horizontal",
                            "value": "2.1"
                        },
                        "left": {
                            "type": "horizontal",
                            "value": "2.1"
                        }
                    },
                    "blinks": "15"
                },
                "conclusion": "Имеются ограничения ОДГ",
                "recommendations": "Обратитесь к эндокринологу для более детальной диагностики"
            }
            # data_json = json.dumps(data)
            # data_load = {'json_load': data_json}
            # r = requests.post("192.168.20.230", data=data_load)
            # r = requests.post("192.168.20.230", json=data)
            #self.voiceover.start('результаты отправлены.mp3')
            pass
        except Exception as err:
            print("[ERROR]: Ошибка отправки результатов в MSSQL: " + str(err))





    # сохранение параметров камеры
    def save_camera_params(self, params):
        #print(self.config)
        try:
            self.config['config']['cam']['params']['current'].update(params)
            with open(os.path.join(self.BASE_FOLDER, 'config.json'), "w") as write_config:
                json.dump(self.config, write_config, ensure_ascii=False, indent=4)
            return True
        except Exception as err:
            print("[ERROR]: Ошибка записи параметров камеры в файл конфигурации: " + str(err))
            return False

    # загрузка параметров камеры из файла
    def load_camera_params(self):
        return  self.config['config']['cam']['params']['default']

    #
    def get_result(self):
        return self.inspection.result

    # заполнение списка обследований из папки
    def accounting_click(self):
        pass

    #
    def get_current_folder(self):
        return self.current_folder


    # ==================================================================================================================
    # СНИМКИ ===========================================================================================================
    # ==================================================================================================================

    # снимок по резкости
    def make_snapshot(self, num_shots):
        thread_snapshot = Thread(target=self.__thread_snapshot, args=(num_shots,))
        thread_snapshot.daemon = True
        thread_snapshot.start()

    # поток снимка по резкости
    def __thread_snapshot(self, num_shots):
        if self.device.mode == 'setting':
            self.frame_temp = self.__capture_high_quality(num_shots)
        else:
            self.frame_right_temp, self.frame_left_temp = self.__capture_high_quality(num_shots)

        if not self.device.mode in ['setting', 'waiting', 'launch']:
            self.__update_mini_panel()
        self.__saving_photo()

    # получение самого лучшего по резкости кадра из серии снимков
    #@time_counter
    def __capture_high_quality(self, num_shots):
        # Выбор лучшего снимка по резкости
        def select_sharpest(images):
            sharpness = []
            for i, img in enumerate(images):
                gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
                sharpness_value = cv2.Laplacian(gray, cv2.CV_64F).var()
                sharpness.append(sharpness_value)
                #print(f"   Изображение {i + 1}: резкость = {sharpness_value:.2f}")
            best_index = np.argmax(sharpness)
            return images[best_index]

        if self.device.mode == 'setting':
            _images = []
            _frame = self.frame_getter.frame.copy()
            if self.device.cam.camera_type == "dual":
                try:
                    if self.ui.setting_cam_win.camera_index == 0:
                        _frame = self.frame_getter.frame_right.copy()
                    if self.ui.setting_cam_win.camera_index == 2:
                        _frame = self.frame_getter.frame_left.copy()
                except Exception as err:
                    pass

            for i in range(num_shots):
                _images.append(_frame)
                time.sleep(0.05)  # Интервал между снимками
            return select_sharpest(_images)
        else:
            right_images = []
            left_images = []
            for i in range(num_shots):
                right_images.append(self.frame_getter.frame_right.copy())
                left_images.append(self.frame_getter.frame_left.copy())
                time.sleep(0.05)  # Интервал между снимками
            return select_sharpest(right_images), select_sharpest(left_images)

    # снимок по сумме фокусов
    def make_summshot(self, num_shots):
        thread_summshot = Thread(target=self.__thread_summshot, args=(num_shots,))
        thread_summshot.daemon = True
        thread_summshot.start()

    # поток снимка по сумме фокусов
    def __thread_summshot(self, num_shots):
        if self.device.mode == 'setting':
            self.frame_temp = self.__capture_summ_focus(num_shots)
        else:
            self.frame_right_temp, self.frame_left_temp = self.__capture_summ_focus(num_shots)

        if not self.device.mode in ['setting', 'waiting', 'launch']:
            self.__update_mini_panel()
        self.__saving_photo()

    # получение кадра из суммы снимков с разным фокусом
    def __capture_summ_focus(self, num_shots):
        """
        Выполняет серию снимков с плавным изменением фокуса от 0 до 1023.
        
        Аргументы:
            num_shots: Количество снимков для выполнения
        
        Возвращает:
            Для режима 'setting': объединенное изображение
            Для других режимов: кортеж (объединенное правое изображение, объединенное левое изображение)
        """
        # Диапазон фокуса
        FOCUS_MIN = 0
        FOCUS_MAX = 1023
        
        # Вычисляем шаг изменения фокуса
        if num_shots <= 1:
            focus_values = [FOCUS_MAX // 2]  # Среднее значение при одном снимке
        else:
            focus_step = (FOCUS_MAX - FOCUS_MIN) / (num_shots - 1)
            focus_values = [int(FOCUS_MIN + i * focus_step) for i in range(num_shots)]
        
        # Время ожидания после установки фокуса (для стабилизации камеры)
        FOCUS_STABILIZATION_TIME = 0.4  # секунды
        
        if self.device.mode == 'setting':
            # Режим настройки - одна камера
            try:
                cam_index = self.__resolve_camera_index('settings')
            except Exception:
                # Если не удалось определить индекс через 'settings', пробуем 'current' или 'default'
                try:
                    cam_index = self.__resolve_camera_index('current')
                except Exception:
                    cam_index = self.__resolve_camera_index('default')
            
            _images = []
            for i, focus_value in enumerate(focus_values):
                # Устанавливаем фокус
                self.device.cam.set_camera_focus(cam_index, focus_value)
                # Ждем стабилизации фокуса
                time.sleep(FOCUS_STABILIZATION_TIME)
                # Делаем снимок
                _images.append(self.frame_getter.frame.copy())
                # Небольшая пауза между снимками (кроме последнего)
                if i < num_shots - 1:
                    time.sleep(0.1)
            
            return ImgProcessor.focus_stack_aligned(_images)
        else:
            # Режим с двумя камерами (left и right)
            try:
                cam_index_left = self.__resolve_camera_index('left')
                cam_index_right = self.__resolve_camera_index('right')
            except Exception:
                # Если не удалось определить через 'left'/'right', используем индексы из конфигурации
                cam_index_left = int(self.config['config']['cam']['params'].get('left', {}).get('index', 0))
                cam_index_right = int(self.config['config']['cam']['params'].get('right', {}).get('index', 1))
            
            right_images = []
            left_images = []
            for i, focus_value in enumerate(focus_values):
                # Устанавливаем фокус для обеих камер одновременно
                self.device.cam.set_camera_focus(cam_index_left, focus_value)
                self.device.cam.set_camera_focus(cam_index_right, focus_value)
                # Ждем стабилизации фокуса
                time.sleep(FOCUS_STABILIZATION_TIME)
                # Делаем снимки с обеих камер
                right_images.append(self.frame_getter.frame_right.copy())
                left_images.append(self.frame_getter.frame_left.copy())
                # Небольшая пауза между снимками (кроме последнего)
                if i < num_shots - 1:
                    time.sleep(0.1)
            
            return ImgProcessor.focus_stack_aligned(right_images), ImgProcessor.focus_stack_aligned(left_images)

    # сохранение снимков
    def __saving_photo(self):
        if self.device.mode == 'setting':
            def _saving():
                self.frame_saver.img_save(self.frame_temp, '', 'setting', 'full', 'setting', angle='')
            thread_saving = Thread(target=_saving)
            thread_saving.daemon = True
            thread_saving.start()
        elif self.device.mode == 'dataset':
            def _saving_right():
                # Генерируем имя файла по паттерну
                filename = self.dataset.generate_dataset_filename('right', self.frame_saver.ext_img)
                self.frame_saver.img_save(self.frame_right_temp, '', 'dataset', 'right', 'dataset', angle='', filename=filename)
                # Обновляем информацию о датасете после сохранения
                self.master.after(100, lambda: self.ui.commands.get('__update_dataset_info', lambda: None)())

            def _saving_left():
                # Генерируем имя файла по паттерну
                filename = self.dataset.generate_dataset_filename('left', self.frame_saver.ext_img)
                self.frame_saver.img_save(self.frame_left_temp, '', 'dataset', 'left', 'dataset', angle='', filename=filename)
                # Обновляем информацию о датасете после сохранения
                self.master.after(100, lambda: self.ui.commands.get('__update_dataset_info', lambda: None)())

            thread_saving_right = Thread(target=_saving_right)
            thread_saving_right.daemon = True
            thread_saving_right.start()

            thread_saving_left = Thread(target=_saving_left)
            thread_saving_left.daemon = True
            thread_saving_left.start()
        else:
            def _saving_right():
                self.frame_saver.img_save(self.frame_right_temp, self.inspection.uuid, self.subject.phone, 'right', self.inspection.method, angle=self.inspection.process.angle)

            def _saving_left():
                self.frame_saver.img_save(self.frame_left_temp, self.inspection.uuid, self.subject.phone, 'left', self.inspection.method, angle=self.inspection.process.angle)

            thread_saving_right = Thread(target=_saving_right)
            thread_saving_right.daemon = True
            thread_saving_right.start()

            thread_saving_left = Thread(target=_saving_left)
            thread_saving_left.daemon = True
            thread_saving_left.start()




    # сброс
    def reset(self):
        self.source = 'fon'
        self.flag_play = False
        self.flag_stop = False
        self.flag_photo = False
        self.flag_save = False
        self.flag_rec = False
        self.flag_detect = False
        self.flag_swap = False
        self.flag_clahe = False
        self.flag_gray = False




    # получение данных для ОКНА СИМПТОМОВ
    def report_symptoms_click(self, type=2):
        phone = self.subject.phone
        id_patient = self.bd_bot.select_patient_by_phone(phone)
        _select = self.bd_bot.get_answer(id_patient[0], type)
        answers = _select[4]
        date_answers = _select[2]
        self.eop = Eop()
        form_exo = self.eop.get_type_exo(answers)
        return {'date_answers': date_answers, 'answers': answers, 'form_exo': form_exo}

    #
    def symptom_check_click(self, t):
        return self.eop.set_symptoms_card(t)

    #
    def add_check_click(self, t):
        return self.eop.set_add_card(t)



    # завершение программы
    def on_exit(self):
        self.device.led.l_close()
        quit()
