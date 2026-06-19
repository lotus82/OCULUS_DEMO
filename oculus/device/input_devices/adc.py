import Adafruit_ADS1x15


class Adc:
    """
    Обёртка над 4‑канальным АЦП ADS1115.

    Реализован в виде синглтона: во всём приложении создаётся только один
    экземпляр, чтобы не переинициализировать шину и сам АЦП.
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, "instance"):
            cls.instance = super().__new__(cls)
        return cls.instance

    def __init__(self):
        # предотвращаем повторную инициализацию при повторных вызовах Adc()
        if getattr(self, "_initialized", False):
            return

        self._initialized = True
        self.adc = Adafruit_ADS1x15.ADS1115()

        # Конфигурация сенсоров (каналы и усиление).
        # Обратите внимание: ключ "chanel" сохранён для совместимости
        # с уже существующим кодом.
        self.sensors = {
            "switch": {
                "chanel": 0,
                "gain": 1,
            },
            # Оставлен один общий датчик освещения; при необходимости
            # можно добавить ещё несколько записей, например light_sensor_1/2.
            "light_sensor": {
                "chanel": 1,
                "gain": 1,
            },
        }

    # --- Публичные методы работы с АЦП -------------------------------------

    def read_adc(self, channel: int, gain: int = 1) -> int:
        """
        Чтение «сырых» данных с указанного канала ADS1115.

        :param channel: номер канала (0–3)
        :param gain: коэффициент усиления (см. документацию Adafruit_ADS1x15)
        :return: целочисленное значение АЦП
        """
        return self.adc.read_adc(channel, gain=gain)

    def read_sensor(self, name: str) -> int:
        """
        Чтение значения заранее сконфигурированного сенсора по имени.

        Использует словарь self.sensors, где для каждого сенсора указаны
        канал ("chanel") и gain.

        :param name: имя сенсора (например, "switch" или "light_sensor")
        :return: целочисленное значение АЦП
        :raises KeyError: если сенсор с таким именем не сконфигурирован
        """
        if name not in self.sensors:
            raise KeyError(f"Неизвестный сенсор ADC: {name}")

        cfg = self.sensors[name]
        channel = cfg.get("chanel")
        gain = cfg.get("gain", 1)
        return self.read_adc(channel, gain=gain)
