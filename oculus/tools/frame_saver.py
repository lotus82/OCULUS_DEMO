import cv2
from datetime import datetime
import os
import logging
import time
import numpy as np
from threading import Thread, Event
from tools.counter import Counter
from tools import frame_processor
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'api'))
from api.crypto_manager import CryptoManager

class FrameSaver():

    # инициализация
    def __init__(self, ext_img, ext_video):
        self.path = None
        self.event_stop = Event()
        self.event_pause = Event()  # Событие для паузы записи
        self.ext_img = ext_img
        self.ext_video = ext_video
        self.counter = Counter()
        
        # Инициализируем менеджер шифрования для биометрических данных
        self.crypto_manager = CryptoManager()

    # получение текущей даты в ввиде строки
    def __get_date_str(self):
        current_datetime = datetime.now()
        return current_datetime.strftime('%d-%m-%Y_%H-%M-%S')

    # получение имени сохраняемого файла снимка
    def __create_filename_img(self, guid, phone, eye, method, angle):
        if method == 'setting':
            date = self.__get_date_str()
            f_name = f'{date}_{phone}_{eye}.{self.ext_img}'
        else:
            f_name = f'{guid}_{phone}_{eye}_{method}_{angle}.{self.ext_img}'
        return f_name

    # получение имени сохраняемого видео файла
    def __create_filename_video(self, guid, phone, eye, method, angle):
        f_name = f'{guid}_{phone}_{eye}_{method}_{angle}.{self.ext_video}'
        return f_name

    # проверка существования директории
    @staticmethod
    def check_folder(path):
        try:
            if not os.path.exists(path):
                os.makedirs(path)
            return True
        except Exception as err:
            print(f'[ERROR]: Ошибка проверки директории, {str(path)}: {str(err)}')
            return False

    # сохранение зашифрованного фото
    def img_save(self, img, guid, phone, eye, method, angle='center', filename=None):
        """
        Сохранение изображения
        
        Args:
            img: изображение для сохранения
            guid: GUID (не используется для dataset)
            phone: телефон (не используется для dataset)
            eye: глаз ('left' или 'right')
            method: метод ('dataset', 'setting', и т.д.)
            angle: угол (не используется для dataset)
            filename: опциональное имя файла (если None, генерируется автоматически)
        """
        if not FrameSaver.check_folder(self.path):
            return None

        # Если передано имя файла, используем его (для dataset mode)
        if filename:
            fn = filename
        else:
            fn = self.__create_filename_img(guid, phone, eye, method, angle) # создаем имя файла изображения
        
        try:
            #if ((method == 'odg' and not angle == 'center') or method == 'pupillometry'):
            if method == 'pupillometry':
                processed_img = frame_processor.bgr_to_gray(frame_processor.clahe(img))
            else:
                processed_img = img
            
            # Сохраняем оригинальное изображение
            if method == 'dataset':
                img_path = os.path.join(self.path, 'images', fn)
            else:
                img_path = os.path.join(self.path, fn)
            if self.ext_img in ['png', 'PNG']:
                cv2.imwrite(img_path, processed_img, [cv2.IMWRITE_PNG_COMPRESSION, 0])
            elif self.ext_img in ['jpg', 'JPG']:
                cv2.imwrite(img_path, processed_img, [cv2.IMWRITE_JPEG_QUALITY, 100])
            else:
                cv2.imwrite(img_path, processed_img)

            if not method in ['setting', 'dataset']:
                # Шифруем изображение как биометрические данные
                encrypted_img_path = self.crypto_manager.encrypt_file(
                    file_path=img_path,
                    context="biometric"
                )

                # Удаляем оригинальное изображение
                try:
                    pass
                    #os.remove(img_path)
                except:
                    pass
            
            #print('*****-encrypted-saved-*****')
            return True
        except Exception as err:
            print(f'[ERROR]: Ошибка при сохраннии зашифрованного фото: {os.path.join(self.path, guid if guid else "", fn)}: {str(err)}')
            return False

    # запуск
    def start(self, vs, guid, phone, eye, method, angle='center', filename=None):
        """
        Запуск записи видео
        
        Args:
            vs: источник видео
            guid: GUID (не используется для dataset)
            phone: телефон (не используется для dataset)
            eye: глаз ('left', 'right' или 'both')
            method: метод ('dataset', и т.д.)
            angle: угол (не используется для dataset)
            filename: опциональное имя файла (если None, генерируется автоматически)
        """
        self.event_stop.clear()
        self.event_pause.clear()  # Сбрасываем паузу при старте новой записи
        s = Thread(target=self.__video_rec, args=(vs, guid, phone, eye, method, angle, filename))
        s.daemon = True
        s.start()
        return self

    # зашифрованная видеозапись
    def __video_rec(self, vs, guid, phone, eye, method, angle, filename=None):
        try:
            print('__video_rec')
            if not FrameSaver.check_folder(self.path):
                return None
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            #fourcc = cv2.VideoWriter_fourcc(*'XVID')
            width = vs.vs.params['width'] * 2
            height = vs.vs.params['height']
            fps = int(vs.vs.params['fps'] / 2.0)

            # Если передано имя файла, используем его (для dataset mode)
            if filename:
                video_filename = filename
            else:
                video_filename = self.__create_filename_video(guid, phone, eye, method, angle)
            
            # Для dataset mode сохраняем в папку videos
            if method == 'dataset':
                # Создаем папку videos, если её нет
                videos_folder = os.path.join(self.path, 'videos')
                FrameSaver.check_folder(videos_folder)
                video_path = os.path.join(videos_folder, video_filename)
            else:
                video_path = os.path.join(self.path, video_filename)
            video_writer = cv2.VideoWriter(video_path, fourcc, fps, (width, height))
            self.counter.start()
            while not self.event_stop.is_set():
                # Если запись на паузе, ждем возобновления
                if self.event_pause.is_set():
                    time.sleep(0.1)  # Небольшая задержка, чтобы не нагружать CPU
                    continue
                
                self.counter.increment()
                if method == 'pupillometry':
                    video_writer.write(frame_processor.bgr_to_gray(frame_processor.clahe(vs.frame)))
                else:
                    video_writer.write(vs.frame)
                time.sleep(0.01)
            video_writer.release()
            
            # Шифруем видео как биометрические данные
            #encrypted_video_path = self.crypto_manager.encrypt_file(
            #    file_path=video_path,
            #    context="biometric"
            #)
            
            # Удаляем оригинальное видео
            try:
                pass
                #os.remove(video_path)
            except:
                pass
            
            return True
        except Exception as err:
            print(f'[ERROR]: Ошибка зашифрованной видеозаписи: {str(err)}')
            return False

    # останов
    def stop(self):
        self.event_stop.set()
        self.event_pause.clear()  # Сбрасываем паузу при остановке

    # пауза
    def pause(self):
        """Поставить запись на паузу"""
        self.event_pause.set()

    # возобновление
    def resume(self):
        """Возобновить запись"""
        self.event_pause.clear()