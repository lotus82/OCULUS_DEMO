#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Главный файл для запуска интерфейса управления данными OCULUS
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os
from pathlib import Path

# Добавляем путь к модулям проекта
sys.path.append(str(Path(__file__).parent.parent.parent))

from .app import DatabaseApp
from .patients_window import PatientsWindow
from .inspections_window import InspectionsWindow
from .audit_window import AuditWindow, StatsWindow

class OculusDataUI:
    """
    Основной класс интерфейса OCULUS для управления данными
    """
    
    def __init__(self, root):
        self.root = root
        self.root.title("OCULUS - Управление данными")
        self.root.geometry("1200x800")
        
        # Инициализация базы данных
        self.db_app = DatabaseApp()
        
        # Создание интерфейса
        self.create_menu()
        self.create_main_frame()
        
    def create_menu(self):
        """Создание главного меню"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Меню управления
        manage_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Управление", menu=manage_menu)
        manage_menu.add_command(label="Пользователи", command=self.show_users_window)
        manage_menu.add_command(label="Пациенты", command=self.show_patients_window)
        manage_menu.add_command(label="Обследования", command=self.show_inspections_window)
        
        # Меню аудита
        audit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Аудит", menu=audit_menu)
        audit_menu.add_command(label="Журнал аудита", command=self.show_audit_window)
        audit_menu.add_command(label="Статистика", command=self.show_stats_window)
        
        # Меню справки
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Справка", menu=help_menu)
        help_menu.add_command(label="О программе", command=self.show_about)
    
    def create_main_frame(self):
        """Создание главного фрейма"""
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Заголовок
        title_label = ttk.Label(self.main_frame, text="OCULUS - Система управления медицинскими данными", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Кнопки быстрого доступа
        ttk.Button(self.main_frame, text="Управление пользователями", 
                  command=self.show_users_window).grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(self.main_frame, text="Управление пациентами", 
                  command=self.show_patients_window).grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        ttk.Button(self.main_frame, text="Управление обследованиями", 
                  command=self.show_inspections_window).grid(row=1, column=2, padx=5, pady=5, sticky="ew")
        
        # Статистика
        self.show_main_stats()
        
        # Настройка колонок
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_columnconfigure(2, weight=1)
    
    def show_main_stats(self):
        """Отображение основной статистики"""
        try:
            stats = self.db_app.get_database_stats()
            
            stats_frame = ttk.LabelFrame(self.main_frame, text="Статистика системы", padding="10")
            stats_frame.grid(row=2, column=0, columnspan=3, pady=20, sticky="ew")
            
            ttk.Label(stats_frame, text=f"Активных пользователей: {stats.get('active_users', 0)}").grid(row=0, column=0, sticky="w")
            ttk.Label(stats_frame, text=f"Активных пациентов: {stats.get('active_patients', 0)}").grid(row=0, column=1, sticky="w", padx=(20, 0))
            ttk.Label(stats_frame, text=f"Завершенных обследований: {stats.get('completed_inspections', 0)}").grid(row=0, column=2, sticky="w", padx=(20, 0))
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить статистику: {e}")
    
    def show_users_window(self):
        """Окно управления пользователями"""
        UsersWindow(self.root, self.db_app)
    
    def show_patients_window(self):
        """Окно управления пациентами"""
        PatientsWindow(self.root, self.db_app)
    
    def show_inspections_window(self):
        """Окно управления обследованиями"""
        InspectionsWindow(self.root, self.db_app)
    
    def show_audit_window(self):
        """Окно журнала аудита"""
        AuditWindow(self.root, self.db_app)
    
    def show_stats_window(self):
        """Окно статистики"""
        StatsWindow(self.root, self.db_app)
    
    def show_about(self):
        """Окно о программе"""
        messagebox.showinfo("О программе", 
                           "OCULUS - Система управления медицинскими данными\n\n"
                           "Версия: 1.0.0\n"
                           "Соответствует требованиям ФЗ-152 и приказу Минздрава РФ № 1034н")


class UsersWindow:
    """Окно управления пользователями"""
    
    def __init__(self, parent, db_app):
        self.parent = parent
        self.db_app = db_app
        
        self.window = tk.Toplevel(parent)
        self.window.title("Управление пользователями")
        self.window.geometry("900x600")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_users()
    
    def create_widgets(self):
        """Создание виджетов окна"""
        # Панель поиска и фильтров
        search_frame = ttk.Frame(self.window, padding="10")
        search_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(search_frame, text="Поиск:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side="left", padx=(5, 10))
        
        ttk.Label(search_frame, text="Роль:").pack(side="left")
        self.role_var = tk.StringVar()
        self.role_combo = ttk.Combobox(search_frame, textvariable=self.role_var, width=15)
        self.role_combo['values'] = ['Все', 'administrator', 'operator', 'doctor']
        self.role_combo.set('Все')
        self.role_combo.pack(side="left", padx=(5, 10))
        
        ttk.Button(search_frame, text="Поиск", command=self.search_users).pack(side="left", padx=(5, 10))
        ttk.Button(search_frame, text="Сброс", command=self.reset_search).pack(side="left")
        
        # Кнопки управления
        btn_frame = ttk.Frame(self.window, padding="10")
        btn_frame.pack(fill="x", padx=10)
        
        ttk.Button(btn_frame, text="Добавить пользователя", command=self.add_user).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Редактировать", command=self.edit_user).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Удалить", command=self.delete_user).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Обновить", command=self.load_users).pack(side="right")
        
        # Таблица пользователей
        table_frame = ttk.Frame(self.window, padding="10")
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Создание Treeview
        columns = ('ID', 'Имя пользователя', 'ФИО', 'Роль', 'Email', 'Телефон', 'Статус')
        self.users_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        # Настройка колонок
        for col in columns:
            self.users_tree.heading(col, text=col)
            self.users_tree.column(col, width=100)
        
        # Скроллбары
        v_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.users_tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.users_tree.xview)
        self.users_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Размещение
        self.users_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Привязка событий
        self.users_tree.bind('<Double-1>', self.on_user_double_click)
        
        # Привязка сортировки по заголовкам
        for col in columns:
            self.users_tree.heading(col, text=col, command=lambda c=col: self.sort_users_by_column(c))
        
        # Переменные для сортировки
        self.users_data = []
        self.sort_reverse = False
        self.last_sort_column = None
    
    def load_users(self):
        """Загрузка списка пользователей"""
        try:
            # Очищаем таблицу
            for item in self.users_tree.get_children():
                self.users_tree.delete(item)
            
            # Получаем пользователей
            users = self.db_app.get_users_list()
            
            # Сохраняем данные для сортировки
            self.users_data = []
            for user in users:
                status = "Активен" if user['is_active'] else "Неактивен"
                user_row = {
                    'id': user['id'],
                    'username': user['username'],
                    'full_name': f"{user['last_name']} {user['first_name']}",
                    'role_name': user['role_name'],
                    'email': user['email'] or '',
                    'phone': user['phone'] or '',
                    'status': status,
                    'raw_data': user
                }
                self.users_data.append(user_row)
            
            # Отображаем данные
            self.display_users_data()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить пользователей: {e}")
    
    def display_users_data(self):
        """Отображение данных пользователей в таблице"""
        # Очищаем таблицу
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
        
        # Заполняем таблицу
        for user_row in self.users_data:
            self.users_tree.insert('', 'end', values=(
                user_row['id'],
                user_row['username'],
                user_row['full_name'],
                user_row['role_name'],
                user_row['email'],
                user_row['phone'],
                user_row['status']
            ))
    
    def sort_users_by_column(self, column):
        """Сортировка пользователей по столбцу"""
        try:
            # Определяем, нужно ли изменить направление сортировки
            if self.last_sort_column == column:
                self.sort_reverse = not self.sort_reverse
            else:
                self.sort_reverse = False
                self.last_sort_column = column
            
            # Определяем ключ сортировки
            if column == 'ID':
                key_func = lambda x: x['id']
            elif column == 'Имя пользователя':
                key_func = lambda x: x['username'].lower()
            elif column == 'ФИО':
                key_func = lambda x: x['full_name'].lower()
            elif column == 'Роль':
                key_func = lambda x: x['role_name'].lower()
            elif column == 'Email':
                key_func = lambda x: (x['email'] or '').lower()
            elif column == 'Телефон':
                key_func = lambda x: (x['phone'] or '').lower()
            elif column == 'Статус':
                key_func = lambda x: x['status'].lower()
            else:
                return
            
            # Сортируем данные
            self.users_data.sort(key=key_func, reverse=self.sort_reverse)
            
            # Обновляем отображение
            self.display_users_data()
            
            # Обновляем заголовок с индикатором сортировки
            self.update_sort_indicator(column)
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сортировки: {e}")
    
    def update_sort_indicator(self, column):
        """Обновление индикатора сортировки в заголовке"""
        # Сбрасываем все заголовки
        for col in ['ID', 'Имя пользователя', 'ФИО', 'Роль', 'Email', 'Телефон', 'Статус']:
            if col == column:
                # Добавляем индикатор направления
                indicator = " ▼" if self.sort_reverse else " ▲"
                self.users_tree.heading(col, text=col + indicator)
            else:
                self.users_tree.heading(col, text=col)
    
    def search_users(self):
        """Поиск пользователей"""
        try:
            search_term = self.search_var.get().strip()
            role_filter = self.role_var.get()
            
            # Получаем отфильтрованных пользователей
            users = self.db_app.get_users_list(
                search_term=search_term,
                role_filter=role_filter if role_filter != 'Все' else ""
            )
            
            # Обновляем данные для сортировки
            self.users_data = []
            for user in users:
                status = "Активен" if user['is_active'] else "Неактивен"
                user_row = {
                    'id': user['id'],
                    'username': user['username'],
                    'full_name': f"{user['last_name']} {user['first_name']}",
                    'role_name': user['role_name'],
                    'email': user['email'] or '',
                    'phone': user['phone'] or '',
                    'status': status,
                    'raw_data': user
                }
                self.users_data.append(user_row)
            
            # Сбрасываем сортировку при поиске
            self.sort_reverse = False
            self.last_sort_column = None
            
            # Отображаем данные
            self.display_users_data()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка поиска: {e}")
    
    def reset_search(self):
        """Сброс поиска"""
        self.search_var.set("")
        self.role_var.set("Все")
        self.load_users()
    
    def add_user(self):
        """Добавление пользователя"""
        UserDialog(self.window, self.db_app, callback=self.load_users)
    
    def edit_user(self):
        """Редактирование пользователя"""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите пользователя для редактирования")
            return
        
        user_id = self.users_tree.item(selection[0])['values'][0]
        UserDialog(self.window, self.db_app, user_id=user_id, callback=self.load_users)
    
    def delete_user(self):
        """Удаление пользователя"""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите пользователя для удаления")
            return
        
        user_id = self.users_tree.item(selection[0])['values'][0]
        username = self.users_tree.item(selection[0])['values'][1]
        
        if messagebox.askyesno("Подтверждение", f"Вы действительно хотите удалить пользователя '{username}'?"):
            try:
                if self.db_app.delete_user(user_id):
                    messagebox.showinfo("Успех", "Пользователь успешно удален")
                    self.load_users()
                else:
                    messagebox.showerror("Ошибка", "Не удалось удалить пользователя")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка удаления: {e}")
    
    def on_user_double_click(self, event):
        """Двойной клик по пользователю"""
        self.edit_user()


class UserDialog:
    """Диалог добавления/редактирования пользователя"""
    
    def __init__(self, parent, db_app, user_id=None, callback=None):
        self.parent = parent
        self.db_app = db_app
        self.user_id = user_id
        self.callback = callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("Добавление пользователя" if user_id is None else "Редактирование пользователя")
        self.window.geometry("400x500")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        if user_id:
            self.load_user_data()
    
    def create_widgets(self):
        """Создание виджетов диалога"""
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill="both", expand=True)
        
        # Поля ввода
        ttk.Label(main_frame, text="Имя пользователя:").grid(row=0, column=0, sticky="w", pady=5)
        self.username_var = tk.StringVar()
        self.username_entry = ttk.Entry(main_frame, textvariable=self.username_var, width=30)
        self.username_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Пароль:").grid(row=1, column=0, sticky="w", pady=5)
        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(main_frame, textvariable=self.password_var, width=30, show="*")
        self.password_entry.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Фамилия:").grid(row=2, column=0, sticky="w", pady=5)
        self.last_name_var = tk.StringVar()
        self.last_name_entry = ttk.Entry(main_frame, textvariable=self.last_name_var, width=30)
        self.last_name_entry.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Имя:").grid(row=3, column=0, sticky="w", pady=5)
        self.first_name_var = tk.StringVar()
        self.first_name_entry = ttk.Entry(main_frame, textvariable=self.first_name_var, width=30)
        self.first_name_entry.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Отчество:").grid(row=4, column=0, sticky="w", pady=5)
        self.middle_name_var = tk.StringVar()
        self.middle_name_entry = ttk.Entry(main_frame, textvariable=self.middle_name_var, width=30)
        self.middle_name_entry.grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Email:").grid(row=5, column=0, sticky="w", pady=5)
        self.email_var = tk.StringVar()
        self.email_entry = ttk.Entry(main_frame, textvariable=self.email_var, width=30)
        self.email_entry.grid(row=5, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Телефон:").grid(row=6, column=0, sticky="w", pady=5)
        self.phone_var = tk.StringVar()
        self.phone_entry = ttk.Entry(main_frame, textvariable=self.phone_var, width=30)
        self.phone_entry.grid(row=6, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Роль:").grid(row=7, column=0, sticky="w", pady=5)
        self.role_var = tk.StringVar()
        self.role_combo = ttk.Combobox(main_frame, textvariable=self.role_var, width=27)
        self.role_combo['values'] = ['operator', 'doctor', 'administrator']
        self.role_combo.set('operator')
        self.role_combo.grid(row=7, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Кнопки
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=8, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Сохранить", command=self.save_user).pack(side="left", padx=(0, 10))
        ttk.Button(btn_frame, text="Отмена", command=self.window.destroy).pack(side="left")
        
        # Настройка колонок
        main_frame.grid_columnconfigure(1, weight=1)
    
    def load_user_data(self):
        """Загрузка данных пользователя для редактирования"""
        try:
            user = self.db_app.db.get_user_by_id(self.user_id)
            if user:
                self.username_var.set(user['username'])
                self.last_name_var.set(user['last_name'])
                self.first_name_var.set(user['first_name'])
                self.middle_name_var.set(user['middle_name'] or '')
                self.email_var.set(user['email'] or '')
                self.phone_var.set(user['phone'] or '')
                
                # Получаем роль
                roles = {'administrator': 1, 'operator': 2, 'doctor': 3}
                for role_name, role_id in roles.items():
                    if role_id == user['role_id']:
                        self.role_var.set(role_name)
                        break
                
                # Пароль не загружаем для безопасности
                self.password_entry.config(state="disabled")
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить данные пользователя: {e}")
    
    def save_user(self):
        """Сохранение пользователя"""
        try:
            # Валидация
            if not self.username_var.get().strip():
                messagebox.showerror("Ошибка", "Введите имя пользователя")
                return
            
            if not self.password_var.get() and not self.user_id:
                messagebox.showerror("Ошибка", "Введите пароль")
                return
            
            if not self.last_name_var.get().strip():
                messagebox.showerror("Ошибка", "Введите фамилию")
                return
            
            if not self.first_name_var.get().strip():
                messagebox.showerror("Ошибка", "Введите имя")
                return
            
            # Подготовка данных
            user_data = {
                'username': self.username_var.get().strip(),
                'first_name': self.first_name_var.get().strip(),
                'last_name': self.last_name_var.get().strip(),
                'middle_name': self.middle_name_var.get().strip(),
                'email': self.email_var.get().strip(),
                'phone': self.phone_var.get().strip(),
                'role_id': {'administrator': 1, 'operator': 2, 'doctor': 3}[self.role_var.get()]
            }
            
            if self.password_var.get():
                user_data['password'] = self.password_var.get()
            
            # Сохранение
            if self.user_id:
                # Редактирование
                if self.db_app.update_user(self.user_id, user_data):
                    messagebox.showinfo("Успех", "Пользователь успешно обновлен")
                    self.window.destroy()
                    if self.callback:
                        self.callback()
                else:
                    messagebox.showerror("Ошибка", "Не удалось обновить пользователя")
            else:
                # Создание
                if self.db_app.create_user(user_data):
                    messagebox.showinfo("Успех", "Пользователь успешно создан")
                    self.window.destroy()
                    if self.callback:
                        self.callback()
                else:
                    messagebox.showerror("Ошибка", "Не удалось создать пользователя")
                    
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сохранения: {e}")


# Запуск приложения для управления данными
if __name__ == "__main__":
    root = tk.Tk()
    app = OculusDataUI(root)
    root.mainloop() 