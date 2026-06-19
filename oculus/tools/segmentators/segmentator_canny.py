"""
Сегментатор на основе Canny для извлечения контуров и ключевых точек на изображениях глаза.
Используется предварительная обработка (GRAY + median blur) и модель `Canny` из `tools.segmentators.models`.
"""
import cv2
import numpy as np
import os
from tools.segmentators.models.segmentator_canny import Canny
# TODO: добавить проверку на безопасность функций
class SegmentatorCanny:
    """
    Сегментатор а-ля Singleton, инкапсулирующий пайплайн предобработки и вызов модели Canny.

    Атрибуты:
        model: Инициализированная модель детектора контуров.
        MEDIAN_BLUR_K_SIZE: Размер ядра медианного блюра для подавления шума.
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return SegmentatorCanny.instance

    # инициализация
    def __init__(self):
        self.model = self.__get_model()
        self.MEDIAN_BLUR_K_SIZE = 9

    # создаем модель сегментации
    def __get_model(self):
        """
        Создает и возвращает экземпляр модели Canny, либо False при ошибке.
        """
        try:
            model = Canny()
            return model
        except Exception as err:
            print("Ошибка создания модели сегментации Canny: " + str(err))
            return False

    # обработка кадра (извлечение ключевых точек)
    def processing(self, img):
        """
        Выполняет предобработку и запускает предсказание модели.

        Аргументы:
            img (np.ndarray): Входной кадр BGR.

        Возвращает:
            Любая структура с ключевыми точками/контуром в зависимости от реализации модели.
        """
        _img = self.__img_preprocessing(img)
        landmarks = self.model.predict(_img)
        return landmarks

    # подготовка фото для нейронной сети
    def __img_preprocessing(self, img):
        """
        Переводит во внешний GRAY и сглаживает медианным фильтром для устойчивых границ.
        """
        _img = img.copy()
        #_img = self.__clahe(_img)
        try:
            _img = cv2.cvtColor(_img, cv2.COLOR_BGR2GRAY)
            _img = cv2.medianBlur(_img, self.MEDIAN_BLUR_K_SIZE)
        except:
            pass
        finally:
            return _img

    # подготовка фото для нейронной сети
    def __img_preprocessing_(self, img):
        """
        Альтернативный путь предобработки: CLAHE → GRAY3 → HSV → GaussianBlur.
        """
        _img = img.copy()
        _img = self.__clahe(_img)
        img_g = cv2.cvtColor(_img, cv2.COLOR_BGR2GRAY)
        _img = cv2.merge((img_g, img_g, img_g))
        # Переводим кадр в пространство HSV
        _img = cv2.cvtColor(_img, cv2.COLOR_BGR2HSV)
        # Размываем полученый кадр для подавления мелкого шума
        _img = cv2.GaussianBlur(_img, (9, 9), 2)
        return _img

    # локальное выравнивание гистограммы
    def __clahe(self, img):
        """
        Применяет CLAHE для усиления локального контраста (канал L в LAB).
        """
        try:
            img_lab_clahe = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            lab_split_clahe = list(cv2.split(img_lab_clahe))
            clahe = cv2.createCLAHE(clipLimit=1.0, tileGridSize=(8, 8))
            lab_split_clahe[0] = clahe.apply(lab_split_clahe[0])
            img_lab_clahe = cv2.merge(lab_split_clahe)
            img_bgr_clahe = cv2.cvtColor(img_lab_clahe, cv2.COLOR_LAB2BGR)
            return img_bgr_clahe
        except Exception as err:
            print("[ERROR]: Ошибка обработки кадра CLAHE. ", str(err))
