import os.path
import cv2
import numpy as np
import math
from PIL import ImageFont, Image, ImageDraw, ImageTk, ImageFilter
from typing import List, Tuple, Dict, Union
from tools.img_processor import ImgProcessor


class Drawer:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Drawer.instance

    # инициализация
    def __init__(self, **kwargs):
        self.font = cv2.FONT_HERSHEY_SIMPLEX  # шрифт
        self.BASE_FOLDER = kwargs['base_folder']
        self.path_font = os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf')
        self.path_font_bold = os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial_bold.ttf')
        self.path_font_bold_italic = os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial_bold_italic.ttf')
        self.path_font_italic = os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial_italic.ttf')
        self.font_pil = ImageFont.truetype(self.path_font, 18)

    # ========= КАЛИБРОВКА =============================================================================================

    def draw_positioning(self, img, color_contour, thick):
        try:
            _img = img.copy()
            h, w, _ = _img.shape
            x = int(w/2)
            y = int(h/2)
            cv2.line(_img, (0, y), (w-1, y), color_contour, thick) # отрисовка горизонтальной линии центра зрачка
            cv2.line(_img, (x, 0), (x, h-1), color_contour, thick) # отрисовка вертикальной линии центра зрачка
            return _img
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки позиционирования: {err}')
            return img



    # ========= ОБЪЕКТЫ ГЛАЗА ==========================================================================================

    # отрисовка эллипса зрачка на изображении
    def draw_pupil(self, img, center, radiuses, angle, color_contour, color_center, thick):
        try:
            _img = img.copy()
            x, y = center
            l = 10  # половина длины линий
            cv2.ellipse(_img, center, radiuses, 0, 0, 360, color_contour, thick) # отрисовка эллипса зрачка
            # cv2.circle(_img, center, radiuses[1], color=color_contour, thickness=thick) # отрисовка окружности зрачка
            cv2.line(_img, (x - l, y), (x + l, y), color_center, thick) # отрисовка горизонтальной линии центра зрачка
            cv2.line(_img, (x, y - l), (x, y + l), color_center, thick) # отрисовка вертикальной линии центра зрачка
            return _img
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки зрачка: {err}')
            return img

    # отрисовка эллипса радужки на изображении
    def draw_iris(self, img, center, radiuses, angle, color_contour, thick):
        try:
            _img = img.copy()
            if radiuses[0] >= radiuses[1]:
                rds = (radiuses[0], int(radiuses[1]))
            else:
                rds = (radiuses[0], int(radiuses[1]))
            #cv2.circle(_img, center, radiuses[0], color_contour, thick) # отрисовка окружности радужки
            cv2.ellipse(_img, center, radiuses, 0, 0, 360, color_contour, thick)  # отрисовка эллипса радужки
            #cv2.rectangle(_img, box[0], box[1], color_contour, thick)
            return _img
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки радужки {err}')
            return img


    # ========= МАСКИ ==================================================================================================

    # отрисовка маски радужки
    def draw_iris_mask(self, img, center_iris, radiuses_iris, center_pupil, radiuses_pupil, angle, color):
        try:
            draw = img.copy()
            h, w = img.shape[:2]
            fon = np.zeros((h, w, 3), np.uint8)
            fon[:, :] = color
            draw_blend = cv2.addWeighted(fon, 0.9, draw, 0.3, 0.0)  # создаем кадр с полупрозрачным фоном
            mask = np.zeros((h, w), dtype=np.uint8)
            mask = cv2.ellipse(mask, center_iris, radiuses_iris, angle, 0, 360, (255,255,255), -1)
            mask = cv2.ellipse(mask, center_pupil, radiuses_pupil, angle, 0, 360, (0, 0, 0), -1)
            mask_blur = cv2.medianBlur(mask, 11)
            draw_blend[mask_blur > 0] = img[mask_blur > 0]
            draw_blend = cv2.ellipse(draw_blend, center_iris, radiuses_iris, angle, 0, 360, (255, 255, 0), 4)
            draw_blend = cv2.ellipse(draw_blend, center_pupil, radiuses_pupil, angle, 0, 360, (255, 255, 0), 4)
            l = 10
            x, y = center_pupil
            cv2.line(draw_blend, (x - l, y), (x + l, y), (255,0,0), 4)  # отрисовка горизонтальной линии центра зрачка
            cv2.line(draw_blend, (x, y - l), (x, y + l), (255,0,0), 4)  # отрисовка вертикальной линии центра зрачка
            return draw_blend
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки радужки {err}')
            return img

    # отрисовка маски зрачка
    def draw_pupil_mask(self, img, center, radiuses, angle, color):
        try:
            draw = img.copy()
            h, w = img.shape[:2]
            fon = np.zeros((h, w, 3), np.uint8)
            fon[:, :] = color
            draw_blend = cv2.addWeighted(fon, 0.9, draw, 0.3, 0.0)  # создаем кадр с полупрозрачным фоном
            mask = np.zeros((h, w), dtype=np.uint8)
            mask = cv2.ellipse(mask, center, radiuses, angle, 0, 360, (255, 255, 255), -1)
            mask_blur = cv2.medianBlur(mask, 11)
            draw_blend[mask_blur > 0] = img[mask_blur > 0]
            draw_blend = cv2.ellipse(draw_blend, center, radiuses, angle, 0, 360, (255, 255, 0), 4)
            l = 10
            x, y = center
            cv2.line(draw_blend, (x - l, y), (x + l, y), (255, 0, 0), 4)  # отрисовка горизонтальной линии центра зрачка
            cv2.line(draw_blend, (x, y - l), (x, y + l), (255, 0, 0), 4)  # отрисовка вертикальной линии центра зрачка
            return draw_blend
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки зрачка {err}')
            return img

    # отрисовка маски склеры
    def draw_sclera_mask(self, img_orig, mask, color):
        draw = img_orig.copy()  # копируем кадр
        h, w = img_orig.shape[:2]
        fon = np.zeros((h, w, 3), np.uint8)
        fon[:, :] = color
        draw_blend = cv2.addWeighted(fon, 0.9, draw, 0.3, 0.0)  # создаем кадр с полупрозрачным фоном
        #mask_blur = cv2.GaussianBlur(mask,(7,7),cv2.BORDER_DEFAULT)
        mask_blur = cv2.medianBlur(mask, 11)
        draw_blend[mask_blur > 0] = img_orig[mask_blur > 0]
        fon_mask = np.zeros((h, w, 1), np.uint8)
        fon_mask[:, :] = 0
        fon_white = np.zeros((h, w, 1), np.uint8)
        fon_white[:, :] = 255
        fon_mask[mask_blur[:,:,:1] > 0] = fon_white[mask_blur[:,:,:1] > 0]
        contours, hierarchy = cv2.findContours(fon_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        draw_blend = cv2.drawContours(draw_blend.copy(), contours, -1, (255, 255, 0), 3, cv2.LINE_AA, hierarchy, 4)
        return draw_blend

    # отрисовка маски радужки и зрачка
    def draw_iris_pupil_mask(self, img, center_iris, radiuses_iris, center_pupil, radiuses_pupil, angle, color):
        try:
            draw = img.copy()
            h, w = img.shape[:2]
            fon = np.zeros((h, w, 3), np.uint8)
            fon[:, :] = color
            draw_blend = cv2.addWeighted(fon, 0.9, draw, 0.3, 0.0)  # создаем кадр с полупрозрачным фоном
            mask = np.zeros((h, w), dtype=np.uint8)
            mask = cv2.ellipse(mask, center_iris, radiuses_iris, angle, 0, 360, (255, 255, 255), -1)
            mask = cv2.ellipse(mask, center_pupil, radiuses_pupil, angle, 0, 360, (255, 255, 255), -1)
            mask_blur = cv2.medianBlur(mask, 11)
            draw_blend[mask_blur > 0] = img[mask_blur > 0]
            draw_blend = cv2.ellipse(draw_blend, center_iris, radiuses_iris, angle, 0, 360, (255, 255, 0), 4)
            draw_blend = cv2.ellipse(draw_blend, center_pupil, radiuses_pupil, angle, 0, 360, (255, 255, 0), 4)
            l = 10
            x, y = center_pupil
            cv2.line(draw_blend, (x - l, y), (x + l, y), (255, 0, 0), 4)  # отрисовка горизонтальной линии центра зрачка
            cv2.line(draw_blend, (x, y - l), (x, y + l), (255, 0, 0), 4)  # отрисовка вертикальной линии центра зрачка
            return draw_blend
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки радужки и зрачка {err}')
            return img

    # отрисовка маски радужки и склеры
    def draw_iris_sclera_mask(self, img, center_iris, radiuses_iris, center_pupil, radiuses_pupil, mask_sclera, angle, color):
        try:
            draw = img.copy()
            h, w = img.shape[:2]
            fon = np.zeros((h, w, 3), np.uint8)
            fon[:, :] = color
            draw_blend = cv2.addWeighted(fon, 0.9, draw, 0.3, 0.0)  # создаем кадр с полупрозрачным фоном
            mask = np.zeros((h, w), dtype=np.uint8)
            mask = cv2.ellipse(mask, center_iris, radiuses_iris, angle, 0, 360, (255, 255, 255), -1)
            mask = cv2.ellipse(mask, center_pupil, radiuses_pupil, angle, 0, 360, (0, 0, 0), -1)
            mask_blur = cv2.medianBlur(mask, 11)

            mask_sclera_blur = cv2.medianBlur(mask_sclera, 11)
            draw_blend[mask_sclera_blur > 0] = img[mask_sclera_blur > 0]

            fon_mask = np.zeros((h, w, 1), np.uint8)
            fon_mask[:, :] = 0
            fon_white = np.zeros((h, w, 1), np.uint8)
            fon_white[:, :] = 255
            fon_mask[mask_sclera_blur[:, :, :1] > 0] = fon_white[mask_sclera_blur[:, :, :1] > 0]
            contours, hierarchy = cv2.findContours(fon_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
            draw_blend = cv2.drawContours(draw_blend.copy(), contours, -1, (255, 255, 0), 3, cv2.LINE_AA, hierarchy, 4)

            draw_blend[mask_blur > 0] = img[mask_blur > 0]
            draw_blend = cv2.ellipse(draw_blend, center_iris, radiuses_iris, angle, 0, 360, (255, 255, 0), 4)
            draw_blend = cv2.ellipse(draw_blend, center_pupil, radiuses_pupil, angle, 0, 360, (255, 255, 0), 4)
            l = 10
            x, y = center_pupil
            cv2.line(draw_blend, (x - l, y), (x + l, y), (255, 0, 0), 4)  # отрисовка горизонтальной линии центра зрачка
            cv2.line(draw_blend, (x, y - l), (x, y + l), (255, 0, 0), 4)  # отрисовка вертикальной линии центра зрачка
            return draw_blend
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки радужки и склеры {err}')
            return img

    # отрисовка маски зрачка и склеры
    def draw_pupil_sclera_mask(self, img, center_pupil, radiuses_pupil, mask_sclera, angle, color):
        try:
            draw = img.copy()
            h, w = img.shape[:2]
            fon = np.zeros((h, w, 3), np.uint8)
            fon[:, :] = color
            draw_blend = cv2.addWeighted(fon, 0.9, draw, 0.3, 0.0)  # создаем кадр с полупрозрачным фоном
            mask = np.zeros((h, w), dtype=np.uint8)
            mask = cv2.ellipse(mask, center_pupil, radiuses_pupil, angle, 0, 360, (255, 255, 255), -1)
            mask_blur = cv2.medianBlur(mask, 11)

            mask_sclera_blur = cv2.medianBlur(mask_sclera, 11)
            draw_blend[mask_sclera_blur > 0] = img[mask_sclera_blur > 0]

            fon_mask = np.zeros((h, w, 1), np.uint8)
            fon_mask[:, :] = 0
            fon_white = np.zeros((h, w, 1), np.uint8)
            fon_white[:, :] = 255
            fon_mask[mask_sclera_blur[:, :, :1] > 0] = fon_white[mask_sclera_blur[:, :, :1] > 0]
            contours, hierarchy = cv2.findContours(fon_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
            draw_blend = cv2.drawContours(draw_blend.copy(), contours, -1, (255, 255, 0), 3, cv2.LINE_AA, hierarchy, 4)

            draw_blend[mask_blur > 0] = img[mask_blur > 0]

            draw_blend = cv2.ellipse(draw_blend, center_pupil, radiuses_pupil, angle, 0, 360, (255, 255, 0), 4)
            l = 10
            x, y = center_pupil
            cv2.line(draw_blend, (x - l, y), (x + l, y), (255, 0, 0), 4)  # отрисовка горизонтальной линии центра зрачка
            cv2.line(draw_blend, (x, y - l), (x, y + l), (255, 0, 0), 4)  # отрисовка вертикальной линии центра зрачка
            return draw_blend
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки зрачка и склеры {err}')
            return img

    # отрисовка маски радужки, зрачка и склеры
    def draw_iris_pupil_sclera_mask(self, img, center_iris, radiuses_iris, center_pupil, radiuses_pupil, mask_sclera, angle, color):
        try:
            draw = img.copy()
            h, w = img.shape[:2]
            fon = np.zeros((h, w, 3), np.uint8)
            fon[:, :] = color
            draw_blend = cv2.addWeighted(fon, 0.9, draw, 0.3, 0.0)  # создаем кадр с полупрозрачным фоном
            mask = np.zeros((h, w), dtype=np.uint8)
            mask = cv2.ellipse(mask, center_iris, radiuses_iris, angle, 0, 360, (255, 255, 255), -1)
            mask = cv2.ellipse(mask, center_pupil, radiuses_pupil, angle, 0, 360, (255, 255, 255), -1)
            mask_blur = cv2.medianBlur(mask, 11)

            mask_sclera_blur = cv2.medianBlur(mask_sclera, 11)
            draw_blend[mask_sclera_blur > 0] = img[mask_sclera_blur > 0]

            fon_mask = np.zeros((h, w, 1), np.uint8)
            fon_mask[:, :] = 0
            fon_white = np.zeros((h, w, 1), np.uint8)
            fon_white[:, :] = 255
            msk = mask_sclera_blur[:, :, :1]
            fon_mask[msk > 0] = fon_white[msk > 0]
            contours, hierarchy = cv2.findContours(fon_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
            draw_blend = cv2.drawContours(draw_blend.copy(), contours, -1, (255, 255, 0), 3, cv2.LINE_AA, hierarchy, 4)

            draw_blend[mask_blur > 0] = img[mask_blur > 0]
            draw_blend = cv2.ellipse(draw_blend, center_iris, radiuses_iris, angle, 0, 360, (255, 255, 0), 4)
            draw_blend = cv2.ellipse(draw_blend, center_pupil, radiuses_pupil, angle, 0, 360, (255, 255, 0), 4)
            l = 10
            x, y = center_pupil
            cv2.line(draw_blend, (x - l, y), (x + l, y), (255, 0, 0), 4)  # отрисовка горизонтальной линии центра зрачка
            cv2.line(draw_blend, (x, y - l), (x, y + l), (255, 0, 0), 4)  # отрисовка вертикальной линии центра зрачка
            return draw_blend
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки радужки, зрачка и склеры {err}')
            return img

    # отрисовка маски сосудов
    def draw_vessels_mask(self, img_orig, mask, color):
        draw = img_orig.copy()  # копируем кадр
        h, w = img_orig.shape[:2]
        fon = np.zeros((h, w, 3), np.uint8)
        fon[:, :] = color
        draw_blend = cv2.addWeighted(fon, 0.9, draw, 0.3, 0.0)  # создаем кадр с полупрозрачным фоном
        draw_blend[mask > 0] = img_orig[mask > 0]
        #draw_blend = cv2.bitwise_and(draw_blend, draw_blend, mask=mask_blur)

        #fon_mask = np.zeros((h, w, 1), np.uint8)
        #fon_mask[:, :] = 0
        #fon_white = np.zeros((h, w, 1), np.uint8)
        #fon_white[:, :] = 255
        #fon_mask[mask > 0] = fon_white[mask > 0]
        #contours, hierarchy = cv2.findContours(fon_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        #draw_blend = cv2.drawContours(draw_blend.copy(), contours, -1, (255, 255, 255), 1, cv2.LINE_AA, hierarchy, 4)
        return draw_blend

    # отрисовка склеры
    def draw_sclera(self, img, mask, oppacity, color):
        try:
            _img = img.copy()
            background = np.zeros_like(_img)
            background[:] = color
            h, w = _img.shape[:2]
            color_mask = np.zeros((640, 640, 3), dtype=np.uint8)
            resized_mask = cv2.resize(mask, (640, 640), interpolation=cv2.INTER_NEAREST)
            color_mask[resized_mask > 0] = color
            color_mask = cv2.resize(color_mask, (w, h), interpolation=cv2.INTER_NEAREST)
            mask_resized = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
            background[mask_resized > 0] = _img.copy()[mask_resized > 0]
            return background
        except Exception as err:
            print(f'[ERROR]: Ошибка отрисовки склеры {err}')
            return img

    # отрисовка глазной щели
    def draw_eyelid(self, img, points, color_contour, thick):
        try:
            _img = img.copy()
            cv2.polylines(_img, [np.array(points, np.int32).reshape((-1, 1, 2))], True, color_contour, thick) # отрисовка глазной щели
            return _img
        except:
            return img





    # отрисовка  косоглазия
    def draw_strabismus(self, size, img_right_ir, img_left_ir, img_right_white, img_left_white):
        new_size = (int(size[0] // 2), int(size[1] // 2))
        _img = ImgProcessor.create_image(size, 3, (255, 255, 255))
        _img_1 = ImgProcessor.bgr_to_gray(ImgProcessor.clahe(ImgProcessor.resize_image(img_right_ir, new_size)))
        _img = ImgProcessor.insert_image(_img, _img_1, (0, 0))
        _img_2 = ImgProcessor.bgr_to_gray(ImgProcessor.clahe(ImgProcessor.resize_image(img_left_ir, new_size)))
        _img = ImgProcessor.insert_image(_img, _img_2, (new_size[0], 0))
        _img_3 = ImgProcessor.saturation(ImgProcessor.resize_image(img_right_white, new_size))
        _img = ImgProcessor.insert_image(_img, _img_3, (0, new_size[1]))
        _img_4 = ImgProcessor.saturation(ImgProcessor.resize_image(img_left_white, new_size))
        _img = ImgProcessor.insert_image(_img, _img_4, new_size)
        #_img = np.array(_img)
        return _img


    # ========= ПУПИЛЛОГРАММА ==========================================================================================

    # TODO: передавать параметры: картинка, размер, график, коридор, цвет, толщина
    # отрисовка realtime пупиллограммы
    def draw_graph(self, graph):
        self.k_y = 700  # коэффициент масштабирования по оси Y (больше коэффицинент -> более растянутый график)
        self.d_y = 20  # смещение по оси Y (больше смещение -> выше график)
        self.d_x = 20
        self.k_x = 0.39
        _img = np.zeros((600, 800, 3), dtype="uint8")
        cv2.line(_img, (20, 10), (20, 590), (255, 255, 0), 4)  # вертикальная ось
        cv2.line(_img, (10, 580), (790, 580), (255, 255, 0), 4)  # горизонтальная ось
        cv2.line(_img, (20, 600 - int(self.low * self.k_y + self.d_y)), (790, 600 - int(self.low * self.k_y + self.d_y)), (0, 0, 255), 4)  # max диаметр сужения
        cv2.line(_img, (20, 600 - int(self.hi * self.k_y + self.d_y)),  (790, 600 - int(self.hi * self.k_y + self.d_y)),  (0, 0, 255), 4)  # min конечный диаметр расширения
        if len(graph) > 0:
            gr = self.__graph_prepare(graph)
            cv2.polylines(_img, np.array([gr], np.int32), False, (255, 255, 255), 4)
        cv2.putText(_img, str(round(self.low * 10, 2)), (30, 600 - int(self.low * self.k_y + self.d_y - 30)), self.font, 0.8, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(_img, str(round(self.hi * 10, 2)), (30, 600 - int(self.hi * self.k_y + self.d_y - 30)), self.font, 0.8, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(_img, "Diameter [mm]", (30, 30), self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(_img, "Time", (700, 570), self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
        if len(graph) > 0:
            print(gr[-1])
            cv2.putText(_img, str(round(graph[-1][1]*10, 2)), (int(gr[-1][0]+10), int(gr[-1][1]-10)), self.font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
        return _img

    # преобразование realtime пупиллограммы
    def __graph_prepare(self, graph):
        _gr = []
        for g in graph:
            _gr.append((g[0]*self.k_x + self.d_x, 600 - (int(g[1] * self.k_y + self.d_y))))
        return _gr

    # установка возрастных норм
    def set_age_norm(self, norm):
        self.hi = norm['hi']
        self.low = norm['low']

    # отрисовка итоговой пупиллограммы
    def draw_pupillogram(self, graph: List[Tuple[float, float]], flash_time: float, norm: dict, eye: str, draw_params: dict) -> Image.Image:

        """Отрисовка графика пупиллограммы"""
        width, height = draw_params["size"]
        img = Image.new('RGB', (width, height), draw_params["bg_color"])
        draw = ImageDraw.Draw(img)

        # Находим границы данных
        times = [int(t*1000) for t, _ in graph]
        min_time, max_time = min(times), max(times)
        min_diameter, max_diameter = 0, 9

        # Добавляем отступы для осей
        margin = 80
        plot_width = width - 2 * margin
        plot_height = height - 2 * margin

        # Масштабируем координаты
        def scale_x(t):
            return margin + (t - min_time) / (max_time - min_time) * plot_width

        def scale_y(d):
            return height - margin - (d - min_diameter) / (max_diameter - min_diameter) * plot_height

        # рисуем сетку (горизонтали)
        for mm in range(1, 10):
            draw.line([(margin, scale_y(mm)), (width - margin, scale_y(mm))], fill=(100, 100, 100), width=0)
            font = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 30)
            draw.text((margin - 40, scale_y(mm) - 10), str(mm), fill=(100, 100, 100), font=font)

        # рисуем сетку (вертикали)
        for sec in range(0, 21):
            delta = plot_width // 20 * sec
            draw.line([(margin + delta, height - margin), (margin + delta, margin)], fill=(100, 100, 100), width=0)
            font = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 30)
            draw.text((margin + delta - 10, height - margin + 10), str(sec), fill=(100, 100, 100), font=font)

        # Рисуем оси
        draw.line([(margin, margin), (margin, height - margin)], fill=draw_params["axes_color"], width=8)
        draw.line([(margin, height - margin), (width - margin, height - margin)], fill=draw_params["axes_color"], width=8)

        # Рисуем линии возрастной нормы
        norm_y_min = scale_y(norm['min'])
        norm_y_max = scale_y(norm['max'])
        draw.line([(margin, norm_y_min), (width - margin, norm_y_min)], fill=draw_params["norm_color"], width=4)
        draw.line([(margin, norm_y_max), (width - margin, norm_y_max)], fill=draw_params["norm_color"], width=4)

        # Рисуем линию вспышки
        flash_x = scale_x(flash_time)
        draw.line([(flash_x, margin), (flash_x, height - margin)], fill=draw_params["flash_color"], width=2)

        # Рисуем график
        points = [(scale_x(int(t*1000)), scale_y(d)) for t, d in graph]
        for i in range(len(points) - 1):
            draw.line([points[i], points[i + 1]], fill=draw_params["graph_color"], width=8)

        # Добавляем подписи
        font = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 40)
        # Подписи осей
        draw.text((width - margin + 10, height - margin - 50), "t (с)", fill=draw_params["text_color"], font=font)
        draw.text((margin - 40, margin - 70), "d (мм)", fill=draw_params["text_color"], font=font)

        # Подпись глаза
        font = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 60)
        eye_text = "OD (правый глаз)" if eye == "right" else "OS (левый глаз)"
        draw.text((width - 560, margin - 80), f"{eye_text}", fill=draw_params["text_color"], font=font)
        _img = np.array(img)
        _img = cv2.cvtColor(_img, cv2.COLOR_RGB2BGR)
        return _img

    # отрисовка схожести графиков пупиллограмм
    def draw_pupillogram_similarity(self, pupillogram_right, pupillogram_left, flash_time, similarity, draw_params):
        t1, d1 = zip(*pupillogram_right)
        _t1 = [int(_t*1000) for _t in t1]
        t2, d2 = zip(*pupillogram_left)
        _t2 = [int(_t * 1000) for _t in t2]
        pupillogram_right = list(zip(_t1, d1))
        pupillogram_left = list(zip(_t2, d2))
        width, height = draw_params["size"]
        width = int(width // 1.25)
        height = int(height // 1.25)
        img = Image.new('RGB', (width, height), draw_params["bg_color"])
        draw = ImageDraw.Draw(img)

        # Находим границы данных
        graph = pupillogram_right if len(pupillogram_right) >= len(pupillogram_left) else pupillogram_left
        times = [t for t, _ in graph]
        min_time, max_time = min(times), max(times)
        min_diameter, max_diameter = 0, 9

        # Добавляем отступы для осей
        margin = 80
        plot_width = width - 2 * margin
        plot_height = height - 2 * margin

        # Масштабируем координаты
        def scale_x(t):
            return margin + (t - min_time) / (max_time - min_time) * plot_width

        def scale_y(d):
            return height - margin - (d - min_diameter) / (max_diameter - min_diameter) * plot_height

        # рисуем сетку (горизонтали)
        for mm in range(1, 10):
            draw.line([(margin, scale_y(mm)), (width - margin, scale_y(mm))], fill=(100, 100, 100), width=0)
            font = ImageFont.truetype(self.path_font, 30)
            draw.text((margin - 40, scale_y(mm) - 10), str(mm), fill=(100, 100, 100), font=font)

        # рисуем сетку (вертикали)
        for sec in range(0, 21):
            delta = plot_width // 20 * sec
            draw.line([(margin + delta, height - margin), (margin + delta, margin)], fill=(100, 100, 100), width=0)
            font = ImageFont.truetype(self.path_font, 30)
            draw.text((margin + delta - 10, height - margin + 10), str(sec), fill=(100, 100, 100), font=font)

        # Рисуем оси
        draw.line([(margin, margin), (margin, height - margin)], fill=draw_params["axes_color"], width=8)
        draw.line([(margin, height - margin), (width - margin, height - margin)], fill=draw_params["axes_color"], width=8)

        # Рисуем линию вспышки
        flash_x = scale_x(flash_time)
        draw.line([(flash_x, margin), (flash_x, height - margin)], fill=draw_params["flash_color"], width=2)

        def normalyze(p1, p2):
            # Преобразуем в numpy
            t1, d1 = zip(*p1)
            t2, d2 = zip(*p2)
            t1, d1 = np.array(t1), np.array(d1)
            t2, d2 = np.array(t2), np.array(d2)
            # Общий временной ряд
            t_min = max(t1.min(), t2.min())
            t_max = min(t1.max(), t2.max())
            t_common = np.arange(t_min, t_max + 1)
            # Интерполяция
            d1_common = np.interp(t_common, t1, d1)
            d2_common = np.interp(t_common, t2, d2)
            return t_common, d1_common, d2_common

        t_norm, d_norm_r, d_norm_l = normalyze(pupillogram_right, pupillogram_left)
        x = [scale_x(t) for t in t_norm]
        y1 = [scale_y(d) for d in d_norm_r]
        y2 = [scale_y(d) for d in d_norm_l]

        # Рисуем график
        for i in range(1, len(x)):
            # Заштриховать различие
            draw.line([(x[i], y1[i]), (x[i], y2[i])], fill=(255, 0, 0), width=2)
            draw.line([(x[i - 1], y1[i - 1]), (x[i], y1[i])], fill=draw_params["graph_color"], width=4)
            draw.line([(x[i - 1], y2[i - 1]), (x[i], y2[i])], fill=draw_params["opposite_color"], width=4)

        # Добавляем подписи
        font = ImageFont.truetype(self.path_font, 40)
        # Подписи осей
        draw.text((width - margin + 10, height - margin - 50), "t (с)", fill=draw_params["text_color"], font=font)
        draw.text((margin - 40, margin - 70), "d (мм)", fill=draw_params["text_color"], font=font)

        _width, _height = draw_params["size"]
        _img = Image.new('RGB', (_width, _height), (255, 255, 255))
        _draw = ImageDraw.Draw(_img)
        _img.paste(img, (0, _height - height))

        def print_similarity(analysis_results: Dict):
            """
            Выводит краткое резюме анализа.

            Args:
                analysis_results: Результаты анализа схожести
            """
            # Информация о данных
            data_info = analysis_results['data_info']
            _text = ""
            _text += f"ИНФОРМАЦИЯ О ДАННЫХ:\n"
            _text += f"● Длина OD: {data_info['length_pupilogram1']} точек\n"
            _text += f"● Длина OS: {data_info['length_pupilogram2']} точек\n"
            _text += f"● Шкала времени OD: {data_info['time_range_pupilogram1'][0]:.0f} - {data_info['time_range_pupilogram1'][1]:.0f} с\n"
            _text += f"● Шкала времени OS: {data_info['time_range_pupilogram2'][0]:.0f} - {data_info['time_range_pupilogram2'][1]:.0f} с\n"
            _text += f"● Среднее значение OD: {data_info['mean_pupilogram1']:.1f} мм\n"
            _text += f"● Среднее значение OS: {data_info['mean_pupilogram2']:.1f} мм\n"

            # Метрики схожести
            similarity_metrics = analysis_results['similarity_metrics']
            _text += f"\n\nМЕТРИКИ СХОЖЕСТИ:\n"
            _text += f"● Корреляция Пирсона: {similarity_metrics['pearson_correlation']:.4f}\n"
            _text += f"● Корреляция Спирмена: {similarity_metrics['spearman_correlation']:.4f}\n"
            _text += f"● Косинусное сходство: {similarity_metrics['cosine_similarity']:.4f}\n"
            _text += f"● SSIM: {similarity_metrics['ssim']:.4f}\n"
            _text += f"● R²: {similarity_metrics['r_squared']:.4f}\n"
            _text += f"● Спектральное сходство: {similarity_metrics['spectral_similarity']:.4f}\n"

            # Метрики различия
            difference_metrics = analysis_results['difference_metrics']
            _text += f"\n\nМЕТРИКИ РАЗЛИЧИЯ:\n"
            _text += f"● Евклидово расстояние: {difference_metrics['euclidean_distance']:.4f}\n"
            _text += f"● RMSE: {difference_metrics['rmse']:.4f}\n"
            _text += f"● MAE: {difference_metrics['mae']:.4f}\n"

            # Общие оценки
            overall_scores = analysis_results['overall_scores']
            _text += f"\n\nОБЩИЕ ОЦЕНКИ:\n"
            _text += f"● Оценка схожести: {overall_scores['similarity_score']:.4f}\n"
            _text += f"● Оценка различия: {overall_scores['difference_score']:.4f}\n"

            # Интерпретация
            similarity_score = overall_scores['similarity_score']
            if similarity_score > 0.8:
                interpretation = "Очень высокая схожесть"
            elif similarity_score > 0.6:
                interpretation = "Высокая схожесть"
            elif similarity_score > 0.4:
                interpretation = "Умеренная схожесть"
            elif similarity_score > 0.2:
                interpretation = "Низкая схожесть"
            else:
                interpretation = "Очень низкая схожесть"

            _text += f"\n\nИНТЕРПРЕТАЦИЯ:\n"
            _text += f"● {interpretation}"

            return _text

        font = ImageFont.truetype(self.path_font_bold, 36)
        _draw.text((370, 20), "СТЕПЕНЬ СХОЖЕСТИ ПУПИЛЛОГРАММ ПРАВОГО И ЛЕВОГО ГЛАЗ", font=font, fill=draw_params["bg_color"])
        font = ImageFont.truetype(self.path_font_italic, 36)
        _draw.text((20, 90), "Выраженная асимметрия между зрачковыми реакциями как правило указывает на органическую патологию.", font=font, fill=draw_params["bg_color"])
        _draw.text((20, 135), "При наркотическом опьянении (интоксикации) сохраняется высокая степень схожести!", font=font, fill=draw_params["bg_color"])
        font = ImageFont.truetype(self.path_font_bold, 24)
        _draw.text((20, 180), "Важно! Проводить обследование нужно до применения мидриатиков!", font=font, fill=(255, 0, 0))

        font = ImageFont.truetype(self.path_font, 22)
        _draw.text((width + 20, _height - height), print_similarity(similarity), fill=draw_params["bg_color"], font=font)

        _img = np.array(_img)
        _img = cv2.cvtColor(_img, cv2.COLOR_RGB2BGR)

        return _img

    # отрисовка динамика пупиллограмм
    def draw_pupillogram_dynamics(self, eye, pupillogram_actual, pupillogram_old, flash_time, draw_params):
        t1, d1 = zip(*pupillogram_actual)
        _t1 = [int(_t * 1000) for _t in t1]
        t2, d2 = zip(*pupillogram_old)
        _t2 = [int(_t * 1000) for _t in t2]
        pupillogram_right = list(zip(_t1, d1))
        pupillogram_left = list(zip(_t2, d2))
        width, height = draw_params["size"]
        width = int(width // 1.10)
        height = int(height // 1.10)
        img = Image.new('RGB', (width, height), draw_params["bg_color"])
        draw = ImageDraw.Draw(img)

        # Находим границы данных
        graph = pupillogram_actual if len(pupillogram_actual) >= len(pupillogram_old) else pupillogram_old
        times = [t for t, _ in graph]
        min_time, max_time = min(times), max(times)
        min_diameter, max_diameter = 0, 9

        # Добавляем отступы для осей
        margin = 80
        plot_width = width - 2 * margin
        plot_height = height - 2 * margin

        # Масштабируем координаты
        def scale_x(t):
            return margin + (t - min_time) / (max_time - min_time) * plot_width

        def scale_y(d):
            return height - margin - (d - min_diameter) / (max_diameter - min_diameter) * plot_height

        # рисуем сетку (горизонтали)
        for mm in range(1, 10):
            draw.line([(margin, scale_y(mm)), (width - margin, scale_y(mm))], fill=(100, 100, 100), width=0)
            font = ImageFont.truetype(self.path_font, 30)
            draw.text((margin - 40, scale_y(mm) - 10), str(mm), fill=(100, 100, 100), font=font)

        # рисуем сетку (вертикали)
        for sec in range(0, 21):
            delta = plot_width // 20 * sec
            draw.line([(margin + delta, height - margin), (margin + delta, margin)], fill=(100, 100, 100), width=0)
            font = ImageFont.truetype(self.path_font, 30)
            draw.text((margin + delta - 10, height - margin + 10), str(sec), fill=(100, 100, 100), font=font)

        # Рисуем оси
        draw.line([(margin, margin), (margin, height - margin)], fill=draw_params["axes_color"], width=8)
        draw.line([(margin, height - margin), (width - margin, height - margin)], fill=draw_params["axes_color"], width=8)

        # Рисуем линию вспышки
        flash_x = scale_x(flash_time)
        draw.line([(flash_x, margin), (flash_x, height - margin)], fill=draw_params["flash_color"], width=2)

        def normalyze(p1, p2):
            # Преобразуем в numpy
            t1, d1 = zip(*p1)
            t2, d2 = zip(*p2)
            t1, d1 = np.array(t1), np.array(d1)
            t2, d2 = np.array(t2), np.array(d2)
            # Общий временной ряд
            t_min = max(t1.min(), t2.min())
            t_max = min(t1.max(), t2.max())
            t_common = np.arange(t_min, t_max + 1)
            # Интерполяция
            d1_common = np.interp(t_common, t1, d1)
            d2_common = np.interp(t_common, t2, d2)
            return t_common, d1_common, d2_common

        t_norm, d_norm_r, d_norm_l = normalyze(pupillogram_actual, pupillogram_old)
        x = [scale_x(t) for t in t_norm]
        y1 = [scale_y(d) for d in d_norm_r]
        y2 = [scale_y(d) for d in d_norm_l]

        # Рисуем график
        for i in range(1, len(x)):
            # Заштриховать различие
            draw.line([(x[i], y1[i]), (x[i], y2[i])], fill=(255, 0, 0), width=2)
            draw.line([(x[i - 1], y1[i - 1]), (x[i], y1[i])], fill=draw_params["graph_color"], width=4)
            draw.line([(x[i - 1], y2[i - 1]), (x[i], y2[i])], fill=draw_params["opposite_color"], width=4)

        # Добавляем подписи
        font = ImageFont.truetype(self.path_font, 40)
        # Подписи осей
        draw.text((width - margin + 10, height - margin - 50), "t (с)", fill=draw_params["text_color"], font=font)
        draw.text((margin - 40, margin - 70), "d (мм)", fill=draw_params["text_color"], font=font)

        _width, _height = draw_params["size"]
        _img = Image.new('RGB', (_width, _height), (255, 255, 255))
        _draw = ImageDraw.Draw(_img)
        _img.paste(img, ((_width - width) // 2, _height - height))

        font = ImageFont.truetype(self.path_font_bold, 36)
        _header = "ДИНАМИКА ЗРАЧКОВЫХ РЕАКЦИЙ ПРАВОГО ГЛАЗА" if eye == 'right' else "ДИНАМИКА ПУПИЛЛОГРАММ ЛЕВОГО ГЛАЗА"
        _draw.text((480, 20), _header, font=font, fill=draw_params["bg_color"])
        _img = np.array(_img)
        _img = cv2.cvtColor(_img, cv2.COLOR_RGB2BGR)
        return _img

    # отрисовка глаз
    def draw_pupillogram_eyes(self, size, img_right_white, img_left_white, img_right_ir, img_left_ir):
        width = size[0]
        height = size[1]
        new_size = (int(width // 2), int(height // 2))
        img_right_white = ImgProcessor.resize_aspect(img_right_white, new_size, (255,255,255))
        img_left_white = ImgProcessor.resize_aspect(img_left_white, new_size, (255,255,255))
        img_right_ir = ImgProcessor.resize_aspect(img_right_ir, new_size, (255,255,255))
        img_left_ir = ImgProcessor.resize_aspect(img_left_ir, new_size, (255,255,255))
        _img = ImgProcessor.create_image(size, 3, (255, 255, 255))
        _img = ImgProcessor.insert_image(_img, img_right_white, (0, 0))
        _img = ImgProcessor.insert_image(_img, img_left_white, (new_size[0], 0))
        _img = ImgProcessor.insert_image(_img, img_right_ir, (0, new_size[1]))
        _img = ImgProcessor.insert_image(_img, img_left_ir, new_size)
        return _img

    # ========= ОДГ ====================================================================================================

    # отрисовка realtime графика ОДГ
    def draw_graph_odg(self, graph):
        self.k_y = 1  # коэффициент масштабирования по оси Y  (больше коэффицинент -> более растянутый график)
        self.d_y = 0  # смещение по оси Y (больше смещение -> выше график)
        self.d_x = 0
        self.k_x = 1
        size = (800, 600)
        h = size[1]
        w = size[0]
        R = 280
        center = (int(w/2), int(h/2))
        _img = np.zeros((h, w, 3), dtype="uint8")
        cv2.circle(_img, center, int(math.sin(math.radians(90)) * R), (20, 20, 20), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(85)) * R), (40, 40, 40), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(80)) * R), (40, 40, 40), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(75)) * R), (60, 60, 60), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(70)) * R), (60, 60, 60), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(65)) * R), (80, 80, 80), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(60)) * R), (80, 80, 80), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(55)) * R), (180, 180, 180), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(50)) * R), (180, 180, 180), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(45)) * R), (200, 200, 200), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(40)) * R), (200, 200, 200), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(35)) * R), (220, 220, 220), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(30)) * R), (220, 220, 220), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(25)) * R), (240, 240, 240), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(20)) * R), (240, 240, 240), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(15)) * R), (255, 255, 255), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(10)) * R), (255, 255, 255), 4)
        cv2.circle(_img, center, int(math.sin(math.radians(5)) * R), (255, 255, 255), 4)
        cv2.line(_img, (center[0], 20), (center[0], h - 20), (255, 255, 255), 4)  # вертикальная ось
        cv2.line(_img, (20, center[1]), (w - 20, center[1]), (255, 255, 255), 4)  # горизонтальная ось
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(45))), center[1] + int(R * math.sin(math.radians(45)))), (center[0] + int(R * math.sin(math.radians(45))), center[1] - int(R * math.sin(math.radians(45)))), (255, 255, 255), 4)
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(45))), center[1] - int(R * math.sin(math.radians(45)))), (center[0] + int(R * math.sin(math.radians(45))), center[1] + int(R * math.sin(math.radians(45)))), (255, 255, 255), 4)

        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(15))), center[1] - int(R * math.cos(math.radians(15)))), (center[0] + int(R * math.sin(math.radians(15))), center[1] + int(R * math.cos(math.radians(15)))), (255, 255, 255), 2)
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(30))), center[1] - int(R * math.cos(math.radians(30)))), (center[0] + int(R * math.sin(math.radians(30))), center[1] + int(R * math.cos(math.radians(30)))), (255, 255, 255), 2)
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(60))), center[1] - int(R * math.cos(math.radians(60)))), (center[0] + int(R * math.sin(math.radians(60))), center[1] + int(R * math.cos(math.radians(60)))), (255, 255, 255), 2)
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(75))), center[1] - int(R * math.cos(math.radians(75)))), (center[0] + int(R * math.sin(math.radians(75))), center[1] + int(R * math.cos(math.radians(75)))), (255, 255, 255), 2)
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(105))), center[1] - int(R * math.cos(math.radians(105)))), (center[0] + int(R * math.sin(math.radians(105))), center[1] + int(R * math.cos(math.radians(105)))), (255, 255, 255), 2)
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(120))), center[1] - int(R * math.cos(math.radians(120)))), (center[0] + int(R * math.sin(math.radians(120))), center[1] + int(R * math.cos(math.radians(120)))), (255, 255, 255), 2)
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(135))), center[1] - int(R * math.cos(math.radians(135)))), (center[0] + int(R * math.sin(math.radians(135))), center[1] + int(R * math.cos(math.radians(135)))), (255, 255, 255), 2)
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(150))), center[1] - int(R * math.cos(math.radians(150)))), (center[0] + int(R * math.sin(math.radians(150))), center[1] + int(R * math.cos(math.radians(150)))), (255, 255, 255), 2)
        cv2.line(_img, (center[0] - int(R * math.sin(math.radians(165))), center[1] - int(R * math.cos(math.radians(165)))), (center[0] + int(R * math.sin(math.radians(165))), center[1] + int(R * math.cos(math.radians(165)))), (255, 255, 255), 2)
        if len(graph) > 0:
            gr = self.__graph_odg_prepare(graph, size)
            cv2.polylines(_img, np.array([gr], np.int32), False, (0, 255, 255), 6)
            out = np.zeros((h, w, 1), np.uint8)
            cv2.polylines(out, np.array([gr], np.int32), False, 255, 1)
            im2 = 255 - out
            im3 = cv2.adaptiveThreshold(im2, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 11, 2)
            contours, hierarchy = cv2.findContours(im3, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours is not None:
                cv2.drawContours(_img, contours, -1, (0, 0, 255), 6, cv2.LINE_AA, hierarchy, 3)
        #cv2.putText(_img, "Y", (980, 30), self.font, 1.1, (0, 255, 255), 4, cv2.LINE_AA)
        #cv2.putText(_img, "X", (1880, 580), self.font, 1.1, (0, 255, 255), 4, cv2.LINE_AA)
        if len(graph) > 0:
            cv2.putText(_img, '(' + str(round(graph[-1][0], 0)) + ', ' + str(round(graph[-1][1], 0)) + ')', (gr[-1][0] + 10, gr[-1][1] - 10), self.font, 0.5, (0, 255, 255), 2, cv2.LINE_AA)
        return _img

    # отрисовка симметрии ОДГ
    def draw_odg_symmetry(self, img, graph, old_center, scale):
        _img = img.copy()
        h, w = img.shape[:2]
        center = (int(w / 2), int(h / 2))
        delta_center = (center[0] - old_center[0], center[1] - old_center[1])
        gr_1 = self.__graph_odg_centering(graph, delta_center)
        gr_2 = self.graph_odg_scaling(gr_1, scale, center)
        gr = self.__graph_odg_mirror_horizontal(gr_2, center)
        #gr = self.__graph_odg_prepare(graph, delta_center, scale)
        height, width = img.shape[:2]
        out = np.zeros((height, width, 1), np.uint8)
        cv2.polylines(out, np.array([gr], np.int32), False, 255, 1)
        im2 = 255 - out
        im3 = cv2.adaptiveThreshold(im2, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 11, 2)
        contours, hierarchy = cv2.findContours(im3, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours is not None:
            cv2.drawContours(_img, contours, -1, (255, 0, 0), 2, cv2.LINE_AA, hierarchy, 2)
        return _img

    # отцентровка и масштабирование изображения глаза под изображение графика
    def align_and_scale(self, image1, image2, circle1_center, circle2_center, scale_factor):
        """
        Отцентровывает и масштабирует второе изображение относительно первого,
        совмещая центры окружностей и масштабируя радиус второй окружности под радиус первой.

        Args:
            image1: первое изображение (numpy array)
            image2: второе изображение (numpy array)
            circle1_center: центр окружности на первом изображении (x, y)
            circle2_center: центр окружности на втором изображении (x, y)
            scale_factor: коэффициент масштабирования

        Returns:
            numpy array: второе изображение, отцентрованное и масштабированное
        """
        # Получаем размеры изображений
        h1, w1 = image1.shape[:2]
        h2, w2 = image2.shape[:2]

        # Масштабируем второе изображение
        new_width = int(w2 * scale_factor)
        new_height = int(h2 * scale_factor)
        scaled_image2 = cv2.resize(image2, (new_width, new_height))

        # Вычисляем смещение для центрирования
        # Центр первой окружности в координатах первого изображения
        center1_x, center1_y = circle1_center

        # Центр второй окружности в координатах масштабированного второго изображения
        center2_x = int(circle2_center[0] * scale_factor)
        center2_y = int(circle2_center[1] * scale_factor)

        # Вычисляем смещение для совмещения центров
        offset_x = center1_x - center2_x
        offset_y = center1_y - center2_y

        # Создаем матрицу трансформации для сдвига
        translation_matrix = np.float32([[1, 0, offset_x], [0, 1, offset_y]])

        # Применяем трансформацию
        translated_image2 = cv2.warpAffine(scaled_image2, translation_matrix, (w1, h1))

        return translated_image2

    # наложение полупрозрачного фона
    def get_alpha_image(self, img_graph, img_eye, center_graph, center_pupil, bg_color, mask_color, scale_graph, k_1, k_2):
        h, w = img_graph.shape[:2]
        d_w = w // 2
        d_h = h // 2
        min_s = min(h,w)
        draw = self.align_and_scale(img_graph, img_eye, center_graph, center_pupil, scale_graph)

        fon = np.zeros((h, w, 3), np.uint8)
        fon[:, :] = mask_color
        draw_blend = cv2.addWeighted(fon, k_1, draw, k_2, 0.0)  # создаем кадр с полупрозрачным фоном

        draw_blend_pil = Image.fromarray(draw_blend)
        img_with_mask = Image.new(mode="RGB", size=(w, h), color=bg_color)
        mask_im = Image.new("L", (w, h), 0)
        draw = ImageDraw.Draw(mask_im)
        draw.ellipse((d_w - int(0.4 * min_s), d_h - int(0.3 * min_s), d_w + int(0.4 * min_s), d_h + int(0.3 * min_s)), fill=255)
        mask_im_blur = mask_im.filter(ImageFilter.GaussianBlur(11))
        img_with_mask.paste(draw_blend_pil, (0, 0), mask_im_blur)
        draw_blend = np.array(img_with_mask)
        return draw_blend

    # зеркальное отражение графика ОДГ по горизонтали (относительно вертикальной оси)
    def __graph_odg_mirror_horizontal(self, graph, center=(960, 540)):
        _gr = []
        for g in graph:
            delta = center[0] - g[0]
            if delta > 0:  # слева
                _gr.append((center[0] + abs(delta), g[1]))
            if delta < 0:
                _gr.append((center[0] - abs(delta), g[1]))
        return _gr

    # масштабирование графика ОДГ
    def graph_odg_scaling(self, graph, scale, center=(960, 540)):
        k_y = scale  # коэффициент масштабирования по оси Y  (больше коэффицинент -> более растянутый график)
        k_x = scale
        _gr = []
        for g in graph:
            if g[0] <= center[0] and g[1] <= center[1]: # слева сверху
                _gr.append((int(center[0] - (center[0] - g[0]) * k_x), int(center[1] - (center[1] - g[1]) * k_y)))
            if g[0] <= center[0] and g[1] > center[1]: # слева снизу
                _gr.append((int(center[0] - (center[0] - g[0]) * k_x), int(center[1] + (g[1] - center[1]) * k_y)))
            if g[0] > center[0] and g[1] <= center[1]: # справа сверху
                _gr.append((int(center[0] + (g[0] - center[0]) * k_x), int(center[1] - (center[1] - g[1]) * k_y)))
            if g[0] > center[0] and g[1] > center[1]: # справа снизу
                _gr.append((int(center[0] + (g[0] - center[0]) * k_x), int(center[1] + (g[1] - center[1]) * k_y)))
        return _gr

    # центрование графика ОДГ
    def __graph_odg_centering(self, graph, delta_center=(0,0)):
        d_y = delta_center[1]  # смещение по оси Y (больше смещение -> выше график)
        d_x = delta_center[0]
        _gr = []
        for g in graph:
            gx = g[0] + d_x
            gy = g[1] + d_y
            _gr.append((gx, gy))
        return _gr

    # преобразование графика ОДГ (центрование и масштабирование)
    def __graph_odg_prepare(self, graph, size, delta_center=(0,0), scale=1):
        k_y = scale  # коэффициент масштабирования по оси Y  (больше коэффицинент -> более растянутый график)
        d_y = delta_center[1]  # смещение по оси Y (больше смещение -> выше график)
        d_x = delta_center[0]
        k_x = scale
        _gr = []
        d_w = int(size[0] / 2)
        d_h = int(size[1] / 2)
        for g in graph:
            gx = g[0] + d_x
            gy = g[1] + d_y
            if gx <= d_w and gy <= d_h:
                _gr.append((int(d_w - (d_w - gx) * k_x), int(d_h - (d_h - gy) * k_y))) #
            if gx <= d_w and gy > d_h:
                _gr.append((int(d_w - (d_w - gx) * k_x), int(d_h + (gy - d_h) * k_y))) #
            if gx > d_w and gy <= d_h:
                _gr.append((int(d_w + (gx - d_w) * k_x), int(d_h - (d_h - gy) * k_y))) #
            if gx > d_w and gy > d_h:
                _gr.append((int(d_w + (gx - d_w) * k_x), int(d_h + (gy - d_h) * k_y))) #
        return _gr

    # отрисовка итогового графика ОДГ
    def draw_result_graph_odg(self, img, graph, eye, eye_center, ratio_img, draw_params, odg_norm, odg_fact, azimuths, arcs, assims, dinamics):

        DIRECTION_ANGLES_RIGHT = {
            "внутрь": (0, 22),
            "внутрь-вверх": (45, 23),
            "вверх": (90, 22),
            "наружу-вверх": (135, 23),
            "наружу": (180, 22),
            "наружу-вниз": (225, 23),
            "вниз": (270, 22),
            "внутрь-вниз": (315, 23)
        }
        DIRECTION_ANGLES_LEFT = {
            "наружу": (0, 22),
            "наружу-вверх": (45, 23),
            "вверх": (90, 22),
            "внутрь-вверх": (135, 23),
            "внутрь": (180, 22),
            "внутрь-вниз": (225, 23),
            "вниз": (270, 22),
            "наружу-вниз": (315, 23)
        }
        EYE_DIAMETER = 23.0  # диаметр глазного яблока в мм
        LIST_DIRECTIONS = DIRECTION_ANGLES_RIGHT if eye == 'right' else DIRECTION_ANGLES_LEFT
        ODG_NORM = odg_norm

        width, height = draw_params['size']  # ширина и высота формируемого изображения графика
        min_size = min(width, height)  # минимальный размер формируемого изображения графика
        center = (width // 2, height // 2)  # координаты центра формируемого изображения графика
        R = min_size * draw_params['radius_percent'] // 100  # радиус координатной окружности
        ratio_graph = R / (EYE_DIAMETER / 2)  # количество пикселей на миллиметр в формируемом изображении графика

        scale_graph = ratio_graph / ratio_img  # коэффициент масштабирования графика
        print(f'scale={scale_graph}')
        h_img, w_img = img.shape[:2]  # высота и ширина изображения глаза
        min_size_img = min(w_img, h_img)  # минимальный размер изображения глаза
        delta_center = (center[0] - eye_center[0], center[1] - eye_center[1])  # величина смещения центра глаза к центру формируемого изображения графика
        scale_img = min_size / min_size_img  # коэффициент масштабирования изображения глаза

        # обрабатываем изображение глаза ===============================================================================
        _img = np.zeros((height, width, 3), dtype="uint8")
        _img[:, :, :] = draw_params['bg_color']
        if not img is None:
            # накладываем полупрозрачную маску (k_1 - уровень цвета маски, k_2 - уровень прозрачности)
            _img = self.get_alpha_image(_img, img.copy(), center, eye_center, draw_params['bg_color'],
                                        draw_params['mask_color'], scale_graph, 0.05, 0.99)

        # график нормы =================================================================================================
        mask_sectors = np.zeros((height, width, 3), dtype=np.uint8)
        mask_sectors[:, :, :] = draw_params['bg_color']
        for i, (direction_norm, angle) in enumerate(ODG_NORM.items()):
            for j, (direction, (base_angle, half_range)) in enumerate(LIST_DIRECTIONS.items()):
                if direction_norm == direction:
                    # Вычисляем углы сектора
                    start_angle = math.radians(base_angle - half_range)
                    end_angle = math.radians(base_angle + half_range)
                    _r = int(R * math.sin(math.radians(angle)))
                    if i % 2 == 0:
                        sector_color = (255, 255, 255)
                        cv2.ellipse(mask_sectors, center, (R, R), 0, math.degrees(start_angle),
                                    math.degrees(end_angle), sector_color, -1)
                        cv2.ellipse(mask_sectors, center, (_r, _r), 0, math.degrees(start_angle),
                                    math.degrees(end_angle), draw_params['norm_color'], -1)
                    else:
                        cv2.ellipse(mask_sectors, center, (_r, _r), 0, math.degrees(start_angle),
                                    math.degrees(end_angle), draw_params['norm_color'], -1)
        _img = cv2.addWeighted(mask_sectors, 0.3, _img, 1.0, 0.0)  # создаем кадр с полупрозрачным фоном
        for i, (direction_norm, angle) in enumerate(ODG_NORM.items()):
            for j, (direction, (base_angle, half_range)) in enumerate(LIST_DIRECTIONS.items()):
                if direction_norm == direction:
                    start_angle = math.radians(base_angle - half_range)
                    end_angle = math.radians(base_angle + half_range)
                    _r = int(R * math.sin(math.radians(angle)))
                    cv2.ellipse(_img, center, (_r, _r), 0, math.degrees(start_angle), math.degrees(end_angle),
                                draw_params['norm_color'], 4)
                    end_x = center[0] + int(_r * math.cos(math.radians(base_angle + half_range)))
                    end_y = center[1] + int(_r * math.sin(math.radians(base_angle + half_range)))

                    cv2.line(_img, (center[0], center[1]), (end_x, end_y), draw_params['norm_color'], 1)
                    # pts.append((end_x, end_y))
                    end_x = center[0] + int(_r * math.cos(math.radians(base_angle - half_range)))
                    end_y = center[1] + int(_r * math.sin(math.radians(base_angle - half_range)))
                    cv2.line(_img, (center[0], center[1]), (end_x, end_y), draw_params['norm_color'], 1)

        # лучи =========================================================================================================
        for i, (direction, (base_angle, half_range)) in enumerate(LIST_DIRECTIONS.items()):
            # Рисуем луч
            # end_x = center[0] + int(R * math.cos(math.radians(base_angle)))
            # end_y = center[1] + int(R * math.sin(math.radians(base_angle)))
            # cv2.line(_img, center, (end_x, end_y), draw_params['axes_color'], 2)
            end_x = center[0] + int(R * math.cos(math.radians(base_angle + half_range)))
            end_y = center[1] + int(R * math.sin(math.radians(base_angle + half_range)))
            cv2.line(_img, center, (end_x, end_y), draw_params['axes_color'], 2)

        # окружности ===================================================================================================
        for i, angle in enumerate(range(5, 91, 5)):
            radius = int(R * math.sin(math.radians(angle)))
            if (angle % 10 == 0):
                color = tuple(x + 20 * (i // 2) for x in draw_params['grid_color'])
            else:
                if (i > 0):
                    color = tuple(x + 20 * (i // 2 - 1) for x in draw_params['grid_color'])
                else:
                    color = draw_params['grid_color']
            cv2.circle(_img, center, radius, color, 1)

        # оси X и Y =================================================================================================
        cv2.line(_img, (center[0], center[1] - R), (center[0], center[1] + R), (100, 100, 100), 1)  # вертикальная ось
        cv2.line(_img, (center[0] - R, center[1]), (center[0] + R, center[1]), (100, 100, 100), 1)  # горизонтальная ось

        # текущий график ===============================================================================================
        if graph is not None:
            if len(graph) > 1:
                gr = self.__graph_odg_prepare(graph, draw_params['size'], delta_center, scale_graph)
                out = np.zeros((height, width, 1), np.uint8)
                cv2.polylines(out, np.array([gr], np.int32), False, 255, 1)
                im2 = 255 - out
                im3 = cv2.adaptiveThreshold(im2, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 11, 2)
                contours, hierarchy = cv2.findContours(im3, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if contours is not None:
                    cv2.drawContours(_img, contours, -1, draw_params['graph_color'], 4, cv2.LINE_AA, hierarchy, 2)

        # точки максимальных значений
        for dir_az, az in azimuths.items():
            for dir_angle, angle in odg_fact.items():
                if dir_az == dir_angle:
                    # print(f'{dir_az}: az={az}, dist={abs(math.sin(math.radians(angle)) * EYE_DIAMETER / 2)}')
                    if az >= 0 and az <= 90:
                        az_x = center[0] + abs(int(math.cos(math.radians(az)) * math.sin(
                            math.radians(angle)) * EYE_DIAMETER / 2 * ratio_img * scale_graph))
                        az_y = center[1] - abs(int(math.sin(math.radians(az)) * math.sin(
                            math.radians(angle)) * EYE_DIAMETER / 2 * ratio_img * scale_graph))
                    if az > 90 and az <= 180:
                        az_x = center[0] - abs(int(math.cos(math.radians(az)) * math.sin(
                            math.radians(angle)) * EYE_DIAMETER / 2 * ratio_img * scale_graph))
                        az_y = center[1] - abs(int(math.sin(math.radians(az)) * math.sin(
                            math.radians(angle)) * EYE_DIAMETER / 2 * ratio_img * scale_graph))
                    if az > 180 and az <= 270:
                        az_x = center[0] - abs(int(math.cos(math.radians(az)) * math.sin(
                            math.radians(angle)) * EYE_DIAMETER / 2 * ratio_img * scale_graph))
                        az_y = center[1] + abs(int(math.sin(math.radians(az)) * math.sin(
                            math.radians(angle)) * EYE_DIAMETER / 2 * ratio_img * scale_graph))
                    if az > 270 and az < 360:
                        az_x = center[0] + abs(int(math.cos(math.radians(az)) * math.sin(
                            math.radians(angle)) * EYE_DIAMETER / 2 * ratio_img * scale_graph))
                        az_y = center[1] + abs(int(math.sin(math.radians(az)) * math.sin(
                            math.radians(angle)) * EYE_DIAMETER / 2 * ratio_img * scale_graph))
                    az_center = (az_x, az_y)
                    cv2.circle(_img, az_center, 8, (0, 0, 0), -1)
                    cv2.circle(_img, az_center, 8, (255, 255, 0), 2)
        cv2.circle(_img, (1600, 230), 8, (255, 255, 0), 2)

        #
        img_image = Image.fromarray(_img)
        img_text = ImageDraw.Draw(img_image)

        # надписи направлений взгляда ==================================================================================
        self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 26)
        for i, (direction, (base_angle, half_range)) in enumerate(LIST_DIRECTIONS.items()):
            if direction == 'наружу':
                d_x = -105 if eye == 'right' else 20
                d_y = -16
            if direction == 'наружу-вверх':
                d_x = -178 if eye == 'right' else 15
                d_y = -40
            if direction == 'наружу-вниз':
                d_x = -168 if eye == 'right' else 20
                d_y = 7
            if direction == 'внутрь':
                d_x = 20 if eye == 'right' else -100
                d_y = -16
            if direction == 'внутрь-вверх':
                d_x = 20 if eye == 'right' else -178
                d_y = -40
            if direction == 'внутрь-вниз':
                d_x = 15 if eye == 'right' else -165
                d_y = 7
            if direction == 'вниз':
                d_x = -27
                d_y = 10
            if direction == 'вверх':
                d_x = -35
                d_y = -45
            end_x = center[0] + int(R * math.cos(math.radians(base_angle))) + d_x
            end_y = center[1] + int(R * math.sin(math.radians(base_angle + 180))) + d_y
            img_text.text((end_x, end_y), direction, font=self.font_pil, fill=draw_params['text_color'])

        # надписи сетки (градусы и мм) =================================================================================
        self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 14)
        for i, angle in enumerate(range(5, 61, 5)):
            img_text.text((center[0] + 5, center[1] - int(math.sin(math.radians(angle)) * R) - 15),
                          f'{str(angle)}°', font=self.font_pil, fill=draw_params['bg_color'])
            #img_text.text((center[0] - 25, center[1] - int(math.sin(math.radians(angle)) * R) - 15), f'{str(round(math.sin(math.radians(angle)) * R / ratio_graph, 1))}', font=self.font_pil, fill=(255, 0, 0))
            img_text.text((center[0] + 5, center[1] + int(math.sin(math.radians(angle)) * R) + 0), f'{str(angle)}°',
                          font=self.font_pil, fill=draw_params['bg_color'])
            #img_text.text((center[0] - 25, center[1] + int(math.sin(math.radians(angle)) * R) + 0), f'{str(round(math.sin(math.radians(angle)) * R / ratio_graph, 1))}', font=self.font_pil, fill=(255, 0, 0))
            img_text.text((center[0] + int(math.sin(math.radians(angle)) * R) + 1, center[1] + 1), f'{str(angle)}°',
                          font=self.font_pil, fill=draw_params['bg_color'])
            img_text.text((center[0] + int(math.sin(math.radians(angle)) * R) + 1, center[1] - 16), f'{str(round(math.sin(math.radians(angle)) * R / ratio_graph, 1))}', font=self.font_pil, fill=(255, 0, 0))
            img_text.text((center[0] - int(math.sin(math.radians(angle)) * R) - 20, center[1] + 1),
                          f'{str(angle)}°', font=self.font_pil, fill=draw_params['bg_color'])
            # img_text.text((center[0] - int(math.sin(math.radians(angle)) * R) - 22, center[1] - 16), f'{str(round(math.sin(math.radians(angle)) * R / ratio_graph, 1))}', font=self.font_pil, fill=(255, 0, 0))

        # легенда 1 ====================================================================================================
        self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 24)
        if eye == 'right':
            img_text.text((1590, 60), 'OD (ПРАВЫЙ ГЛАЗ)', font=self.font_pil, fill=draw_params['text_color'])
            self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 20)
            img_text.text((1635, 100), 'Текущий график OD', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((1635, 130), 'Текущий график OS', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((1635, 160), 'Предыдущий график OD', font=self.font_pil, fill=draw_params['text_color'])
        else:
            img_text.text((1590, 60), 'OS (ЛЕВЫЙ ГЛАЗ)', font=self.font_pil, fill=draw_params['text_color'])
            self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 20)
            img_text.text((1635, 100), 'Текущий график OS', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((1635, 130), 'Текущий график OD', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((1635, 160), 'Предыдущий график OS', font=self.font_pil, fill=draw_params['text_color'])
        img_text.text((1635, 190), 'Норма', font=self.font_pil, fill=draw_params['text_color'])
        img_text.text((1624, 220), '- Точки максимума', font=self.font_pil, fill=draw_params['text_color'])
        img_text.text((1624, 250), '- Градусы', font=self.font_pil, fill=draw_params['text_color'])
        img_text.text((1590, 220), '', font=self.font_pil, fill=(255, 0, 0))  # 1605 1590
        img_text.text((1593, 250), '5°', font=self.font_pil, fill=draw_params['text_color'])
        img_text.line((1590, 110, 1625, 110), draw_params['graph_color'], 6)
        img_text.line((1590, 140, 1625, 140), draw_params['opposite_color'], 6)
        img_text.line((1590, 170, 1625, 170), draw_params['old_color'], 6)
        img_text.line((1590, 200, 1625, 200), draw_params['norm_color'], 6)

        # легенда 2 ====================================================================================================
        try:
            x_1 = 30
            self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 20)
            img_text.text((x_1, 60), 'НАПРАВЛЕНИЕ', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, 100), 'внутрь:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, 130), 'внутрь-вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, 160), 'вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, 190), 'наружу-вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, 220), 'наружу:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, 250), 'наружу-вниз:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, 280), 'вниз:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, 310), 'внутрь-вниз:', font=self.font_pil, fill=draw_params['text_color'])
            d_x = 190
            x_2 = x_1 + d_x
            img_text.text((x_2 - 16, 60), 'НОРМА', font=self.font_pil, fill=draw_params['norm_color'])
            img_text.text((x_2, 100), f'{ODG_NORM["внутрь"]}°', font=self.font_pil, fill=draw_params['norm_color'])
            img_text.text((x_2, 130), f'{ODG_NORM["внутрь-вверх"]}°', font=self.font_pil, fill=draw_params['norm_color'])
            img_text.text((x_2, 160), f'{ODG_NORM["вверх"]}°', font=self.font_pil, fill=draw_params['norm_color'])
            img_text.text((x_2, 190), f'{ODG_NORM["наружу-вверх"]}°', font=self.font_pil, fill=draw_params['norm_color'])
            img_text.text((x_2, 220), f'{ODG_NORM["наружу"]}°', font=self.font_pil, fill=draw_params['norm_color'])
            img_text.text((x_2, 250), f'{ODG_NORM["наружу-вниз"]}°', font=self.font_pil, fill=draw_params['norm_color'])
            img_text.text((x_2, 280), f'{ODG_NORM["вниз"]}°', font=self.font_pil, fill=draw_params['norm_color'])
            img_text.text((x_2, 310), f'{ODG_NORM["внутрь-вниз"]}°', font=self.font_pil, fill=draw_params['norm_color'])
            d_x = 90
            x_3 = x_2 + d_x
            img_text.text((x_3, 60), 'ФАКТ', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, 100), f'{round(odg_fact["внутрь"], 1)}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, 130), f'{round(odg_fact["внутрь-вверх"], 1)}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, 160), f'{round(odg_fact["вверх"], 1)}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, 190), f'{round(odg_fact["наружу-вверх"], 1)}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, 220), f'{round(odg_fact["наружу"], 1)}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, 250), f'{round(odg_fact["наружу-вниз"], 1)}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, 280), f'{round(odg_fact["вниз"], 1)}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, 310), f'{round(odg_fact["внутрь-вниз"], 1)}°', font=self.font_pil, fill=draw_params['mask_color'])

            x_1 = 30
            y_1 = 770
            d_y = 30
            self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 20)
            img_text.text((x_1, y_1 - 40), 'НАПРАВЛЕНИЕ', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1), 'внутрь:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 1 * d_y), 'внутрь-вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 2 * d_y), 'вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 3 * d_y), 'наружу-вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 4 * d_y), 'наружу:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 5 * d_y), 'наружу-вниз:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 6 * d_y), 'вниз:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 7 * d_y), 'внутрь-вниз:', font=self.font_pil, fill=draw_params['text_color'])
            d_x = 190
            x_2 = x_1 + d_x
            img_text.text((x_2 - 16, y_1 - 40), 'АЗИМУТ', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1), f'{int(azimuths["внутрь"])}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 1 * d_y), f'{int(azimuths["внутрь-вверх"])}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 2 * d_y), f'{int(azimuths["вверх"])}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 3 * d_y), f'{int(azimuths["наружу-вверх"])}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 4 * d_y), f'{int(azimuths["наружу"])}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 5 * d_y), f'{int(azimuths["наружу-вниз"])}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 6 * d_y), f'{int(azimuths["вниз"])}°', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 7 * d_y), f'{int(azimuths["внутрь-вниз"])}°', font=self.font_pil, fill=draw_params['mask_color'])
            d_x = 90
            x_3 = x_2 + d_x
            img_text.text((x_3, y_1 - 40), 'ДУГА', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, y_1), f'{round(arcs["внутрь"], 1)} мм', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, y_1 + 1 * d_y), f'{round(arcs["внутрь-вверх"], 1)}мм', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, y_1 + 2 * d_y), f'{round(arcs["вверх"], 1)} мм', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, y_1 + 3 * d_y), f'{round(arcs["наружу-вверх"], 1)} мм', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, y_1 + 4 * d_y), f'{round(arcs["наружу"], 1)} мм', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, y_1 + 5 * d_y), f'{round(arcs["наружу-вниз"], 1)} мм', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, y_1 + 6 * d_y), f'{round(arcs["вниз"], 1)} мм', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_3, y_1 + 7 * d_y), f'{round(arcs["внутрь-вниз"], 1)} мм', font=self.font_pil, fill=draw_params['mask_color'])

            x_1 = 1590
            y_1 = 400
            d_y = 30
            self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 20)
            img_text.text((x_1, y_1 - 40), 'НАПРАВЛЕНИЕ', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1), 'внутрь:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 1 * d_y), 'внутрь-вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 2 * d_y), 'вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 3 * d_y), 'наружу-вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 4 * d_y), 'наружу:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 5 * d_y), 'наружу-вниз:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 6 * d_y), 'вниз:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 7 * d_y), 'внутрь-вниз:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 8 * d_y), 'общая:', font=self.font_pil, fill=draw_params['text_color'])
            d_x = 190
            x_2 = x_1 + d_x
            img_text.text((x_2 - 16, y_1 - 40), 'АСИММЕТРИЯ', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1), f'{int(assims["внутрь"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 1 * d_y), f'{int(assims["внутрь-вверх"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 2 * d_y), f'{int(assims["вверх"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 3 * d_y), f'{int(assims["наружу-вверх"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 4 * d_y), f'{int(assims["наружу"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 5 * d_y), f'{int(assims["наружу-вниз"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 6 * d_y), f'{int(assims["вниз"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 7 * d_y), f'{int(assims["внутрь-вниз"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 8 * d_y), f'{int(assims["total"])}%', font=self.font_pil, fill=draw_params['mask_color'])

            x_1 = 1590
            y_1 = 770
            d_y = 30
            self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), 20)
            img_text.text((x_1, y_1 - 40), 'НАПРАВЛЕНИЕ', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1), 'внутрь:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 1 * d_y), 'внутрь-вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 2 * d_y), 'вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 3 * d_y), 'наружу-вверх:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 4 * d_y), 'наружу:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 5 * d_y), 'наружу-вниз:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 6 * d_y), 'вниз:', font=self.font_pil, fill=draw_params['text_color'])
            img_text.text((x_1, y_1 + 7 * d_y), 'внутрь-вниз:', font=self.font_pil, fill=draw_params['text_color'])
            d_x = 190
            x_2 = x_1 + d_x
            img_text.text((x_2 - 16, y_1 - 40), 'ДИНАМИКА', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1), f'{int(dinamics["внутрь"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 1 * d_y), f'{int(dinamics["внутрь-вверх"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 2 * d_y), f'{int(dinamics["вверх"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 3 * d_y), f'{int(dinamics["наружу-вверх"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 4 * d_y), f'{int(dinamics["наружу"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 5 * d_y), f'{int(dinamics["наружу-вниз"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 6 * d_y), f'{int(dinamics["вниз"])}%', font=self.font_pil, fill=draw_params['mask_color'])
            img_text.text((x_2, y_1 + 7 * d_y), f'{int(dinamics["внутрь-вниз"])}%', font=self.font_pil, fill=draw_params['mask_color'])
        except Exception as err:
            print(f'[ERROR]: ошибка отрисовки легенды ОДГ')
        _img = np.array(img_image)
        _img = cv2.cvtColor(_img, cv2.COLOR_RGB2BGR)
        return _img

    # ========= РИСОВАНИЕ МЫШКОЙ =======================================================================================

    # рисование наклонных прямоугольников на глазной щели
    def drawing(self, img, mode, start_point, end_point, obb_1_point=None, obb_2_point=None, obb_3_point=None, obb_4_point=None, center=None):
        _img = img.copy()
        if mode == 'obb_1':
            cv2.line(_img, start_point, end_point, (255, 0, 0), 2)
            cv2.line(_img, start_point, obb_1_point, (255, 255, 0), 2)
            cv2.line(_img, end_point, obb_2_point, (255, 255, 0), 2)
            cv2.line(_img, obb_1_point, obb_2_point, (255, 255, 0), 2)
        if mode == 'obb_2':
            cv2.line(_img, start_point, end_point, (255, 0, 0), 2)
            cv2.line(_img, obb_3_point, obb_1_point, (255, 255, 0), 2)
            cv2.line(_img, obb_4_point, obb_2_point, (255, 255, 0), 2)
            cv2.line(_img, obb_1_point, obb_2_point, (255, 255, 0), 2)
            cv2.line(_img, obb_3_point, obb_4_point, (255, 255, 0), 2)
        if mode == 'end':
            if obb_3_point[0] <= obb_4_point[0]:
                cv2.line(_img, (obb_3_point[0], obb_3_point[1]+20), (obb_3_point[0], obb_1_point[1]-20), (0, 0, 255), 3) # вертикаль
                cv2.line(_img, (obb_3_point[0], obb_1_point[1] - 20), (obb_3_point[0] - 10, obb_1_point[1]), (0, 0, 255), 3)
                cv2.line(_img, (obb_3_point[0], obb_1_point[1] - 20), (obb_3_point[0] + 10, obb_1_point[1]), (0, 0, 255), 3)
                cv2.line(_img, (obb_3_point[0]-20, obb_3_point[1]), (obb_2_point[0]+20, obb_3_point[1]), (0, 0, 255), 3) # горизонталь
                cv2.line(_img, (obb_2_point[0] + 20, obb_3_point[1]), (obb_2_point[0], obb_3_point[1] - 10), (0, 0, 255), 3)
                cv2.line(_img, (obb_2_point[0] + 20, obb_3_point[1]), (obb_2_point[0], obb_3_point[1] + 10), (0, 0, 255), 3)
            else:
                cv2.line(_img, (obb_4_point[0], obb_4_point[1] + 20), (obb_4_point[0], obb_2_point[1] - 20), (0, 0, 255), 3)
                cv2.line(_img, (obb_4_point[0], obb_2_point[1] - 20), (obb_4_point[0] - 10, obb_2_point[1]), (0, 0, 255), 3)
                cv2.line(_img, (obb_4_point[0], obb_2_point[1] - 20), (obb_4_point[0] + 10, obb_2_point[1]), (0, 0, 255), 3)
                cv2.line(_img, (obb_4_point[0] - 20, obb_4_point[1]), (obb_1_point[0] + 20, obb_4_point[1]), (0, 0, 255), 3)
                cv2.line(_img, (obb_1_point[0] + 20, obb_4_point[1]), (obb_1_point[0], obb_4_point[1] - 10), (0, 0, 255), 3)
                cv2.line(_img, (obb_1_point[0] + 20, obb_4_point[1]), (obb_1_point[0], obb_4_point[1] + 10), (0, 0, 255), 3)
            cv2.line(_img, start_point, end_point, (255, 0, 0), 2)
            cv2.line(_img, obb_3_point, obb_1_point, (255, 255, 0), 2)
            cv2.line(_img, obb_4_point, obb_2_point, (255, 255, 0), 2)
            cv2.line(_img, obb_1_point, obb_2_point, (255, 255, 0), 2)
            cv2.line(_img, obb_3_point, obb_4_point, (255, 255, 0), 2)
            cv2.line(_img, (center[0] - 20, center[1]), (center[0] + 20, center[1]), (255, 0, 0), 2)
            cv2.line(_img, (center[0], center[1] - 20), (center[0], center[1] + 20), (255, 0, 0), 2)

            dx = abs(end_point[0] - start_point[0])
            dy = abs(end_point[1] - start_point[1])
            tilt_angle = math.degrees(math.atan(dy / dx))
            width = math.hypot(dx, dy)
            dx = abs(obb_4_point[0] - obb_2_point[0])
            dy = abs(obb_4_point[1] - obb_2_point[1])
            height = math.hypot(dx, dy)
            #cv2.putText(_img, "obb_1", obb_1_point, self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
            #cv2.putText(_img, "obb_2", obb_2_point, self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
            #cv2.putText(_img, "obb_3", obb_3_point, self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
            #cv2.putText(_img, "obb_4", obb_4_point, self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
            #cv2.putText(_img, "start", start_point, self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
            #cv2.putText(_img, "end", end_point, self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
            cv2.putText(_img, "angle=" + str(int(tilt_angle)), (700,50), self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
            #cv2.putText(_img, "width=" + str(int(width)), (700,100), self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
            #cv2.putText(_img, "height=" + str(int(height)), (700,150), self.font, 0.9, (0, 255, 255), 1, cv2.LINE_AA)
        if mode == 'line':
            cv2.line(_img, (start_point[0], start_point[1]), (end_point[0], end_point[1]), (255, 255, 0), 2)
        if mode == 'rectangle':
            cv2.rectangle(_img, start_point, end_point, (255, 255, 0), 2)
        if mode == 'circle':
            k_01 = abs(end_point[0] - start_point[0])
            k_02 = abs(end_point[1] - start_point[1])
            hyp = math.hypot(k_01, k_02)
            circle_radius = int(round(hyp / 2, 0))
            circle_center_x = start_point[0] + int(round((end_point[0] - start_point[0]) / 2, 0))
            circle_center_y = start_point[1] + int(round((end_point[1] - start_point[1]) / 2, 0))

            cv2.circle(_img, (circle_center_x, circle_center_y), circle_radius, (255, 255, 0), 2)
            l = 10
            cv2.line(_img, (circle_center_x - l, circle_center_y), (circle_center_x + l, circle_center_y), (255, 0, 0), 2)  # отрисовка горизонтальной линии центра лимба
            cv2.line(_img, (circle_center_x, circle_center_y - l), (circle_center_x, circle_center_y + l), (255, 0, 0), 2)  # отрисовка вертикальной линии центра лимба

        return _img

    # ========= ОТРИСОВКА ТЕКСТА ЗАКЛЮЧЕНИЯ ============================================================================

    # итоговое заключение
    def draw_report_text_final(self, size, info, result, bg_color, text_color):
        _img = Image.new(mode="RGB", size=size, color=bg_color)
        _draw = ImageDraw.Draw(_img)
        font_pil = ImageFont.truetype(self.path_font_bold, 36)
        _draw.text((570, 20), "ЦИФРОВАЯ БИОМИКРОСКОПИЯ ГЛАЗ", font=font_pil, fill=text_color)

        x = 20
        y_1 = 180
        d_y = 30
        d_x = 30
        _draw.rectangle((x - 10, y_1 - d_y - 40, size[0] - x + 10, y_1 - d_y + 10), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        text_header = f"Обследуемый: {info['name']}, возраст {info['age']}, тел. {info['phone']}, дата: {info['date']}"
        font_pil = ImageFont.truetype(self.path_font_italic, 26)
        _draw.text((x + d_x, y_1 - 2 * d_y), text_header, font=font_pil, fill=text_color)

        y_2 = 250
        d_y = 30
        _draw.rectangle((x - 10, y_2 - 10, size[0] - x + 10, y_2 + 40), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        font_pil = ImageFont.truetype(self.path_font_italic, 26)
        _draw.text((x + d_x, y_2), result["conclusion"], font=font_pil, fill=text_color)

        y_3 = 550
        d_y = 30
        _draw.rectangle((x - 10, y_3 - 10, size[0] - x + 10, y_3 + 40), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        font_pil = ImageFont.truetype(self.path_font_bold, 28)
        _draw.text((x + d_x, y_3), "РЕКОМЕНДАЦИИ", font=font_pil, fill=text_color)
        text_recom = ""
        if ((result["analysis_results"]["pupil_reaction"] == "есть") and
            (result["analysis_results"]["eye_movement_volume"] == "нормальный") and
            (result["analysis_results"]["asymmetry_pupilogram"] <= 15.0) and
            (result["analysis_results"]["asymmetry_velocity"] <= 15.0)):
            text_recom = f"Все показатели находятся в пределах возрастной нормы.\nМожно продолжить подбор средств коррекции зрения."
        else:
            text_recom = f"Есть отклонения показателей от возрастной нормы.\nРекомендуется дополнительное обследование у специалиста."
        font_pil = ImageFont.truetype(self.path_font_italic, 26)
        _draw.text((x + d_x, y_3 + 2 * d_y), text_recom, font=font_pil, fill=text_color)
        _img = np.array(_img)
        return _img

    # геометрия глазной щели
    def draw_report_text_geometry(self, size, result, bg_color, text_color):
        _img = Image.new(mode="RGB", size=size, color=bg_color)
        _draw = ImageDraw.Draw(_img)
        font_pil = ImageFont.truetype(self.path_font_bold, 36)
        _draw.text((670, 20), "ГЕОМЕТРИЯ ГЛАЗНОЙ ЩЕЛИ", font=font_pil, fill=text_color)
        return _img

    # косоглазие
    def draw_report_text_strabismus(self, size, result, bg_color, text_color):
        _img = Image.new(mode="RGB", size=size, color=bg_color)
        _draw = ImageDraw.Draw(_img)
        font_pil = ImageFont.truetype(self.path_font_bold, 36)
        _draw.text((800, 20), "КОСОГЛАЗИЕ", font=font_pil, fill=text_color)
        return _img

    # покраснения
    def draw_report_text_redness(self, size, result, bg_color, text_color):
        _img = Image.new(mode="RGB", size=size, color=bg_color)
        _draw = ImageDraw.Draw(_img)
        font_pil = ImageFont.truetype(self.path_font_bold, 36)
        _draw.text((570, 20), "ПОКРАСНЕНИЯ (СОСУДИСТЫЕ РЕАКЦИИ)", font=font_pil, fill=text_color)
        return _img

    # одг
    def draw_report_text_odg(self, size, result, bg_color, text_color):
        ODG_NORM = {
            "наружу": 20.0,
            "наружу-вверх": 15.0,
            "вверх": 15.0,
            "внутрь-вверх": 15.0,
            "внутрь": 20.0,
            "внутрь-вниз": 15.0,
            "вниз": 15.0,
            "наружу-вниз": 15.0
        }

        _img = Image.new(mode="RGB", size=size, color=bg_color)
        _draw = ImageDraw.Draw(_img)
        font_pil = ImageFont.truetype(self.path_font_bold, 36)
        _draw.text((560, 20), "ОДГ (исследование объема движения глаз)", font=font_pil, fill=text_color)

        x_1 = 80
        y_1 = 200
        y_2 = 600
        y_3 = 800
        font_pil = ImageFont.truetype(self.path_font_bold, 28)
        _draw.rectangle((x_1 - 10, 90, x_1 + 900, 140), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        _draw.text((x_1, 100), "ТЕКУЩИЕ ПОКАЗАТЕЛИ ПРАВОГО ГЛАЗА (OD)", font=font_pil, fill=text_color)
        _draw.rectangle((x_1 - 10, 490, x_1 + 900, 540), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        _draw.text((x_1, 500), "ТЕКУЩИЕ ПОКАЗАТЕЛИ ЛЕВОГО ГЛАЗА (OS)", font=font_pil, fill=text_color)
        _draw.rectangle((x_1 - 10, 880, x_1 + 1750, 930), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        _draw.text((x_1, 890), "ЗАКЛЮЧЕНИЕ ПО РЕЗУЛЬТАТАМ ОБСЛЕДОВАНИЯ ОДГ", font=font_pil, fill=text_color)

        d_y = 30
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_1, y_1 - 50), 'НАПРАВЛЕНИЕ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_bold_italic, 20)
        _draw.text((x_1, y_1), 'внутрь:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_1 + 1 * d_y), 'внутрь-вверх:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_1 + 2 * d_y), 'вверх:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_1 + 3 * d_y), 'наружу-вверх:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_1 + 4 * d_y), 'наружу:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_1 + 5 * d_y), 'наружу-вниз:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_1 + 6 * d_y), 'вниз:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_1 + 7 * d_y), 'внутрь-вниз:', font=font_pil, fill=text_color)

        d_x = 220
        x_2 = x_1 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_2 - 16, y_1 - 50), 'НОРМА', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic, 20)
        _draw.text((x_2, y_1), f'{ODG_NORM["внутрь"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_1 + 1 * d_y), f'{ODG_NORM["внутрь-вверх"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_1 + 2 * d_y), f'{ODG_NORM["вверх"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_1 + 3 * d_y), f'{ODG_NORM["наружу-вверх"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_1 + 4 * d_y), f'{ODG_NORM["наружу"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_1 + 5 * d_y), f'{ODG_NORM["наружу-вниз"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_1 + 6 * d_y), f'{ODG_NORM["вниз"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_1 + 7 * d_y), f'{ODG_NORM["внутрь-вниз"]}°', font=font_pil, fill=text_color)

        d_x = 110
        x_3 = x_2 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_3, y_1 - 50), 'ФАКТ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_3, y_1), f'{round(result["right_eye"]["angles"]["внутрь"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_1 + 1 * d_y), f'{round(result["right_eye"]["angles"]["внутрь-вверх"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_1 + 2 * d_y), f'{round(result["right_eye"]["angles"]["вверх"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_1 + 3 * d_y), f'{round(result["right_eye"]["angles"]["наружу-вверх"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_1 + 4 * d_y), f'{round(result["right_eye"]["angles"]["наружу"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_1 + 5 * d_y), f'{round(result["right_eye"]["angles"]["наружу-вниз"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_1 + 6 * d_y), f'{round(result["right_eye"]["angles"]["вниз"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_1 + 7 * d_y), f'{round(result["right_eye"]["angles"]["внутрь-вниз"], 1)}°', font=font_pil, fill=text_color)

        d_x = 120
        x_4 = x_3 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_4 - 16, y_1 - 50), 'АЗИМУТ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_4, y_1), f'{int(result["right_eye"]["azimuths"]["внутрь"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_1 + 1 * d_y), f'{int(result["right_eye"]["azimuths"]["внутрь-вверх"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_1 + 2 * d_y), f'{int(result["right_eye"]["azimuths"]["вверх"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_1 + 3 * d_y), f'{int(result["right_eye"]["azimuths"]["наружу-вверх"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_1 + 4 * d_y), f'{int(result["right_eye"]["azimuths"]["наружу"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_1 + 5 * d_y), f'{int(result["right_eye"]["azimuths"]["наружу-вниз"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_1 + 6 * d_y), f'{int(result["right_eye"]["azimuths"]["вниз"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_1 + 7 * d_y), f'{int(result["right_eye"]["azimuths"]["внутрь-вниз"])}°', font=font_pil, fill=text_color)

        d_x = 140
        x_5 = x_4 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_5 - 30, y_1 - 50), 'ДЛИНА ДУГИ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_5, y_1), f'{round(result["right_eye"]["arc_lengths"]["внутрь"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_1 + 1 * d_y), f'{round(result["right_eye"]["arc_lengths"]["внутрь-вверх"], 1)}мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_1 + 2 * d_y), f'{round(result["right_eye"]["arc_lengths"]["вверх"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_1 + 3 * d_y), f'{round(result["right_eye"]["arc_lengths"]["наружу-вверх"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_1 + 4 * d_y), f'{round(result["right_eye"]["arc_lengths"]["наружу"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_1 + 5 * d_y), f'{round(result["right_eye"]["arc_lengths"]["наружу-вниз"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_1 + 6 * d_y), f'{round(result["right_eye"]["arc_lengths"]["вниз"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_1 + 7 * d_y), f'{round(result["right_eye"]["arc_lengths"]["внутрь-вниз"], 1)} мм', font=font_pil, fill=text_color)

        d_x = 200
        x_6 = x_5 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_6 - 50, y_1 - 50), 'ДИНАМИКА', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_6, y_1), f'{int(result["right_eye"]["dynamics"]["внутрь"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_1 + 1 * d_y), f'{int(result["right_eye"]["dynamics"]["внутрь-вверх"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_1 + 2 * d_y), f'{int(result["right_eye"]["dynamics"]["вверх"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_1 + 3 * d_y), f'{int(result["right_eye"]["dynamics"]["наружу-вверх"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_1 + 4 * d_y), f'{int(result["right_eye"]["dynamics"]["наружу"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_1 + 5 * d_y), f'{int(result["right_eye"]["dynamics"]["наружу-вниз"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_1 + 6 * d_y), f'{int(result["right_eye"]["dynamics"]["вниз"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_1 + 7 * d_y), f'{int(result["right_eye"]["dynamics"]["внутрь-вниз"])}%', font=font_pil, fill=text_color)

        d_y = 30
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_1, y_2 - 50), 'НАПРАВЛЕНИЕ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_bold_italic, 20)
        _draw.text((x_1, y_2), 'внутрь:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_2 + 1 * d_y), 'внутрь-вверх:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_2 + 2 * d_y), 'вверх:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_2 + 3 * d_y), 'наружу-вверх:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_2 + 4 * d_y), 'наружу:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_2 + 5 * d_y), 'наружу-вниз:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_2 + 6 * d_y), 'вниз:', font=font_pil, fill=text_color)
        _draw.text((x_1, y_2 + 7 * d_y), 'внутрь-вниз:', font=font_pil, fill=text_color)

        d_x = 220
        x_2 = x_1 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_2 - 16, y_2 - 50), 'НОРМА', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_2, y_2), f'{ODG_NORM["внутрь"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_2 + 1 * d_y), f'{ODG_NORM["внутрь-вверх"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_2 + 2 * d_y), f'{ODG_NORM["вверх"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_2 + 3 * d_y), f'{ODG_NORM["наружу-вверх"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_2 + 4 * d_y), f'{ODG_NORM["наружу"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_2 + 5 * d_y), f'{ODG_NORM["наружу-вниз"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_2 + 6 * d_y), f'{ODG_NORM["вниз"]}°', font=font_pil, fill=text_color)
        _draw.text((x_2, y_2 + 7 * d_y), f'{ODG_NORM["внутрь-вниз"]}°', font=font_pil, fill=text_color)

        d_x = 110
        x_3 = x_2 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_3, y_2 - 50), 'ФАКТ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_3, y_2), f'{round(result["right_eye"]["angles"]["внутрь"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_2 + 1 * d_y), f'{round(result["left_eye"]["angles"]["внутрь-вверх"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_2 + 2 * d_y), f'{round(result["left_eye"]["angles"]["вверх"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_2 + 3 * d_y), f'{round(result["left_eye"]["angles"]["наружу-вверх"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_2 + 4 * d_y), f'{round(result["left_eye"]["angles"]["наружу"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_2 + 5 * d_y), f'{round(result["left_eye"]["angles"]["наружу-вниз"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_2 + 6 * d_y), f'{round(result["left_eye"]["angles"]["вниз"], 1)}°', font=font_pil, fill=text_color)
        _draw.text((x_3, y_2 + 7 * d_y), f'{round(result["left_eye"]["angles"]["внутрь-вниз"], 1)}°', font=font_pil, fill=text_color)

        d_x = 120
        x_4 = x_3 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_4 - 16, y_2 - 50), 'АЗИМУТ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_4, y_2), f'{int(result["right_eye"]["azimuths"]["внутрь"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_2 + 1 * d_y), f'{int(result["left_eye"]["azimuths"]["внутрь-вверх"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_2 + 2 * d_y), f'{int(result["left_eye"]["azimuths"]["вверх"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_2 + 3 * d_y), f'{int(result["left_eye"]["azimuths"]["наружу-вверх"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_2 + 4 * d_y), f'{int(result["left_eye"]["azimuths"]["наружу"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_2 + 5 * d_y), f'{int(result["left_eye"]["azimuths"]["наружу-вниз"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_2 + 6 * d_y), f'{int(result["left_eye"]["azimuths"]["вниз"])}°', font=font_pil, fill=text_color)
        _draw.text((x_4, y_2 + 7 * d_y), f'{int(result["left_eye"]["azimuths"]["внутрь-вниз"])}°', font=font_pil, fill=text_color)

        d_x = 140
        x_5 = x_4 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_5 - 30, y_2 - 50), 'ДЛИНА ДУГИ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_5, y_2), f'{round(result["right_eye"]["arc_lengths"]["внутрь"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_2 + 1 * d_y), f'{round(result["left_eye"]["arc_lengths"]["внутрь-вверх"], 1)}мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_2 + 2 * d_y), f'{round(result["left_eye"]["arc_lengths"]["вверх"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_2 + 3 * d_y), f'{round(result["left_eye"]["arc_lengths"]["наружу-вверх"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_2 + 4 * d_y), f'{round(result["left_eye"]["arc_lengths"]["наружу"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_2 + 5 * d_y), f'{round(result["left_eye"]["arc_lengths"]["наружу-вниз"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_2 + 6 * d_y), f'{round(result["left_eye"]["arc_lengths"]["вниз"], 1)} мм', font=font_pil, fill=text_color)
        _draw.text((x_5, y_2 + 7 * d_y), f'{round(result["left_eye"]["arc_lengths"]["внутрь-вниз"], 1)} мм', font=font_pil, fill=text_color)

        d_x = 180
        x_6 = x_5 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_6 - 36, y_2 - 50), 'ДИНАМИКА', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_6, y_2), f'{int(result["right_eye"]["dynamics"]["внутрь"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_2 + 1 * d_y), f'{int(result["left_eye"]["dynamics"]["внутрь-вверх"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_2 + 2 * d_y), f'{int(result["left_eye"]["dynamics"]["вверх"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_2 + 3 * d_y), f'{int(result["left_eye"]["dynamics"]["наружу-вверх"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_2 + 4 * d_y), f'{int(result["left_eye"]["dynamics"]["наружу"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_2 + 5 * d_y), f'{int(result["left_eye"]["dynamics"]["наружу-вниз"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_2 + 6 * d_y), f'{int(result["left_eye"]["dynamics"]["вниз"])}%', font=font_pil, fill=text_color)
        _draw.text((x_6, y_2 + 7 * d_y), f'{int(result["left_eye"]["dynamics"]["внутрь-вниз"])}%', font=font_pil, fill=text_color)

        font_pil = ImageFont.truetype(self.path_font_italic, 22)
        _draw.text((x_1, 940), f'{result["conclusion"]}', font=font_pil, fill=text_color)

        d_x = 400
        x_7 = x_6 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 28)
        _draw.rectangle((x_7 - 10, 90, x_7 + 580, 140), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        _draw.text((x_7, 100), "ПОКАЗАТЕЛИ АСИММЕТРИИ ГЛАЗ", font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_7, y_1 - 50), 'НАПРАВЛЕНИЕ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_bold_italic, 20)
        _draw.text((x_7, y_1), 'внутрь:', font=font_pil, fill=text_color)
        _draw.text((x_7, y_1 + 1 * d_y), 'внутрь-вверх:', font=font_pil, fill=text_color)
        _draw.text((x_7, y_1 + 2 * d_y), 'вверх:', font=font_pil, fill=text_color)
        _draw.text((x_7, y_1 + 3 * d_y), 'наружу-вверх:', font=font_pil, fill=text_color)
        _draw.text((x_7, y_1 + 4 * d_y), 'наружу:', font=font_pil, fill=text_color)
        _draw.text((x_7, y_1 + 5 * d_y), 'наружу-вниз:', font=font_pil, fill=text_color)
        _draw.text((x_7, y_1 + 6 * d_y), 'вниз:', font=font_pil, fill=text_color)
        _draw.text((x_7, y_1 + 7 * d_y), 'внутрь-вниз:', font=font_pil, fill=text_color)
        _draw.text((x_7, y_1 + 8 * d_y), 'общая:', font=font_pil, fill=text_color)

        d_x = 250
        x_8 = x_7 + d_x
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_8 - 50, y_1 - 50), 'АСИММЕТРИЯ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_8, y_1), f'{int(result["asymmetry"]["внутрь"])}%', font=font_pil, fill=text_color)
        _draw.text((x_8, y_1 + 1 * d_y), f'{int(result["asymmetry"]["внутрь-вверх"])}%', font=font_pil, fill=text_color)
        _draw.text((x_8, y_1 + 2 * d_y), f'{int(result["asymmetry"]["вверх"])}%', font=font_pil, fill=text_color)
        _draw.text((x_8, y_1 + 3 * d_y), f'{int(result["asymmetry"]["наружу-вверх"])}%', font=font_pil, fill=text_color)
        _draw.text((x_8, y_1 + 4 * d_y), f'{int(result["asymmetry"]["наружу"])}%', font=font_pil, fill=text_color)
        _draw.text((x_8, y_1 + 5 * d_y), f'{int(result["asymmetry"]["наружу-вниз"])}%', font=font_pil, fill=text_color)
        _draw.text((x_8, y_1 + 6 * d_y), f'{int(result["asymmetry"]["вниз"])}%', font=font_pil, fill=text_color)
        _draw.text((x_8, y_1 + 7 * d_y), f'{int(result["asymmetry"]["внутрь-вниз"])}%', font=font_pil, fill=text_color)
        _draw.text((x_8, y_1 + 8 * d_y), f'{int(result["asymmetry"]["total"])}%', font=font_pil, fill=text_color)

        _draw.rectangle((x_7 - 10, 490, x_7 + 580, 540), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        font_pil = ImageFont.truetype(self.path_font_bold, 28)
        _draw.text((x_7, 500), "ПОКАЗАТЕЛИ ПЛОЩАДИ ПРОЕКЦИИ", font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_7, y_2 - 50), 'ГЛАЗ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_bold_italic, 20)
        _draw.text((x_7, y_2), 'правый (OD):', font=font_pil, fill=text_color)
        _draw.text((x_7, y_2 + 1 * d_y), 'левый (OS):', font=font_pil, fill=text_color)

        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_8 - 20, y_2 - 50), 'ПЛОЩАДЬ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_8 - 10, y_2), f'{result["right_eye"]["projection_area"]} мм2', font=font_pil, fill=text_color)
        _draw.text((x_8 - 10, y_2 + 1 * d_y), f'{result["left_eye"]["projection_area"]} мм2', font=font_pil,
                   fill=text_color)

        _draw.rectangle((x_7 - 10, 690, x_7 + 580, 740), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        font_pil = ImageFont.truetype(self.path_font_bold, 28)
        _draw.text((x_7, 700), "ПОКАЗАТЕЛИ ПЛОЩАДИ СФЕРЫ", font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_7, y_3 - 50), 'ГЛАЗ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_bold_italic, 20)
        _draw.text((x_7, y_3), 'правый (OD):', font=font_pil, fill=text_color)
        _draw.text((x_7, y_3 + 1 * d_y), 'левый (OS):', font=font_pil, fill=text_color)

        font_pil = ImageFont.truetype(self.path_font_bold, 20)
        _draw.text((x_8 - 20, y_3 - 50), 'ПЛОЩАДЬ', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic , 20)
        _draw.text((x_8 - 10, y_3), f'', font=font_pil, fill=text_color)
        _draw.text((x_8 - 10, y_3 + 1 * d_y), f'', font=font_pil, fill=text_color)

        _img = np.array(_img)
        return _img

    # пупиллометрия
    def draw_report_text_pupillometry(self, size, result, bg_color, text_color):
        _img = Image.new(mode="RGB", size=size, color=bg_color)
        _draw = ImageDraw.Draw(_img)

        font_pil = ImageFont.truetype(self.path_font_bold, 36)
        _draw.text((470, 20), "ПУПИЛЛОМЕТРИЯ (исследование зрачковых реакций)", font=font_pil, fill=text_color)

        x = 20
        y_1 = 180
        d_y = 30
        _draw.rectangle((x - 10, y_1 - d_y - 40, size[0] - x + 10, y_1 - d_y + 10), fill=(200, 200, 200), outline=(200, 200, 200), width=1)

        font_pil = ImageFont.truetype(self.path_font_bold, 26)
        _draw.text((x, y_1 - 2 * d_y), f"ТЕКУЩИЕ ПОКАЗАТЕЛИ ПРАВОГО ГЛАЗА (OD)", font=font_pil, fill=text_color)
        _draw.text((x + size[0] // 2, y_1 - 2 * d_y), f"ТЕКУЩИЕ ПОКАЗАТЕЛИ ЛЕВОГО ГЛАЗА (OS)", font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic, 26)

        # • ●
        params = [
            "начальный диаметр:________________________",
            "латентный период реакции:_________________",
            "амплитуда сужения:________________________",
            "время сужения:____________________________",
            "время расширен0ия:_________________________",
            "скорость сужения:_________________________",
            "скорость расширения:______________________",
            "конечный диаметр:_________________________"
        ]
        units = ["мм", "мс", "мм", "мс", "мс", "мм/с", "мм/с", "мм"]
        values_right = [
            str(round(result['right_eye']['initial_diameter'], 2)),
            str(round(result['right_eye']['latent_period'], 3)),
            str(round(result['right_eye']['min_diameter'], 2)),
            str(round(result['right_eye']['constriction_time'], 2)),
            str(round(result['right_eye']['dilation_time'], 2)),
            str(round(result['right_eye']['constriction_velocity'], 2)),
            str(round(result['right_eye']['dilation_velocity'], 2)),
            str(round(result['right_eye']['max_final_diameter'], 2))
        ]
        values_left = [
            str(round(result['left_eye']['initial_diameter'], 2)),
            str(round(result['left_eye']['latent_period'], 3)),
            str(round(result['left_eye']['min_diameter'], 2)),
            str(round(result['left_eye']['constriction_time'], 2)),
            str(round(result['left_eye']['dilation_time'], 2)),
            str(round(result['left_eye']['constriction_velocity'], 2)),
            str(round(result['left_eye']['dilation_velocity'], 2)),
            str(round(result['left_eye']['max_final_diameter'], 2))
        ]



        y_1 = 170
        d_y = 23
        font_pil = ImageFont.truetype(self.path_font_italic, 24)
        for i, text in enumerate(params):
            _draw.text((x, y_1 + i * d_y), f"• {text}", font=font_pil, fill=text_color)
        d_x = 440
        for i, value in enumerate(values_right):
            _draw.text((x + d_x, y_1 + i * d_y), f"{value}", font=font_pil, fill=text_color)
        d_x = 510
        for i, text in enumerate(units):
            _draw.text((x + d_x, y_1 + i * d_y), f"{text}", font=font_pil, fill=text_color)

        x_2 = x + size[0] // 2
        for i, text in enumerate(params):
            _draw.text((x_2, y_1 + i * d_y), f"• {text}", font=font_pil, fill=text_color)
        d_x = 440
        for i, value in enumerate(values_left):
            _draw.text((x_2 + d_x, y_1 + i * d_y), f"{value}", font=font_pil, fill=text_color)
        d_x = 510
        for i, text in enumerate(units):
            _draw.text((x_2 + d_x, y_1 + i * d_y), f"{text}", font=font_pil, fill=text_color)

        x = 20
        y_2 = 440
        d_y = 30
        _draw.rectangle((x - 10, y_2 - d_y - 40, size[0] - x + 10, y_2 - d_y + 10), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        font_pil = ImageFont.truetype(self.path_font_bold, 26)
        _draw.text((x, y_2 - 2 * d_y), f"ДИНАМИКА ЗРАЧКОВЫХ РЕАКЦИЙ ПРАВОГО ГЛАЗА (OD)", font=font_pil, fill=text_color)
        _draw.text((x + size[0] // 2, y_2 - 2 * d_y), f"ДИНАМИКА ЗРАЧКОВЫХ РЕАКЦИЙ ЛЕВОГО ГЛАЗА (OS)", font=font_pil, fill=text_color)

        font_pil = ImageFont.truetype(self.path_font_italic, 24)
        _draw.text((x, 400), f"{result['dynamics']['right']['description']}", font=font_pil, fill=text_color)
        _draw.text((x + size[0] // 2, 400), f"{result['dynamics']['left']['description']}", font=font_pil, fill=text_color)

        font_pil = ImageFont.truetype(self.path_font_italic, 26)
        y = 790
        d_y = 30
        _draw.rectangle((x - 10, y - d_y - 40, size[0] - x + 10, y - d_y + 10), fill=(200, 200, 200), outline=(200, 200, 200), width=1)
        font_pil = ImageFont.truetype(self.path_font_bold, 26)
        _draw.text((x, y - 2 * d_y), f"АСИММЕТРИЯ ЗРАЧКОВЫХ РЕАКЦИЙ МЕЖДУ ПРАВЫМ И ЛЕВЫМ ГЛАЗОМ", font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_italic, 26)
        _draw.text((x, y + 0 * d_y), f"Начальный диаметр: OD - {result['asymmetry']['parameters']['initial_diameter']['right_value']},"
                               f" OS - {result['asymmetry']['parameters']['initial_diameter']['left_value']},"
                               f" абсолютная разница - {round(result['asymmetry']['parameters']['initial_diameter']['difference'], 2)},"
                               f" относительная разница - {result['asymmetry']['parameters']['initial_diameter']['asymmetry_percent']}%,"
                               f" уровень асимметрии - {result['asymmetry']['parameters']['initial_diameter']['asymmetry_level']}", font=font_pil, fill=text_color)


        _draw.text((x, y + 1 * d_y), f"Амплитуда сужения: OD - {result['asymmetry']['parameters']['min_diameter']['right_value']},"
                               f" OS - {result['asymmetry']['parameters']['min_diameter']['left_value']},"
                               f" абсолютная разница - {round(result['asymmetry']['parameters']['min_diameter']['difference'], 2)},"
                               f" относительная разница - {result['asymmetry']['parameters']['min_diameter']['asymmetry_percent']}%,"
                               f" уровень асимметрии - {result['asymmetry']['parameters']['min_diameter']['asymmetry_level']}", font=font_pil, fill=text_color)

        _draw.text((x,  y + 2 * d_y), f"Конечный диаметр: OD - {result['asymmetry']['parameters']['max_final_diameter']['right_value']},"
                               f" OS - {result['asymmetry']['parameters']['max_final_diameter']['left_value']},"
                               f" абсолютная разница - {round(result['asymmetry']['parameters']['max_final_diameter']['difference'], 2)},"
                               f" относительная разница - {result['asymmetry']['parameters']['max_final_diameter']['asymmetry_percent']}%,"
                               f" уровень асимметрии - {result['asymmetry']['parameters']['max_final_diameter']['asymmetry_level']}", font=font_pil, fill=text_color)

        _draw.text((x, y + 3 * d_y), f"Время сужения: OD - {result['asymmetry']['parameters']['constriction_time']['right_value']},"
                           f" OS - {result['asymmetry']['parameters']['constriction_time']['left_value']},"
                           f" абсолютная разница - {round(result['asymmetry']['parameters']['constriction_time']['difference'], 2)},"
                           f" относительная разница - {result['asymmetry']['parameters']['constriction_time']['asymmetry_percent']}%,"
                           f" уровень асимметрии - {result['asymmetry']['parameters']['constriction_time']['asymmetry_level']}", font=font_pil, fill=text_color)

        _draw.text((x, y + 4 * d_y), f"Скорость сужения: OD - {result['asymmetry']['parameters']['constriction_velocity']['right_value']},"
                           f" OS - {result['asymmetry']['parameters']['constriction_velocity']['left_value']},"
                           f" абсолютная разница - {round(result['asymmetry']['parameters']['constriction_velocity']['difference'], 2)},"
                           f" относительная разница - {result['asymmetry']['parameters']['constriction_velocity']['asymmetry_percent']}%,"
                           f" уровень асимметрии - {result['asymmetry']['parameters']['constriction_velocity']['asymmetry_level']}", font=font_pil, fill=text_color)

        _draw.text((x, y + 5 * d_y), f"Время расширения: OD - {result['asymmetry']['parameters']['dilation_time']['right_value']},"
                           f" OS - {result['asymmetry']['parameters']['dilation_time']['left_value']},"
                           f" абсолютная разница - {round(result['asymmetry']['parameters']['dilation_time']['difference'], 2)},"
                           f" относительная разница - {result['asymmetry']['parameters']['dilation_time']['asymmetry_percent']}%,"
                           f" уровень асимметрии - {result['asymmetry']['parameters']['dilation_time']['asymmetry_level']}", font=font_pil, fill=text_color)

        _draw.text((x, y + 6 * d_y), f"Скорость расширения: OD - {result['asymmetry']['parameters']['dilation_velocity']['right_value']},"
                           f" OS - {result['asymmetry']['parameters']['dilation_velocity']['left_value']},"
                           f" абсолютная разница - {round(result['asymmetry']['parameters']['dilation_velocity']['difference'], 2)},"
                           f" относительная разница - {result['asymmetry']['parameters']['dilation_velocity']['asymmetry_percent']}%,"
                           f" уровень асимметрии - {result['asymmetry']['parameters']['dilation_velocity']['asymmetry_level']}", font=font_pil, fill=text_color)

        _draw.text((x, y + 7 * d_y), f"Латентный период: OD - {result['asymmetry']['parameters']['latent_period']['right_value']},"
                           f" OS - {result['asymmetry']['parameters']['latent_period']['left_value']},"
                           f" абсолютная разница - {round(result['asymmetry']['parameters']['latent_period']['difference'], 2)},"
                           f" относительная разница - {result['asymmetry']['parameters']['latent_period']['asymmetry_percent']}%,"
                           f" уровень асимметрии - {result['asymmetry']['parameters']['latent_period']['asymmetry_level']}", font=font_pil, fill=text_color)





        _img = np.array(_img)
        return _img

    #
    def draw_report_answers(self, size, data, bg_color, text_color):
        _img = Image.new(mode="RGB", size=size, color=bg_color)
        _draw = ImageDraw.Draw(_img)
        font_pil = ImageFont.truetype(self.path_font_bold, 36)
        _draw.text((570, 20), 'РЕЗУЛЬТАТЫ ОПРОСНИКА "ОБЩАЯ СИМПТОМАТИКА"', font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font, 26)
        _draw.text((50, 100), f"Дата опросника: {data['date_answers']}", font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font_bold, 26)
        _draw.text((50, 150), f"{data['conclusion']}", font=font_pil, fill=text_color)
        font_pil = ImageFont.truetype(self.path_font, 26)
        _draw.text((50, 300), '№', font=font_pil, fill=text_color)
        _draw.text((150, 300), 'ВОПРОС', font=font_pil, fill=text_color)
        _draw.text((700, 300), 'ОТВЕТ', font=font_pil, fill=text_color)
        _draw.text((1200, 300), 'ВРЕМЯ ОТВЕТА', font=font_pil, fill=text_color)
        for i, item in enumerate(data['answers'].items()):
            _draw.text((50, 350 + i * 40), str(item[0]), font=font_pil, fill=text_color)
            _draw.text((150, 350 + i * 40), str(item[1]['q']), font=font_pil, fill=text_color)
            _draw.text((700, 350 + i * 40), str(item[1]['a']), font=font_pil, fill=text_color)
            _draw.text((1200, 350 + i * 40), str(item[1]['time']), font=font_pil, fill=text_color)

        _img = np.array(_img)
        return _img




    #
    def draw_text(self, img, text, position, font_size, font_color):
        try:
            self.font_pil = ImageFont.truetype(os.path.join(self.BASE_FOLDER, 'interface', 'resources', 'fonts', 'arial.ttf'), font_size)
            img_image = Image.fromarray(img)
            img_text = ImageDraw.Draw(img_image)
            img_text.text(position, text, font=self.font_pil, fill=font_color)
            _img = np.array(img_image)
            _img = cv2.cvtColor(_img, cv2.COLOR_RGB2BGR)
            return _img
        except Exception as err:
            print(f'[ERROR]: {err}')
            return img