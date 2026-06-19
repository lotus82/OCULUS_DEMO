from subject.eye.eye import Eye
import datetime
import re

class Subject():

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Subject.instance

    # инициализация
    def __init__(self):
        self._id = None
        self.sex = None
        self.date_of_birth = None
        self.age = None
        self.sph = None
        self.phone = None
        self.additional = None
        self.date_of_registration = None
        self.chat_id = None
        self.name = None
        self._eye_right = Eye('right')
        self._eye_left = Eye('left')

    @property
    def id(self):
        return self._id

    @id.setter
    def id(self, id):
        # TODO: добавить проверку формата id
        self._id = id

    @property
    def eye_right(self):
        return self._eye_right

    @eye_right.setter
    def eye_right(self, eye):
        try:
            self._eye_right.eyelid.redefine(eye['eyelid'])
            self._eye_right.iris.redefine(eye['iris'])
            self._eye_right.pupil.redefine(eye['pupil'])
        except Exception as err:
            print(f'[ERROR]: Ошибка переопределения правого глаза: {err}')

        # TODO: добавить склеру
        # TODO: добавить глазное дно

    @property
    def eye_left(self):
        return self._eye_left

    @eye_left.setter
    def eye_left(self, eye):
        try:
            self._eye_left.eyelid.redefine(eye['eyelid'])
            self._eye_left.iris.redefine(eye['iris'])
            self._eye_left.pupil.redefine(eye['pupil'])
        except:
            pass

    # получение возраста (полных лет)
    def get_age(self):
        today = datetime.date.today()
        born = datetime.datetime.strptime(self.date_of_birth, "%d-%m-%Y").date()
        self.age = str(today.year - born.year - ((today.month, today.day) < (born.month, born.day)))

    # форматирование номера телефона
    def format_phone(self, phone: str) -> str:
        """
        Преобразует номер телефона в формат +7XXXXXXXXXX

        Args:
            phone (str): Номер телефона в произвольном формате

        Returns:
            str: Отформатированный номер телефона в формате +7XXXXXXXXXX

        Examples:
            >>> format_phone_number("8-999-999 99 99")
            '+79999999999'
            >>> format_phone_number("8(999) 999-99-99")
            '+79999999999'
        """
        try:
            # Удаляем все нецифровые символы
            digits = re.sub(r'\D', '', phone)

            # Проверяем длину номера
            if len(digits) != 11:
                raise ValueError("Номер телефона должен содержать 11 цифр")

            # Проверяем, что вторая цифра - 9
            if digits[1] != '9':
                raise ValueError("Вторая цифра номера должна быть 9")

            # Заменяем первую цифру 8 на 7, если необходимо
            if digits[0] == '8':
                digits = '7' + digits[1:]

            # Формируем итоговую строку
            return f"+{digits}"
        except Exception as err:
            print(f'[ERROR]: форматирование номера телефона {err}')
            return phone

    # представление объекта Subject
    def __repr__(self):
        return f'Subject(id={self.id}, sex={self.sex}, date_of_birth={self.date_of_birth}, sph={self.sph}, phone={self.phone}, additional={self.additional}, date_of_registration={self.date_of_registration}, eye_right={self.eye_right}, eye_left={self.eye_left})'