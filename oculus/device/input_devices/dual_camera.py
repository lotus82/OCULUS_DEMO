"""
Класс для работы с двумя отдельными камерами (левая и правая камеры) с параллельным захватом в отдельных процессах.
"""
import os
import subprocess
from datetime import datetime
import signal
import sys

import cv2
import numpy as np
import threading
import time
import platform
import queue
from multiprocessing import get_context
from multiprocessing.shared_memory import SharedMemory, ShareableList
from device.input_devices.camera_base import CameraBase


def _safe_check_shared_memory(shm_obj):
    """Безопасная проверка валидности shared memory объекта."""
    try:
        if shm_obj is None:
            return False
        # Проверяем что объект не был закрыт
        if hasattr(shm_obj, 'name') and shm_obj.name is None:
            return False
        # Пытаемся получить доступ к буферу (без чтения)
        if hasattr(shm_obj, 'buf'):
            _ = shm_obj.buf
        return True
    except (AttributeError, ValueError, OSError, RuntimeError):
        return False

def _safe_check_shareable_list(sl_obj):
    """Безопасная проверка валидности ShareableList."""
    try:
        if sl_obj is None:
            return False
        # Проверяем что объект не был закрыт
        if hasattr(sl_obj, 'shm') and (sl_obj.shm is None or sl_obj.shm.name is None):
            return False
        # Пытаемся получить доступ к первому элементу (без изменения)
        if len(sl_obj) > 0:
            _ = sl_obj[0]
        return True
    except (AttributeError, ValueError, OSError, RuntimeError, IndexError):
        return False

def _safe_copy_frame(frame_np, expected_shape):
    """Безопасное копирование кадра из shared memory с множественными проверками."""
    try:
        if frame_np is None:
            return None
        # Проверяем что массив валидный
        if not hasattr(frame_np, 'shape') or not hasattr(frame_np, 'copy'):
            return None
        # Проверяем форму
        if len(frame_np.shape) != len(expected_shape):
            return None
        # Проверяем что размеры не нулевые
        if any(s <= 0 for s in frame_np.shape):
            return None
        # Пытаемся скопировать с таймаутом через отдельный поток
        result = [None]
        error_occurred = [False]
        
        def copy_worker():
            try:
                result[0] = frame_np.copy()
            except Exception:
                error_occurred[0] = True
        
        copy_thread = threading.Thread(target=copy_worker, daemon=True)
        copy_thread.start()
        copy_thread.join(timeout=0.1)  # Таймаут 100мс
        
        if copy_thread.is_alive():
            # Копирование зависло - прерываем
            return None
        
        if error_occurred[0] or result[0] is None:
            return None
        
        # Финальная проверка скопированного массива
        if result[0].shape[0] <= 0 or result[0].shape[1] <= 0:
            return None
        
        return result[0]
    except (AttributeError, ValueError, OSError, RuntimeError, MemoryError):
        return None



def _set_cpu_affinity(cpu_index):
    """Пытаемся настроить аффинити на доступной ОС (Linux/Windows при наличии psutil)."""
    try:
        if cpu_index is None:
            return
        sys_platform = platform.system().lower()
        if sys_platform == 'linux':
            if hasattr(os, 'sched_setaffinity'):
                os.sched_setaffinity(0, {int(cpu_index)})
        elif sys_platform == 'windows':
            try:
                import psutil  # опционально
                p = psutil.Process()
                p.cpu_affinity([int(cpu_index)])
            except Exception:
                pass
    except Exception:
        pass

def _get_current_affinity():
    """Возвращает список ядер, на которых может выполняться текущий процесс."""
    try:
        sys_platform = platform.system().lower()
        if sys_platform == 'linux' and hasattr(os, 'sched_getaffinity'):
            return sorted(list(os.sched_getaffinity(0)))
        elif sys_platform == 'windows':
            try:
                import psutil
                return list(psutil.Process().cpu_affinity())
            except Exception:
                return []
        return []
    except Exception:
        return []

def _set_process_affinity_excluding(exclude_cpus):
    """Ставит аффинити текущему процессу так, чтобы исключить ядра воркеров.
    Работает на Linux (os.sched_setaffinity) и Windows (psutil при наличии).
    """
    try:
        all_count = os.cpu_count() or 1
        all_cpus = set(range(all_count))
        ex = set()
        for c in (exclude_cpus or []):
            try:
                ci = int(c)
                if 0 <= ci < all_count:
                    ex.add(ci)
            except Exception:
                pass
        allowed = [c for c in all_cpus if c not in ex]
        if not allowed:
            # ничего не меняем, чтобы не повесить процесс
            return
        sys_platform = platform.system().lower()
        if sys_platform == 'linux':
            try:
                os.sched_setaffinity(0, set(allowed))
            except Exception:
                pass
        elif sys_platform == 'windows':
            try:
                import psutil
                psutil.Process().cpu_affinity(list(allowed))
            except Exception:
                pass
        try:
            cur = _get_current_affinity()
            print(f"[DualCamera] UI process affinity set to CPUs: {cur}")
        except Exception:
            pass
    except Exception:
        pass

# подключение к камере (создание видеоисточника)
def _open_capture(device_index: int, width: int, height: int, fps: float, fmt: str):

    # Windows предпочитает DSHOW, Linux — V4L2/ANY
    backend = cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_V4L2
    try:
        cap = cv2.VideoCapture(device_index, backend)
    except Exception:
        cap = cv2.VideoCapture(device_index)

    if not cap.isOpened():
        print(f"[ERROR]: Нет доступа к камере с индексом {device_index}")
        return None

    try:
        if fmt == 'MJPG':
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))
        if fmt == 'YUYV':
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('Y', 'U', 'Y', '2'))
        if fps and fps > 0:
            cap.set(cv2.CAP_PROP_FPS, float(fps))
        if width > 0:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(width))
        if height > 0:
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(height))

        # Прогрев
        for _ in range(5):
            cap.read()

    except Exception as e:
        import sys
        sys.stderr.write(f'_open_capture: set property error: {e}\n')
        sys.stderr.flush()
    return cap

# процесс работы камеры
def _capture_worker(
    worker_index,
    device_index,
    width,
    height,
    fps,
    shm_name,
    frame_shape,
    dtype_str,
    counter_name,
    ts_name,
    lock_name,
    configuring_flag_name,
    control_q,
    status_q,
    affinity_cpu=None,
    desired_fourcc=None,
    desired_buffer_size=None,
):
    import sys
    # Локальные версии функций безопасности для воркера
    def _worker_safe_check_shareable_list(sl_obj):
        """Безопасная проверка валидности ShareableList (локальная версия для воркера)."""
        try:
            if sl_obj is None:
                return False
            if hasattr(sl_obj, 'shm') and (sl_obj.shm is None or (hasattr(sl_obj.shm, 'name') and sl_obj.shm.name is None)):
                return False
            if len(sl_obj) > 0:
                _ = sl_obj[0]
            return True
        except (AttributeError, ValueError, OSError, RuntimeError, IndexError):
            return False
    
    sys.stderr.write(f'[Worker{worker_index}] START: device={device_index}, size={width}x{height}, fps={fps}\n')
    sys.stderr.flush()
    try:
        _set_cpu_affinity(affinity_cpu)
        try:
            cur_aff = _get_current_affinity()
            sys.stderr.write(f"[Worker{worker_index}] cpu affinity: requested={affinity_cpu} actual={cur_aff}\n")
            sys.stderr.flush()
        except Exception:
            pass
    except Exception as e:
        sys.stderr.write(f'[Worker{worker_index}] affinity error: {e}\n')
        sys.stderr.flush()

    try:
        dtype = np.dtype(dtype_str)
        shm = SharedMemory(name=shm_name)
        frame_array = np.ndarray(frame_shape, dtype=dtype, buffer=shm.buf)
        sys.stderr.write(f'[Worker{worker_index}] shared memory attached\n')
        sys.stderr.flush()

        frame_counter = ShareableList(name=counter_name)
        last_ts = ShareableList(name=ts_name)
        lock_flag = ShareableList(name=lock_name)
        configuring_flag = ShareableList(name=configuring_flag_name)
        # Устанавливаем флаг в True (в процессе конфигурации)
        configuring_flag[0] = 1
        sys.stderr.write(f'[Worker{worker_index}] shareable lists attached\n')
        sys.stderr.flush()
    except Exception as e:
        sys.stderr.write(f'[Worker{worker_index}] shm error: {e}\n')
        sys.stderr.flush()
        import traceback
        traceback.print_exc(file=sys.stderr)
        return

    def collect_info(c):
        info = {
            'device_index': int(device_index),
            'requested_width': int(width),
            'requested_height': int(height),
            'requested_fps': float(fps or 0),
            'requested_fourcc': desired_fourcc,
            'requested_buffer_size': desired_buffer_size,
            'width': int(c.get(cv2.CAP_PROP_FRAME_WIDTH) or width),
            'height': int(c.get(cv2.CAP_PROP_FRAME_HEIGHT) or height),
            'fps': float(c.get(cv2.CAP_PROP_FPS) or (fps or 0)),
            'buffer_size': int(c.get(cv2.CAP_PROP_BUFFERSIZE) or -1),
        }
        try:
            info['backend'] = c.getBackendName()
        except Exception:
            info['backend'] = None
        try:
            fourcc = int(c.get(cv2.CAP_PROP_FOURCC) or 0)
            info['fourcc'] = ''.join(chr((fourcc >> (8 * i)) & 0xFF) for i in range(4))
        except Exception:
            info['fourcc'] = None
        # Если драйвер не сообщает размер буфера (например, DSHOW -> -1), подставляем запрошенный
        try:
            if int(info.get('buffer_size', -1)) < 0 and desired_buffer_size is not None:
                info['buffer_size'] = int(desired_buffer_size)
        except Exception:
            pass
        return info

    print(f'[Worker{worker_index}] opening camera {device_index}')
    cap = _open_capture(device_index, width, height, fps, desired_fourcc)
    # apply requested props
    #if desired_fourcc:
    #    try:
    #        print(f'[Worker{worker_index}] setting FOURCC to {desired_fourcc}')
    #        cap.set(cv2.CAP_PROP_FOURCC, float(cv2.VideoWriter_fourcc(*desired_fourcc)))
    #        cap.set(cv2.CAP_PROP_FPS, float(fps))
    #    except Exception as e:
    #        print(f'[Worker{worker_index}] failed to set FOURCC: {e}')
    #        pass
    if desired_buffer_size is not None:
        try:
            print(f'[Worker{worker_index}] setting buffer to {desired_buffer_size}')
            cap.set(cv2.CAP_PROP_BUFFERSIZE, float(int(desired_buffer_size)))
        except Exception as e:
            print(f'[Worker{worker_index}] failed to set buffer: {e}')
            pass

    if not cap.isOpened():
        print(f'[Worker{worker_index}] ERROR: camera {device_index} not opened')
        status_q.put((worker_index, 'error', f'Failed to open camera {device_index}'))
        # Оставляем флаг configuring в True (ошибка конфигурации)
        configuring_flag[0] = 1
    else:
        #print(f'[Worker{worker_index}] camera opened successfully')
        info = collect_info(cap)
        #print(f'[Worker{worker_index}] cap_info: {info}')
        status_q.put((worker_index, 'cap_info', info))
        status_q.put((worker_index, 'started', {
            'device_index': device_index,
            'width': width,
            'height': height,
            'fps': fps,
            'fourcc_req': desired_fourcc,
            'buffer_req': desired_buffer_size,
        }))
        print(f'[Worker{worker_index}] entering capture loop')
        # Устанавливаем флаг в False (конфигурация завершена, камера готова)
        configuring_flag[0] = 0

    try:
        while True:
            try:
                while True:
                    cmd = control_q.get_nowait()
                    if not isinstance(cmd, (tuple, list)) or not cmd:
                        continue
                    action = cmd[0]
                    if action == 'stop':
                        status_q.put((worker_index, 'stopping', None))
                        return
                    if action == 'set_property':
                        _, prop_id, value = cmd
                        try:
                            cap.set(float(prop_id), float(value))
                            status_q.put((worker_index, 'property_set', (prop_id, value)))
                            status_q.put((worker_index, 'cap_info', collect_info(cap)))
                        except Exception as e:
                            status_q.put((worker_index, 'property_error', str(e)))
                    elif action == 'set_fourcc':
                        try:
                            _, fourcc_str = cmd
                            val = cv2.VideoWriter_fourcc(*fourcc_str)
                            cap.set(cv2.CAP_PROP_FOURCC, float(val))
                            cap.set(cv2.CAP_PROP_FPS, float(fps))
                            status_q.put((worker_index, 'fourcc_set', fourcc_str))
                            status_q.put((worker_index, 'cap_info', collect_info(cap)))
                        except Exception as e:
                            status_q.put((worker_index, 'fourcc_error', str(e)))
                    elif action == 'set_buffer_size':
                        try:
                            _, buf_sz = cmd
                            cap.set(cv2.CAP_PROP_BUFFERSIZE, float(int(buf_sz)))
                            status_q.put((worker_index, 'buffer_set', int(buf_sz)))
                            status_q.put((worker_index, 'cap_info', collect_info(cap)))
                        except Exception as e:
                            status_q.put((worker_index, 'buffer_error', str(e)))
                    elif action == 'reopen':
                        # Устанавливаем флаг configuring в True при начале переоткрытия
                        configuring_flag[0] = 1
                        try:
                            cap.release()
                        except Exception:
                            pass
                        cap = _open_capture(device_index, width, height, fps, desired_fourcc)
                        # reapply
                        if desired_fourcc:
                            try:
                                cap.set(cv2.CAP_PROP_FOURCC, float(cv2.VideoWriter_fourcc(*desired_fourcc)))
                                cap.set(cv2.CAP_PROP_FPS, float(fps))
                            except Exception:
                                pass
                        if desired_buffer_size is not None:
                            try:
                                cap.set(cv2.CAP_PROP_BUFFERSIZE, float(int(desired_buffer_size)))
                            except Exception:
                                pass
                        status_q.put((worker_index, 'reopened', cap.isOpened()))
                        if cap.isOpened():
                            status_q.put((worker_index, 'cap_info', collect_info(cap)))
                            # Камера успешно открыта, устанавливаем флаг в False
                            configuring_flag[0] = 0
                        else:
                            # Ошибка открытия, оставляем флаг в True
                            configuring_flag[0] = 1
                    elif action == 'switch_device':
                        # Устанавливаем флаг configuring в True при переключении устройства
                        configuring_flag[0] = 1
                        _, new_idx = cmd
                        try:
                            cap.release()
                        except Exception:
                            pass
                        device_index = int(new_idx)
                        cap = _open_capture(device_index, width, height, fps, desired_fourcc)
                        # reapply
                        if desired_fourcc:
                            try:
                                cap.set(cv2.CAP_PROP_FOURCC, float(cv2.VideoWriter_fourcc(*desired_fourcc)))
                                cap.set(cv2.CAP_PROP_FPS, float(fps))
                            except Exception:
                                pass
                        if desired_buffer_size is not None:
                            try:
                                cap.set(cv2.CAP_PROP_BUFFERSIZE, float(int(desired_buffer_size)))
                            except Exception:
                                pass
                        status_q.put((worker_index, 'device_switched', device_index))
                        if cap.isOpened():
                            status_q.put((worker_index, 'cap_info', collect_info(cap)))
                            # Камера успешно открыта, устанавливаем флаг в False
                            configuring_flag[0] = 0
                        else:
                            # Ошибка открытия, оставляем флаг в True
                            configuring_flag[0] = 1
            except queue.Empty:
                pass

            if not cap.isOpened():
                time.sleep(0.1)
                continue

            ret, frame = cap.read()
            if not ret or frame is None:
                status_q.put((worker_index, 'read_fail', None))
                time.sleep(0.005)
                continue

            if frame.shape[1] != width or frame.shape[0] != height:
                frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)

            try:
                # Безопасная проверка валидности shared memory перед записью
                try:
                    if frame_array is None or not hasattr(frame_array, 'shape'):
                        continue
                    if frame is None or frame.shape[0] <= 0 or frame.shape[1] <= 0:
                        continue
                    # Проверяем совместимость размеров
                    if frame_array.shape != frame.shape:
                        continue
                except (AttributeError, ValueError):
                    continue
                
                # Безопасная установка блокировки
                try:
                    if _worker_safe_check_shareable_list(lock_flag):
                        lock_flag[0] = 1
                    else:
                        continue
                except Exception:
                    continue
                
                # Безопасная запись в shared memory
                try:
                    np.copyto(frame_array, frame)
                except (ValueError, RuntimeError, MemoryError) as e:
                    sys.stderr.write(f'[Worker{worker_index}] copyto failed: {e}\n')
                    sys.stderr.flush()
                    try:
                        if _worker_safe_check_shareable_list(lock_flag):
                            lock_flag[0] = 0
                    except Exception:
                        pass
                    continue
                
                # Безопасное обновление счетчиков
                try:
                    if _worker_safe_check_shareable_list(frame_counter):
                        frame_counter[0] = int(frame_counter[0]) + 1
                    if _worker_safe_check_shareable_list(last_ts):
                        last_ts[0] = time.time()
                except Exception:
                    pass
                #if int(frame_counter[0]) % 30 == 0:
                #    print(f'[Worker{worker_index}] captured frame {frame_counter[0]}, shape={frame.shape}')
            except Exception as e:
                sys.stderr.write(f'[Worker{worker_index}] frame write error: {e}\n')
                sys.stderr.flush()
            finally:
                # Безопасное снятие блокировки
                try:
                    if _worker_safe_check_shareable_list(lock_flag):
                        lock_flag[0] = 0
                except Exception:
                    pass
    except KeyboardInterrupt:
        pass
    except Exception as e:
        status_q.put((worker_index, 'exception', str(e)))
    finally:
        try:
            cap.release()
        except Exception:
            pass
        try:
            shm.close()
        except Exception:
            pass


class DualCamera(CameraBase):
    """
    Класс для работы с двумя отдельными камерами.
    Использует два независимых источника видеопотока для левого и правого глаза.
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return DualCamera.instance

    # инициализация
    def __init__(self, config):
        """
        Инициализация двух отдельных камер.

        Args:
            config: Конфигурационный словарь с параметрами камер
                   config['params']['left'] и config['params']['right']
        """
        super().__init__(config)
        self.camera_type = 'dual'
        self.camera_index = None
        self._status = 'configuring'
        self._flag_configuring = True
        # Параметры для левой и правой камеры: читаем из left/right, иначе fallback на default
        try:
            p = config.get('params', {})
            print(f'[DualCamera] config has params keys: {list(p.keys())}')
        except Exception:
            p = {}
            print('[DualCamera] config does not have params key')
        # Важно: отображение как у оператора — правый глаз пациента слева
        self.params_left = p.get('right', p.get('default', {}))
        self.params_right = p.get('left', p.get('default', {}))
        self.focus_right = 512
        self.focus_left = 512
        # Основные параметры для совместимости с базовым классом
        self.params = self.params_left  # Используем левую камеру как основную
        # Убираем умножение на 2 - оно должно происходить в read_frame() при объединении
        
        self.__fon_left, self.__fon_right = self.__get_fon()

        # multiprocessing context and shared resources
        self._ctx = get_context('spawn')
        self._width = int(self.params_left.get('width', 800))
        self._height = int(self.params_left.get('height', 600))
        self._fps = float(self.params_left.get('fps', 30.0))
        self._dtype = np.dtype('uint8')
        self._channels = 3
        self._frame_shape = (self._height, self._width, self._channels)

        # state per camera: 0-left, 1-right
        self._shm = [None, None]
        self._frames_np = [None, None]
        self._frame_counters = [None, None]
        self._last_ts = [None, None]
        self._lock_flags = [None, None]
        self._configuring_flags = [None, None]  # ShareableList для флагов configuring из воркеров
        self._control_q = [self._ctx.Queue(), self._ctx.Queue()]
        self._status_q = self._ctx.Queue()
        self._procs = [None, None]
        self._cap_info = [{}, {}]
        self._cpu_affinity = (
            self.params_left.get('cpu', None),
            self.params_right.get('cpu', None),
        )
        self._initial_fourcc = (
            (self.params_left.get('format') or None),
            (self.params_right.get('format') or None),
        )
        self._initial_buffer = (
            self.params_left.get('buffer', None),
            self.params_right.get('buffer', None),
        )

        # если обе стороны указывают на один индекс, будем дублировать левый кадр направо
        self._mirror_right_from_left = False

        # start workers
        print('[DualCamera] init with params:', self.params_left, self.params_right)
        self.__spawn_workers()
        print('[DualCamera] workers spawned')
        # perf
        self._perf_prev = [0, 0]
        self._perf_time = time.time()
        self._perf_window = 1.0
        self._last_fps = [0.0, 0.0]
        self._last_mbps = [0.0, 0.0]
        
        # Переменные для безопасного изменения автофокуса
        self.focus_timer = None
        self.focus_lock = threading.Lock()
        self.last_focus_value = None
        self.focus_delay = 0.05

        # Служебные счётчики старта воркеров и тайм-аут переконфигурации
        self._expected_workers = 0
        self._workers_started = 0
        self._reconfig_started_at = 0.0

        # Индикация ошибок чтения кадров
        self._last_error_time = 0.0

    # декоратор для замера времени выполнения
    def time_counter(func):
        def wraper(*args, **kwargs):
            print(f'*** начало {func.__name__} {datetime.now()}')
            start = time.time()
            result = func(*args, **kwargs)
            end = time.time()
            print(f'*** завершение {func.__name__} {datetime.now()}, выполнена за {end - start:.4f} секунд')
            return result

        return wraper

    # получение текущего статуса камеры
    #@time_counter
    def get_status(self):
        """Текущий статус модуля камер: configuring | error | ready."""
        try:
            # Обновляем очередь статусов и снимаем флаг при необходимости
            __flag_frames = False
            try:
                self._drain_status()
            except Exception:
                pass
            # Защита от залипания
            try:
                any_alive = False
                any_frames = False
                try:
                    for i in (0, 1):
                        if self._procs[i] is not None and self._procs[i].is_alive():
                            any_alive = True
                        # Требуем реальности потока: fps>0 и mbps>0
                        lf = float(self._last_fps[i]) if hasattr(self, '_last_fps') else 0.0
                        lm = float(self._last_mbps[i]) if hasattr(self, '_last_mbps') else 0.0
                        if lf > 0.05 and lm > 0.05:
                            any_frames = True
                except Exception:
                    pass
                if any_alive and any_frames:
                    __flag_frames = True
            except Exception:
                pass

            # Читаем флаги configuring из ShareableList (если доступны)
            try:
                configuring_left = True  # По умолчанию считаем что конфигурируется
                configuring_right = True
                
                if self._configuring_flags[0] is not None:
                    configuring_left = bool(int(self._configuring_flags[0][0]))
                
                # Если правая камера зеркалируется с левой, используем флаг левой камеры
                if self._mirror_right_from_left:
                    configuring_right = configuring_left
                elif self._configuring_flags[1] is not None:
                    configuring_right = bool(int(self._configuring_flags[1][0]))
                
                # Если хотя бы одна камера конфигурируется, общий статус - configuring
                self._flag_configuring = configuring_left or configuring_right
            except Exception:
                self._flag_configuring = True  # По умолчанию считаем что конфигурируется

            # Приоритеты статуса: configuring > ready > error > configuring
            if self._flag_configuring:
                self._status = 'configuring'
            else:
                if __flag_frames:
                    self._status = 'ready'
                #elif self.has_recent_error(0.5):
                #    self._status = 'error'
                else:
                    self._status = 'configuring'

            return self._status
        except Exception:
            return getattr(self, '_status', 'ready')

    # получение фоновых картинок
    def __get_fon(self):
        """Получение фоновых картинок (h, w, 3)."""
        h = int(self.params_left.get('height', 600))
        w = int(self.params_left.get('width', 800))
        fon_l = np.zeros((h, w, 3), np.uint8)
        fon_r = np.zeros((h, w, 3), np.uint8)
        fon_l[:, :] = (10, 10, 10)
        fon_r[:, :] = (10, 10, 10)
        try:
            cv2.putText(fon_l, '⛭', (20, int(h // 2)), cv2.FONT_HERSHEY_SIMPLEX, 2, (136, 136, 136), 2, 2)
            cv2.putText(fon_r, '⛭', (20, int(h // 2)), cv2.FONT_HERSHEY_SIMPLEX, 2, (136, 136, 136), 2, 2)
        except Exception:
            pass
        return fon_l, fon_r

    # объекдинение фоновых картинок
    def __get_combined_fon(self):
        try:
            return np.hstack((self.__fon_left, self.__fon_right))
        except Exception:
            return np.zeros((self._height, self._width * 2, 3), np.uint8)

    # получение списка индексов камер
    @staticmethod
    def get_cams_indexes():
        """Получение списка индексов камер."""
        indexes = []
        if not os.name == 'nt':
            devs = os.listdir('/dev')
            indexes = [int(dev[-1]) for dev in devs if dev.startswith('video')]
            indexes = sorted(indexes)
        else:
            indexes = [0,]
        return indexes

    # проверка существования камеры по индексу
    def __check_cam_exist(self, index):
        """Проверка существования камеры."""
        return True if index in DualCamera.get_cams_indexes() else False

    #
    def read_status_nonblocking(self, max_items: int = 32):
        """Читает сообщения из очереди статуса без блокировки."""
        msgs = []
        for _ in range(max_items):
            try:
                msgs.append(self._status_q.get_nowait())
            except queue.Empty:
                break
        # Update local cap_info cache
        for (widx, kind, payload) in msgs:
            if kind == 'cap_info' and isinstance(widx, int) and widx in (0, 1):
                try:
                    self._cap_info[widx] = dict(payload or {})
                except Exception:
                    pass
        return msgs

    # принудительная очистка всех ресурсов multiprocessing
    def _cleanup_resources(self):
        """Принудительная очистка всех multiprocessing ресурсов."""
        print('[DualCamera] _cleanup_resources: starting cleanup')
        
        # останавливаем процессы
        for i, p in enumerate(self._procs):
            if p is not None and p.is_alive():
                try:
                    self._control_q[i].put(('stop',))
                    p.join(timeout=1.0)
                    if p.is_alive():
                        p.terminate()
                        p.join(timeout=0.5)
                except Exception as e:
                    print(f'[DualCamera] error stopping worker {i}: {e}')
        
        # очищаем очереди
        for q in self._control_q:
            try:
                while not q.empty():
                    q.get_nowait()
            except:
                pass
        try:
            while not self._status_q.empty():
                self._status_q.get_nowait()
        except:
            pass
        
        # освобождаем shared memory и shareable lists
        for i in (0, 1):
            try:
                if self._shm[i] is not None:
                    self._shm[i].close()
                    self._shm[i].unlink()
                    self._shm[i] = None
                if self._frame_counters[i] is not None:
                    self._frame_counters[i].shm.close()
                    self._frame_counters[i].shm.unlink()
                    self._frame_counters[i] = None
                if self._last_ts[i] is not None:
                    self._last_ts[i].shm.close()
                    self._last_ts[i].shm.unlink()
                    self._last_ts[i] = None
                if self._lock_flags[i] is not None:
                    self._lock_flags[i].shm.close()
                    self._lock_flags[i].shm.unlink()
                    self._lock_flags[i] = None
                if self._configuring_flags[i] is not None:
                    self._configuring_flags[i].shm.close()
                    self._configuring_flags[i].shm.unlink()
                    self._configuring_flags[i] = None
            except Exception as e:
                print(f'[DualCamera] error cleaning resources {i}: {e}')
        
        # сбрасываем ссылки
        self._frames_np = [None, None]
        self._procs = [None, None]
        
        print('[DualCamera] _cleanup_resources: cleanup completed')

    # перезапуск воркеров
    def __spawn_workers(self):
        # cap_release() заменен на _cleanup_resources() ниже

        # отключаем автофокус и устанавливаем значение фокуса
        if os.name != 'nt':
            os.system(f'v4l2-ctl -d /dev/video0 -c focus_auto=0')
            os.system(f'v4l2-ctl -d /dev/video2 -c focus_auto=0')
            os.system(f'v4l2-ctl -d /dev/video0 -c focus_absolute={self.focus_right}')
            os.system(f'v4l2-ctl -d /dev/video0 -c focus_absolute={self.focus_left}')

        self._width = int(self.params_left.get('width', self._width))
        self._height = int(self.params_left.get('height', self._height))
        self._fps = float(self.params_left.get('fps', self._fps))
        self._frame_shape = (self._height, self._width, self._channels)
        # обновляем фон под новые размеры
        try:
            self.__fon_left = np.zeros(self._frame_shape, np.uint8)
            self.__fon_right = np.zeros(self._frame_shape, np.uint8)
        except Exception:
            pass
        
        # принудительная очистка всех ресурсов
        self._cleanup_resources()

        for i, params in enumerate([self.params_left, self.params_right]):
            try:
                nbytes = int(self._width * self._height * self._channels * self._dtype.itemsize)
                shm = SharedMemory(create=True, size=nbytes)
                self._shm[i] = shm
                arr = np.ndarray(self._frame_shape, dtype=self._dtype, buffer=shm.buf)
                arr[:] = 0
                self._frames_np[i] = arr
            except Exception as e:
                # Безопасная деградация: помечаем ресурсы как недоступные
                print(f'[DualCamera] SharedMemory create failed for cam {i}: {e}')
                try:
                    if self._shm[i] is not None:
                        self._shm[i].close()
                        self._shm[i].unlink()
                except Exception:
                    pass
                self._shm[i] = None
                self._frames_np[i] = None
            try:
                if self._frames_np[i] is not None:
                    counter = ShareableList([0])
                    last_ts = ShareableList([0.0])
                    lock_flag = ShareableList([0])
                    configuring_flag = ShareableList([1])  # 1 = True (в процессе конфигурации)
                else:
                    counter = None
                    last_ts = None
                    lock_flag = None
                    configuring_flag = None
                self._frame_counters[i] = counter
                self._last_ts[i] = last_ts
                self._lock_flags[i] = lock_flag
                self._configuring_flags[i] = configuring_flag
            except Exception as e:
                print(f'[DualCamera] ShareableList create failed for cam {i}: {e}')
                self._frame_counters[i] = None
                self._last_ts[i] = None
                self._lock_flags[i] = None
                self._configuring_flags[i] = None

        # получаем доступные камеры и определяем индексы
        available_cams = DualCamera.get_cams_indexes()
        left_idx = int(self.params_left.get('index', 2))
        right_idx = int(self.params_right.get('index', 0))
        
        # если указанные индексы недоступны, используем доступные
        if left_idx not in available_cams and available_cams:
            left_idx = available_cams[0]
        if right_idx not in available_cams and len(available_cams) > 1:
            right_idx = available_cams[1]
        elif right_idx not in available_cams and len(available_cams) == 1:
            right_idx = available_cams[0]  # используем ту же камеру
        
        print(f'[DualCamera] Камеры: left={left_idx}, right={right_idx}, доступно={available_cams}')
        
        # Принудительно выносим UI на другие ядра, если указаны cpu у воркеров
        try:
            worker_cpus = []
            if self._cpu_affinity and isinstance(self._cpu_affinity, tuple):
                for c in self._cpu_affinity:
                    if c is not None:
                        worker_cpus.append(c)
            _set_process_affinity_excluding(worker_cpus)
            if worker_cpus:
                print(f"[DualCamera] Planned worker CPUs: {worker_cpus}")
        except Exception:
            pass

        # запускаем воркеры
        started_procs = 0
        # флаг зеркалирования сбрасываем, пересчитаем заново ниже
        self._mirror_right_from_left = False

        for i, device_idx in enumerate([left_idx, right_idx]):
            if device_idx is None:
                print(f'[DualCamera] пропускаем воркер {i} (камера недоступна)')
                self._procs[i] = None
                continue
            # если ресурсы shared memory не создались — пропускаем запуск воркера
            if self._frames_np[i] is None or self._shm[i] is None:
                print(f'[DualCamera] пропускаем воркер {i} (SharedMemory недоступна)')
                self._procs[i] = None
                continue
            
            # если обе камеры указывают на одно устройство, запускаем только один воркер
            if i == 1 and left_idx == right_idx:
                print(f'[DualCamera] пропускаем воркер {i} (дублирует устройство {left_idx})')
                self._procs[i] = None
                self._mirror_right_from_left = True
                continue
            
            p = self._ctx.Process(
                target=_capture_worker,
                kwargs=dict(
                    worker_index=i,
                    device_index=device_idx,
                    width=self._width,
                    height=self._height,
                    fps=self._fps,
                    shm_name=self._shm[i].name,
                    frame_shape=self._frame_shape,
                    dtype_str=self._dtype.str,
                    counter_name=self._frame_counters[i].shm.name,
                    ts_name=self._last_ts[i].shm.name,
                    lock_name=self._lock_flags[i].shm.name,
                    configuring_flag_name=self._configuring_flags[i].shm.name,
                    control_q=self._control_q[i],
                    status_q=self._status_q,
                    affinity_cpu=self._cpu_affinity[i],
                    desired_fourcc=(self._initial_fourcc[i].upper() if isinstance(self._initial_fourcc[i], str) else None),
                    desired_buffer_size=self._initial_buffer[i],
                ),
                daemon=True,
                name=f'DualCamWorker-{i}',
            )
            p.start()
            self._procs[i] = p
            started_procs += 1

        # ожидание старта переносим в _drain_status: фиксируем ожидание и таймер
        self._expected_workers = started_procs
        self._workers_started = 0
        self._reconfig_started_at = time.time()
        # Флаг configuring теперь читается из ShareableList в get_status()

    def create_cap(self, config):
        """Создание/пересоздание процессов захвата для обеих камер."""
        self._status = 'configuring'
        # Обновляем параметры
        if 'left' in config:
            self.params_left.update(config['left'])
        if 'right' in config:
            self.params_right.update(config['right'])
        self.params.update(config.get('left', config))
        # Применяем новые настройки
        self._initial_fourcc = (
            (self.params_left.get('format') or None),
            (self.params_right.get('format') or None),
        )
        self._initial_buffer = (
            self.params_left.get('buffer', None),
            self.params_right.get('buffer', None),
        )

        self.__spawn_workers()

    def configure(self, params):
        """Конфигурирование параметров камеры (перезапуск процессов при смене режима)."""
        mode_changed = False
        if not (params.get('index', None) == self.camera_index):
            mode_changed = True
            self.camera_index = params.get('index', None)
        else:
            mode_changed = (
                (self.params_left.get('format') != params.get('format', self.params_left.get('format'))) or
                (self.params_left.get('fps') != params.get('fps', self.params_left.get('fps'))) or
                (self.params_left.get('width') != params.get('width', self.params_left.get('width'))) or
                (self.params_left.get('height') != params.get('height', self.params_left.get('height')))
            )
        self.__apply_params(params)
        if mode_changed:
            self.status = 'release'
            params.pop('index', 0)
            self.params_left.update(params)
            self.params_right.update(params)
            self.__spawn_workers()

    def read_frame(self):
        """Чтение объединённого кадра (левая|правая)."""
        # Не блокируемся на переконфигурации — всегда возвращаем кадр/фон
        # Обновляем статусы воркеров, чтобы снять флаг переконфигурации вовремя
        try:
            self._drain_status()
        except Exception:
            pass
        left_frame, right_frame = self.read_frames()
        if left_frame is None or right_frame is None:
            print('[DualCamera] read_frame: one of frames is None')
            return self.__get_combined_fon()
        try:
            # выравниваем размеры на лету до целевого размера
            target_h, target_w = self._height, self._width
            # левая половина
            if left_frame is self.__fon_left or left_frame is None:
                left_use = self.__fon_left
            else:
                lf = left_frame
                if lf.shape[0] != target_h or lf.shape[1] != target_w:
                    try:
                        lf = cv2.resize(lf, (target_w, target_h), interpolation=cv2.INTER_AREA)
                    except Exception:
                        lf = self.__fon_left
                left_use = lf
            # правая половина
            if self._mirror_right_from_left and (right_frame is self.__fon_right or right_frame is None):
                right_frame = left_use
            if right_frame is self.__fon_right or right_frame is None:
                right_use = self.__fon_right
            else:
                rf = right_frame
                if rf.shape[0] != target_h or rf.shape[1] != target_w:
                    try:
                        rf = cv2.resize(rf, (target_w, target_h), interpolation=cv2.INTER_AREA)
                    except Exception:
                        rf = self.__fon_right
                right_use = rf
            combined = np.hstack((left_use, right_use))
            return combined
        except Exception as e:
            print(f'[DualCamera] read_frame: hstack failed: {e}')
            return self.__get_combined_fon()

    def read_frames(self):
        """Чтение текущих кадров из общей памяти с максимальной защитой от segfault."""
        # Дрениуем статусы, чтобы обновлять cap_info
        try:
            self._drain_status()
        except Exception:
            pass
        # Не блокируемся; если нет кадра — вернём фон
        frames = []
        for i in (0, 1):
            proc_alive = False
            try:
                proc_alive = bool(self._procs[i] and self._procs[i].is_alive())
            except Exception:
                proc_alive = False
            
            # Безопасная проверка наличия shared memory
            if not _safe_check_shared_memory(self._shm[i]):
                frames.append(self.__fon_left if i == 0 else self.__fon_right)
                continue
            
            if self._frames_np[i] is None:
                frames.append(self.__fon_left if i == 0 else self.__fon_right)
                continue
            
            # Безопасная проверка lock flag
            lock_valid = False
            lock_value = 0
            try:
                if _safe_check_shareable_list(self._lock_flags[i]):
                    lock_valid = True
                    lock_value = int(self._lock_flags[i][0])
            except Exception:
                lock_valid = False
            
            # Ожидание освобождения блокировки (только если lock валидный)
            if lock_valid:
                t0 = time.time()
                while lock_value == 1 and (time.time() - t0) < 0.005:
                    try:
                        if _safe_check_shareable_list(self._lock_flags[i]):
                            lock_value = int(self._lock_flags[i][0])
                        else:
                            break
                        time.sleep(0.0005)
                    except Exception:
                        break
            
            # Безопасное копирование кадра
            try:
                expected_shape = self._frame_shape
                frame_copy = _safe_copy_frame(self._frames_np[i], expected_shape)
                
                # проверяем что кадр валидный
                if frame_copy is not None and frame_copy.shape[0] > 0 and frame_copy.shape[1] > 0:
                    # проверяем не все ли нули
                    try:
                        nonzero = (frame_copy != 0).sum()
                        total = frame_copy.size
                        if nonzero > total * 0.01:  # хотя бы 1% ненулевых
                            frames.append(frame_copy)
                        else:
                            # Не считаем ошибкой, если воркер отсутствует или активировано зеркалирование для правой камеры
                            if proc_alive and not (self._mirror_right_from_left and i == 1):
                                self._last_error_time = time.time()
                            frames.append(self.__fon_left if i == 0 else self.__fon_right)
                    except Exception:
                        # Ошибка при проверке - возвращаем фон
                        if proc_alive and not (self._mirror_right_from_left and i == 1):
                            self._last_error_time = time.time()
                        frames.append(self.__fon_left if i == 0 else self.__fon_right)
                else:
                    if proc_alive and not (self._mirror_right_from_left and i == 1):
                        self._last_error_time = time.time()
                    frames.append(self.__fon_left if i == 0 else self.__fon_right)
            except (AttributeError, ValueError, OSError, RuntimeError, MemoryError) as e:
                print(f'[DualCamera] copy frame {i} failed: {e}')
                if proc_alive and not (self._mirror_right_from_left and i == 1):
                    self._last_error_time = time.time()
                frames.append(self.__fon_left if i == 0 else self.__fon_right)
            except Exception as e:
                # Ловим все остальные исключения, включая segfault-подобные
                print(f'[DualCamera] unexpected error reading frame {i}: {e}')
                if proc_alive and not (self._mirror_right_from_left and i == 1):
                    self._last_error_time = time.time()
                frames.append(self.__fon_left if i == 0 else self.__fon_right)
        
        # не дублируем кадры - оставляем фон для неработающей камеры
        
        try:
            self._log_perf()
        except Exception:
            pass
        
        return frames[0], frames[1]

    def _drain_status(self, max_items: int = 64):
        for _ in range(max_items):
            try:
                widx, kind, payload = self._status_q.get_nowait()
            except queue.Empty:
                break
            if kind == 'cap_info' and widx in (0, 1):
                try:
                    self._cap_info[widx] = dict(payload or {})
                    #print(f"[DualCamera] cap_info[{widx}]:", self._cap_info[widx])
                except Exception:
                    pass
            elif kind in ('error', 'exception', 'read_fail'):
                print(f"[DualCamera] worker{widx} {kind}: {payload}")
                try:
                    self._last_error_time = time.time()
                except Exception:
                    pass
            else:
                # debug other statuses
                pass
                #print(f"[DualCamera] status {widx}::{kind} -> {payload}")

            # учёт запуска воркеров и управление индикатором переконфигурации
            if kind == 'started':
                try:
                    self._workers_started += 1
                except Exception:
                    self._workers_started = 1
            
        # Обновляем статус, когда все ожидаемые воркеры запущены
        try:
            # если все воркеры стартовали
            if self._expected_workers > 0 and self._workers_started >= self._expected_workers:
                self._status = 'ready'
        except Exception:
            pass

    def _log_perf(self):
        now = time.time()
        dt = now - self._perf_time
        if dt < self._perf_window:
            return
        for i in (0, 1):
            cur = int(self._frame_counters[i][0]) if self._frame_counters[i] is not None else 0
            diff = max(0, cur - self._perf_prev[i])
            fps = diff / dt if dt > 0 else 0.0
            info = self._cap_info[i]
            w = int(info.get('width', self._width))
            h = int(info.get('height', self._height))
            ch = self._channels
            bpp = self._dtype.itemsize
            mbps = (fps * w * h * ch * bpp) / (1024 * 1024)
            backend = info.get('backend')
            fourcc = info.get('fourcc')
            bufsize = info.get('buffer_size')
            req_fps = info.get('requested_fps')
            #print(
            #    f"[DualCamera] Cam {i}: {fps:.1f} FPS, {mbps:.1f} MB/s | {w}x{h} ch={ch} bpp={bpp} "
            #    f"backend={backend} fourcc={fourcc} buf={bufsize} req_fps={req_fps}")
            self._perf_prev[i] = cur
            # сохраняем последние метрики для использования в get_status
            try:
                self._last_fps[i] = float(fps)
                self._last_mbps[i] = float(mbps)
            except Exception:
                pass
        self._perf_time = now

    def __apply_params(self, params):
        print(f'*** gain={params.get("gain", "*None*")}')
        """Применение параметров камеры через v4l2-ctl."""
        # Применяем параметры к обеим камерам
        for side, side_params in [('left', self.params_left), ('right', self.params_right)]:
            camera_number = side_params.get('number', side_params.get('index', 0))
            if (self.params_left['brightness'] != params.get('brightness', self.params_left['brightness'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c brightness={params.get('brightness', 0)}")
            if (self.params_left['contrast'] != params.get('contrast', self.params_left['contrast'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c contrast={params.get('contrast', 0)}")
            if (self.params_left['saturation'] != params.get('saturation', self.params_left['saturation'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c saturation={params.get('saturation', 0)}")
            if (self.params_left['hue'] != params.get('hue', self.params_left['hue'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c hue={params.get('hue', 0)}")
            if (self.params_left['gamma'] != params.get('gamma', self.params_left['gamma'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c gamma={params.get('gamma', 100)}")
            if (self.params_left['gain'] != params.get('gain', self.params_left['gain'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c gain={params.get('gain', 0)}")
                print(f'*** изменено значение параметра gain = {params.get("gain", 0)}')
            if (self.params_left['white_balance_temperature_auto'] != params.get('white_balance_temperature_auto', self.params_left['white_balance_temperature_auto'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c white_balance_temperature_auto={params.get('white_balance_temperature_auto', 0)}")
            if (self.params_left['white_balance_temperature'] != params.get('white_balance_temperature', self.params_left['white_balance_temperature'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c white_balance_temperature={params.get('white_balance_temperature', 4600)}")
            if (self.params_left['sharpness'] != params.get('sharpness', self.params_left['sharpness'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c sharpness={params.get('sharpness', 0)}")
            if (self.params_left['exposure_auto'] != params.get('exposure_auto', self.params_left['exposure_auto'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c exposure_auto={params.get('exposure_auto', 0)}")
            if (self.params_left['exposure_absolute'] != params.get('exposure_absolute', self.params_left['exposure_absolute'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c exposure_absolute={params.get('exposure_absolute', 100)}")
            if (self.params_left['backlight_compensation'] != params.get('backlight_compensation', self.params_left['backlight_compensation'])):
                os.system(f"v4l2-ctl -d /dev/video{camera_number} -c backlight_compensation={params.get('backlight_compensation', 0)}")

    def get_accurate_fps(self):
        """Получение точного FPS камеры (используем FPS левой камеры)."""
        return 5.0
        start_time = time.time()
        frame_count = 0

        for _ in range(60):
            cap = self.__cap_left
            if cap is None:
                break
            ret, _ = cap.read()
            if ret:
                frame_count += 1

        end_time = time.time()

        if frame_count > 0 and (end_time - start_time) > 0:
            actual_fps = frame_count / (end_time - start_time)
            return actual_fps

        cap = self.__cap_left
        if cap is None:
            return 0.0
        return cap.get(cv2.CAP_PROP_FPS)

    def get_camera_info(self):
        """Получение информации о камере."""
        info = self.params.copy()
        # добавляем cap_info для каждой камеры
        info['left'] = self.params_left.copy()
        info['left']['cap_info'] = self._cap_info[0]
        info['right'] = self.params_right.copy()
        info['right']['cap_info'] = self._cap_info[1]
        # добавляем статистику производительности
        info['performance'] = {
            'left': {
                'fps': self._compute_fps_for_cam(0),
                'frames_total': int(self._frame_counters[0][0]) if self._frame_counters[0] is not None else 0,
                'last_ts': float(self._last_ts[0][0]) if self._last_ts[0] is not None else 0.0,
                'is_alive': bool(self._procs[0] and self._procs[0].is_alive()) if self._procs[0] is not None else False,
            },
            'right': {
                'fps': self._compute_fps_for_cam(1),
                'frames_total': int(self._frame_counters[1][0]) if self._frame_counters[1] is not None else 0,
                'last_ts': float(self._last_ts[1][0]) if self._last_ts[1] is not None else 0.0,
                'is_alive': bool(self._procs[1] and self._procs[1].is_alive()) if self._procs[1] is not None else False,
            },
        }
        return info

    def _compute_fps_for_cam(self, idx):
        """Вычисляет текущий FPS для камеры (приблизительно)."""
        try:
            now = time.time()
            diff = now - self._perf_time
            if diff < 0.1 or self._perf_prev[idx] == 0:
                return 0.0
            cur = int(self._frame_counters[idx][0]) if self._frame_counters[idx] is not None else 0
            fps = (cur - self._perf_prev[idx]) / diff
            return max(0.0, fps)
        except Exception:
            return 0.0



    # ==================================================================================================================
    # ПОЛУЧЕНИЕ СПИСКА ДОСТУПНЫХ КАМЕР
    # ==================================================================================================================

    def get_cameras(self):
        return [self.params_right['index'], self.params_left['index']]
        """Получение списка доступных камер."""
        if os.name == 'nt':
            return self.__get_windows_cameras()
        else:
            return self.__get_linux_cameras()

    def __get_windows_cameras(self):
        """Получение списка камер в Windows."""
        cameras = []
        for i in range(5):
            try:
                cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        cameras.append(i)
                        print(f"✅ Windows: найдена камера {i}")
                    cap.release()
                else:
                    cap.release()
            except Exception as e:
                print(f"⚠️  Ошибка при проверке камеры {i}: {e}")
                continue

        if not cameras:
            print("ℹ️  Камеры не найдены, пробуем другой метод...")
            cameras = self.__get_windows_cameras_fallback()

        return cameras

    def __get_windows_cameras_fallback(self):
        """Альтернативный метод поиска камер в Windows."""
        cameras = []
        backends = [cv2.CAP_ANY, cv2.CAP_DSHOW, cv2.CAP_MSMF]

        for backend in backends:
            try:
                cap = cv2.VideoCapture(0, backend)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        cameras.append(0)
                        print(f"✅ Windows альтернативный: найдена камера 0 (бэкенд: {backend})")
                    cap.release()
                    break
            except Exception as e:
                print(f"⚠️  Ошибка с бэкендом {backend}: {e}")
                continue

        return cameras

    def __get_linux_cameras(self):
        """Получение списка камер в Linux через v4l2-ctl."""
        cameras = []
        try:
            result = subprocess.run(['v4l2-ctl', '--list-devices'], capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                lines = result.stdout.split('\n')
                current_device = None

                for line in lines:
                    if line and not line.startswith('\t'):
                        current_device = line.rstrip(':')
                    elif line.startswith('\t/dev/video'):
                        device_path = line.strip()
                        device_index = device_path.split('/dev/video')[-1]
                        if device_index.isdigit():
                            cameras.append(int(device_index))
                            self.v4l2_devices[int(device_index)] = {
                                'path': device_path,
                                'name': current_device
                            }
                            print(f"✅ Linux: найдена камера {device_index} - {current_device}")

            else:
                print("⚠️  v4l2-ctl не доступен, используем fallback метод")
                cameras = self.__get_linux_cameras_fallback()

        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError) as e:
            print(f"⚠️  Ошибка v4l2-ctl: {e}, используем fallback метод")
            cameras = self.__get_linux_cameras_fallback()

        return cameras

    def __get_linux_cameras_fallback(self):
        """Альтернативный метод для Linux без v4l2-ctl."""
        cameras = []
        for i in range(5):
            try:
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        cameras.append(i)
                        print(f"✅ Linux fallback: найдена камера {i}")
                    cap.release()
            except Exception as e:
                print(f"⚠️  Ошибка при проверке камеры {i}: {e}")
                continue
        return cameras






    def __change_params(self):
        """Совместимость (перезапуск воркеров)."""
        self.__spawn_workers()

    def cap_release(self):
        """Остановка процессов захвата и освобождение общей памяти."""
        try:
            # stop workers
            for q in self._control_q:
                try:
                    q.put(('stop',))
                except Exception:
                    pass
            for p in (self._procs or []):
                if p is None:
                    continue
                try:
                    p.join(timeout=1.5)
                except Exception:
                    pass
                try:
                    if p.is_alive():
                        p.terminate()
                except Exception:
                    pass
            # release shareables
            for lst in [x for x in (self._frame_counters + self._last_ts + self._lock_flags + self._configuring_flags) if x is not None]:
                try:
                    lst.shm.close()
                    lst.shm.unlink()
                except Exception:
                    pass
            for shm in [x for x in self._shm if x is not None]:
                try:
                    shm.close()
                    shm.unlink()
                except Exception:
                    pass
            return True
        except Exception as err:
            print('[ERROR]: Ошибка закрытия источника видеопотока: ' + str(err))
            return False

    def is_reconfiguring(self):
        """Флаг переконфигурации отключён: всегда считаем готовым."""
        return False

    def has_recent_error(self, window_sec: float = 1.0):
        """Есть ли недавняя ошибка чтения/захвата за последние window_sec секунд."""
        try:
            return (time.time() - float(self._last_error_time)) < float(window_sec)
        except Exception:
            return False




    # ==================================================================================================================
    # ИЗМЕНЕНИЕ ФОРМАТА И БУФЕРА В РАНТАЙМЕ
    # ==================================================================================================================

    def set_property(self, side: str, prop_id: float, value: float):
        idx = 0 if side == 'left' else 1
        self._control_q[idx].put(('set_property', prop_id, value))

    def set_fourcc(self, side: str, fourcc: str):
        idx = 0 if side == 'left' else 1
        self._control_q[idx].put(('set_fourcc', str(fourcc)))

    def set_buffer_size(self, side: str, size: int):
        idx = 0 if side == 'left' else 1
        self._control_q[idx].put(('set_buffer_size', int(size)))






    def get_camera_capabilities(self, camera_index):
        """Получение возможностей камеры."""
        if os.name == 'nt':
            return self.__get_windows_camera_capabilities(camera_index)
        else:
            return self.__get_linux_camera_capabilities(camera_index)

    def __get_windows_camera_capabilities(self, camera_index):
        """Получение возможностей камеры в Windows."""
        try:
            cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
            if not cap.isOpened():
                return None

            capabilities = {'MJPG': {}}
            resolutions = [(800, 600), (1280, 720), (1600, 900), (1920, 1080)]

            for width, height in resolutions:
                try:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

                    if actual_width == width and actual_height == height:
                        capabilities['MJPG'].update({f"{width}x{height}": [5, 10, 15, 25, 30]})
                except Exception as e:
                    print(f"⚠️  Ошибка при проверке разрешения {width}x{height}: {e}")
                    continue

            cap.release()
            print(f'*** возможности камеры windows *** {capabilities}')
            return capabilities

        except Exception as e:
            print(f"❌ Ошибка при получении возможностей Windows камеры {camera_index}: {e}")
            return None

    def __get_linux_camera_capabilities(self, camera_index):
        """Получение возможностей камеры в Linux."""
        try:
            device_path = f"/dev/video{camera_index}"
            result = subprocess.run(['v4l2-ctl', '-d', device_path, '--list-formats-ext'], 
                                   capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                lines = result.stdout.split('\n')
                current_format = None
                resolution = None
                fps_lst = []
                
                for line in lines:
                    line = line.strip()
                    if 'YUYV' in line:
                        current_format = 'YUYV'
                        self.capabilities.update({current_format: {}})
                    elif 'MJPG' in line:
                        current_format = 'MJPG'
                        self.capabilities.update({current_format: {}})
                    elif line.startswith('Size:') and current_format:
                        size_part = line.split('Size:')[1].strip()
                        size_part = size_part.split('Discrete')[1].strip()
                        if 'x' in size_part:
                            resolution = size_part.split()[0]
                            fps_lst = []
                    elif line.startswith('Interval:') and current_format and resolution:
                        fps_part = line.split('Interval:')[1].strip()
                        fps_part = fps_part.split('Discrete')[1].strip()
                        fps_part = fps_part.split('(')[1].strip()
                        fps_part = fps_part.split('fps')[0].strip()
                        try:
                            fps = float(fps_part)
                            fps_lst.append(fps)
                            fps_lst.sort()
                            self.capabilities[current_format].update({resolution: fps_lst})
                        except ValueError:
                            pass

            print(f"✅ Linux: получены возможности камеры {camera_index}")
            return self.capabilities

        except Exception as e:
            print(f"❌ Ошибка при получении возможностей Linux камеры {camera_index}: {e}")
            return self.__get_linux_camera_capabilities_fallback(camera_index)

    def __get_linux_camera_capabilities_fallback(self, camera_index):
        """Fallback метод для Linux."""
        try:
            cap = cv2.VideoCapture(camera_index)
            if not cap.isOpened():
                return None

            self.capabilities = {'MJPG': {}, 'YUY2': {}}
            resolutions = [(640, 480), (800, 600), (1280, 720), (1600, 900), (1920, 1080)]

            for width, height in resolutions:
                try:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

                    if actual_width == width and actual_height == height:
                        self.capabilities['MJPG'].update({f"{width}x{height}": [1, 5, 10, 15, 25, 30, 50, 60]})
                except Exception as e:
                    print(f"⚠️  Ошибка при проверке разрешения {width}x{height}: {e}")
                    continue

            cap.release()
            return self.capabilities

        except Exception as e:
            print(f"❌ Ошибка в fallback методе Linux: {e}")
            return None



    # ==================================================================================================================
    # ИЗМЕНЕНИЕ ПАРАМЕТРОВ КАМЕРЫ
    # ==================================================================================================================

    def set_brightness(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c brightness={}'.format(cam_num, int(value)))

    def set_contrast(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c contrast={}'.format(cam_num, int(value)))

    def set_saturation(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c saturation={}'.format(cam_num, int(value)))

    def set_hue(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c hue={}'.format(cam_num, int(value)))

    def set_gamma(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c gamma={}'.format(cam_num, int(value)))

    def set_gain(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c gain={}'.format(cam_num, int(value)))

    def set_wbt_auto(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c white_balance_temperature_auto={}'.format(cam_num, int(value)))

    def set_wbt(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c white_balance_temperature={}'.format(cam_num, int(value)))

    def set_sharpness(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c sharpness={}'.format(cam_num, int(value)))

    def set_exposure_auto(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c exposure_auto={}'.format(cam_num, int(value)))

    def set_exposure_absolute(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c exposure_absolute={}'.format(cam_num, int(value)))

    def set_backlight_compensation(self, cam_index, value):
        for cam_num in [self.params_left.get('number', 0), self.params_right.get('number', 2)]:
            os.system('v4l2-ctl -d /dev/video{} -c backlight_compensation={}'.format(cam_num, int(value)))



    # ==================================================================================================================
    # УПРАВЛЕНИЕ ФОКУСОМ КАМЕРЫ
    # ==================================================================================================================

    def schedule_focus_update(self, index, value):
        """Планирует обновление автофокуса с задержкой для обеих камер."""
        if self.focus_timer:
            self.focus_timer.cancel()
        self.focus_timer = threading.Timer(self.focus_delay, self.update_camera_focus, args=(index, value))
        self.focus_timer.daemon = True
        self.focus_timer.start()

    def update_camera_focus(self, index, value):
        """Обновляет автофокус обеих камер."""
        with self.focus_lock:
            if self.last_focus_value != value:
                self.set_camera_focus(index, value)
                self.last_focus_value = value

    def set_camera_focus(self, index, focus_value):
        """Безопасно устанавливает автофокус обеих камер."""
        def set_focus_thread():
            try:
                if index == 0:
                    self.focus_right = focus_value
                else:
                    self.focus_left = focus_value
                os.system(f'v4l2-ctl -d /dev/video{index} -c focus_absolute={focus_value}')
                print(f"Автофокус установлен для камер: {index}: {focus_value}")
            except Exception as e:
                print(f"Ошибка установки автофокуса: {e}")

        thread = threading.Thread(target=set_focus_thread, daemon=True)
        thread.start()

