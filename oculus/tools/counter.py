from datetime import datetime

class Counter:

    # инициализация
    def __init__(self):
        self._start_time = None
        self._num_occurrences = 0
        self.fps = 0

    # инкрементация
    def increment(self):
        self._num_occurrences += 1
        self.__measure_fps()

    # запуск
    def start(self):
        self._start_time = datetime.now()
        return self

    # измерение fps
    def __measure_fps(self):
        try:
            elapsed_time = (datetime.now() - self._start_time).total_seconds()
            if elapsed_time >= 1.0:
                self.fps = int(self._num_occurrences / elapsed_time)
                self._start_time = datetime.now()
                self._num_occurrences = 0
        except Exception as err:
            print(f'[ERROR]: Ошибка счетчика кадров: {err}')
