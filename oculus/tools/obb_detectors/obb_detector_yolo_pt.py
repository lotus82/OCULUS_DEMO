import os
import cv2
from ultralytics import YOLO
import os

class ObbDetectorYolo:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return ObbDetectorYolo.instance

    # инициализация
    def __init__(self, base_folder):
        self.model = self.__get_model_pt(base_folder)

    # загрузка модели в формате pt
    def __get_model_pt(self, base_folder):
        try:
            model_path = os.path.join(base_folder, 'tools', 'obb_detectors', 'models', 'obb_detector_yolo8s_3.pt')
            #model_path = os.path.join(base_folder, 'models', 'obb_detector_yolo8x_3.pt')
            model = YOLO(model_path)
            return model
        except Exception as err:
            print('[ERROR]: Ошибка создания модели obb: ' + str(err))
            return False

    # обработка кадра (извлечение ограничивающей рамки)
    def processing(self, img):
        _img = self.__img_preprocessing(img)
        try:
            result = self.model(img)[0].obb
        except Exception as err:
            print('[ERROR]: Ошибка обработки кадра моделью  obb:', err)
        return result

    # подготовка фото для нейронной сети
    def __img_preprocessing(self, img):
        _img = img.copy()
        return _img


# преобразовние кадра в оттенки серого в 3-х каналах
def bgr_to_gray(img):
    try:
        _img = img.copy()
        img_g = cv2.cvtColor(_img, cv2.COLOR_BGR2GRAY)
        _img = cv2.merge((img_g, img_g, img_g))
        return _img
    except Exception as err:
        print("[ERROR]: Ошибка преобразовани кадра из BGR в GRAY:", str(err))
        return img

# Локальное выравнивание гистограммы
def clahe(img):
    try:
        img_lab_clahe = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        lab_split_clahe = list(cv2.split(img_lab_clahe))
        clahe = cv2.createCLAHE(clipLimit=1.0, tileGridSize=(8, 8))
        lab_split_clahe[0] = clahe.apply(lab_split_clahe[0])
        img_lab_clahe = cv2.merge(lab_split_clahe)
        img_bgr_clahe = cv2.cvtColor(img_lab_clahe, cv2.COLOR_LAB2BGR)
        return img_bgr_clahe
    except Exception as err:
        print("[ERROR]: Ошибка обработки кадра CLAHE:", str(err))

'''
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
img = cv2.imread('15.png')
#img = bgr_to_gray(clahe(img.copy()))
m = ObbDetectorYolo(BASE_FOLDER)
obb = m.processing(img)
obb_1 = list(map(int, obb.xywhr[0]))
obb_2 = list(map(int, obb.xyxy[0]))

#for result in results:
#    for box in result.boxes:
        # Extract coordinates and class
#        x1, y1, x2, y2 = box.xyxy[0]
#        cls = box.cls[0]
colors = [(0,0,255), (0,255,0), (255,0,0)]
for b, c in zip(obb.xyxyxyxy, colors):
    obb_3 = []
    for p in b:
        obb_3.append(list(map(int, p)))
    cv2.circle(img, obb_3[0], 4, c, 4)
    cv2.circle(img, obb_3[1], 4, c, 4)
    cv2.circle(img, obb_3[2], 4, c, 4)
    cv2.circle(img, obb_3[3], 4, c, 4)
    cv2.line(img, obb_3[0], obb_3[1], c, 2)
    cv2.line(img, obb_3[1], obb_3[2], c, 2)
    cv2.line(img, obb_3[2], obb_3[3], c, 2)
    cv2.line(img, obb_3[3], obb_3[0], c, 2)

cv2.imshow('res', img)
cv2.waitKey()
'''