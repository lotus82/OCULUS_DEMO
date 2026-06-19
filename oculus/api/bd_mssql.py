import pyodbc
import os

class BdMssql:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return BdMssql.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.dsn = kwargs['dsn']
        self.user = kwargs['user']
        self.password = kwargs['password']
        self.database = kwargs['database']
        self.connection = None

    # выполнение подключения
    def make_connection(self):
        try:
            if os.name == 'nt':
                import pymssql
                self.connection = pymssql.connect(driver='SQLOLEDB', server='', user='', password='', database='', as_dict=True)
                conn_str = (
                    r'DRIVER={SQL Server};'
                    r'SERVER=DESKTOP-EK1TTQ5\MSSQLSERVER2;'
                    r'DATABASE=Hsp;'
                    r'USER=intemsys;'
                    r'PASSWORD=oculus;'
                    r'Trusted_Connection=yes;'
                )
                #self.connection = pyodbc.connect(conn_str)
                #self.connection = pymssql.connect(conn_str)
            else:
                conn_str = "DSN=%s;UID=%s;PWD=%s;DATABASE=%s" % (self.dsn, self.user, self.password, self.database)
                self.connection = pyodbc.connect(conn_str)
        except (Exception) as err:
            print("[ERROR]: Ошибка connection:", err)
        #return connection

    def check_patient(self, phone):
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            mssql_select_query = "SELECT 1 FROM PatientView WHERE PtnID = %s" % (phone,)
            cursor.execute(mssql_select_query)
            flag = bool(cursor.fetchone())
        except (Exception) as err:
            print("[ERROR]: Ошибка проверки пациента:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag

    def select_patient(self, id):
        try:
            self.make_connection()
            cursor = self.connection.cursor()
            query = "SELECT PtnID, FName, LName, MName, CONVERT(VARCHAR, BirthDate, 105), MobilePhone, Sex FROM PatientView WHERE PtnID = %s" % (id)
            p = cursor.execute(query)
            info = p.fetchone()
            print("Информация о пациенте успешно извлечена:", info)
        except (Exception) as err:
            print("[ERROR]: Ошибка извлечения информации:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return info

    # сохранение результатов
    def insert_result(self, data):
        try:
            flag = False
            self.make_connection()
            cursor = self.connection.cursor()
            query = "insert into inspections " \
                    "(id, id_patient, id_doctor, date_inspection, conclusion, recommendations, id_profile) " \
                    "values (%s,%d,%d,%s,%s,%s,%d)"
            cursor.executemany(query, data['inspection'])
            self.connection.commit()
            query = "insert into inspections_details " \
                    "(id, eye, id_parameter, value_parameter) " \
                    "values (%s,%d,%d,%s)"
            cursor.executemany(query, data['details'])
            self.connection.commit()
            flag = True
            print("Записи успешно добавлены в таблицу")
        except (Exception) as err:
            print("[ERROR]: Ошибка добавления результата:", err)
        finally:
            if self.connection:
                cursor.close()
                self.connection.close()
            return flag
