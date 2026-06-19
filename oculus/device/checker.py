"""
Модуль для мониторинга состояния устройства. Поддерживает Windows и Linux.
Проверяет сеть, интернет, температуру CPU, свободное место, камеры, питание, БД/SMB и др.
"""

import os
import sys
import time
import socket
import platform
import threading
import subprocess
import psutil
import requests
import pyodbc
from datetime import datetime
from typing import Dict, Optional, Tuple, List
import json
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        #logging.FileHandler('device_checker.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class Checker:
    """
    Класс для мониторинга состояния устройства

    Мониторит следующие параметры:
    - Подключение к локальной сети
    - Подключение к интернету
    - Температура процессора
    - Объем свободной памяти накопителя
    - Подключение к базе данных MSSQL
    - Подключение к сетевому ресурсу
    - Время устройства
    - Состояние USB камеры
    - Параметры питания
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Checker.instance

    def __init__(self, **kwargs):
        """Инициализация класса Checker"""
        self.config: Dict = kwargs['config']
        self.os_type: str = platform.system().lower()
        self.monitoring_thread: Optional[threading.Thread] = None
        self.stop_monitoring: bool = False

        # Интервалы опроса по умолчанию (в секундах)
        self.intervals: Dict[str, int] = {
            'network': 30,  # Локальная сеть
            #'internet': 60,  # Интернет
            'cpu_temp': 10,  # Температура CPU
            'disk_space': 300,  # Свободное место на диске
            #'mssql': 60,  # MSSQL подключение
            #'smb': 120,  # SMB ресурс
            'time': 1,  # Время устройства
            #'camera': 30,  # USB камера
            #'power': 60  # Параметры питания
        }

        # Пороговые значения
        self.thresholds: Dict[str, float] = {
            'cpu_temp': 60,  # Максимальная температура CPU (°C)
            'disk_space': 20  # Минимальный процент свободного места
        }

        # Настройки подключений
        self.connection_settings: Dict[str, Dict[str, str]] = {
            'mssql': {
                'server': self.config['config']['api']['bd']['mssql']['dsn'],
                'database': self.config['config']['api']['bd']['mssql']['database'],
                'trusted_connection': False,
                'user': self.config['config']['api']['bd']['mssql']['user'],
                'password': self.config['config']['api']['bd']['mssql']['password']
            },
            'smb': {
                'ip': self.config['config']['api']['share']['server'],
                'share': self.config['config']['api']['share']['share'],
                'user': self.config['config']['api']['share']['username'],
                'password': self.config['config']['api']['share']['password']
            }
        }

        # Кэш для хранения последних значений
        self.cache: Dict[str, str] = {
            'network': '',  # Локальная сеть
            'internet': '',  # Интернет
            'cpu_temp': '',  # Температура CPU
            'disk_space': '',  # Свободное место на диске
            'mssql': '',  # MSSQL подключение
            'smb': '',  # SMB ресурс
            'time': '',  # Время устройства
            'camera': '',  # USB камера
            'power': ''  # Параметры питания
        }
        '''
        connected, message = self.check_mssql_connection()
        if connected:
            logger.info(f"MSSQL: {message}")
        else:
            logger.warning(f"MSSQL: {message}")
        self.cache.update({'mssql': message})

        connected, message = self.check_smb_connection()
        if connected:
            logger.info(f"SMB: {message}")
        else:
            logger.warning(f"SMB: {message}")
        self.cache.update({'smb': message})
        '''
        logger.info(f"Checker инициализирован для ОС: {self.os_type}")

    def get_system_info(self) -> Dict[str, str]:
        """
        Получение информации о системе

        Returns:
            Dict[str, str]: Словарь с информацией о системе
        """
        info = {}

        try:
            # Серийный номер процессора
            if self.os_type == 'windows':
                try:
                    result = subprocess.run(
                        ['wmic', 'cpu', 'get', 'serialnumber', '/value'],
                        capture_output=True, text=True, encoding='cp866'
                    )
                    if result.returncode == 0:
                        lines = result.stdout.strip().split('\n')
                        for line in lines:
                            if 'SerialNumber=' in line:
                                info['cpu_serial'] = line.split('=')[1]
                                break
                except Exception as e:
                    logger.warning(f"Не удалось получить серийный номер CPU: {e}")
                    info['cpu_serial'] = 'Неизвестно'
            else:  # Linux
                try:
                    with open('/proc/cpuinfo', 'r') as f:
                        for line in f:
                            if line.startswith('Serial'):
                                info['cpu_serial'] = line.split(':')[1].strip()
                                break
                except Exception as e:
                    logger.warning(f"Не удалось получить серийный номер CPU: {e}")
                    info['cpu_serial'] = 'Неизвестно'

            # Объем оперативной памяти
            memory = psutil.virtual_memory()
            info['ram_total'] = f"{memory.total / (1024 ** 3):.2f} GB"

            # Объем накопителя
            disk = psutil.disk_usage('/')
            info['disk_total'] = f"{disk.total / (1024 ** 3):.2f} GB"

            # Название и версия ОС
            info['os_name'] = platform.system()
            info['os_version'] = platform.version()
            info['os_release'] = platform.release()

            # Наличие WiFi интерфейса
            wifi_interface = self._get_wifi_interface()
            info['wifi_available'] = 'Да' if wifi_interface else 'Нет'
            if wifi_interface:
                info['wifi_interface'] = wifi_interface

        except Exception as e:
            logger.error(f"Ошибка при получении информации о системе: {e}")

        return info

    def _get_wifi_interface(self) -> Optional[str]:
        """
        Получение WiFi интерфейса

        Returns:
            Optional[str]: Название WiFi интерфейса или None
        """
        try:
            if self.os_type == 'windows':
                result = subprocess.run(
                    ['netsh', 'wlan', 'show', 'interfaces'],
                    capture_output=True, text=True, encoding='cp866'
                )
                if result.returncode == 0:
                    lines = result.stdout.split('\n')
                    for line in lines:
                        if 'Имя' in line and 'Wi-Fi' in line:
                            return line.split(':')[1].strip()
            else:  # Linux
                result = subprocess.run(
                    ['iwconfig'], capture_output=True, text=True
                )
                if result.returncode == 0:
                    lines = result.stdout.split('\n')
                    for line in lines:
                        if 'IEEE 802.11' in line:
                            return line.split()[0]
        except Exception as e:
            logger.warning(f"Не удалось определить WiFi интерфейс: {e}")

        return None

    def check_local_network(self) -> Tuple[bool, str]:
        """
        Проверка подключения к локальной сети

        Returns:
            Tuple[bool, str]: (подключено, IP адрес или сообщение об ошибке)
        """
        try:
            # Получение локального IP адреса
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)

            # Проверка доступности шлюза
            if self.os_type == 'windows':
                gateway = subprocess.run(
                    ['route', 'print'], capture_output=True, text=True, encoding='cp866'
                )
            else:
                local_ip = subprocess.run(['hostname', '-I'], capture_output=True, text=True).stdout[:-2]
                gateway = subprocess.run(
                    ['ip', 'route', 'show', 'default'], capture_output=True, text=True
                )

            if gateway.returncode == 0:
                return True, local_ip
            else:
                return False, "Нет подключения к локальной сети"

        except Exception as e:
            logger.error(f"Ошибка при проверке локальной сети: {e}")
            return False, f"Ошибка: {str(e)}"

    def check_internet(self) -> Tuple[bool, str, Optional[str]]:
        """
        Проверка подключения к интернету

        Returns:
            Tuple[bool, str, Optional[str]]: (подключено, внешний IP или сообщение, скорость)
        """
        try:
            # Проверка подключения к интернету
            response = requests.get('http://httpbin.org/ip', timeout=10)
            if response.status_code == 200:
                external_ip = response.json()['origin']

                # Измерение скорости (простой тест)
                start_time = time.time()
                speed_response = requests.get('http://httpbin.org/bytes/1024', timeout=10)
                end_time = time.time()

                if speed_response.status_code == 200:
                    speed = f"{1024 / (end_time - start_time):.2f} KB/s"
                else:
                    speed = "Неизвестно"

                return True, external_ip, speed
            else:
                return False, "Нет подключения к интернету", None

        except Exception as e:
            logger.error(f"Ошибка при проверке интернета: {e}")
            return False, f"Ошибка: {str(e)}", None

    def check_cpu_temperature(self) -> Tuple[float, bool]:
        """
        Проверка температуры процессора

        Returns:
            Tuple[float, bool]: (температура, превышает ли порог)
        """
        try:
            if self.os_type == 'windows':
                # Для Windows используем WMI
                try:
                    import wmi
                    c = wmi.WMI()
                    for item in c.Win32_TemperatureProbe():
                        temp = item.CurrentReading
                        if temp:
                            return temp, temp > self.thresholds['cpu_temp']
                except (ImportError, AttributeError):
                    pass
                    #logger.warning("WMI не доступен, используем альтернативный метод")

                # Альтернативный метод для Windows
                try:
                    result = subprocess.run(
                        ['wmic', '/namespace:\\\\root\\wmi', 'path', 'MSAcpi_ThermalZoneTemperature', 'get',
                         'CurrentTemperature'],
                        capture_output=True, text=True, encoding='cp866'
                    )
                    if result.returncode == 0:
                        lines = result.stdout.strip().split('\n')
                        for line in lines:
                            if line.strip().isdigit():
                                temp = int(line.strip()) / 10.0 - 273.15  # Конвертация из Кельвинов
                                return temp, temp > self.thresholds['cpu_temp']
                except Exception:
                    pass

                # Если не удалось получить температуру, возвращаем 0
                return 0.0, False

            else:  # Linux
                # Попытка чтения из различных источников
                temp_sources = [
                    '/sys/class/thermal/thermal_zone0/temp',
                    '/sys/class/hwmon/hwmon0/temp1_input',
                    '/proc/acpi/thermal_zone/THM0/temperature'
                ]

                for source in temp_sources:
                    try:
                        with open(source, 'r') as f:
                            temp = float(f.read().strip()) / 1000.0  # Конвертация из миллиградусов
                            return temp, temp > self.thresholds['cpu_temp']
                    except (FileNotFoundError, ValueError):
                        continue

                # Если не удалось получить температуру
                return 0.0, False

        except Exception as e:
            logger.error(f"Ошибка при проверке температуры CPU: {e}")
            return 0.0, False

    def check_disk_space(self) -> Tuple[float, bool]:
        """
        Проверка свободного места на диске

        Returns:
            Tuple[float, bool]: (процент свободного места, ниже ли порога)
        """
        try:
            disk = psutil.disk_usage('/')
            free_percent = (disk.free / disk.total) * 100
            return free_percent, free_percent < self.thresholds['disk_space']

        except Exception as e:
            logger.error(f"Ошибка при проверке свободного места: {e}")
            return 0.0, True

    def check_mssql_connection(self) -> Tuple[bool, str]:
        """
        Проверка подключения к MSSQL

        Returns:
            Tuple[bool, str]: (подключено, сообщение)
        """
        try:
            settings = self.connection_settings['mssql']
            if self.os_type == 'windows':
                if settings.get('trusted_connection'):
                    conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={settings['server']};DATABASE={settings['database']};Trusted_Connection=yes;"
                else:
                    conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={settings['server']};DATABASE={settings['database']};UID={settings.get('username')};PWD={settings.get('password')};"
                conn = pyodbc.connect(conn_str, timeout=5)
                conn.close()
            else:
                conn_str = "DSN=%s;UID=%s;PWD=%s;DATABASE=%s" % (settings['dsn'], settings['user'], settings['password'], settings['database'])
                connection = pyodbc.connect(conn_str, timeout=5)
                connection.close()

            return True, "OK"

        except Exception as e:
            logger.error(f"Ошибка подключения к MSSQL: {e}")
            return False, f"error"

    def check_smb_connection(self) -> Tuple[bool, str]:
        """
        Проверка подключения к SMB ресурсу

        Returns:
            Tuple[bool, str]: (подключено, сообщение)
        """
        try:
            settings = self.connection_settings['smb']
            ip = settings['ip']
            share = settings['share']
            password = settings['password']
            username = settings['user']

            if self.os_type == 'windows':
                # Для Windows используем net use
                result = subprocess.run(
                    ['net', 'use', f'\\\\{ip}\\{share}', f'{password}', f'/user:{username}'],
                    capture_output=True, text=True, encoding='cp866', timeout=10
                )
                return result.returncode == 0, "OK" if result.returncode == 0 else "error"
            else:
                # Для Linux используем smbclient
                result = subprocess.run(
                    ['smbclient', f'//{ip}/{share}', password, '-U', f'{username}', '-c', 'ls'],
                    capture_output=True, text=True, timeout=10
                )
                return result.returncode == 0, "OK" if result.returncode == 0 else "error"

        except Exception as e:
            logger.error(f"Ошибка при проверке SMB подключения: {e}")
            return False, f"error"

    def get_device_time(self) -> str:
        """
        Получение времени устройства

        Returns:
            str: Текущее время
        """
        return datetime.now().strftime("%H:%M:%S %d-%m-%Y")

    def check_camera(self) -> Tuple[bool, str]:
        """
        Проверка USB камеры

        Returns:
            Tuple[bool, str]: (подключена, сообщение)
        """
        try:
            if self.os_type == 'windows':
                # Для Windows используем DirectShow
                try:
                    import cv2
                    cap = cv2.VideoCapture(0)
                    if cap.isOpened():
                        cap.release()
                        return True, "OK"
                    else:
                        return False, "Камера не найдена"
                except ImportError:
                    # Альтернативный метод через WMI
                    try:
                        result = subprocess.run(
                            ['wmic', 'path', 'Win32_PnPEntity', 'where', 'DeviceID like "USB\\\\VID_%"', 'get', 'Name'],
                            capture_output=True, text=True, encoding='cp866'
                        )
                        if result.returncode == 0 and 'camera' in result.stdout.lower():
                            return True, "OK"
                        else:
                            return False, "Камера не найдена"
                    except Exception:
                        return False, "Не удалось проверить камеру"
            else:
                # Для Linux используем v4l2-ctl
                result = subprocess.run(
                    ['v4l2-ctl', '--list-devices'],
                    capture_output=True, text=True
                )
                if result.returncode == 0 and result.stdout.strip():
                    return True, "OK"
                else:
                    return False, "Камера не найдена"

        except Exception as e:
            logger.error(f"Ошибка при проверке камеры: {e}")
            return False, f"Ошибка: {str(e)}"

    def get_usb_topology(self) -> Dict[str, List[Dict[str, str]]]:
        """
        Получение топологии USB контроллеров и подключенных к ним устройств.

        Returns:
            Dict[str, List[Dict[str, str]]]: Словарь с информацией о контроллерах и устройствах
            {
                'bus_number': [
                    {
                        'device_path': '/dev/video0',
                        'device_id': '1-1:1.0',
                        'vendor_id': '046d',
                        'product_id': '081b',
                        'product_name': 'HD Pro Webcam C920',
                        'speed': '480M' или '12M' (USB 2.0 vs USB 1.1)
                    }
                ]
            }
        """
        topology = {}
        
        try:
            if self.os_type == 'linux':
                # Получаем информацию о USB через sysfs
                topology = self._get_linux_usb_topology()
            else:  # Windows
                topology = self._get_windows_usb_topology()
        except Exception as e:
            logger.error(f"Ошибка при получении топологии USB: {e}")

        return topology

    def _get_linux_usb_topology(self) -> Dict[str, List[Dict[str, str]]]:
        """Получение топологии USB для Linux через sysfs."""
        topology = {}
        
        try:
            # Находим все USB устройства через sysfs
            usb_devices_path = '/sys/bus/usb/devices'
            if not os.path.exists(usb_devices_path):
                return topology
            
            devices = os.listdir(usb_devices_path)
            
            for device_id in devices:
                if '.' in device_id:  # Формат: 1-1:1.0
                    continue
                
                device_info = self._parse_linux_usb_device(device_id)
                if device_info and 'bus' in device_info:
                    bus = device_info['bus']
                    if bus not in topology:
                        topology[bus] = []
                    topology[bus].append(device_info)
                    
        except Exception as e:
            logger.error(f"Ошибка при парсинге USB топологии Linux: {e}")
        
        return topology

    def _parse_linux_usb_device(self, device_id: str) -> Optional[Dict[str, str]]:
        """Парсинг информации об одном USB устройстве в Linux."""
        device_info = {}
        usb_dev_path = f'/sys/bus/usb/devices/{device_id}'
        
        try:
            # Читаем idVendor и idProduct
            if os.path.exists(f'{usb_dev_path}/idVendor'):
                with open(f'{usb_dev_path}/idVendor', 'r') as f:
                    device_info['vendor_id'] = f.read().strip().lower()
            if os.path.exists(f'{usb_dev_path}/idProduct'):
                with open(f'{usb_dev_path}/idProduct', 'r') as f:
                    device_info['product_id'] = f.read().strip().lower()
            
            # Читаем скорость
            if os.path.exists(f'{usb_dev_path}/speed'):
                with open(f'{usb_dev_path}/speed', 'r') as f:
                    speed_value = int(f.read().strip())
                    device_info['speed_mbps'] = speed_value
                    if speed_value == 480:
                        device_info['speed'] = 'USB 2.0 (480 Mbps)'
                    elif speed_value == 12:
                        device_info['speed'] = 'USB 1.1 (12 Mbps)'
                    elif speed_value == 5000:
                        device_info['speed'] = 'USB 3.0 (5 Gbps)'
                    else:
                        device_info['speed'] = f'{speed_value} Mbps'
            
            # Читаем название продукта
            if os.path.exists(f'{usb_dev_path}/manufacturer'):
                with open(f'{usb_dev_path}/manufacturer', 'r') as f:
                    device_info['manufacturer'] = f.read().strip()
            if os.path.exists(f'{usb_dev_path}/product'):
                with open(f'{usb_dev_path}/product', 'r') as f:
                    device_info['product_name'] = f.read().strip()
            
            # Получаем bus номер
            if os.path.exists(f'{usb_dev_path}/busnum'):
                with open(f'{usb_dev_path}/busnum', 'r') as f:
                    device_info['bus'] = f"bus{f.read().strip()}"
            
            # Связываем с видеоустройством если есть
            video_device = self._find_video_device_for_usb(device_id)
            if video_device:
                device_info['video_device'] = video_device
            
            # Добавляем ID устройства
            device_info['device_id'] = device_id
            
        except Exception as e:
            logger.error(f"Ошибка при парсинге устройства {device_id}: {e}")
            return None
        
        return device_info if 'vendor_id' in device_info else None

    def _find_video_device_for_usb(self, usb_device_id: str) -> Optional[str]:
        """Поиск видеоустройства, связанного с USB устройством."""
        try:
            # Используем udevadm для получения пути к видеоустройству
            result = subprocess.run(
                ['udevadm', 'info', '-q', 'path', f'/sys/bus/usb/devices/{usb_device_id}'],
                capture_output=True, text=True
            )
            
            if result.returncode == 0:
                # Теперь ищем видеоустройство связанное с этим путем
                usb_path = result.stdout.strip()
                
                # Получаем информацию об устройстве
                info_result = subprocess.run(
                    ['udevadm', 'info', '-q', 'name', '-p', usb_path],
                    capture_output=True, text=True
                )
                
                # Ищем связанные видеоустройства
                dev_path = info_result.stdout.strip()
                if 'video' in dev_path:
                    return f'/dev/{dev_path}'
                    
        except Exception:
            pass
        
        return None

    def _get_windows_usb_topology(self) -> Dict[str, List[Dict[str, str]]]:
        """Получение топологии USB для Windows через PowerShell."""
        topology = {}
        
        try:
            # Используем PowerShell для получения информации о USB контроллерах
            ps_script = """
            Get-PnpDevice -Class 'USB' -Status 'OK' | ForEach-Object {
                $deviceId = $_.InstanceId
                $friendlyName = $_.FriendlyName
                $status = $_.Status
                
                # Извлекаем VID и PID из InstanceId
                if ($deviceId -match 'USB\\\\VID_([A-F0-9]+)&PID_([A-F0-9]+)') {
                    $vid = $matches[1]
                    $pid = $matches[2]
                    
                    [PSCustomObject]@{
                        VendorID = $vid
                        ProductID = $pid
                        FriendlyName = $friendlyName
                        DeviceID = $deviceId
                        Status = $status
                    }
                }
            } | ConvertTo-Json
            """
            
            result = subprocess.run(
                ['powershell', '-Command', ps_script],
                capture_output=True, text=True, encoding='utf-8',
                errors='replace'  # Игнорируем ошибки кодировки
            )
            
            if result.returncode == 0 and result.stdout.strip():
                import json
                try:
                    devices_data = json.loads(result.stdout)
                    if not isinstance(devices_data, list):
                        devices_data = [devices_data]
                    
                    for device in devices_data:
                        # Простая группировка по bus (в Windows это приблизительно)
                        bus = "bus0"  # Windows не имеет явной нумерации шин как Linux
                        if bus not in topology:
                            topology[bus] = []
                        
                        topology[bus].append({
                            'vendor_id': device.get('VendorID', '').lower(),
                            'product_id': device.get('ProductID', '').lower(),
                            'product_name': device.get('FriendlyName', ''),
                            'device_id': device.get('DeviceID', ''),
                            'speed': 'Unknown'
                        })
                except (json.JSONDecodeError, TypeError) as e:
                    logger.warning(f"Ошибка парсинга JSON USB топологии: {e}")
                    
        except Exception as e:
            logger.error(f"Ошибка при получении топологии USB Windows: {e}")
        
        return topology

    def get_camera_usb_bus_mapping(self) -> Dict[int, str]:
        """
        Определение к какой USB шине подключена каждая камера.

        Returns:
            Dict[int, str]: Словарь {индекс_камеры: номер_шины}
            Пример: {0: 'bus1', 1: 'bus3'}
        """
        mapping = {}
        topology = self.get_usb_topology()
        
        try:
            # Получаем список доступных камер
            if self.os_type == 'linux':
                try:
                    from device.devices_of_inputs.dual_camera import DualCamera
                    cameras = DualCamera.get_cams_indexes()
                except (ImportError, AttributeError):
                    cameras = []
            else:
                cameras = self._detect_cameras_windows()
            
            # Обрабатываем случай когда найдена только одна камера
            if len(cameras) == 0:
                logger.warning("Не найдено ни одной камеры")
                return mapping
            
            logger.info(f"Найдено камер: {len(cameras)}, индексы: {cameras}")
            
            for cam_idx in cameras:
                # Пытаемся найти соответствующее USB устройство для видеоустройства
                if self.os_type == 'linux':
                    device_path = f'/dev/video{cam_idx}'
                    usb_info = self._find_usb_info_for_video_device(device_path, topology)
                    if usb_info and 'bus' in usb_info:
                        mapping[cam_idx] = usb_info['bus']
                else:
                    # В Windows просто помечаем камеры на bus0
                    mapping[cam_idx] = "bus0"
                    
        except Exception as e:
            logger.error(f"Ошибка при определении шин камер: {e}")
        
        return mapping

    def _detect_cameras_windows(self) -> List[int]:
        """Обнаружение камер в Windows."""
        cameras = []
        
        try:
            import cv2
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                for i in range(5):
                    try:
                        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
                        if cap.isOpened():
                            ret, frame = cap.read()
                            if ret and frame is not None:
                                cameras.append(i)
                        cap.release()
                    except Exception:
                        continue
        except Exception:
            pass
        
        return cameras

    def _find_usb_info_for_video_device(self, video_device_path: str, topology: Dict) -> Optional[Dict]:
        """Поиск USB информации для видеоустройства."""
        try:
            if self.os_type == 'linux' and os.path.exists(video_device_path):
                # Используем udev для получения USB пути
                result = subprocess.run(
                    ['udevadm', 'info', '-q', 'path', video_device_path],
                    capture_output=True, text=True
                )
                
                if result.returncode == 0:
                    udev_path = result.stdout.strip()
                    # Извлекаем USB устройство из пути
                    # Формат: /devices/pci0000:00/0000:00:14.0/usb1/1-1
                    parts = udev_path.split('/')
                    for i, part in enumerate(parts):
                        if part.startswith('usb'):
                            # Извлекаем номер шины из "usb1" -> "1"
                            bus_num = part.replace('usb', '')
                            # Ищем следующую часть как устройство
                            if i + 1 < len(parts):
                                device_id = parts[i + 1]
                                # Ищем в топологии
                                for devices in topology.values():
                                    for device in devices:
                                        if device.get('device_id', '').startswith(device_id.split(':')[0]):
                                            return device
                                            
        except Exception as e:
            logger.debug(f"Ошибка при поиске USB информации: {e}")
        
        return None

    def test_single_camera_bandwidth(self, camera_index: int, duration: float = 5.0, 
                                      width: int = 640, height: int = 480, fps: int = 30) -> Dict[str, float]:
        """
        Тест пропускной способности одной камеры.

        Args:
            camera_index: Индекс камеры
            duration: Длительность теста в секундах
            width: Ширина кадра
            height: Высота кадра
            fps: Желаемый FPS

        Returns:
            Dict[str, float]: Результаты теста
            {
                'fps': фактический FPS,
                'bandwidth_mbps': пропускная способность в Мбит/с,
                'bandwidth_mbytes_per_sec': пропускная способность в МБ/с,
                'total_frames': количество полученных кадров,
                'frame_size_bytes': размер одного кадра в байтах
            }
        """
        import cv2
        import numpy as np
        
        results = {
            'fps': 0.0,
            'bandwidth_mbps': 0.0,
            'bandwidth_mbytes_per_sec': 0.0,
            'total_frames': 0,
            'frame_size_bytes': 0
        }
        
        cap = None
        try:
            # Открываем камеру
            backend = cv2.CAP_DSHOW if self.os_type == 'windows' else cv2.CAP_ANY
            cap = cv2.VideoCapture(camera_index, backend)
            
            if not cap.isOpened():
                logger.error(f"Не удалось открыть камеру {camera_index}")
                return results
            
            # Настраиваем параметры
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            cap.set(cv2.CAP_PROP_FPS, fps)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            # Прогрев
            for _ in range(5):
                cap.read()
            
            # Измеряем фактический размер кадра
            ret, test_frame = cap.read()
            if ret and test_frame is not None:
                # Учитываем что кадр в BGR, 3 канала
                frame_size = test_frame.nbytes
                results['frame_size_bytes'] = frame_size
            
            # Тест производительности
            start_time = time.time()
            frame_count = 0
            
            while time.time() - start_time < duration:
                ret, frame = cap.read()
                if ret and frame is not None:
                    frame_count += 1
                    # Делаем минимальную обработку для эмуляции реального использования
                    _ = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            end_time = time.time()
            elapsed = end_time - start_time
            
            if elapsed > 0:
                results['fps'] = frame_count / elapsed
                results['total_frames'] = frame_count
                
                # Вычисляем пропускную способность
                bytes_per_second = frame_size * results['fps']
                results['bandwidth_mbytes_per_sec'] = bytes_per_second / (1024 * 1024)
                results['bandwidth_mbps'] = bytes_per_second * 8 / (1024 * 1024)  # В Мбит/с
                
                logger.info(f"Камера {camera_index}: {results['fps']:.2f} FPS, "
                          f"{results['bandwidth_mbps']:.2f} Мбит/с")
            
        except Exception as e:
            logger.error(f"Ошибка при тесте камеры {camera_index}: {e}")
        finally:
            if cap is not None:
                cap.release()
        
        return results

    def test_cameras_sequential(self, camera_indices: List[int], duration: float = 5.0,
                                 width: int = 640, height: int = 480, fps: int = 30) -> Dict[str, Dict[str, float]]:
        """
        Тест камер последовательно (одна за другой).

        Args:
            camera_indices: Список индексов камер
            duration: Длительность теста для каждой камеры
            width: Ширина кадра
            height: Высота кадра
            fps: Желаемый FPS

        Returns:
            Dict[str, Dict[str, float]]: Результаты для каждой камеры
            {
                'camera_0': {результаты},
                'camera_1': {результаты}
            }
        """
        results = {}
        
        for cam_idx in camera_indices:
            logger.info(f"Тестирование камеры {cam_idx} последовательно...")
            results[f'camera_{cam_idx}'] = self.test_single_camera_bandwidth(
                cam_idx, duration, width, height, fps
            )
            time.sleep(0.5)  # Пауза между тестами
        
        return results

    def test_cameras_parallel(self, camera_indices: List[int], duration: float = 5.0,
                              width: int = 640, height: int = 480, fps: int = 30) -> Dict[str, Dict[str, float]]:
        """
        Тест камер параллельно (обе одновременно - настоящий тест конкуренции за шины).

        Args:
            camera_indices: Список индексов камер
            duration: Длительность теста
            width: Ширина кадра
            height: Высота кадра
            fps: Желаемый FPS

        Returns:
            Dict[str, Dict[str, float]]: Результаты для каждой камеры
            {
                'camera_0': {результаты},
                'camera_1': {результаты}
            }
        """
        import cv2
        import threading
        import numpy as np
        
        results = {f'camera_{idx}': {} for idx in camera_indices}
        caps = []
        threads = []
        
        def camera_thread(camera_idx: int, results_dict: Dict):
            """Поток для чтения с одной камеры."""
            cap = None
            try:
                backend = cv2.CAP_DSHOW if self.os_type == 'windows' else cv2.CAP_ANY
                cap = cv2.VideoCapture(camera_idx, backend)
                
                if not cap.isOpened():
                    logger.error(f"Не удалось открыть камеру {camera_idx}")
                    return
                
                # Настраиваем параметры
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                cap.set(cv2.CAP_PROP_FPS, fps)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                
                # Прогрев
                for _ in range(5):
                    cap.read()
                
                # Измеряем размер кадра
                ret, test_frame = cap.read()
                frame_size = test_frame.nbytes if ret and test_frame is not None else 0
                
                # Тест производительности
                start_time = time.time()
                frame_count = 0
                
                while time.time() - start_time < duration:
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        frame_count += 1
                        _ = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                end_time = time.time()
                elapsed = end_time - start_time
                
                if elapsed > 0:
                    fps_actual = frame_count / elapsed
                    bytes_per_second = frame_size * fps_actual
                    results_dict.update({
                        'fps': fps_actual,
                        'bandwidth_mbps': bytes_per_second * 8 / (1024 * 1024),
                        'bandwidth_mbytes_per_sec': bytes_per_second / (1024 * 1024),
                        'total_frames': frame_count,
                        'frame_size_bytes': frame_size
                    })
                    
                    logger.info(f"Камера {camera_idx}: {fps_actual:.2f} FPS, "
                              f"{bytes_per_second * 8 / (1024 * 1024):.2f} Мбит/с")
            except Exception as e:
                logger.error(f"Ошибка в потоке камеры {camera_idx}: {e}")
            finally:
                if cap is not None:
                    cap.release()
        
        # Запускаем потоки для всех камер одновременно
        for idx in camera_indices:
            thread = threading.Thread(target=camera_thread, args=(idx, results[f'camera_{idx}']))
            thread.daemon = True
            threads.append(thread)
            thread.start()
        
        # Ждем завершения всех потоков
        for thread in threads:
            thread.join()
        
        return results

    def check_cameras_on_same_usb_bus(self) -> Tuple[bool, Dict]:
        """
        Проверка, работают ли обе камеры на одной шине USB 2.0 или на разных.

        Returns:
            Tuple[bool, Dict]: (на одной шине, информация о топологии)
        """
        bus_mapping = self.get_camera_usb_bus_mapping()
        
        if len(bus_mapping) == 0:
            return False, {'message': 'Не найдено ни одной камеры', 'bus_mapping': {}}
        
        if len(bus_mapping) == 1:
            camera_idx = list(bus_mapping.keys())[0]
            bus = list(bus_mapping.values())[0]
            return False, {
                'message': f'Найдена только одна камера (индекс {camera_idx}) на шине {bus}',
                'bus_mapping': bus_mapping,
                'single_camera': True
            }
        
        camera_buses = list(bus_mapping.values())
        on_same_bus = len(set(camera_buses)) == 1
        
        topology_info = {
            'on_same_bus': on_same_bus,
            'bus_mapping': bus_mapping,
            'message': 'Обе камеры на одной шине' if on_same_bus else 'Камеры на разных шинах',
            'single_camera': False
        }
        
        logger.info(f"Проверка шин: {topology_info['message']}")
        
        return on_same_bus, topology_info

    def comprehensive_camera_test(self, camera_indices: List[int] = None) -> Dict:
        """
        Комплексный тест камер: последовательно, параллельно, топология USB.

        Args:
            camera_indices: Список индексов камер (если None, будут найдены автоматически)

        Returns:
            Dict: Полный отчет о тестах
        """
        if camera_indices is None:
            # Автоматическое определение камер
            if self.os_type == 'linux':
                try:
                    from device.devices_of_inputs.dual_camera import DualCamera
                    camera_indices = DualCamera.get_cams_indexes()
                except:
                    camera_indices = [0, 1] if self.check_camera()[0] else []
            else:
                camera_indices = self._detect_cameras_windows()
        
        if len(camera_indices) == 0:
            return {'error': 'Камеры не найдены'}
        
        logger.info(f"Начало комплексного теста камер: {camera_indices}")
        
        # 1. Получаем топологию USB
        logger.info("1. Получение топологии USB...")
        topology = self.get_usb_topology()
        bus_mapping = self.get_camera_usb_bus_mapping()
        
        # 2. Проверяем на какой шине камеры
        logger.info("2. Проверка шины USB...")
        same_bus, bus_info = self.check_cameras_on_same_usb_bus()
        
        # 3. Тест одной камеры (если есть)
        single_results = {}
        if len(camera_indices) >= 1:
            logger.info("3. Тест одной камеры...")
            single_results = self.test_single_camera_bandwidth(camera_indices[0])
        
        # 4. Тест последовательно (если есть обе камеры)
        sequential_results = {}
        if len(camera_indices) >= 2:
            logger.info("4. Тест камер последовательно...")
            sequential_results = self.test_cameras_sequential(camera_indices)
        
        # 5. Тест параллельно (если есть обе камеры)
        parallel_results = {}
        if len(camera_indices) >= 2:
            logger.info("5. Тест камер параллельно...")
            parallel_results = self.test_cameras_parallel(camera_indices)
        
        # Формируем итоговый отчет
        report = {
            'test_timestamp': self.get_device_time(),
            'camera_indices': camera_indices,
            'usb_topology': topology,
            'bus_mapping': bus_mapping,
            'bus_check': bus_info,
            'on_same_bus': same_bus,
            'single_camera_test': single_results,
            'sequential_test': sequential_results,
            'parallel_test': parallel_results,
            'performance_analysis': self._analyze_camera_performance(
                single_results, sequential_results, parallel_results
            )
        }
        
        # Выводим сводку
        logger.info("\n=== СВОДКА КОМПЛЕКСНОГО ТЕСТА ===")
        logger.info(f"Камеры: {camera_indices}")
        
        # Обрабатываем разные случаи
        if bus_info.get('single_camera', False):
            logger.info(f"Шина: {bus_info.get('message', 'Только одна камера')}")
        else:
            logger.info(f"Шина: {'Одна' if same_bus else 'Разные'}")
        
        if single_results:
            logger.info(f"Одна камера: {single_results.get('fps', 0):.2f} FPS, "
                       f"{single_results.get('bandwidth_mbps', 0):.2f} Мбит/с")
        
        if parallel_results and len(parallel_results) >= 2:
            cam0_fps = parallel_results.get('camera_0', {}).get('fps', 0)
            cam1_fps = parallel_results.get('camera_1', {}).get('fps', 0)
            logger.info(f"Параллельно: Камера 0: {cam0_fps:.2f} FPS, Камера 1: {cam1_fps:.2f} FPS")
        
        return report

    def _analyze_camera_performance(self, single: Dict, sequential: Dict, parallel: Dict) -> Dict:
        """Анализ производительности камер."""
        analysis = {
            'bandwidth_degradation': {},
            'fps_drop': {},
            'bottleneck': 'unknown'
        }
        
        # Сравниваем результаты одного кадра с параллельным тестом
        if single and parallel:
            single_fps = single.get('fps', 0)
            
            for cam_key, parallel_result in parallel.items():
                parallel_fps = parallel_result.get('fps', 0)
                if single_fps > 0:
                    fps_drop = ((single_fps - parallel_fps) / single_fps) * 100
                    analysis['fps_drop'][cam_key] = fps_drop
                    
                    # Анализ узкого места
                    if fps_drop > 30:
                        analysis['bottleneck'] = 'Ограничена пропускная способность шины USB' # USB bus bandwidth limited
                    elif fps_drop > 10:
                        analysis['bottleneck'] = 'Частичное ограничение полосы пропускания' # Partial bandwidth limitation
                    else:
                        analysis['bottleneck'] = 'Отсутствие существенных узких мест' # No significant bottleneck
        
        return analysis

    def check_power_status(self) -> Tuple[bool, str]:
        """
        Проверка параметров питания

        Returns:
            Tuple[bool, str]: (норма, сообщение)
        """
        try:
            battery = psutil.sensors_battery()
            if battery:
                if battery.power_plugged:
                    return True, "OK (подключено к сети)"
                else:
                    # Проверяем уровень заряда
                    if battery.percent > 20:
                        return True, f"OK (батарея: {battery.percent:.1f}%)"
                    else:
                        return False, f"Низкий заряд батареи: {battery.percent:.1f}%"
            else:
                return True, "OK (стационарное питание)"

        except Exception as e:
            logger.error(f"Ошибка при проверке питания: {e}")
            return True, "OK (не удалось определить)"

    def scan_wifi_networks(self) -> List[Dict[str, str]]:
        """
        Сканирование WiFi сетей

        Returns:
            List[Dict[str, str]]: Список доступных сетей
        """
        networks = []

        try:
            if self.os_type == 'windows':
                result = subprocess.run(
                    ['netsh', 'wlan', 'show', 'networks'],
                    capture_output=True, text=True, encoding='cp866'
                )
                if result.returncode == 0:
                    lines = result.stdout.split('\n')
                    current_network = {}

                    for line in lines:
                        line = line.strip()
                        if 'SSID' in line and 'BSSID' not in line:
                            if current_network:
                                networks.append(current_network)
                            current_network = {'ssid': line.split(':')[1].strip()}
                        elif 'Тип аутентификации' in line:
                            current_network['security'] = line.split(':')[1].strip()
                        elif 'Сигнал' in line:
                            current_network['signal'] = line.split(':')[1].strip()

                    if current_network:
                        networks.append(current_network)

            else:  # Linux
                wifi_interface = self._get_wifi_interface()
                if wifi_interface:
                    result = subprocess.run(
                        ['iwlist', wifi_interface, 'scan'],
                        capture_output=True, text=True
                    )
                    if result.returncode == 0:
                        lines = result.stdout.split('\n')
                        current_network = {}

                        for line in lines:
                            line = line.strip()
                            if 'ESSID:' in line:
                                if current_network:
                                    networks.append(current_network)
                                ssid = line.split('"')[1] if '"' in line else 'Unknown'
                                current_network = {'ssid': ssid}
                            elif 'Encryption key:' in line:
                                security = 'WPA/WPA2' if 'on' in line else 'Open'
                                current_network['security'] = security
                            elif 'Quality=' in line:
                                signal = line.split('Quality=')[1].split()[0]
                                current_network['signal'] = signal

                        if current_network:
                            networks.append(current_network)

        except Exception as e:
            logger.error(f"Ошибка при сканировании WiFi: {e}")

        return networks

    def connect_to_wifi(self, ssid: str, password: str) -> Tuple[bool, str]:
        """
        Подключение к WiFi сети

        Args:
            ssid (str): Название сети
            password (str): Пароль

        Returns:
            Tuple[bool, str]: (успешно, сообщение)
        """
        try:
            if self.os_type == 'windows':
                # Создаем профиль WiFi
                profile = f"""<?xml version="1.0"?>
<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">
    <name>{ssid}</name>
    <SSIDConfig>
        <SSID>
            <name>{ssid}</name>
        </SSID>
    </SSIDConfig>
    <connectionType>ESS</connectionType>
    <connectionMode>auto</connectionMode>
    <MSM>
        <security>
            <authEncryption>
                <authentication>WPA2PSK</authentication>
                <encryption>AES</encryption>
                <useOneX>false</useOneX>
            </authEncryption>
            <sharedKey>
                <keyType>passPhrase</keyType>
                <protected>false</protected>
                <keyMaterial>{password}</keyMaterial>
            </sharedKey>
        </security>
    </MSM>
</WLANProfile>"""

                # Сохраняем профиль
                profile_path = f"{ssid}.xml"
                with open(profile_path, 'w') as f:
                    f.write(profile)

                # Добавляем профиль
                result = subprocess.run(
                    ['netsh', 'wlan', 'add', 'profile', f'filename="{profile_path}"'],
                    capture_output=True, text=True, encoding='cp866'
                )

                if result.returncode == 0:
                    # Подключаемся к сети
                    connect_result = subprocess.run(
                        ['netsh', 'wlan', 'connect', f'name="{ssid}"'],
                        capture_output=True, text=True, encoding='cp866'
                    )

                    # Удаляем временный файл
                    os.remove(profile_path)

                    return connect_result.returncode == 0, "Подключено" if connect_result.returncode == 0 else "Ошибка подключения"
                else:
                    return False, "Ошибка создания профиля"

            else:  # Linux
                # Используем nmcli для подключения
                result = subprocess.run(
                    ['nmcli', 'device', 'wifi', 'connect', ssid, 'password', password],
                    capture_output=True, text=True
                )

                return result.returncode == 0, "Подключено" if result.returncode == 0 else "Ошибка подключения"

        except Exception as e:
            logger.error(f"Ошибка при подключении к WiFi: {e}")
            return False, f"Ошибка: {str(e)}"

    def set_interval(self, parameter: str, interval: int):
        """
        Установка интервала опроса для параметра

        Args:
            parameter (str): Название параметра
            interval (int): Интервал в секундах
        """
        if parameter in self.intervals:
            self.intervals[parameter] = interval
            logger.info(f"Интервал для {parameter} установлен: {interval} сек")
        else:
            logger.warning(f"Неизвестный параметр: {parameter}")

    def set_threshold(self, parameter: str, value: float):
        """
        Установка порогового значения для параметра

        Args:
            parameter (str): Название параметра
            value (float): Пороговое значение
        """
        if parameter in self.thresholds:
            self.thresholds[parameter] = value
            logger.info(f"Порог для {parameter} установлен: {value}")
        else:
            logger.warning(f"Неизвестный параметр: {parameter}")

    def set_connection_settings(self, connection_type: str, settings: Dict):
        """
        Установка настроек подключения

        Args:
            connection_type (str): Тип подключения ('mssql' или 'smb')
            settings (Dict): Настройки подключения
        """
        if connection_type in self.connection_settings:
            self.connection_settings[connection_type].update(settings)
            logger.info(f"Настройки для {connection_type} обновлены")
        else:
            logger.warning(f"Неизвестный тип подключения: {connection_type}")

    def _monitoring_loop(self):
        """Рабочий поток для мониторинга"""
        last_check = {param: 0 for param in self.intervals.keys()}

        while not self.stop_monitoring:
            current_time = time.time()

            # Проверяем каждый параметр согласно его интервалу
            for param, interval in self.intervals.items():
                if current_time - last_check[param] >= interval:
                    self._check_parameter(param)
                    last_check[param] = current_time

            time.sleep(1)  # Пауза между проверками

    def _check_parameter(self, parameter: str):
        """Проверка конкретного параметра"""
        try:
            if parameter == 'network':
                connected, message = self.check_local_network()
                if connected:
                    pass
                    # logger.info(f"Локальная сеть: {message}")
                else:
                    pass
                    # logger.warning(f"Локальная сеть: {message}")
                self.cache.update({'network': message})

            elif parameter == 'internet':
                connected, message, speed = self.check_internet()
                if connected:
                    # logger.info(f"Интернет: {message}, Скорость: {speed}")
                    self.cache.update({'internet': f"{message} {speed}"})
                else:
                    # logger.warning(f"Интернет: {message}")
                    self.cache.update({'internet': message})

            elif parameter == 'cpu_temp':
                temp, exceeds = self.check_cpu_temperature()
                if temp > 0:
                    if exceeds:
                        # logger.warning(f"Температура CPU: {temp:.1f}°C (превышена!)")
                        self.cache.update({'cpu_temp': f"{temp:.1f}°C (превышена!)"})
                    else:
                        # logger.info(f"Температура CPU: {temp:.1f}°C")
                        self.cache.update({'cpu_temp': f"{temp:.1f}°C"})

            elif parameter == 'disk_space':
                free_percent, low = self.check_disk_space()
                if low:
                    # logger.warning(f"Свободное место: {free_percent:.1f}% (низко!)")
                    self.cache.update({'disk_space': f"{free_percent:.1f}% (низко!)"})
                else:
                    # logger.info(f"Свободное место: {free_percent:.1f}%")
                    self.cache.update({'disk_space': f"{free_percent:.1f}%"})

            elif parameter == 'mssql':
                connected, message = self.check_mssql_connection()
                if connected:
                    logger.info(f"MSSQL: {message}")
                else:
                    logger.warning(f"MSSQL: {message}")
                self.cache.update({'mssql': message})

            elif parameter == 'smb':
                connected, message = self.check_smb_connection()
                if connected:
                    logger.info(f"SMB: {message}")
                else:
                    logger.warning(f"SMB: {message}")
                self.cache.update({'smb': message})

            elif parameter == 'time':
                current_time = self.get_device_time()
                # logger.info(f"Время устройства: {current_time}")
                self.cache.update({'time': current_time})

            elif parameter == 'camera':
                connected, message = self.check_camera()
                if connected:
                    logger.info(f"Камера: {message}")
                else:
                    logger.warning(f"Камера: {message}")
                self.cache.update({'camera': message})

            elif parameter == 'power':
                normal, message = self.check_power_status()
                if normal:
                    logger.info(f"Питание: {message}")
                else:
                    logger.warning(f"Питание: {message}")
                self.cache.update({'power': message})

        except Exception as e:
            logger.error(f"Ошибка при проверке параметра {parameter}: {e}")

    def start_monitoring(self) -> None:
        """
        Запускает фоновый поток мониторинга с периодическими проверками согласно `intervals`.
        Повторный вызов безопасен — если поток уже запущен, новый не создается.
        """
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            return
        self.stop_monitoring = False
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()

    def stop_monitoring_thread(self) -> None:
        """
        Останавливает фоновый поток мониторинга и ожидает его завершения.
        """
        self.stop_monitoring = True
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5)

    def get_status_report(self) -> Dict:
        """
        Получение полного отчета о состоянии

        Returns:
            Dict: Отчет о состоянии всех параметров
        """
        report = {
            'timestamp': self.get_device_time(),
            'system_info': self.get_system_info(),
            'parameters': {}
        }

        # Проверяем все параметры
        report['parameters']['network'] = self.check_local_network()
        report['parameters']['internet'] = self.check_internet()
        report['parameters']['cpu_temp'] = self.check_cpu_temperature()
        report['parameters']['disk_space'] = self.check_disk_space()
        report['parameters']['mssql'] = self.check_mssql_connection()
        report['parameters']['smb'] = self.check_smb_connection()
        report['parameters']['time'] = self.get_device_time()
        report['parameters']['camera'] = self.check_camera()
        report['parameters']['power'] = self.check_power_status()

        return report

    def save_report_to_file(self, filename: str = None):
        """
        Сохранение отчета в файл

        Args:
            filename (str): Имя файла (по умолчанию генерируется автоматически)
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"device_report_{timestamp}.json"

        try:
            report = self.get_status_report()
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            logger.info(f"Отчет сохранен в файл: {filename}")
        except Exception as e:
            logger.error(f"Ошибка при сохранении отчета: {e}")


'''
if __name__ == "__main__":
    conf = {
  "device": "tm",
  "config": {
    "cam": {
      "id": "ELP",
      "capabilities": {
        "MJPG": {
          "3840x1080": [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 60.0],
          "2560x720": [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 60.0],
          "1600x600": [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 60.0],
          "1280x480": [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 60.0],
          "640x240": [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 60.0]
        },
        "YUYV": {
          "3840x1080": [1.0],
          "2560x720": [5.0],
          "1600x600": [5.0, 10.0],
          "1280x480": [5.0, 10.0, 15.0],
          "640x240": [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 60.0]
        }
      },
      "params": {
        "default": {
          "index": 0,
          "format": "MJPG",
          "width": 1600,
          "height": 600,
          "fps": 30,
          "brightness": "0",
          "contrast": "0",
          "saturation": "64",
          "hue": "0",
          "gamma": "100",
          "gain": "110",
          "white_balance_temperature_auto": "1",
          "white_balance_temperature": "4600",
          "sharpness": "0",
          "exposure_auto": "3",
          "exposure_absolute": "156",
          "backlight_compensation": "80"
        },
        "current": {
          "index": 0,
          "format": "MJPG",
          "width": 1600,
          "height": 600,
          "fps": 30,
          "brightness": 0,
          "contrast": 0,
          "saturation": 64,
          "hue": 0,
          "gamma": 100,
          "gain": 110,
          "white_balance_temperature_auto": 1,
          "white_balance_temperature": 4600,
          "sharpness": 0,
          "exposure_auto": 3,
          "exposure_absolute": 157,
          "backlight_compensation": 80,
          "number": 0
        }
      }
    },
    "leds": {
      "ring": {
        "0": "2",
        "45": "3",
        "90": "5",
        "135": "4",
        "180": "6",
        "225": "7",
        "270": "8",
        "315": "9"
      },
      "cams": {
        "white": "25",
        "red": "27",
        "green": "26",
        "blue": "24",
        "ir": "23"
      }
    },
    "mode": {
      "manual": {
        "cam": {
          "fps": 60,
          "resolution": {
            "width": 1600,
            "height": 600
          }
        }
      },
      "auth": {
        "cam": {
          "fps": 60,
          "resolution": {
            "width": 3840,
            "height": 1080
          }
        }
      },
      "redness": {
        "cam": {
          "number": 0,
          "format": "MJPG",
          "fps": 30,
          "width": 3840,
          "height": 1080,
          "brightness": "0",
          "contrast": "0",
          "saturation": "64",
          "hue": "0",
          "gamma": "100",
          "gain": "110",
          "white_balance_temperature_auto": "1",
          "white_balance_temperature": "4600",
          "sharpness": "0",
          "exposure_auto": "3",
          "exposure_absolute": "156",
          "backlight_compensation": "80"
        }
      },
      "pupillometry": {
        "cam": {
          "number": 0,
          "format": "MJPG",
          "fps": 60,
          "width": 1600,
          "height": 600,
          "brightness": "0",
          "contrast": "0",
          "saturation": "64",
          "hue": "0",
          "gamma": "100",
          "gain": "110",
          "white_balance_temperature_auto": "1",
          "white_balance_temperature": "4600",
          "sharpness": "0",
          "exposure_auto": "3",
          "exposure_absolute": "156",
          "backlight_compensation": "80"
        }
      },
      "nystagmography": {
        "cam": {
          "number": 0,
          "format": "MJPG",
          "fps": 60,
          "width": 1600,
          "height": 600,
          "brightness": "0",
          "contrast": "0",
          "saturation": "64",
          "hue": "0",
          "gamma": "100",
          "gain": "110",
          "white_balance_temperature_auto": "1",
          "white_balance_temperature": "4600",
          "sharpness": "0",
          "exposure_auto": "3",
          "exposure_absolute": "156",
          "backlight_compensation": "80"
        }
      },
      "odg": {
        "cam": {
          "number": 0,
          "format": "MJPG",
          "fps": 60,
          "width": 1600,
          "height": 600,
          "brightness": "0",
          "contrast": "0",
          "saturation": "64",
          "hue": "0",
          "gamma": "100",
          "gain": "110",
          "white_balance_temperature_auto": "1",
          "white_balance_temperature": "4600",
          "sharpness": "0",
          "exposure_auto": "3",
          "exposure_absolute": "156",
          "backlight_compensation": "80"
        }
      }
    },
    "api": {
      "bd": {
        "enable": "true",
        "type": "pgsql",
        "mssql": {
          "dsn": "MSSQLSERVER2",
          "user": "hspptn",
          "password": "gKZdwC618y",
          "database": "Hsp"
        },
        "pgsql": {
          "host": "postgres81.1gb.ru",
          "port": "5432",
          "user": "xgb_macao",
          "password": "Z9-biXYTVMRB",
          "database": "xgb_macao"
        },
        "sqlite": {
          "database": "data.db"
        }
      },
      "share": {
        "enable": "true",
        "server": "192.168.1.150",
        "share": "Analise2",
        "username": "analise",
        "password": "Grozd2021"
      },
      "ftp": {
        "enable": "false",
        "host": "",
        "path": "",
        "username": "",
        "password": ""
      },
      "email": {
        "enable": "false",
        "host": "",
        "login": "",
        "password": ""
      },
      "tg": {
        "enable": "true",
        "token": ""
      }
    }
  }}
    # Пример использования
    checker = Checker(config=conf)
    # Комплексный тест всех функций
    report = checker.comprehensive_camera_test()

    print(f"Камеры на одной шине: {report['on_same_bus']}")
    print(f"Узкое место: {report['performance_analysis']['bottleneck']}")
    print(f"Падение FPS: {report['performance_analysis']['fps_drop']}")

    # Выводим информацию о системе
    print("=== ИНФОРМАЦИЯ О СИСТЕМЕ ===")
    system_info = checker.get_system_info()
    for key, value in system_info.items():
        print(f"{key}: {value}")

    print("\n=== СКАНИРОВАНИЕ WIFI ===")
    networks = checker.scan_wifi_networks()
    for i, network in enumerate(networks, 1):
        print(f"{i}. {network.get('ssid', 'Unknown')} - {network.get('security', 'Unknown')}")

    print("\n=== ЗАПУСК МОНИТОРИНГА ===")
    checker.start_monitoring()

    try:
        # Мониторинг работает 30 секунд
        time.sleep(30)
    except KeyboardInterrupt:
        print("\nОстановка мониторинга...")
    finally:
        checker.stop_monitoring_thread()

        print("\n=== ФИНАЛЬНЫЙ ОТЧЕТ ===")
        report = checker.get_status_report()
        print(json.dumps(report, ensure_ascii=False, indent=2))

        # Сохраняем отчет
        checker.save_report_to_file()
'''


# ============================================================================
# ПРИМЕРЫ ИСПОЛЬЗОВАНИЯ НОВОГО ФУНКЦИОНАЛА ТЕСТИРОВАНИЯ КАМЕР
# ============================================================================

"""
Пример 1: Получить топологию USB
---------------------------------
from device.checker import Checker

checker = Checker(config=your_config)
topology = checker.get_usb_topology()
print(topology)
# Вывод:
# {
#   'bus1': [
#     {'vendor_id': '046d', 'product_id': '081b', 'speed': 'USB 2.0 (480 Mbps)', ...}
#   ],
#   'bus3': [...]
# }


Пример 2: Проверить на какой шине подключены камеры
------------------------------------------------------
checker = Checker(config=your_config)
bus_mapping = checker.get_camera_usb_bus_mapping()
print(bus_mapping)
# Вывод: {0: 'bus1', 1: 'bus3'}

same_bus, info = checker.check_cameras_on_same_usb_bus()
print(f"Камеры на одной шине: {same_bus}")
# Вывод: Камеры на одной шине: False


Пример 3: Тест пропускной способности одной камеры
---------------------------------------------------
checker = Checker(config=your_config)
results = checker.test_single_camera_bandwidth(
    camera_index=0,
    duration=5.0,  # 5 секунд
    width=1280,
    height=720,
    fps=30
)
print(results)
# Вывод:
# {
#   'fps': 29.8,
#   'bandwidth_mbps': 295.0,
#   'bandwidth_mbytes_per_sec': 36.9,
#   'total_frames': 149,
#   'frame_size_bytes': 2764800
# }


Пример 4: Тест камер последовательно
-------------------------------------
checker = Checker(config=your_config)
results = checker.test_cameras_sequential(
    camera_indices=[0, 1],
    duration=5.0
)
print(results)
# Вывод:
# {
#   'camera_0': {'fps': 29.8, ...},
#   'camera_1': {'fps': 29.5, ...}
# }


Пример 5: Тест камер параллельно (настоящий тест конкуренции за шины)
-----------------------------------------------------------------------
checker = Checker(config=your_config)
results = checker.test_cameras_parallel(
    camera_indices=[0, 1],
    duration=5.0
)
print(results)
# Вывод:
# {
#   'camera_0': {'fps': 22.3, ...},  # FPS снизился из-за конкуренции
#   'camera_1': {'fps': 21.8, ...}    # FPS снизился из-за конкуренции
# }


Пример 6: Комплексный тест всех функций
------------------------------------------
checker = Checker(config=your_config)
report = checker.comprehensive_camera_test()
# Запускает все тесты:
# 1. Получение топологии USB
# 2. Проверка на какой шине камеры
# 3. Тест одной камеры
# 4. Тест камер последовательно
# 5. Тест камер параллельно
# 6. Анализ производительности

print(json.dumps(report, ensure_ascii=False, indent=2))

# Анализ результатов:
print(f"Камеры на одной шине: {report['on_same_bus']}")
print(f"Узкое место: {report['performance_analysis']['bottleneck']}")
print(f"Падение FPS при параллельном использовании: {report['performance_analysis']['fps_drop']}")
"""

