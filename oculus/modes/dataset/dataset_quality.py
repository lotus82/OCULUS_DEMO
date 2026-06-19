"""
Модуль для оценки качества работы сегментатора, детектора и OBB-детектора.
Поддерживает метрики: IoU, Dice, Precision, Recall, F1-score и другие.
"""
import os
import cv2
import numpy as np
from typing import Union, List, Tuple, Optional, Dict
from dataclasses import dataclass
import math


@dataclass
class SegmentationMetrics:
    """Результаты метрик для сегментации"""
    iou: float
    dice: float
    precision: float
    recall: float
    f1_score: float
    accuracy: float
    hausdorff_distance: Optional[float] = None


@dataclass
class DetectionMetrics:
    """Результаты метрик для детекции"""
    iou: float
    precision: float
    recall: float
    f1_score: float
    center_distance: Optional[float] = None


@dataclass
class OBBMetrics:
    """Результаты метрик для OBB-детекции"""
    iou: float
    precision: float
    recall: float
    f1_score: float
    angle_difference: Optional[float] = None
    center_distance: Optional[float] = None


class DatasetQuality:
    """
    Класс для оценки качества работы сегментатора, детектора и OBB-детектора.
    
    Поддерживает следующие типы входных данных:
    - Маски (np.ndarray) для сегментации
    - Координаты bounding boxes для детекции
    - Координаты oriented bounding boxes для OBB-детекции
    """
    
    def __init__(self, iou_threshold: float = 0.5):
        """
        Инициализация класса оценки качества.
        
        Args:
            iou_threshold: Порог IoU для определения совпадения детекций (по умолчанию 0.5)
        """
        self.iou_threshold = iou_threshold
    
    # ==================== СЕГМЕНТАЦИЯ ====================
    
    def evaluate_segmentation(
        self,
        pred_mask: np.ndarray,
        gt_mask: np.ndarray,
        compute_hausdorff: bool = False
    ) -> SegmentationMetrics:
        """
        Оценка качества сегментации по маскам.
        
        Args:
            pred_mask: Предсказанная маска (бинарная или с классами)
            gt_mask: Ground truth маска (бинарная или с классами)
            compute_hausdorff: Вычислять ли расстояние Хаусдорфа (может быть медленным)
        
        Returns:
            SegmentationMetrics: Объект с метриками сегментации
        """
        # Нормализация масок до бинарных
        pred_binary = self._normalize_mask(pred_mask)
        gt_binary = self._normalize_mask(gt_mask)
        
        # Проверка совместимости размеров
        if pred_binary.shape != gt_binary.shape:
            raise ValueError(
                f"Размеры масок не совпадают: pred {pred_binary.shape}, gt {gt_binary.shape}"
            )
        
        # Вычисление метрик
        iou = self._compute_iou_mask(pred_binary, gt_binary)
        dice = self._compute_dice(pred_binary, gt_binary)
        precision = self._compute_precision_mask(pred_binary, gt_binary)
        recall = self._compute_recall_mask(pred_binary, gt_binary)
        f1_score = self._compute_f1_score(precision, recall)
        accuracy = self._compute_accuracy_mask(pred_binary, gt_binary)
        
        hausdorff = None
        if compute_hausdorff:
            hausdorff = self._compute_hausdorff_distance(pred_binary, gt_binary)
        
        return SegmentationMetrics(
            iou=iou,
            dice=dice,
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            accuracy=accuracy,
            hausdorff_distance=hausdorff
        )
    
    def evaluate_segmentation_batch(
        self,
        pred_masks: List[np.ndarray],
        gt_masks: List[np.ndarray],
        compute_hausdorff: bool = False
    ) -> Dict[str, float]:
        """
        Оценка качества сегментации для батча масок.
        
        Args:
            pred_masks: Список предсказанных масок
            gt_masks: Список ground truth масок
            compute_hausdorff: Вычислять ли расстояние Хаусдорфа
        
        Returns:
            Dict: Словарь со средними значениями метрик
        """
        if len(pred_masks) != len(gt_masks):
            raise ValueError(
                f"Количество масок не совпадает: pred {len(pred_masks)}, gt {len(gt_masks)}"
            )
        
        metrics_list = []
        for pred, gt in zip(pred_masks, gt_masks):
            metrics = self.evaluate_segmentation(pred, gt, compute_hausdorff)
            metrics_list.append(metrics)
        
        # Вычисление средних значений
        avg_metrics = {
            'mean_iou': np.mean([m.iou for m in metrics_list]),
            'mean_dice': np.mean([m.dice for m in metrics_list]),
            'mean_precision': np.mean([m.precision for m in metrics_list]),
            'mean_recall': np.mean([m.recall for m in metrics_list]),
            'mean_f1_score': np.mean([m.f1_score for m in metrics_list]),
            'mean_accuracy': np.mean([m.accuracy for m in metrics_list]),
        }
        
        if compute_hausdorff:
            hausdorff_values = [m.hausdorff_distance for m in metrics_list if m.hausdorff_distance is not None]
            if hausdorff_values:
                avg_metrics['mean_hausdorff_distance'] = np.mean(hausdorff_values)
        
        return avg_metrics
    
    # ==================== ДЕТЕКЦИЯ ====================
    
    def evaluate_detection(
        self,
        pred_boxes: Union[List[Tuple], np.ndarray],
        gt_boxes: Union[List[Tuple], np.ndarray],
        image_shape: Optional[Tuple[int, int]] = None
    ) -> DetectionMetrics:
        """
        Оценка качества детекции по bounding boxes.
        
        Args:
            pred_boxes: Предсказанные bounding boxes в формате [(x1, y1, x2, y2), ...]
                       или np.ndarray shape (N, 4)
            gt_boxes: Ground truth bounding boxes в том же формате
            image_shape: Размер изображения (height, width) для вычисления центральных расстояний
        
        Returns:
            DetectionMetrics: Объект с метриками детекции
        """
        pred_boxes = np.array(pred_boxes) if not isinstance(pred_boxes, np.ndarray) else pred_boxes
        gt_boxes = np.array(gt_boxes) if not isinstance(gt_boxes, np.ndarray) else gt_boxes
        
        if len(pred_boxes) == 0 and len(gt_boxes) == 0:
            return DetectionMetrics(iou=1.0, precision=1.0, recall=1.0, f1_score=1.0, center_distance=0.0)
        
        if len(pred_boxes) == 0:
            return DetectionMetrics(iou=0.0, precision=0.0, recall=0.0, f1_score=0.0, center_distance=None)
        
        if len(gt_boxes) == 0:
            return DetectionMetrics(iou=0.0, precision=0.0, recall=0.0, f1_score=0.0, center_distance=None)
        
        # Вычисление матрицы IoU для всех пар
        iou_matrix = self._compute_iou_matrix_boxes(pred_boxes, gt_boxes)
        
        # Сопоставление предсказаний с ground truth (жадный алгоритм)
        matches = self._match_boxes(iou_matrix, self.iou_threshold)
        
        # Вычисление метрик
        tp = len(matches)
        fp = len(pred_boxes) - tp
        fn = len(gt_boxes) - tp
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1_score = self._compute_f1_score(precision, recall)
        
        # Средний IoU для совпавших пар
        matched_ious = [iou_matrix[p_idx, g_idx] for p_idx, g_idx in matches]
        mean_iou = np.mean(matched_ious) if matched_ious else 0.0
        
        # Вычисление среднего расстояния между центрами
        center_distance = None
        if image_shape is not None and matches:
            distances = []
            for p_idx, g_idx in matches:
                pred_center = self._get_box_center(pred_boxes[p_idx])
                gt_center = self._get_box_center(gt_boxes[g_idx])
                dist = np.sqrt(np.sum((pred_center - gt_center) ** 2))
                distances.append(dist)
            center_distance = np.mean(distances) if distances else None
        
        return DetectionMetrics(
            iou=mean_iou,
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            center_distance=center_distance
        )
    
    # ==================== OBB-ДЕТЕКЦИЯ ====================
    
    def evaluate_obb(
        self,
        pred_obbs: Union[List[Dict], List[Tuple]],
        gt_obbs: Union[List[Dict], List[Tuple]],
        image_shape: Optional[Tuple[int, int]] = None
    ) -> OBBMetrics:
        """
        Оценка качества OBB-детекции по oriented bounding boxes.
        
        Args:
            pred_obbs: Предсказанные OBB в формате:
                      - Список словарей: [{'center': (x, y), 'size': (w, h), 'angle': angle}, ...]
                      - Список кортежей: [(center, size, angle), ...]
                      - Список точек: [[(x1, y1), (x2, y2), (x3, y3), (x4, y4)], ...]
            gt_obbs: Ground truth OBB в том же формате
            image_shape: Размер изображения (height, width) для вычисления центральных расстояний
        
        Returns:
            OBBMetrics: Объект с метриками OBB-детекции
        """
        # Нормализация формата OBB
        pred_obbs_normalized = [self._normalize_obb(obb) for obb in pred_obbs]
        gt_obbs_normalized = [self._normalize_obb(obb) for obb in gt_obbs]
        
        if len(pred_obbs_normalized) == 0 and len(gt_obbs_normalized) == 0:
            return OBBMetrics(iou=1.0, precision=1.0, recall=1.0, f1_score=1.0, angle_difference=0.0, center_distance=0.0)
        
        if len(pred_obbs_normalized) == 0:
            return OBBMetrics(iou=0.0, precision=0.0, recall=0.0, f1_score=0.0, angle_difference=None, center_distance=None)
        
        if len(gt_obbs_normalized) == 0:
            return OBBMetrics(iou=0.0, precision=0.0, recall=0.0, f1_score=0.0, angle_difference=None, center_distance=None)
        
        # Вычисление матрицы IoU для всех пар
        iou_matrix = self._compute_iou_matrix_obb(pred_obbs_normalized, gt_obbs_normalized)
        
        # Сопоставление предсказаний с ground truth
        matches = self._match_boxes(iou_matrix, self.iou_threshold)
        
        # Вычисление метрик
        tp = len(matches)
        fp = len(pred_obbs_normalized) - tp
        fn = len(gt_obbs_normalized) - tp
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1_score = self._compute_f1_score(precision, recall)
        
        # Средний IoU для совпавших пар
        matched_ious = [iou_matrix[p_idx, g_idx] for p_idx, g_idx in matches]
        mean_iou = np.mean(matched_ious) if matched_ious else 0.0
        
        # Вычисление среднего различия углов и расстояния между центрами
        angle_difference = None
        center_distance = None
        
        if matches:
            angles = []
            distances = []
            for p_idx, g_idx in matches:
                pred_obb = pred_obbs_normalized[p_idx]
                gt_obb = gt_obbs_normalized[g_idx]
                
                # Разница углов
                angle_diff = abs(pred_obb['angle'] - gt_obb['angle'])
                angle_diff = min(angle_diff, 180 - angle_diff)  # Учитываем периодичность угла
                angles.append(angle_diff)
                
                # Расстояние между центрами
                if image_shape is not None:
                    pred_center = np.array(pred_obb['center'])
                    gt_center = np.array(gt_obb['center'])
                    dist = np.sqrt(np.sum((pred_center - gt_center) ** 2))
                    distances.append(dist)
            
            angle_difference = np.mean(angles) if angles else None
            center_distance = np.mean(distances) if distances else None
        
        return OBBMetrics(
            iou=mean_iou,
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            angle_difference=angle_difference,
            center_distance=center_distance
        )
    
    # ==================== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ====================
    
    def _normalize_mask(self, mask: np.ndarray) -> np.ndarray:
        """Нормализация маски до бинарного формата"""
        if mask.dtype != np.uint8:
            mask = mask.astype(np.uint8)
        
        # Если маска не бинарная, делаем её бинарной
        if len(mask.shape) == 3:
            mask = cv2.cvtColor(mask, cv2.COLOR_BGR2GRAY)
        
        # Бинаризация
        _, binary = cv2.threshold(mask, 127, 255, cv2.THRESH_BINARY)
        return binary > 0
    
    def _compute_iou_mask(self, pred: np.ndarray, gt: np.ndarray) -> float:
        """Вычисление IoU для масок"""
        intersection = np.logical_and(pred, gt).sum()
        union = np.logical_or(pred, gt).sum()
        return intersection / union if union > 0 else 0.0
    
    def _compute_dice(self, pred: np.ndarray, gt: np.ndarray) -> float:
        """Вычисление коэффициента Dice (F1-score для масок)"""
        intersection = np.logical_and(pred, gt).sum()
        dice = (2.0 * intersection) / (pred.sum() + gt.sum()) if (pred.sum() + gt.sum()) > 0 else 0.0
        return dice
    
    def _compute_precision_mask(self, pred: np.ndarray, gt: np.ndarray) -> float:
        """Вычисление Precision для масок"""
        intersection = np.logical_and(pred, gt).sum()
        return intersection / pred.sum() if pred.sum() > 0 else 0.0
    
    def _compute_recall_mask(self, pred: np.ndarray, gt: np.ndarray) -> float:
        """Вычисление Recall для масок"""
        intersection = np.logical_and(pred, gt).sum()
        return intersection / gt.sum() if gt.sum() > 0 else 0.0
    
    def _compute_accuracy_mask(self, pred: np.ndarray, gt: np.ndarray) -> float:
        """Вычисление Accuracy для масок"""
        correct = np.equal(pred, gt).sum()
        total = pred.size
        return correct / total if total > 0 else 0.0
    
    def _compute_f1_score(self, precision: float, recall: float) -> float:
        """Вычисление F1-score"""
        return (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    
    def _compute_hausdorff_distance(self, pred: np.ndarray, gt: np.ndarray) -> Optional[float]:
        """
        Вычисление расстояния Хаусдорфа между контурами масок.
        Может быть медленным для больших масок.
        """
        try:
            # Нахождение контуров
            pred_contours, _ = cv2.findContours(
                pred.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            gt_contours, _ = cv2.findContours(
                gt.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            if len(pred_contours) == 0 or len(gt_contours) == 0:
                return None
            
            # Объединение всех контуров
            pred_points = np.vstack(pred_contours).reshape(-1, 2)
            gt_points = np.vstack(gt_contours).reshape(-1, 2)
            
            # Вычисление расстояния Хаусдорфа
            max_dist = 0.0
            for p_point in pred_points:
                min_dist = np.min(np.sqrt(np.sum((gt_points - p_point) ** 2, axis=1)))
                max_dist = max(max_dist, min_dist)
            
            for g_point in gt_points:
                min_dist = np.min(np.sqrt(np.sum((pred_points - g_point) ** 2, axis=1)))
                max_dist = max(max_dist, min_dist)
            
            return max_dist
        except Exception:
            return None
    
    def _compute_iou_boxes(self, box1: np.ndarray, box2: np.ndarray) -> float:
        """Вычисление IoU для двух bounding boxes"""
        x1_min, y1_min, x1_max, y1_max = box1
        x2_min, y2_min, x2_max, y2_max = box2
        
        # Пересечение
        inter_x_min = max(x1_min, x2_min)
        inter_y_min = max(y1_min, y2_min)
        inter_x_max = min(x1_max, x2_max)
        inter_y_max = min(y1_max, y2_max)
        
        if inter_x_max <= inter_x_min or inter_y_max <= inter_y_min:
            return 0.0
        
        inter_area = (inter_x_max - inter_x_min) * (inter_y_max - inter_y_min)
        
        # Объединение
        box1_area = (x1_max - x1_min) * (y1_max - y1_min)
        box2_area = (x2_max - x2_min) * (y2_max - y2_min)
        union_area = box1_area + box2_area - inter_area
        
        return inter_area / union_area if union_area > 0 else 0.0
    
    def _compute_iou_matrix_boxes(self, pred_boxes: np.ndarray, gt_boxes: np.ndarray) -> np.ndarray:
        """Вычисление матрицы IoU для всех пар bounding boxes"""
        n_pred = len(pred_boxes)
        n_gt = len(gt_boxes)
        iou_matrix = np.zeros((n_pred, n_gt))
        
        for i in range(n_pred):
            for j in range(n_gt):
                iou_matrix[i, j] = self._compute_iou_boxes(pred_boxes[i], gt_boxes[j])
        
        return iou_matrix
    
    def _compute_iou_obb(self, obb1: Dict, obb2: Dict) -> float:
        """Вычисление IoU для двух oriented bounding boxes"""
        # Преобразование OBB в точки
        points1 = self._obb_to_points(obb1)
        points2 = self._obb_to_points(obb2)
        
        # Вычисление IoU через пересечение полигонов
        return self._compute_polygon_iou(points1, points2)
    
    def _compute_iou_matrix_obb(self, pred_obbs: List[Dict], gt_obbs: List[Dict]) -> np.ndarray:
        """Вычисление матрицы IoU для всех пар OBB"""
        n_pred = len(pred_obbs)
        n_gt = len(gt_obbs)
        iou_matrix = np.zeros((n_pred, n_gt))
        
        for i in range(n_pred):
            for j in range(n_gt):
                iou_matrix[i, j] = self._compute_iou_obb(pred_obbs[i], gt_obbs[j])
        
        return iou_matrix
    
    def _obb_to_points(self, obb: Dict) -> np.ndarray:
        """Преобразование OBB в массив точек"""
        center = obb['center']
        size = obb['size']
        angle = obb['angle']
        
        # Использование cv2.boxPoints для получения точек повернутого прямоугольника
        box = ((center[0], center[1]), (size[0], size[1]), angle)
        points = cv2.boxPoints(box)
        return points.astype(np.float32)
    
    def _compute_polygon_iou(self, poly1: np.ndarray, poly2: np.ndarray) -> float:
        """Вычисление IoU для двух полигонов"""
        try:
            # Вычисление пересечения полигонов
            intersection = self._polygon_intersection(poly1, poly2)
            
            # Вычисление площадей
            area1 = cv2.contourArea(poly1)
            area2 = cv2.contourArea(poly2)
            
            # IoU = intersection / union
            union = area1 + area2 - intersection
            return intersection / union if union > 0 else 0.0
        except Exception:
            return 0.0
    
    def _polygon_intersection(self, poly1: np.ndarray, poly2: np.ndarray) -> float:
        """Вычисление площади пересечения двух полигонов"""
        try:
            # Преобразование в формат для cv2
            poly1_int = poly1.astype(np.int32)
            poly2_int = poly2.astype(np.int32)
            
            # Создание масок для каждого полигона
            # Определяем размеры изображения
            x_min = min(poly1_int[:, 0].min(), poly2_int[:, 0].min())
            x_max = max(poly1_int[:, 0].max(), poly2_int[:, 0].max())
            y_min = min(poly1_int[:, 1].min(), poly2_int[:, 1].min())
            y_max = max(poly1_int[:, 1].max(), poly2_int[:, 1].max())
            
            width = int(x_max - x_min) + 2
            height = int(y_max - y_min) + 2
            
            mask1 = np.zeros((height, width), dtype=np.uint8)
            mask2 = np.zeros((height, width), dtype=np.uint8)
            
            # Смещение координат
            poly1_offset = poly1_int - [x_min, y_min] + [1, 1]
            poly2_offset = poly2_int - [x_min, y_min] + [1, 1]
            
            cv2.fillPoly(mask1, [poly1_offset], 255)
            cv2.fillPoly(mask2, [poly2_offset], 255)
            
            # Пересечение
            intersection_mask = cv2.bitwise_and(mask1, mask2)
            intersection_area = np.sum(intersection_mask > 0)
            
            return float(intersection_area)
        except Exception:
            return 0.0
    
    def _normalize_obb(self, obb: Union[Dict, Tuple, List]) -> Dict:
        """Нормализация формата OBB к словарю"""
        if isinstance(obb, dict):
            return obb
        elif isinstance(obb, tuple) and len(obb) == 3:
            # Формат: (center, size, angle)
            center, size, angle = obb
            return {'center': center, 'size': size, 'angle': angle}
        elif isinstance(obb, (list, np.ndarray)) and len(obb) == 4:
            # Формат: список из 4 точек
            points = np.array(obb)
            # Вычисление center, size, angle из точек
            rect = cv2.minAreaRect(points)
            center = rect[0]
            size = rect[1]
            angle = rect[2]
            return {'center': center, 'size': size, 'angle': angle}
        else:
            raise ValueError(f"Неизвестный формат OBB: {type(obb)}")
    
    def _match_boxes(self, iou_matrix: np.ndarray, threshold: float) -> List[Tuple[int, int]]:
        """
        Сопоставление предсказаний с ground truth на основе IoU.
        Использует жадный алгоритм для максимизации общего IoU.
        """
        matches = []
        used_pred = set()
        used_gt = set()
        
        # Создаем список всех пар с их IoU, отсортированный по убыванию
        pairs = []
        for i in range(iou_matrix.shape[0]):
            for j in range(iou_matrix.shape[1]):
                if iou_matrix[i, j] >= threshold:
                    pairs.append((iou_matrix[i, j], i, j))
        
        pairs.sort(reverse=True, key=lambda x: x[0])
        
        # Жадное сопоставление
        for iou, pred_idx, gt_idx in pairs:
            if pred_idx not in used_pred and gt_idx not in used_gt:
                matches.append((pred_idx, gt_idx))
                used_pred.add(pred_idx)
                used_gt.add(gt_idx)
        
        return matches
    
    def _get_box_center(self, box: np.ndarray) -> np.ndarray:
        """Получение центра bounding box"""
        x1, y1, x2, y2 = box
        return np.array([(x1 + x2) / 2, (y1 + y2) / 2])


# ==================== ПАЙПЛАЙН ОЦЕНКИ КАЧЕСТВА ====================

@dataclass
class ValidationReport:
    """Отчет о валидации нейронной сети"""
    task_type: str  # 'segmentation', 'detection', 'obb'
    total_samples: int
    successful_samples: int
    failed_samples: int
    metrics_summary: Dict[str, float]
    per_sample_metrics: List[Dict]
    errors: List[str]


class ValidationPipeline:
    """
    Пайплайн для оценки качества нейронной сети на валидационном датасете.
    
    Поддерживает три типа задач:
    - segmentation: оценка качества сегментации по маскам
    - detection: оценка качества детекции по bounding boxes
    - obb: оценка качества OBB-детекции по oriented bounding boxes
    """
    
    def __init__(
        self,
        dataset_path: str,
        task_type: str = 'segmentation',
        iou_threshold: float = 0.5,
        compute_hausdorff: bool = False
    ):
        """
        Инициализация пайплайна валидации.
        
        Args:
            dataset_path: Путь к валидационному датасету (должен содержать папки images/ и data/)
            task_type: Тип задачи ('segmentation', 'detection', 'obb')
            iou_threshold: Порог IoU для определения совпадения детекций
            compute_hausdorff: Вычислять ли расстояние Хаусдорфа для сегментации (медленно)
        """
        self.dataset_path = dataset_path
        self.task_type = task_type.lower()
        self.compute_hausdorff = compute_hausdorff
        
        if self.task_type not in ['segmentation', 'detection', 'obb']:
            raise ValueError(f"Неизвестный тип задачи: {task_type}. Допустимые: 'segmentation', 'detection', 'obb'")
        
        self.quality_evaluator = DatasetQuality(iou_threshold=iou_threshold)
        
        # Пути к папкам датасета
        self.images_path = os.path.join(dataset_path, 'images')
        self.annotations_path = os.path.join(dataset_path, 'data')
        
        if not os.path.exists(self.images_path):
            raise ValueError(f"Папка с изображениями не найдена: {self.images_path}")
        if not os.path.exists(self.annotations_path):
            raise ValueError(f"Папка с аннотациями не найдена: {self.annotations_path}")
    
    def evaluate(
        self,
        model_predictor: callable,
        image_extensions: Optional[List[str]] = None,
        annotation_loader: Optional[callable] = None,
        max_samples: Optional[int] = None,
        verbose: bool = True
    ) -> ValidationReport:
        """
        Запуск оценки качества нейронной сети на валидационном датасете.
        
        Args:
            model_predictor: Функция, принимающая изображение (np.ndarray) и возвращающая предсказания.
                           Для segmentation: должна возвращать маску (np.ndarray)
                           Для detection: должна возвращать список bounding boxes [(x1, y1, x2, y2), ...]
                           Для obb: должна возвращать список OBB [{'center': (x, y), 'size': (w, h), 'angle': angle}, ...]
            image_extensions: Список расширений изображений для поиска (по умолчанию: ['.png', '.jpg', '.jpeg'])
            annotation_loader: Опциональная функция для загрузки аннотаций из JSON.
                              Если None, используется стандартный загрузчик.
                              Должна принимать путь к JSON и возвращать ground truth данные.
            max_samples: Максимальное количество образцов для обработки (None = все)
            verbose: Выводить ли прогресс обработки
        
        Returns:
            ValidationReport: Отчет с результатами валидации
        """
        if image_extensions is None:
            image_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.tiff']
        
        # Получение списка изображений
        image_files = self._get_image_files(image_extensions)
        
        if len(image_files) == 0:
            raise ValueError(f"Не найдено изображений в папке: {self.images_path}")
        
        if max_samples is not None:
            image_files = image_files[:max_samples]
        
        if verbose:
            print(f"Найдено {len(image_files)} изображений для валидации")
            print(f"Тип задачи: {self.task_type}")
        
        # Инициализация загрузчика аннотаций
        if annotation_loader is None:
            annotation_loader = self._default_annotation_loader
        
        # Обработка каждого изображения
        successful_samples = 0
        failed_samples = 0
        per_sample_metrics = []
        all_metrics = []
        errors = []
        
        for idx, image_file in enumerate(image_files):
            if verbose and (idx + 1) % 10 == 0:
                print(f"Обработано: {idx + 1}/{len(image_files)}")
            
            try:
                # Загрузка изображения
                image = cv2.imread(image_file)
                if image is None:
                    errors.append(f"Не удалось загрузить изображение: {image_file}")
                    failed_samples += 1
                    continue
                
                # Получение предсказания от модели
                try:
                    prediction = model_predictor(image)
                except Exception as e:
                    errors.append(f"Ошибка предсказания для {os.path.basename(image_file)}: {str(e)}")
                    failed_samples += 1
                    continue
                
                # Загрузка ground truth аннотации
                annotation_file = self._get_annotation_file(image_file)
                if not os.path.exists(annotation_file):
                    errors.append(f"Аннотация не найдена: {annotation_file}")
                    failed_samples += 1
                    continue
                
                try:
                    ground_truth = annotation_loader(annotation_file)
                except Exception as e:
                    errors.append(f"Ошибка загрузки аннотации {os.path.basename(annotation_file)}: {str(e)}")
                    failed_samples += 1
                    continue
                
                # Вычисление метрик
                try:
                    metrics = self._compute_metrics(prediction, ground_truth, image.shape[:2])
                    
                    # Сохранение метрик для текущего образца
                    sample_metrics = {
                        'image': os.path.basename(image_file),
                        'metrics': metrics
                    }
                    per_sample_metrics.append(sample_metrics)
                    all_metrics.append(metrics)
                    successful_samples += 1
                    
                except Exception as e:
                    errors.append(f"Ошибка вычисления метрик для {os.path.basename(image_file)}: {str(e)}")
                    failed_samples += 1
                    continue
                    
            except Exception as e:
                errors.append(f"Неожиданная ошибка при обработке {os.path.basename(image_file)}: {str(e)}")
                failed_samples += 1
                continue
        
        # Вычисление итоговой статистики
        metrics_summary = self._compute_summary_statistics(all_metrics)
        
        if verbose:
            print(f"\nВалидация завершена:")
            print(f"  Успешно обработано: {successful_samples}/{len(image_files)}")
            print(f"  Ошибок: {failed_samples}")
        
        return ValidationReport(
            task_type=self.task_type,
            total_samples=len(image_files),
            successful_samples=successful_samples,
            failed_samples=failed_samples,
            metrics_summary=metrics_summary,
            per_sample_metrics=per_sample_metrics,
            errors=errors
        )
    
    def _get_image_files(self, extensions: List[str]) -> List[str]:
        """Получение списка путей к изображениям"""
        image_files = []
        for filename in os.listdir(self.images_path):
            if any(filename.lower().endswith(ext.lower()) for ext in extensions):
                image_files.append(os.path.join(self.images_path, filename))
        return sorted(image_files)
    
    def _get_annotation_file(self, image_file: str) -> str:
        """Получение пути к файлу аннотации для изображения"""
        image_name = os.path.splitext(os.path.basename(image_file))[0]
        annotation_file = os.path.join(self.annotations_path, f"{image_name}.json")
        return annotation_file
    
    def _default_annotation_loader(self, annotation_file: str) -> Union[np.ndarray, List, Dict]:
        """
        Стандартный загрузчик аннотаций из JSON файла.
        
        Ожидаемый формат JSON:
        - Для segmentation: {"mask": "path/to/mask.png"} или {"mask_data": [...]} или {"segmentation": {...}}
        - Для detection: {"boxes": [[x1, y1, x2, y2], ...]} или {"detections": [...]}
        - Для obb: {"obbs": [{"center": [x, y], "size": [w, h], "angle": angle}, ...]} или {"obb_detections": [...]}
        """
        import json
        
        with open(annotation_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if self.task_type == 'segmentation':
            # Попытка загрузить маску различными способами
            if 'mask' in data:
                mask_path = data['mask']
                if not os.path.isabs(mask_path):
                    mask_path = os.path.join(os.path.dirname(annotation_file), mask_path)
                mask = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)
                if mask is None:
                    raise ValueError(f"Не удалось загрузить маску: {mask_path}")
                return mask
            elif 'mask_data' in data:
                # Маска в виде массива данных
                return np.array(data['mask_data'], dtype=np.uint8)
            elif 'segmentation' in data:
                seg_data = data['segmentation']
                if isinstance(seg_data, str):
                    # Путь к файлу маски
                    mask_path = seg_data
                    if not os.path.isabs(mask_path):
                        mask_path = os.path.join(os.path.dirname(annotation_file), mask_path)
                    mask = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)
                    if mask is None:
                        raise ValueError(f"Не удалось загрузить маску: {mask_path}")
                    return mask
                else:
                    return np.array(seg_data, dtype=np.uint8)
            else:
                raise ValueError("Не найден ключ для маски в аннотации. Ожидаются: 'mask', 'mask_data' или 'segmentation'")
        
        elif self.task_type == 'detection':
            if 'boxes' in data:
                return data['boxes']
            elif 'detections' in data:
                detections = data['detections']
                if isinstance(detections, list) and len(detections) > 0:
                    if isinstance(detections[0], dict) and 'box' in detections[0]:
                        return [det['box'] for det in detections]
                    else:
                        return detections
                return []
            else:
                raise ValueError("Не найден ключ для bounding boxes в аннотации. Ожидаются: 'boxes' или 'detections'")
        
        elif self.task_type == 'obb':
            if 'obbs' in data:
                return data['obbs']
            elif 'obb_detections' in data:
                return data['obb_detections']
            else:
                raise ValueError("Не найден ключ для OBB в аннотации. Ожидаются: 'obbs' или 'obb_detections'")
    
    def _compute_metrics(
        self,
        prediction: Union[np.ndarray, List, Dict],
        ground_truth: Union[np.ndarray, List, Dict],
        image_shape: Optional[Tuple[int, int]] = None
    ) -> Union[SegmentationMetrics, DetectionMetrics, OBBMetrics]:
        """Вычисление метрик в зависимости от типа задачи"""
        if self.task_type == 'segmentation':
            if not isinstance(prediction, np.ndarray) or not isinstance(ground_truth, np.ndarray):
                raise ValueError("Для сегментации предсказание и ground truth должны быть numpy массивами")
            return self.quality_evaluator.evaluate_segmentation(
                prediction, ground_truth, compute_hausdorff=self.compute_hausdorff
            )
        
        elif self.task_type == 'detection':
            if not isinstance(prediction, list) or not isinstance(ground_truth, list):
                raise ValueError("Для детекции предсказание и ground truth должны быть списками")
            return self.quality_evaluator.evaluate_detection(
                prediction, ground_truth, image_shape=image_shape
            )
        
        elif self.task_type == 'obb':
            if not isinstance(prediction, list) or not isinstance(ground_truth, list):
                raise ValueError("Для OBB предсказание и ground truth должны быть списками")
            return self.quality_evaluator.evaluate_obb(
                prediction, ground_truth, image_shape=image_shape
            )
    
    def _compute_summary_statistics(
        self,
        all_metrics: List[Union[SegmentationMetrics, DetectionMetrics, OBBMetrics]]
    ) -> Dict[str, float]:
        """Вычисление итоговой статистики по всем метрикам"""
        if len(all_metrics) == 0:
            return {}
        
        summary = {}
        
        # Общие метрики для всех типов задач
        summary['mean_iou'] = np.mean([m.iou for m in all_metrics])
        summary['std_iou'] = np.std([m.iou for m in all_metrics])
        summary['mean_precision'] = np.mean([m.precision for m in all_metrics])
        summary['std_precision'] = np.std([m.precision for m in all_metrics])
        summary['mean_recall'] = np.mean([m.recall for m in all_metrics])
        summary['std_recall'] = np.std([m.recall for m in all_metrics])
        summary['mean_f1_score'] = np.mean([m.f1_score for m in all_metrics])
        summary['std_f1_score'] = np.std([m.f1_score for m in all_metrics])
        
        # Специфичные метрики для сегментации
        if self.task_type == 'segmentation':
            summary['mean_dice'] = np.mean([m.dice for m in all_metrics if isinstance(m, SegmentationMetrics)])
            summary['std_dice'] = np.std([m.dice for m in all_metrics if isinstance(m, SegmentationMetrics)])
            summary['mean_accuracy'] = np.mean([m.accuracy for m in all_metrics if isinstance(m, SegmentationMetrics)])
            summary['std_accuracy'] = np.std([m.accuracy for m in all_metrics if isinstance(m, SegmentationMetrics)])
            
            hausdorff_values = [m.hausdorff_distance for m in all_metrics 
                              if isinstance(m, SegmentationMetrics) and m.hausdorff_distance is not None]
            if hausdorff_values:
                summary['mean_hausdorff_distance'] = np.mean(hausdorff_values)
                summary['std_hausdorff_distance'] = np.std(hausdorff_values)
        
        # Специфичные метрики для детекции и OBB
        if self.task_type in ['detection', 'obb']:
            center_distances = [m.center_distance for m in all_metrics 
                              if hasattr(m, 'center_distance') and m.center_distance is not None]
            if center_distances:
                summary['mean_center_distance'] = np.mean(center_distances)
                summary['std_center_distance'] = np.std(center_distances)
        
        # Специфичные метрики для OBB
        if self.task_type == 'obb':
            angle_differences = [m.angle_difference for m in all_metrics 
                               if hasattr(m, 'angle_difference') and m.angle_difference is not None]
            if angle_differences:
                summary['mean_angle_difference'] = np.mean(angle_differences)
                summary['std_angle_difference'] = np.std(angle_differences)
        
        return summary
    
    def save_report(self, report: ValidationReport, output_path: str):
        """
        Сохранение отчета о валидации в JSON файл.
        
        Args:
            report: Отчет о валидации
            output_path: Путь для сохранения отчета
        """
        import json
        
        # Преобразование dataclass в словарь
        report_dict = {
            'task_type': report.task_type,
            'total_samples': report.total_samples,
            'successful_samples': report.successful_samples,
            'failed_samples': report.failed_samples,
            'metrics_summary': report.metrics_summary,
            'per_sample_metrics': self._convert_metrics_for_json(report.per_sample_metrics),
            'errors': report.errors
        }
        
        # Преобразование numpy типов в стандартные Python типы
        def convert_numpy(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {key: convert_numpy(value) for key, value in obj.items()}
            elif isinstance(obj, list):
                return [convert_numpy(item) for item in obj]
            elif hasattr(obj, '__dict__'):
                return convert_numpy(obj.__dict__)
            return obj
        
        report_dict = convert_numpy(report_dict)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_dict, f, ensure_ascii=False, indent=2)
    
    def _convert_metrics_for_json(self, per_sample_metrics: List[Dict]) -> List[Dict]:
        """Преобразование метрик в формат, пригодный для JSON"""
        converted = []
        for sample in per_sample_metrics:
            metrics = sample['metrics']
            if isinstance(metrics, (SegmentationMetrics, DetectionMetrics, OBBMetrics)):
                metrics_dict = {
                    'iou': float(metrics.iou),
                    'precision': float(metrics.precision),
                    'recall': float(metrics.recall),
                    'f1_score': float(metrics.f1_score)
                }
                
                if isinstance(metrics, SegmentationMetrics):
                    metrics_dict['dice'] = float(metrics.dice)
                    metrics_dict['accuracy'] = float(metrics.accuracy)
                    if metrics.hausdorff_distance is not None:
                        metrics_dict['hausdorff_distance'] = float(metrics.hausdorff_distance)
                
                if isinstance(metrics, DetectionMetrics):
                    if metrics.center_distance is not None:
                        metrics_dict['center_distance'] = float(metrics.center_distance)
                
                if isinstance(metrics, OBBMetrics):
                    if metrics.angle_difference is not None:
                        metrics_dict['angle_difference'] = float(metrics.angle_difference)
                    if metrics.center_distance is not None:
                        metrics_dict['center_distance'] = float(metrics.center_distance)
                
                converted.append({
                    'image': sample['image'],
                    'metrics': metrics_dict
                })
            else:
                converted.append(sample)
        
        return converted

