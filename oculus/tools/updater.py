#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль обновления программы OCULUS.
Поддерживает проверку и загрузку обновлений из GitHub, FTP и PostgreSQL.
"""

import os
import sys
import json
import hashlib
import socket
import urllib.request
import urllib.error
import ftplib
import psycopg2
from psycopg2 import Error
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple
import logging
import subprocess
import shutil
import tempfile
import zipfile
import tarfile

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Updater:
    """
    Класс для управления обновлениями приложения OCULUS.
    Поддерживает проверку и загрузку обновлений из различных источников.
    """

    def __new__(cls, *args, **kwargs):
        """Singleton паттерн"""
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return cls.instance

    def __init__(self, **kwargs):
        """Инициализация модуля обновления"""
        # Параметры подключения к БД
        self.db_config = {
            'host': kwargs.get('db_host', 'postgres81.1gb.ru'),
            'port': kwargs.get('db_port', 5432),
            'database': kwargs.get('db_name', 'xgb_oculus'),
            'user': kwargs.get('db_user', 'xgb_oculus'),
            'password': kwargs.get('db_password', 'XsdWZ2L-2y7W')
        }
        
        # Ключ приложения для проверки безопасности
        self.app_key = kwargs.get('app_key', '')
        self.app_id = kwargs.get('app_id', '')
        
        # Текущая версия приложения
        self.current_version = kwargs.get('current_version', '1.0.0')
        self.base_folder = kwargs.get('base_folder', os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        # Настройки источников обновлений
        self.update_sources = {
            'github': kwargs.get('github', {}),
            'ftp': kwargs.get('ftp', {}),
            'pgsql': kwargs.get('pgsql', {'enabled': True})
        }
        
        # Соединение с БД
        self.db_connection = None
        # Флаг инициализации схемы таблиц обновлений
        self._schema_initialized = False
        
        logger.info(f"Инициализация модуля обновления. Версия: {self.current_version}")

    def check_internet_connection(self, timeout: int = 5) -> bool:
        """
        Проверка наличия подключения к интернету.
        
        Args:
            timeout: Таймаут подключения в секундах
            
        Returns:
            True если есть подключение, False в противном случае
        """
        try:
            # Пробуем подключиться к DNS серверу Google
            socket.create_connection(("8.8.8.8", 53), timeout=timeout)
            logger.info("Интернет-соединение доступно")
            return True
        except OSError:
            try:
                # Альтернативная проверка через HTTP запрос
                urllib.request.urlopen('https://www.google.com', timeout=timeout)
                logger.info("Интернет-соединение доступно (через HTTP)")
                return True
            except Exception:
                logger.warning("Интернет-соединение недоступно")
                return False

    def _get_db_connection(self):
        """Создание соединения с PostgreSQL и (ленивая) инициализация схемы обновлений."""
        try:
            if self.db_connection is None or self.db_connection.closed:
                self.db_connection = psycopg2.connect(
                    host=self.db_config['host'],
                    port=self.db_config['port'],
                    database=self.db_config['database'],
                    user=self.db_config['user'],
                    password=self.db_config['password']
                )
                # Включаем autocommit, чтобы ошибки одной операции не блокировали остальные
                self.db_connection.autocommit = True
            # Гарантируем, что таблицы для логирования обновлений созданы
            if not self._schema_initialized:
                self._ensure_update_schema()
            return self.db_connection
        except Exception as e:
            logger.error(f"Ошибка подключения к БД: {e}")
            return None

    def _ensure_update_schema(self) -> None:
        """
        Гарантирует наличие таблиц системы обновлений.
        Вызывается лениво при первом доступе к БД.
        """
        if self.db_connection is None or self._schema_initialized:
            return
        try:
            from oculus.tools.updater import create_update_tables_sql  # локальный импорт, чтобы избежать циклов
        except Exception:
            # Если по какой‑то причине функция недоступна, просто выходим
            return
        try:
            cursor = self.db_connection.cursor()
            cursor.execute(create_update_tables_sql())
            cursor.close()
            self._schema_initialized = True
            logger.info("Схема таблиц обновлений проверена/создана")
        except Exception as e:
            logger.warning(f"Не удалось инициализировать схему обновлений: {e}")

    def _log_update_event(self, event_type: str, status: str, message: str, details: Optional[Dict] = None):
        """
        Логирование события обновления в БД.
        
        Args:
            event_type: Тип события (check, download, install, error)
            status: Статус (success, failed, in_progress)
            message: Сообщение о событии
            details: Дополнительные детали в виде словаря
        """
        try:
            conn = self._get_db_connection()
            if conn is None:
                return
            
            cursor = conn.cursor()
            query = """
                INSERT INTO update_events 
                (app_id, event_type, status, message, details, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            details_json = json.dumps(details) if details else None
            cursor.execute(query, (
                self.app_id,
                event_type,
                status,
                message,
                details_json,
                datetime.now()
            ))
            conn.commit()
            cursor.close()
            logger.info(f"Событие обновления зарегистрировано: {event_type} - {status}")
        except Exception as e:
            # При ошибке логирования стараемся не блокировать дальнейшую работу
            logger.error(f"Ошибка логирования события: {e}")
            try:
                if conn is not None:
                    conn.rollback()
            except Exception:
                pass

    def verify_app_key(self) -> bool:
        """
        Проверка ключа приложения для обеспечения безопасности.
        
        Returns:
            True если ключ валиден, False в противном случае
        """
        try:
            conn = self._get_db_connection()
            if conn is None:
                logger.warning("Не удалось подключиться к БД для проверки ключа")
                return False
            
            cursor = conn.cursor()
            query = """
                SELECT app_key, license_active, license_expires_at
                FROM client_applications
                WHERE app_id = %s
            """
            cursor.execute(query, (self.app_id,))
            result = cursor.fetchone()
            cursor.close()
            
            if result is None:
                logger.error(f"Приложение с ID {self.app_id} не найдено в БД")
                return False
            
            stored_key, license_active, license_expires = result
            
            # Проверка ключа
            if stored_key != self.app_key:
                logger.error("Неверный ключ приложения")
                return False
            
            # Проверка лицензии
            if not license_active:
                logger.error("Лицензия приложения неактивна")
                return False
            
            # Проверка срока действия лицензии
            if license_expires and license_expires < datetime.now():
                logger.error("Срок действия лицензии истек")
                return False
            
            logger.info("Ключ приложения и лицензия валидны")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка проверки ключа приложения: {e}")
            try:
                if conn is not None:
                    conn.rollback()
            except Exception:
                pass
            return False

    def check_updates_github(self) -> Optional[Dict[str, Any]]:
        """
        Проверка обновлений на GitHub.
        
        Returns:
            Словарь с информацией об обновлении или None
        """
        try:
            github_config = self.update_sources.get('github', {})
            if not github_config.get('enabled', False):
                return None
            
            repo = github_config.get('repo', '')
            if not repo:
                return None
            
            # API GitHub для получения последнего релиза
            api_url = f"https://api.github.com/repos/{repo}/releases/latest"
            
            with urllib.request.urlopen(api_url, timeout=10) as response:
                data = json.loads(response.read().decode())
                
                latest_version = data.get('tag_name', '').lstrip('v')
                if self._compare_versions(latest_version, self.current_version) > 0:
                    # Проверяем наличие assets (архивов) в релизе
                    assets = data.get('assets', [])
                    download_url = None
                    
                    # Ищем ZIP архив в assets
                    for asset in assets:
                        if asset.get('content_type') == 'application/zip' or asset.get('name', '').endswith('.zip'):
                            download_url = asset.get('browser_download_url', '')
                            break
                    
                    # Если нет assets, используем zipball_url или формируем URL
                    if not download_url:
                        download_url = data.get('zipball_url', '')
                        if not download_url:
                            # Формируем URL напрямую
                            download_url = f"https://github.com/{repo}/archive/refs/tags/v{latest_version}.zip"
                    
                    logger.info(f"Найдено обновление на GitHub: {latest_version}")
                    return {
                        'source': 'github',
                        'version': latest_version,
                        'download_url': download_url,
                        'release_notes': data.get('body', ''),
                        'published_at': data.get('published_at', '')
                    }
            
            return None
            
        except urllib.error.HTTPError as e:
            if e.code == 404:
                logger.warning("Релизы на GitHub не найдены")
            else:
                logger.error(f"Ошибка HTTP при проверке обновлений на GitHub: {e}")
            return None
        except Exception as e:
            logger.error(f"Ошибка проверки обновлений на GitHub: {e}")
            self._log_update_event('check', 'failed', f"Ошибка проверки GitHub: {str(e)}")
            return None

    def check_updates_ftp(self) -> Optional[Dict[str, Any]]:
        """
        Проверка обновлений на FTP сервере.
        
        Returns:
            Словарь с информацией об обновлении или None
        """
        try:
            ftp_config = self.update_sources.get('ftp', {})
            if not ftp_config.get('enabled', False):
                return None
            
            host = ftp_config.get('host', '')
            user = ftp_config.get('user', '')
            password = ftp_config.get('password', '')
            path = ftp_config.get('path', '/updates')
            version_file = ftp_config.get('version_file', 'version.json')
            
            ftp = ftplib.FTP(host)
            ftp.login(user, password)
            ftp.cwd(path)
            
            # Читаем файл версии
            version_data = {}
            try:
                with tempfile.NamedTemporaryFile(mode='w+b', delete=False) as tmp_file:
                    ftp.retrbinary(f'RETR {version_file}', tmp_file.write)
                    tmp_file.seek(0)
                    version_data = json.load(tmp_file)
                    os.unlink(tmp_file.name)
            except Exception:
                logger.warning(f"Файл {version_file} не найден на FTP")
                ftp.quit()
                return None
            
            latest_version = version_data.get('version', '')
            if self._compare_versions(latest_version, self.current_version) > 0:
                logger.info(f"Найдено обновление на FTP: {latest_version}")
                ftp.quit()
                return {
                    'source': 'ftp',
                    'version': latest_version,
                    'download_url': f"ftp://{host}{path}/{version_data.get('package', '')}",
                    'release_notes': version_data.get('release_notes', ''),
                    'files': version_data.get('files', [])
                }
            
            ftp.quit()
            return None
            
        except Exception as e:
            logger.error(f"Ошибка проверки обновлений на FTP: {e}")
            self._log_update_event('check', 'failed', f"Ошибка проверки FTP: {str(e)}")
            return None

    def check_updates_pgsql(self) -> Optional[Dict[str, Any]]:
        """
        Проверка обновлений в PostgreSQL базе данных.
        
        Returns:
            Словарь с информацией об обновлении или None
        """
        try:
            if not self.update_sources.get('pgsql', {}).get('enabled', True):
                return None
            
            conn = self._get_db_connection()
            if conn is None:
                return None
            
            cursor = conn.cursor()
            
            # Получаем последнюю версию приложения
            query = """
                SELECT version, release_notes, created_at
                FROM application_versions
                WHERE app_id = %s AND is_active = TRUE
                ORDER BY created_at DESC
                LIMIT 1
            """
            cursor.execute(query, (self.app_id,))
            result = cursor.fetchone()
            
            if result is None:
                cursor.close()
                return None
            
            latest_version, release_notes, created_at = result
            
            if self._compare_versions(latest_version, self.current_version) > 0:
                # Получаем список файлов для обновления
                files_query = """
                    SELECT file_path, file_hash, file_size, encryption_key_id
                    FROM version_files
                    WHERE version_id = (
                        SELECT id FROM application_versions
                        WHERE app_id = %s AND version = %s
                    )
                """
                cursor.execute(files_query, (self.app_id, latest_version))
                files = cursor.fetchall()
                
                cursor.close()
                
                logger.info(f"Найдено обновление в БД: {latest_version}")
                return {
                    'source': 'pgsql',
                    'version': latest_version,
                    'release_notes': release_notes,
                    'created_at': created_at.isoformat() if created_at else None,
                    'files': [
                        {
                            'path': f[0],
                            'hash': f[1],
                            'size': f[2],
                            'encryption_key_id': f[3]
                        }
                        for f in files
                    ]
                }
            
            cursor.close()
            return None
            
        except Exception as e:
            logger.error(f"Ошибка проверки обновлений в БД: {e}")
            self._log_update_event('check', 'failed', f"Ошибка проверки БД: {str(e)}")
            return None

    def check_updates(self) -> Optional[Dict[str, Any]]:
        """
        Проверка обновлений из всех доступных источников.
        
        Returns:
            Словарь с информацией об обновлении или None
        """
        logger.info("Начало проверки обновлений...")
        self._log_update_event('check', 'in_progress', 'Начало проверки обновлений')
        
        # Проверяем интернет-соединение
        if not self.check_internet_connection():
            logger.warning("Интернет-соединение недоступно, проверка обновлений пропущена")
            self._log_update_event('check', 'failed', 'Интернет-соединение недоступно')
            return None
        
        # Проверяем ключ приложения
        if not self.verify_app_key():
            logger.error("Проверка ключа приложения не пройдена")
            self._log_update_event('check', 'failed', 'Проверка ключа приложения не пройдена')
            return None
        
        # Проверяем обновления из всех источников
        updates = []
        
        # GitHub
        github_update = self.check_updates_github()
        if github_update:
            updates.append(github_update)
        
        # FTP
        ftp_update = self.check_updates_ftp()
        if ftp_update:
            updates.append(ftp_update)
        
        # PostgreSQL
        pgsql_update = self.check_updates_pgsql()
        if pgsql_update:
            updates.append(pgsql_update)
        
        if not updates:
            logger.info("Обновления не найдены")
            self._log_update_event('check', 'success', 'Обновления не найдены')
            return None
        
        # Выбираем последнюю версию
        latest_update = max(updates, key=lambda x: self._compare_versions(x['version'], '0.0.0'))
        
        logger.info(f"Найдено обновление: версия {latest_update['version']}")
        self._log_update_event('check', 'success', f"Найдено обновление: {latest_update['version']}", {
            'version': latest_update['version'],
            'source': latest_update['source']
        })
        
        return latest_update

    def download_update_github(self, update_info: Dict[str, Any]) -> Optional[str]:
        """Загрузка обновления с GitHub"""
        try:
            download_url = update_info.get('download_url', '')
            if not download_url:
                # Если zipball_url не указан, используем tarball_url или формируем URL из repo
                github_config = self.update_sources.get('github', {})
                repo = github_config.get('repo', '')
                version = update_info.get('version', '')
                
                if repo and version:
                    # Формируем URL для скачивания ZIP архива релиза
                    download_url = f"https://github.com/{repo}/archive/refs/tags/v{version}.zip"
                else:
                    logger.error("Не указан URL для загрузки обновления с GitHub")
                    return None
            
            logger.info(f"Загрузка обновления с GitHub: {download_url}")
            self._log_update_event('download', 'in_progress', f"Загрузка с GitHub: {update_info['version']}")
            
            # Создаем временную директорию
            temp_dir = tempfile.mkdtemp(prefix='oculus_update_')
            zip_path = os.path.join(temp_dir, 'update.zip')
            
            # Загружаем файл
            urllib.request.urlretrieve(download_url, zip_path)
            
            logger.info("Обновление загружено с GitHub")
            self._log_update_event('download', 'success', f"Загрузка завершена: {update_info['version']}")
            
            return zip_path
            
        except Exception as e:
            logger.error(f"Ошибка загрузки обновления с GitHub: {e}")
            self._log_update_event('download', 'failed', f"Ошибка загрузки: {str(e)}")
            return None

    def download_update_ftp(self, update_info: Dict[str, Any]) -> Optional[str]:
        """Загрузка обновления с FTP"""
        try:
            ftp_config = self.update_sources.get('ftp', {})
            host = ftp_config.get('host', '')
            user = ftp_config.get('user', '')
            password = ftp_config.get('password', '')
            
            logger.info(f"Загрузка обновления с FTP: {update_info['version']}")
            self._log_update_event('download', 'in_progress', f"Загрузка с FTP: {update_info['version']}")
            
            ftp = ftplib.FTP(host)
            ftp.login(user, password)
            
            temp_dir = tempfile.mkdtemp(prefix='oculus_update_')
            
            # Загружаем файлы из списка
            files = update_info.get('files', [])
            for file_info in files:
                file_path = file_info.get('path', '')
                local_path = os.path.join(temp_dir, os.path.basename(file_path))
                
                with open(local_path, 'wb') as local_file:
                    ftp.retrbinary(f'RETR {file_path}', local_file.write)
            
            ftp.quit()
            
            logger.info("Обновление загружено с FTP")
            self._log_update_event('download', 'success', f"Загрузка завершена: {update_info['version']}")
            
            return temp_dir
            
        except Exception as e:
            logger.error(f"Ошибка загрузки обновления с FTP: {e}")
            self._log_update_event('download', 'failed', f"Ошибка загрузки: {str(e)}")
            return None

    def download_update_pgsql(self, update_info: Dict[str, Any]) -> Optional[str]:
        """Загрузка обновления из PostgreSQL"""
        try:
            conn = self._get_db_connection()
            if conn is None:
                return None
            
            logger.info(f"Загрузка обновления из БД: {update_info['version']}")
            self._log_update_event('download', 'in_progress', f"Загрузка из БД: {update_info['version']}")
            
            cursor = conn.cursor()
            temp_dir = tempfile.mkdtemp(prefix='oculus_update_')
            
            files = update_info.get('files', [])
            for file_info in files:
                file_path = file_info['path']
                file_hash = file_info['hash']
                encryption_key_id = file_info.get('encryption_key_id')
                
                # Получаем файл из БД
                query = """
                    SELECT file_data, encryption_key_id
                    FROM application_files
                    WHERE file_path = %s AND file_hash = %s
                """
                cursor.execute(query, (file_path, file_hash))
                result = cursor.fetchone()
                
                if result:
                    file_data = result[0]
                    file_key_id = result[1]
                    
                    # Расшифровываем файл если нужно
                    if file_key_id:
                        # TODO: Реализовать расшифровку файла
                        pass
                    
                    # Сохраняем файл
                    local_path = os.path.join(temp_dir, os.path.basename(file_path))
                    os.makedirs(os.path.dirname(local_path), exist_ok=True)
                    
                    if isinstance(file_data, bytes):
                        with open(local_path, 'wb') as f:
                            f.write(file_data)
                    else:
                        with open(local_path, 'w', encoding='utf-8') as f:
                            f.write(file_data)
            
            cursor.close()
            
            logger.info("Обновление загружено из БД")
            self._log_update_event('download', 'success', f"Загрузка завершена: {update_info['version']}")
            
            return temp_dir
            
        except Exception as e:
            logger.error(f"Ошибка загрузки обновления из БД: {e}")
            self._log_update_event('download', 'failed', f"Ошибка загрузки: {str(e)}")
            return None

    def download_update(self, update_info: Dict[str, Any]) -> Optional[str]:
        """
        Загрузка обновления из указанного источника.
        
        Args:
            update_info: Информация об обновлении
            
        Returns:
            Путь к загруженному обновлению или None
        """
        source = update_info.get('source', '')
        
        if source == 'github':
            return self.download_update_github(update_info)
        elif source == 'ftp':
            return self.download_update_ftp(update_info)
        elif source == 'pgsql':
            return self.download_update_pgsql(update_info)
        else:
            logger.error(f"Неизвестный источник обновления: {source}")
            return None

    def install_update(self, update_path: str, update_info: Dict[str, Any]) -> bool:
        """
        Установка обновления.
        
        Args:
            update_path: Путь к загруженному обновлению
            update_info: Информация об обновлении
            
        Returns:
            True если установка успешна, False в противном случае
        """
        try:
            logger.info(f"Начало установки обновления: {update_info['version']}")
            self._log_update_event('install', 'in_progress', f"Установка версии {update_info['version']}")
            
            source = update_info.get('source', '')
            
            if source == 'github':
                # Распаковываем ZIP архив
                with zipfile.ZipFile(update_path, 'r') as zip_ref:
                    zip_ref.extractall(self.base_folder)
            
            elif source in ('ftp', 'pgsql'):
                # Копируем файлы из временной директории
                for root, dirs, files in os.walk(update_path):
                    for file in files:
                        src_path = os.path.join(root, file)
                        rel_path = os.path.relpath(src_path, update_path)
                        dst_path = os.path.join(self.base_folder, rel_path)
                        
                        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
                        shutil.copy2(src_path, dst_path)
            
            # Обновляем версию в конфигурации
            self._update_version_config(update_info['version'])
            
            logger.info("Обновление успешно установлено")
            self._log_update_event('install', 'success', f"Установка завершена: {update_info['version']}")
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка установки обновления: {e}")
            self._log_update_event('install', 'failed', f"Ошибка установки: {str(e)}")
            return False

    def _update_version_config(self, new_version: str):
        """Обновление версии в конфигурационном файле"""
        try:
            config_path = os.path.join(self.base_folder, 'oculus', 'config.json')
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                if 'version' not in config:
                    config['version'] = {}
                config['version']['current'] = new_version
                config['version']['updated_at'] = datetime.now().isoformat()
                
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
                
                logger.info(f"Версия обновлена в конфигурации: {new_version}")
        except Exception as e:
            logger.warning(f"Не удалось обновить версию в конфигурации: {e}")

    def _compare_versions(self, version1: str, version2: str) -> int:
        """
        Сравнение версий.
        
        Args:
            version1: Первая версия
            version2: Вторая версия
            
        Returns:
            1 если version1 > version2, -1 если version1 < version2, 0 если равны
        """
        def normalize_version(v):
            return [int(x) for x in v.split('.')]
        
        try:
            v1_parts = normalize_version(version1)
            v2_parts = normalize_version(version2)
            
            # Дополняем до одинаковой длины
            max_len = max(len(v1_parts), len(v2_parts))
            v1_parts.extend([0] * (max_len - len(v1_parts)))
            v2_parts.extend([0] * (max_len - len(v2_parts)))
            
            for i in range(max_len):
                if v1_parts[i] > v2_parts[i]:
                    return 1
                elif v1_parts[i] < v2_parts[i]:
                    return -1
            
            return 0
        except Exception:
            return 0

    def run_update_check(self) -> bool:
        """
        Основной метод для проверки и установки обновлений.
        Вызывается при загрузке программы.
        
        Returns:
            True если обновления установлены или не требуются, False при ошибке
        """
        try:
            # Проверяем обновления
            update_info = self.check_updates()
            
            if update_info is None:
                logger.info("Обновления не требуются, продолжение загрузки программы")
                return True
            
            # Загружаем обновление
            update_path = self.download_update(update_info)
            if update_path is None:
                logger.error("Не удалось загрузить обновление")
                return False
            
            # Устанавливаем обновление
            success = self.install_update(update_path, update_info)
            
            # Очищаем временные файлы
            try:
                if os.path.isfile(update_path):
                    os.unlink(update_path)
                elif os.path.isdir(update_path):
                    shutil.rmtree(update_path)
            except Exception as e:
                logger.warning(f"Не удалось удалить временные файлы: {e}")
            
            if success:
                logger.info("Обновление успешно установлено, продолжение загрузки программы")
                return True
            else:
                logger.error("Ошибка установки обновления")
                return False
                
        except Exception as e:
            logger.error(f"Критическая ошибка при проверке обновлений: {e}")
            self._log_update_event('error', 'failed', f"Критическая ошибка: {str(e)}")
            return False
        finally:
            # Закрываем соединение с БД
            if self.db_connection and not self.db_connection.closed:
                self.db_connection.close()


def create_update_tables_sql():
    """
    Возвращает SQL скрипт для создания таблиц обновлений в БД.
    """
    return """
-- Таблица для регистрации клиентских приложений
CREATE TABLE IF NOT EXISTS client_applications (
    id SERIAL PRIMARY KEY,
    app_id VARCHAR(255) UNIQUE NOT NULL,
    app_name VARCHAR(255) NOT NULL,
    app_key VARCHAR(255) NOT NULL,
    license_active BOOLEAN DEFAULT TRUE,
    license_expires_at TIMESTAMP,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity_at TIMESTAMP,
    metadata JSONB
);

-- Таблица для версий приложений
CREATE TABLE IF NOT EXISTS application_versions (
    id SERIAL PRIMARY KEY,
    app_id VARCHAR(255) NOT NULL REFERENCES client_applications(app_id) ON DELETE CASCADE,
    version VARCHAR(50) NOT NULL,
    release_notes TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(app_id, version)
);

-- Таблица для файлов версий
CREATE TABLE IF NOT EXISTS version_files (
    id SERIAL PRIMARY KEY,
    version_id INTEGER NOT NULL REFERENCES application_versions(id) ON DELETE CASCADE,
    file_path VARCHAR(500) NOT NULL,
    file_hash VARCHAR(64) NOT NULL,
    file_size BIGINT,
    encryption_key_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица для хранения файлов приложения
CREATE TABLE IF NOT EXISTS application_files (
    id SERIAL PRIMARY KEY,
    file_path VARCHAR(500) UNIQUE NOT NULL,
    file_hash VARCHAR(64) NOT NULL,
    file_data BYTEA,
    file_size BIGINT,
    encryption_key_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица для ключей шифрования
CREATE TABLE IF NOT EXISTS encryption_keys (
    id SERIAL PRIMARY KEY,
    key_name VARCHAR(255) NOT NULL,
    key_data BYTEA NOT NULL,
    algorithm VARCHAR(50) DEFAULT 'AES-256',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Таблица для регистрации событий обновлений
CREATE TABLE IF NOT EXISTS update_events (
    id SERIAL PRIMARY KEY,
    app_id VARCHAR(255) NOT NULL REFERENCES client_applications(app_id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL, -- check, download, install, error
    status VARCHAR(50) NOT NULL, -- success, failed, in_progress
    message TEXT,
    details JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Индексы для оптимизации запросов
CREATE INDEX IF NOT EXISTS idx_client_applications_app_id ON client_applications(app_id);
CREATE INDEX IF NOT EXISTS idx_application_versions_app_id ON application_versions(app_id);
CREATE INDEX IF NOT EXISTS idx_application_versions_active ON application_versions(app_id, is_active);
CREATE INDEX IF NOT EXISTS idx_version_files_version_id ON version_files(version_id);
CREATE INDEX IF NOT EXISTS idx_application_files_path ON application_files(file_path);
CREATE INDEX IF NOT EXISTS idx_update_events_app_id ON update_events(app_id);
CREATE INDEX IF NOT EXISTS idx_update_events_created_at ON update_events(created_at);

-- Комментарии к таблицам
COMMENT ON TABLE client_applications IS 'Регистрация клиентских приложений';
COMMENT ON TABLE application_versions IS 'Версии приложений';
COMMENT ON TABLE version_files IS 'Файлы версий приложений';
COMMENT ON TABLE application_files IS 'Хранилище файлов приложений';
COMMENT ON TABLE encryption_keys IS 'Ключи шифрования файлов';
COMMENT ON TABLE update_events IS 'События обновлений клиентских приложений';
"""


if __name__ == '__main__':
    pass
    # Пример использования
    '''
    updater = Updater(
        app_id='oculus_client_001',
        app_key='your_app_key_here',
        current_version='1.0.0',
        github={
            'enabled': True,
            'repo': 'owner/repo',
            'current_tag': 'v1.0.0'
        },
        ftp={
            'enabled': False,
            'host': 'ftp.example.com',
            'user': 'user',
            'password': 'password',
            'path': '/updates',
            'version_file': 'version.json'
        }
    )
    '''
    # Запуск проверки обновлений
    #updater.run_update_check()

