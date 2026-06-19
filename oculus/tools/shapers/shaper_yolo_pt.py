import numpy as np
import math
from tools.detectors.detector_yolo_pt import DetectorYolo
from tools.obb_detectors.obb_detector_yolo_pt import ObbDetectorYolo
from tools.segmentators.segmentator_canny import SegmentatorCanny
from tools.segmentators.segmentator_yolo_pt import SegmentatorYolo
from tools.keypointers.keypointer_yolo_pt import KeypointerYolo

class ShaperYoloPt:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return ShaperYoloPt.instance

    # инициализация
    def __init__(self, base_folder):
        self.model_name = 'yolo_v8'
        self.detector = DetectorYolo(base_folder)
        self.segmentator = SegmentatorYolo(base_folder)
        self.keypointer = KeypointerYolo(base_folder)
        self.obb_detector = ObbDetectorYolo(base_folder)
        self.detector_canny = SegmentatorCanny()

    # получение данных с помощью детектора
    def get_data_by_detector(self, frame):
        IRIS = {'roi': None, 'box': None, 'mask': None, 'radius': None, 'center': None}
        PUPIL = {'roi': None, 'box': None, 'mask': None, 'radiuses': None, 'angle_ellipse': None, 'center': None}
        EYELID = {'roi': None, 'box': None, 'mask': None, 'center': None}
        iris_box, pupil_box = self.__get_boxes(frame)
        iris_roi = self.__get_roi(iris_box)
        iris_radiuses = self.__get_radiuses(iris_box)
        iris_angle_ellipse = 0
        iris_mask = self.__get_mask(iris_box)
        iris_center = self.__get_center(iris_box)
        pupil_center = self.__get_center(pupil_box)
        pupil_radiuses = self.__get_radiuses(pupil_box)
        pupil_angle_ellipse = 0
        pupil_roi = self.__get_roi(pupil_box)
        pupil_mask = self.__get_mask(pupil_box)
        IRIS = {'roi': iris_roi, 'box': iris_box, 'mask': iris_mask, 'radiuses': iris_radiuses, 'angle_ellipse': iris_angle_ellipse, 'center': iris_center}
        PUPIL = {'roi': pupil_roi, 'box': pupil_box, 'mask': pupil_mask, 'radiuses': pupil_radiuses, 'angle_ellipse': pupil_angle_ellipse, 'center': pupil_center}
        return {'eyelid': EYELID, 'iris': IRIS, 'pupil': PUPIL}

    # получение данных с помощью сегментатора
    def get_data_by_segmentator(self, frame):
        IRIS = {'right': {'roi': None, 'box': None, 'mask': None, 'radius': None, 'center': None}, 'left': {'roi': None, 'box': None, 'mask': None, 'radius': None, 'center': None}}
        PUPIL = {'right': {'roi': None, 'box': None, 'mask': None, 'radiuses': None, 'angle_ellipse': None, 'center': None}, 'left': {'roi': None, 'box': None, 'mask': None, 'radiuses': None, 'angle_ellipse': None, 'center': None}}
        EYELID = {'right': {'roi': None, 'box': None, 'mask': None, 'center': None}, 'left': {'roi': None, 'box': None, 'mask': None, 'center': None}}
        iris_box = ((0, 0), (1, 1))
        pupil_box = ((0, 0), (1, 1))
        eyelid_mask = None
        try:
            result = self.segmentator.processing(frame)[0]
            classes = result.boxes.cls.cpu().numpy()
            print('classes=*=*=', classes)
            masks = result.masks.data.cpu().numpy()  # Masks object for segmentation masks outputs
            boxes = result.boxes  # Boxes object for bounding box outputs
            print('result=\n', result)
            if len(boxes) > 0:
                iris_ = list(map(int, boxes.xyxy[1]))
                iris_box = ((iris_[0], iris_[1]), (iris_[2], iris_[3]))
                pupil_ =  list(map(int, boxes.xyxy[0]))
                pupil_box = ((pupil_[0], pupil_[1]), (pupil_[2], pupil_[3]))
                #eyelid_box = boxes.xyxy[2]
                #caruncle_box = self.__get_boxes(boxes)
            for i, mask in enumerate(masks):
                class_name = result.names[int(classes[i])]
                if class_name in ['sclera','r_sclera','l_sclera']:
                    eyelid_mask = mask
        except Exception as err:
            print(err)
        finally:
            iris_roi = self.__get_roi(iris_box)
            iris_radiuses = self.__get_radiuses(iris_box)
            iris_angle_ellipse = 0
            iris_mask = self.__get_mask(iris_box)
            iris_center = self.__get_center(iris_box)

            pupil_center = self.__get_center(pupil_box)
            pupil_radiuses = self.__get_radiuses(pupil_box)
            pupil_angle_ellipse = 0
            pupil_roi = self.__get_roi(pupil_box)
            pupil_mask = self.__get_mask(pupil_box)
            '''  '''
            IRIS = {'roi': iris_roi, 'box': iris_box, 'mask': iris_mask, 'radiuses': iris_radiuses,
                    'angle_ellipse': iris_angle_ellipse, 'center': iris_center}
            PUPIL = {'roi': pupil_roi, 'box': pupil_box, 'mask': pupil_mask, 'radiuses': pupil_radiuses,
                     'angle_ellipse': pupil_angle_ellipse, 'center': pupil_center}
            EYELID = {'roi': None, 'box': None, 'mask': eyelid_mask, 'center': None}
            return {'eyelid': EYELID, 'iris': IRIS, 'pupil': PUPIL}

    # получение данных с помощью кейпоинтера
    def get_data_by_keypointer(self, frame):
        EYELID = {'inner_corner': None, 'outer_corner': None, 'obb': None, 'tilt_angle': None, 'width': None, 'height': None}
        kpts = self.keypointer.processing(frame)
        inner_corner = kpts[0]
        outer_corner = kpts[1]
        obb = [kpts[2], kpts[3], kpts[4], kpts[5]]
        EYELID = {'inner_corner': inner_corner, 'outer_corner': outer_corner, 'obb': obb, 'tilt_angle': None, 'width': None, 'height': None}
        return EYELID

    # получение данных с помощью obb-детектора
    def get_data_by_obb_detector(self, frame):
        EYELID = {'inner_corner': None, 'outer_corner': None, 'obb': None, 'tilt_angle': None, 'width': None, 'height': None}
        _obb = self.obb_detector.processing(frame)
        obb = []
        for p in _obb.xyxyxyxy[0]:
            obb.append(list(map(int, p)))
        center = (0, 0)
        EYELID = {'center': center, 'inner_corner': None, 'outer_corner': None, 'obb': obb, 'tilt_angle': None, 'width': None, 'height': None}
        return EYELID

    # получение box радужки и зрачка
    def __get_boxes(self, frame):
        iris_box = ((0, 0), (1, 1))
        pupil_box = ((0, 0), (1, 1))
        try:
            output = self.detector.processing(frame)
            for i, r in enumerate(output):
                boxes = r.boxes.cpu().numpy()
                classes = r.boxes.cls.tolist()
                print('classes = ', classes)
                for j, c in enumerate(classes):
                    if c == 0:
                        box = boxes.xyxy[j]
                        iris_box = ((int(box[0]), int(box[1])), (int(box[2]), int(box[3])))
                    if c == 1:
                        box = boxes.xyxy[j]
                        pupil_box = ((int(box[0]), int(box[1])), (int(box[2]), int(box[3])))
        except Exception as err:
            print('[ERROR]__get_iris_box:', err)
        finally:
            return iris_box, pupil_box

    # получение roi
    def __get_roi(self, box):
        return (box[0][1], box[1][1], box[0][0], box[1][0])

    # получение радиусов
    def __get_radiuses(self, box):
        width = int(abs(box[1][0] - box[0][0]) / 2)
        height = int(abs(box[1][1] - box[0][1]) / 2)
        max_r = max(width, height)
        min_r = min(width, height)
        radiuses = (width, height)
        return radiuses

    # получение маски
    def __get_mask(self, box):
        return None

    # получение центра
    def __get_center(self, box):
        width_half = abs(box[1][0] - box[0][0])
        height_half = abs(box[1][1] - box[0][1])
        center = (box[0][0] + int(width_half / 2), box[0][1] + int(height_half / 2))
        return center



