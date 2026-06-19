import os
import base64
import json
import hashlib
import hmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import ssl
import socket
from typing import Dict, Any, Optional, Tuple
import logging

class CryptoManager:
    """
    Менеджер шифрования для медицинских и биометрических данных
    Соответствует требованиям законодательства РФ
    """
    
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return cls.instance
    
    def __init__(self, **kwargs):
        self.algorithm = algorithms.AES
        self.key_size = 256  # AES-256
        self.block_size = 16
        self.salt_size = 32
        self.iv_size = 16
        
        # Пути к ключам
        self.keys_dir = kwargs.get('keys_dir', 'oculus/keys')
        self.private_key_path = os.path.join(self.keys_dir, 'private_key.pem')
        self.public_key_path = os.path.join(self.keys_dir, 'public_key.pem')
        self.master_key_path = os.path.join(self.keys_dir, 'master_key.bin')
        
        # Настройка логирования
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Создаем директорию для ключей если её нет
        os.makedirs(self.keys_dir, exist_ok=True)
        
        # Инициализируем ключи
        self._init_keys()
    
    def _init_keys(self):
        """Инициализация ключей шифрования"""
        try:
            # Генерируем или загружаем ключи
            if not os.path.exists(self.private_key_path):
                self._generate_rsa_keys()
            
            if not os.path.exists(self.master_key_path):
                self._generate_master_key()
                
        except Exception as e:
            self.logger.error(f"Ошибка инициализации ключей: {e}")
            raise
    
    def _generate_rsa_keys(self):
        """Генерация RSA ключей для асимметричного шифрования"""
        try:
            # ...
            
        except Exception as e:
            self.logger.error(f"Ошибка генерации RSA ключей: {e}")
            raise
    
    def _generate_master_key(self):
        """Генерация мастер-ключа для симметричного шифрования"""
        try:
            # Генерируем случайный мастер-ключ
            master_key = os.urandom(32)  # 256 бит
            
            # Сохраняем мастер-ключ
            with open(self.master_key_path, 'wb') as f:
                f.write(master_key)
                
            self.logger.info("Мастер-ключ успешно сгенерирован")
            
        except Exception as e:
            self.logger.error(f"Ошибка генерации мастер-ключа: {e}")
            raise
    
    def _load_master_key(self) -> bytes:
        """Загрузка мастер-ключа"""
        try:
            with open(self.master_key_path, 'rb') as f:
                return f.read()
        except Exception as e:
            self.logger.error(f"Ошибка загрузки мастер-ключа: {e}")
            raise
    
    def _load_private_key(self):
        """Загрузка приватного ключа"""
        try:
            with open(self.private_key_path, 'rb') as f:
                private_key = serialization.load_pem_private_key(
                    f.read(),
                    password=b'oculus_medical_data',
                    backend=default_backend()
                )
            return private_key
        except Exception as e:
            self.logger.error(f"Ошибка загрузки приватного ключа: {e}")
            raise
    
    def _load_public_key(self):
        """Загрузка публичного ключа"""
        try:
            with open(self.public_key_path, 'rb') as f:
                public_key = serialization.load_pem_public_key(
                    f.read(),
                    backend=default_backend()
                )
            return public_key
        except Exception as e:
            self.logger.error(f"Ошибка загрузки публичного ключа: {e}")
            raise
    
    def _derive_key(self, salt: bytes, master_key: bytes) -> bytes:
        """Вывод ключа из мастер-ключа с использованием PBKDF2"""
        # ...
    
    def encrypt_data(self, data: bytes, context: str = "medical") -> Dict[str, Any]:
        """
        Шифрование данных с использованием AES-256
        
        Args:
            data: Данные для шифрования
            context: Контекст данных (medical, biometric)
            
        Returns:
            Словарь с зашифрованными данными и метаданными
        """
        try:
            # ...
            
        except Exception as e:
            self.logger.error(f"Ошибка шифрования данных: {e}")
            raise
    
    def decrypt_data(self, encrypted_dict: Dict[str, Any]) -> bytes:
        """
        Расшифровка данных
        
        Args:
            encrypted_dict: Словарь с зашифрованными данными
            
        Returns:
            Расшифрованные данные
        """
        try:
            # ...
            return unpadded_data
            
        except Exception as e:
            self.logger.error(f"Ошибка расшифровки данных: {e}")
            raise
    
    def _pad_data(self, data: bytes) -> bytes:
        """Добавление PKCS7 padding"""
        padding_length = self.block_size - (len(data) % self.block_size)
        padding = bytes([padding_length] * padding_length)
        return data + padding
    
    def _unpad_data(self, data: bytes) -> bytes:
        """Удаление PKCS7 padding"""
        padding_length = data[-1]
        return data[:-padding_length]
    
    def encrypt_json(self, json_data: Dict[str, Any], context: str = "medical") -> Dict[str, Any]:
        """Шифрование JSON данных"""
        try:
            json_bytes = json.dumps(json_data, ensure_ascii=False).encode('utf-8')
            return self.encrypt_data(json_bytes, context)
        except Exception as e:
            self.logger.error(f"Ошибка шифрования JSON: {e}")
            raise
    
    def decrypt_json(self, encrypted_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Расшифровка JSON данных"""
        try:
            decrypted_bytes = self.decrypt_data(encrypted_dict)
            return json.loads(decrypted_bytes.decode('utf-8'))
        except Exception as e:
            self.logger.error(f"Ошибка расшифровки JSON: {e}")
            raise
    
    def encrypt_file(self, file_path: str, output_path: str = None, context: str = "medical") -> str:
        """Шифрование файла"""
        try:
            if output_path is None:
                output_path = file_path + '.encrypted'
            
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            encrypted_dict = self.encrypt_data(file_data, context)
            
            with open(output_path, 'w') as f:
                json.dump(encrypted_dict, f, indent=2)
            
            self.logger.info(f"Файл {file_path} успешно зашифрован в {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Ошибка шифрования файла {file_path}: {e}")
            raise
    
    def decrypt_file(self, encrypted_file_path: str, output_path: str = None) -> str:
        """Расшифровка файла"""
        try:
            if output_path is None:
                output_path = encrypted_file_path.replace('.encrypted', '')
            
            with open(encrypted_file_path, 'r') as f:
                encrypted_dict = json.load(f)
            
            decrypted_data = self.decrypt_data(encrypted_dict)
            
            with open(output_path, 'wb') as f:
                f.write(decrypted_data)
            
            self.logger.info(f"Файл {encrypted_file_path} успешно расшифрован в {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Ошибка расшифровки файла {encrypted_file_path}: {e}")
            raise
    
    def create_secure_connection(self, host: str, port: int, cert_path: str = None) -> socket.socket:
        """Создание защищенного TLS соединения"""
        try:
            # Создаем SSL контекст с TLS 1.3
            context = ssl.create_default_context()
            context.minimum_version = ssl.TLSVersion.TLSv1_3
            context.maximum_version = ssl.TLSVersion.TLSv1_3
            
            # Настройки безопасности
            context.set_ciphers('ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256')
            context.options |= ssl.OP_NO_SSLv2 | ssl.OP_NO_SSLv3 | ssl.OP_NO_TLSv1 | ssl.OP_NO_TLSv1_1
            
            if cert_path:
                context.load_verify_locations(cert_path)
            
            # Создаем сокет
            sock = socket.create_connection((host, port))
            secure_sock = context.wrap_socket(sock, server_hostname=host)
            
            self.logger.info(f"Защищенное TLS соединение установлено с {host}:{port}")
            return secure_sock
            
        except Exception as e:
            self.logger.error(f"Ошибка создания защищенного соединения: {e}")
            raise
    
    def get_key_fingerprint(self) -> str:
        """Получение отпечатка публичного ключа"""
        try:
            public_key = self._load_public_key()
            public_bytes = public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
            fingerprint = hashlib.sha256(public_bytes).hexdigest()
            return fingerprint
        except Exception as e:
            self.logger.error(f"Ошибка получения отпечатка ключа: {e}")
            raise 