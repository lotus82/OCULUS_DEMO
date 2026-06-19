#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Функции для работы с базой данных OCULUS
Интеграция с интерфейсом Tkinter
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path

# Добавляем путь к модулям проекта
sys.path.append(str(Path(__file__).parent.parent.parent))

from api.bd_sqlite import BdSqlite

class DatabaseApp:
    """
    Класс для работы с базой данных через интерфейс
    """
    
    def __init__(self, base_folder: str = None):
        if base_folder is None:
            base_folder = str(Path(__file__).parent.parent.parent)
        
        self.db = BdSqlite(base_folder=base_folder, database='data.db')
        self.current_user_id = 1  # ID текущего пользователя (по умолчанию admin)
    
    def set_current_user(self, user_id: int):
        """Установка текущего пользователя для аудита"""
        self.current_user_id = user_id
    
    # =====================================ПОЛЬЗОВАТЕЛИ=====================================
    
    def get_users_list(self, search_term: str = "", role_filter: str = "", active_only: bool = True):
        """Получение списка пользователей с фильтрацией"""
        try:
            users = self.db.get_all_users(active_only=active_only)
            
            # Фильтрация по поисковому запросу
            if search_term:
                filtered_users = []
                for user in users:
                    if (search_term.lower() in user['username'].lower() or
                        search_term.lower() in user['first_name'].lower() or
                        search_term.lower() in user['last_name'].lower() or
                        search_term.lower() in user['email'].lower() if user['email'] else False):
                        filtered_users.append(user)
                users = filtered_users
            
            # Фильтрация по роли
            if role_filter:
                users = [user for user in users if user['role_name'] == role_filter]
            
            return users
        except Exception as e:
            print(f"[ERROR]: Ошибка получения списка пользователей: {e}")
            return []
    
    def create_user(self, user_data: dict):
        """Создание нового пользователя"""
        try:
            success = self.db.create_user(user_data, self.current_user_id)
            if success:
                # Логируем создание в аудит
                self._log_audit('CREATE', 'users', None, user_data)
            return success
        except Exception as e:
            print(f"[ERROR]: Ошибка создания пользователя: {e}")
            return False
    
    def update_user(self, user_id: int, user_data: dict):
        """Обновление пользователя"""
        try:
            # Получаем старые данные для аудита
            old_user = self.db.get_user_by_id(user_id)
            
            success = self.db.update_user(user_id, user_data, self.current_user_id)
            if success:
                # Логируем обновление в аудит
                self._log_audit('UPDATE', 'users', user_id, old_user, user_data)
            return success
        except Exception as e:
            print(f"[ERROR]: Ошибка обновления пользователя: {e}")
            return False
    
    def delete_user(self, user_id: int):
        """Удаление пользователя (мягкое)"""
        try:
            # Получаем старые данные для аудита
            old_user = self.db.get_user_by_id(user_id)
            
            success = self.db.delete_user(user_id, self.current_user_id)
            if success:
                # Логируем удаление в аудит
                self._log_audit('DELETE', 'users', user_id, old_user)
            return success
        except Exception as e:
            print(f"[ERROR]: Ошибка удаления пользователя: {e}")
            return False
    
    def get_user_roles(self):
        """Получение списка ролей"""
        try:
            # Простой список ролей для интерфейса
            return [
                {'id': 1, 'name': 'administrator', 'display': 'Администратор'},
                {'id': 2, 'name': 'operator', 'display': 'Оператор'},
                {'id': 3, 'name': 'doctor', 'display': 'Врач'}
            ]
        except Exception as e:
            print(f"[ERROR]: Ошибка получения ролей: {e}")
            return []
    
    # =====================================ПАЦИЕНТЫ=====================================
    
    def get_patients_list(self, search_term: str = "", active_only: bool = True, limit: int = 100):
        """Получение списка пациентов с фильтрацией"""
        try:
            if search_term:
                patients = self.db.search_patients(search_term, limit=limit)
            else:
                patients = self.db.get_all_patients(active_only=active_only, limit=limit)
            
            return patients
        except Exception as e:
            print(f"[ERROR]: Ошибка получения списка пациентов: {e}")
            return []
    
    def create_patient(self, patient_data: dict):
        """Создание нового пациента"""
        try:
            success = self.db.create_patient(patient_data, self.current_user_id)
            if success:
                # Логируем создание в аудит
                self._log_audit('CREATE', 'patients', None, patient_data)
            return success
        except Exception as e:
            print(f"[ERROR]: Ошибка создания пациента: {e}")
            return False
    
    def update_patient(self, patient_id: int, patient_data: dict):
        """Обновление пациента"""
        try:
            # Получаем старые данные для аудита
            old_patient = self.db.get_patient_by_guid(patient_data.get('guid', ''))
            
            success = self.db.update_patient(patient_id, patient_data, self.current_user_id)
            if success:
                # Логируем обновление в аудит
                self._log_audit('UPDATE', 'patients', patient_id, old_patient, patient_data)
            return success
        except Exception as e:
            print(f"[ERROR]: Ошибка обновления пациента: {e}")
            return False
    
    def delete_patient(self, patient_id: int):
        """Удаление пациента (мягкое)"""
        try:
            # Получаем старые данные для аудита
            patients = self.db.get_all_patients(active_only=False)
            old_patient = next((p for p in patients if p['id'] == patient_id), None)
            
            success = self.db.delete_patient(patient_id, self.current_user_id)
            if success:
                # Логируем удаление в аудит
                self._log_audit('DELETE', 'patients', patient_id, old_patient)
            return success
        except Exception as e:
            print(f"[ERROR]: Ошибка удаления пациента: {e}")
            return False
    
    def get_patient_by_id(self, patient_id: int):
        """Получение пациента по ID"""
        try:
            patients = self.db.get_all_patients(active_only=False)
            return next((p for p in patients if p['id'] == patient_id), None)
        except Exception as e:
            print(f"[ERROR]: Ошибка получения пациента: {e}")
            return None
    
    # =====================================ОБСЛЕДОВАНИЯ=====================================
    
    def get_inspections_list(self, search_term: str = "", inspection_type: str = "", 
                            date_from: str = "", date_to: str = "", limit: int = 100):
        """Получение списка обследований с фильтрацией"""
        try:
            inspections = self.db.search_inspections(
                search_term=search_term,
                inspection_type=inspection_type,
                date_from=date_from,
                date_to=date_to,
                limit=limit
            )
            return inspections
        except Exception as e:
            print(f"[ERROR]: Ошибка получения списка обследований: {e}")
            return []
    
    def create_inspection(self, inspection_data: dict):
        """Создание нового обследования"""
        try:
            success = self.db.create_inspection(inspection_data, self.current_user_id)
            if success:
                # Логируем создание в аудит
                self._log_audit('CREATE', 'inspections', None, inspection_data)
            return success
        except Exception as e:
            print(f"[ERROR]: Ошибка создания обследования: {e}")
            return False
    
    def update_inspection(self, inspection_id: int, inspection_data: dict):
        """Обновление обследования"""
        try:
            # Получаем старые данные для аудита
            old_inspection = self.db.get_inspection_by_guid(inspection_data.get('guid', ''))
            
            success = self.db.update_inspection(inspection_id, inspection_data, self.current_user_id)
            if success:
                # Логируем обновление в аудите
                self._log_audit('UPDATE', 'inspections', inspection_id, old_inspection, inspection_data)
            return success
        except Exception as e:
            print(f"[ERROR]: Ошибка обновления обследования: {e}")
            return False
    
    def delete_inspection(self, inspection_id: int):
        """Удаление обследования (мягкое)"""
        try:
            # Получаем старые данные для аудита
            inspections = self.db.search_inspections("", limit=1000)
            old_inspection = next((i for i in inspections if i['id'] == inspection_id), None)
            
            success = self.db.delete_inspection(inspection_id, self.current_user_id)
            if success:
                # Логируем удаление в аудит
                self._log_audit('DELETE', 'inspections', inspection_id, old_inspection)
            return success
        except Exception as e:
            print(f"[ERROR]: Ошибка удаления обследования: {e}")
            return False
    
    def get_inspection_results(self, guid: str):
        """Получение результатов обследования"""
        try:
            return self.db.get_inspection_results(guid)
        except Exception as e:
            print(f"[ERROR]: Ошибка получения результатов обследования: {e}")
            return None
    
    def get_inspection_types(self):
        """Получение типов обследований"""
        try:
            # Простой список типов для интерфейса
            return [
                'ophthalmology',
                'retinography',
                'tonometry',
                'perimetry',
                'biometry',
                'other'
            ]
        except Exception as e:
            print(f"[ERROR]: Ошибка получения типов обследований: {e}")
            return []
    
    # =====================================АУДИТ И СТАТИСТИКА=====================================
    
    def get_audit_log(self, table_name: str = "", user_id: int = None, 
                      action: str = "", limit: int = 100):
        """Получение журнала аудита"""
        try:
            return self.db.get_audit_log(
                table_name=table_name if table_name else None,
                user_id=user_id,
                action=action if action else None,
                limit=limit
            )
        except Exception as e:
            print(f"[ERROR]: Ошибка получения журнала аудита: {e}")
            return []
    
    def get_database_stats(self):
        """Получение статистики базы данных"""
        try:
            return self.db.get_database_stats()
        except Exception as e:
            print(f"[ERROR]: Ошибка получения статистики: {e}")
            return {}
    
    def get_encryption_stats(self):
        """Получение статистики шифрования"""
        try:
            return self.db.get_encryption_stats()
        except Exception as e:
            print(f"[ERROR]: Ошибка получения статистики шифрования: {e}")
            return {}
    
    # =====================================ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ=====================================
    
    def _log_audit(self, action: str, table_name: str, record_id: int, 
                   old_values: dict = None, new_values: dict = None):
        """Логирование действий в аудит"""
        try:
            # Создаем запись аудита
            audit_data = {
                'user_id': self.current_user_id,
                'action': action,
                'table_name': table_name,
                'record_id': record_id,
                'old_values': json.dumps(old_values) if old_values else None,
                'new_values': json.dumps(new_values) if new_values else None,
                'timestamp': datetime.now().isoformat()
            }
            
            # Здесь можно добавить прямую запись в таблицу аудита
            # или использовать существующий механизм через триггеры
            
        except Exception as e:
            print(f"[ERROR]: Ошибка логирования аудита: {e}")
    
    def format_date(self, date_str: str):
        """Форматирование даты для отображения"""
        try:
            if not date_str:
                return ""
            
            # Парсим ISO формат
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return dt.strftime('%d.%m.%Y %H:%M:%S')
        except:
            return date_str
    
    def format_phone(self, phone: str):
        """Форматирование телефона для отображения"""
        try:
            if not phone:
                return ""
            
            # Убираем все кроме цифр
            digits = ''.join(filter(str.isdigit, phone))
            
            if len(digits) == 11 and digits.startswith('7'):
                return f"+7 ({digits[1:4]}) {digits[4:7]}-{digits[7:9]}-{digits[9:11]}"
            elif len(digits) == 10:
                return f"+7 ({digits[0:3]}) {digits[3:6]}-{digits[6:8]}-{digits[8:10]}"
            else:
                return phone
        except:
            return phone
    
    def validate_email(self, email: str):
        """Валидация email"""
        try:
            if not email:
                return True
            
            import re
            pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            return re.match(pattern, email) is not None
        except:
            return False
    
    def validate_phone(self, phone: str):
        """Валидация телефона"""
        try:
            if not phone:
                return True
            
            # Убираем все кроме цифр
            digits = ''.join(filter(str.isdigit, phone))
            
            # Проверяем длину (10 или 11 цифр)
            return len(digits) in [10, 11]
        except:
            return False 