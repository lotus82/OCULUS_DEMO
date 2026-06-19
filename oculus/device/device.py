"""
Подсистема устройств OCULUS: агрегация входов/выходов (камера, LED, дисплей).
"""
from typing import Dict, Any, Optional


class Device:
    """
    Фасад для аппаратных компонентов. В зависимости от модели (`biomicroscopy_anterior`/`perimetry`) динамически
    подключает и инициализирует нужные устройства (камера, LED, дисплей).

    Атрибуты (динамические):
        cam: Источник кадров (CameraBase) для модели `biomicroscopy_anterior`/`perimetry`.
        led: Подсветка для модели `biomicroscopy_anterior`.
        display: Дисплей для модели `perimetry`.
    
    Поддерживаемые модели:
        biomicroscopy_anterior: Камера и LED подсветка
        perimetry: Камера и дисплей
    """

    # Создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Device.instance

    def __init__(self, params: dict):
        """
        Инициализация устройства по конфигурации.

        Args:
            params: Конфигурационный словарь с ключами:
                    - 'device': Устройство
                        - 'biomicroscopy_anterior': Модель устройства
                            - 'input_devices': Устройства ввода
                            - 'output_devices': Устройства вывода
                    - 'config': Словарь с конфигурацией устройств
                        - 'cam': Конфигурация камеры
                            - 'type': Тип камеры ('stereo' или 'dual'), по умолчанию 'stereo'
                        - 'leds': Конфигурация LED (для модели 'tm')
        """
        self.model = params['device'].get('type', 'biomicroscopy_anterior')
        self.mode = 'launch'

        self._initialize_devices(params)
    
    def _initialize_devices(self, params: dict):
        """
        Динамическая инициализация устройств на основе конфигурации модели.

        Args:
            params: Полный конфигурационный словарь
        """

        # Инициализация камеры
        #camera = self._create_camera(params)

        # Инициализация входных устройств
        input_devices = self._create_input_devices(params)
        # Инициализация выходных устройств
        output_devices = self._create_output_devices(params)
        # Объединение всех устройств
        all_devices = {**input_devices, **output_devices}
        self.__dict__.update(all_devices)


    def _create_input_devices(self, params: dict) -> dict:
        """
        Создание входных устройств (камеры, датчики и т.д.).

        Args:
            params: Полный конфигурационный словарь

        Returns:
            dict: Словарь с экземплярами выходных устройств
        """
        input_devices = {}

        for item in params['device'][params['device'].get('type', 'None')].get('input_devices', []):
            try:
                # Динамический импорт модуля
                module = __import__('device.input_devices.' + item.lower(), fromlist=[item.lower().capitalize()])
                device_class = getattr(module, item.lower().capitalize())

                # Создание экземпляра устройства
                if item.lower() in params['config']:
                    device_config = params['config'][item.lower()]
                    print(f'device_config={device_config}')
                    device_instance = device_class(device_config)
                else:
                    device_instance = device_class()

                input_devices[item.lower()] = device_instance

            except (ImportError, AttributeError) as e:
                print(f"⚠️  Ошибка при инициализации устройства {item.lower()}: {e}")
                # Устройство не критично, продолжаем работу
                continue
        return input_devices

    def _create_output_devices(self, params: dict) -> dict:
        """
        Создание выходных устройств (LED, дисплей и т.д.).

        Args:
            params: Полный конфигурационный словарь

        Returns:
            dict: Словарь с экземплярами выходных устройств
        """
        output_devices = {}
        
        for item in params['device'][params['device'].get('type', 'None')].get('output_devices', []):
            try:
                # Динамический импорт модуля
                module = __import__('device.output_devices.' + item.lower(), fromlist=[item.lower().capitalize()])
                device_class = getattr(module, item.lower().capitalize())

                # Создание экземпляра устройства
                if item.lower() in params['config']:
                    device_config = params['config'][item.lower()]
                    device_instance = device_class(device_config)
                else:
                    device_instance = device_class()

                output_devices[item.lower()] = device_instance
                
            except (ImportError, AttributeError) as e:
                print(f"⚠️  Ошибка при инициализации устройства {device_name}: {e}")
                # Устройство не критично, продолжаем работу
                continue
        return output_devices
    
    def get_device(self, device_name: str) -> Optional[Any]:
        """
        Получение устройства по имени.

        Args:
            device_name: Имя устройства ('cam', 'led', 'display')

        Returns:
            Устройство или None, если устройство не найдено
        """
        return getattr(self, device_name, None)
    
    def has_device(self, device_name: str) -> bool:
        """
        Проверка наличия устройства.

        Args:
            device_name: Имя устройства

        Returns:
            bool: True, если устройство существует
        """
        return hasattr(self, device_name) and self.get_device(device_name) is not None
    
    def get_model(self) -> str:
        """
        Получение модели устройства.

        Returns:
            str: Модель устройства
        """
        return self.model
    
    def get_mode(self) -> str:
        """
        Получение режима работы.

        Returns:
            str: Режим работы устройства
        """
        return self.mode
    
    def set_mode(self, mode: str):
        """
        Установка режима работы.

        Args:
            mode: Режим работы
        """
        self.mode = mode
    
    def __repr__(self) -> str:
        """
        Представление объекта Device.

        Returns:
            str: Строковое представление объекта
        """
        devices_info = ', '.join(f"{name}={type(dev).__name__}" 
                                for name, dev in self.__dict__.items() 
                                if not name.startswith('_'))
        return f"Device(model='{self.model}', mode='{self.mode}', devices=[{devices_info}])"
