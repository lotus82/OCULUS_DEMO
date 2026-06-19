#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт установки и настройки системы шифрования медицинских и биометрических данных
"""

import os
import sys
import json
import shutil
import subprocess
from pathlib import Path

def check_dependencies():
    """Проверка необходимых зависимостей"""
    print("Проверка зависимостей...")
    
    required_packages = [
        'cryptography',
        'pyOpenSSL',
        'psycopg2-binary',
        'numpy',
        'opencv-python'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✓ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"✗ {package} - НЕ УСТАНОВЛЕН")
    
    if missing_packages:
        print(f"\nУстановка недостающих пакетов: {', '.join(missing_packages)}")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing_packages)
            print("✓ Все зависимости установлены")
        except subprocess.CalledProcessError:
            print("✗ Ошибка установки зависимостей")
            return False
    
    return True

def create_directories():
    """Создание необходимых директорий"""
    print("\nСоздание директорий...")
    
    directories = [
        'oculus/keys',
        'oculus/keys/backup',
        'oculus/logs',
        'oculus/config'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Создана директория: {directory}")
    
    return True

def setup_configuration():
    """Настройка конфигурации"""
    print("\nНастройка конфигурации...")
    
    config_file = '../config/encryption_config.json'
    
    if not os.path.exists(config_file):
        print("✗ Файл конфигурации не найден")
        return False
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        print("✓ Конфигурация загружена")
        
        # Проверка критических параметров
        if config['encryption']['algorithm'] == 'AES-256-CBC':
            print("✓ Алгоритм шифрования: AES-256-CBC")
        else:
            print("✗ Неподдерживаемый алгоритм шифрования")
            return False
        
        if config['compliance']['federal_law_152']:
            print("✓ Соответствие ФЗ-152: включено")
        else:
            print("⚠️  Соответствие ФЗ-152: отключено")
        
        return True
        
    except Exception as e:
        print(f"✗ Ошибка загрузки конфигурации: {e}")
        return False

def initialize_crypto_manager():
    """Инициализация менеджера шифрования"""
    print("\nИнициализация менеджера шифрования...")
    
    try:
        sys.path.append('..')
        from api.crypto_manager import CryptoManager
        
        # Инициализация с созданием ключей
        crypto = CryptoManager()
        print("✓ CryptoManager инициализирован")
        
        # Проверка отпечатка ключа
        fingerprint = crypto.get_key_fingerprint()
        print(f"✓ Отпечаток ключа: {fingerprint[:16]}...")
        
        return True
        
    except Exception as e:
        print(f"✗ Ошибка инициализации CryptoManager: {e}")
        return False

def setup_database():
    """Настройка базы данных"""
    print("\nНастройка базы данных...")
    
    sql_file = 'database_update.sql'
    
    if not os.path.exists(sql_file):
        print("✗ SQL файл не найден")
        return False
    
    print("✓ SQL файл найден")
    print("Для применения изменений выполните:")
    print(f"psql -U your_user -d your_database -f {sql_file}")
    
    return True

def create_backup_script():
    """Создание скрипта резервного копирования"""
    print("\nСоздание скрипта резервного копирования...")
    
    backup_script = '''#!/bin/bash
# Скрипт резервного копирования ключей и зашифрованных данных

BACKUP_DIR="oculus/keys/backup/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

echo "Создание резервной копии ключей..."
tar -czf "$BACKUP_DIR/keys_backup.tar.gz" oculus/keys/*.pem oculus/keys/*.bin

echo "Создание резервной копии конфигурации..."
cp oculus/config/encryption_config.json "$BACKUP_DIR/"

echo "Резервная копия создана в: $BACKUP_DIR"
echo "Не забудьте сохранить копию в безопасном месте!"
'''
    
    with open('backup_keys.sh', 'w') as f:
        f.write(backup_script)
    
    # Делаем скрипт исполняемым
    os.chmod('backup_keys.sh', 0o755)
    
    print("✓ Скрипт резервного копирования создан: backup_keys.sh")
    return True

def run_security_check():
    """Проверка безопасности"""
    print("\nПроверка безопасности...")
    
    security_issues = []
    
    # Проверка прав доступа к ключам
    keys_dir = '../keys'
    if os.path.exists(keys_dir):
        for file in os.listdir(keys_dir):
            file_path = os.path.join(keys_dir, file)
            if os.path.isfile(file_path):
                mode = oct(os.stat(file_path).st_mode)[-3:]
                if mode != '600':
                    security_issues.append(f"Небезопасные права доступа к {file}: {mode}")
    
    # Проверка конфигурации
    config_file = '../config/encryption_config.json'
    if os.path.exists(config_file):
        mode = oct(os.stat(config_file).st_mode)[-3:]
        if mode != '600':
            security_issues.append(f"Небезопасные права доступа к конфигурации: {mode}")
    
    if security_issues:
        print("⚠️  Обнаружены проблемы безопасности:")
        for issue in security_issues:
            print(f"  - {issue}")
        
        print("\nРекомендации:")
        print("chmod 600 oculus/keys/*")
        print("chmod 600 oculus/config/encryption_config.json")
    else:
        print("✓ Проверка безопасности пройдена")
    
    return len(security_issues) == 0

def create_documentation():
    """Создание документации"""
    print("\nСоздание документации...")
    
    if os.path.exists('../../docs/ENCRYPTION_README.md'):
        print("✓ Документация уже существует")
    else:
        print("✗ Документация не найдена")
        return False
    
    return True

def main():
    """Основная функция установки"""
    print("=" * 60)
    print("УСТАНОВКА СИСТЕМЫ ШИФРОВАНИЯ OCULUS")
    print("Соответствие требованиям законодательства РФ")
    print("=" * 60)
    
    steps = [
        ("Проверка зависимостей", check_dependencies),
        ("Создание директорий", create_directories),
        ("Настройка конфигурации", setup_configuration),
        ("Инициализация CryptoManager", initialize_crypto_manager),
        ("Настройка базы данных", setup_database),
        ("Создание скрипта резервного копирования", create_backup_script),
        ("Проверка безопасности", run_security_check),
        ("Создание документации", create_documentation)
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
    print("РЕЗУЛЬТАТЫ УСТАНОВКИ")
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
        print("\n🎉 УСТАНОВКА ЗАВЕРШЕНА УСПЕШНО!")
        print("\nСледующие шаги:")
        print("1. Обновите базу данных: psql -U user -d database -f database_update.sql")
        print("2. Запустите тесты: python test_encryption.py")
        print("3. Создайте резервную копию ключей: ./backup_keys.sh")
        print("4. Изучите документацию: ENCRYPTION_README.md")
        print("\nСистема готова к использованию в продакшене!")
    else:
        print("\n⚠️  УСТАНОВКА ЗАВЕРШЕНА С ОШИБКАМИ")
        print("Проверьте логи и исправьте ошибки перед использованием")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main() 