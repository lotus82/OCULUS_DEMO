"""
Абстрактный базовый класс для камер.
"""
from abc import ABC, abstractmethod
import numpy as np
import cv2


class CameraBase(ABC):
    """
    Абстрактный базовый класс для реализации различных типов камер.
    Обеспечивает единый интерфейс для работы со стереокамерой или двумя отдельными камерами.
    """

    def __init__(self, config):
        """
        Инициализация камеры.

        Args:
            config: Конфигурационный словарь с параметрами камеры
        """
        self.v4l2_devices = {}
        self.status = None
        # Получаем параметры по умолчанию (будет переопределено в наследниках)
        try:
            params_dict = config.get("params", {})
            self.params = params_dict.get("default", {})
        except Exception:
            self.params = {}
        self.capabilities = config.get("capabilities", {})
        self.camera_type = None  # 'stereo' или 'dual'

    @abstractmethod
    def read_frame(self):
        """
        Чтение кадра с камеры.

        Returns:
            numpy.ndarray: Массив формы (height, width, 3) с кадром в формате BGR
        """
        pass

    @abstractmethod
    def read_frames(self):
        """
        Чтение кадров для левого и правого глаза.

        Returns:
            tuple: (left_frame, right_frame) - кортеж из двух кадров
        """
        pass

    @abstractmethod
    def configure(self, params):
        """
        Конфигурирование параметров камеры.

        Args:
            params: Словарь с параметрами для настройки
        """
        pass

    @abstractmethod
    def create_cap(self, config):
        """
        Создание источника видеопотока.

        Args:
            config: Конфигурация для создания источника
        """
        pass

    @abstractmethod
    def cap_release(self):
        """
        Освобождение ресурсов камеры.
        """
        pass

    @abstractmethod
    def get_camera_info(self):
        """
        Получение информации о камере.

        Returns:
            dict: Словарь с информацией о камере
        """
        pass

    @abstractmethod
    def get_cameras(self):
        """
        Получение списка доступных камер.

        Returns:
            list: Список индексов доступных камер
        """
        pass

    @abstractmethod
    def get_camera_capabilities(self, camera_index):
        """
        Получение возможностей камеры.

        Args:
            camera_index: Индекс камеры

        Returns:
            dict: Словарь с возможностями камеры
        """
        pass

    @abstractmethod
    def get_accurate_fps(self):
        """
        Получение точного FPS камеры.

        Returns:
            float: Текущий FPS
        """
        pass

    def get_current_frame(self):
        """
        Получение текущего кадра (алиас для read_frame).
        """
        return self.read_frame()

    def get_status(self):
        """
        Получение текущего статуса камеры.
        
        Returns:
            str: Текущий статус ('configuring', 'error', 'ready', и т.д.)
        """
        return getattr(self, 'status', 'unknown')

    def is_reconfiguring(self):
        """
        Проверка, выполняется ли переконфигурация камеры.
        
        Returns:
            bool: True если выполняется переконфигурация, False в противном случае
        """
        return False

    def has_recent_error(self, window_sec: float = 1.0):
        """
        Проверка наличия недавних ошибок.
        
        Args:
            window_sec: Окно времени в секундах для проверки ошибок
            
        Returns:
            bool: True если были ошибки в указанном окне времени
        """
        return False

    def __repr__(self):
        return f'{self.__class__.__name__}(params={self.params}, status={self.status}, type={self.camera_type})'

