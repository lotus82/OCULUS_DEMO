import os
import cv2
import numpy as np
from rknnlite.api import RKNNLite

class SegmentatorYolo:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return SegmentatorYolo.instance

    # инициализация
    def __init__(self, base_folder):
        self.model = self.__get_model(base_folder)
        self.input_width = self.input_height = 640

    # загрузка модели в формате rknn
    def __get_model(self, base_folder):
        try:
            model_path = os.path.join(base_folder, 'tools', 'segmentators', 'models', 'segmentator_yolo8s.rknn')
            model = RKNNLite()
            model.load_rknn(model_path)
            ret = model.init_runtime()
            if ret != 0:
                print('[ERROR]: Ошибка в среде выполнения инициализации')
                exit(ret)
            return model
        except Exception as err:
            print('[ERROR]: Ошибка создания модели сегментации: ' + str(err))
            return False

    # обработка кадра (извлечение ограничивающей рамки)
    def processing(self, img):
        _img = self.__img_preprocessing(img)
        try:
            result = self.model.inference(inputs=[_img])
        except Exception as err:
            print('ERR=', err)
        return result

    # подготовка фото для нейронной сети
    def __img_preprocessing(self, img):
        new_shape = [self.input_height, self.input_width]
        pad_color = (0, 0, 0)
        _img = img.copy()
        shape = _img.shape[:2]  # current shape [height, width]
        if isinstance(new_shape, int):
            new_shape = (new_shape, new_shape)
        # Scale ratio
        r = min(new_shape[0] / shape[0], new_shape[1] / shape[1])
        # Compute padding
        ratio = r  # width, height ratios
        new_unpad = int(round(shape[1] * r)), int(round(shape[0] * r))
        dw, dh = new_shape[1] - new_unpad[0], new_shape[0] - new_unpad[1]  # wh padding
        dw /= 2  # divide padding into 2 sides
        dh /= 2
        if shape[::-1] != new_unpad:  # resize
            _img = cv2.resize(_img, new_unpad, interpolation=cv2.INTER_LINEAR)
        top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
        left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
        _img = cv2.copyMakeBorder(_img, top, bottom, left, right, cv2.BORDER_CONSTANT, value=pad_color)  # add border
        #_img = cv2.resize(_img, (self.input_width, self.input_height), interpolation=cv2.INTER_AREA)
        #_img = cv2.cvtColor(_img, cv2.COLOR_BGR2RGB)
        #_img = frame_processor.bgr_to_gray(_img)
        _img = np.expand_dims(_img, 0)
        return _img
