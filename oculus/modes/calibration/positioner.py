from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Tuple


class PositioningState(Enum):
    """
    Стадии процесса позиционирования.
    """

    VERTICAL = auto()  # проверка вертикального положения головы
    HORIZONTAL_SYMMETRY = auto()  # выравнивание симметрии глаз по горизонтали
    COMPENSATION = auto()  # компенсация межзрачкового расстояния (движение камер)
    READY = auto()  # позиционирование завершено


class MotorDirection(Enum):
    """
    Направление движения шагового двигателя камеры по горизонтали.

    Значения:
        LEFT  (-1)  – переместить камеру влево
        STOP  (0)   – остановить камеру (не двигать)
        RIGHT (1)   – переместить камеру вправо
    """

    LEFT = -1
    STOP = 0
    RIGHT = 1


@dataclass
class EyeFrameGeometry:
    """
    Геометрия кадра для конкретной камеры глаза.

    Атрибуты:
        width: ширина кадра (пиксели)
        height: высота кадра (пиксели)
    """

    width: int
    height: int

    @property
    def center_x(self) -> float:
        return self.width / 2.0

    @property
    def center_y(self) -> float:
        return self.height / 2.0


@dataclass
class EyePosition:
    """
    Положение центра радужной оболочки / зрачка в кадре.

    Координаты задаются в пикселях в системе координат изображения:
        x – по горизонтали (0 слева, растёт вправо)
        y – по вертикали (0 сверху, растёт вниз)
    """

    x: float
    y: float


class Positioner:
    """
    Класс автоматического позиционировщика камер по глазам.

    Задачи:
    1. Контроль вертикального положения головы обследуемого
       и вывод текстовых рекомендаций в консоль.
    2. Проверка симметрии глаз по горизонтали и рекомендации
       по смещению головы влево/вправо.
    3. Компенсация межзрачкового расстояния с помощью управления
       шаговыми двигателями двух камер по горизонтали так, чтобы
       центр кадра совпал с центром радужки (с допуском).

    Допуск задаётся в процентах от размеров кадра.
    По умолчанию 5% по горизонтали и вертикали.
    """

    def __init__(
        self,
        left_frame: EyeFrameGeometry,
        right_frame: EyeFrameGeometry,
        tolerance_percent: float = 5.0,
    ) -> None:
        """
        :param left_frame: геометрия кадра левой камеры
        :param right_frame: геометрия кадра правой камеры
        :param tolerance_percent: допуск в процентах (0–100),
            в пределах которого положение глаза считается центральным
            как по горизонтали, так и по вертикали.
        """
        if tolerance_percent <= 0:
            raise ValueError("tolerance_percent должен быть > 0")

        self.left_frame = left_frame
        self.right_frame = right_frame
        self.tolerance_percent = float(tolerance_percent)

        self.state: PositioningState = PositioningState.VERTICAL

        # Предрассчитанные абсолютные значения допуска в пикселях
        self._left_tol_x = self.left_frame.width * (self.tolerance_percent / 100.0)
        self._left_tol_y = self.left_frame.height * (self.tolerance_percent / 100.0)
        self._right_tol_x = self.right_frame.width * (self.tolerance_percent / 100.0)
        self._right_tol_y = self.right_frame.height * (self.tolerance_percent / 100.0)

    @property
    def is_ready(self) -> bool:
        """
        Возвращает True, если позиционирование завершено (состояние READY).
        """
        return self.state is PositioningState.READY

    def update(
        self,
        left_eye: EyePosition,
        right_eye: EyePosition,
    ) -> Tuple[MotorDirection, MotorDirection, PositioningState]:
        """
        Основной метод обновления состояния позиционировщика.

        На вход подаются текущие координаты центров радужек в кадрах
        левой и правой камер. Метод:
            1) оценивает вертикальное положение головы и выводит
               соответствующие рекомендации;
            2) проверяет симметрию глаз по горизонтали;
            3) вычисляет направления движения шаговых двигателей
               камер для компенсации межзрачкового расстояния.

        :param left_eye: положение центра радужки левого глаза
        :param right_eye: положение центра радужки правого глаза
        :return: (направление_двигателя_левой_камеры,
                  направление_двигателя_правой_камеры,
                  текущее_состояние_позиционирования)
        """
        if self.state is PositioningState.READY:
            # Всё уже выровнено, двигатели останавливаем.
            return MotorDirection.STOP, MotorDirection.STOP, self.state

        # 1. Вертикальная проверка и рекомендации.
        if self.state is PositioningState.VERTICAL:
            vertical_ok = self._check_vertical_position(left_eye, right_eye)
            if vertical_ok:
                self.state = PositioningState.HORIZONTAL_SYMMETRY

        # 2. Проверка симметрии по горизонтали.
        if self.state is PositioningState.HORIZONTAL_SYMMETRY:
            symmetry_ok = self._check_horizontal_symmetry(left_eye, right_eye)
            if symmetry_ok:
                self.state = PositioningState.COMPENSATION

        # 3. Компенсация межзрачкового расстояния (движение камер).
        left_dir, right_dir = MotorDirection.STOP, MotorDirection.STOP
        if self.state is PositioningState.COMPENSATION:
            left_dir, right_dir = self._compute_motor_directions(left_eye, right_eye)

            # Если оба глаза в пределах допуска – считаем, что позиционирование завершено.
            if left_dir is MotorDirection.STOP and right_dir is MotorDirection.STOP:
                self.state = PositioningState.READY
                print("Позиционирование завершено. Состояние: Готово.")

        return left_dir, right_dir, self.state

    # --- Внутренние методы -------------------------------------------------

    def _check_vertical_position(
        self,
        left_eye: EyePosition,
        right_eye: EyePosition,
    ) -> bool:
        """
        Проверка вертикального положения глаз относительно центров кадров.

        В консоль выводятся подсказки:
            - "поднять лицо" (если оба глаза ниже центра),
            - "опустить лицо" (если оба глаза выше центра),
            - "наклонить лицо вправо" (если правый глаз выше центра, а левый ниже),
            - "наклонить лицо влево" (если левый глаз выше центра, а правый ниже).

        Возвращает True, если оба глаза находятся по вертикали в пределах допуска
        относительно центров кадров (т.е. можно переходить к следующему этапу).
        """
        left_center_y = self.left_frame.center_y
        right_center_y = self.right_frame.center_y

        # Относительные смещения по вертикали (y растёт вниз, 0 сверху).
        left_dy = left_eye.y - left_center_y
        right_dy = right_eye.y - right_center_y

        # Глаза считаются "в допуске" по вертикали, если модуль смещения
        # не превышает процент от высоты соответствующего кадра.
        left_ok = abs(left_dy) <= self._left_tol_y
        right_ok = abs(right_dy) <= self._right_tol_y

        if left_ok and right_ok:
            # Всё хорошо, подсказки не требуются.
            return True

        # Определяем ситуации "выше/ниже" относительно центра.
        # Так как ось y направлена вниз:
        #   dy < 0 – глаз выше центра
        #   dy > 0 – глаз ниже центра
        left_above = left_dy < -self._left_tol_y
        left_below = left_dy > self._left_tol_y
        right_above = right_dy < -self._right_tol_y
        right_below = right_dy > self._right_tol_y

        # 1) Оба глаза ниже центра
        if left_below and right_below:
            print("Пожалуйста, немного поднимите лицо (оба глаза ниже центра кадра).")
            return False

        # 2) Оба глаза выше центра
        if left_above and right_above:
            print("Пожалуйста, немного опустите лицо (оба глаза выше центра кадра).")
            return False

        # 3) Правый глаз выше центра, левый ниже
        if right_above and left_below:
            print(
                "Пожалуйста, немного наклоните лицо вправо "
                "(правый глаз выше центра, левый ниже)."
            )
            return False

        # 4) Левый глаз выше центра, правый ниже
        if left_above and right_below:
            print(
                "Пожалуйста, немного наклоните лицо влево "
                "(левый глаз выше центра, правый ниже)."
            )
            return False

        # Если ни одно условие не выполнено, но хотя бы один глаз не в допуске –
        # даём общую рекомендацию выровнять лицо.
        print(
            "Пожалуйста, немного скорректируйте положение головы по вертикали "
            "(глаза не по центру кадров)."
        )
        return False

    def _check_horizontal_symmetry(
        self,
        left_eye: EyePosition,
        right_eye: EyePosition,
    ) -> bool:
        """
        Проверка симметрии глаз по горизонтали относительно центров кадров.

        В консоль выводятся подсказки:
            - сместить лицо немного влево;
            - сместить лицо немного вправо.

        Цель – добиться одинакового расстояния глаз до центров кадров по горизонтали
        (симметрии). Проверяется равенство модулей смещений с некоторым допуском.
        """
        left_center_x = self.left_frame.center_x
        right_center_x = self.right_frame.center_x

        left_dx = left_eye.x - left_center_x
        right_dx = right_eye.x - right_center_x

        # Модули смещений по горизонтали
        left_abs = abs(left_dx)
        right_abs = abs(right_dx)

        # Используем минимум из горизонтальных допусков как критерий симметрии
        symmetry_tol = min(self._left_tol_x, self._right_tol_x)

        if abs(left_abs - right_abs) <= symmetry_tol:
            # Симметрия достаточна для перехода к следующему этапу
            return True

        # Интерпретация: если левый глаз "дальше" от центра своей камеры,
        # чем правый, то лицо, в среднем, смещено влево – просим сдвинуть вправо,
        # и наоборот.
        if left_abs > right_abs:
            print(
                "Пожалуйста, немного переместите лицо вправо "
                "(левый глаз дальше от центра своей камеры, чем правый)."
            )
        else:
            print(
                "Пожалуйста, немного переместите лицо влево "
                "(правый глаз дальше от центра своей камеры, чем левый)."
            )

        return False

    def _compute_motor_directions(
        self,
        left_eye: EyePosition,
        right_eye: EyePosition,
    ) -> Tuple[MotorDirection, MotorDirection]:
        """
        Вычисление направлений движения шаговых двигателей камер по горизонтали
        для компенсации межзрачкового расстояния.

        Логика:
            - если центр радужки правее центра кадра – двигаем камеру вправо;
            - если центр радужки левее центра кадра – двигаем камеру влево;
            - если в пределах допуска – останавливаем соответствующий двигатель.
        """
        left_center_x = self.left_frame.center_x
        right_center_x = self.right_frame.center_x

        left_dx = left_eye.x - left_center_x
        right_dx = right_eye.x - right_center_x

        left_dir = MotorDirection.STOP
        right_dir = MotorDirection.STOP

        # Левая камера
        if left_dx > self._left_tol_x:
            left_dir = MotorDirection.RIGHT
        elif left_dx < -self._left_tol_x:
            left_dir = MotorDirection.LEFT

        # Правая камера
        if right_dx > self._right_tol_x:
            right_dir = MotorDirection.RIGHT
        elif right_dx < -self._right_tol_x:
            right_dir = MotorDirection.LEFT

        return left_dir, right_dir


__all__ = [
    "EyeFrameGeometry",
    "EyePosition",
    "MotorDirection",
    "PositioningState",
    "Positioner",
]


