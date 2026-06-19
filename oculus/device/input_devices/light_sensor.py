from device.input_devices.adc import Adc


class LightSensor:
    """
    Класс датчика освещённости.

    В системе может использоваться один или несколько таких датчиков,
    поэтому канал и усиление передаются в методе опроса.
    """

    # Порог срабатывания (сырое значение АЦП):
    # значение выше/равно порогу трактуется как «темно» (лицо плотно прижато).
    THRESHOLD = 10000

    def __init__(self):
        self.status: bool = False
        self.adc = Adc()

    # опрос
    def survey(self, chanel: int, g: int):
        """
        Опрос датчика освещённости на указанном канале.

        :param chanel: номер канала АЦП ADS1115 (0–3)
        :param g: коэффициент усиления (gain)
        """
        try:
            value = self.adc.read_adc(chanel, gain=g)
            # True – темно, False – есть свет
            self.status = value >= self.THRESHOLD
        except Exception as err:
            self.status = False
            print(
                "[ERROR]: Ошибка ADC в канале",
                str(chanel),
                "(light_sensor survey):",
                str(err),
            )