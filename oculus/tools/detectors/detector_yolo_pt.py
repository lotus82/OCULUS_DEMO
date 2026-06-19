import os
from ultralytics import YOLO

class DetectorYolo:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return DetectorYolo.instance

    # инициализация
    def __init__(self, base_folder):
        self.model = self.__get_model_pt(base_folder)

    # загрузка модели в формате pt
    def __get_model_pt(self, base_folder):
        try:
            model_path = os.path.join(base_folder, 'tools', 'detectors', 'models', 'detector_yolo8s.pt')
            model = YOLO(model_path)
            return model
        except Exception as err:
            print('[ERROR]: Ошибка создания модели детекции: ' + str(err))
            return False

    # обработка кадра (извлечение ограничивающей рамки)
    def processing(self, img):
        _img = self.__img_preprocessing(img)
        try:
            landmarks = self.model.predict(img, conf=0.25, iou=0.4)
        except Exception as err:
            print('ERR=', err)
        return landmarks

    # подготовка фото для нейронной сети
    def __img_preprocessing(self, img):
        _img = img.copy()
        return _img
