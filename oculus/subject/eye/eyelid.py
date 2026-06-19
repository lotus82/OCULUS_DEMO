
class Eyelid():

    # инициализация
    def __init__(self):
        self.roi = None
        self.box = None
        self.mask = None
        self.length = None
        self.width = None
        self.square = None
        self.center = None

    # представление объекта Eyelid
    def __repr__(self):
        return f'Eyelid(roi={self.roi},box={self.box}, mask={self.mask}, length={self.length}, width={self.width}, square={self.square}, center={self.center})'

    # переопределение глазной щели
    def redefine(self, eyelid):
        self.roi = eyelid['roi']
        self.box = eyelid['box']
        self.mask = eyelid['mask']
        self.length = None
        self.width = None
        self.square = None
        self.center = eyelid['center']

    # TODO: функция расчета площади глазной щели
    # TODO: функция определения длины глазной щели
    # TODO: функция определения ширины глазной щели