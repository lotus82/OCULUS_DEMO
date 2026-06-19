from subject.eye.eyelid import Eyelid
from subject.eye.iris import Iris
from subject.eye.pupil import Pupil
# TODO: импорт склеры

class Eye():

    # инициализация
    def __init__(self, side):
        self.side = side
        self.canvas_width = None
        self.canvas_height = None
        self.eyelid = Eyelid()
        self.iris = Iris()
        self.pupil = Pupil()
        self.sclera = None
        self.fundus = None

    # представление объекта Subject
    def __repr__(self):
        return f'Eye(side={self.side}, eyelid={self.eyelid}, iris={self.iris}, pupil={self.pupil})'

