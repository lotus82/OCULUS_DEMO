from threading import Thread, Event, RLock
import time
from tools.counter import Counter
import asyncio
import json
import numpy as np
import cv2

class FrameGetter:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return FrameGetter.instance

    # инициализация
    def __init__(self, vs):
        self.vs = vs
        self.frame = self.vs.read_frame()
        # Безопасное первичное разбиение
        self._update_sides(self.frame, getattr(self.vs, 'params', {}))
        self.event_stop = Event()
        self._lock = RLock()
        self.counter = Counter()
        # флаги готовности камеры
        self._ready_event = Event()
        self._ready_event.clear()
        self._ready = False
        self._valid_frames_in_row = 0
        self._prev_frame_small = None
        self.__start()

    # конфигурирование
    def configure(self, params):
        # Останавливаем чтение на время переконфигурации
        self.event_stop.set()
        # Ждем корректного завершения цикла чтения
        time.sleep(0.02)
        self.vs.configure(params)
        # Перезапускаем чтение
        # сброс признаков готовности
        self._ready_event.clear()
        self._ready = False
        self._valid_frames_in_row = 0
        self._prev_frame_small = None
        self.__start()

    # запуск
    def __start(self):
        self.event_stop.clear()
        g = Thread(target=self.__get_frame, args=())
        g.daemon = True
        g.start()
        return self

    # получение кадра
    def __get_frame(self):
        self.counter.start()
        while not self.event_stop.is_set():
            self.counter.increment()
            # Читаем кадр атомарно (даже во время переконфигурации read_frame вернёт фон и продренирует статусы)
            frame = self.vs.read_frame()
            # логируем что получили
            if frame is not None:
                try:
                    h, w = frame.shape[:2]
                    #print(f'[FrameGetter] frame size {w}x{h}')
                except Exception as e:
                    print(f'[FrameGetter] read_frame: frame present but shape check failed: {e}')
            else:
                print('[FrameGetter] read_frame: frame is None')
            #with self._lock:
            self.frame = frame
            self._update_sides(self.frame, getattr(self.vs, 'params', {}))
            # обновляем статус готовности камеры
            try:
                if not self._ready:
                    if frame is None:
                        self._valid_frames_in_row = 0
                    else:
                        # уменьшаем размер для быстрой оценки и считаем долю ненулевых
                        small = None
                        try:
                            small = cv2.resize(frame, (64, 36)) if 'cv2' in globals() else None
                        except Exception:
                            small = frame
                        arr = small if small is not None else frame
                        nz = int((arr != 0).sum())
                        total = int(arr.size)
                        nonzero_ratio = (nz / max(1, total))
                        # оценка изменения между кадрами (исключаем полностью фон/статичность)
                        diff_ok = True
                        try:
                            if self._prev_frame_small is not None and arr is not None:
                                # используем среднюю абсолютную разницу на уменьшенном кадре
                                d = np.mean(np.abs(arr.astype(np.int16) - self._prev_frame_small.astype(np.int16)))
                                diff_ok = d >= 0.5
                        except Exception:
                            diff_ok = True
                        self._prev_frame_small = arr.copy() if arr is not None else None
                        if nonzero_ratio > 0.01 and diff_ok:
                            self._valid_frames_in_row += 1
                        else:
                            self._valid_frames_in_row = 0
                        # считаем камеру "готовой" после серии валидных кадров
                        if self._valid_frames_in_row >= 10:
                            self._ready = True
                            self._ready_event.set()
            except Exception:
                # не мешаем основному циклу при любых ошибках диагностики
                pass
            time.sleep(0.006)

    # останов
    def stop(self):
        self.event_stop.set()

    def _update_sides(self, frame, params):
        try:
            if frame is None:
                self.frame_right = frame
                self.frame_left = frame
                return
            h, w = frame.shape[:2]
            # Предпочитаем фактическую ширину кадра
            split = int(w // 2)
            self.frame_right = frame[:, :split]
            self.frame_left = frame[:, split:]
        except Exception:
            # Fallback: оставляем как есть
            self.frame_right = frame
            self.frame_left = frame

    # публичные методы готовности камеры
    def is_ready(self):
        """Готова ли камера к началу обследования (инициализирована/идут валидные кадры)."""
        return self._ready_event.is_set()

    def wait_ready(self, timeout: float = 5.0):
        """Блокирующее ожидание готовности камеры с таймаутом."""
        return self._ready_event.wait(timeout)