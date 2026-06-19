import os
import json
import re
from collections import defaultdict, Counter
from pathlib import Path


class FolderAnalyzer:
    def __init__(self, root_path):
        """
        Инициализация анализатора папок

        Args:
            root_path (str): Путь к корневой папке для анализа
        """
        self.path = root_path
        self.root_path = Path(root_path)
        self.max_depth = 0
        self.folders_by_level = defaultdict(int)
        self.total_folders = 0
        self.pattern_folders_by_level = defaultdict(int)
        self.total_pattern_folders = 0
        self.files_by_folder = defaultdict(int)
        self.files_by_level = defaultdict(int)
        self.total_files = 0
        self.size_by_folder = defaultdict(float)
        self.total_size = 0
        self.extensions_by_folder = defaultdict(set)
        self.all_extensions = set()
        self.pattern_extensions_by_folder = defaultdict(int)
        self.total_pattern_extensions = 0
        self.duplicate_files = Counter()
        self.pattern_files_by_folder = defaultdict(int)
        self.total_pattern_files = 0

    def analyze(self, folder_pattern=None, extension_pattern=None, filename_pattern=None):
        """
        Выполняет анализ папок

        Args:
            folder_pattern (str, optional): Регулярное выражение для фильтрации папок
            extension_pattern (str, optional): Регулярное выражение для фильтрации расширений
            filename_pattern (str, optional): Регулярное выражение для фильтрации имен файлов
        """
        self._analyze_folder(self.root_path, 0, folder_pattern, extension_pattern, filename_pattern)
        self._find_duplicate_files()

    def _analyze_folder(self, folder_path, depth, folder_pattern, extension_pattern, filename_pattern):
        """
        Рекурсивный анализ папки

        Args:
            folder_path (Path): Путь к текущей папке
            depth (int): Текущая глубина
            folder_pattern (str, optional): Шаблон для фильтрации папок
            extension_pattern (str, optional): Шаблон для фильтрации расширений
            filename_pattern (str, optional): Шаблон для фильтрации имен файлов
        """
        # Обновляем максимальную глубину
        self.max_depth = max(self.max_depth, depth)

        # Подсчитываем папки на текущем уровне
        self.folders_by_level[depth] += 1
        self.total_folders += 1

        # Проверяем, соответствует ли имя папки шаблону
        if folder_pattern and re.search(folder_pattern, folder_path.name):
            self.pattern_folders_by_level[depth] += 1
            self.total_pattern_folders += 1

        # Счетчики для текущей папки
        folder_files_count = 0
        folder_size_mb = 0
        folder_extensions = set()
        folder_pattern_extensions = 0
        folder_pattern_files = 0

        try:
            # Анализируем содержимое папки
            for item in folder_path.iterdir():
                if item.is_file():
                    # Подсчет файлов
                    folder_files_count += 1
                    self.files_by_level[depth] += 1
                    self.total_files += 1

                    # Размер файла в МБ
                    file_size_mb = item.stat().st_size / (1024 * 1024)
                    folder_size_mb += file_size_mb

                    # Расширение файла
                    extension = item.suffix.lower()
                    if extension:
                        folder_extensions.add(extension)
                        self.all_extensions.add(extension)

                        # Проверка расширения по шаблону
                        if extension_pattern and re.search(extension_pattern, extension):
                            folder_pattern_extensions += 1
                            self.total_pattern_extensions += 1

                    # Имя файла для поиска дубликатов и проверки по шаблону
                    filename = item.name
                    self.duplicate_files[filename] += 1

                    # Проверка имени файла по шаблону
                    if filename_pattern and re.search(filename_pattern, filename):
                        folder_pattern_files += 1
                        self.total_pattern_files += 1

                elif item.is_dir():
                    # Рекурсивный обход подпапок
                    self._analyze_folder(item, depth + 1, folder_pattern, extension_pattern, filename_pattern)

        except PermissionError:
            print(f"Отказано в доступе к {folder_path}")
        except Exception as e:
            print(f"Ошибка при обработке {folder_path}: {e}")

        # Сохраняем статистику по текущей папке
        folder_str = str(folder_path)
        self.files_by_folder[folder_str] = folder_files_count
        self.size_by_folder[folder_str] = folder_size_mb
        self.extensions_by_folder[folder_str] = folder_extensions
        self.pattern_extensions_by_folder[folder_str] = folder_pattern_extensions
        self.pattern_files_by_folder[folder_str] = folder_pattern_files

    def _find_duplicate_files(self):
        """Определяет файлы с одинаковыми именами"""
        # Удаляем из счетчика файлы, встречающиеся только один раз
        for filename, count in list(self.duplicate_files.items()):
            if count <= 1:
                del self.duplicate_files[filename]

    def get_results(self):
        """
        Возвращает результаты анализа в формате JSON

        Returns:
            str: JSON-строка с результатами анализа
        """
        results = {
            "root_path": self.path,
            "max_depth": self.max_depth,
            "folders_count": {
                "by_level": {str(level): count for level, count in self.folders_by_level.items()},
                "total": self.total_folders
            },
            "pattern_folders_count": {
                "by_level": {str(level): count for level, count in self.pattern_folders_by_level.items()},
                "total": self.total_pattern_folders
            },
            "files_count": {
                "by_folder": {folder: count for folder, count in self.files_by_folder.items()},
                "by_level": {str(level): count for level, count in self.files_by_level.items()},
                "total": self.total_files
            },
            "files_size_mb": {
                "by_folder": {folder: round(size, 2) for folder, size in self.size_by_folder.items()},
                "total": round(sum(self.size_by_folder.values()), 2)
            },
            "extensions": {
                "by_folder": {folder: list(exts) for folder, exts in self.extensions_by_folder.items()},
                "unique_count": len(self.all_extensions),
                "all": list(self.all_extensions)
            },
            "pattern_extensions": {
                "by_folder": {folder: count for folder, count in self.pattern_extensions_by_folder.items()},
                "total": self.total_pattern_extensions
            },
            "duplicate_files": {
                "count": len(self.duplicate_files),
                "files": {filename: count for filename, count in self.duplicate_files.items()}
            },
            "pattern_files": {
                "by_folder": {folder: count for folder, count in self.pattern_files_by_folder.items()},
                "total": self.total_pattern_files
            }
        }

        return results

    def get_results_json(self):
        return json.dumps(self.get_results(), ensure_ascii=False, indent=2)

    def print_results(self):
        """Выводит результаты анализа в консоль"""
        print(self.get_results_json())

'''
# Пример использования
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Анализатор структуры папок")
    parser.add_argument("path", help="Путь к папке для анализа")
    parser.add_argument("--folder-pattern", help="Регулярное выражение для фильтрации папок")
    parser.add_argument("--ext-pattern", help="Регулярное выражение для фильтрации расширений")
    parser.add_argument("--file-pattern", help="Регулярное выражение для фильтрации имен файлов")
    parser.add_argument("--output", help="Путь к файлу для сохранения результатов")

    args = parser.parse_args()

    analyzer = FolderAnalyzer(args.path)
    analyzer.analyze(args.folder_pattern, args.ext_pattern, args.file_pattern)

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(analyzer.get_results_json())
    else:
        analyzer.print_results()
'''