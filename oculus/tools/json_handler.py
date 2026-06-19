import json
import sqlite3
from typing import Dict, Any, Optional, Union
import os
import numpy as np


class JsonHandler:
    """
    Класс для работы с JSON объектами в Python 3.10.
    Поддерживает проверку корректности, сохранение в файлы и базу данных SQLite,
    чтение из файлов и базы данных.
    """
    
    def __init__(self, db_path: str = "data.db"):
        """
        Инициализация класса.
        
        Args:
            db_path (str): Путь к файлу базы данных SQLite
        """
        self.db_path = db_path
    
    def validate_dict_for_json(self, data: Dict[str, Any]) -> bool:
        """
        Проверяет корректность словаря для преобразования в JSON.
        
        Args:
            data (Dict[str, Any]): Словарь для проверки
            
        Returns:
            bool: True если словарь корректный, False в противном случае
        """
        try:
            # Пытаемся сериализовать словарь в JSON
            json.dumps(data, ensure_ascii=False)
            return True
        except (TypeError, ValueError, OverflowError):
            return False
    
    def validate_string_for_json(self, json_string: str) -> bool:
        """
        Проверяет корректность строки для преобразования в JSON.
        
        Args:
            json_string (str): Строка для проверки
            
        Returns:
            bool: True если строка корректная, False в противном случае
        """
        try:
            # Пытаемся десериализовать строку из JSON
            json.loads(json_string)
            return True
        except (json.JSONDecodeError, ValueError):
            return False

    def convert_np(self, obj):
        if isinstance(obj, dict):
            return {k: self.convert_np(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.convert_np(i) for i in obj]
        if isinstance(obj, tuple):
            return [self.convert_np(i) for i in obj]
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.uint8):
            return int(obj)
        if isinstance(obj, np.int32):
            return int(obj)
        if isinstance(obj, np.uint32):
            return int(obj)
        if isinstance(obj, np.float64):
            return float(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        else:
            return obj

    def dict_to_json(self, data: Dict[str, Any], indent: int = 4) -> str:
        """
        Преобразует словарь в JSON строку.
        
        Args:
            data (Dict[str, Any]): Словарь для преобразования
            indent (int): Отступ для форматирования JSON
            
        Returns:
            str: JSON строка
            
        Raises:
            TypeError: Если словарь содержит неподдерживаемые типы данных
        """
        if not self.validate_dict_for_json(data):
            print("Словарь содержит неподдерживаемые типы данных для JSON")
            #raise TypeError("Словарь содержит неподдерживаемые типы данных для JSON")
        
        return json.dumps(data, ensure_ascii=False, indent=indent)
    
    def save_json_to_file(self, data: Union[Dict[str, Any], str], file_path: str) -> None:
        """
        Сохраняет JSON в файл.
        
        Args:
            data (Union[Dict[str, Any], str]): Данные для сохранения (словарь)
            file_path (str): Путь к файлу для сохранения

        Raises:
            IOError: Если не удается записать файл
        """
        try:
            # преобразуем типы данных numpy в сериализуемые типы
            json_data = self.convert_np(data)
            # Записываем в файл
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f)

        except Exception as e:
            raise IOError(f"Ошибка при сохранении файла: {e}")
    
    def save_json_to_sqlite(self, data: Union[Dict[str, Any], str], table_name: str, 
                           uuid: str, patient_id: int, date_inspection: str) -> None:
        """
        Сохраняет JSON в базу данных SQLite.
        
        Args:
            data (Union[Dict[str, Any], str]): Данные для сохранения
            table_name (str): Имя таблицы
            uuid (str): UUID записи
            patient_id (int): ID пациента
            date_inspection (str): Дата осмотра
            
        Raises:
            TypeError: Если данные содержат неподдерживаемые типы
            sqlite3.Error: Если ошибка базы данных
        """
        try:
            # Преобразуем данные в JSON строку
            if isinstance(data, str):
                if not self.validate_dict_for_json(data):
                    raise TypeError("Некорректная JSON строка")
                json_string = data
            else:
                json_string = self.dict_to_json(data)
            
            # Подключаемся к базе данных
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Проверяем существование таблицы
            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    guid TEXT PRIMARY KEY,
                    patient_id INTEGER,
                    date_inspection TEXT,
                    result TEXT
                )
            """)
            
            # Вставляем или обновляем данные
            cursor.execute(f"""
                INSERT OR REPLACE INTO {table_name} 
                (guid, patient_id, date_inspection, result) 
                VALUES (?, ?, ?, ?)
            """, (uuid, patient_id, date_inspection, json_string))
            
            conn.commit()
            conn.close()
            
        except sqlite3.Error as e:
            raise sqlite3.Error(f"Ошибка базы данных: {e}")
    
    def read_json_from_sqlite(self, table_name: str, patient_id: int) -> Optional[Dict[str, Any]]:
        """
        Читает JSON из базы данных SQLite и преобразует в словарь.
        Если uuid не указан, возвращает данные с самой актуальной датой.

        Args:
            table_name (str): Имя таблицы
            uuid (str, optional): UUID записи. Если None, возвращает данные с самой свежей датой

        Returns:
            Optional[Dict[str, Any]]: Словарь с данными или None если запись не найдена

        Raises:
            sqlite3.Error: Если ошибка базы данных
            json.JSONDecodeError: Если данные в базе некорректные
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()


            # Получаем данные с самой актуальной датой
            # Преобразуем дату из формата DD-MM-YYYY в YYYY-MM-DD для правильной сортировки
            cursor.execute(f"""
                SELECT result FROM {table_name} WHERE patient_id = {patient_id}
                ORDER BY DATE(substr(date_inspection,7,4) || '-' || substr(date_inspection,4,2) || '-' || substr(date_inspection,1,2)) DESC
                LIMIT 1
            """)


            
            result = cursor.fetchone()
            conn.close()
            
            if result is None:
                return None
            
            # Преобразуем JSON строку в словарь
            json_data = result[0]
            if not self.validate_string_for_json(json_data):
                print("Некорректные JSON данные в базе")
                #raise json.JSONDecodeError("Некорректные JSON данные в базе")
            
            return json.loads(json_data)
            
        except sqlite3.Error as e:
            print(f"Ошибка базы данных: {e}")
            #raise sqlite3.Error(f"Ошибка базы данных: {e}")
    
    def json_to_dict(self, json_data: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        Преобразует JSON объект в словарь.
        
        Args:
            json_data (Union[str, Dict[str, Any]]): JSON данные (строка или словарь)
            
        Returns:
            Dict[str, Any]: Словарь с данными
            
        Raises:
            TypeError: Если передан неподдерживаемый тип
            json.JSONDecodeError: Если строка некорректная
        """
        if isinstance(json_data, dict):
            return json_data
        elif isinstance(json_data, str):
            if not self.validate_string_for_json(json_data):
                raise json.JSONDecodeError("Некорректная JSON строка")
            return json.loads(json_data)
        else:
            raise TypeError("Поддерживаются только строки и словари")
    
    def read_json_from_file(self, file_path: str) -> Dict[str, Any]:
        """
        Читает JSON из файла и преобразует в словарь.
        
        Args:
            file_path (str): Путь к файлу
            
        Returns:
            Dict[str, Any]: Словарь с данными
            
        Raises:
            FileNotFoundError: Если файл не найден
            json.JSONDecodeError: Если файл содержит некорректный JSON
            IOError: Если ошибка чтения файла
        """
        try:
            if not os.path.exists(file_path):
                print(f"Файл не найден: {file_path}")
                #raise FileNotFoundError(f"Файл не найден: {file_path}")
            
            with open(file_path, 'r', encoding='utf-8') as f:
                json_string = f.read()
            
            if not self.validate_string_for_json(json_string):
                print("Файл содержит некорректный JSON")
                #raise json.JSONDecodeError("Файл содержит некорректный JSON")
            
            return json.loads(json_string)
            
        except Exception as e:
            if isinstance(e, (FileNotFoundError, json.JSONDecodeError)):
                return None
            print(f"Ошибка при чтении файла: {e}")
            return None
            #raise IOError(f"Ошибка при чтении файла: {e}")
    
    def get_all_records_from_sqlite(self, table_name: str) -> list:
        """
        Получает все записи из таблицы SQLite.
        
        Args:
            table_name (str): Имя таблицы
            
        Returns:
            list: Список словарей с данными
            
        Raises:
            sqlite3.Error: Если ошибка базы данных
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(f"SELECT * FROM {table_name}")
            records = cursor.fetchall()
            conn.close()
            
            # Получаем названия колонок
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = [col[1] for col in cursor.fetchall()]
            conn.close()
            
            # Преобразуем в список словарей
            result = []
            for record in records:
                record_dict = dict(zip(columns, record))
                # Преобразуем поле result из JSON строки в словарь
                if 'result' in record_dict and record_dict['result']:
                    try:
                        record_dict['result'] = json.loads(record_dict['result'])
                    except json.JSONDecodeError:
                        # Если не удается распарсить JSON, оставляем как строку
                        pass
                result.append(record_dict)
            
            return result
            
        except sqlite3.Error as e:
            raise sqlite3.Error(f"Ошибка базы данных: {e}")

'''
# Пример использования класса
if __name__ == "__main__":
    # Создаем экземпляр класса
    handler = JsonHandler("data.db")
    
    # Тестируем функционал
    print("=== Тестирование JSONHandler ===")
    
    # 1. Проверка словаря
    test_dict = {"name": "test", "value": 123, "nested": {"key": "value"}}
    print(f"1. Словарь корректный: {handler.validate_dict_for_json(test_dict)}")
    
    # 2. Проверка строки
    test_json_string = '{"name": "test", "value": 123}'
    print(f"2. JSON строка корректная: {handler.validate_string_for_json(test_json_string)}")
    
    # 3. Преобразование словаря в JSON
    json_string = handler.dict_to_json(test_dict)
    print(f"3. JSON строка: {json_string[:50]}...")
    
    # 4. Сохранение в файл
    handler.save_json_to_file(test_dict, "test_output.json")
    print("4. JSON сохранен в файл test_output.json")
    
    # 5. Чтение из файла
    try:
        data_from_file = handler.read_json_from_file("data.json")
        print(f"5. Прочитано из data.json: {len(str(data_from_file))} символов")
    except Exception as e:
        print(f"5. Ошибка чтения data.json: {e}")
    
    # 6. Сохранение в базу данных
    try:
        handler.save_json_to_sqlite(test_dict, "inspections", "test-uuid-123", 1, "2024-01-01")
        print("6. JSON сохранен в базу данных")
    except Exception as e:
        print(f"6. Ошибка сохранения в БД: {e}")
    
    # 7. Чтение из базы данных
    try:
        data_from_db = handler.read_json_from_sqlite("inspections", "test-uuid-123")
        print(f"7. Прочитано из БД: {data_from_db}")
    except Exception as e:
        print(f"7. Ошибка чтения из БД: {e}")
    
    # 8. Получение всех записей
    try:
        all_records = handler.get_all_records_from_sqlite("inspections")
        print(f"8. Всего записей в таблице inspections: {len(all_records)}")
    except Exception as e:
        print(f"8. Ошибка получения записей: {e}")
    
    print("=== Тестирование завершено ===") 
'''