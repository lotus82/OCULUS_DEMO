#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Окно журнала аудита OCULUS
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

class AuditWindow:
    """Окно журнала аудита"""
    
    def __init__(self, parent, db_app):
        self.parent = parent
        self.db_app = db_app
        
        self.window = tk.Toplevel(parent)
        self.window.title("Журнал аудита")
        self.window.geometry("1200x700")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_audit_log()
    
    def create_widgets(self):
        """Создание виджетов окна"""
        # Панель фильтров
        filter_frame = ttk.Frame(self.window, padding="10")
        filter_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(filter_frame, text="Таблица:").pack(side="left")
        self.table_var = tk.StringVar()
        self.table_combo = ttk.Combobox(filter_frame, textvariable=self.table_var, width=15)
        self.table_combo['values'] = ['Все', 'users', 'patients', 'inspections']
        self.table_combo.set('Все')
        self.table_combo.pack(side="left", padx=(5, 10))
        
        ttk.Label(filter_frame, text="Действие:").pack(side="left")
        self.action_var = tk.StringVar()
        self.action_combo = ttk.Combobox(filter_frame, textvariable=self.action_var, width=15)
        self.action_combo['values'] = ['Все', 'CREATE', 'READ', 'UPDATE', 'DELETE']
        self.action_combo.set('Все')
        self.action_combo.pack(side="left", padx=(5, 10))
        
        ttk.Label(filter_frame, text="Пользователь ID:").pack(side="left")
        self.user_id_var = tk.StringVar()
        self.user_id_entry = ttk.Entry(filter_frame, textvariable=self.user_id_var, width=10)
        self.user_id_entry.pack(side="left", padx=(5, 10))
        
        ttk.Button(filter_frame, text="Применить фильтры", command=self.apply_filters).pack(side="left", padx=(5, 10))
        ttk.Button(filter_frame, text="Сброс", command=self.reset_filters).pack(side="left")
        
        # Кнопки управления
        btn_frame = ttk.Frame(self.window, padding="10")
        btn_frame.pack(fill="x", padx=10)
        
        ttk.Button(btn_frame, text="Обновить", command=self.load_audit_log).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Экспорт", command=self.export_audit).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Очистить журнал", command=self.clear_audit).pack(side="right")
        
        # Таблица аудита
        table_frame = ttk.Frame(self.window, padding="10")
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Создание Treeview
        columns = ('ID', 'Время', 'Пользователь', 'Действие', 'Таблица', 'ID записи', 'Старые значения', 'Новые значения')
        self.audit_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)
        
        # Настройка колонок
        for col in columns:
            self.audit_tree.heading(col, text=col)
            if col == 'Время':
                self.audit_tree.column(col, width=150)
            elif col == 'Пользователь':
                self.audit_tree.column(col, width=150)
            elif col in ['Старые значения', 'Новые значения']:
                self.audit_tree.column(col, width=200)
            else:
                self.audit_tree.column(col, width=100)
        
        # Скроллбары
        v_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.audit_tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.audit_tree.xview)
        self.audit_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Размещение
        self.audit_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Привязка событий
        self.audit_tree.bind('<Double-1>', self.on_audit_double_click)
        
        # Привязка сортировки по заголовкам
        for col in columns:
            self.audit_tree.heading(col, text=col, command=lambda c=col: self.sort_audit_by_column(c))
        
        # Переменные для сортировки
        self.audit_data = []
        self.sort_reverse = False
        self.last_sort_column = None
    
    def load_audit_log(self):
        """Загрузка журнала аудита"""
        try:
            # Получаем записи аудита
            audit_entries = self.db_app.get_audit_log(limit=1000)
            
            # Сохраняем данные для сортировки
            self.audit_data = []
            for entry in audit_entries:
                # Форматируем время
                timestamp = self.db_app.format_date(entry['timestamp'])
                
                # Форматируем значения
                old_values = entry.get('old_values', '')
                new_values = entry.get('new_values', '')
                
                if old_values and len(old_values) > 50:
                    old_values = old_values[:50] + "..."
                if new_values and len(new_values) > 50:
                    new_values = new_values[:50] + "..."
                
                audit_row = {
                    'id': entry['id'],
                    'timestamp': timestamp,
                    'user_username': entry.get('user_username', 'Неизвестно'),
                    'action': entry['action'],
                    'table_name': entry['table_name'],
                    'record_id': entry.get('record_id', ''),
                    'old_values': old_values,
                    'new_values': new_values,
                    'raw_data': entry
                }
                self.audit_data.append(audit_row)
            
            # Отображаем данные
            self.display_audit_data()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить журнал аудита: {e}")
    
    def display_audit_data(self):
        """Отображение данных аудита в таблице"""
        # Очищаем таблицу
        for item in self.audit_tree.get_children():
            self.audit_tree.delete(item)
        
        # Заполняем таблицу
        for audit_row in self.audit_data:
            self.audit_tree.insert('', 'end', values=(
                audit_row['id'],
                audit_row['timestamp'],
                audit_row['user_username'],
                audit_row['action'],
                audit_row['table_name'],
                audit_row['record_id'],
                audit_row['old_values'],
                audit_row['new_values']
            ))
    
    def sort_audit_by_column(self, column):
        """Сортировка аудита по столбцу"""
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
            elif column == 'Время':
                key_func = lambda x: x['timestamp']
            elif column == 'Пользователь':
                key_func = lambda x: x['user_username'].lower()
            elif column == 'Действие':
                key_func = lambda x: x['action'].lower()
            elif column == 'Таблица':
                key_func = lambda x: x['table_name'].lower()
            elif column == 'ID записи':
                key_func = lambda x: x['record_id'] if x['record_id'] else 0
            elif column == 'Старые значения':
                key_func = lambda x: (x['old_values'] or '').lower()
            elif column == 'Новые значения':
                key_func = lambda x: (x['new_values'] or '').lower()
            else:
                return
            
            # Сортируем данные
            self.audit_data.sort(key=key_func, reverse=self.sort_reverse)
            
            # Обновляем отображение
            self.display_audit_data()
            
            # Обновляем заголовок с индикатором сортировки
            self.update_sort_indicator(column)
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сортировки: {e}")
    
    def update_sort_indicator(self, column):
        """Обновление индикатора сортировки в заголовке"""
        # Сбрасываем все заголовки
        columns = ['ID', 'Время', 'Пользователь', 'Действие', 'Таблица', 'ID записи', 'Старые значения', 'Новые значения']
        for col in columns:
            if col == column:
                # Добавляем индикатор направления
                indicator = " ▼" if self.sort_reverse else " ▲"
                self.audit_tree.heading(col, text=col + indicator)
            else:
                self.audit_tree.heading(col, text=col)
    
    def apply_filters(self):
        """Применение фильтров"""
        try:
            # Получаем параметры фильтров
            table_name = self.table_var.get() if self.table_var.get() != 'Все' else None
            action = self.action_var.get() if self.action_var.get() != 'Все' else None
            user_id = int(self.user_id_var.get()) if self.user_id_var.get().strip() else None
            
            # Получаем отфильтрованные записи
            audit_entries = self.db_app.get_audit_log(
                table_name=table_name,
                action=action,
                user_id=user_id,
                limit=1000
            )
            
            # Обновляем данные для сортировки
            self.audit_data = []
            for entry in audit_entries:
                # Форматируем время
                timestamp = self.db_app.format_date(entry['timestamp'])
                
                # Форматируем значения
                old_values = entry.get('old_values', '')
                new_values = entry.get('new_values', '')
                
                if old_values and len(old_values) > 50:
                    old_values = old_values[:50] + "..."
                if new_values and len(new_values) > 50:
                    new_values = new_values[:50] + "..."
                
                audit_row = {
                    'id': entry['id'],
                    'timestamp': timestamp,
                    'user_username': entry.get('user_username', 'Неизвестно'),
                    'action': entry['action'],
                    'table_name': entry['table_name'],
                    'record_id': entry.get('record_id', ''),
                    'old_values': old_values,
                    'new_values': new_values,
                    'raw_data': entry
                }
                self.audit_data.append(audit_row)
            
            # Сбрасываем сортировку при фильтрации
            self.sort_reverse = False
            self.last_sort_column = None
            
            # Отображаем данные
            self.display_audit_data()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка применения фильтров: {e}")
    
    def reset_filters(self):
        """Сброс фильтров"""
        self.table_var.set("Все")
        self.action_var.set("Все")
        self.user_id_var.set("")
        self.load_audit_log()
    
    def export_audit(self):
        """Экспорт журнала аудита"""
        try:
            from tkinter import filedialog
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
            )
            
            if filename:
                # Получаем все записи
                audit_entries = self.db_app.get_audit_log(limit=10000)
                
                with open(filename, 'w', encoding='utf-8') as f:
                    # Заголовки
                    f.write("ID,Время,Пользователь,Действие,Таблица,ID записи,Старые значения,Новые значения\n")
                    
                    # Данные
                    for entry in audit_entries:
                        timestamp = self.db_app.format_date(entry['timestamp'])
                        old_values = entry.get('old_values', '').replace('"', '""')
                        new_values = entry.get('new_values', '').replace('"', '""')
                        
                        f.write(f'"{entry["id"]}","{timestamp}","{entry.get("user_username", "Неизвестно")}","{entry["action"]}","{entry["table_name"]}","{entry.get("record_id", "")}","{old_values}","{new_values}"\n')
                
                messagebox.showinfo("Успех", f"Журнал аудита экспортирован в файл: {filename}")
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка экспорта: {e}")
    
    def clear_audit(self):
        """Очистка журнала аудита"""
        if messagebox.askyesno("Подтверждение", "Вы действительно хотите очистить весь журнал аудита? Это действие нельзя отменить."):
            try:
                # Здесь должна быть функция очистки журнала
                # Пока просто показываем сообщение
                messagebox.showinfo("Информация", "Функция очистки журнала аудита будет реализована в следующей версии")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка очистки: {e}")
    
    def on_audit_double_click(self, event):
        """Двойной клик по записи аудита"""
        selection = self.audit_tree.selection()
        if not selection:
            return
        
        # Показываем детальную информацию о записи
        entry_id = self.audit_tree.item(selection[0])['values'][0]
        self.show_audit_details(entry_id)
    
    def show_audit_details(self, entry_id):
        """Показ детальной информации о записи аудита"""
        try:
            # Получаем детальную информацию
            audit_entries = self.db_app.get_audit_log(limit=1000)
            entry = next((e for e in audit_entries if e['id'] == entry_id), None)
            
            if entry:
                details_window = tk.Toplevel(self.window)
                details_window.title(f"Детали записи аудита #{entry_id}")
                details_window.geometry("800x600")
                details_window.transient(self.window)
                
                main_frame = ttk.Frame(details_window, padding="20")
                main_frame.pack(fill="both", expand=True)
                
                # Информация о записи
                ttk.Label(main_frame, text=f"Запись аудита #{entry_id}", font=("Arial", 14, "bold")).pack(pady=(0, 20))
                
                info_frame = ttk.LabelFrame(main_frame, text="Основная информация", padding="10")
                info_frame.pack(fill="x", pady=(0, 20))
                
                ttk.Label(info_frame, text=f"Время: {self.db_app.format_date(entry['timestamp'])}").pack(anchor="w")
                ttk.Label(info_frame, text=f"Пользователь: {entry.get('user_username', 'Неизвестно')}").pack(anchor="w")
                ttk.Label(info_frame, text=f"Действие: {entry['action']}").pack(anchor="w")
                ttk.Label(info_frame, text=f"Таблица: {entry['table_name']}").pack(anchor="w")
                ttk.Label(info_frame, text=f"ID записи: {entry.get('record_id', '')}").pack(anchor="w")
                
                # Старые значения
                if entry.get('old_values'):
                    old_frame = ttk.LabelFrame(main_frame, text="Старые значения", padding="10")
                    old_frame.pack(fill="both", expand=True, pady=(0, 10))
                    
                    old_text = tk.Text(old_frame, height=8, width=80)
                    old_text.pack(fill="both", expand=True)
                    old_text.insert("1.0", entry['old_values'])
                    old_text.config(state="disabled")
                
                # Новые значения
                if entry.get('new_values'):
                    new_frame = ttk.LabelFrame(main_frame, text="Новые значения", padding="10")
                    new_frame.pack(fill="both", expand=True, pady=(0, 10))
                    
                    new_text = tk.Text(new_frame, height=8, width=80)
                    new_text.pack(fill="both", expand=True)
                    new_text.insert("1.0", entry['new_values'])
                    new_text.config(state="disabled")
                
                # Кнопка закрытия
                ttk.Button(main_frame, text="Закрыть", command=details_window.destroy).pack(pady=20)
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка показа деталей: {e}")


class StatsWindow:
    """Окно статистики"""
    
    def __init__(self, parent, db_app):
        self.parent = parent
        self.db_app = db_app
        
        self.window = tk.Toplevel(parent)
        self.window.title("Статистика системы")
        self.window.geometry("800x600")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_stats()
    
    def create_widgets(self):
        """Создание виджетов окна"""
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill="both", expand=True)
        
        # Заголовок
        title_label = ttk.Label(main_frame, text="Статистика системы OCULUS", 
                               font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Создаем notebook для вкладок
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill="both", expand=True)
        
        # Вкладка общей статистики
        general_frame = ttk.Frame(notebook, padding="20")
        notebook.add(general_frame, text="Общая статистика")
        
        # Вкладка статистики шифрования
        encryption_frame = ttk.Frame(notebook, padding="20")
        notebook.add(encryption_frame, text="Статистика шифрования")
        
        # Вкладка активности
        activity_frame = ttk.Frame(notebook, padding="20")
        notebook.add(activity_frame, text="Активность")
        
        # Сохраняем ссылки на фреймы
        self.general_frame = general_frame
        self.encryption_frame = encryption_frame
        self.activity_frame = activity_frame
        
        # Кнопка обновления
        ttk.Button(main_frame, text="Обновить статистику", command=self.load_stats).pack(pady=20)
    
    def load_stats(self):
        """Загрузка статистики"""
        try:
            # Общая статистика
            stats = self.db_app.get_database_stats()
            
            # Очищаем фрейм
            for widget in self.general_frame.winfo_children():
                widget.destroy()
            
            # Создаем виджеты статистики
            ttk.Label(self.general_frame, text="Общая статистика", font=("Arial", 14, "bold")).pack(pady=(0, 20))
            
            stats_frame = ttk.Frame(self.general_frame)
            stats_frame.pack(fill="x")
            
            # Пользователи
            user_frame = ttk.LabelFrame(stats_frame, text="Пользователи", padding="10")
            user_frame.pack(fill="x", pady=(0, 10))
            
            ttk.Label(user_frame, text=f"Всего пользователей: {stats.get('total_users', 0)}").pack(anchor="w")
            ttk.Label(user_frame, text=f"Активных пользователей: {stats.get('active_users', 0)}").pack(anchor="w")
            ttk.Label(user_frame, text=f"Неактивных пользователей: {stats.get('inactive_users', 0)}").pack(anchor="w")
            
            # Пациенты
            patient_frame = ttk.LabelFrame(stats_frame, text="Пациенты", padding="10")
            patient_frame.pack(fill="x", pady=(0, 10))
            
            ttk.Label(patient_frame, text=f"Всего пациентов: {stats.get('total_patients', 0)}").pack(anchor="w")
            ttk.Label(patient_frame, text=f"Активных пациентов: {stats.get('active_patients', 0)}").pack(anchor="w")
            ttk.Label(patient_frame, text=f"Неактивных пациентов: {stats.get('inactive_patients', 0)}").pack(anchor="w")
            
            # Обследования
            inspection_frame = ttk.LabelFrame(stats_frame, text="Обследования", padding="10")
            inspection_frame.pack(fill="x", pady=(0, 10))
            
            ttk.Label(inspection_frame, text=f"Всего обследований: {stats.get('total_inspections', 0)}").pack(anchor="w")
            ttk.Label(inspection_frame, text=f"Завершенных обследований: {stats.get('completed_inspections', 0)}").pack(anchor="w")
            ttk.Label(inspection_frame, text=f"В процессе: {stats.get('in_progress_inspections', 0)}").pack(anchor="w")
            ttk.Label(inspection_frame, text=f"Отмененных: {stats.get('cancelled_inspections', 0)}").pack(anchor="w")
            
            # Аудит
            audit_frame = ttk.LabelFrame(stats_frame, text="Аудит", padding="10")
            audit_frame.pack(fill="x", pady=(0, 10))
            
            ttk.Label(audit_frame, text=f"Записей аудита за сегодня: {stats.get('today_audit_entries', 0)}").pack(anchor="w")
            ttk.Label(audit_frame, text=f"Записей аудита за неделю: {stats.get('week_audit_entries', 0)}").pack(anchor="w")
            ttk.Label(audit_frame, text=f"Записей аудита за месяц: {stats.get('month_audit_entries', 0)}").pack(anchor="w")
            
            # Статистика шифрования
            encryption_stats = self.db_app.get_encryption_stats()
            
            # Очищаем фрейм шифрования
            for widget in self.encryption_frame.winfo_children():
                widget.destroy()
            
            ttk.Label(self.encryption_frame, text="Статистика шифрования", font=("Arial", 14, "bold")).pack(pady=(0, 20))
            
            enc_frame = ttk.LabelFrame(self.encryption_frame, text="Шифрование данных", padding="10")
            enc_frame.pack(fill="x")
            
            ttk.Label(enc_frame, text=f"Всего результатов: {encryption_stats.get('total_results', 0)}").pack(anchor="w")
            ttk.Label(enc_frame, text=f"Зашифровано: {encryption_stats.get('encrypted_results', 0)}").pack(anchor="w")
            ttk.Label(enc_frame, text=f"Не зашифровано: {encryption_stats.get('unencrypted_results', 0)}").pack(anchor="w")
            ttk.Label(enc_frame, text=f"Процент шифрования: {encryption_stats.get('encryption_percentage', 0):.1f}%").pack(anchor="w")
            
            # Активность
            # Очищаем фрейм активности
            for widget in self.activity_frame.winfo_children():
                widget.destroy()
            
            ttk.Label(self.activity_frame, text="Активность системы", font=("Arial", 14, "bold")).pack(pady=(0, 20))
            
            # Получаем последние записи аудита
            recent_audit = self.db_app.get_audit_log(limit=20)
            
            if recent_audit:
                activity_frame = ttk.LabelFrame(self.activity_frame, text="Последние действия", padding="10")
                activity_frame.pack(fill="both", expand=True)
                
                # Создаем Treeview для активности
                columns = ('Время', 'Пользователь', 'Действие', 'Таблица')
                activity_tree = ttk.Treeview(activity_frame, columns=columns, show='headings', height=10)
                
                for col in columns:
                    activity_tree.heading(col, text=col)
                    if col == 'Время':
                        activity_tree.column(col, width=150)
                    elif col == 'Пользователь':
                        activity_tree.column(col, width=150)
                    else:
                        activity_tree.column(col, width=100)
                
                # Заполняем данными
                for entry in recent_audit:
                    timestamp = self.db_app.format_date(entry['timestamp'])
                    activity_tree.insert('', 'end', values=(
                        timestamp,
                        entry.get('user_username', 'Неизвестно'),
                        entry['action'],
                        entry['table_name']
                    ))
                
                activity_tree.pack(fill="both", expand=True)
            else:
                ttk.Label(self.activity_frame, text="Нет данных об активности").pack()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить статистику: {e}") 