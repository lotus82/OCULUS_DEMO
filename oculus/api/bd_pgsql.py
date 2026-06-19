"""
Драйвер PostgreSQL для модуля данных OCULUS: выборки и проверки пациентов и обследований.
Шифрование полей поддерживается через `CryptoManager`.
"""
import os
import psycopg2
from psycopg2 import Error
import json
from typing import Dict, List, Any, Optional
from .crypto_manager import CryptoManager

class BdPgsql():

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return BdPgsql.instance

    # инициализация
    def __init__(self, **kwargs):
        self.user: str = kwargs['user']
        self.password: str = kwargs['password']
        self.host: str = kwargs['host']
        self.port: int = kwargs['port']
        self.database: str = kwargs['database']
        self.connection = None
        
        # Инициализируем менеджер шифрования
        self.crypto_manager = CryptoManager()

        # =====================================ПАЦИЕНТЫ=======================================

    # выполнение подключения
    def make_connection(self) -> None:
        """Создает соединение с PostgreSQL по переданным параметрам."""
        self.connection = psycopg2.connect(user=self.user,
                                           password=self.password,
                                           host=self.host,
                                           port=self.port,
                                           database=self.database)

    # конвертация данных в json
    def convert_dict_to_json(self, data_dict: dict) -> str:
        """Сериализует словарь в JSON-строку."""
        try:
            data_json = json.dumps(data_dict)
            return data_json
        except Exception as err:
            print("[ERROR]: Ошибка конвертации данных в json:", err)
            return data_dict  # type: ignore[return-value]





    # проверка на существование пациента по chat_id
    def check_patient_by_chat_id(self, chat_id: int) -> bool:
        """Проверяет существование пациента по chat_id."""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (chat_id,))
            flag = cursor.fetchone()[0]
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка проверки пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return bool(flag)

    # выборка пациента по chat_id
    def select_patient_by_chat_id(self, chat_id: int):
        """Возвращает запись пациента по chat_id либо None."""
        try:
            patient = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (chat_id,))
            patient = cursor.fetchone()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return patient





    # проверка на существование пациента по номеру медкарты
    def check_patient_by_card(self, card: str) -> bool:
        """Проверяет существование пациента по номеру медкарты."""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (card,))
            flag = cursor.fetchone()[0]
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка проверки пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return bool(flag)

    # выборка пациента по номеру медкарты
    def select_patient_by_card(self, card: str):
        """Возвращает запись пациента по номеру медкарты либо None."""
        try:
            patient = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (card,))
            patient = cursor.fetchone()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return patient




    # проверка на существование пациента по номеру телефона
    def check_patient(self, phone: str) -> bool:
        """Проверяет существование пациента по номеру телефона."""
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (phone,))
            flag = cursor.fetchone()[0]
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка проверки пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return bool(flag)

    # выборка пациента по номеру телефона
    def select_patient_by_phone(self, phone):
        try:
            patient = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (phone,))
            patient = cursor.fetchone()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return patient






    # выборка пациента по chat_id
    def select_patient(self, chat_id):
        try:
            patient = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (chat_id,))
            patient = cursor.fetchone()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return patient





    # выборка всех пациентов
    def select_patients(self):
        try:
            patients = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query)
            patients = [item for item in cursor.fetchall()]
            #print(patient)
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки пациентов:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return patients


    # добавление нового пациента
    def insert_patient(self, data):
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            query = ""
            cursor.execute(query, (data['NAME'],data['DATE_OF_BIRTH'],data['PHONE'],data['CHAT_ID'],data['ORG'],data['DOCTOR']))
            self.connection.commit()
            count = cursor.rowcount
            flag = True
            print(count, "Запись успешно добавлена в таблицу")
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка добавления пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    # изменение пациента
    def update_patient(self, data):
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            query = "UPDATE patients " \
                    "SET sex=%s, date_of_birth=%s, sph=%s, phone=%s, additional=%s " \
                    "WHERE id=%s"
            cursor.execute(query, (data['SEX'][0],data['DATE_OF_BIRTH'][0],float('0'+data['SPH'][0]),data['PHONE'][0],data['ADDITIONAL'][0],data['ID'][0]))
            self.connection.commit()
            count = cursor.rowcount
            flag = True
            print("Запись успешно отредактирована")
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка редактирования пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    # удаление пациента
    def delete_patient(self, id):
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            query = "DELETE FROM patients " \
                    "WHERE id=%s"
            cursor.execute(query, (id,))
            self.connection.commit()
            count = cursor.rowcount
            flag = True
            print("Запись успешно удалена")
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка удаления пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag

    # =====================================ВРАЧИ==========================================

    # выборка всех врачей
    def select_all_doctors(self):
        try:
            doctors = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = "select * from doctors"
            cursor.execute(postgresql_select_query)
            doctors = [item for item in cursor.fetchall()]
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки докторов:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return doctors

    # выборка врача по id
    def select_doctor(self, id):
        try:
            doctor = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (id,))
            doctor = cursor.fetchone()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки доктора:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return doctor

    # =====================================ОТВЕТЫ=========================================

    #
    def get_answer(self, id_patient):
        try:
            info = ''
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (id_patient, 5))
            info = cursor.fetchone()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки ответа:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return info

    # сохранение ответов
    def insert_answer(self, data):
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            query = "insert into answers " \
                    "(id_patient, type_answer, answer, conclusion) " \
                    "values (%s,%s,%s,%s)"
            cursor.execute(query,
                           (data['ID_PATIENT'], data['TYPE_ANSWER'], data['ANSWER'], data['CONCLUSION']))
            self.connection.commit()
            count = cursor.rowcount
            flag = True
            print(count, "Запись успешно добавлена в таблицу")
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка добавления ответа:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag

    # =====================================РЕЗУЛЬТАТЫ=====================================

    # сохранение результатов с шифрованием
    def insert_result(self, data):
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            
            # Шифруем результат обследования
            if isinstance(data['RESULT'], str):
                result_json = json.loads(data['RESULT'])
            else:
                result_json = data['RESULT']
            
            # Шифруем медицинские данные
            encrypted_result = self.crypto_manager.encrypt_json(result_json, context="medical")
            encrypted_result_str = json.dumps(encrypted_result)
            
            query = "insert into results " \
                    "(guid, date, patient_id, result, encrypted) " \
                    "values (%s,%s,%s,%s,%s)"
            cursor.execute(query, (
                data['GUID'], data['DATE'], data['PATIENT_ID'], 
                data['RESULT'], encrypted_result_str))
            self.connection.commit()
            count = cursor.rowcount
            flag = True
            print(count, "Зашифрованная запись успешно добавлена в таблицу")
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка добавления зашифрованного результата:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag

    # проверка на существование результатов пациента по его id
    def check_results(self, id):
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = "select exists (select true from results where patient_id = %s)"
            cursor.execute(postgresql_select_query, (id,))
            flag = cursor.fetchone()[0]
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка проверки наличия результатов пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    # выборка данных о результатах пациента по id
    def select_results_headers_by_period(self, date_min, date_max):
        try:
            resultats = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (date_min, date_max))
            resultats = cursor.fetchall()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки результатов пациента по дате:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return resultats

    # выборка данных о результатах пациента за период
    def select_results_by_period(self, date_min, date_max):
        try:
            resultats = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, (date_min, date_max))
            resultats = cursor.fetchall()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки результатов по дате:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return resultats

    # выборка данных о результатах пациента из файловой системы
    def select_results_from_folder(self, path):

        def get_list_dir(path):
            return [f for f in os.listdir(path) if os.path.isdir(os.path.join(path, f))]

        df = pd.DataFrame(columns=['№', 'ДАТА', 'ТЕЛЕФОН', 'uuid'])

        patients_list = get_list_dir(path)
        num = 1
        for patient in patients_list:
            dates_list = get_list_dir(os.path.join(path, patient))
            for date in dates_list:
                uuids_list = get_list_dir(os.path.join(path, patient, date))
                for guid in uuids_list:
                    df.loc[len(df.index)] = [str(num), date, patient, guid]
                    num+=1
        return df

    # выборка самих результатов по guid
    def select_results(self, guids_list):
        try:
            resultats = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, ((tuple(guids_list),)))
            resultats = cursor.fetchall()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки результатов:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return resultats
    
    # выборка всех результатов
    def select_results_all(self):
        try:
            resultats = []
            self.make_connection()
            cursor = self.connection.cursor()
            postgresql_select_query = ""
            cursor.execute(postgresql_select_query, ())
            resultats = cursor.fetchall()
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка выборки всех результатов:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return resultats
    
    # изменение результата
    def update_result(self, guid, data):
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
            
            query = "UPDATE results " \
                    "SET result=%s, encrypted=%s " \
                    "WHERE guid=%s"
            cursor.execute(query, (data, encrypted_result_str, guid))
            self.connection.commit()
            count = cursor.rowcount
            flag = True
            print("Зашифрованная запись успешно отредактирована")
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка редактирования зашифрованного результата:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
    
    def get_encrypted_result(self, guid):
        """Получение зашифрованного результата по GUID"""
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            query = "SELECT encrypted FROM results WHERE guid = %s"
            cursor.execute(query, (guid,))
            result = cursor.fetchone()
            
            if result and result[0]:
                encrypted_data = json.loads(result[0])
                decrypted_data = self.crypto_manager.decrypt_json(encrypted_data)
                return decrypted_data
            return None
            
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка получения зашифрованного результата:", err)
            return None
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
    
    def get_all_encrypted_results(self):
        """Получение всех зашифрованных результатов"""
        try:
            results = []
            self.make_connection()
            cursor = self.connection.cursor()
            query = "SELECT guid, encrypted FROM results WHERE encrypted IS NOT NULL"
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
            
        except (Exception, Error) as err:
            print("[ERROR]: Ошибка получения всех зашифрованных результатов:", err)
            return []
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()


    # добавление обследования
    def insert_inspection(self,
                          inspection_id: str,
                          id_patient: int,
                          date_inspection: str,
                          conclusion: str
                          ) -> Optional[str]:
        """
        Вставляет запись обследования в таблицу inspections.

        Args:
            inspection_id: ID обследования
            id_patient: ID пациента
            date_inspection: дата обследования
            conclusion: Заключение по результатам

        Returns:
            str: UUID созданной записи или None в случае ошибки
        """
        self.make_connection()
        try:
            cursor = self.connection.cursor()
            insert_query = """
                INSERT INTO inspections (id, id_patient, date_inspection, conclusion)
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(insert_query, (
                inspection_id,
                id_patient,
                date_inspection,
                conclusion
            ))
            self.connection.commit()
            print(f"✅ Обследование успешно добавлено с ID: {inspection_id}")
            return inspection_id
        except (Exception, Error) as err:
            print(f"❌ Ошибка при добавлении обследования: {err}")
            self.connection.rollback()
            return None
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()

    # добавление
    def insert_inspection_details(self,
                                  inspection_id: str,
                                  eye: int,
                                  id_parameter: int,
                                  value_parameter: str) -> bool:
        """
        Вставляет детали обследования в таблицу inspections_details.

        Args:
            inspection_id: UUID обследования
            eye: Глаз (0 - правый, 1 - левый)
            id_parameter: ID параметра
            value_parameter: Значение параметра

        Returns:
            bool: True если успешно, False в противном случае
        """
        # Если соединение закрыто или не создано, создаем новое
        if not self.connection or self.connection.closed:
            self.make_connection()
        
        try:
            cursor = self.connection.cursor()

            # SQL запрос для вставки
            insert_query = """
                INSERT INTO inspections_details (id, eye, id_parameter, value_parameter)
                VALUES (%s, %s, %s, %s)
            """

            cursor.execute(insert_query, (
                inspection_id,
                eye,
                id_parameter,
                value_parameter
            ))

            self.connection.commit()
            print(f"✅ Детали обследования добавлены: глаз={eye}, параметр={id_parameter}, значение={value_parameter}")
            cursor.close()
            return True
        except (Exception, Error) as err:
            print(f"❌ Ошибка при добавлении деталей обследования: {err}")
            if self.connection:
                self.connection.rollback()
            return False
