import os
import re
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from PIL import Image, ImageTk
import cv2
import threading
import time
import datetime



class DatasetViewerWindow:
    """Окно просмотра датасета с деревом файлов, просмотром и информацией"""

    def __init__(self, master, dataset_path, theme, commands, scale, scale_font):
        self.master = master
        self.dataset_path = dataset_path
        self.theme = theme
        self.commands = commands
        self.scale = scale
        self.scale_font = scale_font
        self.current_file = None
        self.video_cap = None
        self.video_playing = False
        self.video_thread = None
        self.extraction_thread = None
        self.extraction_progress = {'current': 0, 'total': 0, 'saved': 0}
        self.parent_collector = None  # Ссылка на родительский DatasetCollectorWindow
        self.current_frame_number = 0  # Текущий номер кадра
        self.total_frames = 0  # Общее количество кадров
        self.video_fps = 30.0  # FPS видео
        self.playback_speed = 1.0  # Скорость воспроизведения видео (множитель)
        self.seeking_video = False  # Флаг перемотки видео (чтобы не обновлять прогрессбар во время перемотки)
        self.was_playing_before_seek = False  # Состояние воспроизведения до начала перемотки

        # Создаем окно
        self.window = tk.Toplevel(master)
        self.window.title("Просмотр датасета")
        self.window.geometry(f"{self.scale(1400)}x{self.scale(800)}")
        self.window.configure(bg=self.theme.window_bg)

        # Обработчик закрытия окна
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)

        # Сохраняем ссылку на родительский коллектор для очистки
        # Ищем объект с атрибутом _dataset_viewer_window в цепочке master
        parent = master
        while parent:
            if hasattr(parent, '_dataset_viewer_window'):
                self.parent_collector = parent
                break
            if hasattr(parent, 'master'):
                parent = parent.master
            else:
                break

        self.create_widgets()
        self.load_tree()

    def create_widgets(self):
        """Создание виджетов окна"""
        # Главный контейнер
        main_frame = tk.Frame(self.window, bg=self.theme.window_bg)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=self.scale(10), pady=self.scale(10))

        # Левая панель - дерево файлов
        left_panel = tk.Frame(main_frame, bg=self.theme.window_bg, width=self.scale(300))
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, self.scale(10)))
        left_panel.pack_propagate(False)

        tree_label = tk.Label(left_panel, text="📁 Файлы датасета", font=('Arial', self.scale_font(14), 'bold'),
                              fg=self.theme.header, bg=self.theme.window_bg)
        tree_label.pack(pady=(0, self.scale(5)))

        # Дерево файлов
        tree_frame = tk.Frame(left_panel, bg=self.theme.window_bg)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar_tree = tk.Scrollbar(tree_frame)
        scrollbar_tree.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree = ttk.Treeview(tree_frame, yscrollcommand=scrollbar_tree.set, show='tree')
        scrollbar_tree.config(command=self.tree.yview)
        self.tree.pack(fill=tk.BOTH, expand=True)

        # Привязка событий дерева
        self.tree.bind('<<TreeviewOpen>>', self.on_tree_open)
        self.tree.bind('<<TreeviewSelect>>', self.on_tree_select)

        # Центральная панель - просмотр файлов
        center_panel = tk.Frame(main_frame, bg=self.theme.window_bg)
        center_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, self.scale(10)))

        view_label = tk.Label(center_panel, text="👁 Просмотр", font=('Arial', self.scale_font(14), 'bold'),
                              fg=self.theme.header, bg=self.theme.window_bg)
        view_label.pack(pady=(0, self.scale(5)))

        # Область просмотра
        self.view_frame = tk.Frame(center_panel, bg='black', width=self.scale(600), height=self.scale(600))
        self.view_frame.pack(fill=tk.BOTH, expand=True)
        self.view_frame.pack_propagate(False)

        self.view_label = tk.Label(self.view_frame, bg='black', text="Выберите файл для просмотра",
                                   fg='white', font=('Arial', self.scale_font(12)))
        self.view_label.pack(expand=True)

        # Правая панель - информация о файле
        right_panel = tk.Frame(main_frame, bg=self.theme.window_bg, width=self.scale(300))
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH)
        right_panel.pack_propagate(False)

        info_label = tk.Label(right_panel, text="ℹ️ Информация", font=('Arial', self.scale_font(14), 'bold'),
                              fg=self.theme.header, bg=self.theme.window_bg)
        info_label.pack(pady=(0, self.scale(5)))

        # Текстовая область с информацией
        info_text_frame = tk.Frame(right_panel, bg=self.theme.window_bg)
        info_text_frame.pack(fill=tk.BOTH, expand=True, pady=(0, self.scale(10)))

        self.info_text = tk.Text(info_text_frame, height=15, width=35, fg=self.theme.header_text,
                                 bg=self.theme.header, font=('Consolas', self.scale_font(10)), relief=tk.FLAT,
                                 wrap=tk.WORD)
        self.info_text.pack(fill=tk.BOTH, expand=True)
        self.info_text.configure(state=tk.DISABLED)

        # Кнопки действий
        buttons_frame = tk.Frame(right_panel, bg=self.theme.window_bg)
        buttons_frame.pack(fill=tk.X, pady=(0, self.scale(5)))

        self.delete_btn = tk.Button(buttons_frame, text="🗑 Удалить", command=self.delete_file,
                                    bg='#f44336', fg='white', font=('Arial', self.scale_font(12), 'bold'),
                                    width=self.scale(20), height=1, relief=tk.RAISED, bd=2, cursor='hand2')
        self.delete_btn.pack(fill=tk.X, pady=(0, self.scale(5)))

        self.rename_btn = tk.Button(buttons_frame, text="✏️ Переименовать", command=self.rename_file,
                                    bg='#FF9800', fg='white', font=('Arial', self.scale_font(12), 'bold'),
                                    width=self.scale(20), height=1, relief=tk.RAISED, bd=2, cursor='hand2')
        self.rename_btn.pack(fill=tk.X, pady=(0, self.scale(5)))

        self.annotation_btn = tk.Button(buttons_frame, text="📝 Аннотация", command=self.annotate_file,
                                        bg='#2196F3', fg='white', font=('Arial', self.scale_font(12), 'bold'),
                                        width=self.scale(20), height=1, relief=tk.RAISED, bd=2, cursor='hand2')
        self.annotation_btn.pack(fill=tk.X, pady=(0, self.scale(5)))

        # Кнопка визуализации (радужка/зрачок)
        self.visualize_btn = tk.Button(
            buttons_frame,
            text="👁‍🗨 Визуализация",
            command=self.visualize_file,
            bg=self.theme.info,
            fg='white',
            font=('Arial', self.scale_font(12), 'bold'),
            width=self.scale(20),
            height=1,
            relief=tk.RAISED,
            bd=2,
            cursor='hand2'
        )
        self.visualize_btn.pack(fill=tk.X, pady=(0, self.scale(5)))

        self.extract_btn = tk.Button(buttons_frame, text="🎬 Раскадровка", command=self.start_extraction,
                                     bg='#4CAF50', fg='white', font=('Arial', self.scale_font(12), 'bold'),
                                     width=self.scale(20), height=1, relief=tk.RAISED, bd=2, cursor='hand2')
        self.extract_btn.pack(fill=tk.X)
        self.extract_btn.pack_forget()  # Скрываем по умолчанию

        # Прогрессбар для раскадровки
        self.progress_frame = tk.Frame(right_panel, bg=self.theme.window_bg)
        self.progress_frame.pack(fill=tk.X, pady=(self.scale(10), 0))
        self.progress_frame.pack_forget()  # Скрываем по умолчанию

        self.progress_label = tk.Label(self.progress_frame, text="Раскадровка...", bg=self.theme.window_bg,
                                       fg=self.theme.header, font=('Arial', self.scale_font(10)))
        self.progress_label.pack()

        self.progress_bar = ttk.Progressbar(self.progress_frame, mode='determinate', length=self.scale(280))
        self.progress_bar.pack(fill=tk.X, pady=(self.scale(5), 0))

        # Кнопки управления видео (плеер)
        self.player_frame = tk.Frame(right_panel, bg=self.theme.window_bg)
        self.player_frame.pack(fill=tk.X, pady=(self.scale(10), 0))
        self.player_frame.pack_forget()  # Скрываем по умолчанию

        player_label = tk.Label(self.player_frame, text="▶️ Плеер", font=('Arial', self.scale_font(12), 'bold'),
                                fg=self.theme.header, bg=self.theme.window_bg)
        player_label.pack(pady=(0, self.scale(5)))

        # Кнопки управления
        player_buttons_frame = tk.Frame(self.player_frame, bg=self.theme.window_bg)
        player_buttons_frame.pack(fill=tk.X)

        # Первая строка: воспроизвести, пауза, стоп
        row1 = tk.Frame(player_buttons_frame, bg=self.theme.window_bg)
        row1.pack(fill=tk.X, pady=(0, self.scale(5)))

        self.play_btn = tk.Button(row1, text="▶️", command=self.play_video,
                                  bg='#4CAF50', fg='white', font=('Arial', self.scale_font(14), 'bold'),
                                  width=self.scale(8), height=1, relief=tk.RAISED, bd=2, cursor='hand2')
        self.play_btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, self.scale(3)))

        self.pause_btn = tk.Button(row1, text="⏸️", command=self.pause_video,
                                   bg='#FF9800', fg='white', font=('Arial', self.scale_font(14), 'bold'),
                                   width=self.scale(8), height=1, relief=tk.RAISED, bd=2, cursor='hand2')
        self.pause_btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, self.scale(3)))

        self.stop_btn_player = tk.Button(row1, text="⏹️", command=self.stop_video_player,
                                         bg='#f44336', fg='white', font=('Arial', self.scale_font(14), 'bold'),
                                         width=self.scale(8), height=1, relief=tk.RAISED, bd=2, cursor='hand2')
        self.stop_btn_player.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Вторая строка: покадровый переход назад и вперед
        row2 = tk.Frame(player_buttons_frame, bg=self.theme.window_bg)
        row2.pack(fill=tk.X)

        self.prev_frame_btn = tk.Button(row2, text="⏮️", command=self.prev_frame,
                                        bg='#2196F3', fg='white', font=('Arial', self.scale_font(14), 'bold'),
                                        width=self.scale(8), height=1, relief=tk.RAISED, bd=2, cursor='hand2')
        self.prev_frame_btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, self.scale(3)))

        self.next_frame_btn = tk.Button(row2, text="⏭️", command=self.next_frame,
                                        bg='#2196F3', fg='white', font=('Arial', self.scale_font(14), 'bold'),
                                        width=self.scale(8), height=1, relief=tk.RAISED, bd=2, cursor='hand2')
        self.next_frame_btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Прогрессбар воспроизведения видео
        progress_row = tk.Frame(player_buttons_frame, bg=self.theme.window_bg)
        progress_row.pack(fill=tk.X, pady=(self.scale(10), 0))

        self.video_progress_var = tk.DoubleVar(value=0.0)
        self.video_progress_scale = tk.Scale(
            progress_row,
            from_=0,
            to=100,
            resolution=0.1,
            orient=tk.HORIZONTAL,
            variable=self.video_progress_var,
            bg=self.theme.window_bg,
            fg=self.theme.header,
            font=('Arial', self.scale_font(9)),
            length=self.scale(280),
            command=self.on_progress_seek,
            showvalue=False
        )
        # Привязываем события мыши для отслеживания начала и окончания перетаскивания
        self.video_progress_scale.bind('<ButtonPress-1>', self.on_progress_seek_start)
        self.video_progress_scale.bind('<ButtonRelease-1>', self.on_progress_seek_end)
        self.video_progress_scale.pack(fill=tk.X, expand=True)

        # Метки времени (текущее / общее)
        time_frame = tk.Frame(progress_row, bg=self.theme.window_bg)
        time_frame.pack(fill=tk.X, pady=(self.scale(2), 0))

        self.current_time_label = tk.Label(
            time_frame,
            text="00:00",
            bg=self.theme.window_bg,
            fg=self.theme.header,
            font=('Arial', self.scale_font(9))
        )
        self.current_time_label.pack(side=tk.LEFT)

        self.total_time_label = tk.Label(
            time_frame,
            text="/ 00:00",
            bg=self.theme.window_bg,
            fg=self.theme.header,
            font=('Arial', self.scale_font(9))
        )
        self.total_time_label.pack(side=tk.RIGHT)

        # Третья строка: слайдер скорости воспроизведения
        row3 = tk.Frame(player_buttons_frame, bg=self.theme.window_bg)
        row3.pack(fill=tk.X, pady=(self.scale(10), 0))

        speed_label = tk.Label(row3, text="Скорость:", bg=self.theme.window_bg,
                              fg=self.theme.header, font=('Arial', self.scale_font(10)))
        speed_label.pack(side=tk.LEFT, padx=(0, self.scale(5)))

        self.speed_var = tk.DoubleVar(value=1.0)
        self.speed_scale = tk.Scale(row3, from_=0.1, to=10.0, resolution=0.1,
                                    orient=tk.HORIZONTAL, variable=self.speed_var,
                                    bg=self.theme.window_bg, fg=self.theme.header,
                                    font=('Arial', self.scale_font(9)),
                                    command=self.on_speed_change, length=self.scale(200))
        self.speed_scale.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.speed_label_value = tk.Label(row3, text="1.0x", bg=self.theme.window_bg,
                                          fg=self.theme.header, font=('Arial', self.scale_font(10), 'bold'),
                                          width=self.scale(5))
        self.speed_label_value.pack(side=tk.LEFT, padx=(self.scale(5), 0))

    def load_tree(self):
        """Загрузка дерева файлов"""
        self.tree.delete(*self.tree.get_children())

        if not os.path.exists(self.dataset_path):
            return

        # Добавляем корневой узел (раскрыт по умолчанию)
        root_node = self.tree.insert('', 'end', text=os.path.basename(self.dataset_path),
                                     open=True, values=(self.dataset_path,))

        # Загружаем содержимое корневой папки
        self.load_tree_node(root_node, self.dataset_path)

    def _sort_key(self, item, item_path):
        """
        Ключ сортировки для файлов и папок.
        Для файлов: извлекает числовой суффикс перед расширением и сортирует по нему как по числу.
        """
        is_dir = os.path.isdir(item_path)

        # Для папок используем простое имя
        if is_dir:
            return (0, item.lower())  # Папки идут первыми

        # Для файлов извлекаем числовой суффикс
        name, ext = os.path.splitext(item)

        # Пытаемся найти числовой суффикс в конце имени
        # Ищем паттерн: любое количество цифр в конце имени (перед расширением)
        match = re.search(r'(\d+)$', name)

        if match:
            # Найден числовой суффикс
            numeric_suffix = int(match.group(1))
            base_name = name[:match.start()]
            return (1, base_name.lower(), numeric_suffix)
        else:
            # Числового суффикса нет, сортируем как обычный текст
            return (1, name.lower(), 0)

    def load_tree_node(self, parent_node, path):
        """Загрузка содержимого узла дерева"""
        if not os.path.isdir(path):
            return

        try:
            items = os.listdir(path)
            
            # Определяем, нужно ли фильтровать файлы по типу
            folder_name = os.path.basename(path).lower()
            filter_images = (folder_name == 'images')
            filter_videos = (folder_name == 'videos')
            
            # Расширения для фильтрации
            image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.tif', '.webp', '.ico']
            video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', '.m4v', '.mpg', '.mpeg']
            
            # Фильтруем файлы, если это папка images или videos
            if filter_images or filter_videos:
                filtered_items = []
                for item in items:
                    item_path = os.path.join(path, item)
                    if os.path.isdir(item_path):
                        # Папки всегда показываем
                        filtered_items.append(item)
                    else:
                        # Фильтруем файлы по расширению
                        ext = os.path.splitext(item)[1].lower()
                        if filter_images and ext in image_extensions:
                            filtered_items.append(item)
                        elif filter_videos and ext in video_extensions:
                            filtered_items.append(item)
                items = filtered_items
            
            # Сортируем с учетом числовых суффиксов
            items = sorted(items, key=lambda x: self._sort_key(x, os.path.join(path, x)))

            for item in items:
                item_path = os.path.join(path, item)
                if os.path.isdir(item_path):
                    # Добавляем папку (свернута по умолчанию)
                    node = self.tree.insert(parent_node, 'end', text=item, open=False, values=(item_path,))
                    # Добавляем фиктивный дочерний элемент для отображения стрелки раскрытия
                    self.tree.insert(node, 'end', text='...')
                else:
                    # Добавляем файл
                    self.tree.insert(parent_node, 'end', text=item, values=(item_path,))
        except PermissionError:
            pass

    def on_tree_open(self, event):
        """Обработчик раскрытия узла дерева"""
        # Получаем раскрытый узел из события
        item = self.tree.focus()
        if not item:
            return

        # Удаляем фиктивный элемент
        children = self.tree.get_children(item)
        for child in children:
            if self.tree.item(child, 'text') == '...':
                self.tree.delete(child)

        # Проверяем, были ли уже загружены реальные дочерние элементы
        # Если есть дочерние элементы (кроме фиктивного), значит уже загружено
        remaining_children = self.tree.get_children(item)
        if remaining_children:
            # Уже загружено, не загружаем повторно
            return

        # Загружаем содержимое папки
        values = self.tree.item(item, 'values')
        if values:
            path = values[0]
            if os.path.isdir(path):
                self.load_tree_node(item, path)

    def on_tree_select(self, event):
        """Обработчик выбора элемента в дереве"""
        selection = self.tree.selection()
        if not selection:
            return

        item = selection[0]
        values = self.tree.item(item, 'values')
        if not values:
            return

        file_path = values[0]
        if os.path.isfile(file_path):
            self.current_file = file_path
            self.display_file(file_path)
            self.update_file_info(file_path)
        else:
            # Если выбрана папка, сбрасываем выбор файла
            self.current_file = None
            self.view_label.config(text="Выберите файл для просмотра", image='')
            self.info_text.configure(state=tk.NORMAL)
            self.info_text.delete('1.0', tk.END)
            self.info_text.configure(state=tk.DISABLED)
            # Скрываем кнопки действий
            self.extract_btn.pack_forget()
            self.annotation_btn.pack_forget()
            # Скрываем кнопки плеера
            self.player_frame.pack_forget()
            # Останавливаем видео
            self.stop_video_player()

    def display_file(self, file_path):
        """Отображение файла в центральной панели"""
        # Останавливаем видео, если оно воспроизводится
        self.stop_video()

        ext = os.path.splitext(file_path)[1].lower()

        if ext in ['.jpg', '.jpeg', '.png', '.bmp', '.gif']:
            self.display_image(file_path)
        elif ext in ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv']:
            self.display_video(file_path)
        else:
            self.view_label.config(text=f"Формат файла не поддерживается: {ext}", image='')

    def display_image(self, file_path):
        """Отображение изображения"""
        try:
            img = cv2.imread(file_path)
            if img is None:
                self.view_label.config(text="Ошибка загрузки изображения", image='')
                return

            # Масштабируем изображение под размер панели
            panel_w = self.view_frame.winfo_width()
            panel_h = self.view_frame.winfo_height()

            if panel_w <= 1 or panel_h <= 1:
                panel_w, panel_h = self.scale(600), self.scale(600)

            h, w = img.shape[:2]
            scale_w = panel_w / w
            scale_h = panel_h / h
            scale = min(scale_w, scale_h, 1.0)  # Не увеличиваем

            new_w = int(w * scale)
            new_h = int(h * scale)

            img_resized = cv2.resize(img, (new_w, new_h))
            img_rgb = cv2.cvtColor(img_resized, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img_rgb)
            img_tk = ImageTk.PhotoImage(img_pil)

            self.view_label.config(image=img_tk, text='')
            self.view_label.image = img_tk  # Сохраняем ссылку
        except Exception as e:
            self.view_label.config(text=f"Ошибка: {str(e)}", image='')

    def display_video(self, file_path):
        """Отображение видео"""
        try:
            if self.video_cap:
                self.video_cap.release()

            self.video_cap = cv2.VideoCapture(file_path)
            if not self.video_cap.isOpened():
                self.view_label.config(text="Ошибка открытия видео", image='')
                return

            # Получаем информацию о видео
            self.total_frames = int(self.video_cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.video_fps = self.video_cap.get(cv2.CAP_PROP_FPS)
            if self.video_fps <= 0:
                self.video_fps = 30.0

            # Устанавливаем на первый кадр
            self.current_frame_number = 0
            self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

            # Инициализируем прогрессбар
            self.video_progress_scale.config(to=self.total_frames if self.total_frames > 0 else 100)
            self.video_progress_var.set(0)
            self.update_time_labels()

            # Читаем первый кадр
            ret, frame = self.video_cap.read()
            if not ret:
                self.view_label.config(text="Видео не содержит кадров", image='')
                return

            # Отображаем кадр
            self.show_frame(frame)
        except Exception as e:
            self.view_label.config(text=f"Ошибка: {str(e)}", image='')

    def show_frame(self, frame):
        """Отображение кадра в панели просмотра"""
        try:
            # Если это видео, добавляем текст с номером кадра
            if self.video_cap and self.video_cap.isOpened():
                # Создаем копию кадра для добавления текста
                frame_with_text = frame.copy()
                
                # Определяем размер текста в зависимости от размера кадра
                h, w = frame.shape[:2]
                font_scale = max(1.0, min(w, h) / 500.0)  # Масштаб шрифта
                thickness = max(1, int(font_scale))
                
                # Формируем текст с номером кадра
                frame_text = f"{self.current_frame_number + 1} / {self.total_frames}"
                
                # Параметры текста
                font = cv2.FONT_HERSHEY_SIMPLEX
                text_color = (0, 255, 0)  # Зеленый цвет
                bg_color = (0, 0, 0)  # Черный фон для лучшей читаемости
                
                # Получаем размер текста для создания фона
                (text_width, text_height), baseline = cv2.getTextSize(
                    frame_text, font, font_scale, thickness
                )
                
                # Добавляем фон для текста (прямоугольник)
                padding = 5
                cv2.rectangle(
                    frame_with_text,
                    (10, 10),
                    (10 + text_width + padding * 2, 10 + text_height + baseline + padding * 2),
                    bg_color,
                    -1
                )
                
                # Добавляем текст на кадр
                cv2.putText(
                    frame_with_text,
                    frame_text,
                    (10 + padding, 10 + text_height + padding),
                    font,
                    font_scale,
                    text_color,
                    thickness,
                    cv2.LINE_AA
                )
                
                frame = frame_with_text
            
            # Масштабируем кадр
            panel_w = self.view_frame.winfo_width()
            panel_h = self.view_frame.winfo_height()

            if panel_w <= 1 or panel_h <= 1:
                panel_w, panel_h = self.scale(600), self.scale(600)

            h, w = frame.shape[:2]
            scale_w = panel_w / w
            scale_h = panel_h / h
            scale = min(scale_w, scale_h, 1.0)

            new_w = int(w * scale)
            new_h = int(h * scale)

            frame_resized = cv2.resize(frame, (new_w, new_h))
            frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
            frame_pil = Image.fromarray(frame_rgb)
            frame_tk = ImageTk.PhotoImage(frame_pil)

            self.view_label.config(image=frame_tk, text='')
            self.view_label.image = frame_tk  # Сохраняем ссылку
        except Exception as e:
            self.view_label.config(text=f"Ошибка отображения: {str(e)}", image='')

    def stop_video(self):
        """Остановка воспроизведения видео"""
        self.video_playing = False
        if self.video_thread and self.video_thread.is_alive():
            self.video_thread.join(timeout=1.0)
        if self.video_cap:
            self.video_cap.release()
            self.video_cap = None

    def play_video(self):
        """Воспроизведение видео"""
        if not self.video_cap or not self.video_cap.isOpened():
            return

        if self.video_playing:
            return  # Уже воспроизводится

        self.video_playing = True
        self.video_thread = threading.Thread(target=self._play_video_thread, daemon=True)
        self.video_thread.start()

    def _play_video_thread(self):
        """Поток воспроизведения видео"""
        try:
            while self.video_playing and self.video_cap and self.video_cap.isOpened():
                ret, frame = self.video_cap.read()
                if not ret:
                    # Достигнут конец видео
                    self.window.after(0, lambda: self.stop_video_player())
                    break

                # Обновляем номер текущего кадра
                self.current_frame_number = int(self.video_cap.get(cv2.CAP_PROP_POS_FRAMES))

                # Обновляем прогрессбар (если не идет перемотка)
                if not self.seeking_video:
                    self.window.after(0, lambda: self.update_progress_bar())

                # Отображаем кадр
                self.window.after(0, lambda f=frame: self.show_frame(f))

                # Задержка между кадрами с учетом скорости воспроизведения
                base_delay = int(1000 / self.video_fps) if self.video_fps > 0 else 33
                delay = base_delay / self.playback_speed
                time.sleep(delay / 1000.0)
        except Exception as e:
            self.window.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка воспроизведения видео:\n{str(e)}"))

    def pause_video(self):
        """Пауза воспроизведения видео"""
        self.video_playing = False

    def stop_video_player(self):
        """Остановка воспроизведения и возврат к началу"""
        self.video_playing = False
        if self.video_cap and self.video_cap.isOpened():
            self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.current_frame_number = 0
            self.update_progress_bar()
            ret, frame = self.video_cap.read()
            if ret:
                self.show_frame(frame)

    def prev_frame(self):
        """Переход к предыдущему кадру"""
        if not self.video_cap or not self.video_cap.isOpened():
            return

        self.video_playing = False  # Останавливаем воспроизведение

        if self.current_frame_number > 0:
            self.current_frame_number -= 1
        else:
            self.current_frame_number = 0

        self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame_number)
        self.update_progress_bar()
        ret, frame = self.video_cap.read()
        if ret:
            self.show_frame(frame)

    def next_frame(self):
        """Переход к следующему кадру"""
        if not self.video_cap or not self.video_cap.isOpened():
            return

        self.video_playing = False  # Останавливаем воспроизведение

        if self.current_frame_number < self.total_frames - 1:
            self.current_frame_number += 1
        else:
            self.current_frame_number = self.total_frames - 1

        self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame_number)
        self.update_progress_bar()
        ret, frame = self.video_cap.read()
        if ret:
            self.show_frame(frame)

    def on_speed_change(self, value):
        """Обработчик изменения скорости воспроизведения"""
        self.playback_speed = float(value)
        self.speed_label_value.config(text=f"{self.playback_speed:.1f}x")

    def update_progress_bar(self):
        """Обновление прогрессбара и меток времени"""
        if not self.video_cap or not self.video_cap.isOpened() or self.total_frames == 0:
            return

        if not self.seeking_video:
            self.video_progress_var.set(self.current_frame_number)
        self.update_time_labels()

    def update_time_labels(self):
        """Обновление меток времени (текущее / общее)"""
        if not self.video_cap or not self.video_cap.isOpened() or self.total_frames == 0:
            self.current_time_label.config(text="00:00")
            self.total_time_label.config(text="/ 00:00")
            return

        # Текущее время
        current_time_sec = self.current_frame_number / self.video_fps if self.video_fps > 0 else 0
        current_min = int(current_time_sec // 60)
        current_sec = int(current_time_sec % 60)
        self.current_time_label.config(text=f"{current_min:02d}:{current_sec:02d}")

        # Общее время
        total_time_sec = self.total_frames / self.video_fps if self.video_fps > 0 else 0
        total_min = int(total_time_sec // 60)
        total_sec = int(total_time_sec % 60)
        self.total_time_label.config(text=f"/ {total_min:02d}:{total_sec:02d}")

    def on_progress_seek_start(self, event):
        """Обработчик начала перетаскивания ползунка прогрессбара"""
        if not self.video_cap or not self.video_cap.isOpened():
            return
        
        # Сохраняем состояние воспроизведения перед началом перемотки
        self.was_playing_before_seek = self.video_playing
        # Останавливаем воспроизведение при начале перетаскивания
        self.video_playing = False
        # Устанавливаем флаг перемотки
        self.seeking_video = True

    def on_progress_seek_end(self, event):
        """Обработчик отпускания ползунка прогрессбара"""
        if not self.video_cap or not self.video_cap.isOpened():
            return
        
        # Сбрасываем флаг перемотки
        self.seeking_video = False
        
        # Если видео воспроизводилось до начала перемотки, возобновляем воспроизведение
        if self.was_playing_before_seek:
            self.was_playing_before_seek = False
            self.play_video()

    def on_progress_seek(self, value):
        """Обработчик перемотки видео через прогрессбар (вызывается при изменении значения)"""
        if not self.video_cap or not self.video_cap.isOpened() or self.total_frames == 0:
            return

        try:
            # Получаем новый номер кадра из значения слайдера
            new_frame = int(float(value))
            new_frame = max(0, min(new_frame, self.total_frames - 1))

            # Устанавливаем позицию в видео
            self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
            self.current_frame_number = new_frame

            # Читаем и отображаем кадр
            ret, frame = self.video_cap.read()
            if ret:
                self.show_frame(frame)

            # Обновляем метки времени
            self.update_time_labels()
        except Exception as e:
            print(f"Ошибка перемотки видео: {str(e)}")

    def update_file_info(self, file_path):
        """Обновление информации о файле"""
        if not os.path.exists(file_path):
            return

        try:
            stat = os.stat(file_path)
            size = stat.st_size
            size_mb = size / (1024 * 1024)
            created_time = datetime.datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')

            info_lines = [
                f"Имя: {os.path.basename(file_path)}",
                f"Путь: {file_path}",
                f"Размер: {size_mb:.2f} МБ ({size:,} байт)",
                f"Дата создания: {created_time}",
            ]

            ext = os.path.splitext(file_path)[1].lower()
            if ext in ['.jpg', '.jpeg', '.png', '.bmp', '.gif']:
                # Информация об изображении
                img = cv2.imread(file_path)
                if img is not None:
                    h, w = img.shape[:2]
                    info_lines.append(f"Разрешение: {w}x{h}")
            elif ext in ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv']:
                # Информация о видео
                if self.video_cap and self.video_cap.isOpened():
                    width = int(self.video_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(self.video_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    fps = self.video_cap.get(cv2.CAP_PROP_FPS)
                    frame_count = int(self.video_cap.get(cv2.CAP_PROP_FRAME_COUNT))
                    duration = frame_count / fps if fps > 0 else 0
                    info_lines.extend([
                        f"Разрешение: {width}x{height}",
                        f"FPS: {fps:.2f}",
                        f"Кадров: {frame_count}",
                        f"Длительность: {duration:.2f} сек"
                    ])

            self.info_text.configure(state=tk.NORMAL)
            self.info_text.delete('1.0', tk.END)
            self.info_text.insert('1.0', '\n'.join(info_lines))
            self.info_text.configure(state=tk.DISABLED)

            # Показываем/скрываем кнопки в зависимости от типа файла
            if ext in ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv']:
                self.annotation_btn.pack_forget()
                self.extract_btn.pack(fill=tk.X, pady=(0, self.scale(5)))
                # Показываем кнопки плеера
                self.player_frame.pack(fill=tk.X, pady=(self.scale(10), 0))
            else:
                self.extract_btn.pack_forget()
                self.annotation_btn.pack(fill=tk.X, pady=(0, self.scale(5)))
                # Скрываем кнопки плеера
                self.player_frame.pack_forget()
                # Останавливаем видео, если оно воспроизводится
                self.stop_video_player()
        except Exception as e:
            self.info_text.configure(state=tk.NORMAL)
            self.info_text.delete('1.0', tk.END)
            self.info_text.insert('1.0', f"Ошибка получения информации: {str(e)}")
            self.info_text.configure(state=tk.DISABLED)

    def delete_file(self):
        """Удаление файла"""
        if not self.current_file:
            messagebox.showwarning("Предупреждение", "Файл не выбран")
            return

        if not messagebox.askyesno("Подтверждение", f"Удалить файл?\n{os.path.basename(self.current_file)}"):
            return

        try:
            os.remove(self.current_file)
            messagebox.showinfo("Успех", "Файл удален")
            # Сбрасываем выбор
            self.current_file = None
            self.view_label.config(text="Выберите файл для просмотра", image='')
            self.info_text.configure(state=tk.NORMAL)
            self.info_text.delete('1.0', tk.END)
            self.info_text.configure(state=tk.DISABLED)
            # Скрываем кнопки действий
            self.extract_btn.pack_forget()
            self.annotation_btn.pack_forget()
            # Скрываем кнопки плеера
            self.player_frame.pack_forget()
            # Останавливаем видео
            self.stop_video_player()
            # Обновляем дерево
            self.load_tree()
            # Обновляем информацию о датасете
            if self.commands.get('__refresh_dataset_status'):
                self.commands['__refresh_dataset_status']()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось удалить файл:\n{str(e)}")

    def rename_file(self):
        """Переименование файла"""
        if not self.current_file:
            messagebox.showwarning("Предупреждение", "Файл не выбран")
            return

        old_name = os.path.basename(self.current_file)
        new_name = simpledialog.askstring("Переименование", "Введите новое имя:", initialvalue=old_name)

        if not new_name or new_name == old_name:
            return

        try:
            dir_path = os.path.dirname(self.current_file)
            new_path = os.path.join(dir_path, new_name)

            if os.path.exists(new_path):
                messagebox.showerror("Ошибка", "Файл с таким именем уже существует")
                return

            os.rename(self.current_file, new_path)
            self.current_file = new_path
            messagebox.showinfo("Успех", "Файл переименован")
            # Обновляем дерево
            self.load_tree()
            # Обновляем информацию о файле
            self.update_file_info(new_path)
            # Обновляем информацию о датасете
            if self.commands.get('__refresh_dataset_status'):
                self.commands['__refresh_dataset_status']()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось переименовать файл:\n{str(e)}")

    def annotate_file(self):
        """Аннотация файла (заглушка)"""
        messagebox.showinfo("Информация", "Функция аннотации будет реализована позже")

    def visualize_file(self):
        """
        Визуализация результатов работы нейросети:
        отображение найденной радужки и зрачка на изображении или кадре видео.

        Логика вызова модели/обработчика будет реализована позже.
        Сейчас метод является заглушкой.
        """
        if not self.current_file:
            messagebox.showwarning("Предупреждение", "Файл не выбран")
            return

        # Здесь в будущем будет вызов нейросети/обработчика,
        # который вернёт контуры радужки и зрачка для текущего изображения/кадра.
        # Например:
        #   result = self.commands['__visualize_eye'](self.current_file, current_frame=self.current_frame_number)
        #   self.show_frame_with_overlays(result)

        messagebox.showinfo(
            "Визуализация",
            "Отображение радужки и зрачка будет реализовано позже.\n"
            "Сейчас доступна только структура окна и обработчик кнопки."
        )

    def start_extraction(self):
        """Запуск раскадровки видео в отдельном потоке"""
        if not self.current_file:
            messagebox.showwarning("Предупреждение", "Файл не выбран")
            return

        ext = os.path.splitext(self.current_file)[1].lower()
        if ext not in ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv']:
            messagebox.showwarning("Предупреждение", "Выбранный файл не является видео")
            return

        # Проверяем, не идет ли уже раскадровка
        if self.extraction_thread and self.extraction_thread.is_alive():
            messagebox.showwarning("Предупреждение", "Раскадровка уже выполняется")
            return

        # Показываем прогрессбар
        self.progress_frame.pack(fill=tk.X, pady=(self.scale(10), 0))
        self.progress_bar['value'] = 0
        self.extract_btn.config(state=tk.DISABLED)

        # Запускаем раскадровку в отдельном потоке
        self.extraction_thread = threading.Thread(target=self.extract_video_frames_thread, daemon=True)
        self.extraction_thread.start()

    def extract_video_frames_thread(self):
        """Раскадровка видео в отдельном потоке"""
        try:
            video_file = self.current_file
            dataset_path = self.dataset_path

            # Открываем видео
            cap = cv2.VideoCapture(video_file)
            if not cap.isOpened():
                self.window.after(0, lambda: messagebox.showerror("Ошибка", f"Не удалось открыть видеофайл: {video_file}"))
                return

            # Получаем информацию о видео
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            if total_frames == 0:
                cap.release()
                self.window.after(0, lambda: messagebox.showerror("Ошибка", "Видеофайл не содержит кадров"))
                return

            # Определяем, является ли видео стерео
            is_stereo = width >= height * 1.5

            # Определяем путь к папке images датасета
            images_folder = os.path.join(dataset_path, 'images')
            os.makedirs(images_folder, exist_ok=True)

            # Инициализируем прогресс
            self.extraction_progress = {'current': 0, 'total': total_frames, 'saved': 0}

            # Обрабатываем кадры
            frame_count = 0
            saved_count = 0

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if is_stereo:
                    # Разделяем стерео-кадр
                    h, w = frame.shape[:2]
                    mid = w // 2

                    right_frame = frame[:, :mid]
                    left_frame = frame[:, mid:]

                    # Сохраняем правый кадр
                    right_filename = self.commands['__generate_dataset_filename']('right', 'png')
                    right_path = os.path.join(images_folder, right_filename)
                    if cv2.imwrite(right_path, right_frame, [cv2.IMWRITE_PNG_COMPRESSION, 0]):
                        saved_count += 1

                    # Сохраняем левый кадр
                    left_filename = self.commands['__generate_dataset_filename']('left', 'png')
                    left_path = os.path.join(images_folder, left_filename)
                    if cv2.imwrite(left_path, left_frame, [cv2.IMWRITE_PNG_COMPRESSION, 0]):
                        saved_count += 1
                else:
                    # Сохраняем полный кадр
                    filename = self.commands['__generate_dataset_filename']('right', 'png')
                    frame_path = os.path.join(images_folder, filename)
                    if cv2.imwrite(frame_path, frame, [cv2.IMWRITE_PNG_COMPRESSION, 0]):
                        saved_count += 1

                frame_count += 1
                self.extraction_progress['current'] = frame_count
                self.extraction_progress['saved'] = saved_count

                # Обновляем прогрессбар
                progress = (frame_count / total_frames) * 100
                self.window.after(0, lambda p=progress, fc=frame_count, sc=saved_count: self.update_progress(p, fc, sc))

            cap.release()

            # Обновляем информацию о датасете
            if self.commands.get('__refresh_dataset_status'):
                self.commands['__refresh_dataset_status']()

            # Обновляем дерево файлов
            self.window.after(0, self.load_tree)

            # Показываем результат
            self.window.after(0, lambda: self.extraction_complete(frame_count, saved_count))

        except Exception as e:
            self.window.after(0, lambda: messagebox.showerror("Ошибка", f"Произошла ошибка при раскадровке видео:\n{str(e)}"))
            self.window.after(0, self.extraction_complete)

    def update_progress(self, progress, frame_count, saved_count):
        """Обновление прогрессбара"""
        self.progress_bar['value'] = progress
        self.progress_label.config(text=f"Обработано: {frame_count} кадров, сохранено: {saved_count} изображений")
        self.window.update_idletasks()

    def extraction_complete(self, frame_count=None, saved_count=None):
        """Завершение раскадровки"""
        self.progress_frame.pack_forget()
        self.extract_btn.config(state=tk.NORMAL)

        if frame_count is not None and saved_count is not None:
            messagebox.showinfo("Готово", f"Раскадровка завершена!\n\nОбработано кадров: {frame_count}\nСохранено изображений: {saved_count}")

    def on_close(self):
        """Обработчик закрытия окна"""
        self.stop_video()
        self.stop_video_player()
        if self.extraction_thread and self.extraction_thread.is_alive():
            if not messagebox.askyesno("Подтверждение", "Раскадровка еще выполняется. Закрыть окно?"):
                return
        # Освобождаем ресурсы
        if self.video_cap:
            self.video_cap.release()
            self.video_cap = None

        # Очищаем ссылку на окно в родительском классе
        if self.parent_collector and hasattr(self.parent_collector, '_dataset_viewer_window'):
            if self.parent_collector._dataset_viewer_window == self:
                self.parent_collector._dataset_viewer_window = None

        self.window.destroy()
