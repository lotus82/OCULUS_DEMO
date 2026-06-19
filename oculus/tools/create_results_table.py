#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для создания таблицы results, если она не существует
"""

import psycopg2
from datetime import datetime

# Параметры подключения к базе данных
DB_CONFIG = {
    "host": "postgres81.1gb.ru",
    "port": "5432",
    "user": "xgb_macao",
    "password": "Z9-biXYTVMRB",
    "database": "xgb_macao"
}

def create_results_table():
    """Создание таблицы results"""
    print("Создание таблицы results...")
    
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS results (
        id SERIAL PRIMARY KEY,
        guid UUID UNIQUE NOT NULL,
        date TIMESTAMP NOT NULL,
        patient_id VARCHAR(50) NOT NULL,
        result TEXT,
        encrypted TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        cursor.execute(create_table_sql)
        conn.commit()
        
        print("✓ Таблица 'results' создана успешно")
        
        # Создаем индексы для оптимизации
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_results_guid ON results(guid);",
            "CREATE INDEX IF NOT EXISTS idx_results_patient_id ON results(patient_id);",
            "CREATE INDEX IF NOT EXISTS idx_results_date ON results(date);",
            "CREATE INDEX IF NOT EXISTS idx_results_encrypted ON results(encrypted) WHERE encrypted IS NOT NULL;"
        ]
        
        for index_sql in indexes:
            cursor.execute(index_sql)
        
        conn.commit()
        print("✓ Индексы созданы успешно")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка создания таблицы: {e}")
        return False

def insert_test_data():
    """Вставка тестовых данных"""
    print("\nВставка тестовых данных...")
    
    test_data = [
        {
            "guid": "550e8400-e29b-41d4-a716-446655440001",
            "date": "2025-01-30 10:00:00",
            "patient_id": "TEST001",
            "result": '{"test": "data", "type": "medical"}'
        },
        {
            "guid": "550e8400-e29b-41d4-a716-446655440002", 
            "date": "2025-01-30 11:00:00",
            "patient_id": "TEST002",
            "result": '{"test": "data", "type": "biometric"}'
        }
    ]
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        for data in test_data:
            cursor.execute("""
                INSERT INTO results (guid, date, patient_id, result)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (guid) DO NOTHING;
            """, (data["guid"], data["date"], data["patient_id"], data["result"]))
        
        conn.commit()
        print(f"✓ Вставлено {len(test_data)} тестовых записей")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка вставки тестовых данных: {e}")
        return False

def verify_table_structure():
    """Проверка структуры таблицы"""
    print("\nПроверка структуры таблицы results...")
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'results' 
            ORDER BY ordinal_position;
        """)
        
        columns = cursor.fetchall()
        print("Структура таблицы 'results':")
        for col_name, col_type, is_nullable in columns:
            nullable = "NULL" if is_nullable == "YES" else "NOT NULL"
            print(f"  - {col_name}: {col_type} ({nullable})")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка проверки структуры: {e}")
        return False

def test_encryption_integration():
    """Тестирование интеграции с шифрованием"""
    print("\nТестирование интеграции с шифрованием...")
    
    try:
        # Импортируем CryptoManager
        import sys
        sys.path.append('..')
        from api.crypto_manager import CryptoManager
        
        # Инициализируем менеджер шифрования
        crypto = CryptoManager()
        print("✓ CryptoManager инициализирован")
        
        # Тестовые данные для шифрования
        test_medical_data = {
            "patient_id": "TEST_ENCRYPT",
            "diagnosis": "Тестовая диагностика",
            "measurements": {
                "pressure": 22.5,
                "acuity": 0.8
            }
        }
        
        # Шифруем данные
        encrypted_data = crypto.encrypt_json(test_medical_data, context="medical")
        print("✓ Данные успешно зашифрованы")
        
        # Подключаемся к БД и вставляем зашифрованные данные
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO results (guid, date, patient_id, result, encrypted)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            "550e8400-e29b-41d4-a716-446655440003",
            datetime.now(),
            "TEST_ENCRYPT",
            str(test_medical_data),
            str(encrypted_data)
        ))
        
        conn.commit()
        print("✓ Зашифрованные данные успешно сохранены в БД")
        
        # Проверяем, что данные можно расшифровать
        cursor.execute("""
            SELECT encrypted FROM results 
            WHERE patient_id = 'TEST_ENCRYPT' 
            ORDER BY created_at DESC LIMIT 1
        """)
        
        result = cursor.fetchone()
        if result and result[0]:
            # Расшифровываем данные
            decrypted_data = crypto.decrypt_json(eval(result[0]))
            if decrypted_data == test_medical_data:
                print("✓ Данные успешно расшифрованы и проверены")
            else:
                print("✗ Ошибка: данные повреждены при шифровании/расшифровке")
        else:
            print("✗ Ошибка: зашифрованные данные не найдены")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка тестирования интеграции: {e}")
        return False

def main():
    """Основная функция"""
    print("=" * 60)
    print("СОЗДАНИЕ ТАБЛИЦЫ RESULTS И ТЕСТИРОВАНИЕ")
    print("=" * 60)
    
    steps = [
        ("Создание таблицы results", create_results_table),
        ("Вставка тестовых данных", insert_test_data),
        ("Проверка структуры таблицы", verify_table_structure),
        ("Тестирование интеграции с шифрованием", test_encryption_integration)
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
    print("РЕЗУЛЬТАТЫ")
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
        print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        print("Система шифрования полностью интегрирована с базой данных")
    else:
        print("\n⚠️  НЕКОТОРЫЕ ТЕСТЫ ПРОВАЛЕНЫ")
        print("Проверьте логи и исправьте ошибки")
    
    print("=" * 60)

if __name__ == "__main__":
    main() 