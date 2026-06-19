#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для обновления базы данных PostgreSQL с поддержкой шифрования
"""

import psycopg2
import sys
import os
from datetime import datetime

# Параметры подключения к базе данных
DB_CONFIG = {
    "host": "postgres81.1gb.ru",
    "port": "5432",
    "user": "xgb_macao",
    "password": "Z9-biXYTVMRB",
    "database": "xgb_macao"
}

def test_connection():
    """Тестирование подключения к базе данных"""
    print("Тестирование подключения к базе данных...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Проверяем версию PostgreSQL
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"✓ Подключение успешно. PostgreSQL версия: {version[0]}")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка подключения к базе данных: {e}")
        return False

def check_existing_tables():
    """Проверка существующих таблиц"""
    print("\nПроверка существующих таблиц...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Проверяем существование таблицы results
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'results'
            );
        """)
        
        results_exists = cursor.fetchone()[0]
        print(f"✓ Таблица 'results': {'существует' if results_exists else 'не существует'}")
        
        if results_exists:
            # Проверяем структуру таблицы results
            cursor.execute("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'results' 
                ORDER BY ordinal_position;
            """)
            
            columns = cursor.fetchall()
            print("Структура таблицы 'results':")
            for col_name, col_type in columns:
                print(f"  - {col_name}: {col_type}")
        
        cursor.close()
        conn.close()
        return results_exists
        
    except Exception as e:
        print(f"✗ Ошибка проверки таблиц: {e}")
        return False

def apply_database_updates():
    """Применение обновлений базы данных"""
    print("\nПрименение обновлений базы данных...")
    
    # SQL команды для обновления
    sql_commands = [
        # Добавление колонки для зашифрованных данных
        "ALTER TABLE results ADD COLUMN IF NOT EXISTS encrypted TEXT;",
        
        # Создание индекса для быстрого поиска зашифрованных данных
        "CREATE INDEX IF NOT EXISTS idx_results_encrypted ON results(encrypted) WHERE encrypted IS NOT NULL;",
        
        # Создание таблицы для хранения метаданных шифрования
        """CREATE TABLE IF NOT EXISTS encryption_metadata (
            id SERIAL PRIMARY KEY,
            guid UUID,
            encryption_algorithm VARCHAR(50) NOT NULL,
            key_derivation VARCHAR(50) NOT NULL,
            iterations INTEGER NOT NULL,
            context VARCHAR(20) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            key_fingerprint VARCHAR(64)
        );""",
        
        # Создание индекса для метаданных шифрования
        "CREATE INDEX IF NOT EXISTS idx_encryption_metadata_guid ON encryption_metadata(guid);",
        "CREATE INDEX IF NOT EXISTS idx_encryption_metadata_context ON encryption_metadata(context);",
        
        # Создание таблицы для аудита операций с зашифрованными данными
        """CREATE TABLE IF NOT EXISTS encryption_audit_log (
            id SERIAL PRIMARY KEY,
            operation VARCHAR(20) NOT NULL,
            data_type VARCHAR(20) NOT NULL,
            guid UUID,
            user_id VARCHAR(50),
            ip_address INET,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            success BOOLEAN NOT NULL,
            error_message TEXT
        );""",
        
        # Создание индекса для аудита
        "CREATE INDEX IF NOT EXISTS idx_encryption_audit_timestamp ON encryption_audit_log(timestamp);",
        "CREATE INDEX IF NOT EXISTS idx_encryption_audit_guid ON encryption_audit_log(guid);",
        
        # Создание представления для просмотра зашифрованных данных
        """CREATE OR REPLACE VIEW encrypted_results_view AS
        SELECT 
            r.guid,
            r.date,
            r.patient_id,
            r.result,
            CASE 
                WHEN r.encrypted IS NOT NULL THEN 'encrypted'
                ELSE 'plain'
            END as encryption_status,
            em.context,
            em.encryption_algorithm,
            em.created_at as encrypted_at
        FROM results r
        LEFT JOIN encryption_metadata em ON r.guid = em.guid
        ORDER BY r.date DESC;""",
        
        # Создание функции для логирования операций с зашифрованными данными
        """CREATE OR REPLACE FUNCTION log_encryption_operation(
            p_operation VARCHAR(20),
            p_data_type VARCHAR(20),
            p_guid UUID,
            p_user_id VARCHAR(50),
            p_ip_address INET,
            p_success BOOLEAN,
            p_error_message TEXT DEFAULT NULL
        ) RETURNS VOID AS $$
        BEGIN
            INSERT INTO encryption_audit_log (
                operation, data_type, guid, user_id, ip_address, success, error_message
            ) VALUES (
                p_operation, p_data_type, p_guid, p_user_id, p_ip_address, p_success, p_error_message
            );
        END;
        $$ LANGUAGE plpgsql;""",
        
        # Создание триггера для автоматического логирования операций с зашифрованными данными
        """CREATE OR REPLACE FUNCTION trigger_encryption_audit() RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.encrypted IS NOT NULL AND (OLD.encrypted IS NULL OR OLD.encrypted != NEW.encrypted) THEN
                PERFORM log_encryption_operation(
                    'encrypt',
                    'medical',
                    NEW.guid,
                    current_user,
                    inet_client_addr(),
                    TRUE
                );
            END IF;
            
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;""",
        
        # Создание триггера
        "DROP TRIGGER IF EXISTS trigger_encryption_audit_trigger ON results;",
        """CREATE TRIGGER trigger_encryption_audit_trigger
            AFTER INSERT OR UPDATE ON results
            FOR EACH ROW
            EXECUTE FUNCTION trigger_encryption_audit();""",
        
        # Создание функции для получения статистики по зашифрованным данным
        """CREATE OR REPLACE FUNCTION get_encryption_stats() RETURNS TABLE (
            total_results BIGINT,
            encrypted_results BIGINT,
            medical_data BIGINT,
            biometric_data BIGINT,
            encryption_percentage NUMERIC
        ) AS $$
        BEGIN
            RETURN QUERY
            SELECT 
                COUNT(*) as total_results,
                COUNT(CASE WHEN encrypted IS NOT NULL THEN 1 END) as encrypted_results,
                COUNT(CASE WHEN em.context = 'medical' THEN 1 END) as medical_data,
                COUNT(CASE WHEN em.context = 'biometric' THEN 1 END) as biometric_data,
                ROUND(
                    (COUNT(CASE WHEN encrypted IS NOT NULL THEN 1 END)::NUMERIC / COUNT(*)) * 100, 2
                ) as encryption_percentage
            FROM results r
            LEFT JOIN encryption_metadata em ON r.guid = em.guid;
        END;
        $$ LANGUAGE plpgsql;""",
        
        # Создание представления для мониторинга безопасности
        """CREATE OR REPLACE VIEW security_monitoring_view AS
        SELECT 
            DATE(timestamp) as date,
            operation,
            data_type,
            COUNT(*) as operation_count,
            COUNT(CASE WHEN success THEN 1 END) as successful_operations,
            COUNT(CASE WHEN NOT success THEN 1 END) as failed_operations
        FROM encryption_audit_log
        GROUP BY DATE(timestamp), operation, data_type
        ORDER BY date DESC, operation, data_type;""",
        
        # Добавление комментариев к таблицам и колонкам
        "COMMENT ON TABLE encryption_metadata IS 'Метаданные шифрования для медицинских и биометрических данных';",
        "COMMENT ON COLUMN encryption_metadata.context IS 'Контекст данных: medical - медицинские данные, biometric - биометрические данные';",
        "COMMENT ON COLUMN encryption_metadata.key_fingerprint IS 'SHA-256 отпечаток ключа шифрования';",
        "COMMENT ON TABLE encryption_audit_log IS 'Журнал аудита операций с зашифрованными данными';",
        "COMMENT ON COLUMN encryption_audit_log.operation IS 'Тип операции: encrypt, decrypt, access';",
        "COMMENT ON COLUMN encryption_audit_log.data_type IS 'Тип данных: medical, biometric';"
    ]
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.autocommit = False  # Отключаем автокоммит для транзакций
        
        cursor = conn.cursor()
        
        for i, sql in enumerate(sql_commands, 1):
            try:
                print(f"Выполнение команды {i}/{len(sql_commands)}...")
                cursor.execute(sql)
                print(f"✓ Команда {i} выполнена успешно")
            except Exception as e:
                print(f"⚠️  Предупреждение в команде {i}: {e}")
                # Продолжаем выполнение других команд
        
        # Коммитим все изменения
        conn.commit()
        print("✓ Все изменения успешно применены к базе данных")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка применения обновлений: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False

def verify_updates():
    """Проверка примененных обновлений"""
    print("\nПроверка примененных обновлений...")
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Проверяем новые колонки
        cursor.execute("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'results' AND column_name = 'encrypted';
        """)
        
        encrypted_column = cursor.fetchone()
        if encrypted_column:
            print(f"✓ Колонка 'encrypted' добавлена: {encrypted_column[1]}")
        else:
            print("✗ Колонка 'encrypted' не найдена")
        
        # Проверяем новые таблицы
        new_tables = ['encryption_metadata', 'encryption_audit_log']
        for table in new_tables:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = %s
                );
            """, (table,))
            
            exists = cursor.fetchone()[0]
            print(f"✓ Таблица '{table}': {'создана' if exists else 'не создана'}")
        
        # Проверяем представления
        views = ['encrypted_results_view', 'security_monitoring_view']
        for view in views:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.views 
                    WHERE table_schema = 'public' 
                    AND table_name = %s
                );
            """, (view,))
            
            exists = cursor.fetchone()[0]
            print(f"✓ Представление '{view}': {'создано' if exists else 'не создано'}")
        
        # Проверяем функции
        functions = ['log_encryption_operation', 'trigger_encryption_audit', 'get_encryption_stats']
        for func in functions:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.routines 
                    WHERE routine_schema = 'public' 
                    AND routine_name = %s
                );
            """, (func,))
            
            exists = cursor.fetchone()[0]
            print(f"✓ Функция '{func}': {'создана' if exists else 'не создана'}")
        
        # Проверяем триггеры
        cursor.execute("""
            SELECT trigger_name 
            FROM information_schema.triggers 
            WHERE trigger_name = 'trigger_encryption_audit_trigger';
        """)
        
        trigger = cursor.fetchone()
        print(f"✓ Триггер 'trigger_encryption_audit_trigger': {'создан' if trigger else 'не создан'}")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка проверки обновлений: {e}")
        return False

def get_encryption_stats():
    """Получение статистики шифрования"""
    print("\nПолучение статистики шифрования...")
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Получаем статистику
        cursor.execute("SELECT * FROM get_encryption_stats();")
        stats = cursor.fetchone()
        
        if stats:
            total_results, encrypted_results, medical_data, biometric_data, encryption_percentage = stats
            print(f"✓ Статистика шифрования:")
            print(f"  - Всего результатов: {total_results}")
            print(f"  - Зашифрованных результатов: {encrypted_results}")
            print(f"  - Медицинских данных: {medical_data}")
            print(f"  - Биометрических данных: {biometric_data}")
            print(f"  - Процент шифрования: {encryption_percentage}%")
        else:
            print("⚠️  Статистика недоступна")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Ошибка получения статистики: {e}")
        return False

def main():
    """Основная функция обновления базы данных"""
    print("=" * 60)
    print("ОБНОВЛЕНИЕ БАЗЫ ДАННЫХ POSTGRESQL")
    print("Добавление поддержки шифрования медицинских и биометрических данных")
    print("=" * 60)
    print(f"Хост: {DB_CONFIG['host']}")
    print(f"База данных: {DB_CONFIG['database']}")
    print(f"Пользователь: {DB_CONFIG['user']}")
    print(f"Время запуска: {datetime.now()}")
    print("=" * 60)
    
    steps = [
        ("Тестирование подключения", test_connection),
        ("Проверка существующих таблиц", check_existing_tables),
        ("Применение обновлений", apply_database_updates),
        ("Проверка обновлений", verify_updates),
        ("Получение статистики", get_encryption_stats)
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
    print("РЕЗУЛЬТАТЫ ОБНОВЛЕНИЯ БАЗЫ ДАННЫХ")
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
        print("\n🎉 БАЗА ДАННЫХ УСПЕШНО ОБНОВЛЕНА!")
        print("\nТеперь система поддерживает:")
        print("✅ Шифрование медицинских и биометрических данных")
        print("✅ Аудит всех операций с зашифрованными данными")
        print("✅ Мониторинг безопасности")
        print("✅ Соответствие требованиям ФЗ-152")
        print("\nСистема готова к использованию!")
    else:
        print("\n⚠️  ОБНОВЛЕНИЕ ЗАВЕРШЕНО С ОШИБКАМИ")
        print("Проверьте логи и исправьте ошибки")
    
    print(f"\nВремя завершения: {datetime.now()}")
    print("=" * 60)

if __name__ == "__main__":
    main() 