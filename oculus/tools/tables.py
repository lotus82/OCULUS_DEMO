import psycopg2
from psycopg2 import sql

# Параметры подключения
DB_HOST = "postgres81.1gb.ru"
DB_PORT = "5432"
DB_NAME = "xgb_oculus_tm"
DB_USER = "xgb_oculus_tm"
DB_PASSWORD = "TY3qwAHiJU-C"

# Чтение SQL скрипта из файла
with open('tables.sql', 'r', encoding='utf-8') as f:
    migration_sql = f.read()

try:
    # Подключение к базе данных
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )
    conn.autocommit = True
    cursor = conn.cursor()
    
    # Выполнение скрипта
    cursor.execute(migration_sql)
    print("Миграция успешно выполнена!")
    
except Exception as e:
    print(f"Ошибка при выполнении миграции: {str(e)}")
    
finally:
    if cursor:
        cursor.close()
    if conn:
        conn.close()