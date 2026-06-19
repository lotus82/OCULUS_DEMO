import cv2
import numpy as np
import os
from tools.detectors.models.detector_gaze import Gaze
#from tensorflow.keras.models import load_model, Model

class DetectorGaze:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return DetectorGaze.instance

    # инициализация
    def __init__(self, base_folder):
        self.model = self.__get_model(base_folder)
        self.input_width = 180
        self.input_height = 108

    # Создаем модель сегментации
    def __get_model(self, base_folder):
        try:
            os.environ["CUDA_VISIBLE_DEVICES"] = "-1"  # отключаем использование графического ядра
            print("Создаем модель сегментации...")
            model = Gaze()
            print("Загружаем веса модели...")
            model.net.load_weights(os.path.join(base_folder, 'tools', 'detectors', 'models', 'detector_gaze.h5'))  # Загружаем веса нейронной сети
            return model
        except Exception as err:
            print("Ошибка создания модели сегментации: " + str(err))
            return False

    # обработка кадра (извлечение ключевых точек)
    def processing(self, img):
        _img = self.__img_preprocessing(img)
        tmp_img = self.model.net.predict(_img / 255 * 2 - 1, verbose=0)
        landmarks = self.model._calculate_landmarks(tmp_img)
        return landmarks

    # подготовка фото для нейронной сети
    def __img_preprocessing(self, img):
        _img = img.copy()
        _img = cv2.cvtColor(_img, cv2.COLOR_RGB2GRAY)
        _img = cv2.equalizeHist(_img)
        _img = cv2.resize(_img, (self.input_width, self.input_height))[np.newaxis, ..., np.newaxis]
        return _img


