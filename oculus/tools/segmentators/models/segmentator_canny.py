import cv2
import numpy as np

class Canny():

    # инициализация
    def __init__(self):
        self.CANNY_THRESHOLD = 25
        self.MORPH_K_SIZE = 1

    # отсеивание лишних контуров
    def __filter_contour(self, _contours):
        _contours_filtered = []
        for i, c in enumerate(_contours):
            try:
                convex_hull = cv2.convexHull(c)
                area_hull = cv2.contourArea(convex_hull)
                # TODO: добавить проверку на площадь в зависимости от размера среза
                if 600 < area_hull:
                    circumference_hull = cv2.arcLength(convex_hull, True)
                    circularity_hull = (4 * np.pi * area_hull) / circumference_hull ** 2
                    if 0.9 < circularity_hull:  # filtering based on circularity
                        _contours_filtered.append(convex_hull)
            except ZeroDivisionError:
                print("Division by zero for contour {}".format(i))
        return _contours_filtered

    # получение максимального эллипса
    def __get_max_ellipse(self, contours_filtered):
        _max_ellipse = (0, 0), (1, 1), 0
        if len(contours_filtered) > 0:
            _max_area = cv2.contourArea(contours_filtered[0])
            _max_ellipse = cv2.fitEllipse(contours_filtered[0])
            for i, c in enumerate(contours_filtered):
                _area = cv2.contourArea(c)
                if _area > _max_area:
                    _max_area = _area
                    _max_ellipse = cv2.fitEllipse(c)
        return _max_ellipse

    # получение минимального эллипса
    def __get_min_ellipse(self, contours_filtered):
        _min_ellipse = (0, 0), (1, 1), 0
        if len(contours_filtered) > 0:
            _min_area = cv2.contourArea(contours_filtered[0])
            _min_ellipse = cv2.fitEllipse(contours_filtered[0])
            for i, c in enumerate(contours_filtered):
                _area = cv2.contourArea(c)
                if _area < _min_area:
                    _min_area = _area
                    _min_ellipse = cv2.fitEllipse(c)
        return _min_ellipse

    # определение зрачка
    def predict(self, frame):
        result = ((0, 0), (1, 1), 0)
        try:
            kernel = np.ones((self.MORPH_K_SIZE, self.MORPH_K_SIZE), np.uint8)
            opening = cv2.morphologyEx(frame, cv2.MORPH_OPEN, kernel)
            canny = cv2.Canny(opening, self.CANNY_THRESHOLD, self.CANNY_THRESHOLD * 2)
            contours, _ = cv2.findContours(canny, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            contours_filtered = self.__filter_contour(contours)
            _min_ellipse = self.__get_min_ellipse(contours_filtered)
            (x, y), (MA, ma), angle = _min_ellipse
            if MA <= 1.0 and ma <= 1.0:
                MA = 2.0
                ma = 2.0
            result = ((int(x), int(y)), (int(MA/2), int(ma/2)), int(angle))
            area_ellipse = (np.pi / 4) * MA * ma
        except Exception as err:
            print(f'[ERROR]: Ошибка поиска зрачка: {err}')
        finally:
            return result

    # определение зрачка с параметром
    def predict_(self, img, hsv_min):
        x = y = 0
        r = 1
        # Здаем минимальный порог модели HSV
        h_min = np.array((0, 0, hsv_min), np.uint8)
        # Задаем максимальный порог модели HSV
        h_max = np.array((255, 255, 255), np.uint8)
        # Получаем бинарное изображение согласно параметрам цветовой модели
        thresh = cv2.inRange(img, h_min, h_max)
        # Ищем в получено бинарном изображении контуры подходящие для распознания как зрачок
        contours, _ = cv2.findContours(thresh, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        # Начинаем перебор найденых контуров
        for contour in contours:
            contour = cv2.convexHull(contour)
            approx = cv2.approxPolyDP(contour, 0.01 * cv2.arcLength(contour, True), True)
            # Получаем площадь текущего контура
            area = cv2.contourArea(contour)
            # Получаем прямоугольник охватывающий контур
            bbox = cv2.boundingRect(contour)
            # Получаем компактность фигуры
            compactness = area / (bbox[2] * bbox[3])
            # Отсекаем неподходящие по "круглые" контуры
            if compactness > 0.8:
                continue
            else:
                if area > 0.0:
                    circumference = cv2.arcLength(contour, True)
                    circularity = circumference ** 2 / (4 * np.pi * area)
                    if circularity < 1.31:
                        # Обводим круг по контуру и получаем значения окружности
                        (x, y), r = cv2.minEnclosingCircle(contour)
        return ((x,y),r)



