import os
import cv2
from ultralytics import YOLO
import os

class KeypointerYolo:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return KeypointerYolo.instance

    # инициализация
    def __init__(self, base_folder):
        self.model = self.__get_model_pt(base_folder)

    # загрузка модели в формате pt
    def __get_model_pt(self, base_folder):
        try:
            model_path = os.path.join(base_folder, 'tools', 'keypointers', 'models', 'keypointer_yolo8n.pt')
            #model_path = os.path.join(base_folder, 'tools', 'keypointer_yolo8n.pt')
            model = YOLO(model_path)
            return model
        except Exception as err:
            print('[ERROR]: Ошибка создания модели ключевых точек: ' + str(err))
            return False

    # обработка кадра (извлечение ограничивающей рамки)
    def processing(self, img):
        _img = self.__img_preprocessing(img)
        kpts = []
        try:
            result = self.model(img)[0]
            landmarks = result.keypoints.xy[0]

            for point in landmarks:
                kpts.append(list(map(int, point)))
        except Exception as err:
            print('ERR=', err)
        return kpts

    # подготовка фото для нейронной сети
    def __img_preprocessing(self, img):
        _img = img.copy()
        return _img

'''
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
img = cv2.imread('6.jpg')
m = KeypointerYolo(BASE_FOLDER)
kpts = m.processing(img)
print(kpts)
for point in kpts:
    cv2.circle(img, point, 4, (255,255,0), 4)
cv2.line(img, kpts[0], kpts[1], (0,0,255), 3)
cv2.line(img, kpts[2], kpts[3], (0,255,255), 3)
cv2.line(img, kpts[4], kpts[5], (0,255,255), 3)
cv2.line(img, kpts[2], kpts[4], (0,255,255), 3)
cv2.line(img, kpts[3], kpts[5], (0,255,255), 3)
cv2.imshow('res', img)
cv2.waitKey()
'''