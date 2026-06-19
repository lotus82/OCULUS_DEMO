

class Tg:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Tg.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.token = kwargs['token'],
        self.url = f"https://api.telegram.org/bot{self.token}"
