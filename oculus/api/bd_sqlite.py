"""
Драйвер SQLite для модуля данных OCULUS: пользователи, пациенты, обследования, аудит.
Поддерживает шифрование полей через `CryptoManager` и ролевую модель доступа.
"""
import sqlite3
import os
import json
import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Tuple
from .crypto_manager import CryptoManager

class BdSqlite:
    """
    Класс для работы с базой данных SQLite
    Соответствует требованиям законодательства РФ
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return BdSqlite.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.base_folder: str = kwargs['base_folder']
        self.database: str = kwargs['database']
        self.connection: Optional[sqlite3.Connection] = None
        
        # Инициализируем менеджер шифрования
        self.crypto_manager = CryptoManager()
        
        # Путь к базе данных
        self.db_path: str = os.path.join(self.base_folder, 'data', self.database)

    # выполнение подключения
    def make_connection(self) -> None:
        """Создание соединения с базой данных"""
        try:
            self.connection = sqlite3.connect(self.db_path)
            self.connection.execute("PRAGMA foreign_keys = ON")
            self.connection.execute("PRAGMA journal_mode = WAL")
        except Exception as err:
            print('[ERROR]: Ошибка подключения к базе данных:', err)
            raise

    # =====================================ПОЛЬЗОВАТЕЛИ=====================================
    
    def create_user(self, user_data: Dict[str, Any], created_by: int) -> bool:
        """
        Создание нового пользователя.
        
        Аргументы:
            user_data: Данные пользователя (username, password, role_id, first_name, last_name, ...).
            created_by: ID пользователя, создавшего запись (для аудита).
        
        Возвращает:
            bool: True при успешном создании, иначе False.
        """
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Генерируем соль и хеш пароля
            salt = os.urandom(16).hex()
            password_hash = hashlib.sha256((user_data['password'] + salt).encode()).hexdigest()
            
            query = """
                INSERT INTO users (username, email, password_hash, salt, role_id, first_name, 
                                 last_name, middle_name, phone, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            cursor.execute(query, (
                user_data['username'], user_data.get('email'), password_hash, salt,
                user_data['role_id'], user_data['first_name'], user_data['last_name'],
                user_data.get('middle_name'), user_data.get('phone'), created_by
            ))
            
            self.connection.commit()
            flag = True
            print(f"Пользователь {user_data['username']} успешно создан")
            
        except Exception as err:
            print("[ERROR]: Ошибка создания пользователя:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def check_user_exists(self, username: str) -> bool:
        """Проверка существования пользователя по имени"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            select_query = "SELECT EXISTS(SELECT 1 FROM users WHERE username = ?)"
            cursor.execute(select_query, (username,))
            flag = bool(cursor.fetchone()[0])
        except Exception as err:
            print("[ERROR]: Ошибка проверки пользователя:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Аутентификация пользователя по логину и паролю.
        
        Возвращает:
            Optional[Dict[str, Any]]: Данные пользователя и его роль при успехе, иначе None.
        """
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT u.id, u.username, u.password_hash, u.salt, u.role_id, u.first_name, 
                       u.last_name, u.is_active, r.role_name, r.permissions
                FROM users u
                JOIN user_roles r ON u.role_id = r.id
                WHERE u.username = ? AND u.is_active = 1
            """
            cursor.execute(query, (username,))
            user = cursor.fetchone()
            
            if user:
                # Проверяем пароль
                password_hash = hashlib.sha256((password + user[3]).encode()).hexdigest()
                if password_hash == user[2]:
                    return {
                        'id': user[0],
                        'username': user[1],
                        'role_id': user[4],
                        'first_name': user[5],
                        'last_name': user[6],
                        'is_active': bool(user[7]),
                        'role_name': user[8],
                        'permissions': json.loads(user[9]) if user[9] else {}
                    }
            return None
        except Exception as err:
            print("[ERROR]: Ошибка аутентификации:", err)
            return None
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Получение пользователя по ID"""
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT u.id, u.username, u.email, u.role_id, u.first_name, u.last_name, 
                       u.middle_name, u.phone, u.is_active, u.created_at, r.role_name
                FROM users u
                JOIN user_roles r ON u.role_id = r.id
                WHERE u.id = ?
            """
            cursor.execute(query, (user_id,))
            user = cursor.fetchone()
            
            if user:
                return {
                    'id': user[0], 'username': user[1], 'email': user[2], 'role_id': user[3],
                    'first_name': user[4], 'last_name': user[5], 'middle_name': user[6],
                    'phone': user[7], 'is_active': user[8], 'created_at': user[9],
                    'role_name': user[10]
                }
            return None
            
        except Exception as err:
            print("[ERROR]: Ошибка получения пользователя:", err)
            return None
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def update_user(self, user_id: int, user_data: Dict[str, Any], updated_by: int) -> bool:
        """Обновление пользователя"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Формируем запрос обновления
            update_fields = []
            params = []
            
            for field, value in user_data.items():
                if field in ['first_name', 'last_name', 'middle_name', 'email', 'phone', 'role_id']:
                    update_fields.append(f"{field} = ?")
                    params.append(value)
            
            if update_fields:
                update_fields.append("updated_at = CURRENT_TIMESTAMP")
                update_fields.append("updated_by = ?")
                params.extend([updated_by, user_id])
                
                query = f"UPDATE users SET {', '.join(update_fields)} WHERE id = ?"
                cursor.execute(query, params)
                self.connection.commit()
                flag = True
                print(f"Пользователь {user_id} успешно обновлен")
            
        except Exception as err:
            print("[ERROR]: Ошибка обновления пользователя:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def delete_user(self, user_id: int, deleted_by: int) -> bool:
        """Удаление пользователя (мягкое удаление)"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = "UPDATE users SET is_active = 0, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE id = ?"
            cursor.execute(query, (deleted_by, user_id))
            self.connection.commit()
            flag = True
            print(f"Пользователь {user_id} успешно деактивирован")
            
        except Exception as err:
            print("[ERROR]: Ошибка удаления пользователя:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def get_all_users(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """Получение всех пользователей"""
        try:
            users = []
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT u.id, u.username, u.email, u.role_id, u.first_name, u.last_name, 
                       u.middle_name, u.phone, u.is_active, u.created_at, r.role_name
                FROM users u
                JOIN user_roles r ON u.role_id = r.id
            """
            
            if active_only:
                query += " WHERE u.is_active = 1"
            
            query += " ORDER BY u.created_at DESC"
            
            cursor.execute(query)
            results = cursor.fetchall()
            
            for user in results:
                users.append({
                    'id': user[0], 'username': user[1], 'email': user[2], 'role_id': user[3],
                    'first_name': user[4], 'last_name': user[5], 'middle_name': user[6],
                    'phone': user[7], 'is_active': user[8], 'created_at': user[9],
                    'role_name': user[10]
                })
            
            return users
            
        except Exception as err:
            print("[ERROR]: Ошибка получения пользователей:", err)
            return []
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    # =====================================ПАЦИЕНТЫ=====================================
    
    def create_patient(self, patient_data: Dict[str, Any], created_by: int) -> bool:
        """Создание нового пациента"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Генерируем GUID для пациента
            guid = str(uuid.uuid4())
            
            query = """
                INSERT INTO patients (guid, first_name, last_name, middle_name, date_of_birth,
                                   sex, phone, email, address, passport_series, passport_number,
                                   snils, oms_policy, additional_info, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            cursor.execute(query, (
                guid, patient_data['first_name'], patient_data['last_name'],
                patient_data.get('middle_name'), patient_data['date_of_birth'],
                patient_data['sex'], patient_data.get('phone'), patient_data.get('email'),
                patient_data.get('address'), patient_data.get('passport_series'),
                patient_data.get('passport_number'), patient_data.get('snils'),
                patient_data.get('oms_policy'), patient_data.get('additional_info'),
                created_by
            ))
            
            self.connection.commit()
            flag = True
            print(f"Пациент {patient_data['last_name']} {patient_data['first_name']} успешно создан")
            
        except Exception as err:
            print("[ERROR]: Ошибка создания пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def check_patient_exists(self, phone: str = None, snils: str = None, guid: str = None) -> bool:
        """Проверка существования пациента"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            if guid:
                query = "SELECT EXISTS(SELECT 1 FROM patients WHERE guid = ?)"
                cursor.execute(query, (guid,))
            elif phone:
                print(f'phone={phone}')
                query = "SELECT EXISTS(SELECT 1 FROM patients WHERE phone = ?)"
                cursor.execute(query, (phone,))
            elif snils:
                query = "SELECT EXISTS(SELECT 1 FROM patients WHERE snils = ?)"
                cursor.execute(query, (snils,))
            else:
                return False
            
            flag = bool(cursor.fetchone()[0])
        except Exception as err:
            print("[ERROR]: Ошибка проверки пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag

    def get_patient_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Получение пациента по номеру телефона"""
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT p.id, p.guid, p.first_name, p.last_name, p.middle_name, p.date_of_birth,
                       p.sex, p.phone, p.email, p.address, p.snils, p.oms_policy, p.is_active,
                       p.created_at, u.username as created_by_username
                FROM patients p
                LEFT JOIN users u ON p.created_by = u.id
                WHERE p.phone = ? AND p.is_active = 1
            """
            cursor.execute(query, (phone,))
            patient = cursor.fetchone()
            
            if patient:
                return {
                    'id': patient[0], 'guid': patient[1], 'first_name': patient[2],
                    'last_name': patient[3], 'middle_name': patient[4], 'date_of_birth': patient[5],
                    'sex': patient[6], 'phone': patient[7], 'email': patient[8], 'address': patient[9],
                    'snils': patient[10], 'oms_policy': patient[11], 'is_active': patient[12],
                    'created_at': patient[13], 'created_by_username': patient[14]
                }
            return None
            
        except Exception as err:
            print("[ERROR]: Ошибка получения пациента:", err)
            return None
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def get_patient_by_guid(self, guid: str) -> Optional[Dict[str, Any]]:
        """Получение пациента по GUID"""
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT p.id, p.guid, p.first_name, p.last_name, p.middle_name, p.date_of_birth,
                       p.sex, p.phone, p.email, p.address, p.snils, p.oms_policy, p.is_active,
                       p.created_at, u.username as created_by_username
                FROM patients p
                LEFT JOIN users u ON p.created_by = u.id
                WHERE p.guid = ? AND p.is_active = 1
            """
            cursor.execute(query, (guid,))
            patient = cursor.fetchone()
            
            if patient:
                return {
                    'id': patient[0], 'guid': patient[1], 'first_name': patient[2],
                    'last_name': patient[3], 'middle_name': patient[4], 'date_of_birth': patient[5],
                    'sex': patient[6], 'phone': patient[7], 'email': patient[8], 'address': patient[9],
                    'snils': patient[10], 'oms_policy': patient[11], 'is_active': patient[12],
                    'created_at': patient[13], 'created_by_username': patient[14]
                }
            return None
            
        except Exception as err:
            print("[ERROR]: Ошибка получения пациента по GUID:", err)
            return None
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def update_patient(self, patient_id: int, patient_data: Dict[str, Any], updated_by: int) -> bool:
        """Обновление данных пациента"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Формируем запрос обновления
            update_fields = []
            params = []
            
            for field, value in patient_data.items():
                if field in ['first_name', 'last_name', 'middle_name', 'date_of_birth', 'sex',
                           'phone', 'email', 'address', 'passport_series', 'passport_number',
                           'snils', 'oms_policy', 'additional_info']:
                    update_fields.append(f"{field} = ?")
                    params.append(value)
            
            if update_fields:
                update_fields.append("updated_at = CURRENT_TIMESTAMP")
                update_fields.append("updated_by = ?")
                params.extend([updated_by, patient_id])
                
                query = f"UPDATE patients SET {', '.join(update_fields)} WHERE id = ?"
                cursor.execute(query, params)
                self.connection.commit()
                flag = True
                print(f"Пациент {patient_id} успешно обновлен")
            
        except Exception as err:
            print("[ERROR]: Ошибка обновления пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def delete_patient(self, patient_id: int, deleted_by: int) -> bool:
        """Удаление пациента (мягкое удаление)"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = "UPDATE patients SET is_active = 0, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE id = ?"
            cursor.execute(query, (deleted_by, patient_id))
            self.connection.commit()
            flag = True
            print(f"Пациент {patient_id} успешно деактивирован")
            
        except Exception as err:
            print("[ERROR]: Ошибка удаления пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def search_patients(self, search_term: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Поиск пациентов по ФИО или номеру телефона"""
        try:
            patients = []
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT p.id, p.guid, p.first_name, p.last_name, p.middle_name, p.date_of_birth,
                       p.sex, p.phone, p.snils, p.is_active, p.created_at
                FROM patients p
                WHERE p.is_active = 1 AND (
                    p.first_name LIKE ? OR p.last_name LIKE ? OR p.middle_name LIKE ? OR
                    p.phone LIKE ? OR p.snils LIKE ?
                )
                ORDER BY p.last_name, p.first_name
                LIMIT ?
            """
            
            search_pattern = f"%{search_term}%"
            cursor.execute(query, (search_pattern, search_pattern, search_pattern,
                                 search_pattern, search_pattern, limit))
            results = cursor.fetchall()
            
            for patient in results:
                patients.append({
                    'id': patient[0], 'guid': patient[1], 'first_name': patient[2],
                    'last_name': patient[3], 'middle_name': patient[4], 'date_of_birth': patient[5],
                    'sex': patient[6], 'phone': patient[7], 'snils': patient[8],
                    'is_active': patient[9], 'created_at': patient[10]
                })
            
            return patients
            
        except Exception as err:
            print("[ERROR]: Ошибка поиска пациентов:", err)
            return []
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def get_all_patients(self, active_only: bool = True, limit: int = 100) -> List[Dict[str, Any]]:
        """Получение всех пациентов"""
        try:
            patients = []
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT p.id, p.guid, p.first_name, p.last_name, p.middle_name, p.date_of_birth,
                       p.sex, p.phone, p.snils, p.is_active, p.created_at
                FROM patients p
            """
            
            if active_only:
                query += " WHERE p.is_active = 1"
            
            query += " ORDER BY p.last_name, p.first_name LIMIT ?"
            
            cursor.execute(query, (limit,))
            results = cursor.fetchall()
            
            for patient in results:
                patients.append({
                    'id': patient[0], 'guid': patient[1], 'first_name': patient[2],
                    'last_name': patient[3], 'middle_name': patient[4], 'date_of_birth': patient[5],
                    'sex': patient[6], 'phone': patient[7], 'snils': patient[8],
                    'is_active': patient[9], 'created_at': patient[10]
                })
            
            return patients
            
        except Exception as err:
            print("[ERROR]: Ошибка получения пациентов:", err)
            return []
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    # =====================================ОБСЛЕДОВАНИЯ=====================================
    
    def create_inspection(self, inspection_data: Dict[str, Any], created_by: int) -> bool:
        """Создание нового обследования"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Генерируем GUID для обследования
            guid = str(uuid.uuid4())
            
            # Шифруем результаты обследования
            if inspection_data.get('results'):
                encrypted_results = self.crypto_manager.encrypt_json(
                    inspection_data['results'], context="medical"
                )
                encrypted_results_str = json.dumps(encrypted_results)
            else:
                encrypted_results_str = None
            
            query = """
                INSERT INTO inspections (guid, patient_id, doctor_id, inspection_date, 
                                       inspection_type, results, encrypted_results, status, 
                                       notes, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            cursor.execute(query, (
                guid, inspection_data['patient_id'], inspection_data['doctor_id'],
                inspection_data['inspection_date'], inspection_data['inspection_type'],
                json.dumps(inspection_data.get('results', {})), encrypted_results_str,
                inspection_data.get('status', 'completed'), inspection_data.get('notes'),
                created_by
            ))
            
            self.connection.commit()
            flag = True
            print(f"Обследование {guid} успешно создано")
            
        except Exception as err:
            print("[ERROR]: Ошибка создания обследования:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def get_inspection_by_guid(self, guid: str) -> Optional[Dict[str, Any]]:
        """Получение обследования по GUID"""
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT i.id, i.guid, i.patient_id, i.doctor_id, i.inspection_date,
                       i.inspection_type, i.status, i.notes, i.created_at,
                       p.first_name as patient_first_name, p.last_name as patient_last_name,
                       u.first_name as doctor_first_name, u.last_name as doctor_last_name
                FROM inspections i
                JOIN patients p ON i.patient_id = p.id
                JOIN users u ON i.doctor_id = u.id
                WHERE i.guid = ?
            """
            cursor.execute(query, (guid,))
            inspection = cursor.fetchone()
            
            if inspection:
                return {
                    'id': inspection[0], 'guid': inspection[1], 'patient_id': inspection[2],
                    'doctor_id': inspection[3], 'inspection_date': inspection[4],
                    'inspection_type': inspection[5], 'status': inspection[6],
                    'notes': inspection[7], 'created_at': inspection[8],
                    'patient_first_name': inspection[9], 'patient_last_name': inspection[10],
                    'doctor_first_name': inspection[11], 'doctor_last_name': inspection[12]
                }
            return None
            
        except Exception as err:
            print("[ERROR]: Ошибка получения обследования:", err)
            return None
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def get_inspection_results(self, guid: str) -> Optional[Dict[str, Any]]:
        """Получение зашифрованных результатов обследования"""
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = "SELECT encrypted_results FROM inspections WHERE guid = ?"
            cursor.execute(query, (guid,))
            result = cursor.fetchone()
            
            if result and result[0]:
                encrypted_data = json.loads(result[0])
                decrypted_data = self.crypto_manager.decrypt_json(encrypted_data)
                return decrypted_data
            return None
            
        except Exception as err:
            print("[ERROR]: Ошибка получения результатов обследования:", err)
            return None
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def update_inspection(self, inspection_id: int, inspection_data: Dict[str, Any], updated_by: int) -> bool:
        """Обновление обследования"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Если обновляются результаты, перешифровываем их
            if 'results' in inspection_data:
                encrypted_results = self.crypto_manager.encrypt_json(
                    inspection_data['results'], context="medical"
                )
                inspection_data['encrypted_results'] = json.dumps(encrypted_results)
            
            # Формируем запрос обновления
            update_fields = []
            params = []
            
            for field, value in inspection_data.items():
                if field in ['inspection_date', 'inspection_type', 'status', 'notes', 'encrypted_results']:
                    update_fields.append(f"{field} = ?")
                    params.append(value)
            
            if update_fields:
                update_fields.append("updated_at = CURRENT_TIMESTAMP")
                update_fields.append("updated_by = ?")
                params.extend([updated_by, inspection_id])
                
                query = f"UPDATE inspections SET {', '.join(update_fields)} WHERE id = ?"
                cursor.execute(query, params)
                self.connection.commit()
                flag = True
                print(f"Обследование {inspection_id} успешно обновлено")
            
        except Exception as err:
            print("[ERROR]: Ошибка обновления обследования:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def delete_inspection(self, inspection_id: int, deleted_by: int) -> bool:
        """Удаление обследования (мягкое удаление)"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Вместо удаления меняем статус на cancelled
            query = """
                UPDATE inspections 
                SET status = 'cancelled', updated_at = CURRENT_TIMESTAMP, updated_by = ? 
                WHERE id = ?
            """
            cursor.execute(query, (deleted_by, inspection_id))
            self.connection.commit()
            flag = True
            print(f"Обследование {inspection_id} отменено")
            
        except Exception as err:
            print("[ERROR]: Ошибка удаления обследования:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def get_patient_inspections(self, patient_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Получение всех обследований пациента"""
        try:
            inspections = []
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT i.id, i.guid, i.inspection_date, i.inspection_type, i.status,
                       i.created_at, u.first_name as doctor_first_name, u.last_name as doctor_last_name
                FROM inspections i
                JOIN users u ON i.doctor_id = u.id
                WHERE i.patient_id = ? AND i.status != 'cancelled'
                ORDER BY i.inspection_date DESC
                LIMIT ?
            """
            
            cursor.execute(query, (patient_id, limit))
            results = cursor.fetchall()
            
            for inspection in results:
                inspections.append({
                    'id': inspection[0], 'guid': inspection[1], 'inspection_date': inspection[2],
                    'inspection_type': inspection[3], 'status': inspection[4],
                    'created_at': inspection[5], 'doctor_first_name': inspection[6],
                    'doctor_last_name': inspection[7]
                })
            
            return inspections
            
        except Exception as err:
            print("[ERROR]: Ошибка получения обследований пациента:", err)
            return []
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def get_doctor_inspections(self, doctor_id: int, limit: int = 100) -> List[Dict[str, Any]]:
        """Получение всех обследований врача"""
        try:
            inspections = []
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT i.id, i.guid, i.inspection_date, i.inspection_type, i.status,
                       i.created_at, p.first_name as patient_first_name, p.last_name as patient_last_name
                FROM inspections i
                JOIN patients p ON i.patient_id = p.id
                WHERE i.doctor_id = ? AND i.status != 'cancelled'
                ORDER BY i.inspection_date DESC
                LIMIT ?
            """
            
            cursor.execute(query, (doctor_id, limit))
            results = cursor.fetchall()
            
            for inspection in results:
                inspections.append({
                    'id': inspection[0], 'guid': inspection[1], 'inspection_date': inspection[2],
                    'inspection_type': inspection[3], 'status': inspection[4],
                    'created_at': inspection[5], 'patient_first_name': inspection[6],
                    'patient_last_name': inspection[7]
                })
            
            return inspections
            
        except Exception as err:
            print("[ERROR]: Ошибка получения обследований врача:", err)
            return []
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def search_inspections(self, search_term: str, inspection_type: str = None, 
                          date_from: str = None, date_to: str = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Поиск обследований по различным критериям"""
        try:
            inspections = []
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT i.id, i.guid, i.inspection_date, i.inspection_type, i.status,
                       i.created_at, p.first_name as patient_first_name, p.last_name as patient_last_name,
                       u.first_name as doctor_first_name, u.last_name as doctor_last_name
                FROM inspections i
                JOIN patients p ON i.patient_id = p.id
                JOIN users u ON i.doctor_id = u.id
                WHERE i.status != 'cancelled'
            """
            
            params = []
            
            if search_term:
                query += " AND (p.first_name LIKE ? OR p.last_name LIKE ? OR p.middle_name LIKE ?)"
                search_pattern = f"%{search_term}%"
                params.extend([search_pattern, search_pattern, search_pattern])
            
            if inspection_type:
                query += " AND i.inspection_type = ?"
                params.append(inspection_type)
            
            if date_from:
                query += " AND DATE(i.inspection_date) >= ?"
                params.append(date_from)
            
            if date_to:
                query += " AND DATE(i.inspection_date) <= ?"
                params.append(date_to)
            
            query += " ORDER BY i.inspection_date DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            
            for inspection in results:
                inspections.append({
                    'id': inspection[0], 'guid': inspection[1], 'inspection_date': inspection[2],
                    'inspection_type': inspection[3], 'status': inspection[4],
                    'created_at': inspection[5], 'patient_first_name': inspection[6],
                    'patient_last_name': inspection[7], 'doctor_first_name': inspection[8],
                    'doctor_last_name': inspection[9]
                })
            
            return inspections
            
        except Exception as err:
            print("[ERROR]: Ошибка поиска обследований:", err)
            return []
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    # =====================================АУДИТ И СТАТИСТИКА=====================================
    
    def get_audit_log(self, table_name: str = None, user_id: int = None, 
                      action: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Получение журнала аудита"""
        try:
            audit_entries = []
            self.make_connection()
            cursor = self.connection.cursor()
            
            query = """
                SELECT a.id, a.timestamp, a.user_id, a.action, a.table_name, a.record_id,
                       a.old_values, a.new_values, u.username as user_username
                FROM audit_log a
                LEFT JOIN users u ON a.user_id = u.id
                WHERE 1=1
            """
            
            params = []
            
            if table_name:
                query += " AND a.table_name = ?"
                params.append(table_name)
            
            if user_id:
                query += " AND a.user_id = ?"
                params.append(user_id)
            
            if action:
                query += " AND a.action = ?"
                params.append(action)
            
            query += " ORDER BY a.timestamp DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            
            for entry in results:
                audit_entries.append({
                    'id': entry[0], 'timestamp': entry[1], 'user_id': entry[2],
                    'action': entry[3], 'table_name': entry[4], 'record_id': entry[5],
                    'old_values': json.loads(entry[6]) if entry[6] else None,
                    'new_values': json.loads(entry[7]) if entry[7] else None,
                    'user_username': entry[8]
                })
            
            return audit_entries
            
        except Exception as err:
            print("[ERROR]: Ошибка получения журнала аудита:", err)
            return []
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Получение статистики базы данных"""
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Получаем статистику по пользователям
            cursor.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
            active_users = cursor.fetchone()[0]
            
            # Получаем статистику по пациентам
            cursor.execute("SELECT COUNT(*) FROM patients WHERE is_active = 1")
            active_patients = cursor.fetchone()[0]
            
            # Получаем статистику по обследованиям
            cursor.execute("SELECT COUNT(*) FROM inspections WHERE status = 'completed'")
            completed_inspections = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM inspections WHERE status = 'in_progress'")
            in_progress_inspections = cursor.fetchone()[0]
            
            # Получаем статистику по аудиту
            cursor.execute("SELECT COUNT(*) FROM audit_log WHERE DATE(timestamp) = DATE('now')")
            today_audit_entries = cursor.fetchone()[0]
            
            stats = {
                'active_users': active_users,
                'active_patients': active_patients,
                'completed_inspections': completed_inspections,
                'in_progress_inspections': in_progress_inspections,
                'today_audit_entries': today_audit_entries,
                'total_encrypted_data': completed_inspections  # Все результаты обследований зашифрованы
            }
            
            return stats
            
        except Exception as err:
            print("[ERROR]: Ошибка получения статистики:", err)
            return {}
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    # =====================================СОВМЕСТИМОСТЬ С СТАРЫМ КОДОМ=====================================
    
    def update_result(self, guid, data):
        """Обновление результата (для совместимости со старым кодом)"""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Шифруем обновленные данные
            if isinstance(data, str):
                result_json = json.loads(data)
            else:
                result_json = data
            
            encrypted_result = self.crypto_manager.encrypt_json(result_json, context="medical")
            encrypted_result_str = json.dumps(encrypted_result)
            
            # Обновляем в таблице inspections
            query = "UPDATE inspections SET results = ?, encrypted_results = ?, updated_at = CURRENT_TIMESTAMP WHERE guid = ?"
            cursor.execute(query, (json.dumps(data), encrypted_result_str, guid))
            self.connection.commit()
            count = cursor.rowcount
            flag = True
            print(count, "Зашифрованная запись успешно обновлена в SQLite")
        except Exception as err:
            print("[ERROR]: Ошибка обновления зашифрованного результата в SQLite:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def get_encrypted_result(self, guid):
        """Получение зашифрованного результата по GUID (для совместимости)"""
        return self.get_inspection_results(guid)
    
    def get_all_encrypted_results(self):
        """Получение всех зашифрованных результатов (для совместимости)"""
        try:
            results = []
            self.make_connection()
            cursor = self.connection.cursor()
            query = "SELECT guid, encrypted_results FROM inspections WHERE encrypted_results IS NOT NULL"
            cursor.execute(query)
            encrypted_results = cursor.fetchall()
            
            for guid, encrypted_str in encrypted_results:
                if encrypted_str:
                    encrypted_data = json.loads(encrypted_str)
                    decrypted_data = self.crypto_manager.decrypt_json(encrypted_data)
                    results.append({
                        'guid': guid,
                        'data': decrypted_data
                    })
            
            return results
            
        except Exception as err:
            print("[ERROR]: Ошибка получения всех зашифрованных результатов из SQLite:", err)
            return []
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def get_encryption_stats(self):
        """Получение статистики шифрования (для совместимости)"""
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Получаем статистику из таблицы inspections
            cursor.execute("SELECT COUNT(*) FROM inspections")
            total_results = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM inspections WHERE encrypted_results IS NOT NULL")
            encrypted_results = cursor.fetchone()[0]
            
            if total_results > 0:
                encryption_percentage = (encrypted_results / total_results) * 100
            else:
                encryption_percentage = 0
            
            stats = {
                'total_results': total_results,
                'encrypted_results': encrypted_results,
                'encryption_percentage': encryption_percentage
            }
            
            return stats
            
        except Exception as err:
            print("[ERROR]: Ошибка получения статистики шифрования из SQLite:", err)
            return {'total_results': 0, 'encrypted_results': 0, 'encryption_percentage': 0}
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    # =====================================СОВМЕСТИМОСТЬ СО СТАРЫМ КОДОМ=====================================
    
    def check_patient(self, phone):
        """Проверка существования пациента по номеру телефона (для совместимости)"""
        return self.check_patient_exists(phone=phone)
    
    def select_patient_by_phone(self, phone):
        """Получение пациента по номеру телефона (для совместимости)"""
        return self.get_patient_by_phone(phone)
    
    def insert_result(self, data):
        """Вставка результата (для совместимости)"""
        try:
            # Преобразуем старый формат в новый
            inspection_data = {
                'patient_id': data.get('PATIENT_ID'),
                'doctor_id': 1,  # По умолчанию
                'inspection_date': data.get('DATE', datetime.now().isoformat()),
                'inspection_type': 'ophthalmology',  # По умолчанию
                'results': data.get('RESULT', {}),
                'status': 'completed'
            }
            
            return self.create_inspection(inspection_data, created_by=1)
            
        except Exception as err:
            print("[ERROR]: Ошибка вставки результата:", err)
            return False
