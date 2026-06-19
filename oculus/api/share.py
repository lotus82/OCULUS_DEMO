from contextlib import contextmanager
import os
import shutil
from datetime import datetime
import subprocess
from .crypto_manager import CryptoManager

class Share:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Share.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.server = kwargs['server']
        self.share = kwargs['share']
        self.username = kwargs['username']
        self.password = kwargs['password']
        
        # Инициализируем менеджер шифрования
        self.crypto_manager = CryptoManager()

    # авторизация для доступа к сетевому рессурсу
    @contextmanager
    def auth_windows_to_windows(self, share, username=None, password=None, drive_letter='P'):
        cmd_parts = ["NET USE %s: %s" % (drive_letter, share)]
        if password:
            cmd_parts.append(password)
        if username:
            cmd_parts.append("/USER:%s" % username)
        os.system(" ".join(cmd_parts))
        try:
            yield
        finally:
            os.system("NET USE %s: /DELETE" % drive_letter)

    # отправка зашифрованного файла с windows машины на сетевой рессурс windows
    def send_windows_to_windows(self, file_path=None, encrypt=True):
        share = r"\\DESKTOP-EK1TTQ5\results"
        drive_letter = "P"
        file_name = file_path or "result.pdf"
        
        if encrypt:
            # Шифруем файл перед отправкой
            encrypted_file_path = self.crypto_manager.encrypt_file(
                file_path=file_name, 
                context="medical"
            )
            file_to_send = encrypted_file_path
        else:
            file_to_send = file_name
            
        path_copy = fr"{drive_letter}:\{os.path.basename(file_to_send)[:-4] +  '_' + str(datetime.now().strftime('%d-%m-%Y %H-%M-%S')) + os.path.splitext(file_to_send)[1]}"
        
        with self.auth_windows_to_windows(fr"\\{self.server}\{self.share}", self.username, self.password, drive_letter):
             shutil.copyfile(file_to_send, path_copy)
        
        # Удаляем временный зашифрованный файл
        if encrypt and file_to_send != file_name:
            try:
                os.remove(file_to_send)
            except:
                pass

    # отправка зашифрованного файла с linux машины на сетевой рессурс windows
    def send_linux_to_windows(self, file_path_local, file_name_remote, encrypt=True):
                
        if encrypt:
            # Шифруем файл перед отправкой
            encrypted_file_path = self.crypto_manager.encrypt_file(
                file_path=file_path_local, 
                context="medical"
            )
            file_to_send = encrypted_file_path
            remote_name = file_name_remote + '.encrypted'
        else:
            file_to_send = file_path_local
            remote_name = file_name_remote
            
        command = [
            'smbclient', f'//{self.server}/{self.share}', self.password,
            '-U', f'{self.username}',
            '-c', f'put {file_to_send} "{remote_name}"' # id_family_data
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 0:
            print("[INFO]: зашифрованный файл успешно отправлен")
        else:
            print("[ERROR]: ошибка отправки зашифрованного файла: ", result.stderr)
        
        # Удаляем временный зашифрованный файл
        if encrypt and file_to_send != file_path_local:
            try:
                os.remove(file_to_send)
            except:
                pass
    
    def send_secure_tls(self, file_path_local, server_host, server_port, encrypt=True):
        """Отправка файла через защищенное TLS соединение"""
        try:
            if encrypt:
                # Шифруем файл перед отправкой
                encrypted_file_path = self.crypto_manager.encrypt_file(
                    file_path=file_path_local, 
                    context="medical"
                )
                file_to_send = encrypted_file_path
            else:
                file_to_send = file_path_local
            
            # Создаем защищенное соединение
            secure_socket = self.crypto_manager.create_secure_connection(
                host=server_host, 
                port=server_port
            )
            
            # Отправляем файл
            with open(file_to_send, 'rb') as f:
                file_data = f.read()
            
            # Отправляем размер файла
            file_size = len(file_data)
            secure_socket.send(file_size.to_bytes(8, 'big'))
            
            # Отправляем файл
            secure_socket.send(file_data)
            
            print(f"[INFO]: Файл успешно отправлен через TLS на {server_host}:{server_port}")
            
            # Удаляем временный зашифрованный файл
            if encrypt and file_to_send != file_path_local:
                try:
                    os.remove(file_to_send)
                except:
                    pass
                    
        except Exception as e:
            print(f"[ERROR]: Ошибка отправки файла через TLS: {e}")
            raise