from device.input_devices.adc import Adc


class Switch:
    """
    Класс герконового датчика (датчик прижатия лица).
    """

    # Порог срабатывания (сырое значение АЦП)
    THRESHOLD = 10000

    def __init__(self):
        self.status: bool = False
        self.adc = Adc()

        # Сохраним конфигурацию канала для отладки/логов, хотя чтение будем
        # делать через метод read_sensor, чтобы не дублировать логику.
        cfg = self.adc.sensors.get("switch", {})
        self.chanel = cfg.get("chanel", 0)  # оставляем имя ключа для совместимости
        self.gain = cfg.get("gain", 1)

    # нажатие
    def survey(self):
        """
        Обновить состояние геркона.

        Устанавливает self.status = True, если датчик «замкнут»,
        иначе False.
        """
        try:
            value = self.adc.read_sensor("switch")
            self.status = value >= self.THRESHOLD
        except Exception as err:
            self.status = False
            print(
                "[ERROR]: Ошибка ADC в канале",
                str(self.chanel),
                "(switch survey):",
                str(err),
            )
