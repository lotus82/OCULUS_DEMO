"""
Класс для работы с дисплеем.
"""


class Display:
    """
    Класс для управления дисплеем.
    Реализует базовую функциональность для модели 'per'.
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Display.instance

    def __init__(self):
        """Инициализация дисплея."""
        self.status = 'ready'
        print("Display: инициализирован")

    def __repr__(self):
        return f"Display(status={self.status})"

