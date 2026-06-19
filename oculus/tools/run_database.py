#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Быстрый запуск и тестирование базы данных OCULUS
"""

import os
import sys
from pathlib import Path

def main():
    """Основная функция"""
    
    print("OCULUS - Быстрый запуск базы данных")
    print("=" * 50)
    
    # Определяем текущую директорию
    current_dir = Path(__file__).parent
    data_dir = current_dir / "data"
    
    print(f"Текущая директория: {current_dir}")
    print(f"Директория данных: {data_dir}")
    
    # Проверяем существование директории данных
    if not data_dir.exists():
        print(f"Создаем директорию данных: {data_dir}")
        data_dir.mkdir(parents=True, exist_ok=True)
    
    # Проверяем существование базы данных
    db_file = data_dir / "data.db"
    if db_file.exists():
        print(f"✓ База данных уже существует: {db_file}")
        choice = input("Хотите пересоздать базу данных? (y/N): ").strip().lower()
        if choice == 'y':
            print("Удаляем существующую базу данных...")
            db_file.unlink()
        else:
            print("Используем существующую базу данных")
    
    # Создаем базу данных
    if not db_file.exists():
        print("\nСоздаем базу данных...")
        try:
            # Импортируем и запускаем создание базы данных
            sys.path.append(str(current_dir))
            from data.create_database import DatabaseManager
            
            db_manager = DatabaseManager(str(current_dir))
            if db_manager.create_database():
                print("✓ База данных создана успешно!")
            else:
                print("✗ Ошибка создания базы данных")
                return 1
                
        except Exception as e:
            print(f"✗ Ошибка: {e}")
            return 1
    
    # Запускаем тестирование
    print("\nЗапускаем тестирование...")
    try:
        from data.test_database import main as test_main
        test_result = test_main()
        
        if test_result == 0:
            print("\n🎉 База данных готова к использованию!")
            print("\nПример использования:")
            print("from api.bd_sqlite import BdSqlite")
            print("db = BdSqlite(base_folder='.', database='data.db')")
            print("stats = db.get_database_stats()")
            print("print(stats)")
        else:
            print("\n⚠ Обнаружены проблемы в базе данных")
            return 1
            
    except Exception as e:
        print(f"✗ Ошибка при тестировании: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main()) 