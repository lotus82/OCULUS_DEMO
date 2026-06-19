import os
import cv2
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union


class Dataset:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Dataset.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        # Для Singleton: инициализируем только при первом вызове
        if not hasattr(self, '_initialized'):
            # Путь по умолчанию
            default_path = kwargs.get('path', 'data/datasets')
            # Преобразуем относительный путь в абсолютный
            if not os.path.isabs(default_path):
                # Пробуем найти путь относительно текущей рабочей директории
                if os.path.exists(default_path):
                    self.path = os.path.abspath(default_path)
                else:
                    # Пробуем найти относительно корня проекта (где находится этот файл)
                    current_file_dir = os.path.dirname(os.path.abspath(__file__))
                    # Поднимаемся на 2 уровня вверх от modes/dataset/ до oculus/
                    project_root = os.path.dirname(os.path.dirname(current_file_dir))
                    potential_path = os.path.join(project_root, default_path)
                    if os.path.exists(potential_path):
                        self.path = potential_path
                    else:
                        # Если путь не существует, используем абсолютный путь
                        self.path = os.path.abspath(default_path)
            else:
                self.path = default_path
            
            # Создаем директорию, если её нет
            if not os.path.exists(self.path):
                try:
                    os.makedirs(self.path, exist_ok=True)
                except (OSError, PermissionError):
                    pass
            
            self.names = []
            self.current_name = ''
            self.current_tree = None
            self.current_params = {
                "cam": kwargs.get('cam_params', {}),
                "file": {
                    "prefix": "",
                    "suffix": "",
                    "pattern": "",
                    "extension_image": "png",
                    "extension_video": "avi",
                    "duration_video": 0.0
                },
                "data": {
                    "format": "json"
                }
            }
            self.current_status = {
                "count_videos": 0,
                "count_images": 0,
                "count_data": 0,
                "size": 0.0
            }
            self._initialized = True
        # Обновляем путь и параметры камеры при повторном вызове
        else:
            if 'path' in kwargs:
                self.path = kwargs['path']
            if 'cam_params' in kwargs:
                self.current_params["cam"] = kwargs['cam_params']

    def get_names(self):
        """
        Получить все имена папок (первого уровня) в self.path
        """
        self.names = []
        if not os.path.exists(self.path):
            return self.names
        
        try:
            for item in os.listdir(self.path):
                item_path = os.path.join(self.path, item)
                if os.path.isdir(item_path):
                    self.names.append(item)
        except PermissionError:
            pass
        
        return self.names

    def get_tree(self, folder: str) -> Dict:
        """
        Получение дерева папок и файлов для указанной папки
        Возвращает структуру для отображения в консоли и построения интерактивной таблицы
        """
        tree = {
            "name": os.path.basename(folder) if folder else "",
            "path": folder,
            "type": "folder",
            "children": []
        }
        
        if not os.path.exists(folder) or not os.path.isdir(folder):
            return tree
        
        try:
            items = sorted(os.listdir(folder))
            for item in items:
                item_path = os.path.join(folder, item)
                if os.path.isdir(item_path):
                    tree["children"].append(self._build_tree_node(item_path))
                else:
                    tree["children"].append({
                        "name": item,
                        "path": item_path,
                        "type": "file",
                        "size": os.path.getsize(item_path) if os.path.exists(item_path) else 0,
                        "extension": os.path.splitext(item)[1].lower()
                    })
        except PermissionError:
            pass

        return tree

    def get_tree_string(self, folder: str) -> str:
        """
        Представление дерева каталогов и файлов в текстовом виде для отображения в консоли
        Формат: дерево с отступами, прямыми слешами и дефисами
        """
        tree = self.get_tree(folder)
        if not tree or not tree.get("children"):
            # Если папка пустая, возвращаем только имя папки
            if tree:
                return tree["name"] + "/\n(пусто)"
            return ''
        
        lines = []
        # Добавляем корневую папку
        root_name = tree["name"] + "/" if tree["name"] else os.path.basename(folder) + "/"
        lines.append(root_name)
        
        # Обрабатываем дочерние элементы
        children = tree["children"]
        for i, child in enumerate(children):
            is_last = (i == len(children) - 1)
            self._build_tree_string_recursive(child, lines, '', is_last)
        
        return '\n'.join(lines)
    
    def _build_tree_string_recursive(self, node: Dict, lines: List[str], prefix: str, is_last: bool):
        """
        Рекурсивное построение текстового представления дерева
        """
        # Определяем символы для текущего узла
        connector = "└─ " if is_last else "├─ "
        
        if node["type"] == "folder":
            name = node["name"] + "/"
        else:
            name = node["name"]
            # Можно добавить размер файла для информации
            if node.get("size", 0) > 0:
                size_mb = node["size"] / (1024 * 1024)
                if size_mb >= 1:
                    name += f" ({size_mb:.2f} МБ)"
                else:
                    size_kb = node["size"] / 1024
                    name += f" ({size_kb:.2f} КБ)"
        
        # Добавляем текущий узел
        lines.append(prefix + connector + name)
        
        # Обновляем префикс для дочерних элементов
        if node["type"] == "folder" and node.get("children"):
            children = node["children"]
            for i, child in enumerate(children):
                is_last_child = (i == len(children) - 1)
                # Определяем префикс для дочерних элементов
                if is_last:
                    child_prefix = prefix + "   "
                else:
                    child_prefix = prefix + "│  "
                
                self._build_tree_string_recursive(child, lines, child_prefix, is_last_child)

    def _build_tree_node(self, folder_path: str) -> Dict:
        """Рекурсивное построение узла дерева"""
        node = {
            "name": os.path.basename(folder_path),
            "path": folder_path,
            "type": "folder",
            "children": []
        }
        
        try:
            items = sorted(os.listdir(folder_path))
            for item in items:
                item_path = os.path.join(folder_path, item)
                if os.path.isdir(item_path):
                    node["children"].append(self._build_tree_node(item_path))
                else:
                    node["children"].append({
                        "name": item,
                        "path": item_path,
                        "type": "file",
                        "size": os.path.getsize(item_path) if os.path.exists(item_path) else 0,
                        "extension": os.path.splitext(item)[1].lower()
                    })
        except PermissionError:
            pass
        
        return node

    def get_size(self, folder: str) -> float:
        """
        Получение размера всего содержимого указанной папки (в Мб)
        """
        total_size = 0
        
        if not os.path.exists(folder):
            return 0.0
        
        try:
            for dirpath, dirnames, filenames in os.walk(folder):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    try:
                        total_size += os.path.getsize(filepath)
                    except (OSError, PermissionError):
                        pass
        except PermissionError:
            pass
        
        # Конвертируем байты в мегабайты
        return round(total_size / (1024 * 1024), 2)

    def get_count(self, data_type: str, folder: Optional[str] = None) -> int:
        """
        Получение количества изображений, видео или данных
        data_type: 'images', 'videos', 'data' или 'all'
        folder: путь к папке датасета (если None, используется текущая)
        """
        if folder is None:
            if not self.current_name:
                return 0
            folder = os.path.join(self.path, self.current_name)
        
        if not os.path.exists(folder):
            return 0
        
        count = 0
        image_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif'}
        video_extensions = {'.avi', '.mp4', '.mov', '.mkv', '.wmv', '.flv'}
        data_extensions = {'.json', '.xml', '.txt', '.csv'}
        
        try:
            for dirpath, dirnames, filenames in os.walk(folder):
                for filename in filenames:
                    ext = os.path.splitext(filename)[1].lower()
                    
                    if data_type == 'images' and ext in image_extensions:
                        count += 1
                    elif data_type == 'videos' and ext in video_extensions:
                        count += 1
                    elif data_type == 'data' and ext in data_extensions:
                        count += 1
                    elif data_type == 'all':
                        if ext in image_extensions or ext in video_extensions or ext in data_extensions:
                            count += 1
        except PermissionError:
            pass
        
        return count

    def refresh_status(self):
        """
        Обновляет статистику текущего датасета без изменения имени.
        """
        if not self.current_name:
            return
        
        dataset_path = os.path.join(self.path, self.current_name)
        if os.path.exists(dataset_path):
            self.current_status = {
                "count_videos": self.get_count('videos', dataset_path),
                "count_images": self.get_count('images', dataset_path),
                "count_data": self.get_count('data', dataset_path),
                "size": self.get_size(dataset_path)
            }

    def get_info(self) -> Dict:
        """
        Возвращает сводную информацию о текущем датасете.

        Формат:
            {
                "name": <str>,             # имя текущего датасета
                "path": <str>,             # путь к текущему датасету (или None, если не выбран)
                "params": <dict>,          # параметры current_params
                "status": <dict>           # статистика current_status
            }
        """
        # Имя датасета может быть пустым, если он ещё не выбран
        name = self.current_name or None

        # Путь к текущему датасету
        dataset_path = None
        if name:
            dataset_path = os.path.join(self.path, name)

        info = {
            "name": name,
            "path": dataset_path,
            "params": self.current_params.copy(),
            "status": self.current_status.copy(),
        }

        return info

    def set_filename_pattern(self, prefix: str = "", suffix: str = "", 
                            include_datetime: bool = True, datetime_format: str = "%Y%m%d_%H%M%S"):
        """
        Формирование шаблона именования файлов для набора датасета
        Например: "преффикс_дата-время_суффикс.расширение"
        """
        pattern_parts = []
        
        if prefix:
            pattern_parts.append(prefix)
        
        if include_datetime:
            pattern_parts.append(f"{{datetime:{datetime_format}}}")
        
        if suffix:
            pattern_parts.append(suffix)
        
        pattern = "_".join(pattern_parts) if pattern_parts else "{datetime:%Y%m%d_%H%M%S}"
        
        self.current_params["file"]["prefix"] = prefix
        self.current_params["file"]["suffix"] = suffix
        self.current_params["file"]["pattern"] = pattern
        
        return pattern

    def generate_filename(self, extension: str, custom_datetime: Optional[datetime] = None) -> str:
        """
        Генерация имени файла по установленному паттерну
        """
        if custom_datetime is None:
            custom_datetime = datetime.now()
        
        pattern = self.current_params["file"]["pattern"]
        
        # Заменяем {datetime:format} на фактическую дату-время
        import re
        datetime_pattern = r'\{datetime:([^}]+)\}'
        if re.search(datetime_pattern, pattern):
            dt_str = custom_datetime.strftime(re.search(datetime_pattern, pattern).group(1))
            filename = re.sub(datetime_pattern, dt_str, pattern)
        else:
            # Если паттерн не содержит datetime, добавляем его
            dt_str = custom_datetime.strftime("%Y%m%d_%H%M%S")
            if pattern:
                filename = f"{pattern}_{dt_str}"
            else:
                filename = dt_str
        
        if not filename:
            filename = custom_datetime.strftime("%Y%m%d_%H%M%S")
        
        return f"{filename}.{extension}"

    def generate_dataset_filename(self, eye: str, extension: str = 'png') -> str:
        """
        Генерация имени файла для датасета по паттерну: имя-датасета_префикс_глаз(left/right)_суфикс(номер)
        Автоматически определяет следующий номер для данного глаза.
        
        Args:
            eye: 'left' или 'right'
            extension: расширение файла (по умолчанию 'png')
        
        Returns:
            Имя файла с расширением
        """
        if not self.current_name:
            # Если датасет не выбран, используем стандартное имя
            return f"unknown_{eye}_1.{extension}"
        
        # Нормализуем eye (left/right)
        eye_normalized = 'left' if eye.lower() in ['left', 'l', 'os'] else 'right'
        
        # Получаем префикс и суффикс из параметров
        prefix = self.current_params["file"].get("prefix", "")
        suffix_base = self.current_params["file"].get("suffix", "")
        
        # Формируем базовое имя без номера
        parts = [self.current_name]
        if prefix:
            parts.append(prefix)
        parts.append(eye_normalized)
        if suffix_base:
            parts.append(suffix_base)
        
        base_name = "_".join(parts)
        
        # Путь к папке images
        images_folder = os.path.join(self.path, self.current_name, "images")
        
        # Проверяем существующие файлы для данного глаза
        max_number = 0
        if os.path.exists(images_folder):
            import re
            # Паттерн для поиска файлов: базовое_имя_номер.расширение
            pattern = re.compile(rf'^{re.escape(base_name)}_(\d+)\.{re.escape(extension)}$')
            
            for filename in os.listdir(images_folder):
                match = pattern.match(filename)
                if match:
                    number = int(match.group(1))
                    if number > max_number:
                        max_number = number
        
        # Увеличиваем номер на 1
        next_number = max_number + 1
        
        # Формируем итоговое имя файла
        filename = f"{base_name}_{next_number}.{extension}"
        
        return filename

    def generate_dataset_video_filename(self, eye: str, extension: str = 'mp4') -> str:
        """
        Генерация имени видео файла для датасета по паттерну: имя-датасета_префикс_глаз(left/right)_суфикс(номер)
        Автоматически определяет следующий номер для данного глаза.
        
        Args:
            eye: 'left' или 'right'
            extension: расширение файла (по умолчанию 'mp4')
        
        Returns:
            Имя файла с расширением
        """
        if not self.current_name:
            # Если датасет не выбран, используем стандартное имя
            return f"unknown_{eye}_1.{extension}"
        
        # Нормализуем eye (left/right)
        eye_normalized = 'left' if eye.lower() in ['left', 'l', 'os'] else 'right'
        
        # Получаем префикс и суффикс из параметров
        prefix = self.current_params["file"].get("prefix", "")
        suffix_base = self.current_params["file"].get("suffix", "")
        
        # Формируем базовое имя без номера
        parts = [self.current_name]
        if prefix:
            parts.append(prefix)
        parts.append(eye_normalized)
        if suffix_base:
            parts.append(suffix_base)
        
        base_name = "_".join(parts)
        
        # Путь к папке videos
        videos_folder = os.path.join(self.path, self.current_name, "videos")
        
        # Проверяем существующие файлы для данного глаза
        max_number = 0
        if os.path.exists(videos_folder):
            import re
            # Паттерн для поиска файлов: базовое_имя_номер.расширение
            pattern = re.compile(rf'^{re.escape(base_name)}_(\d+)\.{re.escape(extension)}$')
            
            for filename in os.listdir(videos_folder):
                match = pattern.match(filename)
                if match:
                    number = int(match.group(1))
                    if number > max_number:
                        max_number = number
        
        # Увеличиваем номер на 1
        next_number = max_number + 1
        
        # Формируем итоговое имя файла
        filename = f"{base_name}_{next_number}.{extension}"
        
        return filename

    def reframing(self, video_path: str, output_folder: Optional[str] = None, 
                  fps: Optional[float] = None, frame_interval: int = 1) -> List[str]:
        """
        Раскадровка видеофайла, сохранение кадров в виде отдельных изображений
        video_path: путь к видеофайлу
        output_folder: папка для сохранения кадров (если None, используется папка датасета)
        fps: частота кадров для извлечения (если None, извлекаются все кадры с интервалом frame_interval)
        frame_interval: интервал между кадрами (1 = каждый кадр, 2 = каждый второй и т.д.)
        """
        if not os.path.exists(video_path):
            return []
        
        if output_folder is None:
            if not self.current_name:
                return []
            output_folder = os.path.join(self.path, self.current_name, "frames")
        else:
            output_folder = os.path.join(output_folder, "frames")
        
        os.makedirs(output_folder, exist_ok=True)
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return []
        
        video_fps = cap.get(cv2.CAP_PROP_FPS)
        if fps is None:
            fps = video_fps
        
        frame_count = 0
        saved_frames = []
        frame_number = 0
        
        extension = self.current_params["file"]["extension_image"]
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Извлекаем кадры с учетом интервала
            if frame_count % frame_interval == 0:
                # Если указана частота, вычисляем нужные кадры
                if fps < video_fps:
                    target_frame = int(frame_number * (video_fps / fps))
                    if frame_count < target_frame:
                        frame_count += 1
                        continue
                
                filename = self.generate_filename(extension)
                filepath = os.path.join(output_folder, filename)
                
                # Если файл уже существует, добавляем номер
                counter = 1
                base_filepath = filepath
                while os.path.exists(filepath):
                    name, ext = os.path.splitext(base_filepath)
                    filepath = f"{name}_{counter}{ext}"
                    counter += 1
                
                cv2.imwrite(filepath, frame)
                saved_frames.append(filepath)
                frame_number += 1
            
            frame_count += 1
        
        cap.release()
        return saved_frames

    def add_dataset(self, name: str) -> bool:
        """
        Добавление нового датасета
        """
        if not name or not name.strip():
            return False
        
        dataset_path = os.path.join(self.path, name.strip())
        
        if os.path.exists(dataset_path):
            return False
        
        try:
            os.makedirs(dataset_path, exist_ok=True)
            # Создаем стандартные подпапки
            os.makedirs(os.path.join(dataset_path, "images"), exist_ok=True)
            os.makedirs(os.path.join(dataset_path, "videos"), exist_ok=True)
            os.makedirs(os.path.join(dataset_path, "data"), exist_ok=True)
            os.makedirs(os.path.join(dataset_path, "frames"), exist_ok=True)
            
            # Обновляем список имен
            self.get_names()
            return True
        except (OSError, PermissionError):
            return False

    def delete_dataset(self, name: str) -> bool:
        """
        Удаление датасета
        """
        if not name:
            return False
        
        dataset_path = os.path.join(self.path, name)
        
        if not os.path.exists(dataset_path):
            return False
        
        try:
            import shutil
            shutil.rmtree(dataset_path)
            
            # Обновляем список имен
            self.get_names()
            
            # Если удаляемый датасет был текущим, сбрасываем текущее имя
            if self.current_name == name:
                self.current_name = ''
                self.current_tree = None
                self.current_status = {
                    "count_videos": 0,
                    "count_images": 0,
                    "count_data": 0,
                    "size": 0.0
                }
            
            return True
        except (OSError, PermissionError, shutil.Error):
            return False

    def rename_dataset(self, old_name: str, new_name: str) -> bool:
        """
        Переименование датасета
        """
        if not old_name or not new_name or not new_name.strip():
            return False
        
        old_path = os.path.join(self.path, old_name)
        new_path = os.path.join(self.path, new_name.strip())
        
        if not os.path.exists(old_path) or os.path.exists(new_path):
            return False
        
        try:
            os.rename(old_path, new_path)
            
            # Обновляем список имен
            self.get_names()
            
            # Если переименованный датасет был текущим, обновляем текущее имя
            if self.current_name == old_name:
                self.current_name = new_name.strip()
            
            return True
        except (OSError, PermissionError):
            return False

    def edit_dataset(self, dataset_name: str, new_pattern: Optional[str] = None,
                    prefix: Optional[str] = None, suffix: Optional[str] = None) -> bool:
        """
        Редактирование датасета: переименование содержимого в соответствии с новым паттерном
        """
        dataset_path = os.path.join(self.path, dataset_name)
        
        if not os.path.exists(dataset_path):
            return False
        
        # Устанавливаем новый паттерн, если указан
        if new_pattern:
            self.current_params["file"]["pattern"] = new_pattern
        elif prefix is not None or suffix is not None:
            current_prefix = prefix if prefix is not None else self.current_params["file"]["prefix"]
            current_suffix = suffix if suffix is not None else self.current_params["file"]["suffix"]
            self.set_filename_pattern(prefix=current_prefix, suffix=current_suffix)
        
        # Переименовываем файлы в датасете
        try:
            self._rename_files_in_folder(dataset_path)
            return True
        except Exception:
            return False

    def _rename_files_in_folder(self, folder: str):
        """
        Рекурсивное переименование файлов в папке по установленному паттерну
        """
        for dirpath, dirnames, filenames in os.walk(folder):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                
                # Получаем расширение файла
                name, ext = os.path.splitext(filename)
                ext = ext.lstrip('.')
                
                # Генерируем новое имя
                # Используем время модификации файла для генерации datetime
                mtime = os.path.getmtime(filepath)
                file_datetime = datetime.fromtimestamp(mtime)
                new_filename = self.generate_filename(ext, custom_datetime=file_datetime)
                new_filepath = os.path.join(dirpath, new_filename)
                
                # Переименовываем только если имя изменилось
                if filename != new_filename and not os.path.exists(new_filepath):
                    try:
                        os.rename(filepath, new_filepath)
                    except (OSError, PermissionError):
                        pass

    def set_current_dataset(self, name: str) -> bool:
        """
        Установка текущего датасета и обновление статистики
        """
        dataset_path = os.path.join(self.path, name)
        
        if not os.path.exists(dataset_path):
            return False
        
        self.current_name = name
        self.current_tree = self.get_tree(dataset_path)
        
        # Устанавливаем паттерн по умолчанию, если он не установлен
        if not self.current_params["file"].get("prefix") and not self.current_params["file"].get("suffix"):
            # Паттерн по умолчанию: имя-датасета_префикс_глаз(left/right)_суфикс(номер)
            # Префикс и суффикс пустые по умолчанию, но паттерн будет работать
            if not self.current_params["file"].get("pattern"):
                self.current_params["file"]["pattern"] = ""
        
        # Обновляем статистику
        self.current_status = {
            "count_videos": self.get_count('videos', dataset_path),
            "count_images": self.get_count('images', dataset_path),
            "count_data": self.get_count('data', dataset_path),
            "size": self.get_size(dataset_path)
        }
        
        return True

    def save_image(self, image: cv2.Mat, dataset_name: Optional[str] = None) -> Optional[str]:
        """
        Сохранение изображения в датасет
        """
        if dataset_name is None:
            dataset_name = self.current_name
        
        if not dataset_name:
            return None
        
        dataset_path = os.path.join(self.path, dataset_name, "images")
        os.makedirs(dataset_path, exist_ok=True)
        
        filename = self.generate_filename(self.current_params["file"]["extension_image"])
        filepath = os.path.join(dataset_path, filename)
        
        # Если файл уже существует, добавляем номер
        counter = 1
        base_filepath = filepath
        while os.path.exists(filepath):
            name, ext = os.path.splitext(base_filepath)
            filepath = f"{name}_{counter}{ext}"
            counter += 1
        
        if cv2.imwrite(filepath, image):
            return filepath
        return None

    def save_video(self, video_path: str, dataset_name: Optional[str] = None) -> Optional[str]:
        """
        Копирование видеофайла в датасет
        """
        if dataset_name is None:
            dataset_name = self.current_name
        
        if not dataset_name or not os.path.exists(video_path):
            return None
        
        dataset_path = os.path.join(self.path, dataset_name, "videos")
        os.makedirs(dataset_path, exist_ok=True)
        
        filename = self.generate_filename(self.current_params["file"]["extension_video"])
        filepath = os.path.join(dataset_path, filename)
        
        # Если файл уже существует, добавляем номер
        counter = 1
        base_filepath = filepath
        while os.path.exists(filepath):
            name, ext = os.path.splitext(base_filepath)
            filepath = f"{name}_{counter}{ext}"
            counter += 1
        
        try:
            import shutil
            shutil.copy2(video_path, filepath)
            return filepath
        except (OSError, PermissionError, shutil.Error):
            return None

    def save_annotation(self, annotation_data: Dict, image_filename: str, 
                       dataset_name: Optional[str] = None) -> Optional[str]:
        """
        Сохранение данных аннотации для изображения
        """
        if dataset_name is None:
            dataset_name = self.current_name
        
        if not dataset_name:
            return None
        
        dataset_path = os.path.join(self.path, dataset_name, "data")
        os.makedirs(dataset_path, exist_ok=True)
        
        # Имя файла аннотации соответствует имени изображения
        annotation_filename = os.path.splitext(image_filename)[0] + ".json"
        filepath = os.path.join(dataset_path, annotation_filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(annotation_data, f, ensure_ascii=False, indent=2)
            return filepath
        except (OSError, PermissionError, json.JSONDecodeError):
            return None



#ds =  Dataset(path=os.path.dirname(os.path.abspath(__file__)))
#size = ds.get_size(ds.path)
#tree = ds.get_tree_string(ds.path)
#print(tree)