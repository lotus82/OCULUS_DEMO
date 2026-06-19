#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Окно управления обследованиями OCULUS
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import json

class InspectionsWindow:
    """Окно управления обследованиями"""
    
    def __init__(self, parent, db_app):
        self.parent = parent
        self.db_app = db_app
        
        self.window = tk.Toplevel(parent)
        self.window.title("Управление обследованиями")
        self.window.geometry("1200x700")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_inspections()
    
    def create_widgets(self):
        """Создание виджетов окна"""
        # Панель поиска и фильтров
        search_frame = ttk.Frame(self.window, padding="10")
        search_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(search_frame, text="Поиск:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side="left", padx=(5, 10))
        
        ttk.Label(search_frame, text="Тип:").pack(side="left")
        self.type_var = tk.StringVar()
        self.type_combo = ttk.Combobox(search_frame, textvariable=self.type_var, width=15)
        self.type_combo['values'] = ['Все'] + self.db_app.get_inspection_types()
        self.type_combo.set('Все')
        self.type_combo.pack(side="left", padx=(5, 10))
        
        ttk.Label(search_frame, text="Дата с:").pack(side="left")
        self.date_from_var = tk.StringVar()
        self.date_from_entry = ttk.Entry(search_frame, textvariable=self.date_from_var, width=12)
        self.date_from_entry.pack(side="left", padx=(5, 10))
        
        ttk.Label(search_frame, text="Дата по:").pack(side="left")
        self.date_to_var = tk.StringVar()
        self.date_to_entry = ttk.Entry(search_frame, textvariable=self.date_to_var, width=12)
        self.date_to_entry.pack(side="left", padx=(5, 10))
        
        ttk.Button(search_frame, text="Поиск", command=self.search_inspections).pack(side="left", padx=(5, 10))
        ttk.Button(search_frame, text="Сброс", command=self.reset_search).pack(side="left")
        
        # Кнопки управления
        btn_frame = ttk.Frame(self.window, padding="10")
        btn_frame.pack(fill="x", padx=10)
        
        ttk.Button(btn_frame, text="Добавить обследование", command=self.add_inspection).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Редактировать", command=self.edit_inspection).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Удалить", command=self.delete_inspection).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Просмотр результатов", command=self.view_results).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Обновить", command=self.load_inspections).pack(side="right")
        
        # Таблица обследований
        table_frame = ttk.Frame(self.window, padding="10")
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Создание Treeview
        columns = ('ID', 'GUID', 'Пациент', 'Врач', 'Дата', 'Тип', 'Статус', 'Результаты')
        self.inspections_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)
        
        # Настройка колонок
        for col in columns:
            self.inspections_tree.heading(col, text=col)
            if col == 'GUID':
                self.inspections_tree.column(col, width=150)
            elif col == 'Пациент':
                self.inspections_tree.column(col, width=200)
            elif col == 'Врач':
                self.inspections_tree.column(col, width=150)
            elif col == 'Дата':
                self.inspections_tree.column(col, width=120)
            else:
                self.inspections_tree.column(col, width=100)
        
        # Скроллбары
        v_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.inspections_tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.inspections_tree.xview)
        self.inspections_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Размещение
        self.inspections_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Привязка событий
        self.inspections_tree.bind('<Double-1>', self.on_inspection_double_click)
        
        # Привязка сортировки по заголовкам
        for col in columns:
            self.inspections_tree.heading(col, text=col, command=lambda c=col: self.sort_inspections_by_column(c))
        
        # Переменные для сортировки
        self.inspections_data = []
        self.sort_reverse = False
        self.last_sort_column = None
    
    def load_inspections(self):
        """Загрузка списка обследований"""
        try:
            # Получаем обследования
            inspections = self.db_app.get_inspections_list()
            
            # Сохраняем данные для сортировки
            self.inspections_data = []
            for inspection in inspections:
                has_results = "Да" if inspection.get('has_results') else "Нет"
                
                inspection_row = {
                    'id': inspection['id'],
                    'guid': inspection['guid'][:8] + "...",
                    'patient_name': f"{inspection['patient_last_name']} {inspection['patient_first_name']}",
                    'doctor_name': f"{inspection['doctor_last_name']} {inspection['doctor_first_name']}",
                    'inspection_date': inspection['inspection_date'],
                    'inspection_type': inspection['inspection_type'],
                    'status': inspection['status'],
                    'has_results': has_results,
                    'raw_data': inspection
                }
                self.inspections_data.append(inspection_row)
            
            # Отображаем данные
            self.display_inspections_data()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить обследования: {e}")
    
    def display_inspections_data(self):
        """Отображение данных обследований в таблице"""
        # Очищаем таблицу
        for item in self.inspections_tree.get_children():
            self.inspections_tree.delete(item)
        
        # Заполняем таблицу
        for inspection_row in self.inspections_data:
            self.inspections_tree.insert('', 'end', values=(
                inspection_row['id'],
                inspection_row['guid'],
                inspection_row['patient_name'],
                inspection_row['doctor_name'],
                inspection_row['inspection_date'],
                inspection_row['inspection_type'],
                inspection_row['status'],
                inspection_row['has_results']
            ))
    
    def sort_inspections_by_column(self, column):
        """Сортировка обследований по столбцу"""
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
            elif column == 'Пациент':
                key_func = lambda x: x['patient_name'].lower()
            elif column == 'Врач':
                key_func = lambda x: x['doctor_name'].lower()
            elif column == 'Дата':
                key_func = lambda x: x['inspection_date']
            elif column == 'Тип':
                key_func = lambda x: x['inspection_type'].lower()
            elif column == 'Статус':
                key_func = lambda x: x['status'].lower()
            elif column == 'Результаты':
                key_func = lambda x: x['has_results']
            else:
                return
            
            # Сортируем данные
            self.inspections_data.sort(key=key_func, reverse=self.sort_reverse)
            
            # Обновляем отображение
            self.display_inspections_data()
            
            # Обновляем заголовок с индикатором сортировки
            self.update_sort_indicator(column)
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сортировки: {e}")
    
    def update_sort_indicator(self, column):
        """Обновление индикатора сортировки в заголовке"""
        # Сбрасываем все заголовки
        columns = ['ID', 'GUID', 'Пациент', 'Врач', 'Дата', 'Тип', 'Статус', 'Результаты']
        for col in columns:
            if col == column:
                # Добавляем индикатор направления
                indicator = " ▼" if self.sort_reverse else " ▲"
                self.inspections_tree.heading(col, text=col + indicator)
            else:
                self.inspections_tree.heading(col, text=col)
    
    def search_inspections(self):
        """Поиск обследований"""
        try:
            search_term = self.search_var.get().strip()
            inspection_type = self.type_var.get()
            date_from = self.date_from_var.get().strip()
            date_to = self.date_to_var.get().strip()
            
            # Получаем отфильтрованные обследования
            inspections = self.db_app.get_inspections_list(
                search_term=search_term,
                inspection_type=inspection_type if inspection_type != 'Все' else "",
                date_from=date_from if date_from else None,
                date_to=date_to if date_to else None
            )
            
            # Обновляем данные для сортировки
            self.inspections_data = []
            for inspection in inspections:
                has_results = "Да" if inspection.get('has_results') else "Нет"
                
                inspection_row = {
                    'id': inspection['id'],
                    'guid': inspection['guid'][:8] + "...",
                    'patient_name': f"{inspection['patient_last_name']} {inspection['patient_first_name']}",
                    'doctor_name': f"{inspection['doctor_last_name']} {inspection['doctor_first_name']}",
                    'inspection_date': inspection['inspection_date'],
                    'inspection_type': inspection['inspection_type'],
                    'status': inspection['status'],
                    'has_results': has_results,
                    'raw_data': inspection
                }
                self.inspections_data.append(inspection_row)
            
            # Сбрасываем сортировку при поиске
            self.sort_reverse = False
            self.last_sort_column = None
            
            # Отображаем данные
            self.display_inspections_data()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка поиска: {e}")
    
    def reset_search(self):
        """Сброс поиска"""
        self.search_var.set("")
        self.type_var.set("Все")
        self.date_from_var.set("")
        self.date_to_var.set("")
        self.load_inspections()
    
    def add_inspection(self):
        """Добавление обследования"""
        InspectionDialog(self.window, self.db_app, callback=self.load_inspections)
    
    def edit_inspection(self):
        """Редактирование обследования"""
        selection = self.inspections_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите обследование для редактирования")
            return
        
        inspection_id = self.inspections_tree.item(selection[0])['values'][0]
        InspectionDialog(self.window, self.db_app, inspection_id=inspection_id, callback=self.load_inspections)
    
    def delete_inspection(self):
        """Удаление обследования"""
        selection = self.inspections_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите обследование для удаления")
            return
        
        inspection_id = self.inspections_tree.item(selection[0])['values'][0]
        patient_name = self.inspections_tree.item(selection[0])['values'][2]
        
        if messagebox.askyesno("Подтверждение", f"Вы действительно хотите удалить обследование пациента '{patient_name}'?"):
            try:
                if self.db_app.delete_inspection(inspection_id):
                    messagebox.showinfo("Успех", "Обследование успешно удалено")
                    self.load_inspections()
                else:
                    messagebox.showerror("Ошибка", "Не удалось удалить обследование")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка удаления: {e}")
    
    def view_results(self):
        """Просмотр результатов обследования"""
        selection = self.inspections_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите обследование для просмотра результатов")
            return
        
        inspection_id = self.inspections_tree.item(selection[0])['values'][0]
        guid = self.inspections_tree.item(selection[0])['values'][1]
        
        try:
            results = self.db_app.get_inspection_results(guid)
            if results:
                ResultsViewer(self.window, results, guid)
            else:
                messagebox.showinfo("Информация", "Результаты обследования не найдены")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка получения результатов: {e}")
    
    def on_inspection_double_click(self, event):
        """Двойной клик по обследованию"""
        self.edit_inspection()


class InspectionDialog:
    """Диалог добавления/редактирования обследования"""
    
    def __init__(self, parent, db_app, inspection_id=None, callback=None):
        self.parent = parent
        self.db_app = db_app
        self.inspection_id = inspection_id
        self.callback = callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("Добавление обследования" if inspection_id is None else "Редактирование обследования")
        self.window.geometry("600x700")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        if inspection_id:
            self.load_inspection_data()
    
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
        ttk.Label(scrollable_frame, text="Пациент:").grid(row=0, column=0, sticky="w", pady=5)
        self.patient_var = tk.StringVar()
        self.patient_combo = ttk.Combobox(scrollable_frame, textvariable=self.patient_var, width=40)
        self.patient_combo.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Врач:").grid(row=1, column=0, sticky="w", pady=5)
        self.doctor_var = tk.StringVar()
        self.doctor_combo = ttk.Combobox(scrollable_frame, textvariable=self.doctor_var, width=40)
        self.doctor_combo.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Дата обследования:").grid(row=2, column=0, sticky="w", pady=5)
        self.date_var = tk.StringVar()
        self.date_entry = ttk.Entry(scrollable_frame, textvariable=self.date_var, width=40)
        self.date_entry.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=5)
        ttk.Label(scrollable_frame, text="(формат: YYYY-MM-DD HH:MM:SS)").grid(row=2, column=2, sticky="w", padx=(5, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Тип обследования:").grid(row=3, column=0, sticky="w", pady=5)
        self.type_var = tk.StringVar()
        self.type_combo = ttk.Combobox(scrollable_frame, textvariable=self.type_var, width=37)
        self.type_combo['values'] = self.db_app.get_inspection_types()
        self.type_combo.set('ophthalmology')
        self.type_combo.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Статус:").grid(row=4, column=0, sticky="w", pady=5)
        self.status_var = tk.StringVar()
        self.status_combo = ttk.Combobox(scrollable_frame, textvariable=self.status_var, width=37)
        self.status_combo['values'] = ['pending', 'in_progress', 'completed', 'cancelled']
        self.status_combo.set('completed')
        self.status_combo.grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Примечания:").grid(row=5, column=0, sticky="w", pady=5)
        self.notes_var = tk.StringVar()
        self.notes_entry = ttk.Entry(scrollable_frame, textvariable=self.notes_var, width=40)
        self.notes_entry.grid(row=5, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(scrollable_frame, text="Результаты (JSON):").grid(row=6, column=0, sticky="w", pady=5)
        self.results_text = tk.Text(scrollable_frame, height=10, width=50)
        self.results_text.grid(row=6, column=1, columnspan=2, sticky="ew", padx=(10, 0), pady=5)
        
        # Кнопки
        btn_frame = ttk.Frame(scrollable_frame)
        btn_frame.grid(row=7, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Сохранить", command=self.save_inspection).pack(side="left", padx=(0, 10))
        ttk.Button(btn_frame, text="Отмена", command=self.window.destroy).pack(side="left")
        
        # Настройка колонок
        scrollable_frame.grid_columnconfigure(1, weight=1)
        
        # Размещение canvas и scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Загрузка списков пациентов и врачей
        self.load_patients_and_doctors()
    
    def load_patients_and_doctors(self):
        """Загрузка списков пациентов и врачей"""
        try:
            # Пациенты
            patients = self.db_app.get_patients_list()
            patient_list = [f"{p['last_name']} {p['first_name']} (ID: {p['id']})" for p in patients]
            self.patient_combo['values'] = patient_list
            
            # Врачи
            users = self.db_app.get_users_list()
            doctor_list = [f"{u['last_name']} {u['first_name']} (ID: {u['id']})" for u in users if u['role_name'] == 'doctor']
            self.doctor_combo['values'] = doctor_list
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить списки: {e}")
    
    def load_inspection_data(self):
        """Загрузка данных обследования для редактирования"""
        try:
            # Здесь должна быть загрузка данных обследования
            # Пока оставляем пустым
            pass
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить данные обследования: {e}")
    
    def save_inspection(self):
        """Сохранение обследования"""
        try:
            # Валидация
            if not self.patient_var.get().strip():
                messagebox.showerror("Ошибка", "Выберите пациента")
                return
            
            if not self.doctor_var.get().strip():
                messagebox.showerror("Ошибка", "Выберите врача")
                return
            
            if not self.date_var.get().strip():
                messagebox.showerror("Ошибка", "Введите дату обследования")
                return
            
            # Извлечение ID из строк
            patient_id = int(self.patient_var.get().split('(ID: ')[1].rstrip(')'))
            doctor_id = int(self.doctor_var.get().split('(ID: ')[1].rstrip(')'))
            
            # Подготовка данных
            inspection_data = {
                'patient_id': patient_id,
                'doctor_id': doctor_id,
                'inspection_date': self.date_var.get().strip(),
                'inspection_type': self.type_var.get(),
                'status': self.status_var.get(),
                'notes': self.notes_var.get().strip(),
                'results': {}
            }
            
            # Парсинг результатов JSON
            results_text = self.results_text.get("1.0", tk.END).strip()
            if results_text:
                try:
                    inspection_data['results'] = json.loads(results_text)
                except json.JSONDecodeError:
                    messagebox.showerror("Ошибка", "Неверный формат JSON в результатах")
                    return
            
            # Сохранение
            if self.inspection_id:
                # Редактирование
                if self.db_app.update_inspection(self.inspection_id, inspection_data):
                    messagebox.showinfo("Успех", "Обследование успешно обновлено")
                    self.window.destroy()
                    if self.callback:
                        self.callback()
                else:
                    messagebox.showerror("Ошибка", "Не удалось обновить обследование")
            else:
                # Создание
                if self.db_app.create_inspection(inspection_data):
                    messagebox.showinfo("Успех", "Обследование успешно создано")
                    self.window.destroy()
                    if self.callback:
                        self.callback()
                else:
                    messagebox.showerror("Ошибка", "Не удалось создать обследование")
                    
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сохранения: {e}")


class ResultsViewer:
    """Окно просмотра результатов обследования"""
    
    def __init__(self, parent, results, guid):
        self.parent = parent
        self.results = results
        self.guid = guid
        
        self.window = tk.Toplevel(parent)
        self.window.title(f"Результаты обследования {guid[:8]}...")
        self.window.geometry("800x600")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
    
    def create_widgets(self):
        """Создание виджетов окна"""
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill="both", expand=True)
        
        # Заголовок
        title_label = ttk.Label(main_frame, text=f"Результаты обследования {self.guid[:8]}...", 
                               font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Текстовое поле с результатами
        ttk.Label(main_frame, text="Результаты обследования:").pack(anchor="w")
        
        results_text = tk.Text(main_frame, height=25, width=80)
        results_text.pack(fill="both", expand=True, pady=(5, 20))
        
        # Вставляем результаты в красивом формате
        results_text.insert("1.0", json.dumps(self.results, indent=2, ensure_ascii=False))
        results_text.config(state="disabled")
        
        # Кнопка закрытия
        ttk.Button(main_frame, text="Закрыть", command=self.window.destroy).pack() 