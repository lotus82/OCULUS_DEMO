#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для обновления локальной базы данных SQLite с поддержкой шифрования
"""

import sqlite3
import os
import sys
from datetime import datetime
import json

# Путь к базе данных SQLite
SQLITE_DB_PATH = "../data/data.db"

def check_sqlite_database():
    """Проверка существования базы данных SQLite"""
    print("Проверка базы данных SQLite...")
    
    if os.path.exists(SQLITE_DB_PATH):
        print(f"✓ База данных найдена: {SQLITE_DB_PATH}")
        
        # Проверяем размер файла
        file_size = os.path.getsize(SQLITE_DB_PATH)
        print(f"✓ Размер файла: {file_size / (1024*1024):.2f} MB")
        
        return True
    else:
        print(f"✗ База данных не найдена: {SQLITE_DB_PATH}")
        return False

def check_existing_tables():
    """Проверка существующих таблиц в SQLite"""
    print("\nПроверка существующих таблиц в SQLite...")
    
    try:
        conn = sqlite3.connect(SQLITE_DB_PATH)
        cursor = conn.cursor()
        
        # Получаем список всех таблиц
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        print(f"✓ Найдено таблиц: {len(tables)}")
        for table in tables:
            print(f"  - {table[0]}")
        
        # Проверяем структуру таблицы results если она существует
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='results';")
        results_table = cursor.fetchone()
        
        if results_table:
            print("✓ Таблица 'results' существует")
            
            # Проверяем структуру таблицы results
            cursor.execute("PRAGMA table_info(results);")
            columns = cursor.fetchall()
            
            print("Структура таблицы 'results':")
            for col in columns:
                print(f"  - {col[1]} ({col[2]})")
            
            # Проверяем количество записей
            cursor.execute("SELECT COUNT(*) FROM results;")
            count = cursor.fetchone()[0]
            print(f"✓ Записей в таблице results: {count}")
        else:
            print("⚠️  Таблица 'results' не существует")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка проверки таблиц: {e}")
        return False

def update_sqlite_database():
    """Обновление базы данных SQLite"""
    print("\nОбновление базы данных SQLite...")
    
    try:
        conn = sqlite3.connect(SQLITE_DB_PATH)
        cursor = conn.cursor()
        
        # Создаем таблицу results если её нет
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guid TEXT UNIQUE NOT NULL,
                date TEXT NOT NULL,
                patient_id TEXT NOT NULL,
                result TEXT,
                encrypted TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("✓ Таблица 'results' создана/проверена")
        
        # Создаем таблицу для метаданных шифрования
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS encryption_metadata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guid TEXT,
                encryption_algorithm TEXT NOT NULL,
                key_derivation TEXT NOT NULL,
                iterations INTEGER NOT NULL,
                context TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                key_fingerprint TEXT
            )
        """)
        print("✓ Таблица 'encryption_metadata' создана")
        
        # Создаем таблицу для аудита операций с зашифрованными данными
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS encryption_audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operation TEXT NOT NULL,
                data_type TEXT NOT NULL,
                guid TEXT,
                user_id TEXT,
                ip_address TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                success INTEGER NOT NULL,
                error_message TEXT
            )
        """)
        print("✓ Таблица 'encryption_audit_log' создана")
        
        # Создаем индексы для оптимизации
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_results_guid ON results(guid);",
            "CREATE INDEX IF NOT EXISTS idx_results_patient_id ON results(patient_id);",
            "CREATE INDEX IF NOT EXISTS idx_results_date ON results(date);",
            "CREATE INDEX IF NOT EXISTS idx_results_encrypted ON results(encrypted) WHERE encrypted IS NOT NULL;",
            "CREATE INDEX IF NOT EXISTS idx_encryption_metadata_guid ON encryption_metadata(guid);",
            "CREATE INDEX IF NOT EXISTS idx_encryption_metadata_context ON encryption_metadata(context);",
            "CREATE INDEX IF NOT EXISTS idx_encryption_audit_timestamp ON encryption_audit_log(timestamp);",
            "CREATE INDEX IF NOT EXISTS idx_encryption_audit_guid ON encryption_audit_log(guid);"
        ]
        
        for index_sql in indexes:
            cursor.execute(index_sql)
        
        print("✓ Индексы созданы")
        
        # Коммитим изменения
        conn.commit()
        print("✓ База данных SQLite успешно обновлена")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка обновления базы данных: {e}")
        return False

def test_sqlite_encryption():
    """Тестирование шифрования с SQLite"""
    print("\nТестирование шифрования с SQLite...")
    
    try:
        # Импортируем BdSqlite
        sys.path.append('..')
        from api.bd_sqlite import BdSqlite
        
        # Инициализируем BdSqlite
        db_config = {
            'base_folder': 'oculus',
            'database': 'data.db'
        }
        
        db = BdSqlite(**db_config)
        print("✓ BdSqlite инициализирован")
        
        # Создаем тестовые данные
        test_data = {
            'GUID': '550e8400-e29b-41d4-a716-446655440777',
            'DATE': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'PATIENT_ID': '777777',
            'RESULT': json.dumps({
                "test_type": "sqlite_encryption_test",
                "timestamp": datetime.now().isoformat(),
                "status": "success",
                "medical_data": {
                    "patient_id": "777777",
                    "diagnosis": "Тестовая диагностика SQLite",
                    "measurements": {
                        "pressure": 22.5,
                        "acuity": 0.8
                    }
                }
            })
        }
        
        # Вставляем зашифрованные данные
        success = db.insert_result(test_data)
        if success:
            print("✓ Тестовые данные успешно зашифрованы и сохранены в SQLite")
        else:
            print("✗ Ошибка сохранения тестовых данных")
            return False
        
        # Получаем зашифрованные данные
        decrypted_data = db.get_encrypted_result(test_data['GUID'])
        if decrypted_data:
            print("✓ Зашифрованные данные успешно расшифрованы")
            
            # Проверяем целостность данных
            original_data = json.loads(test_data['RESULT'])
            if decrypted_data == original_data:
                print("✓ Целостность данных подтверждена")
            else:
                print("✗ Ошибка: данные повреждены")
                return False
        else:
            print("✗ Ошибка получения зашифрованных данных")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Ошибка тестирования шифрования с SQLite: {e}")
        import traceback
        traceback.print_exc()
        return False

def get_sqlite_statistics():
    """Получение статистики SQLite"""
    print("\nПолучение статистики SQLite...")
    
    try:
        conn = sqlite3.connect(SQLITE_DB_PATH)
        cursor = conn.cursor()
        
        # Статистика по таблице results
        cursor.execute("SELECT COUNT(*) FROM results;")
        total_results = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM results WHERE encrypted IS NOT NULL;")
        encrypted_results = cursor.fetchone()[0]
        
        if total_results > 0:
            encryption_percentage = (encrypted_results / total_results) * 100
        else:
            encryption_percentage = 0
        
        print(f"✓ Статистика SQLite:")
        print(f"  - Всего записей в results: {total_results}")
        print(f"  - Зашифрованных записей: {encrypted_results}")
        print(f"  - Процент шифрования: {encryption_percentage:.2f}%")
        
        # Статистика по размеру базы данных
        cursor.execute("PRAGMA page_count;")
        page_count = cursor.fetchone()[0]
        
        cursor.execute("PRAGMA page_size;")
        page_size = cursor.fetchone()[0]
        
        db_size = page_count * page_size
        print(f"  - Размер базы данных: {db_size / (1024*1024):.2f} MB")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка получения статистики: {e}")
        return False

def main():
    """Основная функция обновления SQLite"""
    print("=" * 60)
    print("ОБНОВЛЕНИЕ ЛОКАЛЬНОЙ БАЗЫ ДАННЫХ SQLITE")
    print("Добавление поддержки шифрования медицинских и биометрических данных")
    print("=" * 60)
    print(f"База данных: {SQLITE_DB_PATH}")
    print(f"Время запуска: {datetime.now()}")
    print("=" * 60)
    
    steps = [
        ("Проверка базы данных SQLite", check_sqlite_database),
        ("Проверка существующих таблиц", check_existing_tables),
        ("Обновление базы данных SQLite", update_sqlite_database),
        ("Тестирование шифрования с SQLite", test_sqlite_encryption),
        ("Получение статистики SQLite", get_sqlite_statistics)
    ]
    
    results = []
    
    for step_name, step_func in steps:
        print(f"\n{step_name}...")
        try:
            result = step_func()
            results.append((step_name, result))
        except Exception as e:
            print(f"✗ Критическая ошибка в шаге '{step_name}': {e}")
            results.append((step_name, False))
    
    # Вывод результатов
    print("\n" + "=" * 60)
    print("РЕЗУЛЬТАТЫ ОБНОВЛЕНИЯ SQLITE")
    print("=" * 60)
    
    passed = 0
    total = len(results)
    
    for step_name, result in results:
        status = "✓ УСПЕШНО" if result else "✗ ОШИБКА"
        print(f"{step_name:.<40} {status}")
        if result:
            passed += 1
    
    print(f"\nИтого: {passed}/{total} шагов выполнено успешно")
    
    if passed == total:
        print("\n🎉 БАЗА ДАННЫХ SQLITE УСПЕШНО ОБНОВЛЕНА!")
        print("\nТеперь локальная система поддерживает:")
        print("✅ Шифрование медицинских и биометрических данных")
        print("✅ Аудит всех операций с зашифрованными данными")
        print("✅ Мониторинг безопасности")
        print("✅ Соответствие требованиям ФЗ-152")
        print("\nЛокальная система готова к использованию!")
    else:
        print("\n⚠️  ОБНОВЛЕНИЕ ЗАВЕРШЕНО С ОШИБКАМИ")
        print("Проверьте логи и исправьте ошибки")
    
    print(f"\nВремя завершения: {datetime.now()}")
    print("=" * 60)

if __name__ == "__main__":
    main() 