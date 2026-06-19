"""
Скрипт миграции базы данных SQLite для соответствия структуре bd_sqlite.py
Сохраняет все существующие данные
"""
import sqlite3
import json
import os
import sys
import uuid
from datetime import datetime

# Настройка кодировки для Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Путь к базе данных
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'data', 'data.db')


def get_table_structure(conn, table_name):
    """Получение структуры таблицы"""
    cursor = conn.cursor()
    cursor.execute(f"PRAGMA table_info({table_name})")
    return cursor.fetchall()


def table_exists(conn, table_name):
    """Проверка существования таблицы"""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,)
    )
    return cursor.fetchone() is not None


def column_exists(conn, table_name, column_name):
    """Проверка существования колонки"""
    columns = get_table_structure(conn, table_name)
    return any(col[1] == column_name for col in columns)


def backup_database(conn):
    """Создание резервной копии базы данных"""
    backup_path = DB_PATH + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    backup_conn = sqlite3.connect(backup_path)
    conn.backup(backup_conn)
    backup_conn.close()
    print(f"[OK] Резервная копия создана: {backup_path}")
    return backup_path


def migrate_database():
    """Основная функция миграции"""
    print("Начало миграции базы данных SQLite...")
    
    if not os.path.exists(DB_PATH):
        print(f"[ERROR] База данных не найдена: {DB_PATH}")
        return False
    
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = OFF")
    cursor = conn.cursor()
    
    try:
        # Создаем резервную копию
        backup_path = backup_database(conn)
        
        # ==================== СОЗДАНИЕ ТАБЛИЦЫ user_roles ====================
        if not table_exists(conn, 'user_roles'):
            print("Создание таблицы user_roles...")
            cursor.execute("""
                CREATE TABLE user_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role_name TEXT NOT NULL UNIQUE,
                    permissions TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # Добавляем стандартные роли
            cursor.execute("""
                INSERT INTO user_roles (role_name, permissions) VALUES
                ('admin', '{"users": ["create", "read", "update", "delete"], "patients": ["create", "read", "update", "delete"], "inspections": ["create", "read", "update", "delete"], "audit": ["read"]}'),
                ('doctor', '{"patients": ["create", "read", "update"], "inspections": ["create", "read", "update"]}'),
                ('nurse', '{"patients": ["read"], "inspections": ["read"]}'),
                ('viewer', '{"patients": ["read"], "inspections": ["read"]}')
            """)
            print("[OK] Таблица user_roles создана")
        else:
            print("[OK] Таблица user_roles уже существует")
        
        # ==================== СОЗДАНИЕ/ОБНОВЛЕНИЕ ТАБЛИЦЫ users ====================
        if not table_exists(conn, 'users'):
            print("Создание таблицы users...")
            cursor.execute("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    email TEXT,
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    role_id INTEGER NOT NULL DEFAULT 2,
                    first_name TEXT,
                    last_name TEXT,
                    middle_name TEXT,
                    phone TEXT,
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by INTEGER,
                    updated_at TIMESTAMP,
                    updated_by INTEGER,
                    FOREIGN KEY (role_id) REFERENCES user_roles(id),
                    FOREIGN KEY (created_by) REFERENCES users(id),
                    FOREIGN KEY (updated_by) REFERENCES users(id)
                )
            """)
            print("[OK] Таблица users создана")
        else:
            print("Обновление таблицы users...")
            # Проверяем и добавляем недостающие колонки
            columns_to_add = {
                'email': ('TEXT', None),
                'password_hash': ('TEXT', None),
                'salt': ('TEXT', None),
                'role_id': ('INTEGER', 2),
                'first_name': ('TEXT', None),
                'last_name': ('TEXT', None),
                'middle_name': ('TEXT', None),
                'phone': ('TEXT', None),
                'is_active': ('INTEGER', 1),
                'created_at': ('TIMESTAMP', None),
                'created_by': ('INTEGER', None),
                'updated_at': ('TIMESTAMP', None),
                'updated_by': ('INTEGER', None)
            }
            
            for col_name, (col_type, default_value) in columns_to_add.items():
                if not column_exists(conn, 'users', col_name):
                    try:
                        # SQLite не поддерживает DEFAULT при добавлении колонки, добавляем без DEFAULT
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
                        # Устанавливаем значения по умолчанию для существующих записей
                        if default_value is not None:
                            cursor.execute(f"UPDATE users SET {col_name} = ? WHERE {col_name} IS NULL", (default_value,))
                        elif col_name == 'created_at':
                            cursor.execute("UPDATE users SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")
                        print(f"  [OK] Добавлена колонка {col_name}")
                    except Exception as e:
                        print(f"  [ERROR] Ошибка добавления колонки {col_name}: {e}")
            
            # Если есть старые данные без role_id, устанавливаем значение по умолчанию
            cursor.execute("UPDATE users SET role_id = 2 WHERE role_id IS NULL")
            
            # Миграция данных из старых колонок
            old_columns = get_table_structure(conn, 'users')
            old_col_names = [col[1] for col in old_columns]
            
            # Миграция name -> first_name, surname -> last_name, patronymic -> middle_name
            if 'name' in old_col_names and column_exists(conn, 'users', 'first_name'):
                cursor.execute("UPDATE users SET first_name = name WHERE first_name IS NULL AND name IS NOT NULL")
            if 'surname' in old_col_names and column_exists(conn, 'users', 'last_name'):
                cursor.execute("UPDATE users SET last_name = surname WHERE last_name IS NULL AND surname IS NOT NULL")
            if 'patronymic' in old_col_names and column_exists(conn, 'users', 'middle_name'):
                cursor.execute("UPDATE users SET middle_name = patronymic WHERE middle_name IS NULL AND patronymic IS NOT NULL")
            
            # Если есть login, но нет username, создаем колонку username и копируем данные
            if 'login' in old_col_names and not column_exists(conn, 'users', 'username'):
                cursor.execute("ALTER TABLE users ADD COLUMN username TEXT")
                cursor.execute("UPDATE users SET username = login WHERE username IS NULL AND login IS NOT NULL")
                print("  [OK] Колонка username создана из login")
            elif 'login' in old_col_names and column_exists(conn, 'users', 'username'):
                cursor.execute("UPDATE users SET username = login WHERE username IS NULL AND login IS NOT NULL")
            
            print("[OK] Таблица users обновлена")
        
        # ==================== СОЗДАНИЕ/ОБНОВЛЕНИЕ ТАБЛИЦЫ patients ====================
        if not table_exists(conn, 'patients'):
            print("Создание таблицы patients...")
            cursor.execute("""
                CREATE TABLE patients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guid TEXT UNIQUE NOT NULL,
                    first_name TEXT NOT NULL,
                    last_name TEXT NOT NULL,
                    middle_name TEXT,
                    date_of_birth DATE,
                    sex TEXT,
                    phone TEXT,
                    email TEXT,
                    address TEXT,
                    passport_series TEXT,
                    passport_number TEXT,
                    snils TEXT,
                    oms_policy TEXT,
                    additional_info TEXT,
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by INTEGER,
                    updated_at TIMESTAMP,
                    updated_by INTEGER,
                    FOREIGN KEY (created_by) REFERENCES users(id),
                    FOREIGN KEY (updated_by) REFERENCES users(id)
                )
            """)
            print("[OK] Таблица patients создана")
        else:
            print("Обновление таблицы patients...")
            # Проверяем и добавляем недостающие колонки
            columns_to_add = {
                'guid': ('TEXT', None),
                'first_name': ('TEXT', None),
                'last_name': ('TEXT', None),
                'middle_name': ('TEXT', None),
                'date_of_birth': ('DATE', None),
                'sex': ('TEXT', None),
                'email': ('TEXT', None),
                'address': ('TEXT', None),
                'passport_series': ('TEXT', None),
                'passport_number': ('TEXT', None),
                'snils': ('TEXT', None),
                'oms_policy': ('TEXT', None),
                'additional_info': ('TEXT', None),
                'is_active': ('INTEGER', 1),
                'created_at': ('TIMESTAMP', None),
                'created_by': ('INTEGER', None),
                'updated_at': ('TIMESTAMP', None),
                'updated_by': ('INTEGER', None)
            }
            
            for col_name, (col_type, default_value) in columns_to_add.items():
                if not column_exists(conn, 'patients', col_name):
                    try:
                        # Для guid нужно сгенерировать значения для существующих записей
                        if col_name == 'guid':
                            cursor.execute("ALTER TABLE patients ADD COLUMN guid TEXT")
                            # Генерируем GUID для всех существующих записей
                            cursor.execute("SELECT id FROM patients WHERE guid IS NULL")
                            rows = cursor.fetchall()
                            for row in rows:
                                new_guid = str(uuid.uuid4())
                                cursor.execute("UPDATE patients SET guid = ? WHERE id = ?", (new_guid, row[0]))
                            # Создаем уникальный индекс после заполнения данных
                            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_patients_guid ON patients(guid)")
                        else:
                            cursor.execute(f"ALTER TABLE patients ADD COLUMN {col_name} {col_type}")
                            # Устанавливаем значения по умолчанию
                            if default_value is not None:
                                cursor.execute(f"UPDATE patients SET {col_name} = ? WHERE {col_name} IS NULL", (default_value,))
                            elif col_name == 'created_at':
                                cursor.execute("UPDATE patients SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")
                        print(f"  [OK] Добавлена колонка {col_name}")
                    except Exception as e:
                        print(f"  [ERROR] Ошибка добавления колонки {col_name}: {e}")
            
            # Миграция данных из старой структуры (если есть)
            # Проверяем старые названия колонок
            old_columns = get_table_structure(conn, 'patients')
            old_col_names = [col[1] for col in old_columns]
            
            # Миграция name -> first_name, surname -> last_name, patronymic -> middle_name
            if 'name' in old_col_names and 'first_name' not in old_col_names:
                cursor.execute("ALTER TABLE patients ADD COLUMN first_name TEXT")
                cursor.execute("UPDATE patients SET first_name = name WHERE first_name IS NULL")
            if 'surname' in old_col_names and 'last_name' not in old_col_names:
                cursor.execute("ALTER TABLE patients ADD COLUMN last_name TEXT")
                cursor.execute("UPDATE patients SET last_name = surname WHERE last_name IS NULL")
            if 'patronymic' in old_col_names and 'middle_name' not in old_col_names:
                cursor.execute("ALTER TABLE patients ADD COLUMN middle_name TEXT")
                cursor.execute("UPDATE patients SET middle_name = patronymic WHERE middle_name IS NULL")
            
            # Генерируем GUID для записей без него
            cursor.execute("SELECT id FROM patients WHERE guid IS NULL")
            rows = cursor.fetchall()
            for row in rows:
                new_guid = str(uuid.uuid4())
                cursor.execute("UPDATE patients SET guid = ? WHERE id = ?", (new_guid, row[0]))
            
            print("[OK] Таблица patients обновлена")
        
        # ==================== СОЗДАНИЕ/ОБНОВЛЕНИЕ ТАБЛИЦЫ inspections ====================
        if not table_exists(conn, 'inspections'):
            print("Создание таблицы inspections...")
            cursor.execute("""
                CREATE TABLE inspections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guid TEXT UNIQUE NOT NULL,
                    patient_id INTEGER NOT NULL,
                    doctor_id INTEGER NOT NULL,
                    inspection_date TIMESTAMP NOT NULL,
                    inspection_type TEXT,
                    results TEXT,
                    encrypted_results TEXT,
                    status TEXT DEFAULT 'completed',
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by INTEGER,
                    updated_at TIMESTAMP,
                    updated_by INTEGER,
                    FOREIGN KEY (patient_id) REFERENCES patients(id),
                    FOREIGN KEY (doctor_id) REFERENCES users(id),
                    FOREIGN KEY (created_by) REFERENCES users(id),
                    FOREIGN KEY (updated_by) REFERENCES users(id)
                )
            """)
            print("[OK] Таблица inspections создана")
        else:
            print("Обновление таблицы inspections...")
            # Проверяем и добавляем недостающие колонки
            # Проверяем, есть ли колонка id (может быть UUID в старой структуре)
            old_columns = get_table_structure(conn, 'inspections')
            old_col_names = [col[1] for col in old_columns]
            # В SQLite тип колонки хранится в col[2], проверяем, является ли id INTEGER PRIMARY KEY
            has_integer_id = False
            for col in old_columns:
                if col[1] == 'id':
                    # col[2] - тип данных, col[5] - является ли PRIMARY KEY
                    if 'INTEGER' in str(col[2]).upper() or col[5] == 1:
                        has_integer_id = True
                    break
            
            # Если нет INTEGER id, нужно добавить его
            if not has_integer_id:
                print("  Добавление колонки id (INTEGER PRIMARY KEY)...")
                try:
                    # Создаем новую таблицу с правильной структурой
                    cursor.execute("""
                        CREATE TABLE inspections_new (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            guid TEXT UNIQUE NOT NULL,
                            patient_id INTEGER,
                            doctor_id INTEGER,
                            inspection_date TIMESTAMP,
                            inspection_type TEXT,
                            results TEXT,
                            encrypted_results TEXT,
                            status TEXT DEFAULT 'completed',
                            notes TEXT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            created_by INTEGER,
                            updated_at TIMESTAMP,
                            updated_by INTEGER
                        )
                    """)
                    # Копируем данные из старой таблицы
                    if 'id' in old_col_names:
                        # Старая таблица использует UUID как id
                        cursor.execute("SELECT id, id_patient, id_doctor, date_inspection, created_at FROM inspections")
                        old_rows = cursor.fetchall()
                        for row in old_rows:
                            old_id, id_patient, id_doctor, date_inspection, created_at = row
                            # Используем старый id как guid, если он валидный UUID, иначе генерируем новый
                            try:
                                # Проверяем, является ли старый id валидным UUID
                                uuid.UUID(str(old_id))
                                guid = str(old_id)
                            except (ValueError, AttributeError):
                                guid = str(uuid.uuid4())
                            
                            cursor.execute("""
                                INSERT INTO inspections_new (guid, patient_id, doctor_id, inspection_date, 
                                                           inspection_type, results, encrypted_results, status, notes, created_at)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (
                                guid,
                                id_patient,
                                id_doctor if id_doctor else 1,
                                date_inspection,
                                None,  # inspection_type
                                None,  # results
                                None,  # encrypted_results
                                'completed',  # status
                                None,  # notes
                                created_at if created_at else None
                            ))
                    else:
                        # Если таблица пустая или имеет другую структуру, просто создаем новую
                        pass
                    
                    # Удаляем старую таблицу и переименовываем новую
                    cursor.execute("DROP TABLE inspections")
                    cursor.execute("ALTER TABLE inspections_new RENAME TO inspections")
                    print("  [OK] Таблица inspections пересоздана с правильной структурой")
                except Exception as e:
                    print(f"  [ERROR] Ошибка пересоздания таблицы inspections: {e}")
                    # Продолжаем с обычным добавлением колонок
                    has_integer_id = True
            
            columns_to_add = {
                'guid': ('TEXT', None),
                'patient_id': ('INTEGER', None),
                'doctor_id': ('INTEGER', None),
                'inspection_date': ('TIMESTAMP', None),
                'inspection_type': ('TEXT', None),
                'results': ('TEXT', None),
                'encrypted_results': ('TEXT', None),
                'status': ('TEXT', 'completed'),
                'notes': ('TEXT', None),
                'created_at': ('TIMESTAMP', None),
                'created_by': ('INTEGER', None),
                'updated_at': ('TIMESTAMP', None),
                'updated_by': ('INTEGER', None)
            }
            
            for col_name, (col_type, default_value) in columns_to_add.items():
                if not column_exists(conn, 'inspections', col_name):
                    try:
                        if col_name == 'guid':
                            cursor.execute("ALTER TABLE inspections ADD COLUMN guid TEXT")
                            # Генерируем GUID для всех существующих записей
                            cursor.execute("SELECT id FROM inspections WHERE guid IS NULL")
                            rows = cursor.fetchall()
                            for row in rows:
                                new_guid = str(uuid.uuid4())
                                cursor.execute("UPDATE inspections SET guid = ? WHERE id = ?", (new_guid, row[0]))
                            # Создаем уникальный индекс
                            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_inspections_guid ON inspections(guid)")
                        else:
                            cursor.execute(f"ALTER TABLE inspections ADD COLUMN {col_name} {col_type}")
                            # Устанавливаем значения по умолчанию
                            if default_value is not None:
                                cursor.execute(f"UPDATE inspections SET {col_name} = ? WHERE {col_name} IS NULL", (default_value,))
                            elif col_name == 'created_at':
                                cursor.execute("UPDATE inspections SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")
                        print(f"  [OK] Добавлена колонка {col_name}")
                    except Exception as e:
                        print(f"  [ERROR] Ошибка добавления колонки {col_name}: {e}")
            
            # Миграция данных из старой структуры (если есть)
            old_columns = get_table_structure(conn, 'inspections')
            old_col_names = [col[1] for col in old_columns]
            
            # Миграция id_patient -> patient_id, id_doctor -> doctor_id, date_inspection -> inspection_date
            if 'id_patient' in old_col_names and column_exists(conn, 'inspections', 'patient_id'):
                cursor.execute("UPDATE inspections SET patient_id = id_patient WHERE patient_id IS NULL")
            if 'id_doctor' in old_col_names and column_exists(conn, 'inspections', 'doctor_id'):
                cursor.execute("UPDATE inspections SET doctor_id = id_doctor WHERE doctor_id IS NULL")
            if 'date_inspection' in old_col_names and column_exists(conn, 'inspections', 'inspection_date'):
                cursor.execute("UPDATE inspections SET inspection_date = date_inspection WHERE inspection_date IS NULL")
            
            # Миграция из таблицы results (если существует)
            if table_exists(conn, 'results'):
                print("  Миграция данных из таблицы results...")
                try:
                    cursor.execute("""
                        INSERT INTO inspections (guid, patient_id, doctor_id, inspection_date, results, encrypted_results, status, created_at)
                        SELECT 
                            r.guid,
                            CAST(r.patient_id AS INTEGER) as patient_id,
                            1 as doctor_id,
                            r.date as inspection_date,
                            r.result as results,
                            r.encrypted as encrypted_results,
                            'completed' as status,
                            r.created_at
                        FROM results r
                        WHERE NOT EXISTS (
                            SELECT 1 FROM inspections i WHERE i.guid = r.guid
                        )
                    """)
                    print("  [OK] Данные из таблицы results мигрированы")
                except Exception as e:
                    print(f"  [ERROR] Ошибка миграции из results: {e}")
            
            # Генерируем GUID для записей без него
            cursor.execute("SELECT id FROM inspections WHERE guid IS NULL")
            rows = cursor.fetchall()
            for row in rows:
                new_guid = str(uuid.uuid4())
                cursor.execute("UPDATE inspections SET guid = ? WHERE id = ?", (new_guid, row[0]))
            
            print("[OK] Таблица inspections обновлена")
        
        # ==================== СОЗДАНИЕ/ОБНОВЛЕНИЕ ТАБЛИЦЫ audit_log ====================
        if not table_exists(conn, 'audit_log'):
            print("Создание таблицы audit_log...")
            cursor.execute("""
                CREATE TABLE audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    user_id INTEGER,
                    action TEXT NOT NULL,
                    table_name TEXT NOT NULL,
                    record_id TEXT,
                    old_values TEXT,
                    new_values TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                )
            """)
            print("[OK] Таблица audit_log создана")
        else:
            print("Обновление таблицы audit_log...")
            columns_to_add = {
                'timestamp': ('TIMESTAMP', None),
                'user_id': ('INTEGER', None),
                'action': ('TEXT', None),
                'table_name': ('TEXT', None),
                'record_id': ('TEXT', None),
                'old_values': ('TEXT', None),
                'new_values': ('TEXT', None)
            }
            
            for col_name, (col_type, default_value) in columns_to_add.items():
                if not column_exists(conn, 'audit_log', col_name):
                    try:
                        cursor.execute(f"ALTER TABLE audit_log ADD COLUMN {col_name} {col_type}")
                        # Устанавливаем значения по умолчанию
                        if col_name == 'timestamp':
                            cursor.execute("UPDATE audit_log SET timestamp = CURRENT_TIMESTAMP WHERE timestamp IS NULL")
                        print(f"  [OK] Добавлена колонка {col_name}")
                    except Exception as e:
                        print(f"  [ERROR] Ошибка добавления колонки {col_name}: {e}")
            
            # Миграция старых полей
            old_columns = get_table_structure(conn, 'audit_log')
            old_col_names = [col[1] for col in old_columns]
            
            if 'operation' in old_col_names and not column_exists(conn, 'audit_log', 'action'):
                cursor.execute("ALTER TABLE audit_log ADD COLUMN action TEXT")
                cursor.execute("UPDATE audit_log SET action = operation WHERE action IS NULL")
            if 'changed_at' in old_col_names and not column_exists(conn, 'audit_log', 'timestamp'):
                cursor.execute("ALTER TABLE audit_log ADD COLUMN timestamp TIMESTAMP")
                cursor.execute("UPDATE audit_log SET timestamp = changed_at WHERE timestamp IS NULL")
            if 'changed_by' in old_col_names and not column_exists(conn, 'audit_log', 'user_id'):
                cursor.execute("ALTER TABLE audit_log ADD COLUMN user_id INTEGER")
                # Пытаемся найти user_id по username
                cursor.execute("""
                    UPDATE audit_log 
                    SET user_id = (SELECT id FROM users WHERE username = changed_by LIMIT 1)
                    WHERE user_id IS NULL AND changed_by IS NOT NULL
                """)
            
            print("[OK] Таблица audit_log обновлена")
        
        # ==================== СОЗДАНИЕ ИНДЕКСОВ ====================
        print("Создание индексов...")
        indexes = [
            ("idx_users_username", "users", "username"),
            ("idx_users_login", "users", "login"),  # Индекс для старой колонки login
            ("idx_users_role", "users", "role_id"),
            ("idx_patients_guid", "patients", "guid"),
            ("idx_patients_phone", "patients", "phone"),
            ("idx_patients_snils", "patients", "snils"),
            ("idx_inspections_guid", "inspections", "guid"),
            ("idx_inspections_patient", "inspections", "patient_id"),
            ("idx_inspections_doctor", "inspections", "doctor_id"),
            ("idx_inspections_date", "inspections", "inspection_date"),
            ("idx_audit_log_user", "audit_log", "user_id"),
            ("idx_audit_log_timestamp", "audit_log", "timestamp"),
        ]
        
        for idx_name, table_name, column_name in indexes:
            try:
                cursor.execute(f"CREATE INDEX IF NOT EXISTS {idx_name} ON {table_name}({column_name})")
                print(f"  [OK] Индекс {idx_name} создан")
            except Exception as e:
                print(f"  [ERROR] Ошибка создания индекса {idx_name}: {e}")
        
        # Включаем внешние ключи обратно
        conn.execute("PRAGMA foreign_keys = ON")
        
        # Сохраняем изменения
        conn.commit()
        print("\n[OK] Миграция успешно завершена!")
        print(f"[OK] Резервная копия сохранена: {backup_path}")
        return True
        
    except Exception as e:
        conn.rollback()
        print(f"\n[ERROR] Ошибка миграции: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    success = migrate_database()
    sys.exit(0 if success else 1)

