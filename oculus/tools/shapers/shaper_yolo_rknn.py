import numpy as np
import math
#import torch
#import torchvision
#import torch.nn.functional as F
from tools.detectors.detector_yolo_rknn import DetectorYolo
#from tools.segmentators.segmentator_yolo_rknn import SegmentatorYolo
#from tools.segmentators.segmentator_canny import SegmentatorCanny

class ShaperYoloRknn:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return ShaperYoloRknn.instance

    # инициализация
    def __init__(self, base_folder):
        self.model_name = 'detector_yolo_rknn'
        self.detector = DetectorYolo(base_folder)
        #self.segmentator = SegmentatorYolo(base_folder)
        #self.segmentator_canny = SegmentatorCanny()

    def set_scale(self, size):
        self.kx = size[0] / self.detector.input_width  # 1920/640
        self.ky = size[0] / self.detector.input_height  # 1920/640
        self.pad = (self.detector.input_height - size[1] / self.ky) / 2

    # TODO: реализовать пересчет коэффициентов только при смене режима
    # вычисление коффииентов масштабирования фото
    def __get_koeff(self, frame):
        h, w = frame.shape[:2] # print("y=", frame.shape[0], " x=", frame.shape[1])
        kx = w / self.detector.input_width  # 1920/640
        ky = w / self.detector.input_height # 1920/640
        pad = (self.detector.input_height - h / ky) / 2
        return (kx, ky, pad)

    def __filter_boxes_segmentator(self, boxes, box_confidences, box_class_probs, seg_part):
        OBJ_THRESH = 0.25
        box_confidences = box_confidences.reshape(-1)
        candidate, class_num = box_class_probs.shape
        class_max_score = np.max(box_class_probs, axis=-1)
        classes = np.argmax(box_class_probs, axis=-1)
        _class_pos = np.where(class_max_score * box_confidences >= OBJ_THRESH)
        scores = (class_max_score * box_confidences)[_class_pos]
        boxes = boxes[_class_pos]
        classes = classes[_class_pos]
        seg_part = (seg_part * box_confidences.reshape(-1, 1))[_class_pos]
        return boxes, classes, scores, seg_part

    def __filter_boxes_detector(self, boxes, box_confidences, box_class_probs):
        """Filter boxes with object threshold.
        """
        OBJ_THRESH = 0.25
        box_confidences = box_confidences.reshape(-1)
        candidate, class_num = box_class_probs.shape
        class_max_score = np.max(box_class_probs, axis=-1)
        classes = np.argmax(box_class_probs, axis=-1)
        _class_pos = np.where(class_max_score * box_confidences >= OBJ_THRESH)
        scores = (class_max_score * box_confidences)[_class_pos]
        boxes = boxes[_class_pos]
        classes = classes[_class_pos]
        return boxes, classes, scores

    def __nms_boxes(self, boxes, scores):
        """Suppress non-maximal boxes.
        # Returns
            keep: ndarray, index of effective boxes.
        """
        NMS_THRESH = 0.45
        x = boxes[:, 0]
        y = boxes[:, 1]
        w = boxes[:, 2] - boxes[:, 0]
        h = boxes[:, 3] - boxes[:, 1]
        areas = w * h
        order = scores.argsort()[::-1]
        keep = []
        while order.size > 0:
            i = order[0]
            keep.append(i)
            xx1 = np.maximum(x[i], x[order[1:]])
            yy1 = np.maximum(y[i], y[order[1:]])
            xx2 = np.minimum(x[i] + w[i], x[order[1:]] + w[order[1:]])
            yy2 = np.minimum(y[i] + h[i], y[order[1:]] + h[order[1:]])
            w1 = np.maximum(0.0, xx2 - xx1 + 0.00001)
            h1 = np.maximum(0.0, yy2 - yy1 + 0.00001)
            inter = w1 * h1
            ovr = inter / (areas[i] + areas[order[1:]] - inter)
            inds = np.where(ovr <= NMS_THRESH)[0]
            order = order[inds + 1]
        keep = np.array(keep)
        return keep

    def __sigmoid(self, x):
        return 1 / (1 + np.exp(-x))

    def __softmax(self, x, axis=None):
        x = x - x.max(axis=axis, keepdims=True)
        y = np.exp(x)
        return y / y.sum(axis=axis, keepdims=True)

    def __dfl(self, position):
        # Distribution Focal Loss (DFL)
        n, c, h, w = position.shape
        p_num = 4
        mc = c // p_num
        y = position.reshape(n, p_num, mc, h, w)
        y = self.__softmax(y, 2)
        acc_metrix = np.array(range(mc), dtype=float).reshape(1, 1, mc, 1, 1)
        y = (y * acc_metrix).sum(2)
        return y

    def __box_process(self, position):
        #print('position=', position.shape)
        grid_h, grid_w = position.shape[2:4]
        col, row = np.meshgrid(np.arange(0, grid_w), np.arange(0, grid_h))
        col = col.reshape(1, 1, grid_h, grid_w)
        row = row.reshape(1, 1, grid_h, grid_w)
        grid = np.concatenate((col, row), axis=1)
        stride = np.array([self.detector.input_height // grid_h, self.detector.input_width // grid_w]).reshape(1, 2, 1, 1)
        position = self.__dfl(position)
        box_xy = grid + 0.5 - position[:, 0:2, :, :]
        box_xy2 = grid + 0.5 + position[:, 2:4, :, :]
        xyxy = np.concatenate((box_xy * stride, box_xy2 * stride), axis=1)
        return xyxy

    '''
    def __post_process_segmentator(self, input_data):
        proto = input_data[-1]
        boxes, scores, classes_conf, seg_part = [], [], [], []
        defualt_branch = 3
        pair_per_branch = len(input_data) // defualt_branch
        for i in range(defualt_branch):
            boxes.append(self.__box_process(input_data[pair_per_branch * i]))
            classes_conf.append(input_data[pair_per_branch * i + 1])
            scores.append(np.ones_like(input_data[pair_per_branch * i + 1][:, :1, :, :], dtype=np.float32))
            seg_part.append(input_data[pair_per_branch * i + 3])
        def sp_flatten(_in):
            ch = _in.shape[1]
            _in = _in.transpose(0, 2, 3, 1)
            return _in.reshape(-1, ch)
        boxes = [sp_flatten(_v) for _v in boxes]
        classes_conf = [sp_flatten(_v) for _v in classes_conf]
        scores = [sp_flatten(_v) for _v in scores]
        seg_part = [sp_flatten(_v) for _v in seg_part]

        boxes = np.concatenate(boxes)
        classes_conf = np.concatenate(classes_conf)
        scores = np.concatenate(scores)
        seg_part = np.concatenate(seg_part)
        # filter according to threshold
        boxes, classes, scores, seg_part = self.__filter_boxes_segmentator(boxes, scores, classes_conf, seg_part)
        zipped = zip(boxes, classes, scores, seg_part)
        sort_zipped = sorted(zipped, key=lambda x: (x[2]), reverse=True)
        result = zip(*sort_zipped)

        max_nms = 30000
        n = boxes.shape[0]  # number of boxes
        if not n:
            return None, None, None, None
        elif n > max_nms:  # excess boxes
            boxes, classes, scores, seg_part = [np.array(x[:max_nms]) for x in result]
        else:
            boxes, classes, scores, seg_part = [np.array(x) for x in result]

        # nms
        nboxes, nclasses, nscores, nseg_part = [], [], [], []
        agnostic = 0
        max_wh = 7680
        c = classes * (0 if agnostic else max_wh)
        ids = torchvision.ops.nms(
            torch.tensor(boxes, dtype=torch.float32) + torch.tensor(c, dtype=torch.float32).unsqueeze(-1),
            torch.tensor(scores, dtype=torch.float32), NMS_THRESH)
        real_keeps = ids.tolist()[:MAX_DETECT]
        nboxes.append(boxes[real_keeps])
        nclasses.append(classes[real_keeps])
        nscores.append(scores[real_keeps])
        nseg_part.append(seg_part[real_keeps])

        if not nclasses and not nscores:
            return None, None, None, None
        boxes = np.concatenate(nboxes)
        classes = np.concatenate(nclasses)
        scores = np.concatenate(nscores)
        seg_part = np.concatenate(nseg_part)

        ph, pw = proto.shape[-2:]
        proto = proto.reshape(seg_part.shape[-1], -1)
        seg_img = np.matmul(seg_part, proto)
        seg_img = sigmoid(seg_img)
        seg_img = seg_img.reshape(-1, ph, pw)

        seg_threadhold = 0.5

        # crop seg outside box
        seg_img = F.interpolate(torch.tensor(seg_img)[None], torch.Size([640, 640]), mode='bilinear', align_corners=False)[0]
        seg_img_t = self.__crop_mask(seg_img, torch.tensor(boxes))

        seg_img = seg_img_t.numpy()
        seg_img = seg_img > seg_threadhold

        return boxes, classes, scores, seg_img
    '''

    def __post_process_detector(self, input_data):
         #print('input_data=', input_data)
         try:
            boxes, scores, classes_conf = [], [], []
            defualt_branch = 3
            pair_per_branch = len(input_data) // defualt_branch
            for i in range(defualt_branch):
                boxes.append(self.__box_process(input_data[pair_per_branch * i]))
                classes_conf.append(input_data[pair_per_branch * i + 1])
                scores.append(np.ones_like(input_data[pair_per_branch * i + 1][:, :1, :, :], dtype=np.float32))

            def sp_flatten(_in):
                ch = _in.shape[1]
                _in = _in.transpose(0, 2, 3, 1)
                return _in.reshape(-1, ch)

            boxes = [sp_flatten(_v) for _v in boxes]
            classes_conf = [sp_flatten(_v) for _v in classes_conf]
            scores = [sp_flatten(_v) for _v in scores]
            boxes = np.concatenate(boxes)
            classes_conf = np.concatenate(classes_conf)
            scores = np.concatenate(scores)
            # filter according to threshold
            boxes, classes, scores = self.__filter_boxes_detector(boxes, scores, classes_conf)
            # nms
            nboxes, nclasses, nscores = [], [], []
            for c in set(classes):
                inds = np.where(classes == c)
                b = boxes[inds]
                c = classes[inds]
                s = scores[inds]
                keep = self.__nms_boxes(b, s)
                if keep is not None:
                    if len(keep) != 0:
                        nboxes.append(b[keep])
                        nclasses.append(c[keep])
                        nscores.append(s[keep])
            if not nclasses and not nscores:
                return None, None, None
            boxes = np.concatenate(nboxes)
            classes = np.concatenate(nclasses)
            scores = np.concatenate(nscores)
            return boxes, classes, scores
         except Exception as err:
             print(f'[ERROR]: post_process_detector: {err}')

    '''
    def __crop_mask(self, masks, boxes):
        """
        "Crop" predicted masks by zeroing out everything not in the predicted bbox.
        Vectorized by Chong (thanks Chong).

        Args:
            - masks should be a size [h, w, n] tensor of masks
            - boxes should be a size [n, 4] tensor of bbox coords in relative point form
        """

        n, h, w = masks.shape
        x1, y1, x2, y2 = torch.chunk(boxes[:, :, None], 4, 1)  # x1 shape(1,1,n)
        r = torch.arange(w, device=masks.device, dtype=x1.dtype)[None, None, :]  # rows shape(1,w,1)
        c = torch.arange(h, device=masks.device, dtype=x1.dtype)[None, :, None]  # cols shape(h,1,1)

        return masks * ((r >= x1) * (r < x2) * (c >= y1) * (c < y2))
    '''

    # получение данных
    def get_data_by_detector(self, frame):
        IRIS = {'roi': None, 'box': None, 'mask': None, 'radius': None, 'center': None}
        PUPIL = {'roi': None, 'box': None, 'mask': None, 'radiuses': None, 'angle_ellipse': None, 'center': None}
        EYELID = {'roi': None, 'box': None, 'mask': None, 'center': None}
        iris_box, pupil_box = self.__get_boxes_detector(frame)
        iris_roi = self.__get_roi(iris_box)
        iris_radiuses = self.__get_radiuses(iris_box)
        iris_angle_ellipse = 0
        iris_mask = self.__get_mask(iris_box)
        iris_center = self.__get_iris_center(iris_box)
        r_ins = iris_radiuses[0] // (2 ** (0.5))
        #delta = iris_radius - r_ins
        #roi_new = (int(iris_box[0][1]), int(iris_box[0][0] + delta), int(iris_box[1][1]), int(iris_box[1][0] - delta))
        #roi_new = (int(iris_center[1] - r_ins), int(iris_center[1] + r_ins), int(iris_center[0] - r_ins), int(iris_center[0] + r_ins))
        #pupil_center, pupil_radiuses, pupil_angle_ellipse = self.__get_pupil_data(frame[roi_new[0]:roi_new[1], roi_new[2]:roi_new[3]], roi_new)
        pupil_center = self.__get_pupil_center(pupil_box)
        pupil_radiuses = self.__get_radiuses(pupil_box)
        pupil_angle_ellipse = 0
        pupil_roi = self.__get_roi(pupil_box)
        pupil_mask = self.__get_mask(pupil_box)
        IRIS = {'roi': iris_roi, 'box': iris_box, 'mask': iris_mask, 'radiuses': iris_radiuses, 'angle_ellipse': iris_angle_ellipse, 'center': iris_center}
        PUPIL = {'roi': pupil_roi, 'box': pupil_box, 'mask': pupil_mask, 'radiuses': pupil_radiuses, 'angle_ellipse': pupil_angle_ellipse, 'center': pupil_center}
        return {'eyelid': EYELID, 'iris': IRIS, 'pupil': PUPIL}

    # получение данных
    def get_data_by_segmentator(self, frame):
        IRIS = {'right': {'roi': None, 'box': None, 'mask': None, 'radius': None, 'center': None},
                'left': {'roi': None, 'box': None, 'mask': None, 'radius': None, 'center': None}}
        PUPIL = {
            'right': {'roi': None, 'box': None, 'mask': None, 'radiuses': None, 'angle_ellipse': None, 'center': None},
            'left': {'roi': None, 'box': None, 'mask': None, 'radiuses': None, 'angle_ellipse': None, 'center': None}}
        EYELID = {'right': {'roi': None, 'box': None, 'mask': None, 'center': None},
                  'left': {'roi': None, 'box': None, 'mask': None, 'center': None}}

        iris_box, pupil_box = self.__get_boxes_segmentator(frame)
        iris_roi = self.__get_roi(iris_box)
        iris_radiuses = self.__get_radiuses(iris_box)
        iris_angle_ellipse = 0
        iris_mask = self.__get_mask(iris_box)
        iris_center = self.__get_iris_center(iris_box)
        r_ins = iris_radiuses[0] // (2 ** (0.5))
        # delta = iris_radius - r_ins
        # roi_new = (int(iris_box[0][1]), int(iris_box[0][0] + delta), int(iris_box[1][1]), int(iris_box[1][0] - delta))
        # roi_new = (int(iris_center[1] - r_ins), int(iris_center[1] + r_ins), int(iris_center[0] - r_ins), int(iris_center[0] + r_ins))
        # pupil_center, pupil_radiuses, pupil_angle_ellipse = self.__get_pupil_data(frame[roi_new[0]:roi_new[1], roi_new[2]:roi_new[3]], roi_new)
        pupil_center = self.__get_pupil_center(pupil_box)
        pupil_radiuses = self.__get_radiuses(pupil_box)
        pupil_angle_ellipse = 0
        pupil_roi = self.__get_roi(pupil_box)
        pupil_mask = self.__get_mask(pupil_box)
        IRIS = {'roi': iris_roi, 'box': iris_box, 'mask': iris_mask, 'radiuses': iris_radiuses,
                'angle_ellipse': iris_angle_ellipse, 'center': iris_center}
        PUPIL = {'roi': pupil_roi, 'box': pupil_box, 'mask': pupil_mask, 'radiuses': pupil_radiuses,
                 'angle_ellipse': pupil_angle_ellipse, 'center': pupil_center}
        return {'eyelid': EYELID, 'iris': IRIS, 'pupil': PUPIL}


    # получение box радужки
    def __get_boxes_detector(self, frame):
        #self.kx, self.ky, self.pad = self.__get_koeff(frame)
        iris_box = ((0, 0), (1, 1))
        pupil_box = ((0, 0), (1, 1))
        try:
            output = self.detector.processing(frame)
            boxes, classes, scores = self.__post_process_detector(output)
            if not boxes is None and not classes is None and not scores is None:
                for box, score, cl in zip(boxes, scores, classes):
                    top, left, right, bottom = [int(_b) for _b in box]
                    if cl == 0:
                        iris_box = ((int(top * self.kx), int((left - self.pad) * self.ky)), (int(right * self.kx), int((bottom - self.pad) * self.ky)))
                    if cl == 1:
                        pupil_box = ((int(top * self.kx), int((left - self.pad) * self.ky)), (int(right * self.kx), int((bottom - self.pad) * self.ky)))
        except Exception as err:
            print('[ERROR]__get_boxes:', err)
        finally:
            return iris_box, pupil_box

    '''
    def __get_real_box(self, boxes, in_format='xyxy'):
        bbox = copy(box)
        if self.enable_ltter_box == True:
            # unletter_box result
            if in_format == 'xyxy':
                bbox[:, 0] -= self.letter_box_info_list[-1].dw
                bbox[:, 0] /= self.letter_box_info_list[-1].w_ratio
                bbox[:, 0] = np.clip(bbox[:, 0], 0, self.letter_box_info_list[-1].origin_shape[1])

                bbox[:, 1] -= self.letter_box_info_list[-1].dh
                bbox[:, 1] /= self.letter_box_info_list[-1].h_ratio
                bbox[:, 1] = np.clip(bbox[:, 1], 0, self.letter_box_info_list[-1].origin_shape[0])

                bbox[:, 2] -= self.letter_box_info_list[-1].dw
                bbox[:, 2] /= self.letter_box_info_list[-1].w_ratio
                bbox[:, 2] = np.clip(bbox[:, 2], 0, self.letter_box_info_list[-1].origin_shape[1])

                bbox[:, 3] -= self.letter_box_info_list[-1].dh
                bbox[:, 3] /= self.letter_box_info_list[-1].h_ratio
                bbox[:, 3] = np.clip(bbox[:, 3], 0, self.letter_box_info_list[-1].origin_shape[0])
        return bbox

    def __get_real_seg(self, seg):
        # ! fix side effect
        dh = int(self.letter_box_info_list[-1].dh)
        dw = int(self.letter_box_info_list[-1].dw)
        origin_shape = self.letter_box_info_list[-1].origin_shape
        new_shape = self.letter_box_info_list[-1].new_shape
        if (dh == 0) and (dw == 0) and origin_shape == new_shape:
            return seg
        elif dh == 0 and dw != 0:
            seg = seg[:, :, dw:-dw]  # a[0:-0] = []
        elif dw == 0 and dh != 0:
            seg = seg[:, dh:-dh, :]
        seg = np.where(seg, 1, 0).astype(np.uint8).transpose(1, 2, 0)
        seg = cv2.resize(seg, (origin_shape[1], origin_shape[0]), interpolation=cv2.INTER_LINEAR)
        if len(seg.shape) < 3:
            return seg[None, :, :]
        else:
            return seg.transpose(2, 0, 1)

    # получение box радужки
    def __get_boxes_segmentator(self, frame):
        #self.kx, self.ky, self.pad = self.__get_koeff(frame)
        iris_box = ((0, 0), (1, 1))
        pupil_box = ((0, 0), (1, 1))
        try:
            output = self.segmentator.processing(frame)
            boxes, classes, scores, seg_img = self.__post_process_segmentator(output)
            if boxes is not None:
                real_boxs = self.__get_real_box(boxes)
                real_segs = self.__get_real_seg(seg_img)
                img_p, obb = merge_seg(img_src, real_segs, classes)
                #['r_pupil', 'r_iris', 'r_sclera', 'r_angle', 'l_pupil', 'l_iris', 'l_sclera', 'l_angle']
                for box, score, cl, rect in zip(boxes, scores, classes, obb):
                    top, left, right, bottom = [int(_b) for _b in box]
                    if cl == 0:
                        pupil_box = ((int(top * self.kx), int((left - self.pad) * self.ky)),
                                     (int(right * self.kx), int((bottom - self.pad) * self.ky)))
                    if cl == 1:
                        iris_box = ((int(top * self.kx), int((left - self.pad) * self.ky)),
                                    (int(right * self.kx), int((bottom - self.pad) * self.ky)))

                    obox = cv2.boxPoints(rect)
                    obox = np.intp(obox)

                    cv2.drawContours(image, [obox], 0, (255, 0, 0), 3)


        except Exception as err:
            print('[ERROR]__get_boxes:', err)
        finally:
            return iris_box, pupil_box
    '''

    # =============================================================================================#
    # Радужная оболочка
    # =============================================================================================#

    # получение roi радужки
    def __get_roi(self, box):
        return (box[0][1], box[1][1], box[0][0], box[1][0])

    # получение радиусов радужки
    def __get_radiuses(self, box):
        width = int(abs(box[1][0] - box[0][0]) / 2)
        height = int(abs(box[1][1] - box[0][1]) / 2)
        radiuses = (width, height)
        return radiuses

    # получение маски радужки
    def __get_mask(self, box):
        return None

    # получение центра радужки
    def __get_iris_center(self, box):
        width = abs(box[1][0] - box[0][0])
        height = abs(box[1][1] - box[0][1])
        center = (box[0][0] + int(width / 2), int(box[0][1]) + int(height / 2))
        return center

    # =============================================================================================#
    # Зрачок
    # =============================================================================================#

    # получение данных зрачка
    def __get_pupil_data(self, frame_roi, roi):
        data = self.segmentator_canny.processing(frame_roi)
        if int(data[0][0]) == 0 and int(data[0][1] == 0):
            center = (0, 0)
        else:
            center = tuple(int(i + j) for i, j in zip(data[0], (roi[2], roi[0])))
        return (center, data[1], data[2])

    # получение центра радужки
    def __get_pupil_center(self, box):
        width = abs(box[1][0] - box[0][0])
        height = abs(box[1][1] - box[0][1])
        center = (box[0][0] + int(width / 2), int((box[0][1] + (height / 2))))
        return center