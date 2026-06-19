#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Окно управления пациентами: поиск, фильтры, CRUD-операции.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

class PatientsWindow:
    """Окно управления пациентами"""
    
    def __init__(self, parent, db_app):
        self.parent = parent
        self.db_app = db_app
        
        self.window = tk.Toplevel(parent)
        self.window.title("Управление пациентами")
        self.window.geometry("1000x700")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_patients()
    
    def create_widgets(self):
        """Создание виджетов окна"""
        # Панель поиска
        search_frame = ttk.Frame(self.window, padding="10")
        search_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(search_frame, text="Поиск:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=40)
        self.search_entry.pack(side="left", padx=(5, 10))
        
        ttk.Button(search_frame, text="Поиск", command=self.search_patients).pack(side="left", padx=(5, 10))
        ttk.Button(search_frame, text="Сброс", command=self.reset_search).pack(side="left")
        
        # Кнопки управления
        btn_frame = ttk.Frame(self.window, padding="10")
        btn_frame.pack(fill="x", padx=10)
        
        ttk.Button(btn_frame, text="Добавить пациента", command=self.add_patient).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Редактировать", command=self.edit_patient).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Удалить", command=self.delete_patient).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Обновить", command=self.load_patients).pack(side="right")
        
        # Таблица пациентов
        table_frame = ttk.Frame(self.window, padding="10")
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Создание Treeview
        columns = ('ID', 'GUID', 'ФИО', 'Дата рождения', 'Пол', 'Телефон', 'СНИЛС', 'Статус')
        self.patients_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)
        
        # Настройка колонок
        for col in columns:
            self.patients_tree.heading(col, text=col)
            if col == 'GUID':
                self.patients_tree.column(col, width=150)
            elif col == 'ФИО':
                self.patients_tree.column(col, width=200)
            else:
                self.patients_tree.column(col, width=100)
        
        # Скроллбары
        v_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.patients_tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.patients_tree.xview)
        self.patients_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Размещение
        self.patients_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Привязка событий
        self.patients_tree.bind('<Double-1>', self.on_patient_double_click)
        
        # Привязка сортировки по заголовкам
        for col in columns:
            self.patients_tree.heading(col, text=col, command=lambda c=col: self.sort_patients_by_column(c))
        
        # Переменные для сортировки
        self.patients_data = []
        self.sort_reverse = False
        self.last_sort_column = None
    
    def load_patients(self):
        """Загрузка списка пациентов"""
        try:
            # Получаем пациентов
            patients = self.db_app.get_patients_list()
            
            # Сохраняем данные для сортировки
            self.patients_data = []
            for patient in patients:
                status = "Активен" if patient['is_active'] else "Неактивен"
                sex_display = {'male': 'М', 'female': 'Ж', 'other': 'Другое'}.get(patient['sex'], patient['sex'])
                
                patient_row = {
                    'id': patient['id'],
                    'guid': patient['guid'][:8] + "...",
                    'full_name': f"{patient['last_name']} {patient['first_name']} {patient['middle_name'] or ''}".strip(),
                    'date_of_birth': patient['date_of_birth'],
                    'sex': sex_display,
                    'phone': patient['phone'] or '',
                    'snils': patient['snils'] or '',
                    'status': status,
                    'raw_data': patient
                }
                self.patients_data.append(patient_row)
            
            # Отображаем данные
            self.display_patients_data()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить пациентов: {e}")
    
    def display_patients_data(self):
        """Отображение данных пациентов в таблице"""
        # Очищаем таблицу
        for item in self.patients_tree.get_children():
            self.patients_tree.delete(item)
        
        # Заполняем таблицу
        for patient_row in self.patients_data:
            self.patients_tree.insert('', 'end', values=(
                patient_row['id'],
                patient_row['guid'],
                patient_row['full_name'],
                patient_row['date_of_birth'],
                patient_row['sex'],
                patient_row['phone'],
                patient_row['snils'],
                patient_row['status']
            ))
    
    def sort_patients_by_column(self, column):
        """Сортировка пациентов по столбцу"""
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
            elif column == 'GUID':
                key_func = lambda x: x['guid'].lower()
            elif column == 'ФИО':
                key_func = lambda x: x['full_name'].lower()
            elif column == 'Дата рождения':
                key_func = lambda x: x['date_of_birth']
            elif column == 'Пол':
                key_func = lambda x: x['sex']
            elif column == 'Телефон':
                key_func = lambda x: (x['phone'] or '').lower()
            elif column == 'СНИЛС':
                key_func = lambda x: (x['snils'] or '').lower()
            elif column == 'Статус':
                key_func = lambda x: x['status'].lower()
            else:
                return
            
            # Сортируем данные
            self.patients_data.sort(key=key_func, reverse=self.sort_reverse)
            
            # Обновляем отображение
            self.display_patients_data()
            
            # Обновляем заголовок с индикатором сортировки
            self.update_sort_indicator(column)
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сортировки: {e}")
    
    def update_sort_indicator(self, column):
        """Обновление индикатора сортировки в заголовке"""
        # Сбрасываем все заголовки
        columns = ['ID', 'GUID', 'ФИО', 'Дата рождения', 'Пол', 'Телефон', 'СНИЛС', 'Статус']
        for col in columns:
            if col == column:
                # Добавляем индикатор направления
                indicator = " ▼" if self.sort_reverse else " ▲"
                self.patients_tree.heading(col, text=col + indicator)
            else:
                self.patients_tree.heading(col, text=col)
    
    def search_patients(self):
        """Поиск пациентов"""
        try:
            search_term = self.search_var.get().strip()
            if not search_term:
                self.load_patients()
                return
            
            # Получаем отфильтрованных пациентов
            patients = self.db_app.get_patients_list(search_term=search_term)
            
            # Обновляем данные для сортировки
            self.patients_data = []
            for patient in patients:
                status = "Активен" if patient['is_active'] else "Неактивен"
                sex_display = {'male': 'М', 'female': 'Ж', 'other': 'Другое'}.get(patient['sex'], patient['sex'])
                
                patient_row = {
                    'id': patient['id'],
                    'guid': patient['guid'][:8] + "...",
                    'full_name': f"{patient['last_name']} {patient['first_name']} {patient['middle_name'] or ''}".strip(),
                    'date_of_birth': patient['date_of_birth'],
                    'sex': sex_display,
                    'phone': patient['phone'] or '',
                    'snils': patient['snils'] or '',
                    'status': status,
                    'raw_data': patient
                }
                self.patients_data.append(patient_row)
            
            # Сбрасываем сортировку при поиске
            self.sort_reverse = False
            self.last_sort_column = None
            
            # Отображаем данные
            self.display_patients_data()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка поиска: {e}")
    
    def reset_search(self):
        """Сброс поиска"""
        self.search_var.set("")
        self.load_patients()
    
    def add_patient(self):
        """Добавление пациента"""
        PatientDialog(self.window, self.db_app, callback=self.load_patients)
    
    def edit_patient(self):
        """Редактирование пациента"""
        selection = self.patients_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите пациента для редактирования")
            return
        
        patient_id = self.patients_tree.item(selection[0])['values'][0]
        PatientDialog(self.window, self.db_app, patient_id=patient_id, callback=self.load_patients)
    
    def delete_patient(self):
        """Удаление пациента"""
        selection = self.patients_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите пациента для удаления")
            return
        
        patient_id = self.patients_tree.item(selection[0])['values'][0]
        patient_name = self.patients_tree.item(selection[0])['values'][2]
        
        if messagebox.askyesno("Подтверждение", f"Вы действительно хотите удалить пациента '{patient_name}'?"):
            try:
                if self.db_app.delete_patient(patient_id):
                    messagebox.showinfo("Успех", "Пациент успешно удален")
                    self.load_patients()
                else:
                    messagebox.showerror("Ошибка", "Не удалось удалить пациента")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка удаления: {e}")
    
    def on_patient_double_click(self, event):
        """Двойной клик по пациенту"""
        self.edit_patient()


class PatientDialog:
    """Диалог добавления/редактирования пациента"""
    
    def __init__(self, parent, db_app, patient_id=None, callback=None):
        self.parent = parent
        self.db_app = db_app
        self.patient_id = patient_id
        self.callback = callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("Добавление пациента" if patient_id is None else "Редактирование пациента")
        self.window.geometry("500x600")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        if patient_id:
            self.load_patient_data()
    
    def create_widgets(self):
        """Создание виджетов диалога"""
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill="both", expand=True)
        
        # Создаем скроллируемый фрейм
        canvas = tk.Canvas(main_frame)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Поля ввода
        ttk.Label(scrollable_frame, text="Фамилия:").grid(row=0, column=0, sticky="w", pady=5)
        self.last_name_var = tk.StringVar()
        self.last_name_entry = ttk.Entry(scrollable_frame, textvariable=self.last_name_var, width=30)
        self.last_name_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Имя:").grid(row=1, column=0, sticky="w", pady=5)
        self.first_name_var = tk.StringVar()
        self.first_name_entry = ttk.Entry(scrollable_frame, textvariable=self.first_name_var, width=30)
        self.first_name_entry.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Отчество:").grid(row=2, column=0, sticky="w", pady=5)
        self.middle_name_var = tk.StringVar()
        self.middle_name_entry = ttk.Entry(scrollable_frame, textvariable=self.middle_name_var, width=30)
        self.middle_name_entry.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Дата рождения:").grid(row=3, column=0, sticky="w", pady=5)
        self.birth_date_var = tk.StringVar()
        self.birth_date_entry = ttk.Entry(scrollable_frame, textvariable=self.birth_date_var, width=30)
        self.birth_date_entry.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=5)
        ttk.Label(scrollable_frame, text="(формат: YYYY-MM-DD)").grid(row=3, column=2, sticky="w", padx=(5, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Пол:").grid(row=4, column=0, sticky="w", pady=5)
        self.sex_var = tk.StringVar()
        self.sex_combo = ttk.Combobox(scrollable_frame, textvariable=self.sex_var, width=27)
        self.sex_combo['values'] = ['male', 'female', 'other']
        self.sex_combo.set('male')
        self.sex_combo.grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Телефон:").grid(row=5, column=0, sticky="w", pady=5)
        self.phone_var = tk.StringVar()
        self.phone_entry = ttk.Entry(scrollable_frame, textvariable=self.phone_var, width=30)
        self.phone_entry.grid(row=5, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Email:").grid(row=6, column=0, sticky="w", pady=5)
        self.email_var = tk.StringVar()
        self.email_entry = ttk.Entry(scrollable_frame, textvariable=self.email_var, width=30)
        self.email_entry.grid(row=6, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="СНИЛС:").grid(row=7, column=0, sticky="w", pady=5)
        self.snils_var = tk.StringVar()
        self.snils_entry = ttk.Entry(scrollable_frame, textvariable=self.snils_var, width=30)
        self.snils_entry.grid(row=7, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Полис ОМС:").grid(row=8, column=0, sticky="w", pady=5)
        self.oms_var = tk.StringVar()
        self.oms_entry = ttk.Entry(scrollable_frame, textvariable=self.oms_var, width=30)
        self.oms_entry.grid(row=8, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Адрес:").grid(row=9, column=0, sticky="w", pady=5)
        self.address_var = tk.StringVar()
        self.address_entry = ttk.Entry(scrollable_frame, textvariable=self.address_var, width=30)
        self.address_entry.grid(row=9, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Кнопки
        btn_frame = ttk.Frame(scrollable_frame)
        btn_frame.grid(row=10, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Сохранить", command=self.save_patient).pack(side="left", padx=(0, 10))
        ttk.Button(btn_frame, text="Отмена", command=self.window.destroy).pack(side="left")
        
        # Настройка колонок
        scrollable_frame.grid_columnconfigure(1, weight=1)
        
        # Размещение canvas и scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def load_patient_data(self):
        """Загрузка данных пациента для редактирования"""
        try:
            patient = self.db_app.get_patient_by_id(self.patient_id)
            if patient:
                self.last_name_var.set(patient['last_name'])
                self.first_name_var.set(patient['first_name'])
                self.middle_name_var.set(patient['middle_name'] or '')
                self.birth_date_var.set(patient['date_of_birth'])
                self.sex_var.set(patient['sex'])
                self.phone_var.set(patient['phone'] or '')
                self.email_var.set(patient['email'] or '')
                self.snils_var.set(patient['snils'] or '')
                self.oms_var.set(patient['oms_policy'] or '')
                self.address_var.set(patient['address'] or '')
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить данные пациента: {e}")
    
    def save_patient(self):
        """Сохранение пациента"""
        try:
            # Валидация
            if not self.last_name_var.get().strip():
                messagebox.showerror("Ошибка", "Введите фамилию")
                return
            
            if not self.first_name_var.get().strip():
                messagebox.showerror("Ошибка", "Введите имя")
                return
            
            if not self.birth_date_var.get().strip():
                messagebox.showerror("Ошибка", "Введите дату рождения")
                return
            
            # Подготовка данных
            patient_data = {
                'first_name': self.first_name_var.get().strip(),
                'last_name': self.last_name_var.get().strip(),
                'middle_name': self.middle_name_var.get().strip(),
                'date_of_birth': self.birth_date_var.get().strip(),
                'sex': self.sex_var.get(),
                'phone': self.phone_var.get().strip(),
                'email': self.email_var.get().strip(),
                'snils': self.snils_var.get().strip(),
                'oms_policy': self.oms_var.get().strip(),
                'address': self.address_var.get().strip()
            }
            
            # Сохранение
            if self.patient_id:
                # Редактирование
                if self.db_app.update_patient(self.patient_id, patient_data):
                    messagebox.showinfo("Успех", "Пациент успешно обновлен")
                    self.window.destroy()
                    if self.callback:
                        self.callback()
                else:
                    messagebox.showerror("Ошибка", "Не удалось обновить пациента")
            else:
                # Создание
                if self.db_app.create_patient(patient_data):
                    messagebox.showinfo("Успех", "Пациент успешно создан")
                    self.window.destroy()
                    if self.callback:
                        self.callback()
                else:
                    messagebox.showerror("Ошибка", "Не удалось создать пациента")
                    
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сохранения: {e}") 