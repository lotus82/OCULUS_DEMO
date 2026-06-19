#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Запуск интерфейса управления данными OCULUS
"""

import tkinter as tk
from tkinter import messagebox
import sys
from pathlib import Path

def main():
    """Основная функция"""
    try:
        # Проверяем наличие базы данных
        data_file = Path(__file__).parent / "data" / "data.db"
        if not data_file.exists():
            messagebox.showerror("Ошибка", 
                               "База данных не найдена!\n\n"
                               "Сначала создайте базу данных, запустив:\n"
                               "python run_database.py")
            return 1
        
        # Импортируем интерфейс
        from interface.tk.main_data_ui import OculusDataUI
        
        # Создаем главное окно
        root = tk.Tk()
        app = OculusDataUI(root)
        
        # Запускаем главный цикл
        root.mainloop()
        
        return 0
        
    except ImportError as e:
        messagebox.showerror("Ошибка импорта", 
                           f"Не удалось импортировать модули:\n{e}\n\n"
                           "Убедитесь, что все файлы созданы корректно.")
        return 1
    except Exception as e:
        messagebox.showerror("Критическая ошибка", 
                           f"Произошла ошибка:\n{e}")
        return 1

if __name__ == "__main__":
    exit(main()) 