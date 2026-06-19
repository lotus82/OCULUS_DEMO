import math
from typing import Tuple

import tkinter as tk
from tkinter import colorchooser
import numpy as np
import cv2

from oculus.modes.inspections.methods.lenses.lenses_analyzer import LensesAnalyzer


class VisualizatorODG:
    """Визуализатор вращения глазного яблока с использованием OpenCV и Tkinter.

    - Левая часть окна: холст 800x600, черный фон, белая сфера (диаметр 23 мм)
    - Справа: панели со скейлами для азимута (deg), полярного угла (deg), диаметра зрачка (mm)
    - Радужка (диаметр 10 мм) рисуется синим эллипсом, зрачок — черным эллипсом
    - Поворот задается через азимут (α) и полярный угол (β) в сферических координатах относительно оси +Z
      n = (sinβ cosα, sinβ sinα, cosβ). Рисуем только при n.z >= 0 (передняя полусфера)
    - Масштабирование: подгоняется по минимальному размеру холста, без перспективы (ортографическая проекция)
    """

    # Константы геометрии (мм)
    SPHERE_DIAMETER_MM: float = 23.0
    IRIS_DIAMETER_MM: float = 10.0
    CONTACT_LENS_DIAMETER_MM: float = 14.0  # Диаметр контактной линзы
    CONTACT_LENS_THICKNESS_DEFAULT_MM: float = 0.1  # Базовая толщина линзы
    PUPIL_DIAMETER_MIN_MM: float = 1.5
    PUPIL_DIAMETER_MAX_MM: float = 9.0
    UPPER_LID_OVERLAP_MM: float = 1.0  # Перекрытие верхнего века над радужкой
    LOWER_LID_OVERLAP_MM: float = 0.5  # Перекрытие нижнего века под радужкой

    # Размер холста
    CANVAS_WIDTH: int = 800
    CANVAS_HEIGHT: int = 600
    
    # Цвет кожи европейской расы (BGR)
    SKIN_COLOR_BGR: Tuple[int, int, int] = (140, 180, 220)
    # Цвет слезного мясца (BGR)
    TEAR_DUCT_COLOR_BGR: Tuple[int, int, int] = (0, 0, 255)

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("ODG Visualizer")

        # Основной фрейм: слева холст, справа контролы
        self.frame = tk.Frame(self.root)
        self.frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Label(self.frame)  # используем Label для вывода изображения
        self.canvas.configure(width=self.CANVAS_WIDTH, height=self.CANVAS_HEIGHT, bg="black")
        self.canvas.pack(side=tk.LEFT, padx=8, pady=8)

        self.controls = tk.Frame(self.frame)
        self.controls.pack(side=tk.RIGHT, fill=tk.Y, padx=8, pady=8)

        # Скейлы параметров
        self.azimuth_var = tk.DoubleVar(value=0.0)  # α, deg
        self.polar_var = tk.DoubleVar(value=0.0)  # β, deg
        self.pupil_diam_var = tk.DoubleVar(value=4.0)  # Диаметр зрачка
        self.show_eyelids_var = tk.BooleanVar(value=True)  # Отображение век
        self.upper_lid_overlap_var = tk.DoubleVar(value=self.UPPER_LID_OVERLAP_MM)  # Перекрытие верхнего века (мм)
        # Параметры контактной линзы
        self.show_contact_lens_var = tk.BooleanVar(value=True)  # Отображение линзы
        self.lens_offset_mm_var = tk.DoubleVar(value=0.0)       # Смещение центра линзы (мм)
        self.lens_offset_angle_var = tk.DoubleVar(value=0.0)    # Азимут смещения (deg)
        self.lens_thickness_var = tk.DoubleVar(value=self.CONTACT_LENS_THICKNESS_DEFAULT_MM)  # Толщина линзы (мм)
        self.lens_alpha_var = tk.IntVar(value=89)  # Прозрачность линзы (0-255, по умолчанию 89 ≈ 0.35*255)
        # Цвет радужки (BGR), по умолчанию синий
        self.iris_color_bgr = (255, 0, 0)
        # Параметры зеленого кольца вокруг радужки (диаметры, мм)
        self.show_ring_var = tk.BooleanVar(value=True)  # Отображение зеленого кольца
        self.ring_inner_diam_var = tk.DoubleVar(value=12.2)  # Внутренний диаметр кольца
        self.ring_outer_diam_var = tk.DoubleVar(value=13.6)  # Внешний диаметр кольца

        self._build_scales()

        # Предрасчет масштаба (px/mm)
        self.scale_px_per_mm: float = self._compute_scale_px_per_mm(
            self.CANVAS_WIDTH, self.CANVAS_HEIGHT, self.SPHERE_DIAMETER_MM
        )

        # Буфер изображения OpenCV (BGR)
        self.frame_bgr = np.zeros((self.CANVAS_HEIGHT, self.CANVAS_WIDTH, 3), dtype=np.uint8)
        self.tk_photo = None  # будет хранить tk.PhotoImage

        # Анализатор посадки линзы
        self.lenses_analyzer = LensesAnalyzer()
        self.analysis_result = None  # Результаты анализа посадки линзы

        # Запуск цикла обновления
        self._schedule_update()

    def _build_scales(self) -> None:
        # Азимут
        tk.Label(self.controls, text="Азимут (°)").pack(anchor=tk.W)
        tk.Scale(
            self.controls,
            from_=-180,
            to=180,
            resolution=1,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.azimuth_var,
            command=self._on_param_change,
        ).pack(anchor=tk.W, pady=(0, 8))

        # Полярный угол
        tk.Label(self.controls, text="Полярный угол (°)").pack(anchor=tk.W)
        tk.Scale(
            self.controls,
            from_=0,
            to=90,
            resolution=1,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.polar_var,
            command=self._on_param_change,
        ).pack(anchor=tk.W, pady=(0, 8))

        # Диаметр зрачка
        tk.Label(self.controls, text="Диаметр зрачка (мм)").pack(anchor=tk.W)
        tk.Scale(
            self.controls,
            from_=self.PUPIL_DIAMETER_MIN_MM,
            to=self.PUPIL_DIAMETER_MAX_MM,
            resolution=0.1,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.pupil_diam_var,
            command=self._on_param_change,
        ).pack(anchor=tk.W, pady=(0, 8))

        # Чекбокс для отображения век
        eyelids_checkbox = tk.Checkbutton(
            self.controls,
            text="Показать глазную щель",
            variable=self.show_eyelids_var,
            command=self._on_param_change
        )
        eyelids_checkbox.pack(anchor=tk.W, pady=(8, 8))
        
        # Слайдер для перекрытия верхнего века
        tk.Label(self.controls, text="Перекрытие верхнего века (мм)").pack(anchor=tk.W)
        tk.Scale(
            self.controls,
            from_=-1.0,
            to=9.5,
            resolution=0.1,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.upper_lid_overlap_var,
            command=self._on_param_change,
        ).pack(anchor=tk.W, pady=(0, 8))

        # Чекбокс для отображения контактной линзы
        lens_checkbox = tk.Checkbutton(
            self.controls,
            text="Показать контактную линзу",
            variable=self.show_contact_lens_var,
            command=self._on_param_change,
        )
        lens_checkbox.pack(anchor=tk.W, pady=(8, 4))

        # Смещение контактной линзы (модуль)
        tk.Label(self.controls, text="Смещение линзы (мм)").pack(anchor=tk.W)
        lens_offset_scale = tk.Scale(
            self.controls,
            from_=0.0,
            to=3.0,
            resolution=0.1,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.lens_offset_mm_var,
            command=self._on_param_change,
        )
        lens_offset_scale.pack(anchor=tk.W, pady=(0, 4))
        # Привязываем событие отпускания мышки для вывода метрик
        lens_offset_scale.bind("<ButtonRelease-1>", lambda e: self._on_lens_position_change())

        # Направление смещения линзы (азимут)
        tk.Label(self.controls, text="Азимут смещения линзы (°)").pack(anchor=tk.W)
        lens_angle_scale = tk.Scale(
            self.controls,
            from_=-180.0,
            to=180.0,
            resolution=1.0,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.lens_offset_angle_var,
            command=self._on_param_change,
        )
        lens_angle_scale.pack(anchor=tk.W, pady=(0, 8))
        # Привязываем событие отпускания мышки для вывода метрик
        lens_angle_scale.bind("<ButtonRelease-1>", lambda e: self._on_lens_position_change())

        # Толщина контактной линзы
        tk.Label(self.controls, text="Толщина линзы (мм)").pack(anchor=tk.W)
        tk.Scale(
            self.controls,
            from_=0.0,
            to=1.0,
            resolution=0.05,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.lens_thickness_var,
            command=self._on_param_change,
        ).pack(anchor=tk.W, pady=(0, 8))

        # Прозрачность контактной линзы
        tk.Label(self.controls, text="Прозрачность линзы (0-255)").pack(anchor=tk.W)
        tk.Scale(
            self.controls,
            from_=0,
            to=255,
            resolution=1,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.lens_alpha_var,
            command=self._on_param_change,
        ).pack(anchor=tk.W, pady=(0, 8))

        # Чекбокс для отображения зеленого кольца
        ring_checkbox = tk.Checkbutton(
            self.controls,
            text="Показать зеленое кольцо",
            variable=self.show_ring_var,
            command=self._on_param_change,
        )
        ring_checkbox.pack(anchor=tk.W, pady=(8, 4))

        # Внутренний диаметр зеленого кольца
        tk.Label(self.controls, text="Кольцо: внутренний диаметр (мм)").pack(anchor=tk.W)
        tk.Scale(
            self.controls,
            from_=10.0,
            to=14.0,
            resolution=0.01,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.ring_inner_diam_var,
            command=self._on_param_change,
        ).pack(anchor=tk.W, pady=(0, 4))

        # Внешний диаметр зеленого кольца
        tk.Label(self.controls, text="Кольцо: внешний диаметр (мм)").pack(anchor=tk.W)
        tk.Scale(
            self.controls,
            from_=11.0,
            to=15.0,
            resolution=0.01,
            orient=tk.HORIZONTAL,
            length=260,
            variable=self.ring_outer_diam_var,
            command=self._on_param_change,
        ).pack(anchor=tk.W, pady=(0, 8))

        # Выбор цвета радужки
        color_btn = tk.Button(
            self.controls,
            text="Цвет радужки",
            command=self._choose_iris_color,
            width=15,
        )
        color_btn.pack(anchor=tk.W, pady=(4, 8))

        # Кнопка сброса
        reset_btn = tk.Button(
            self.controls,
            text="Сброс",
            command=self._reset_values,
            width=15,
            height=2
        )
        reset_btn.pack(anchor=tk.W, pady=(8, 8))

        # Подписи для текущих значений
        self.label_values = tk.Label(self.controls, justify=tk.LEFT)
        self.label_values.pack(anchor=tk.W, pady=(12, 0))

    @staticmethod
    def _compute_scale_px_per_mm(width: int, height: int, sphere_diam_mm: float) -> float:
        margin = 0.9  # 90% от минимального размера
        min_side = min(width, height)
        return (min_side * margin) / sphere_diam_mm

    def _on_param_change(self, _value: str = None) -> None:
        # Обновить подписи моментально; перерисовка кадров идет по таймеру
        # Гарантируем, что внешний диаметр кольца всегда больше внутреннего хотя бы на 0.1 мм
        inner_d = float(self.ring_inner_diam_var.get())
        outer_d = float(self.ring_outer_diam_var.get())
        min_outer = inner_d + 0.1
        if outer_d < min_outer:
            # Ограничиваем внешний диаметр снизу
            self.ring_outer_diam_var.set(min_outer)
        self._update_value_labels()
    
    def _on_lens_position_change(self) -> None:
        """Обработчик отпускания мышки при перемещении ползунков смещения линзы.
        Выполняет анализ и выводит метрики в консоль."""
        # Ждем небольшое время, чтобы анализ успел обновиться в следующем кадре
        self.root.after(50, self._print_analysis_metrics)
    
    def _print_analysis_metrics(self) -> None:
        """Вывод метрик анализа посадки линзы в консоль."""
        if hasattr(self, 'analysis_result') and self.analysis_result is not None:
            result = self.analysis_result
            print(
                f"Анализ посадки линзы:\n"
                f"  Смещение: {result['magnitude_mm']:.3f} мм\n"
                f"  Направление: {result['direction']:.1f}°\n"
                f"  Тип посадки: {result['fit_type']} (код: {result['fit_code']})\n"
                f"  Уверенность: {result['confidence']:.2f}\n"
                f"  Нормированная метрика M: {result['magnitude']:.4f}"
            )

    def _reset_values(self) -> None:
        """Сброс значений азимута и полярного угла в 0"""
        self.azimuth_var.set(0.0)
        self.polar_var.set(0.0)
        # Сброс смещения линзы
        self.lens_offset_mm_var.set(0.0)
        self.lens_offset_angle_var.set(0.0)
        self._update_value_labels()

    def _choose_iris_color(self) -> None:
        """Открыть диалог выбора цвета радужки и сохранить выбранный цвет."""
        result = colorchooser.askcolor(title="Выбор цвета радужки")
        if result is None:
            return
        rgb, _hex = result
        if rgb is None:
            return
        r, g, b = [int(c) for c in rgb]
        # Конвертируем RGB -> BGR
        self.iris_color_bgr = (b, g, r)

    def _schedule_update(self) -> None:
        self._render_frame()
        self.root.after(33, self._schedule_update)  # ~30 FPS

    def _update_value_labels(self) -> None:
        text = (
            f"Азимут: {self.azimuth_var.get():.0f}°\n"
            f"Полярный: {self.polar_var.get():.0f}°\n"
            f"Зрачок: {self.pupil_diam_var.get():.1f} мм\n"
            f"Смещение линзы: {self.lens_offset_mm_var.get():.1f} мм @ "
            f"{self.lens_offset_angle_var.get():.0f}°\n"
            f"Толщина линзы: {self.lens_thickness_var.get():.2f} мм"
        )
        
        # Добавляем результаты анализа посадки линзы
        if hasattr(self, 'analysis_result') and self.analysis_result is not None:
            result = self.analysis_result
            text += (
                f"\n\nАнализ посадки:\n"
                f"Смещение: {result['magnitude_mm']:.3f} мм\n"
                f"Направление: {result['direction']:.1f}°\n"
                f"Тип: {result['fit_type']}\n"
                f"Уверенность: {result['confidence']:.2f}"
            )
        
        self.label_values.config(text=text)

    def _render_frame(self) -> None:
        # Очистка фона цветом кожи
        self.frame_bgr[:] = self.SKIN_COLOR_BGR

        center_px = (int(self.CANVAS_WIDTH / 2), int(self.CANVAS_HEIGHT / 2))
        radius_px = int((self.SPHERE_DIAMETER_MM * 0.5) * self.scale_px_per_mm)

        # Склера — белый диск
        cv2.circle(self.frame_bgr, center_px, radius_px, (255, 255, 255), thickness=-1, lineType=cv2.LINE_AA)

        # Направление взгляда через сферические координаты
        az_deg = float(self.azimuth_var.get())
        pol_deg = float(self.polar_var.get())
        pupil_diam_mm = float(self.pupil_diam_var.get())

        az = math.radians(az_deg)
        pol = math.radians(pol_deg)

        # n = (sinβ cosα, sinβ sinα, cosβ)
        n = np.array([
            math.sin(pol) * math.cos(az),
            math.sin(pol) * math.sin(az),
            math.cos(pol),
        ], dtype=np.float64)

        # Рисуем радужку/зрачок/линзу как «материки» на сфере (аналог глобуса)
        sphere_R_mm = self.SPHERE_DIAMETER_MM * 0.5
        # Текущая толщина линзы (для возможного выступания над сферой)
        lens_thickness_mm = float(self.lens_thickness_var.get())
        sphere_R_lens_mm = sphere_R_mm + lens_thickness_mm

        # Диаметры зон в мм
        iris_r_mm = self.IRIS_DIAMETER_MM * 0.5
        pupil_r_mm = max(
            self.PUPIL_DIAMETER_MIN_MM * 0.5,
            min(self.PUPIL_DIAMETER_MAX_MM * 0.5, pupil_diam_mm * 0.5),
        )
        lens_r_mm = self.CONTACT_LENS_DIAMETER_MM * 0.5

        # Угловые радиусы (приближение: s = R * alpha, alpha ~ s / R)
        iris_ang = iris_r_mm / sphere_R_mm
        pupil_ang = pupil_r_mm / sphere_R_mm
        lens_ang = lens_r_mm / sphere_R_mm

        cos_iris_ang = math.cos(iris_ang)
        cos_pupil_ang = math.cos(pupil_ang)
        cos_lens_ang = math.cos(lens_ang)

        # Сетка пикселей в пределах области, покрываемой глазным яблоком и выступающей линзой.
        radius_lens_px = int(sphere_R_lens_mm * self.scale_px_per_mm)
        y_min = max(center_px[1] - radius_lens_px, 0)
        y_max = min(center_px[1] + radius_lens_px, self.CANVAS_HEIGHT)
        x_min = max(center_px[0] - radius_lens_px, 0)
        x_max = min(center_px[0] + radius_lens_px, self.CANVAS_WIDTH)

        ys = np.arange(y_min, y_max)
        xs = np.arange(x_min, x_max)
        xx, yy = np.meshgrid(xs, ys)

        # Вектор в плоскости изображения -> координаты в мм (ось Y вверх)
        dx_px = xx - center_px[0]
        dy_px = center_px[1] - yy
        dx_mm = dx_px / self.scale_px_per_mm
        dy_mm = dy_px / self.scale_px_per_mm
        r2_mm = dx_mm * dx_mm + dy_mm * dy_mm

        sphere_R2_mm = sphere_R_mm * sphere_R_mm
        sphere_R_lens2_mm = sphere_R_lens_mm * sphere_R_lens_mm
        mask_sphere = r2_mm <= sphere_R2_mm

        # Координата Z (передняя полусфера z >= 0)
        z_mm = np.zeros_like(dx_mm)
        z_mm[mask_sphere] = np.sqrt(sphere_R2_mm - r2_mm[mask_sphere])

        # Направление из центра сферы к каждой видимой точке (нормализуем на R)
        dir_x = dx_mm / sphere_R_mm
        dir_y = dy_mm / sphere_R_mm
        dir_z = z_mm / sphere_R_mm

        # Базовый цвет: склера (белый) внутри диска, кожа снаружи уже задана
        # Используем обычные срезы, чтобы работать с представлением, а не с копией массива
        patch = self.frame_bgr[y_min:y_max, x_min:x_max, :]
        sclera_color = np.array([255, 255, 255], dtype=np.uint8)
        for c in range(3):
            channel = patch[..., c]
            channel[mask_sphere] = sclera_color[c]
            patch[..., c] = channel

        # Нормаль к центру радужки (n) уже посчитана выше
        nx, ny, nz = float(n[0]), float(n[1]), float(n[2])
        cos_to_iris = dir_x * nx + dir_y * ny + dir_z * nz

        # Маска радужки
        iris_mask = (cos_to_iris >= cos_iris_ang) & mask_sphere
        iris_color = np.array(self.iris_color_bgr, dtype=np.uint8)
        for c in range(3):
            channel = patch[..., c]
            channel[iris_mask] = iris_color[c]
            patch[..., c] = channel

        # Желтое и зеленое кольца вокруг радужки (под линзой)
        if self.show_ring_var.get():
            ring_inner_r_mm = float(self.ring_inner_diam_var.get()) * 0.5
            ring_outer_r_mm = float(self.ring_outer_diam_var.get()) * 0.5
            
            # Первое желтое кольцо: между радужкой и зеленым кольцом
            # Внутренний радиус = радиус радужки, внешний радиус = внутренний радиус зеленого кольца
            yellow_ring1_inner_r_mm = iris_r_mm
            yellow_ring1_outer_r_mm = ring_inner_r_mm
            yellow_ring1_inner_ang = yellow_ring1_inner_r_mm / sphere_R_mm
            yellow_ring1_outer_ang = yellow_ring1_outer_r_mm / sphere_R_mm
            cos_yellow_ring1_inner = math.cos(yellow_ring1_inner_ang)
            cos_yellow_ring1_outer = math.cos(yellow_ring1_outer_ang)
            
            # Условие для первого желтого кольца: угол к центру радужки между inner и outer
            yellow_ring1_mask = (
                (cos_to_iris <= cos_yellow_ring1_inner)
                & (cos_to_iris >= cos_yellow_ring1_outer)
                & mask_sphere
            )
            yellow_ring_color = np.array([0, 255, 255], dtype=np.uint8)  # Желтый в BGR
            for c in range(3):
                channel = patch[..., c]
                channel[yellow_ring1_mask] = yellow_ring_color[c]
                patch[..., c] = channel
            
            # Зеленое кольцо: между первым желтым кольцом и вторым желтым кольцом
            ring_inner_ang = ring_inner_r_mm / sphere_R_mm
            ring_outer_ang = ring_outer_r_mm / sphere_R_mm
            cos_ring_inner = math.cos(ring_inner_ang)
            cos_ring_outer = math.cos(ring_outer_ang)

            # Условие для зеленого кольца: угол к центру радужки между inner и outer
            # (cos уменьшается с углом, поэтому cos_outer <= cos_to_iris <= cos_inner)
            ring_mask = (
                (cos_to_iris <= cos_ring_inner)
                & (cos_to_iris >= cos_ring_outer)
                & mask_sphere
            )
            ring_color = np.array([0, 255, 0], dtype=np.uint8)
            for c in range(3):
                channel = patch[..., c]
                channel[ring_mask] = ring_color[c]
                patch[..., c] = channel
            
            # Второе белое кольцо: между зеленым кольцом и внешней границей (16 мм)
            white_ring2_inner_r_mm = ring_outer_r_mm
            white_ring2_outer_r_mm = 16.0 * 0.5  # 16 мм внешний диаметр
            white_ring2_inner_ang = white_ring2_inner_r_mm / sphere_R_mm
            white_ring2_outer_ang = white_ring2_outer_r_mm / sphere_R_mm
            cos_white_ring2_inner = math.cos(white_ring2_inner_ang)
            cos_white_ring2_outer = math.cos(white_ring2_outer_ang)
            
            # Условие для второго белого кольца: угол к центру радужки между inner и outer
            white_ring2_mask = (
                (cos_to_iris <= cos_white_ring2_inner)
                & (cos_to_iris >= cos_white_ring2_outer)
                & mask_sphere
            )
            white_ring_color = np.array([255, 255, 255], dtype=np.uint8)  # Белый в BGR
            for c in range(3):
                channel = patch[..., c]
                channel[white_ring2_mask] = white_ring_color[c]
                patch[..., c] = channel

        # Зрачок (внутри радужки)
        pupil_mask = (cos_to_iris >= cos_pupil_ang) & mask_sphere
        pupil_color = np.array([0, 0, 0], dtype=np.uint8)
        for c in range(3):
            channel = patch[..., c]
            channel[pupil_mask] = pupil_color[c]
            patch[..., c] = channel

        # Центр радужки в пикселях (для век оставляем прежнюю логику)
        iris_center_mm = sphere_R_mm * n
        iris_center_px = (
            int(center_px[0] + iris_center_mm[0] * self.scale_px_per_mm),
            int(center_px[1] - iris_center_mm[1] * self.scale_px_per_mm),
        )
        cos_theta = float(n[2])
        axis_major_px = max(1, int(iris_r_mm * self.scale_px_per_mm))
        axis_minor_px = max(1, int(iris_r_mm * cos_theta * self.scale_px_per_mm))
        angle_deg = math.degrees(math.atan2(-ny, nx))
        angle_major = angle_deg + 90.0

        # Контактная линза (полупрозрачная, цвет #FF00FF) как отдельная «зона» на сфере
        m = None  # Направление центра линзы (для анализа)
        offset_mm = 0.0
        if self.show_contact_lens_var.get():
            offset_mm = float(self.lens_offset_mm_var.get())
            thickness_mm = float(self.lens_thickness_var.get())

            if offset_mm <= 0.0:
                # Без смещения: центр линзы совпадает с центром радужки
                m = n.copy()
            else:
                offset_angle_deg = float(self.lens_offset_angle_var.get())
                offset_rad = math.radians(offset_angle_deg)

                dir_img = np.array(
                    [math.cos(offset_rad), -math.sin(offset_rad), 0.0],
                    dtype=np.float64,
                )

                tangent_dir = dir_img - np.dot(dir_img, n) * n
                norm_t = np.linalg.norm(tangent_dir)
                if norm_t < 1e-6:
                    tangent_dir = np.cross(n, np.array([0.0, 0.0, 1.0], dtype=np.float64))
                    norm_t = np.linalg.norm(tangent_dir)
                tangent_dir /= max(norm_t, 1e-6)

                alpha = offset_mm / sphere_R_mm
                cos_a = math.cos(alpha)
                sin_a = math.sin(alpha)
                m = cos_a * n + sin_a * tangent_dir

            mx, my, mz = float(m[0]), float(m[1]), float(m[2])

            # Для верхней поверхности линзы считаем точки на сфере большего радиуса (R + thickness).
            # Вычисляем z для всех точек в расширенной области (чтобы захватить выступающие части),
            # а видимую область линзы ограничиваем собственным диском линзы (а не диском глаза),
            # чтобы диаметр верхней и нижней поверхностей линзы был одинаковым и линза могла выступать за край глаза.
            z_lens_mm = np.zeros_like(dx_mm)
            # Расширенная область для вычисления верхней поверхности (включает выступающие части)
            mask_lens_extended = r2_mm <= sphere_R_lens2_mm
            z_lens_mm[mask_lens_extended] = np.sqrt(
                np.maximum(sphere_R_lens2_mm - r2_mm[mask_lens_extended], 0.0)
            )
            dir_lens_x = dx_mm / sphere_R_lens_mm
            dir_lens_y = dy_mm / sphere_R_lens_mm
            dir_lens_z = z_lens_mm / sphere_R_lens_mm

            cos_to_lens = dir_lens_x * mx + dir_lens_y * my + dir_lens_z * mz
            # Ограничиваем видимую область линзы собственным проекционным диском линзы
            mask_lens_domain = mask_lens_extended
            lens_mask = (cos_to_lens >= cos_lens_ang) & mask_lens_domain

            # Моделируем выступание линзы над поверхностью глазного яблока за счёт более яркого края.
            # Толщина линзы определяет ширину и яркость ободка.
            lens_color = np.array([255, 0, 255], dtype=np.float32)
            # Прозрачность линзы из слайдера (0-255) конвертируем в диапазон 0.0-1.0
            alpha_lens_core = float(self.lens_alpha_var.get()) / 255.0

            # Центральная часть линзы
            # Визуализируем выступание: яркость зависит от того, насколько верхняя поверхность выше нижней
            inner_idx = lens_mask
            if np.any(inner_idx):
                core_pixels = patch[inner_idx].astype(np.float32)
                
                # Вычисляем разницу z между верхней и нижней поверхностями для визуализации выступания
                z_eye_mm = np.zeros_like(dx_mm)
                z_eye_mm[mask_sphere] = np.sqrt(np.maximum(sphere_R2_mm - r2_mm[mask_sphere], 0.0))
                z_diff_mm = z_lens_mm - z_eye_mm  # Выступание над поверхностью глаза
                
                # Нормализуем выступание для эффекта освещения (0..1)
                z_diff_normalized = np.clip(z_diff_mm[inner_idx] / (thickness_mm + 1e-6), 0.0, 1.0)
                
                # Базовый цвет линзы с учетом выступания (более яркий там, где больше выступание)
                lens_color_varied = lens_color[None, :] * (1.0 + 0.3 * z_diff_normalized[:, None])
                lens_color_varied = np.clip(lens_color_varied, 0, 255)
                
                # Смешивание с учетом выступания
                alpha_varied = alpha_lens_core * (1.0 + 0.2 * z_diff_normalized)
                alpha_varied = np.clip(alpha_varied, alpha_lens_core, alpha_lens_core * 1.2)
                
                for i in range(len(core_pixels)):
                    core_pixels[i] = (
                        core_pixels[i] * (1.0 - alpha_varied[i]) + lens_color_varied[i] * alpha_varied[i]
                    )
                
                patch[inner_idx] = core_pixels.astype(np.uint8)

            # Ободок линзы (верхняя поверхность как бы "выступает" над склерой)
            # Ширина ободка пропорциональна толщине: чем толще линза, тем шире и ярче край.
            # Переводим толщину в дополнительный угловой радиус.
            delta_alpha = thickness_mm / sphere_R_mm  # малый угол в радианах
            cos_lens_outer = math.cos(lens_ang + delta_alpha)

            rim_mask = (cos_to_lens >= cos_lens_outer) & (cos_to_lens < cos_lens_ang) & mask_lens_domain
            if np.any(rim_mask):
                # Яркость края зависит от толщины
                # Нормализуем толщину (0.05..1.0) примерно к [0.2..1.0]
                t_norm = max(0.05, min(1.0, thickness_mm))
                t_norm = (t_norm - 0.05) / (1.0 - 0.05 + 1e-6)
                alpha_rim = 0.4 + 0.4 * t_norm  # 0.4..0.8

                rim_pixels = patch[rim_mask].astype(np.float32)
                # Чуть более светлый оттенок для ободка
                rim_color = np.clip(lens_color + np.array([20.0, 20.0, 20.0]), 0, 255)
                rim_pixels = (
                    rim_pixels * (1.0 - alpha_rim) + rim_color * alpha_rim
                )
                patch[rim_mask] = rim_pixels.astype(np.uint8)

        # Анализ посадки линзы (вычисление коэффициента асимметрии)
        #self.analysis_result = None
        #if self.show_contact_lens_var.get() and n[2] >= 0.0 and m is not None:
        #    # Создаем бинарные маски для анализа
        #    lens_mask_binary = self._create_lens_mask_binary(
        #        center_px, iris_center_px, lens_r_mm, sphere_R_mm, m
        #    )
        #    iris_mask_binary = self._create_iris_mask_binary(
        #        center_px, iris_center_px, iris_r_mm, sphere_R_mm, n
        #    )
            
            # Выполняем анализ
        #    self.analysis_result = self.lenses_analyzer.analyze(
        #        lens_mask_binary, iris_mask_binary, self.scale_px_per_mm, preprocess=True
        #    )

        # Рисуем веки, если включено отображение
        if self.show_eyelids_var.get():
            self._draw_eyelids(self.frame_bgr, center_px, iris_center_px, axis_major_px, axis_minor_px, angle_major)

        # Риска азимута снаружи контура глазного яблока
        # Используем значение азимута (az_deg) и рисуем небольшую линию за пределами склеры,
        # поверх всех слоёв (кожа, веки и т.д.).
        az_tick_rad = math.radians(az_deg)
        # 0° — вправо, 90° — вверх
        r_inner = radius_px + 8
        r_outer = radius_px + 24
        x_inner = int(center_px[0] + r_inner * math.cos(az_tick_rad))
        y_inner = int(center_px[1] - r_inner * math.sin(az_tick_rad))
        x_outer = int(center_px[0] + r_outer * math.cos(az_tick_rad))
        y_outer = int(center_px[1] - r_outer * math.sin(az_tick_rad))

        cv2.line(
            self.frame_bgr,
            (x_inner, y_inner),
            (x_outer, y_outer),
            (0, 0, 0),  # чёрная риска
            thickness=2,
            lineType=cv2.LINE_AA,
        )

        # Текст поверх
        self._draw_overlay_text(self.frame_bgr)

        # Отобразить в Tk
        self._update_tk_image(self.frame_bgr)

    def _draw_eyelids(self, img_bgr: np.ndarray, center_px: Tuple[int, int], 
                      iris_center_px: Tuple[int, int], 
                      iris_major_px: int, iris_minor_px: int, 
                      iris_angle_deg: float) -> None:
        """Рисование верхнего и нижнего век.
        Веки статичны относительно центра холста, глазное яблоко вращается внутри них."""
        # Радиус глазного яблока в пикселях
        sphere_radius_px = int((self.SPHERE_DIAMETER_MM * 0.5) * self.scale_px_per_mm)
        
        # Центр глазной щели - статичен, привязан к центру холста
        eye_center_x = center_px[0]
        eye_center_y = center_px[1]
        
        # Ширина глазной щели основана на размере глазного яблока (примерно 80% диаметра)
        eye_width_px = int(self.SPHERE_DIAMETER_MM * 0.8 * self.scale_px_per_mm)
        
        # Левая и правая точки глазной щели (статические)
        left_point_x = eye_center_x - eye_width_px // 2
        right_point_x = eye_center_x + eye_width_px // 2
        
        # Позиция верхнего века статична относительно центра глазного яблока (центра холста)
        # В центральном положении верхнее веко перекрывает радужку на заданное значение (из слайдера)
        # Радиус радужки в центральном положении (iris_major_px - это большая полуось эллипса радужки)
        # В центральном положении радужка - это круг с радиусом IRIS_DIAMETER_MM / 2
        iris_radius_mm = self.IRIS_DIAMETER_MM * 0.5  # Радиус радужки в мм (5 мм)
        iris_radius_px = int(iris_radius_mm * self.scale_px_per_mm)  # Радиус радужки в пикселях
        upper_overlap_mm = float(self.upper_lid_overlap_var.get())  # Перекрытие из слайдера
        upper_overlap_px = int(upper_overlap_mm * self.scale_px_per_mm)
        
        # В центральном положении верхняя точка радужки находится на:
        # center_px[1] - iris_radius_px (ось Y направлена вниз)
        # Верхнее веко перекрывает радужку на 1 мм вниз, значит веко должно быть на:
        # center_px[1] - iris_radius_px + upper_overlap_px (прибавляем, т.к. перекрытие - это смещение вниз)
        # Но веко статично, поэтому используем эту позицию как базовую
        upper_lid_y = eye_center_y - iris_radius_px + upper_overlap_px
        
        # Логирование для отладки (временно отключено)
        # print("=" * 60)
        # print("ОТЛАДКА ПОЗИЦИОНИРОВАНИЯ ВЕКА:")
        # print(f"Центр холста (center_px): {center_px}")
        # print(f"Центр радужки (iris_center_px): {iris_center_px}")
        # print(f"Масштаб (px/mm): {self.scale_px_per_mm:.2f}")
        # print(f"")
        # print(f"Глазное яблоко:")
        # print(f"  Диаметр: {self.SPHERE_DIAMETER_MM} мм")
        # print(f"  Радиус: {self.SPHERE_DIAMETER_MM * 0.5} мм = {sphere_radius_px} px")
        # print(f"  Центр: ({eye_center_x}, {eye_center_y}) px")
        # print(f"  Верхняя точка глазного яблока: Y = {eye_center_y - sphere_radius_px} px")
        # print(f"")
        # print(f"Радужка:")
        # print(f"  Диаметр: {self.IRIS_DIAMETER_MM} мм")
        # print(f"  Радиус: {iris_radius_mm} мм = {iris_radius_px} px")
        # print(f"  Центр в центральном положении: ({eye_center_x}, {eye_center_y}) px")
        # print(f"  Верхняя точка радужки (центральное положение): Y = {eye_center_y - iris_radius_px} px")
        # print(f"")
        # print(f"Верхнее веко:")
        # print(f"  Перекрытие: {self.UPPER_LID_OVERLAP_MM} мм = {upper_overlap_px} px")
        # print(f"  Позиция (upper_lid_y): {upper_lid_y} px")
        # print(f"  Относительно центра: {upper_lid_y - eye_center_y} px")
        # print(f"  Относительно верхней точки радужки: {upper_lid_y - (eye_center_y - iris_radius_px)} px")
        # print(f"  Относительно верхней точки глазного яблока: {upper_lid_y - (eye_center_y - sphere_radius_px)} px")
        # print("=" * 60)
        
        # Параметры эллиптической дуги верхнего века (миндалевидная форма)
        # Верхнее веко может изгибаться в двух направлениях в зависимости от перекрытия:
        # 1. Если upper_lid_y < eye_center_y (перекрытие < радиуса радужки): вогнутое вниз (нижняя половина эллипса, 180-360)
        # 2. Если upper_lid_y >= eye_center_y (перекрытие >= радиуса радужки): вогнутое вверх (верхняя половина эллипса, 0-180)
        upper_ellipse_width = eye_width_px
        upper_ellipse_height = int(sphere_radius_px * 0.4)  # Высота эллипса верхнего века
        
        # Центр эллипса всегда на уровне центра холста
        upper_ellipse_center_y = eye_center_y
        upper_ellipse_center = (eye_center_x, upper_ellipse_center_y)
        
        # Определяем направление изгиба
        if upper_lid_y < eye_center_y:
            # Вогнутое вниз (как обычно): нижняя половина эллипса (180-360)
            # Экстремум на уровне y - b, где y = eye_center_y
            # Нужно: eye_center_y - upper_ellipse_height = upper_lid_y
            upper_ellipse_height = eye_center_y - upper_lid_y
            upper_ellipse_arc_start = 180
            upper_ellipse_arc_end = 360
        else:
            # Вогнутое вверх (как нижнее веко): верхняя половина эллипса (0-180)
            # Экстремум на уровне y + b, где y = eye_center_y
            # Нужно: eye_center_y + upper_ellipse_height = upper_lid_y
            upper_ellipse_height = upper_lid_y - eye_center_y
            upper_ellipse_arc_start = 0
            upper_ellipse_arc_end = 180
        
        # Убеждаемся, что высота положительная и достаточная
        upper_ellipse_height = max(1, upper_ellipse_height)
        
        # Создаем маску для верхнего века
        upper_lid_mask = np.zeros((self.CANVAS_HEIGHT, self.CANVAS_WIDTH), dtype=np.uint8)
        
        # Генерируем точки дуги верхнего века (от левой точки до правой)
        # Крайняя левая и крайняя правая точки дуги должны совпадать по ординате с центром холста
        num_points = 100
        upper_lid_points = []
        
        # Левая точка дуги (на уровне центра холста)
        left_lid_point = (left_point_x, eye_center_y)
        upper_lid_points.append(left_lid_point)
        
        # Генерируем точки дуги от левой до правой
        # Угол зависит от направления изгиба
        arc_start_rad = math.radians(upper_ellipse_arc_start)
        arc_end_rad = math.radians(upper_ellipse_arc_end)
        arc_range_rad = arc_end_rad - arc_start_rad
        
        for i in range(1, num_points):
            angle = arc_start_rad + (i / num_points) * arc_range_rad
            x = upper_ellipse_center[0] + (upper_ellipse_width // 2) * math.cos(angle)
            y = upper_ellipse_center[1] + upper_ellipse_height * math.sin(angle)
            upper_lid_points.append((int(x), int(y)))
        
        # Правая точка дуги (на уровне центра холста)
        right_lid_point = (right_point_x, eye_center_y)
        upper_lid_points.append(right_lid_point)
        
        # Добавляем углы для заполнения области выше дуги до верха изображения
        # Включая области слева и справа от дуги
        # Важно: точки должны идти по часовой стрелке для правильного заполнения
        # Используем точки чуть выше eye_center_y для горизонтального заполнения, чтобы избежать перекрытия
        upper_lid_points.append((self.CANVAS_WIDTH, eye_center_y - 1))  # Правый край чуть выше центра
        upper_lid_points.append((self.CANVAS_WIDTH, 0))  # Правый верхний угол холста
        upper_lid_points.append((0, 0))  # Левый верхний угол холста
        upper_lid_points.append((0, eye_center_y - 1))  # Левый край чуть выше центра
        
        # Заполняем полигон
        upper_lid_poly = np.array(upper_lid_points, np.int32)
        cv2.fillPoly(upper_lid_mask, [upper_lid_poly], 255, lineType=cv2.LINE_AA)
        
        # Исключаем область между дугами век (горизонтальная полоса по центру)
        # Создаем маску для исключения: расширенный прямоугольник между левой и правой точками дуги
        exclusion_mask = np.zeros((self.CANVAS_HEIGHT, self.CANVAS_WIDTH), dtype=np.uint8)
        exclusion_rect = np.array([
            (left_point_x - 10, eye_center_y - 3),  # Расширяем влево и вверх
            (right_point_x + 10, eye_center_y - 3),  # Расширяем вправо и вверх
            (right_point_x + 10, eye_center_y + 3),  # Расширяем вправо и вниз
            (left_point_x - 10, eye_center_y + 3),  # Расширяем влево и вниз
        ], np.int32)
        cv2.fillPoly(exclusion_mask, [exclusion_rect], 255, lineType=cv2.LINE_AA)
        # Исключаем эту область из маски верхнего века
        upper_lid_mask[exclusion_mask > 0] = 0
        
        # Если верхнее веко опустилось ниже середины (перекрытие >= 5 мм), закрываем щель цветом фона
        if upper_lid_y >= eye_center_y:
            # Закрываем прямоугольную щель прямоугольником цвета фона
            # Увеличиваем размер прямоугольника для полного перекрытия щели
            fill_rect = np.array([
                (left_point_x - 15, eye_center_y - 5),  # Увеличиваем расширение влево и вверх
                (right_point_x + 15, eye_center_y - 5),  # Увеличиваем расширение вправо и вверх
                (right_point_x + 15, eye_center_y + 5),  # Увеличиваем расширение вправо и вниз
                (left_point_x - 15, eye_center_y + 5),  # Увеличиваем расширение влево и вниз
            ], np.int32)
            cv2.fillPoly(img_bgr, [fill_rect], self.SKIN_COLOR_BGR, lineType=cv2.LINE_AA)
        
        # Применяем маску верхнего века (цвет кожи)
        img_bgr[upper_lid_mask > 0] = self.SKIN_COLOR_BGR
        
        # Рисуем черный контур верхнего века (имитация ресниц)
        # Рисуем дугу толстой черной линией (только если параметры валидны)
        if upper_ellipse_width // 2 > 0 and upper_ellipse_height > 0:
            cv2.ellipse(
                img_bgr,
                upper_ellipse_center,
                (upper_ellipse_width // 2, upper_ellipse_height),
                0,
                upper_ellipse_arc_start,
                upper_ellipse_arc_end,
                (0, 0, 0),  # Черный цвет (BGR)
                thickness=3,
                lineType=cv2.LINE_AA,
            )
            
            # Рисуем ресницы на верхнем веке
            self._draw_eyelashes(img_bgr, upper_ellipse_center, upper_ellipse_width // 2, 
                                upper_ellipse_height, upper_ellipse_arc_start, upper_ellipse_arc_end,
                                upper_lid_y, eye_center_y, is_upper=True)
        
        # Дополнительное логирование для визуальных маркеров (временно отключено)
        # print(f"Визуальные маркеры:")
        # print(f"  Верхняя точка радужки (желтая): ({iris_top_point[0]}, {iris_top_point[1]}) px")
        # print(f"  Позиция века upper_lid_y (зеленая): ({eye_center_x}, {upper_lid_y}) px")
        # print(f"  Экстремум дуги века (синяя): ({lid_extremum_point[0]}, {lid_extremum_point[1]}) px")
        # print(f"  Центр эллипса века: ({upper_ellipse_center[0]}, {upper_ellipse_center[1]}) px")
        # print(f"  Высота эллипса века: {upper_ellipse_height} px")
        # print(f"  Разница между верхней точкой радужки и экстремумом дуги: {lid_extremum_point[1] - iris_top_point[1]} px")
        # print(f"  Разница между верхней точкой радужки и upper_lid_y: {upper_lid_y - iris_top_point[1]} px")
        # print("=" * 60)
        
        # ====================================================================
        # НИЖНЕЕ ВЕКО
        # ====================================================================
        
        # Позиция нижнего века статична относительно центра глазного яблока (центра холста)
        # В центральном положении нижнее веко перекрывает радужку на 0.5 мм
        lower_overlap_px = int(self.LOWER_LID_OVERLAP_MM * self.scale_px_per_mm)
        
        # В центральном положении нижняя точка радужки находится на:
        # center_px[1] + iris_radius_px (ось Y направлена вниз)
        # Нижнее веко перекрывает радужку на 0.5 мм вверх, значит веко должно быть на:
        # center_px[1] + iris_radius_px - lower_overlap_px (вычитаем, т.к. перекрытие - это смещение вверх)
        # Но веко статично, поэтому используем эту позицию как базовую
        lower_lid_y = eye_center_y + iris_radius_px - lower_overlap_px
        
        # Параметры эллиптической дуги нижнего века (миндалевидная форма)
        # Нижнее веко: эллипс с центром ниже, дуга от 0 до 180 (верхняя половина эллипса)
        # Это создаст вогнутую вверх дугу с экстремумом в нижней точке
        # Требования:
        # 1. Экстремум дуги должен быть на уровне lower_lid_y (позиция века)
        # 2. Левая и правая точки дуги должны быть на уровне eye_center_y (центр холста)
        lower_ellipse_width = eye_width_px
        lower_ellipse_height = int(sphere_radius_px * 0.3)  # Высота эллипса нижнего века
        
        # Для эллипса с центром в (x, y) и полуосями (a, b), верхняя половина (0-180):
        # - Нижняя точка (экстремум) на уровне y + b
        # - Левая и правая точки на уровне y (при углах 0 и 180)
        # Нужно: y + b = lower_lid_y и y = eye_center_y
        # Отсюда: y = eye_center_y, b = lower_lid_y - eye_center_y
        # Но мы уже задали lower_ellipse_height, поэтому используем его и вычисляем центр
        lower_ellipse_center_y = eye_center_y  # Центр на уровне центра холста
        lower_ellipse_center = (eye_center_x, lower_ellipse_center_y)
        
        # Проверяем, что экстремум будет на нужном уровне
        # Если нет, корректируем высоту эллипса
        extremum_y = lower_ellipse_center_y + lower_ellipse_height
        if abs(extremum_y - lower_lid_y) > 1:  # Если разница больше 1 пикселя
            # Корректируем высоту эллипса
            lower_ellipse_height = lower_lid_y - eye_center_y
            # Убеждаемся, что высота положительная
            lower_ellipse_height = max(1, lower_ellipse_height)
        
        # Создаем маску для нижнего века
        lower_lid_mask = np.zeros((self.CANVAS_HEIGHT, self.CANVAS_WIDTH), dtype=np.uint8)
        
        # Генерируем точки дуги нижнего века (от левой точки до правой)
        # Крайняя левая и крайняя правая точки дуги должны совпадать по ординате с центром холста
        lower_lid_points = []
        
        # Левая точка дуги (на уровне центра холста)
        left_lid_point = (left_point_x, eye_center_y)
        lower_lid_points.append(left_lid_point)
        
        # Генерируем точки дуги от левой до правой
        for i in range(1, num_points):
            angle = (i / num_points) * math.pi  # от 0 до 180 градусов
            x = lower_ellipse_center[0] + (lower_ellipse_width // 2) * math.cos(angle)
            y = lower_ellipse_center[1] + lower_ellipse_height * math.sin(angle)
            lower_lid_points.append((int(x), int(y)))
        
        # Правая точка дуги (на уровне центра холста)
        right_lid_point = (right_point_x, eye_center_y)
        lower_lid_points.append(right_lid_point)
        
        # Добавляем углы для заполнения области ниже дуги до низа изображения
        # Включая области слева и справа от дуги
        # Важно: точки должны идти по часовой стрелке для правильного заполнения
        # Используем точки чуть ниже eye_center_y для горизонтального заполнения, чтобы избежать перекрытия
        lower_lid_points.append((self.CANVAS_WIDTH, eye_center_y + 1))  # Правый край чуть ниже центра
        lower_lid_points.append((self.CANVAS_WIDTH, self.CANVAS_HEIGHT))  # Правый нижний угол холста
        lower_lid_points.append((0, self.CANVAS_HEIGHT))  # Левый нижний угол холста
        lower_lid_points.append((0, eye_center_y + 1))  # Левый край чуть ниже центра
        
        # Заполняем полигон
        lower_lid_poly = np.array(lower_lid_points, np.int32)
        cv2.fillPoly(lower_lid_mask, [lower_lid_poly], 255, lineType=cv2.LINE_AA)
        
        # Исключаем область между дугами век (используем ту же маску исключения)
        lower_lid_mask[exclusion_mask > 0] = 0
        
        # Применяем маску нижнего века (цвет кожи)
        img_bgr[lower_lid_mask > 0] = self.SKIN_COLOR_BGR
        
        # Рисуем черный контур нижнего века (имитация ресниц)
        # Рисуем дугу толстой черной линией (только если параметры валидны)
        if lower_ellipse_width // 2 > 0 and lower_ellipse_height > 0:
            cv2.ellipse(
                img_bgr,
                lower_ellipse_center,
                (lower_ellipse_width // 2, lower_ellipse_height),
                0,
                0,
                180,
                (0, 0, 0),  # Черный цвет (BGR)
                thickness=3,
                lineType=cv2.LINE_AA,
            )
            
            # Рисуем ресницы на нижнем веке
            self._draw_eyelashes(img_bgr, lower_ellipse_center, lower_ellipse_width // 2, 
                                lower_ellipse_height, 0, 180,
                                lower_lid_y, eye_center_y, is_upper=False)

    def _draw_eyelashes(self, img_bgr: np.ndarray, ellipse_center: Tuple[int, int],
                       ellipse_major: int, ellipse_minor: int,
                       arc_start_deg: float, arc_end_deg: float,
                       lid_y: int, eye_center_y: int, is_upper: bool) -> None:
        """Рисование ресниц вдоль контура века.
        
        Args:
            img_bgr: Изображение для рисования
            ellipse_center: Центр эллипса века
            ellipse_major: Большая полуось эллипса
            ellipse_minor: Малая полуось эллипса
            arc_start_deg: Начальный угол дуги в градусах
            arc_end_deg: Конечный угол дуги в градусах
            lid_y: Y-координата позиции века
            eye_center_y: Y-координата центра глаза
            is_upper: True для верхнего века, False для нижнего
        """
        # Количество ресниц
        num_lashes = 20
        
        # Базовая длина ресниц (в пикселях)
        base_lash_length = 8
        
        # Генерируем точки вдоль дуги века
        arc_start_rad = math.radians(arc_start_deg)
        arc_end_rad = math.radians(arc_end_deg)
        arc_range_rad = arc_end_rad - arc_start_rad
        
        for i in range(num_lashes):
            # Параметрический угол вдоль дуги
            t = i / (num_lashes - 1) if num_lashes > 1 else 0
            angle = arc_start_rad + t * arc_range_rad
            
            # Точка на контуре века
            x_on_lid = ellipse_center[0] + ellipse_major * math.cos(angle)
            y_on_lid = ellipse_center[1] + ellipse_minor * math.sin(angle)
            
            # Вычисляем нормаль к контуру века для направления ресницы
            # Производная по параметру t
            dx_dt = -ellipse_major * math.sin(angle)
            dy_dt = ellipse_minor * math.cos(angle)
            
            # Нормализуем вектор касательной
            tangent_len = math.sqrt(dx_dt * dx_dt + dy_dt * dy_dt)
            if tangent_len > 0:
                dx_dt /= tangent_len
                dy_dt /= tangent_len
            
            # Нормаль к касательной (перпендикулярна контуру)
            # Для верхнего века ресницы меняют направление в зависимости от перекрытия
            # Для нижнего века ресницы всегда идут вниз
            lash_length = base_lash_length  # Начальная длина
            
            if is_upper:
                # Верхнее веко: направление ресниц зависит от перекрытия
                # Нормаль = поворот касательной на 90 градусов против часовой стрелки
                normal_x = -dy_dt
                normal_y = dx_dt
                
                # Определяем направление в зависимости от перекрытия
                if lid_y < eye_center_y:
                    # Перекрытие < 5 мм: ресницы направлены вверх (normal_y должен быть отрицательным)
                    # Для нижней половины эллипса (180-360) нормаль направлена вниз, нужно инвертировать
                    normal_y = -normal_y
                elif abs(lid_y - eye_center_y) < 2:  # Примерно равно (с учетом погрешности)
                    # Перекрытие ≈ 5 мм: ресницы сходятся в точки (нулевая длина)
                    lash_length = 0
                else:
                    # Перекрытие > 5 мм: ресницы направлены вниз (normal_y положительный)
                    # normal_y уже правильный
                    pass
            else:
                # Нижнее веко: ресницы всегда идут вниз
                # Нормаль = поворот касательной на 90 градусов по часовой стрелке
                normal_x = dy_dt
                normal_y = -dx_dt
            
            # Конечная точка ресницы (только если длина > 0)
            if lash_length > 0:
                x_end = int(x_on_lid + normal_x * lash_length)
                y_end = int(y_on_lid + normal_y * lash_length)
                
                # Рисуем ресницу как тонкую черную линию
                cv2.line(
                    img_bgr,
                    (int(x_on_lid), int(y_on_lid)),
                    (x_end, y_end),
                    (0, 0, 0),  # Черный цвет (BGR)
                    thickness=1,
                    lineType=cv2.LINE_AA,
                )

    def _create_iris_mask_binary(
        self,
        center_px: Tuple[int, int],
        iris_center_px: Tuple[int, int],
        iris_r_mm: float,
        sphere_R_mm: float,
        n: np.ndarray,
    ) -> np.ndarray:
        """Создание бинарной маски радужной оболочки для анализа.
        
        Args:
            center_px: Центр холста
            iris_center_px: Центр радужки в пикселях
            iris_r_mm: Радиус радужки в мм
            sphere_R_mm: Радиус сферы в мм
            n: Направление центра радужки (3D вектор)
            
        Returns:
            np.ndarray: Бинарная маска радужки
        """
        mask = np.zeros((self.CANVAS_HEIGHT, self.CANVAS_WIDTH), dtype=np.uint8)
        iris_radius_px = int(iris_r_mm * self.scale_px_per_mm)
        cv2.circle(mask, iris_center_px, iris_radius_px, 255, thickness=-1, lineType=cv2.LINE_AA)
        return mask
    
    def _create_lens_mask_binary(
        self,
        center_px: Tuple[int, int],
        iris_center_px: Tuple[int, int],
        lens_r_mm: float,
        sphere_R_mm: float,
        m: np.ndarray,
    ) -> np.ndarray:
        """Создание бинарной маски контактной линзы для анализа.
        
        Args:
            center_px: Центр холста
            iris_center_px: Центр радужки в пикселях (для случая без смещения)
            lens_r_mm: Радиус линзы в мм
            sphere_R_mm: Радиус сферы в мм
            m: Направление центра линзы (3D вектор)
            
        Returns:
            np.ndarray: Бинарная маска линзы
        """
        mask = np.zeros((self.CANVAS_HEIGHT, self.CANVAS_WIDTH), dtype=np.uint8)
        
        # Центр линзы на поверхности сферы
        lens_center_mm = sphere_R_mm * m
        lens_center_px = (
            int(center_px[0] + lens_center_mm[0] * self.scale_px_per_mm),
            int(center_px[1] - lens_center_mm[1] * self.scale_px_per_mm),
        )
        
        lens_radius_px = int(lens_r_mm * self.scale_px_per_mm)
        cv2.circle(mask, lens_center_px, lens_radius_px, 255, thickness=-1, lineType=cv2.LINE_AA)
        return mask

    def _draw_contact_lens(self, img_bgr: np.ndarray, lens_center_px: Tuple[int, int],
                           lens_major_px: int, lens_minor_px: int,
                           lens_angle_deg: float) -> None:
        """Рисование полупрозрачной контактной линзы.
        Линза перемещается и деформируется вместе с радужкой."""
        # Цвет линзы #FF00FF (BGR: 255, 0, 255)
        lens_color_bgr = (255, 0, 255)
        
        # Создаем маску для линзы (только область линзы)
        lens_mask = np.zeros((self.CANVAS_HEIGHT, self.CANVAS_WIDTH), dtype=np.uint8)
        
        # Рисуем эллипс линзы в маске
        cv2.ellipse(
            lens_mask,
            lens_center_px,
            (lens_major_px, lens_minor_px),
            lens_angle_deg,
            0,
            360,
            255,
            thickness=-1,
            lineType=cv2.LINE_AA,
        )
        
        # Создаем временное изображение для линзы
        lens_img = np.zeros((self.CANVAS_HEIGHT, self.CANVAS_WIDTH, 3), dtype=np.uint8)
        
        # Рисуем эллипс линзы только в области маски
        lens_img[lens_mask > 0] = lens_color_bgr
        
        # Смешиваем с основным изображением только в области маски (полупрозрачность ~50%)
        alpha = 0.5
        # Применяем смешивание только к пикселям внутри маски
        mask_3d = np.stack([lens_mask, lens_mask, lens_mask], axis=2) / 255.0
        img_bgr[:] = (img_bgr * (1.0 - alpha * mask_3d) + lens_img * (alpha * mask_3d)).astype(np.uint8)

    def _draw_overlay_text(self, img_bgr: np.ndarray) -> None:
        lines = [
            f"Azimuth: {self.azimuth_var.get():.0f} deg",
            f"Polar:   {self.polar_var.get():.0f} deg",
        ]
        
        # Добавляем результаты анализа посадки линзы
        if hasattr(self, 'analysis_result') and self.analysis_result is not None:
            result = self.analysis_result
            lines.append(f"Fit: {result['magnitude_mm']:.3f} mm @ {result['direction']:.0f}°")
            lines.append(f"Type: {result['fit_type']} (C={result['confidence']:.2f})")
        
        x, y = 14, 24
        for line in lines:
            cv2.putText(
                img_bgr,
                line,
                (x + 1, y + 1),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 0, 0),
                3,
                cv2.LINE_AA,
            )
            cv2.putText(
                img_bgr,
                line,
                (x, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )
            y += 24

    def _update_tk_image(self, bgr_img: np.ndarray) -> None:
        """Преобразовать BGR -> RGB и отдать в tk.PhotoImage через PPM-буфер (без Pillow)."""
        rgb_img = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2RGB)
        h, w = rgb_img.shape[:2]
        header = f"P6\n{w} {h}\n255\n".encode("ascii")
        data = rgb_img.tobytes()
        ppm = header + data
        # PhotoImage(data=...) ожидает base64 для gif/pgm/ppm. Для PPM бинарные данные допускаются.
        self.tk_photo = tk.PhotoImage(data=ppm)
        self.canvas.configure(image=self.tk_photo)

    def run(self) -> None:
        self._update_value_labels()
        self.root.mainloop()


if __name__ == "__main__":
    app = VisualizatorODG()
    app.run()


