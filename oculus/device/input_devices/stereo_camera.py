"""
Класс для работы со стереокамерой (один источник видеопотока для обоих глаз) с захватом в отдельном процессе.
"""
import os
import subprocess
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
from datetime import datetime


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
            print(f"[StereoCamera] UI process affinity set to CPUs: {cur}")
        except Exception:
            pass
    except Exception:
        pass

def _open_capture(device_index: int, width: int, height: int, fps: float, fmt: str):
    # Windows предпочитает DSHOW, Linux — V4L2/ANY
    backend = cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_V4L2
    try:
        cap = cv2.VideoCapture(device_index, backend)
    except Exception:
        cap = cv2.VideoCapture(device_index)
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
    except Exception as e:
        import sys
        sys.stderr.write(f'_open_capture: set property error: {e}\n')
        sys.stderr.flush()
    return cap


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
    if desired_fourcc:
        try:
            print(f'[Worker{worker_index}] setting FOURCC to {desired_fourcc}')
            cap.set(cv2.CAP_PROP_FOURCC, float(cv2.VideoWriter_fourcc(*desired_fourcc)))
            cap.set(cv2.CAP_PROP_FPS, float(fps))
        except Exception as e:
            print(f'[Worker{worker_index}] failed to set FOURCC: {e}')
            pass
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
        print(f'[Worker{worker_index}] camera opened successfully')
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


class StereoCamera(CameraBase):
    """
    Класс для работы со стереокамерой.
    Использует один источник видеопотока, из которого извлекаются левый и правый кадры
    путем разделения кадра пополам по ширине.
    Работает через multiprocessing с одним процессом-воркером.
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return StereoCamera.instance

    def __init__(self, config):
        """
        Инициализация стереокамеры.

        Args:
            config: Конфигурационный словарь с параметрами камеры
                   config['params']['stereo']
        """
        super().__init__(config)
        self.camera_type = 'stereo'
        self._status = 'configuring'
        self._flag_configuring = True
        # Параметры для стереокамеры: читаем из stereo, иначе fallback на default
        try:
            p = config.get('params', {})
            print(f'[StereoCamera] config has params keys: {list(p.keys())}')
        except Exception:
            p = {}
            print('[StereoCamera] config does not have params key')
        self.params_stereo = p.get('stereo', p.get('default', {}))
        
        # Основные параметры для совместимости с базовым классом
        self.params = self.params_stereo.copy()

        self.__fon = self.__get_fon()

        # multiprocessing context and shared resources
        self._ctx = get_context('spawn')
        # Для стереокамеры полный кадр имеет ширину = 2 * ширина одного глаза
        self._width = int(self.params_stereo.get('width', 800))
        self._height = int(self.params_stereo.get('height', 600))
        self._fps = float(self.params_stereo.get('fps', 30.0))
        self._dtype = np.dtype('uint8')
        self._channels = 3
        # Полный кадр стереокамеры (ширина = 2 * ширина одного глаза)
        self._frame_shape = (self._height, self._width * 2, self._channels)

        # state для одного процесса
        self._shm = None
        self._frame_np = None
        self._frame_counter = None
        self._last_ts = None
        self._lock_flag = None
        self._configuring_flag = None  # ShareableList для флага configuring из воркера
        self._control_q = self._ctx.Queue()
        self._status_q = self._ctx.Queue()
        self._proc = None
        self._cap_info = {}
        self._cpu_affinity = self.params_stereo.get('cpu', None)
        self._initial_fourcc = (self.params_stereo.get('format') or None)
        self._initial_buffer = self.params_stereo.get('buffer', None)

        # start worker
        print('[StereoCamera] init with params:', self.params_stereo)
        self.__spawn_worker()
        print('[StereoCamera] worker spawned')
        # perf
        self._perf_prev = 0
        self._perf_time = time.time()
        self._perf_window = 1.0
        self._last_fps = 0.0
        self._last_mbps = 0.0
        
        # Переменные для безопасного изменения автофокуса
        self.focus_timer = None
        self.focus_lock = threading.Lock()
        self.last_focus_value = None
        self.focus_delay = 0.05

        # Служебные счётчики старта воркера и тайм-аут переконфигурации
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

    #@time_counter
    def get_status(self):
        """Текущий статус модуля камер: configuring | error | ready."""
        try:
            # Обновляем очередь статусов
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
                    if self._proc is not None and self._proc.is_alive():
                        any_alive = True
                    # Требуем реальности потока: fps>0 и mbps>0
                    lf = float(self._last_fps) if hasattr(self, '_last_fps') else 0.0
                    lm = float(self._last_mbps) if hasattr(self, '_last_mbps') else 0.0
                    if lf > 0.05 and lm > 0.05:
                        any_frames = True
                except Exception:
                    pass
                if any_alive and any_frames:
                    __flag_frames = True
            except Exception:
                pass

            # Читаем флаг configuring из ShareableList (если доступен)
            try:
                if self._configuring_flag is not None:
                    self._flag_configuring = bool(int(self._configuring_flag[0]))
                else:
                    self._flag_configuring = True  # По умолчанию считаем что конфигурируется
            except Exception:
                self._flag_configuring = True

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

    def __get_fon(self):
        """Получение фоновой картинки."""
        h = int(self.params_stereo.get('height', 600))
        w = int(self.params_stereo.get('width', 1600) * 2)  # полная ширина стереокадра
        fon = np.zeros((h, w, 3), np.uint8)
        fon[:, :] = (10, 10, 10)
        try:
            cv2.putText(fon, '⛭', (20, int(h // 2)), cv2.FONT_HERSHEY_SIMPLEX, 2, (136, 136, 136), 2, 2)
        except Exception:
            pass
        return fon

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

    def __check_cam_exist(self, index):
        """Проверка существования камеры."""
        return True if index in StereoCamera.get_cams_indexes() else False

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
            if kind == 'cap_info' and isinstance(widx, int) and widx == 0:
                try:
                    self._cap_info = dict(payload or {})
                except Exception:
                    pass
        return msgs

    def _cleanup_resources(self):
        """Принудительная очистка всех multiprocessing ресурсов."""
        #print('[StereoCamera] _cleanup_resources: starting cleanup')
        
        # останавливаем процесс
        if self._proc is not None and self._proc.is_alive():
            try:
                self._control_q.put(('stop',))
                self._proc.join(timeout=1.0)
                if self._proc.is_alive():
                    self._proc.terminate()
                    self._proc.join(timeout=0.5)
            except Exception as e:
                print(f'[StereoCamera] error stopping worker: {e}')
        
        # очищаем очередь
        try:
            while not self._control_q.empty():
                self._control_q.get_nowait()
        except:
            pass
        try:
            while not self._status_q.empty():
                self._status_q.get_nowait()
        except:
            pass
        
        # освобождаем shared memory и shareable lists
        try:
            if self._shm is not None:
                self._shm.close()
                self._shm.unlink()
                self._shm = None
            if self._frame_counter is not None:
                self._frame_counter.shm.close()
                self._frame_counter.shm.unlink()
                self._frame_counter = None
            if self._last_ts is not None:
                self._last_ts.shm.close()
                self._last_ts.shm.unlink()
                self._last_ts = None
            if self._lock_flag is not None:
                self._lock_flag.shm.close()
                self._lock_flag.shm.unlink()
                self._lock_flag = None
            if self._configuring_flag is not None:
                self._configuring_flag.shm.close()
                self._configuring_flag.shm.unlink()
                self._configuring_flag = None
        except Exception as e:
            print(f'[StereoCamera] error cleaning resources: {e}')
        
        # сбрасываем ссылки
        self._frame_np = None
        self._proc = None
        
        #print('[StereoCamera] _cleanup_resources: cleanup completed')

    def __spawn_worker(self):
        self._status = 'configuring'

        self._width = int(self.params_stereo.get('width', self._width))
        self._height = int(self.params_stereo.get('height', self._height))
        self._fps = float(self.params_stereo.get('fps', self._fps))
        # Полный кадр стереокамеры
        self._frame_shape = (self._height, self._width * 2, self._channels)
        # обновляем фон под новые размеры
        try:
            self.__fon = np.zeros(self._frame_shape, np.uint8)
        except Exception:
            pass
        
        # принудительная очистка всех ресурсов
        self._cleanup_resources()

        # Создаем shared memory для одного кадра (с защитой)
        try:
            nbytes = int(self._width * 2 * self._height * self._channels * self._dtype.itemsize)
            shm = SharedMemory(create=True, size=nbytes)
            self._shm = shm
            arr = np.ndarray(self._frame_shape, dtype=self._dtype, buffer=shm.buf)
            arr[:] = 0
            self._frame_np = arr
        except Exception as e:
            print(f'[StereoCamera] SharedMemory create failed: {e}')
            try:
                if self._shm is not None:
                    self._shm.close()
                    self._shm.unlink()
            except Exception:
                pass
            self._shm = None
            self._frame_np = None
        try:
            if self._frame_np is not None:
                counter = ShareableList([0])
                last_ts = ShareableList([0.0])
                lock_flag = ShareableList([0])
                configuring_flag = ShareableList([1])  # 1 = True (в процессе конфигурации)
            else:
                counter = None
                last_ts = None
                lock_flag = None
                configuring_flag = None
            self._frame_counter = counter
            self._last_ts = last_ts
            self._lock_flag = lock_flag
            self._configuring_flag = configuring_flag
        except Exception as e:
            print(f'[StereoCamera] ShareableList create failed: {e}')
            self._frame_counter = None
            self._last_ts = None
            self._lock_flag = None
            self._configuring_flag = None

        # получаем доступные камеры и определяем индекс
        available_cams = StereoCamera.get_cams_indexes()
        stereo_idx = int(self.params_stereo.get('index', 0))
        
        # если указанный индекс недоступен, используем доступный
        if stereo_idx not in available_cams and available_cams:
            stereo_idx = available_cams[0]
        
        print(f'[StereoCamera] Камера: index={stereo_idx}, доступно={available_cams}')
        
        # Принудительно выносим UI на другие ядра, если указан cpu у воркера
        try:
            worker_cpus = []
            if self._cpu_affinity is not None:
                worker_cpus.append(self._cpu_affinity)
            _set_process_affinity_excluding(worker_cpus)
            if worker_cpus:
                print(f"[StereoCamera] Planned worker CPU: {worker_cpus}")
        except Exception:
            pass

        # запускаем воркер
        started_procs = 0

        if stereo_idx is None:
            print(f'[StereoCamera] пропускаем воркер (камера недоступна)')
            self._proc = None
        else:
            # если ресурсы shared memory не создались — не запускаем воркер
            if self._frame_np is None or self._shm is None:
                print(f'[StereoCamera] пропускаем воркер (SharedMemory недоступна)')
                self._proc = None
                return
            p = self._ctx.Process(
                target=_capture_worker,
                kwargs=dict(
                    worker_index=0,
                    device_index=stereo_idx,
                    width=self._width * 2,  # полная ширина стереокадра
                    height=self._height,
                    fps=self._fps,
                    shm_name=self._shm.name,
                    frame_shape=self._frame_shape,
                    dtype_str=self._dtype.str,
                    counter_name=self._frame_counter.shm.name,
                    ts_name=self._last_ts.shm.name,
                    lock_name=self._lock_flag.shm.name,
                    configuring_flag_name=self._configuring_flag.shm.name,
                    control_q=self._control_q,
                    status_q=self._status_q,
                    affinity_cpu=self._cpu_affinity,
                    desired_fourcc=(self._initial_fourcc.upper() if isinstance(self._initial_fourcc, str) else None),
                    desired_buffer_size=self._initial_buffer,
                ),
                daemon=True,
                name=f'StereoCamWorker-0',
            )
            p.start()
            self._proc = p
            started_procs += 1

        # ожидание старта переносим в _drain_status: фиксируем ожидание и таймер
        self._expected_workers = started_procs
        self._workers_started = 0
        self._reconfig_started_at = time.time()

    def create_cap(self, config):
        """Создание/пересоздание процесса захвата для стереокамеры."""
        self._status = 'configuring'
        # Обновляем параметры
        if 'stereo' in config:
            self.params_stereo.update(config['stereo'])
        self.params.update(config.get('stereo', config))
        # Применяем новые настройки
        self._initial_fourcc = (self.params_stereo.get('format') or None)
        self._initial_buffer = self.params_stereo.get('buffer', None)
        self.__spawn_worker()

    def configure(self, params):
        """Конфигурирование параметров камеры (перезапуск процесса при смене режима)."""
        mode_changed = False
        mode_changed = (
            (self.params_stereo.get('format') != params.get('format', self.params_stereo.get('format'))) or
            (self.params_stereo.get('fps') != params.get('fps', self.params_stereo.get('fps'))) or
            (self.params_stereo.get('width') != params.get('width', self.params_stereo.get('width'))) or
            (self.params_stereo.get('height') != params.get('height', self.params_stereo.get('height')))
        )
        print(f'*** [mode_cganged = {mode_changed}] ')
        self.__apply_params(params)
        if mode_changed:
            self.status = 'release'
            self.params_stereo.update(params)
            self.__spawn_worker()





    def read_frame(self):
        """Чтение полного кадра стереокамеры."""
        # Обновляем статусы воркера
        try:
            self._drain_status()
        except Exception:
            pass
        
        frame = self.read_frames_full()
        if frame is None:
            return self.__fon
        return frame

    def read_frames_full(self):
        """Чтение текущего полного кадра из общей памяти с максимальной защитой от segfault."""
        # Дрениуем статусы, чтобы обновлять cap_info
        try:
            self._drain_status()
        except Exception:
            pass
        # Не блокируемся; если нет кадра — вернём фон
        proc_alive = False
        try:
            proc_alive = bool(self._proc and self._proc.is_alive())
        except Exception:
            proc_alive = False
        
        # Безопасная проверка наличия shared memory
        if not _safe_check_shared_memory(self._shm):
            return self.__fon
        
        if self._frame_np is None:
            return self.__fon
        
        # Безопасная проверка lock flag
        lock_valid = False
        lock_value = 0
        try:
            if _safe_check_shareable_list(self._lock_flag):
                lock_valid = True
                lock_value = int(self._lock_flag[0])
        except Exception:
            lock_valid = False
        
        # Ожидание освобождения блокировки (только если lock валидный)
        if lock_valid:
            t0 = time.time()
            while lock_value == 1 and (time.time() - t0) < 0.005:
                try:
                    if _safe_check_shareable_list(self._lock_flag):
                        lock_value = int(self._lock_flag[0])
                    else:
                        break
                    time.sleep(0.0005)
                except Exception:
                    break
        
        # Безопасное копирование кадра
        try:
            expected_shape = self._frame_shape
            frame_copy = _safe_copy_frame(self._frame_np, expected_shape)
            
            # проверяем что кадр валидный
            if frame_copy is not None and frame_copy.shape[0] > 0 and frame_copy.shape[1] > 0:
                # проверяем не все ли нули
                try:
                    nonzero = (frame_copy != 0).sum()
                    total = frame_copy.size
                    if nonzero > total * 0.01:  # хотя бы 1% ненулевых
                        try:
                            self._log_perf()
                        except Exception:
                            pass
                        return frame_copy
                    else:
                        if proc_alive:
                            self._last_error_time = time.time()
                        return self.__fon
                except Exception:
                    # Ошибка при проверке - возвращаем фон
                    if proc_alive:
                        self._last_error_time = time.time()
                    return self.__fon
            else:
                if proc_alive:
                    self._last_error_time = time.time()
                return self.__fon
        except (AttributeError, ValueError, OSError, RuntimeError, MemoryError) as e:
            print(f'[StereoCamera] copy frame failed: {e}')
            if proc_alive:
                self._last_error_time = time.time()
            return self.__fon
        except Exception as e:
            # Ловим все остальные исключения, включая segfault-подобные
            print(f'[StereoCamera] unexpected error reading frame: {e}')
            if proc_alive:
                self._last_error_time = time.time()
            return self.__fon

    def read_frames(self):
        """
        Чтение кадров для левого и правого глаза из стереокамеры.
        Разделяет полный кадр пополам по ширине.

        Returns:
            tuple: (left_frame, right_frame) - кортеж из левого и правого кадров
        """
        frame = self.read_frames_full()
        
        if frame is None or frame is self.__fon:
            # Возвращаем фон для обеих половин
            h, w = self.__fon.shape[:2]
            mid = w // 2
            left_fon = self.__fon[:, :mid]
            right_fon = self.__fon[:, mid:]
            return left_fon, right_fon
        
        # Разделяем кадр пополам по ширине
        height, width = frame.shape[:2]
        mid = width // 2
        
        # Левый глаз - левая половина
        left_frame = frame[:, :mid]
        # Правый глаз - правая половина
        right_frame = frame[:, mid:]
        
        return left_frame, right_frame




    def _drain_status(self, max_items: int = 64):
        for _ in range(max_items):
            try:
                widx, kind, payload = self._status_q.get_nowait()
            except queue.Empty:
                break
            if kind == 'cap_info' and widx == 0:
                try:
                    self._cap_info = dict(payload or {})
                    #print(f"[StereoCamera] cap_info:", self._cap_info)
                except Exception:
                    pass
            elif kind in ('error', 'exception', 'read_fail'):
                print(f"[StereoCamera] worker{widx} {kind}: {payload}")
                try:
                    self._last_error_time = time.time()
                except Exception:
                    pass
            else:
                # debug other statuses
                print(f"[StereoCamera] status {widx}::{kind} -> {payload}")

            # учёт запуска воркера
            if kind == 'started':
                try:
                    self._workers_started += 1
                except Exception:
                    self._workers_started = 1
            
        # Обновляем статус, когда ожидаемый воркер запущен
        # Флаг configuring читается из ShareableList в get_status()
        try:
            # если воркер стартовал
            if self._expected_workers > 0 and self._workers_started >= self._expected_workers:
                # Статус будет обновлен в get_status() на основе configuring_flag
                pass
        except Exception:
            pass


    def _log_perf(self):
        now = time.time()
        dt = now - self._perf_time
        if dt < self._perf_window:
            return
        cur = int(self._frame_counter[0]) if self._frame_counter is not None else 0
        diff = max(0, cur - self._perf_prev)
        fps = diff / dt if dt > 0 else 0.0
        info = self._cap_info
        w = int(info.get('width', self._width * 2))
        h = int(info.get('height', self._height))
        ch = self._channels
        bpp = self._dtype.itemsize
        mbps = (fps * w * h * ch * bpp) / (1024 * 1024)
        backend = info.get('backend')
        fourcc = info.get('fourcc')
        bufsize = info.get('buffer_size')
        req_fps = info.get('requested_fps')
        self._perf_prev = cur
        # сохраняем последние метрики для использования в get_status
        try:
            self._last_fps = float(fps)
            self._last_mbps = float(mbps)
        except Exception:
            pass
        self._perf_time = now

    def __apply_params(self, params):
        print(f'*** то, что пришло в __apply_params: {params}')
        print(f'*** то, что есть в __apply_params: {self.params_stereo}')
        """Применение параметров камеры через v4l2-ctl."""
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        
        if (self.params_stereo['brightness'] != params.get('brightness', self.params_stereo['brightness'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c brightness={params.get('brightness', 0)}")
        if (self.params_stereo['contrast'] != params.get('contrast', self.params_stereo['contrast'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c contrast={params.get('contrast', 0)}")
        if (self.params_stereo['saturation'] != params.get('saturation', self.params_stereo['saturation'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c saturation={params.get('saturation', 0)}")
        if (self.params_stereo['hue'] != params.get('hue', self.params_stereo['hue'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c hue={params.get('hue', 0)}")
        if (self.params_stereo['gamma'] != params.get('gamma', self.params_stereo['gamma'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c gamma={params.get('gamma', 100)}")
        if (self.params_stereo['gain'] != params.get('gain', self.params_stereo['gain'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c gain={params.get('gain', 0)}")
        if (self.params_stereo['white_balance_temperature_auto'] != params.get('white_balance_temperature_auto', self.params_stereo['white_balance_temperature_auto'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c white_balance_temperature_auto={params.get('white_balance_temperature_auto', 0)}")
        if (self.params_stereo['white_balance_temperature'] != params.get('white_balance_temperature', self.params_stereo['white_balance_temperature'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c white_balance_temperature={params.get('white_balance_temperature', 4600)}")
        if (self.params_stereo['sharpness'] != params.get('sharpness', self.params_stereo['sharpness'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c sharpness={params.get('sharpness', 0)}")
        if (self.params_stereo['exposure_auto'] != params.get('exposure_auto', self.params_stereo['exposure_auto'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c exposure_auto={params.get('exposure_auto', 0)}")
        if (self.params_stereo['exposure_absolute'] != params.get('exposure_absolute', self.params_stereo['exposure_absolute'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c exposure_absolute={params.get('exposure_absolute', 100)}")
        if (self.params_stereo['backlight_compensation'] != params.get('backlight_compensation', self.params_stereo['backlight_compensation'])):
            os.system(f"v4l2-ctl -d /dev/video{camera_number} -c backlight_compensation={params.get('backlight_compensation', 0)}")

    def get_accurate_fps(self):
        """Получение точного FPS камеры."""
        return self._compute_fps()

    def get_camera_info(self):
        """Получение информации о камере."""
        info = self.params.copy()
        info['stereo'] = self.params_stereo.copy()
        info['stereo']['cap_info'] = self._cap_info
        # добавляем статистику производительности
        info['performance'] = {
            'fps': self._compute_fps(),
            'frames_total': int(self._frame_counter[0]) if self._frame_counter is not None else 0,
            'last_ts': float(self._last_ts[0]) if self._last_ts is not None else 0.0,
            'is_alive': bool(self._proc and self._proc.is_alive()) if self._proc is not None else False,
        }
        return info

    def _compute_fps(self):
        """Вычисляет текущий FPS (приблизительно)."""
        try:
            now = time.time()
            diff = now - self._perf_time
            if diff < 0.1 or self._perf_prev == 0:
                return 0.0
            cur = int(self._frame_counter[0]) if self._frame_counter is not None else 0
            fps = (cur - self._perf_prev) / diff
            return max(0.0, fps)
        except Exception:
            return 0.0

    def get_cameras(self):
        return [self.params['index'],]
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
                _flag = cap.isOpened()
                if _flag:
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

    def cap_release(self):
        """Остановка процесса захвата и освобождение общей памяти."""
        try:
            # stop worker
            if self._control_q is not None:
                try:
                    self._control_q.put(('stop',))
                except Exception:
                    pass
            if self._proc is not None:
                try:
                    self._proc.join(timeout=1.5)
                except Exception:
                    pass
                try:
                    if self._proc.is_alive():
                        self._proc.terminate()
                except Exception:
                    pass
            # release shareables
            for lst in [x for x in [self._frame_counter, self._last_ts, self._lock_flag, self._configuring_flag] if x is not None]:
                try:
                    lst.shm.close()
                    lst.shm.unlink()
                except Exception:
                    pass
            if self._shm is not None:
                try:
                    self._shm.close()
                    self._shm.unlink()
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

    # Управление в рантайме
    def set_property(self, prop_id: float, value: float):
        self._control_q.put(('set_property', prop_id, value))

    def set_fourcc(self, fourcc: str):
        self._control_q.put(('set_fourcc', str(fourcc)))

    def set_buffer_size(self, size: int):
        self._control_q.put(('set_buffer_size', int(size)))

    def get_camera_capabilities(self, camera_index):
        """Получение возможностей камеры."""
        if os.name == 'nt':
            return self.params['capabilities']
            #return self.__get_windows_camera_capabilities(camera_index)
        else:
            return self.__get_linux_camera_capabilities(camera_index)

    def __get_windows_camera_capabilities(self, camera_index):
        """Получение возможностей камеры в Windows."""
        try:
            cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
            if not cap.isOpened():
                return None

            capabilities = {'MJPG': {}}
            resolutions = [(1600, 600), (2560, 720), (3840, 1080)]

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
            resolutions = [(640, 240), (1280, 480), (1600, 600), (2048, 768), (2560, 720),
                          (2560, 960), (3200, 900), (3840, 1080)]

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

    # Методы для работы с параметрами камеры
    def set_brightness(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c brightness={}'.format(camera_number, int(value)))

    def set_contrast(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c contrast={}'.format(camera_number, int(value)))

    def set_saturation(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c saturation={}'.format(camera_number, int(value)))

    def set_hue(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c hue={}'.format(camera_number, int(value)))

    def set_gamma(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c gamma={}'.format(camera_number, int(value)))

    def set_gain(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c gain={}'.format(camera_number, int(value)))

    def set_wbt_auto(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c white_balance_temperature_auto={}'.format(camera_number, int(value)))

    def set_wbt(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c white_balance_temperature={}'.format(camera_number, int(value)))

    def set_sharpness(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c sharpness={}'.format(camera_number, int(value)))

    def set_exposure_auto(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c exposure_auto={}'.format(camera_number, int(value)))

    def set_exposure_absolute(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c exposure_absolute={}'.format(camera_number, int(value)))

    def set_backlight_compensation(self, cam_index, value):
        camera_number = self.params_stereo.get('number', self.params_stereo.get('index', 0))
        os.system('v4l2-ctl -d /dev/video{} -c backlight_compensation={}'.format(camera_number, int(value)))




    def schedule_focus_update(self, index, value):
        """Планирует обновление автофокуса с задержкой."""
        if self.focus_timer:
            self.focus_timer.cancel()
        self.focus_timer = threading.Timer(self.focus_delay, self.update_camera_focus, args=(index, value))
        self.focus_timer.daemon = True
        self.focus_timer.start()

    def update_camera_focus(self, index, value):
        """Обновляет автофокус камеры."""
        with self.focus_lock:
            if self.last_focus_value != value:
                self.set_camera_focus(index, value)
                self.last_focus_value = value

    def set_camera_focus(self, index, focus_value):
        """Безопасно устанавливает автофокус камеры."""
        def set_focus_thread():
            try:
                os.system(f'v4l2-ctl -d /dev/video{index} -c focus_absolute={focus_value}')
                print(f"Автофокус установлен для камеры: {index}: {focus_value}")
            except Exception as e:
                print(f"Ошибка установки автофокуса: {e}")

        thread = threading.Thread(target=set_focus_thread, daemon=True)
        thread.start()
