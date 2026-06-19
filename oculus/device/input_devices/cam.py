"""
Фабрика для создания камер различного типа.
"""
from device.input_devices.camera_base import CameraBase
from device.input_devices.stereo_camera import StereoCamera
from device.input_devices.dual_camera import DualCamera


class Cam:
    """
    Фабрика для создания камер различного типа.
    """

    def __new__(cls, config: dict) -> CameraBase:
        """
        Позволяет создавать экземпляр камеры через единый конструктор устройства.

        Пример: Cam(config) вернёт экземпляр StereoCamera или DualCamera.
        """
        return cls.create_camera(config)

    @staticmethod
    def create_camera(config: dict) -> CameraBase:
        """
        Создает экземпляр камеры указанного типа.

        Args:
            config: Конфигурационный словарь

        Returns:
            CameraBase: Экземпляр камеры

        Raises:
            ValueError: Если указан недопустимый тип камеры
        """

        # Получаем тип камеры из конфигурации (по умолчанию 'stereo')
        camera_type = config.get('type', 'stereo')
        if camera_type == 'stereo':
            return StereoCamera(config)
        elif camera_type == 'dual':
            return DualCamera(config)
        else:
            raise ValueError(f"Неподдерживаемый тип камеры: {camera_type}. Допустимые значения: 'stereo', 'dual'")

    @staticmethod
    def get_supported_camera_types():
        """
        Возвращает список поддерживаемых типов камер.

        Returns:
            list: Список поддерживаемых типов камер
        """
        return ['stereo', 'dual']

