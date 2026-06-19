from threading import Thread, Event
import cv2
import time
import numpy as np
from tools.counter import Counter

class FrameReader():

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return FrameReader.instance

    # инициализация
    def __init__(self):
        self.status = 'empty'
        self.__cap = None
        self.fps = None
        self.width = None
        self.height = None
        self.file_path = None
        self.__fon = None
        self.event_stop = Event()
        self.event_pause = Event()
        self.counter = Counter()
        self.frame = None
        self.frame_right = None
        self.frame_left = None
        self.frame_count = None
        self.frame_num = 0

    # представление объекта VideoSource
    def __repr__(self):
        return f'FrameReader(file_path={self.file_path}, fps={self.fps}, width={self.width}, height={self.height}, duration={self.duration}, frame_count={self.frame_count}, status={self.status})'

    # получение красной фоновой картинки
    def __get_fon(self):
        if self.type_source == 'both':
            _fon = np.zeros((self.height, self.width//2, 3), np.uint8)
            _fon[:, :] = (0, 0, 255)
        else:
            _fon = np.zeros((self.height, self.width, 3), np.uint8)
            _fon[:, :] = (0, 0, 255)
        return _fon

    # проверка параметров видеофайла
    def __check_file(self):
        return True

    # конфигурирование
    def configure(self, filepath):
        self.reset()
        self.file_path = filepath  # имя видеофайла
        self.__cap = self.__get_cap()
        self.fps = int(self.__cap.get(cv2.CAP_PROP_FPS))  # Частота кадров
        self.width = int(self.__cap.get(cv2.CAP_PROP_FRAME_WIDTH))  # Ширина кадров в видеопотоке /3840
        self.height = int(self.__cap.get(cv2.CAP_PROP_FRAME_HEIGHT))  # Высота кадров в видеопотоке /1080
        self.frame_count = int(self.__cap.get(cv2.CAP_PROP_FRAME_COUNT))
        _duration = self.frame_count / self.fps
        _h = int(_duration / 3600)
        _m = int(_duration / 60)
        _s = int(_duration % 60)
        self.duration = f"{_h:02d}:{_m:02d}:{_s:02d}"
        _ , self.frame = self.__cap.read()
        self.type_source = self.__check_source()
        self.__fon = self.__get_fon()
        if self.type_source == 'both':
            self.frame_right = self.frame[:, :self.width//2]
            self.frame_left = self.frame[:, self.width//2:]
        if self.type_source == 'right':
            self.frame_left = self.__fon.copy()
            self.frame_right = self.frame
        if self.type_source == 'left':
            self.frame_right = self.__fon.copy()
            self.frame_left = self.frame
        self.frame_num = 0
        self.status = 'ready'

    # создание источника файлового видеопотока
    def __get_cap(self):
        try:
            vs = cv2.VideoCapture(self.file_path)
            if not vs.isOpened():
                print(f'[ERROR]: Невозможно воспроизвести файл {self.file_path}')
                self.status = 'busy'
                return None
            self.status = 'ready'
            return vs
        except Exception as err:
            print('[ERROR]: Ошибка создания источника файлового видеопотока: ' + str(err))
            return None

    # закрытие источника видеопотока
    def __cap_release(self):
        try:
            if self.__cap is not None:
                self.__cap.release()
            return True
        except Exception as err:
            print('[ERROR]: Ошибка закрытия источника файлового видеопотока: ' + str(err))
            return False

    # запуск
    def start(self):
        if not self.status == 'empty':
            if self.__cap is not None:
                self.event_stop.clear()
                self.event_pause.clear()
                #r = Thread(target=self.__read_frames, args=())
                #r.daemon = True
                #r.start()
                self.status = 'play'
                self.frame_num = 0
                return self

    # проверка типа источника данных
    def __check_source(self):
        type_source = 'right'
        if self.width / self.height > 2.0:
            type_source = 'both'
        else:
            if 'right' in self.file_path.lower():
                type_source = 'right'
            elif 'left' in self.file_path.lower():
                type_source = 'left'
            else:
                type_source = 'right'
        return type_source

    # чтение кадров
    def __read_frames(self):
        try:
            self.counter.start()
            _count_err = 0
            self.frame_num = 0
            while self.__cap.isOpened():
                if self.event_stop.is_set():
                    return None
                if not self.event_pause.is_set():
                    self.counter.increment()
                    ret, frame = self.__cap.read()
                    if ret:
                        self.frame_num += 1
                        self.frame = frame
                        if self.type_source == 'both':
                            self.frame_right = self.frame[:, :self.width//2]
                            self.frame_left = self.frame[:, self.width//2:]
                        if self.type_source == 'right':
                            self.frame_left = self.__fon.copy()
                            self.frame_right = self.frame
                        if self.type_source == 'left':
                            self.frame_right = self.__fon.copy()
                            self.frame_left = self.frame
                    else:
                        if True: #_count_err > 30:
                            self.configure(self.file_path)
                            return None
                        #_count_err += 1
                time.sleep(0.02)
                #time.sleep(1 / self.fps)
            self.status = 'ready'
            self.__cap_release()
            print(self.status)
        except Exception as err:
            print('[ERROR]: Ошибка чтения кадра: ' + str(err))

    # чтение кадра
    def read_frame(self):
        try:
            if self.status == 'play':
                if self.__cap.isOpened():
                    if self.event_stop.is_set():
                        self.configure(self.file_path)
                        return None
                    if not self.event_pause.is_set():
                        ret, frame = self.__cap.read()
                        if ret:
                            self.frame_num += 1
                            self.frame = frame
                            if self.type_source == 'both':
                                self.frame_right = self.frame[:, :self.width // 2]
                                self.frame_left = self.frame[:, self.width // 2:]
                            if self.type_source == 'right':
                                self.frame_left = self.__fon.copy()
                                self.frame_right = self.frame
                            if self.type_source == 'left':
                                self.frame_right = self.__fon.copy()
                                self.frame_left = self.frame
                        else:
                            self.configure(self.file_path)
                else:
                    self.configure(self.file_path)
                    print(self.status)
        except Exception as err:
            print('[ERROR]: Ошибка чтения кадра: ' + str(err))

    # пауза
    def pause(self):
        if not self.status == 'empty':
            self.event_pause.set()
            self.status = 'pause'

    # воспроизведение после паузы
    def play(self):
        if not self.status == 'empty':
            self.event_pause.clear()
            self.status = 'play'

    # останов
    def stop(self):
        if not self.status == 'empty':
            self.event_stop.set()
            self.configure(self.file_path)

    # освобождение источника кадров
    def reset(self):
        self.status = 'empty'
        self.__cap_release()