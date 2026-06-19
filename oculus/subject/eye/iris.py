
class Iris():

    # инициализация
    def __init__(self):
        self.roi = None
        self.box = None
        self.mask = None
        self.radiuses = None
        self.angle_ellipse = None
        self.square = None
        self.center = None

    # представление объекта Iris
    def __repr__(self):
        return f'Iris(roi={self.roi},box={self.box}, mask={self.mask}, radiuses={self.radiuses}, angle_ellipse={self.angle_ellipse}, square={self.square}, center={self.center})'

    # переопределение радужки
    def redefine(self, iris):
        self.roi = iris['roi']
        self.box = iris['box']
        self.mask = iris['mask']
        self.radiuses = iris['radiuses']
        self.angle_ellipse = iris['angle_ellipse']
        self.square = None
        self.center = iris['center']


    # TODO: функция расчета площади радужки