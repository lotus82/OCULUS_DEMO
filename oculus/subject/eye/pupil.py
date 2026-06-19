
class Pupil():

    # инициализация
    def __init__(self):
        self.roi = None
        self.box = None
        self.mask = None
        self.radiuses = None
        self.angle_ellipse = None
        self.square = None
        self.center = None

    # представление объекта Pupil
    def __repr__(self):
        return f'Pupil(roi={self.roi}, box={self.box}, mask={self.mask},' \
               f' radiuses={self.radiuses}, angle_ellipse={self.angle_ellipse},' \
               f' square={self.square}, center={self.center})'

    # переопределение зрачка
    def redefine(self, pupil):
        self.roi = pupil['roi']
        self.box = pupil['box']
        self.mask = pupil['mask']
        self.radiuses = pupil['radiuses']
        self.angle_ellipse = pupil['angle_ellipse']
        self.square = None
        self.center = pupil['center']

    # TODO: функция расчета площади зрачка