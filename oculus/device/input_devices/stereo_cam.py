import os
import subprocess
import cv2
import numpy as np
import json
import time
import threading
from threading import RLock, Event


class StereoCam:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return StereoCam.instance

    # инициализация
    def __init__(self, config):
        self.v4l2_devices = {}
        self.status = None
        self.params = config["params"]["default"]
        self.capabilities = config.get("capabilities", {})
        self.__reconfig_in_progress = Event()
        self.__cap = self.__get_cap() # Источник видеопотока
        self.configure(self.params)
        self.__fon = self.__get_fon()
        # Переменные для безопасного изменения автофокуса
        self.focus_timer = None
        self.focus_lock = threading.Lock()
        self.last_focus_value = None

        self.focus_delay = 0.05  # Задержка в секундах между изменениями автофокуса

    # представление объекта StereoCam
    def __repr__(self):
        return f'StereoCam(params={self.params}, status={self.status})'

    # получение красной фоновой картинки
    def __get_fon(self):
        _fon = np.zeros((self.params['height'], self.params['width'], 3), np.uint8)
        _fon[:, :] = (10, 10, 10) # 10.10.10
        cv2.putText(_fon, '⛭ configuring...', (100, int(self.params['height'] // 2)), cv2.FONT_HERSHEY_SIMPLEX, 10, (136, 136, 136), 1, 2)
        return _fon

    # получение списка индексов камер
    @staticmethod
    def get_cams_indexes():
        indexes = []
        if not os.name == 'nt':
            devs = os.listdir('/dev')
            indexes = [int(dev[-1]) for dev in devs if dev.startswith('video')]
            indexes = sorted(indexes)
        else:
            indexes = [0,]
        return indexes

    # проверка существования камеры в системе
    def __check_cam_exist(self, index):
        return True if index in StereoCam.get_cams_indexes() else False

    #
    def __open_capture(self, index: int, width: int, height: int, fps: int, fmt: str):
        """Открывает камеру с учетом ОС, настраивает формат/разрешение/FPS и выполняет прогрев."""
        backend = cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY
        cap = cv2.VideoCapture(index, backend)
        if not cap.isOpened():
            self.status = 'busy'
            print(f"[ERROR]: Нет доступа к камере с индексом {index}")
            return None

        # Формат (FOURCC)
        fmt_up = (fmt or 'None').upper()
        if fmt_up == 'MJPG':
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))
        elif fmt_up in ['YUY2', 'YUYV']:
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('Y','U','Y','2'))

        # Параметры режима
        cap.set(cv2.CAP_PROP_FPS, fps)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        # Прогрев
        for _ in range(5):
            cap.read()

        # Лог фактического согласованного разрешения
        actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        print(f"StereoCam: фактическое разрешение: {actual_w}x{actual_h}")

        self.status = 'ready'
        return cap

    #
    def create_cap(self, config):
        self.__reconfig_in_progress.set()
        self.cap_release()
        self.params.update(config)
        self.__cap = self.__get_cap()
        self.__reconfig_in_progress.clear()

    # конфигурирование
    def configure(self, params):
        mode_changed = ((self.params['format'] != params.get('format', self.params['format'])) or
                        (self.params['fps'] != params.get('fps', self.params['fps'])) or
                        (self.params['width'] != params.get('width', self.params['width'])) or
                        (self.params['height'] != params.get('height', self.params['height'])))

        if mode_changed:
            self.__reconfig_in_progress.set()
            self.status = 'release'
            self.params.update(params)
            # Вынесем переоткрытие вне внутренней секции блокировки, чтобы не держать её долго
            self.__change_params()
            self.__reconfig_in_progress.clear()
        self.__apply_params(params)

    # получение точного FPS камеры
    def get_accurate_fps(self):
        """Получение точного FPS камеры"""

        # Читаем несколько кадров для определения реального FPS
        start_time = time.time()
        frame_count = 0

        # Читаем 30 кадров для точного измерения
        for _ in range(60):
            cap = self.__cap
            if cap is None:
                break
            ret, _ = cap.read()
            if ret:
                frame_count += 1

        end_time = time.time()

        if frame_count > 0 and (end_time - start_time) > 0:
            actual_fps = frame_count / (end_time - start_time)
            return actual_fps

        # Если не удалось измерить, возвращаем заявленный FPS
        cap = self.__cap
        if cap is None:
            return 0.0
        return cap.get(cv2.CAP_PROP_FPS)

    #
    def get_camera_info(self):
        return self.params

    # получение текущего кадра
    def get_current_frame(self):
        """Получение текущего кадра с камеры"""
        return self.read_frame()

    # установка параметров камеры
    def __apply_params(self, params):
        if (self.params['brightness'] != params['brightness']): # яркость
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c brightness={params['brightness']}")
        if (self.params['contrast'] != params['contrast']): # контраст
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c contrast={params['contrast']}")
        if (self.params['saturation'] != params['saturation']): # насыщенность
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c saturation={params['saturation']}")
        if (self.params['hue'] != params['hue']): # оттенок
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c hue={params['hue']}")
        if (self.params['gamma'] != params['gamma']): # гамма коррекция
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c gamma={params['gamma']}")
        if (self.params['gain'] != params['gain']): # чувствительность
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c gain={params['gain']}")
        if (self.params['white_balance_temperature_auto'] != params['white_balance_temperature_auto']): # авто цветовая температура
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c white_balance_temperature_auto={params['white_balance_temperature_auto']}")
        if (self.params['white_balance_temperature'] != params['white_balance_temperature']): # цветовая температура
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c white_balance_temperature={params['white_balance_temperature']}")
        if (self.params['sharpness'] != params['sharpness']): # четкость
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c sharpness={params['sharpness']}")
        if (self.params['exposure_auto'] != params['exposure_auto']): # авто экспозиция (выдержка)
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c exposure_auto={params['exposure_auto']}")
        if (self.params['exposure_absolute'] != params['exposure_absolute']): # значение экспозиции
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c exposure_absolute={params['exposure_absolute']}")
        if (self.params['backlight_compensation'] != params['backlight_compensation']): # компенсация засветки
            os.system(f"v4l2-ctl -d /dev/video{params['number']} -c backlight_compensation={params['backlight_compensation']}")

    # получение списка доступных камер
    def get_cameras(self):
        """Получение списка доступных камер с учетом ОС"""
        if os.name == 'nt':
            return self.__get_windows_cameras()
        else:
            return self.__get_linux_cameras()

    # получение списка камер в Windows (через CAP_DSHOW)
    def __get_windows_cameras(self):
        """Получение списка камер в Windows"""
        cameras = []
        # Проверяем только первые 5 индексов для избежания ошибок
        for i in range(5):
            try:
                cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
                if cap.isOpened():
                    # Проверяем, что камера действительно работает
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
            # Пробуем альтернативный метод
            cameras = self.__get_windows_cameras_fallback()

        return cameras

    # альтернативный метод поиска камер в Windows
    def __get_windows_cameras_fallback(self):
        """Альтернативный метод поиска камер в Windows"""
        cameras = []

        # Пробуем различные бэкенды
        backends = [
            cv2.CAP_ANY,  # Автоматический выбор
            cv2.CAP_DSHOW,  # DirectShow (Windows)
            cv2.CAP_MSMF,  # Media Foundation (Windows)
        ]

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

    # получение списка камер в Linux (через v4l2-ctl)
    def __get_linux_cameras(self):
        """Получение списка камер в Linux через v4l2-ctl"""
        cameras = []
        try:
            # Получаем список устройств
            result = subprocess.run(['v4l2-ctl', '--list-devices'], capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                lines = result.stdout.split('\n')
                current_device = None

                for line in lines:
                    # line = line.strip()
                    if line and not line.startswith('\t'):
                        # Это название устройства
                        current_device = line.rstrip(':')
                    elif line.startswith('\t/dev/video'):
                        # Это путь к устройству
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

    # альтернативный метод поиска камер в Linux (без v4l2-ctl)
    def __get_linux_cameras_fallback(self):
        """Альтернативный метод для Linux без v4l2-ctl"""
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



    # создание источника видеопотока
    def __get_cap(self):
        try:
            if not self.__check_cam_exist(self.params.get('index', 0)):
                print(f"[ERROR]: Камеры с индексом {self.params.get('index', 0)} не существует в системе")
                self.status = 'not_exist'
                return None
            return self.__open_capture(
                index=self.params.get('index', 0),
                width=self.params.get('width', 1600),
                height=self.params.get('height', 600),
                fps=self.params.get('fps', 30.0),
                fmt=self.params.get('format', 'None')
            )
        except Exception as err:
            print('[ERROR]: Ошибка создания источника видеопотока: ' + str(err))
            return None

    def __change_params(self):
        try:
            print('***начинаем изменение параметров')
            # Переоткрываем устройство с новыми параметрами
            if self.__cap is not None:
                try:
                    self.__cap.release()
                except Exception:
                    pass
                self.__cap = None
            self.__cap = self.__get_cap()
            self.status = 'ready'
        except Exception as err:
            print('[ERROR]: Ошибка изменения параметров источника видеопотока: ' + str(err))
            return None

    # закрытие источника видеопотока
    def cap_release(self):
        try:
            if self.__cap is not None:
                self.__cap.release()
                self.__cap = None
            return True
        except Exception as err:
            print('[ERROR]: Ошибка закрытия источника видеопотока: ' + str(err))
            return False

    # Чтение кадра (сжатие)
    def read_frame(self):
        if self.__reconfig_in_progress.is_set() or self.status != 'ready':
            return self.__fon
        try:
            cap = self.__cap
            if cap is None:
                return self.__fon
            ret, frame = cap.read()
            if ret and frame is not None:
                return frame
            cap_opened = cap.isOpened() if cap is not None else False
            if not cap_opened:
                print(f"[ERROR]: Нет доступа к камере с индексом {self.params.get('number', self.params.get('index', 0))}")
                self.status = 'busy'
            return self.__fon
        except Exception:
            return self.__fon

    # индикатор переконфигурации
    def is_reconfiguring(self):
        return self.__reconfig_in_progress.is_set()



    # получение возможностей камеры с учетом ОС
    def get_camera_capabilities(self, camera_index):
        """Получение возможностей камеры с учетом ОС"""
        if os.name == 'nt':
            return self.__get_windows_camera_capabilities(camera_index)
        else:
            return self.__get_linux_camera_capabilities(camera_index)

    # получение возможностей камеры в Windows
    def __get_windows_camera_capabilities(self, camera_index):
        """Получение возможностей камеры в Windows"""
        try:
            cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
            if not cap.isOpened():
                return None

            capabilities = {
                'MJPG': {}
            }

            # Получаем поддерживаемые разрешения
            resolutions = [
                (1600, 600), (2560, 720), (3840, 1080), (3840, 3040)
            ]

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

    # получение возможностей камеры в Linux (через v4l2-ctl)
    def __get_linux_camera_capabilities(self, camera_index):
        """Получение возможностей камеры в Linux через v4l2-ctl"""
        try:
            device_path = f"/dev/video{camera_index}"

            # Получаем поддерживаемые форматы и разрешения
            result = subprocess.run(['v4l2-ctl', '-d', device_path, '--list-formats-ext'], capture_output=True, text=True, timeout=10)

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
                        # Это разрешение
                        size_part = line.split('Size:')[1].strip()
                        size_part = size_part.split('Discrete')[1].strip()
                        if 'x' in size_part:
                            resolution = size_part.split()[0]
                            fps_lst = []

                    elif line.startswith('Interval:') and current_format and resolution:
                        # Это FPS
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
            #print(json.dumps(self.capabilities, ensure_ascii=False, indent=4))
            return self.capabilities

        except Exception as e:
            print(f"❌ Ошибка при получении возможностей Linux камеры {camera_index}: {e}")
            return self.__get_linux_camera_capabilities_fallback(camera_index)

    # альтернативный метод получения возможностей камеры в Linux (без v4l2-ctl)
    def __get_linux_camera_capabilities_fallback(self, camera_index):
        """Fallback метод для Linux без v4l2-ctl"""
        try:
            cap = cv2.VideoCapture(camera_index)
            if not cap.isOpened():
                return None

            self.capabilities = {
                'MJPG': {},
                'YUY2': {}
            }

            # Базовые разрешения
            resolutions = [
                (640, 240), (1280, 480), (1600, 600), (2048, 768), (2560, 720),
                (2560, 960), (3200, 900), (3840, 1080)
            ]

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



    # яркость
    def set_brightness(self, value):
        brightness = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c brightness=' + str(brightness))

    # контраст
    def set_contrast(self, value):
        contrast = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c contrast=' + str(contrast))

    # насыщенность
    def set_saturation(self, value):
        saturation = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c saturation=' + str(saturation))

    # оттенок
    def set_hue(self, value):
        hue = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c hue=' + str(hue))

    # гамма коррекция
    def set_gamma(self, value):
        gamma = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c gamma=' + str(gamma))

    # чувствительность
    def set_gain(self, value):
        gain = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c gain=' + str(gain))

    # авто цветовая температура
    def set_wbt_auto(self, value):
        wbt_auto = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c white_balance_temperature_auto=' + str(wbt_auto))

    # цветовая температура
    def set_wbt(self, value):
        wbt = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c white_balance_temperature=' + str(wbt))

    # четкость
    def set_sharpness(self, value):
        sharpness = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c sharpness=' + str(sharpness))

    # авто экспозиция (выдержка)
    def set_exposure_auto(self, value):
        exposure_auto = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c exposure_auto=' + str(exposure_auto))

    # значение экспозиции
    def set_exposure_absolute(self, value):
        exposure = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c exposure_absolute=' + str(exposure))

    # компенсация засветки
    def set_backlight_compensation(self, value):
        backlight_compensation = int(value)
        os.system('v4l2-ctl -d /dev/video0 -c backlight_compensation=' + str(backlight_compensation))

    # ==================================================================================================================
    # УПРАВЛЕНИЕ АВТОФОКУКСОМ ==========================================================================================
    # ==================================================================================================================

    def schedule_focus_update(self, value):
        """Планирует обновление автофокуса с задержкой для избежания слишком частых вызовов"""
        # Отменяем предыдущий таймер, если он существует
        if self.focus_timer:
            self.focus_timer.cancel()

        # Создаем новый таймер через Thread
        self.focus_timer = threading.Timer(self.focus_delay, self.update_camera_focus, args=(value, ))
        self.focus_timer.daemon = True
        self.focus_timer.start()

    def update_camera_focus(self, value):
        """Обновляет автофокус камеры, если значение изменилось"""
        with self.focus_lock:
            if self.last_focus_value != value:
                self.set_camera_focus(value)
                self.last_focus_value = value

    def set_camera_focus(self, focus_value):
        """Безопасно устанавливает автофокус камеры в отдельном потоке"""

        def set_focus_thread():
            try:
                os.system(f'v4l2-ctl -d /dev/video0 -c autofocus_absolute={focus_value}')
                print(f"Автофокус установлен: {focus_value}")
            except Exception as e:
                print(f"Ошибка установки автофокуса: {e}")

        # Запускаем в отдельном потоке, чтобы не блокировать UI
        thread = threading.Thread(target=set_focus_thread, daemon=True)
        thread.start()