"""
Вспомогательный модуль обработки изображений для задач цифровой биомикроскопии.
Содержит класс `ImgProcessor` с набором статических методов: преобразования между форматами,
масштабирование, геометрические трансформации, улучшение контраста, фильтрация,
поиск примитивов и операции с масками.
"""
import cv2
import numpy as np
from PIL import Image, ImageTk
from typing import Tuple, Optional, Literal, List
import time

class ImgProcessor:
    """
    Набор статических утилит для работы с изображениями (OpenCV + numpy).

    Примечание: Во всех методах ожидаются изображения в цветовой модели BGR (как в OpenCV),
    если не указано иное.
    """

    # Создание изображения с заданными размерами, количеством каналов и цветом
    @staticmethod
    def create_image(size: Tuple[int, int], channels: int = 3, color: Tuple[int, ...] = (0, 0, 0)) -> np.ndarray:
        """
        Создает пустое изображение указанного размера и цвета.

        Аргументы:
            size: (width, height) результирующего изображения.
            channels: Количество каналов (1 или 3).
            color: Цвет заполнения (BGR) для всех пикселей.

        Возвращает:
            np.ndarray: Сформированное изображение.
        """
        shape = (size[1], size[0], channels) if channels > 1 else (size[1], size[0])
        img = np.zeros(shape, dtype=np.uint8)
        img[...] = color
        return img

    # преобразовние изображения из формата cv2 в tkinter
    @staticmethod
    def cv2_to_tk(img: np.ndarray):
        """
        Конвертирует изображение BGR (OpenCV) в объект `ImageTk.PhotoImage` для Tkinter.
        """
        try:
            _img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            # img_cv2 = img_cv2[:, :, ::-1] # (медленнее)
            img_image = Image.fromarray(_img)
            return ImageTk.PhotoImage(image=img_image)
        except Exception as err:
            print("[ERROR]: Ошибка преобразовани кадра из CV2 в ImageTk:", str(err))

    # преобразовние изображения из формата cv2 в pillow
    @staticmethod
    def cv2_to_pil(img: np.ndarray):
        """
        Конвертирует изображение BGR (OpenCV) в объект `PIL.Image`.
        """
        try:
            _img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            #_img = img
            return Image.fromarray(_img)
        except Exception as err:
            print("[ERROR]: Ошибка преобразовани кадра из CV2 в pillow:", str(err))

    # ==================================================================================================================
    # ИЗМЕНЕНИЕ РАЗМЕРОВ ===============================================================================================
    # ==================================================================================================================

    # Изменение размера изображения без сохранения пропорций
    @staticmethod
    def resize_image(img: np.ndarray, size: Tuple[int, int]) -> np.ndarray:
        """
        Масштабирует изображение до точного размера `size` без сохранения пропорций.
        """
        try:
            return cv2.resize(img, (size[0], size[1]), interpolation=cv2.INTER_LINEAR)
        except Exception as err:
            print("[ERROR]: Ошибка именения рзмера без сохранения пропорций: ", str(err))
            return img

    # Изменение размера с сохранением пропорций и заполнением пустоты цветом
    @staticmethod
    def resize_aspect(img: np.ndarray, size: Tuple[int, int], fill_color: Tuple[int, ...] = (0,0,0)) -> np.ndarray:
        """
        Масштабирует с сохранением пропорций, вписывая в `size` и заполняя поля `fill_color`.
        """
        try:
            h, w = img.shape[:2]
            scale = min(size[0]/w, size[1]/h)
            new_w, new_h = int(w*scale), int(h*scale)
            resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
            result = np.full((size[1], size[0], img.shape[2]) if img.ndim==3 else (size[1], size[0]), fill_color, dtype=img.dtype)
            x = (size[0] - new_w) // 2
            y = (size[1] - new_h) // 2
            result[y:y+new_h, x:x+new_w] = resized
            return result
        except Exception as err:
            print("[ERROR]: Ошибка именения рзмера с сохранением пропорций и заполнением пустоты цветом: ", str(err))
            return img

    # Изменение размера изображения в процентах от исходного
    @staticmethod
    def resize_by_percent(img: np.ndarray, percent: float) -> np.ndarray:
        """
        Масштабирует изображение на указанный процент от исходного размера.
        """
        try:
            width = int(img.shape[1] * percent / 100)
            height = int(img.shape[0] * percent / 100)
            return cv2.resize(img, (width, height), interpolation=cv2.INTER_LINEAR)
        except Exception as err:
            print("[ERROR]: Ошибка именения рзмера в процентах от исходного: ", str(err))
            return img

    # Обрезка изображения
    @staticmethod
    def crop_image(img: np.ndarray, x: int, y: int, width: int, height: int) -> np.ndarray:
        """
        Возвращает прямоугольную область изображения с левым верхним углом (x, y).
        """
        try:
            return img[y:y+height, x:x+width]
        except Exception as err:
            print("[ERROR]: Ошибка обрезки изображения: ", str(err))
            return img

    # ==================================================================================================================
    # ТРАНСФОРМАЦИЯ ИЗОБРАЖЕНИЯ ========================================================================================
    # ==================================================================================================================

    @staticmethod
    def rotate_image(img: np.ndarray, angle: float, fill_color: Tuple[int, ...] = (0,0,0)) -> np.ndarray:
        """
        5. Поворот изображения на угол с заполнением цветом.
        """
        h, w = img.shape[:2]
        M = cv2.getRotationMatrix2D((w/2, h/2), angle, 1)
        return cv2.warpAffine(img, M, (w, h), borderValue=fill_color)

    @staticmethod
    def shift_image(img: np.ndarray, shift_x: int, shift_y: int, fill_color: Tuple[int, ...] = (0,0,0)) -> np.ndarray:
        """
        6. Смещение изображения с заполнением цветом.
        """
        h, w = img.shape[:2]
        M = np.float32([[1, 0, shift_x], [0, 1, shift_y]])
        return cv2.warpAffine(img, M, (w, h), borderValue=fill_color)

    @staticmethod
    def affine_transform(img: np.ndarray, angle: float, fill_color: Tuple[int, ...] = (0, 0, 0)) -> np.ndarray:
        """
        18. Аффинное преобразование изображения по углу.
        """
        h, w = img.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
        return cv2.warpAffine(img, M, (w, h), borderValue=fill_color)

    @staticmethod
    def perspective_transform(img: np.ndarray, src_pts: np.ndarray, dst_pts: np.ndarray) -> np.ndarray:
        """
        19. Преобразование перспективы.
        """
        M = cv2.getPerspectiveTransform(src_pts, dst_pts)
        h, w = img.shape[:2]
        return cv2.warpPerspective(img, M, (w, h))

    # ==================================================================================================================
    # ОБРАБОТКА КАНАЛОВ ================================================================================================
    # ==================================================================================================================

    # преобразование в 3-канальное изображение в оттенках серого
    @staticmethod
    def bgr_to_gray(img: np.ndarray) -> np.ndarray:
        """
        Конвертирует BGR в 3-канальный GRAY (дублирует канал яркости в 3 канала).
        """
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim==3 else img
            return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        except Exception as err:
            print("[ERROR]: Ошибка преобразовани кадра из BGR в GRAY:", str(err))
            return img

    # преобразование в 3-канальное изображение в оттенках серого
    @staticmethod
    def bgr_to_gray_2(img: np.ndarray) -> np.ndarray:
        """
        Альтернативное преобразование BGR→GRAY→3-канальный BGR с одинаковыми каналами.
        """
        try:
            _img = img.copy()
            img_g = cv2.cvtColor(_img, cv2.COLOR_BGR2GRAY)
            _img = cv2.merge((img_g, img_g, img_g))
            return _img
        except Exception as err:
            print("[ERROR]: Ошибка преобразовани кадра из BGR в GRAY:", str(err))
            return img

    # баланс белого
    @staticmethod
    def white_balance(img):
        """
        Корректирует цветовой баланс в LAB-пространстве (сдвиг каналов a/b).
        """
        try:
            _img = img.copy()
            result = cv2.cvtColor(_img, cv2.COLOR_BGR2LAB)
            avg_a = np.average(result[:, :, 1])
            avg_b = np.average(result[:, :, 2])
            result[:, :, 1] = result[:, :, 1] - ((avg_a - 128) * (result[:, :, 0] / 255.0) * 1.1)
            result[:, :, 2] = result[:, :, 2] - ((avg_b - 128) * (result[:, :, 0] / 255.0) * 1.1)
            result = cv2.cvtColor(result, cv2.COLOR_LAB2BGR)
            return result
        except Exception as err:
            print("[ERROR]: Ошибка обработки кадра баланс белого:", str(err))
            return img

    # баланс белого 2
    @staticmethod
    def white_balance_2(img: np.ndarray) -> np.ndarray:
        """
        Использует `cv2.xphoto.SimpleWB` при наличии модуля OpenCV-contrib.
        """
        try:
            result = cv2.xphoto.createSimpleWB().balanceWhite(img) if hasattr(cv2, 'xphoto') else img
            return result
        except Exception as err:
            print("[ERROR]: Ошибка обработки кадра баланс белого:", str(err))
            return img

    # Локальное выравнивание гистограммы
    @staticmethod
    def clahe(img: np.ndarray) -> np.ndarray:
        """
        Применяет CLAHE к каналу яркости изображения (LAB или GRAY).
        """
        try:
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            if img.ndim == 2:
                return clahe.apply(img)
            lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            lab[...,0] = clahe.apply(lab[...,0])
            return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        except Exception as err:
            print("[ERROR]: Ошибка обработки кадра CLAHE:", str(err))
            return img

    # Локальное выравнивание гистограммы 2
    @staticmethod
    def clahe_2(img):
        try:
            img_lab_clahe = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            lab_split_clahe = list(cv2.split(img_lab_clahe))
            clahe = cv2.createCLAHE(clipLimit=1.0, tileGridSize=(
            16, 16))  # изменились значения (было clipLimit=1.0, tileGridSize=(8, 8))
            lab_split_clahe[0] = clahe.apply(lab_split_clahe[0])
            img_lab_clahe = cv2.merge(lab_split_clahe)
            img_bgr_clahe = cv2.cvtColor(img_lab_clahe, cv2.COLOR_LAB2BGR)
            return img_bgr_clahe
        except Exception as err:
            print("[ERROR]: Ошибка обработки кадра CLAHE:", str(err))
            return img

    # Увеличение насыщенности цветов
    @staticmethod
    def saturation(img):
        """
        Усиливает насыщенность в LAB-пространстве посредством CLAHE на каналах a и b.
        """
        try:
            img_lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)  # переводим в Lab
            lab_split_clahe = list(cv2.split(img_lab))  # разделяем на L,a,b
            clahe = cv2.createCLAHE(clipLimit=1.0, tileGridSize=(8, 8))  # создаем clahe
            lab_split_clahe[1] = clahe.apply(lab_split_clahe[1])  # выравниваем канал a
            lab_split_clahe[2] = clahe.apply(lab_split_clahe[2])  # выравниваем канал b
            img_lab_clahe = cv2.merge(lab_split_clahe)  # склеиваем обратно
            img_bgr_clahe = cv2.cvtColor(img_lab_clahe, cv2.COLOR_LAB2BGR)  # преобразуем в BGR
            return img_bgr_clahe
        except Exception as err:
            print("[ERROR]: Ошибка обработки кадра SATURATION:", str(err))
            return img

    # Увеличение насыщенности цветов 2
    @staticmethod
    def saturation_2(img: np.ndarray, factor: float = 1.5) -> np.ndarray:
        """
        Усиливает насыщенность в HSV-пространстве умножением канала S на коэффициент.
        """
        try:
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            hsv[...,1] = np.clip(hsv[...,1] * factor, 0, 255).astype(np.uint8)
            return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        except Exception as err:
            print("[ERROR]: Ошибка обработки кадра SATURATION:", str(err))
            return img

    # ==================================================================================================================
    # ФИЛЬТРАЦИЯ ИЗОБРАЖЕНИЙ ===========================================================================================
    # ==================================================================================================================

    @staticmethod
    def blur_image(img: np.ndarray, method: Literal['gaussian','median','bilateral']='gaussian', ksize: int=5) -> np.ndarray:
        """
        12. Размытие изображения с заданным методом.
        """
        if method == 'gaussian':
            return cv2.GaussianBlur(img, (ksize, ksize), 0)
        elif method == 'median':
            return cv2.medianBlur(img, ksize)
        elif method == 'bilateral':
            return cv2.bilateralFilter(img, ksize, 75, 75)
        else:
            raise ValueError('Unknown blur method')

    @staticmethod
    def filter_image(img: np.ndarray, kernel: np.ndarray, fill_color: Tuple[int, ...] = (0,0,0)) -> np.ndarray:
        """
        13. Фильтрация изображения с заданным фильтром.
        """
        return cv2.filter2D(img, -1, kernel, borderValue=fill_color)

    @staticmethod
    def threshold_image(img: np.ndarray, thresh: int, maxval: int = 255) -> np.ndarray:
        """
        14. Пороговая обработка изображения.
        """
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim==3 else img
        _, result = cv2.threshold(gray, thresh, maxval, cv2.THRESH_BINARY)
        return result

    # ==================================================================================================================
    # ПОИСК ПРИЗНАКОВ ==================================================================================================
    # ==================================================================================================================

    @staticmethod
    def find_features(img: np.ndarray, feature: Literal['contour','corner','line','circle','ellipse','rectangle']) -> np.ndarray:
        """
        15. Нахождение контуров, углов, линий, окружностей, эллипсов, прямоугольников.
        """
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim==3 else img
        out = img.copy()
        if feature == 'contour':
            contours, _ = cv2.findContours(gray, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(out, contours, -1, (0,255,0), 2)
        elif feature == 'corner':
            corners = cv2.goodFeaturesToTrack(gray, 100, 0.01, 10)
            if corners is not None:
                for c in np.int0(corners):
                    x, y = c.ravel()
                    cv2.circle(out, (x, y), 3, (0,0,255), -1)
        elif feature == 'line':
            edges = cv2.Canny(gray, 50, 150)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, minLineLength=30, maxLineGap=10)
            if lines is not None:
                for l in lines:
                    x1, y1, x2, y2 = l[0]
                    cv2.line(out, (x1, y1), (x2, y2), (255,0,0), 2)
        elif feature == 'circle':
            circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20, param1=50, param2=30, minRadius=0, maxRadius=0)
            if circles is not None:
                circles = np.uint16(np.around(circles))
                for i in circles[0,:]:
                    cv2.circle(out, (i[0], i[1]), i[2], (0,255,0), 2)
        elif feature == 'ellipse':
            contours, _ = cv2.findContours(gray, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for cnt in contours:
                if len(cnt) >= 5:
                    ellipse = cv2.fitEllipse(cnt)
                    cv2.ellipse(out, ellipse, (255,0,255), 2)
        elif feature == 'rectangle':
            contours, _ = cv2.findContours(gray, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for cnt in contours:
                x, y, w, h = cv2.boundingRect(cnt)
                cv2.rectangle(out, (x, y), (x+w, y+h), (0,255,255), 2)
        return out

    @staticmethod
    def find_min_enclosing(img: np.ndarray, obj_type: Literal['contour','rect','ellipse','circle']) -> np.ndarray:
        """
        16. Нахождение минимального описывающего объекта.
        """
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim==3 else img
        contours, _ = cv2.findContours(gray, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        out = img.copy()
        for cnt in contours:
            if obj_type == 'contour':
                hull = cv2.convexHull(cnt)
                cv2.drawContours(out, [hull], 0, (0,255,0), 2)
            elif obj_type == 'rect':
                rect = cv2.minAreaRect(cnt)
                box = cv2.boxPoints(rect)
                box = np.int0(box)
                cv2.drawContours(out, [box], 0, (255,0,0), 2)
            elif obj_type == 'ellipse' and len(cnt) >= 5:
                ellipse = cv2.fitEllipse(cnt)
                cv2.ellipse(out, ellipse, (255,0,255), 2)
            elif obj_type == 'circle':
                (x, y), radius = cv2.minEnclosingCircle(cnt)
                cv2.circle(out, (int(x), int(y)), int(radius), (0,255,255), 2)
        return out

    @staticmethod
    def find_min_inscribed(img: np.ndarray, obj_type: Literal['contour','rect','ellipse','circle']) -> np.ndarray:
        """
        17. Нахождение минимального вписанного объекта (аппроксимация).
        """
        # Для простоты: используем boundingRect, fitEllipse, minEnclosingCircle
        return ImgProcessor.find_min_enclosing(img, obj_type)

    # ==================================================================================================================
    # СОВМЕЩЕНИЕ ИЗОБРАЖЕНИЙ ===========================================================================================
    # ==================================================================================================================

    @staticmethod
    def blend_by_mask(img1: np.ndarray, img2: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        20. Наложение одного изображения на другое по маске.
        """
        return np.where(mask[...,None]>0, img2, img1)

    # Вставка одного изображения в другое по координатам
    @staticmethod
    def insert_image(img: np.ndarray, insert: np.ndarray, point: Tuple[int, int]) -> np.ndarray:
        """
        Вставляет изображение `insert` в изображение `img` с координатами левого верхнего угла `point`.
        """
        out = img.copy()
        h, w = insert.shape[:2]
        out[point[1]:point[1]+h, point[0]:point[0]+w] = insert
        return out

    @staticmethod
    def combine_masks(mask1: np.ndarray, mask2: np.ndarray, mode: Literal['AND','XOR','NOT']) -> np.ndarray:
        """
        22. Соединение масок по типу.
        """
        if mode == 'AND':
            return cv2.bitwise_and(mask1, mask2)
        elif mode == 'XOR':
            return cv2.bitwise_xor(mask1, mask2)
        elif mode == 'NOT':
            return cv2.bitwise_not(mask1)
        else:
            raise ValueError('Unknown mode')

    @staticmethod
    def create_shape_mask(shape: Tuple[int, int], mask_type: Literal['ellipse','rotated_rect','line','rotated_triangle'], params: dict) -> np.ndarray:
        """
        23. Создание бинарной маски по типу фигуры.
        """
        mask = np.zeros(shape, dtype=np.uint8)
        if mask_type == 'ellipse':
            cv2.ellipse(mask, params['center'], params['axes'], params.get('angle',0), 0, 360, 255, -1)
        elif mask_type == 'rotated_rect':
            box = cv2.boxPoints((params['center'], params['size'], params.get('angle',0)))
            box = np.int0(box)
            cv2.drawContours(mask, [box], 0, 255, -1)
        elif mask_type == 'line':
            cv2.line(mask, params['pt1'], params['pt2'], 255, params.get('thickness',1))
        elif mask_type == 'rotated_triangle':
            pts = np.array(params['points'], np.int32)
            cv2.fillPoly(mask, [pts], 255)
        else:
            raise ValueError('Unknown mask type')
        return mask

    @staticmethod
    def focus_stack(images: List[np.ndarray], method: Literal['laplacian', 'gradient'] = 'laplacian', 
                    smoothing_kernel_size: int = 5) -> np.ndarray:
        """
        Объединяет пакет снимков с разным фокусом в одно полностью четкое изображение.
        
        Функция обрабатывает серию изображений одного объекта (например, глаза), снятых с разными
        значениями фокуса камеры. Для каждого пикселя выбирается изображение, на котором он наиболее
        четкий, что позволяет получить полностью резкое изображение по всей глубине.
        
        Аргументы:
            images: Список изображений (np.ndarray) в формате BGR с разными значениями фокуса.
                   Все изображения должны иметь одинаковые размеры.
            method: Метод вычисления резкости:
                   - 'laplacian': Использует дисперсию лапласиана (рекомендуется)
                   - 'gradient': Использует величину градиента
            smoothing_kernel_size: Размер ядра для сглаживания карт резкости (нечетное число).
                                  Большее значение дает более плавные переходы между областями.
        
        Возвращает:
            np.ndarray: Объединенное изображение с максимальной резкостью по всей глубине.
        
        Пример:
            >>> focus_images = [img1, img2, img3, img4]  # снимки с разным фокусом
            >>> result = ImgProcessor.focus_stack(focus_images)
        """
        try:
            if not images or len(images) == 0:
                raise ValueError("Список изображений не может быть пустым")
            
            if len(images) == 1:
                return images[0].copy()
            
            # Проверка размеров всех изображений
            first_shape = images[0].shape
            for i, img in enumerate(images):
                if img.shape != first_shape:
                    raise ValueError(f"Все изображения должны иметь одинаковые размеры. "
                                   f"Изображение {i} имеет размер {img.shape}, ожидается {first_shape}")
            
            h, w = first_shape[:2]
            num_images = len(images)
            
            # Конвертируем все изображения в оттенки серого для вычисления резкости
            gray_images = []
            for img in images:
                if img.ndim == 3:
                    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                else:
                    gray = img.copy()
                gray_images.append(gray)
            
            # Вычисляем карты резкости для каждого изображения
            sharpness_maps = []
            
            if method == 'laplacian':
                # Используем дисперсию лапласиана в локальном окне
                kernel_size = 3
                laplacian_kernel = np.array([[0, -1, 0],
                                            [-1, 4, -1],
                                            [0, -1, 0]], dtype=np.float32)
                
                for gray in gray_images:
                    # Применяем лапласиан
                    laplacian = cv2.filter2D(gray.astype(np.float32), -1, laplacian_kernel)
                    # Вычисляем локальную дисперсию (мера резкости)
                    # Используем размытие для усреднения в окне
                    laplacian_sq = laplacian ** 2
                    # Применяем размытие для получения локальной дисперсии
                    local_variance = cv2.GaussianBlur(laplacian_sq, (smoothing_kernel_size, smoothing_kernel_size), 0)
                    sharpness_maps.append(local_variance)
            
            elif method == 'gradient':
                # Используем величину градиента
                for gray in gray_images:
                    # Вычисляем градиенты по X и Y
                    grad_x = cv2.Sobel(gray.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
                    grad_y = cv2.Sobel(gray.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
                    # Величина градиента
                    gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
                    # Сглаживаем для более стабильного выбора
                    gradient_magnitude = cv2.GaussianBlur(gradient_magnitude, 
                                                          (smoothing_kernel_size, smoothing_kernel_size), 0)
                    sharpness_maps.append(gradient_magnitude)
            
            else:
                raise ValueError(f"Неизвестный метод: {method}. Используйте 'laplacian' или 'gradient'")
            
            # Преобразуем список в массив для удобной работы
            sharpness_array = np.array(sharpness_maps)  # Shape: (num_images, h, w)
            
            # Находим индекс изображения с максимальной резкостью для каждого пикселя
            best_indices = np.argmax(sharpness_array, axis=0)  # Shape: (h, w)
            
            # Создаем результирующее изображение
            if images[0].ndim == 3:
                result = np.zeros((h, w, 3), dtype=images[0].dtype)
                for i in range(num_images):
                    mask = (best_indices == i)
                    result[mask] = images[i][mask]
            else:
                result = np.zeros((h, w), dtype=images[0].dtype)
                for i in range(num_images):
                    mask = (best_indices == i)
                    result[mask] = images[i][mask]
            
            return result
            
        except Exception as err:
            print(f"[ERROR]: Ошибка объединения изображений с разным фокусом: {str(err)}")
            # Возвращаем первое изображение в случае ошибки
            return images[0].copy() if images else np.array([])

    @staticmethod
    def focus_stack_aligned(images: List[np.ndarray], method: Literal['laplacian', 'gradient'] = 'laplacian',
                           smoothing_kernel_size: int = 5, alignment_method: Literal['feature', 'ecc'] = 'feature',
                           reference_index: int = 0) -> np.ndarray:
        """
        Объединяет пакет снимков с разным фокусом в одно полностью четкое изображение,
        учитывая микродвижения объекта между снимками.
        
        Функция сначала выравнивает все изображения относительно опорного (reference_index),
        компенсируя небольшие смещения и повороты глаза, затем применяет алгоритм focus stacking
        для получения полностью резкого изображения по всей глубине.
        
        Аргументы:
            images: Список изображений (np.ndarray) в формате BGR с разными значениями фокуса.
                   Все изображения должны иметь одинаковые размеры.
            method: Метод вычисления резкости для focus stacking:
                   - 'laplacian': Использует дисперсию лапласиана (рекомендуется)
                   - 'gradient': Использует величину градиента
            smoothing_kernel_size: Размер ядра для сглаживания карт резкости (нечетное число).
                                  Большее значение дает более плавные переходы между областями.
            alignment_method: Метод выравнивания изображений:
                            - 'feature': Использует feature matching с гомографией (рекомендуется)
                            - 'ecc': Использует Enhanced Correlation Coefficient для аффинного преобразования
            reference_index: Индекс опорного изображения, относительно которого выравниваются остальные.
                            По умолчанию 0 (первое изображение).
        
        Возвращает:
            np.ndarray: Объединенное и выровненное изображение с максимальной резкостью по всей глубине.
        
        Пример:
            >>> focus_images = [img1, img2, img3, img4]  # снимки с разным фокусом и небольшими смещениями
            >>> result = ImgProcessor.focus_stack_aligned(focus_images)
        """
        start_time = time.time()
        print(f"[FOCUS_STACK_ALIGNED] Начало обработки: {len(images)} изображений")
        print(f"[FOCUS_STACK_ALIGNED] Параметры: method={method}, alignment_method={alignment_method}, "
              f"reference_index={reference_index}, smoothing_kernel_size={smoothing_kernel_size}")
        
        try:
            if not images or len(images) == 0:
                raise ValueError("Список изображений не может быть пустым")
            
            if len(images) == 1:
                print(f"[FOCUS_STACK_ALIGNED] Только одно изображение, возвращаем его без обработки")
                return images[0].copy()
            
            if reference_index < 0 or reference_index >= len(images):
                raise ValueError(f"Индекс опорного изображения {reference_index} вне допустимого диапазона [0, {len(images)-1}]")
            
            # Проверка размеров всех изображений
            first_shape = images[0].shape
            print(f"[FOCUS_STACK_ALIGNED] Размер изображений: {first_shape}")
            
            for i, img in enumerate(images):
                if img.shape != first_shape:
                    raise ValueError(f"Все изображения должны иметь одинаковые размеры. "
                                   f"Изображение {i} имеет размер {img.shape}, ожидается {first_shape}")
            
            h, w = first_shape[:2]
            num_images = len(images)
            
            # Опорное изображение
            reference_img = images[reference_index]
            print(f"[FOCUS_STACK_ALIGNED] Опорное изображение: индекс {reference_index}")
            
            # Создаем список выровненных изображений в исходном порядке
            aligned_images = [None] * num_images
            aligned_images[reference_index] = reference_img.copy()  # Опорное изображение не нужно выравнивать
            
            # Статистика выравнивания
            alignment_success_count = 0
            alignment_failed_indices = []
            
            # Выравниваем все изображения относительно опорного
            print(f"[FOCUS_STACK_ALIGNED] Начало выравнивания {num_images - 1} изображений методом '{alignment_method}'...")
            for i in range(num_images):
                if i == reference_index:
                    continue
                
                align_start = time.time()
                try:
                    if alignment_method == 'feature':
                        aligned = ImgProcessor._align_image_features(images[i], reference_img, image_index=i)
                    elif alignment_method == 'ecc':
                        aligned = ImgProcessor._align_image_ecc(images[i], reference_img, image_index=i)
                    else:
                        raise ValueError(f"Неизвестный метод выравнивания: {alignment_method}")
                    
                    aligned_images[i] = aligned
                    alignment_success_count += 1
                    align_time = time.time() - align_start
                    print(f"[FOCUS_STACK_ALIGNED] ✓ Изображение {i} успешно выровнено за {align_time:.3f}с")
                        
                except Exception as align_err:
                    alignment_failed_indices.append(i)
                    align_time = time.time() - align_start
                    print(f"[FOCUS_STACK_ALIGNED] ✗ Изображение {i} не удалось выровнять за {align_time:.3f}с: {str(align_err)}")
                    # Используем исходное изображение, если выравнивание не удалось
                    aligned_images[i] = images[i].copy()
            
            print(f"[FOCUS_STACK_ALIGNED] Выравнивание завершено: успешно {alignment_success_count}/{num_images - 1}, "
                  f"неудачно {len(alignment_failed_indices)}")
            if alignment_failed_indices:
                print(f"[FOCUS_STACK_ALIGNED] Индексы изображений без выравнивания: {alignment_failed_indices}")
            
            # Теперь применяем focus stacking к выровненным изображениям
            print(f"[FOCUS_STACK_ALIGNED] Применение focus stacking методом '{method}'...")
            stack_start = time.time()
            result = ImgProcessor.focus_stack(aligned_images, method, smoothing_kernel_size)
            stack_time = time.time() - stack_start
            total_time = time.time() - start_time
            
            print(f"[FOCUS_STACK_ALIGNED] Focus stacking завершен за {stack_time:.3f}с")
            print(f"[FOCUS_STACK_ALIGNED] ✓ Обработка завершена успешно за {total_time:.3f}с")
            print(f"[FOCUS_STACK_ALIGNED] Использовано изображений: {num_images}, "
                  f"выровнено: {alignment_success_count + 1} (включая опорное)")
            
            return result
            
        except Exception as err:
            print(f"[ERROR]: Ошибка объединения изображений с разным фокусом с учетом выравнивания: {str(err)}")
            # Возвращаем опорное изображение в случае ошибки
            return images[reference_index].copy() if images else np.array([])

    @staticmethod
    def _align_image_features(img: np.ndarray, reference: np.ndarray, image_index: int = -1) -> np.ndarray:
        """
        Выравнивает изображение относительно опорного используя feature matching и гомографию.
        
        Аргументы:
            img: Изображение для выравнивания
            reference: Опорное изображение
            image_index: Индекс изображения для логирования (опционально)
        
        Возвращает:
            np.ndarray: Выровненное изображение
        """
        img_idx_str = f"[{image_index}]" if image_index >= 0 else ""
        
        # Конвертируем в оттенки серого
        gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
        gray_ref = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY) if reference.ndim == 3 else reference
        
        # Используем ORB детектор (быстрый и не требует дополнительных модулей)
        orb = cv2.ORB_create(nfeatures=5000)
        
        # Находим ключевые точки и дескрипторы
        kp1, des1 = orb.detectAndCompute(gray_img, None)
        kp2, des2 = orb.detectAndCompute(gray_ref, None)
        
        kp1_count = len(kp1) if kp1 else 0
        kp2_count = len(kp2) if kp2 else 0
        des1_count = len(des1) if des1 is not None else 0
        des2_count = len(des2) if des2 is not None else 0
        
        print(f"[ALIGN_FEATURES]{img_idx_str} Найдено ключевых точек: изображение={kp1_count}, опорное={kp2_count}")
        print(f"[ALIGN_FEATURES]{img_idx_str} Дескрипторов: изображение={des1_count}, опорное={des2_count}")
        
        if des1 is None or des2 is None or len(des1) < 4 or len(des2) < 4:
            print(f"[ALIGN_FEATURES]{img_idx_str} ✗ Недостаточно ключевых точек для выравнивания (минимум 4)")
            raise ValueError(f"Недостаточно ключевых точек: des1={des1_count}, des2={des2_count}")
        
        # Сопоставляем дескрипторы
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
        matches = bf.knnMatch(des1, des2, k=2)
        
        total_matches = len(matches)
        print(f"[ALIGN_FEATURES]{img_idx_str} Всего совпадений дескрипторов: {total_matches}")
        
        # Применяем ratio test для фильтрации хороших совпадений
        good_matches = []
        if len(matches) > 0 and len(matches[0]) == 2:
            for match_pair in matches:
                if len(match_pair) == 2:
                    m, n = match_pair
                    if m.distance < 0.75 * n.distance:
                        good_matches.append(m)
        
        good_matches_count = len(good_matches)
        print(f"[ALIGN_FEATURES]{img_idx_str} Хороших совпадений после ratio test: {good_matches_count}/{total_matches}")
        
        if len(good_matches) < 4:
            print(f"[ALIGN_FEATURES]{img_idx_str} ✗ Недостаточно хороших совпадений для гомографии (минимум 4, получено {good_matches_count})")
            raise ValueError(f"Недостаточно хороших совпадений: {good_matches_count}")
        
        # Извлекаем координаты совпадающих точек
        src_pts = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
        dst_pts = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)
        
        # Находим гомографию с использованием RANSAC
        H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
        
        inliers_count = np.sum(mask) if mask is not None else 0
        print(f"[ALIGN_FEATURES]{img_idx_str} Inliers в гомографии: {inliers_count}/{good_matches_count}")
        
        if H is None:
            print(f"[ALIGN_FEATURES]{img_idx_str} ✗ Не удалось найти гомографию")
            raise ValueError("Не удалось найти гомографию")
        
        # Применяем гомографию для выравнивания
        h, w = reference.shape[:2]
        aligned = cv2.warpPerspective(img, H, (w, h), flags=cv2.INTER_LINEAR,
                                     borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
        
        print(f"[ALIGN_FEATURES]{img_idx_str} ✓ Выравнивание успешно: использовано {inliers_count} inliers")
        
        return aligned

    @staticmethod
    def _align_image_ecc(img: np.ndarray, reference: np.ndarray, image_index: int = -1) -> np.ndarray:
        """
        Выравнивает изображение относительно опорного используя Enhanced Correlation Coefficient (ECC).
        
        Аргументы:
            img: Изображение для выравнивания
            reference: Опорное изображение
            image_index: Индекс изображения для логирования (опционально)
        
        Возвращает:
            np.ndarray: Выровненное изображение
        """
        img_idx_str = f"[{image_index}]" if image_index >= 0 else ""
        
        # Конвертируем в оттенки серого
        gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
        gray_ref = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY) if reference.ndim == 3 else reference
        
        # Определяем тип преобразования (аффинное для небольших смещений)
        warp_mode = cv2.MOTION_AFFINE
        warp_matrix = np.eye(2, 3, dtype=np.float32)
        
        # Критерии остановки для ECC
        criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 50, 0.001)
        
        try:
            print(f"[ALIGN_ECC]{img_idx_str} Поиск аффинного преобразования методом ECC...")
            # Находим матрицу преобразования
            cc, warp_matrix = cv2.findTransformECC(gray_ref, gray_img, warp_matrix, warp_mode, criteria)
            
            print(f"[ALIGN_ECC]{img_idx_str} Коэффициент корреляции: {cc:.4f}")
            
            # Применяем преобразование
            h, w = reference.shape[:2]
            if img.ndim == 3:
                aligned = cv2.warpAffine(img, warp_matrix, (w, h), flags=cv2.INTER_LINEAR,
                                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
            else:
                aligned = cv2.warpAffine(img, warp_matrix, (w, h), flags=cv2.INTER_LINEAR,
                                         borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            
            print(f"[ALIGN_ECC]{img_idx_str} ✓ Выравнивание успешно (CC={cc:.4f})")
            return aligned
            
        except Exception as e:
            print(f"[ALIGN_ECC]{img_idx_str} ✗ Ошибка ECC выравнивания: {str(e)}")
            # Если ECC не сработал, возвращаем исходное изображение
            raise