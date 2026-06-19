"""
Модуль для адаптивного масштабирования интерфейса в зависимости от разрешения монитора.
"""
import tkinter as tk
from typing import Tuple


class ScalingManager:
    """Менеджер для управления масштабированием интерфейса"""
    
    # Базовое разрешение (FullHD)
    BASE_WIDTH = 1920
    BASE_HEIGHT = 1080
    
    # Коэффициенты масштабирования
    _scale_factor_x = 1.0
    _scale_factor_y = 1.0
    
    @classmethod
    def initialize(cls, root: tk.Tk) -> Tuple[float, float]:
        """
        Инициализация менеджера масштабирования
        
        Args:
            root: Корневое окно приложения
            
        Returns:
            Tuple[float, float]: Коэффициенты масштабирования (x, y)
        """
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        
        # Вычисляем коэффициенты масштабирования
        cls._scale_factor_x = screen_width / cls.BASE_WIDTH
        cls._scale_factor_y = screen_height / cls.BASE_HEIGHT
        
        # Используем минимальный коэффициент для сохранения пропорций
        cls._scale_factor = min(cls._scale_factor_x, cls._scale_factor_y)
        
        print(f"📐 Разрешение экрана: {screen_width}x{screen_height}")
        print(f"📊 Коэффициент масштабирования: {cls._scale_factor:.2f}")
        
        return (cls._scale_factor, cls._scale_factor)
    
    @classmethod
    def scale(cls, value: int) -> int:
        """
        Масштабирование значения
        
        Args:
            value: Значение для масштабирования
            
        Returns:
            int: Масштабированное значение
        """
        return int(value * cls._scale_factor)
    
    @classmethod
    def scale_width(cls, value: int) -> int:
        """
        Масштабирование ширины
        
        Args:
            value: Значение для масштабирования
            
        Returns:
            int: Масштабированное значение
        """
        return int(value * cls._scale_factor)
    
    @classmethod
    def scale_height(cls, value: int) -> int:
        """
        Масштабирование высоты
        
        Args:
            value: Значение для масштабирования
            
        Returns:
            int: Масштабированное значение
        """
        return int(value * cls._scale_factor)
    
    @classmethod
    def scale_font_size(cls, size: int) -> int:
        """
        Масштабирование размера шрифта
        
        Args:
            size: Размер шрифта для масштабирования
            
        Returns:
            int: Масштабированный размер шрифта
        """
        return max(int(size * cls._scale_factor), 1)
    
    @classmethod
    def get_scale_factor(cls) -> float:
        """
        Получение текущего коэффициента масштабирования
        
        Returns:
            float: Коэффициент масштабирования
        """
        return cls._scale_factor
    
    @classmethod
    def get_base_resolution(cls) -> Tuple[int, int]:
        """
        Получение базового разрешения
        
        Returns:
            Tuple[int, int]: Базовые ширина и высота
        """
        return (cls.BASE_WIDTH, cls.BASE_HEIGHT)


def scale(value: int) -> int:
    """Удобная функция для масштабирования"""
    return ScalingManager.scale(value)


def scale_font(size: int) -> int:
    """Удобная функция для масштабирования размера шрифта"""
    return ScalingManager.scale_font_size(size)

