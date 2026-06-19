import os
import sys
import tkinter as tk
import tkinter.ttk as ttk
from tkinter import messagebox, filedialog
import psutil
import subprocess
import tempfile
from typing import Final
from tools.folder_analyzer import FolderAnalyzer

# Добавляем путь для импорта CryptoManager
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from api.crypto_manager import CryptoManager

# Попытка импорта PIL для работы с изображениями
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("PIL не установлен. Установите: pip install Pillow для просмотра изображений")

class ImageViewer:
    """Окно для просмотра изображений"""
    
    def __init__(self, parent, image_path, title="Просмотр изображения"):
        self.parent = parent
        self.image_path = image_path
        self.title = title
        
        # Создаем новое окно
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("800x600")
        self.window.configure(bg="#2C3E50")
        
        # Центрируем окно
        self.center_window()
        
        # Переменные для масштабирования
        self.scale_factor = 1.0
        self.original_image = None
        self.photo_image = None
        
        # Создаем интерфейс
        self.create_widgets()
        
        # Загружаем изображение
        self.load_image()
        
        # Привязываем события
        self.bind_events()
    
    def center_window(self):
        """Центрирует окно на экране"""
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Создает элементы интерфейса"""
        # Главный фрейм
        main_frame = tk.Frame(self.window, bg="#2C3E50")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Панель инструментов
        toolbar = tk.Frame(main_frame, bg="#34495E", height=50)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        toolbar.pack_propagate(False)
        
        # Кнопки управления
        zoom_in_btn = tk.Button(
            toolbar, 
            text="🔍+", 
            command=self.zoom_in,
            font=('Arial', 12, 'bold'),
            bg="#3498DB",
            fg="white",
            width=5
        )
        zoom_in_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        zoom_out_btn = tk.Button(
            toolbar, 
            text="🔍-", 
            command=self.zoom_out,
            font=('Arial', 12, 'bold'),
            bg="#3498DB",
            fg="white",
            width=5
        )
        zoom_out_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        reset_btn = tk.Button(
            toolbar, 
            text="🔄 Сброс", 
            command=self.reset_zoom,
            font=('Arial', 10, 'bold'),
            bg="#E74C3C",
            fg="white"
        )
        reset_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        # Ползунок масштабирования
        scale_frame = tk.Frame(toolbar, bg="#34495E")
        scale_frame.pack(side=tk.LEFT, padx=10, pady=5)
        
        scale_label = tk.Label(
            scale_frame,
            text="Масштаб:",
            font=('Arial', 10),
            fg="white",
            bg="#34495E"
        )
        scale_label.pack(side=tk.LEFT)
        
        self.scale_slider = tk.Scale(
            scale_frame,
            from_=10,
            to=500,
            orient=tk.HORIZONTAL,
            length=150,
            command=self.on_scale_change,
            bg="#34495E",
            fg="white",
            highlightthickness=0,
            troughcolor="#2C3E50",
            activebackground="#3498DB"
        )
        self.scale_slider.set(100)  # Начальное значение 100%
        self.scale_slider.pack(side=tk.LEFT, padx=5)
        
        # Информация о файле
        file_info = tk.Label(
            toolbar,
            text=f"Файл: {os.path.basename(self.image_path)}",
            font=('Arial', 10),
            fg="white",
            bg="#34495E"
        )
        file_info.pack(side=tk.RIGHT, padx=10, pady=5)
        
        # Масштаб
        scale_label = tk.Label(
            toolbar,
            text="Масштаб: 100%",
            font=('Arial', 10),
            fg="white",
            bg="#34495E"
        )
        scale_label.pack(side=tk.RIGHT, padx=10, pady=5)
        self.scale_label = scale_label
        
        # Канвас для изображения
        canvas_frame = tk.Frame(main_frame, bg="#34495E")
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # Создаем канвас с прокруткой
        self.canvas = tk.Canvas(
            canvas_frame,
            bg="#34495E",
            highlightthickness=0
        )
        
        # Полосы прокрутки
        v_scrollbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = tk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Размещаем элементы
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Фрейм для изображения внутри канваса
        self.image_frame = tk.Frame(self.canvas, bg="#34495E")
        self.image_window = self.canvas.create_window((0, 0), window=self.image_frame, anchor=tk.NW, tags="image_frame")
        
        # Метка для изображения
        self.image_label = tk.Label(self.image_frame, bg="#34495E")
        self.image_label.pack()
    
    def load_image(self):
        """Загружает изображение"""
        try:
            if not PIL_AVAILABLE:
                self.show_error("PIL не установлен. Установите: pip install Pillow")
                return
            
            # Загружаем изображение
            self.original_image = Image.open(self.image_path)
            
            # Показываем изображение
            self.display_image()
            
        except Exception as e:
            self.show_error(f"Ошибка загрузки изображения: {str(e)}")
    
    def display_image(self):
        """Отображает изображение с текущим масштабом"""
        try:
            if self.original_image is None:
                return
            
            # Получаем размеры окна
            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()
            
            if canvas_width <= 1 or canvas_height <= 1:
                # Окно еще не отрисовано, планируем повторный вызов
                self.window.after(100, self.display_image)
                return
            
            # Вычисляем размеры изображения с учетом масштаба
            img_width, img_height = self.original_image.size
            scaled_width = int(img_width * self.scale_factor)
            scaled_height = int(img_height * self.scale_factor)
            
            # Масштабируем изображение
            scaled_image = self.original_image.resize((scaled_width, scaled_height), Image.Resampling.LANCZOS)
            
            # Конвертируем в PhotoImage
            self.photo_image = ImageTk.PhotoImage(scaled_image)
            
            # Обновляем метку
            self.image_label.configure(image=self.photo_image)
            
            # Обновляем размеры фрейма
            self.image_frame.configure(width=scaled_width, height=scaled_height)
            
            # Центрируем изображение в канвасе
            self.center_image_in_canvas()
            
            # Обновляем прокрутку
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            
            # Обновляем информацию о масштабе
            scale_percent = int(self.scale_factor * 100)
            self.scale_label.configure(text=f"Масштаб: {scale_percent}%")
            
            # Обновляем ползунок масштаба
            if hasattr(self, 'scale_slider'):
                self.scale_slider.set(scale_percent)
            
        except Exception as e:
            self.show_error(f"Ошибка отображения изображения: {str(e)}")
    
    def center_image_in_canvas(self):
        """Центрирует изображение в канвасе"""
        try:
            # Получаем размеры канваса
            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()
            
            # Получаем размеры изображения
            img_width = self.image_frame.winfo_reqwidth()
            img_height = self.image_frame.winfo_reqheight()
            
            # Вычисляем позицию для центрирования
            x = max(0, (canvas_width - img_width) // 2)
            y = max(0, (canvas_height - img_height) // 2)
            
            # Перемещаем изображение в центр
            self.canvas.coords(self.image_window, x, y)
            
        except Exception as e:
            print(f"Ошибка центрирования изображения: {e}")
    
    def zoom_in(self):
        """Увеличивает масштаб"""
        self.scale_factor *= 1.2
        self.display_image()
    
    def zoom_out(self):
        """Уменьшает масштаб"""
        self.scale_factor /= 1.2
        self.display_image()
    
    def reset_zoom(self):
        """Сбрасывает масштаб"""
        self.scale_factor = 1.0
        self.display_image()
    
    def on_scale_change(self, value):
        """Обработчик изменения ползунка масштаба"""
        try:
            # Преобразуем значение ползунка в коэффициент масштабирования
            scale_percent = int(float(value))
            self.scale_factor = scale_percent / 100.0
            
            # Обновляем изображение
            self.display_image()
        except Exception as e:
            print(f"Ошибка изменения масштаба: {e}")
    
    def bind_events(self):
        """Привязывает события"""
        # Закрытие окна
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Изменение размера окна
        self.window.bind('<Configure>', self.on_resize)
        
        # Клавиши управления
        self.window.bind('<plus>', lambda e: self.zoom_in())
        self.window.bind('<minus>', lambda e: self.zoom_out())
        self.window.bind('<r>', lambda e: self.reset_zoom())
        self.window.bind('<Escape>', lambda e: self.on_closing())
    
    def on_resize(self, event):
        """Обработчик изменения размера окна"""
        if event.widget == self.window:
            self.window.after(100, self.display_image)
    
    def on_closing(self):
        """Обработчик закрытия окна"""
        self.window.destroy()
    
    def show_error(self, message):
        """Показывает сообщение об ошибке"""
        messagebox.showerror("Ошибка", message)

class VideoViewer:
    """Окно для просмотра видео"""
    
    def __init__(self, parent, video_path, title="Просмотр видео"):
        self.parent = parent
        self.video_path = video_path
        self.title = title
        
        # Создаем новое окно
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("900x700")
        self.window.configure(bg="#2C3E50")
        
        # Центрируем окно
        self.center_window()
        
        # Переменные для воспроизведения
        self.is_playing = False
        self.current_frame = 0
        self.total_frames = 0
        self.fps = 30
        self.speed = 1.0
        
        # Попытка импорта OpenCV для работы с видео
        try:
            import cv2
            self.cv2 = cv2
            self.cap = None
            self.cv2_available = True
        except ImportError:
            self.cv2_available = False
            print("OpenCV не установлен. Установите: pip install opencv-python")
        
        # Создаем интерфейс
        self.create_widgets()
        
        # Загружаем видео
        self.load_video()
        
        # Привязываем события
        self.bind_events()
    
    def center_window(self):
        """Центрирует окно на экране"""
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Создает элементы интерфейса"""
        # Главный фрейм
        main_frame = tk.Frame(self.window, bg="#2C3E50")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Панель инструментов
        toolbar = tk.Frame(main_frame, bg="#34495E", height=80)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        toolbar.pack_propagate(False)
        
        # Кнопки управления
        self.play_btn = tk.Button(
            toolbar, 
            text="▶️", 
            command=self.toggle_play,
            font=('Arial', 16, 'bold'),
            bg="#27AE60",
            fg="white",
            width=3
        )
        self.play_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        self.stop_btn = tk.Button(
            toolbar, 
            text="⏹️", 
            command=self.stop_video,
            font=('Arial', 16, 'bold'),
            bg="#E74C3C",
            fg="white",
            width=3
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        # Ползунок прогресса
        progress_frame = tk.Frame(toolbar, bg="#34495E")
        progress_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=5)
        
        self.progress_slider = tk.Scale(
            progress_frame,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            command=self.on_progress_change,
            bg="#34495E",
            fg="white",
            highlightthickness=0,
            troughcolor="#2C3E50",
            activebackground="#3498DB"
        )
        self.progress_slider.pack(fill=tk.X, expand=True)
        
        # Скорость воспроизведения
        speed_frame = tk.Frame(toolbar, bg="#34495E")
        speed_frame.pack(side=tk.RIGHT, padx=10, pady=5)
        
        speed_label = tk.Label(
            speed_frame,
            text="Скорость:",
            font=('Arial', 10),
            fg="white",
            bg="#34495E"
        )
        speed_label.pack(side=tk.LEFT)
        
        self.speed_var = tk.StringVar(value="1.0x")
        speed_menu = tk.OptionMenu(
            speed_frame,
            self.speed_var,
            "0.25x", "0.5x", "1.0x", "1.5x", "2.0x",
            command=self.on_speed_change
        )
        speed_menu.configure(bg="#3498DB", fg="white", font=('Arial', 10))
        speed_menu.pack(side=tk.LEFT, padx=5)
        
        # Информация о времени
        self.time_label = tk.Label(
            toolbar,
            text="00:00 / 00:00",
            font=('Arial', 10),
            fg="white",
            bg="#34495E"
        )
        self.time_label.pack(side=tk.RIGHT, padx=10, pady=5)
        
        # Канвас для видео
        canvas_frame = tk.Frame(main_frame, bg="#34495E")
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(
            canvas_frame,
            bg="#34495E",
            highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
    
    def load_video(self):
        """Загружает видео"""
        try:
            if not self.cv2_available:
                self.show_error("OpenCV не установлен. Установите: pip install opencv-python")
                return
            
            # Открываем видео
            self.cap = self.cv2.VideoCapture(self.video_path)
            
            if not self.cap.isOpened():
                self.show_error("Не удалось открыть видеофайл")
                return
            
            # Получаем информацию о видео
            self.total_frames = int(self.cap.get(self.cv2.CAP_PROP_FRAME_COUNT))
            self.fps = self.cap.get(self.cv2.CAP_PROP_FPS)
            
            # Устанавливаем максимальное значение ползунка
            self.progress_slider.configure(to=self.total_frames)
            
            # Показываем первый кадр
            self.show_frame(0)
            
        except Exception as e:
            self.show_error(f"Ошибка загрузки видео: {str(e)}")
    
    def show_frame(self, frame_number):
        """Показывает кадр видео"""
        try:
            if self.cap is None:
                return
            
            # Устанавливаем позицию
            self.cap.set(self.cv2.CAP_PROP_POS_FRAMES, frame_number)
            
            # Читаем кадр
            ret, frame = self.cap.read()
            
            if ret:
                # Конвертируем BGR в RGB
                frame_rgb = self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2RGB)
                
                # Получаем размеры канваса
                canvas_width = self.canvas.winfo_width()
                canvas_height = self.canvas.winfo_height()
                
                if canvas_width > 1 and canvas_height > 1:
                    # Масштабируем кадр под размер канваса
                    frame_height, frame_width = frame_rgb.shape[:2]
                    
                    # Вычисляем масштаб
                    scale_x = canvas_width / frame_width
                    scale_y = canvas_height / frame_height
                    scale = min(scale_x, scale_y)
                    
                    new_width = int(frame_width * scale)
                    new_height = int(frame_height * scale)
                    
                    # Изменяем размер кадра
                    frame_resized = self.cv2.resize(frame_rgb, (new_width, new_height))
                    
                    # Конвертируем в PhotoImage
                    self.photo_image = ImageTk.PhotoImage(Image.fromarray(frame_resized))
                    
                    # Очищаем канвас и показываем кадр
                    self.canvas.delete("all")
                    self.canvas.create_image(
                        canvas_width // 2, canvas_height // 2,
                        image=self.photo_image, anchor=tk.CENTER
                    )
                
                # Обновляем информацию о времени
                self.update_time_info(frame_number)
                
        except Exception as e:
            print(f"Ошибка показа кадра: {e}")
    
    def update_time_info(self, frame_number):
        """Обновляет информацию о времени"""
        try:
            current_time = frame_number / self.fps
            total_time = self.total_frames / self.fps
            
            current_min = int(current_time // 60)
            current_sec = int(current_time % 60)
            total_min = int(total_time // 60)
            total_sec = int(total_time % 60)
            
            time_text = f"{current_min:02d}:{current_sec:02d} / {total_min:02d}:{total_sec:02d}"
            self.time_label.configure(text=time_text)
            
        except Exception as e:
            print(f"Ошибка обновления времени: {e}")
    
    def toggle_play(self):
        """Переключает воспроизведение"""
        if self.is_playing:
            self.pause_video()
        else:
            self.play_video()
    
    def play_video(self):
        """Начинает воспроизведение"""
        self.is_playing = True
        self.play_btn.configure(text="⏸️")
        self.play_next_frame()
    
    def pause_video(self):
        """Приостанавливает воспроизведение"""
        self.is_playing = False
        self.play_btn.configure(text="▶️")
    
    def stop_video(self):
        """Останавливает воспроизведение"""
        self.is_playing = False
        self.play_btn.configure(text="▶️")
        self.current_frame = 0
        self.show_frame(0)
        self.progress_slider.set(0)
    
    def play_next_frame(self):
        """Воспроизводит следующий кадр"""
        if not self.is_playing:
            return
        
        if self.current_frame < self.total_frames - 1:
            self.current_frame += 1
            self.show_frame(self.current_frame)
            self.progress_slider.set(self.current_frame)
            
            # Планируем следующий кадр
            delay = int(1000 / (self.fps * self.speed))  # миллисекунды
            self.window.after(delay, self.play_next_frame)
        else:
            self.pause_video()
    
    def on_progress_change(self, value):
        """Обработчик изменения ползунка прогресса"""
        try:
            frame_number = int(float(value))
            self.current_frame = frame_number
            self.show_frame(frame_number)
        except Exception as e:
            print(f"Ошибка изменения прогресса: {e}")
    
    def on_speed_change(self, value):
        """Обработчик изменения скорости"""
        try:
            self.speed = float(value.replace('x', ''))
        except Exception as e:
            print(f"Ошибка изменения скорости: {e}")
    
    def bind_events(self):
        """Привязывает события"""
        # Закрытие окна
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Изменение размера окна
        self.window.bind('<Configure>', self.on_resize)
        
        # Клавиши управления
        self.window.bind('<space>', lambda e: self.toggle_play())
        self.window.bind('<Escape>', lambda e: self.on_closing())
    
    def on_resize(self, event):
        """Обработчик изменения размера окна"""
        if event.widget == self.window:
            self.window.after(100, lambda: self.show_frame(self.current_frame))
    
    def on_closing(self):
        """Обработчик закрытия окна"""
        if self.cap:
            self.cap.release()
        self.window.destroy()
    
    def show_error(self, message):
        """Показывает сообщение об ошибке"""
        messagebox.showerror("Ошибка", message)

class AccountingWindow:
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return AccountingWindow.instance

    def __init__(self, **kwargs):
        self.root = kwargs['master']
        self.commands = kwargs['commands']
        self.images = kwargs['images']
        self.data_folder = kwargs['data_folder']
        self.nodes = {}
        self.file_nodes = {}  # Словарь для хранения информации о файлах
        self.count_inspections = 0
        self.count_patients = 0
        
        # Инициализируем менеджер шифрования
        self.crypto_manager = CryptoManager()
        
        # Создаем временную папку для дешифрованных файлов
        self.temp_dir = tempfile.mkdtemp(prefix="oculus_decrypted_")
        
        # Настройка логирования
        import logging
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        
        # Создаем обработчик для файла логов
        log_file = os.path.join(os.path.dirname(__file__), '..', '..', 'accounting_window.log')
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # Создаем форматтер
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        # Добавляем обработчик к логгеру
        self.logger.addHandler(file_handler)
        
        self.logger.info("AccountingWindow инициализирован")
        
        self.folder_analyzer = FolderAnalyzer(self.data_folder)
        self.folder_analyzer.analyze()
        self.analyze = self.folder_analyzer.get_results()

        self.FRAME = tk.Frame(self.root)
        self.FRAME.place(height=850, width=1000, x=0, y=0)
        self.FRAME.configure(background="#44AEEB")

        # Создаем метку для отображения свободного места
        self.disk_space_label = tk.Label(
            self.FRAME, 
            text="", 
            font=('Arial', 14, 'bold'),
            fg="#FFF", 
            bg="#44AEEB"
        )
        self.disk_space_label.place(x=50, y=10)
        self.update_disk_space()

        self.count_inspections_label_text = tk.StringVar()
        self.count_inspections_label = tk.Label(
            self.FRAME,
            text="Количество обследований хранящихся на устройстве: ",
            font=('Arial', 14, 'bold'),
            fg="#000",
            bg="#44AEEB",
            textvariable=self.count_inspections_label_text
        )
        self.count_inspections_label.place(x=50, y=40)

        self.count_patients_label_text = tk.StringVar()
        self.count_patients_label = tk.Label(
            self.FRAME,
            text="Количество пациентов прошедших обследования: ",
            font=('Arial', 14, 'bold'),
            fg="#000",
            bg="#44AEEB",
            textvariable=self.count_patients_label_text
        )
        self.count_patients_label.place(x=50, y=70)

        self.size_label_text = tk.StringVar()
        self.size_label = tk.Label(
            self.FRAME,
            text="Объем всех обследований составляет: ",
            font=('Arial', 14, 'bold'),
            fg="#000",
            bg="#44AEEB",
            textvariable=self.size_label_text
        )
        self.size_label.place(x=50, y=100)

        # Создаем таблицу
        style = ttk.Style()
        style.theme_use('default')
        style.configure("Treeview.Heading",
                       background="#EEE8A9",
                       foreground="#000000",
                       borderwidth=2,
                       padding=10,
                       font=(None, 16))
        style.configure("Treeview",
                       background="#ffffff",
                       foreground="#000000",
                       fieldbackground="#dddddd",
                       rowheight=25,
                       borderwidth=2,
                       highlightthickness=1,
                       font=(None, 14))
        style.map('Treeview', background=[('selected', '#47bac1')])

        self.table = ttk.Treeview(self.FRAME)
        self.table.heading("#0", text='ОБСЛЕДОВАНИЯ', anchor=tk.W)
        ysb = ttk.Scrollbar(self.FRAME, orient=tk.VERTICAL, command=self.table.yview)
        xsb = ttk.Scrollbar(self.FRAME, orient=tk.HORIZONTAL, command=self.table.xview)
        self.table.configure(yscroll=ysb.set, xscroll=xsb.set)
        self.table.place(x=50, y=150, width=880, height=650)
        ysb.place(x=930, y=150, width=20, height=650)
        xsb.place(x=50, y=780, width=880, height=20)

        # Привязываем обработчики событий
        self.table.bind('<<TreeviewOpen>>', self.open_node)
        self.table.bind('<Double-Button-1>', self.on_double_click)

        # Заполняем таблицу данными
        self.populate_node("", self.data_folder)

        self.count_inspections_label_text.set(f"Количество обследований хранящихся на устройстве: {self.analyze['folders_count']['by_level']['3']}")
        self.count_patients_label_text.set(f"Количество пациентов прошедших обследования: {self.analyze['folders_count']['by_level']['1']}")
        self.size_label_text.set(f"Объем всех обследований составляет: {self.analyze['files_size_mb']['total']} Мб")
        
        # Добавляем обработчик закрытия окна для очистки временных файлов
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def populate_node(self, parent, abspath):
        """Заполняет узел дерева файлами и папками"""
        try:
            self.logger.info(f"Заполнение узла: {abspath}")
            
            for entry in os.listdir(abspath):
                if not entry == 'data.db':
                    entry_path = os.path.join(abspath, entry)
                    node = self.table.insert(parent, tk.END, text=entry, open=False)
                    
                    if os.path.isdir(entry_path):
                        # Это папка
                        self.nodes[node] = entry_path
                        self.table.insert(node, tk.END)
                        self.logger.debug(f"Добавлена папка: {entry_path}")
                    else:
                        # Это файл
                        self.file_nodes[node] = entry_path
                        self.logger.debug(f"Добавлен файл: {entry_path}")
                        
        except Exception as e:
            self.logger.error(f"Ошибка при заполнении узла {abspath}: {e}")
            messagebox.showerror("Ошибка", f"Ошибка при загрузке содержимого папки: {str(e)}")

    def open_node(self, event):
        item = self.table.focus()
        abspath = self.nodes.pop(item, False)
        if abspath:
            children = self.table.get_children(item)
            self.table.delete(children)
            self.populate_node(item, abspath)

    def update_disk_space(self):
        """Обновляет информацию о свободном месте на диске"""
        disk = psutil.disk_usage('/')
        free_percent = round(disk.free * 100 / disk.total)
        self.disk_space_label.config(text=f"Свободное место на диске: {free_percent}%")
        self.root.after(5000, self.update_disk_space)

    def on_double_click(self, event):
        """Обрабатывает двойной клик по элементу"""
        try:
            item_iid = self.table.selection()[0]
            item = self.table.item(item_iid)['text']
            
            self.logger.info(f"Двойной клик по элементу: {item} (ID: {item_iid})")
            
            # Проверяем, является ли элемент файлом
            if item_iid in self.file_nodes:
                # Это файл - используем сохраненный путь
                path = self.file_nodes[item_iid]
                self.logger.info(f"Найден файл: {path}")
            else:
                # Это папка или нужно получить путь другим способом
                path = self.get_full_path(item_iid)
                self.logger.info(f"Получен путь: {path}")
            
            if path and os.path.exists(path):
                self.logger.info(f"Файл существует: {path}")
                
                # Проверяем, является ли файл изображением
                is_image = self.is_image_file(path)
                self.logger.info(f"Файл является изображением: {is_image}")
                
                # Проверяем, является ли файл видео
                is_video = self.is_video_file(path)
                self.logger.info(f"Файл является видео: {is_video}")
                
                if is_image:
                    self.logger.info(f"Обработка изображения: {path}")
                    self.handle_image_file(path)
                elif is_video:
                    self.logger.info(f"Обработка видео: {path}")
                    self.handle_video_file(path)
                else:
                    self.logger.info(f"Открытие в проводнике: {path}")
                    # Для обычных файлов открываем в проводнике
                    self.open_in_explorer(path)
            else:
                self.logger.warning(f"Файл не найден: {path}")
                messagebox.showwarning("Предупреждение", "Файл не найден или путь некорректен")
                
        except Exception as e:
            self.logger.error(f"Ошибка при обработке двойного клика: {e}")
            messagebox.showerror("Ошибка", f"Ошибка при обработке файла: {str(e)}")
    
    def get_full_path(self, item_iid):
        """Получает полный путь к файлу по его ID в дереве"""
        try:
            path_parts = []
            current_iid = item_iid
            
            # Собираем путь от корня до текущего элемента
            while current_iid:
                item_text = self.table.item(current_iid)['text']
                path_parts.insert(0, item_text)
                current_iid = self.table.parent(current_iid)
            
            # Убираем корневой элемент (data_folder)
            if path_parts and path_parts[0] == os.path.basename(self.data_folder):
                path_parts = path_parts[1:]
            
            # Собираем полный путь
            full_path = os.path.join(self.data_folder, *path_parts)
            return full_path
            
        except Exception as e:
            print(f"Ошибка получения пути: {e}")
            return None
    
    def is_image_file(self, file_path):
        """Проверяет, является ли файл изображением"""
        try:
            image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.gif', '.webp'}
            
            # Получаем расширение файла
            file_ext = os.path.splitext(file_path)[1].lower()
            
            # Проверяем обычное расширение
            if file_ext in image_extensions:
                is_image = True
            # Проверяем зашифрованные файлы (например, .png.encrypted)
            elif file_path.endswith('.encrypted'):
                # Убираем .encrypted и проверяем исходное расширение
                base_name = file_path[:-10]  # Убираем .encrypted
                base_ext = os.path.splitext(base_name)[1].lower()
                is_image = base_ext in image_extensions
            else:
                is_image = False
            
            self.logger.debug(f"Проверка изображения: {file_path} -> {file_ext} -> {is_image}")
            return is_image
            
        except Exception as e:
            self.logger.error(f"Ошибка при проверке типа файла {file_path}: {e}")
            return False
    
    def is_video_file(self, file_path):
        """Проверяет, является ли файл видео"""
        try:
            video_extensions = {'.avi', '.mp4', '.mov', '.wmv', '.flv', '.mkv', '.webm', '.m4v'}
            
            # Получаем расширение файла
            file_ext = os.path.splitext(file_path)[1].lower()
            
            # Проверяем обычное расширение
            if file_ext in video_extensions:
                is_video = True
            # Проверяем зашифрованные файлы (например, .mp4.encrypted)
            elif file_path.endswith('.encrypted'):
                # Убираем .encrypted и проверяем исходное расширение
                base_name = file_path[:-10]  # Убираем .encrypted
                base_ext = os.path.splitext(base_name)[1].lower()
                is_video = base_ext in video_extensions
            else:
                is_video = False
            
            self.logger.debug(f"Проверка видео: {file_path} -> {file_ext} -> {is_video}")
            return is_video
            
        except Exception as e:
            self.logger.error(f"Ошибка при проверке типа файла {file_path}: {e}")
            return False
    
    def is_encrypted_file(self, file_path):
        """Проверяет, является ли файл зашифрованным"""
        try:
            # Проверяем расширение .encrypted
            if file_path.endswith('.encrypted'):
                self.logger.debug(f"Файл зашифрован (по расширению): {file_path}")
                return True
            
            # Проверяем первые байты файла на наличие сигнатуры шифрования
            with open(file_path, 'rb') as f:
                header = f.read(16)
                # Проверяем на наличие сигнатуры AES или других признаков шифрования
                is_encrypted = len(header) >= 16 and any(b in header for b in [b'\x00', b'\xff'])
                
                self.logger.debug(f"Проверка шифрования: {file_path} -> {is_encrypted}")
                return is_encrypted
                
        except Exception as e:
            self.logger.error(f"Ошибка при проверке шифрования файла {file_path}: {e}")
            return False
    
    def handle_media_file(self, file_path):
        """Обрабатывает медиафайл (изображение или видео)"""
        try:
            self.logger.info(f"Обработка медиафайла: {file_path}")
            
            # Проверяем, является ли файл зашифрованным
            is_encrypted = self.is_encrypted_file(file_path)
            self.logger.info(f"Файл зашифрован: {is_encrypted}")
            
            if is_encrypted:
                self.logger.info(f"Файл зашифрован, начинаем дешифрование: {file_path}")
                # Дешифруем и показываем файл
                decrypted_path = self.decrypt_and_show_file(file_path)
                if decrypted_path:
                    self.logger.info(f"Дешифрование успешно, показываем: {decrypted_path}")
                    self.show_media_viewer(decrypted_path)
                else:
                    self.logger.error(f"Не удалось дешифровать файл: {file_path}")
            else:
                self.logger.info(f"Файл не зашифрован, показываем напрямую: {file_path}")
                # Показываем файл напрямую
                self.show_media_viewer(file_path)
                
        except Exception as e:
            self.logger.error(f"Ошибка при обработке медиафайла {file_path}: {e}")
            messagebox.showerror("Ошибка", f"Ошибка при обработке медиафайла: {str(e)}")
    
    def handle_image_file(self, file_path):
        """Обрабатывает файл изображения (зашифрованный или обычный)"""
        try:
            self.logger.info(f"Обработка файла изображения: {file_path}")
            
            # Проверяем, является ли файл зашифрованным
            is_encrypted = self.is_encrypted_file(file_path)
            self.logger.info(f"Файл зашифрован: {is_encrypted}")
            
            if is_encrypted:
                self.logger.info(f"Файл зашифрован, начинаем дешифрование: {file_path}")
                # Дешифруем и показываем изображение
                decrypted_path = self.decrypt_and_show_image(file_path)
                if decrypted_path:
                    self.logger.info(f"Дешифрование успешно, показываем: {decrypted_path}")
                    self.show_image_viewer(decrypted_path)
                else:
                    self.logger.error(f"Не удалось дешифровать файл: {file_path}")
            else:
                self.logger.info(f"Файл не зашифрован, показываем напрямую: {file_path}")
                # Показываем обычное изображение
                self.show_image_viewer(file_path)
                
        except Exception as e:
            self.logger.error(f"Ошибка при обработке изображения {file_path}: {e}")
            messagebox.showerror("Ошибка", f"Ошибка при обработке изображения: {str(e)}")
    
    def handle_video_file(self, file_path):
        """Обрабатывает файл видео (зашифрованный или обычный)"""
        try:
            self.logger.info(f"Обработка файла видео: {file_path}")
            
            # Проверяем, является ли файл зашифрованным
            is_encrypted = self.is_encrypted_file(file_path)
            self.logger.info(f"Файл зашифрован: {is_encrypted}")
            
            if is_encrypted:
                self.logger.info(f"Файл зашифрован, начинаем дешифрование: {file_path}")
                # Дешифруем и показываем видео
                decrypted_path = self.decrypt_and_show_video(file_path)
                if decrypted_path:
                    self.logger.info(f"Дешифрование успешно, показываем: {decrypted_path}")
                    self.show_video_viewer(decrypted_path)
                else:
                    self.logger.error(f"Не удалось дешифровать файл: {file_path}")
            else:
                self.logger.info(f"Файл не зашифрован, показываем напрямую: {file_path}")
                # Показываем обычное видео
                self.show_video_viewer(file_path)
                
        except Exception as e:
            self.logger.error(f"Ошибка при обработке видео {file_path}: {e}")
            messagebox.showerror("Ошибка", f"Ошибка при обработке видео: {str(e)}")
    
    def decrypt_and_show_image(self, encrypted_file_path):
        """Дешифрует изображение и возвращает путь к временному файлу"""
        try:
            # Создаем окно прогресса
            progress_window = self.create_progress_window("Дешифрование изображения...")
            
            # Создаем имя для временного файла
            file_name = os.path.basename(encrypted_file_path)
            if file_name.endswith('.encrypted'):
                file_name = file_name[:-10]  # Убираем .encrypted
            
            temp_file_path = os.path.join(self.temp_dir, file_name)
            
            # Обновляем прогресс
            progress_window.update_progress(50, "Дешифрование файла...")
            
            # Дешифруем файл
            success = self.crypto_manager.decrypt_file(encrypted_file_path, temp_file_path)
            
            # Обновляем прогресс
            progress_window.update_progress(100, "Готово!")
            
            # Закрываем окно прогресса
            progress_window.close()
            
            if success:
                print(f"Изображение успешно дешифровано: {temp_file_path}")
                return temp_file_path
            else:
                messagebox.showerror("Ошибка", "Не удалось дешифровать изображение")
                return None
                
        except Exception as e:
            # Закрываем окно прогресса в случае ошибки
            if 'progress_window' in locals():
                progress_window.close()
            messagebox.showerror("Ошибка", f"Ошибка дешифрования: {str(e)}")
            return None
    
    def decrypt_and_show_video(self, encrypted_file_path):
        """Дешифрует видео и возвращает путь к временному файлу"""
        try:
            # Создаем окно прогресса
            progress_window = self.create_progress_window("Дешифрование видео...")
            
            # Создаем имя для временного файла
            file_name = os.path.basename(encrypted_file_path)
            if file_name.endswith('.encrypted'):
                file_name = file_name[:-10]  # Убираем .encrypted
            
            temp_file_path = os.path.join(self.temp_dir, file_name)
            
            # Обновляем прогресс
            progress_window.update_progress(50, "Дешифрование файла...")
            
            # Дешифруем файл
            success = self.crypto_manager.decrypt_file(encrypted_file_path, temp_file_path)
            
            # Обновляем прогресс
            progress_window.update_progress(100, "Готово!")
            
            # Закрываем окно прогресса
            progress_window.close()
            
            if success:
                self.logger.info(f"Видео успешно дешифровано: {temp_file_path}")
                return temp_file_path
            else:
                self.logger.error(f"Ошибка дешифрования видео: {encrypted_file_path}")
                messagebox.showerror("Ошибка", "Не удалось дешифровать видео")
                return None
                
        except Exception as e:
            # Закрываем окно прогресса в случае ошибки
            if 'progress_window' in locals():
                progress_window.close()
            self.logger.error(f"Ошибка при дешифровании видео {encrypted_file_path}: {e}")
            messagebox.showerror("Ошибка", f"Ошибка дешифрования: {str(e)}")
            return None
    
    def create_progress_window(self, title):
        """Создает окно прогресса"""
        class ProgressWindow:
            def __init__(self, parent, title):
                self.window = tk.Toplevel(parent)
                self.window.title(title)
                self.window.geometry("400x150")
                self.window.configure(bg="#2C3E50")
                self.window.resizable(False, False)
                
                # Центрируем окно
                self.center_window()
                
                # Создаем элементы
                self.create_widgets()
                
                # Делаем окно модальным
                self.window.transient(parent)
                self.window.grab_set()
            
            def center_window(self):
                """Центрирует окно"""
                self.window.update_idletasks()
                width = self.window.winfo_width()
                height = self.window.winfo_height()
                x = (self.window.winfo_screenwidth() // 2) - (width // 2)
                y = (self.window.winfo_screenheight() // 2) - (height // 2)
                self.window.geometry(f"{width}x{height}+{x}+{y}")
            
            def create_widgets(self):
                """Создает элементы интерфейса"""
                main_frame = tk.Frame(self.window, bg="#2C3E50")
                main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
                
                # Заголовок
                title_label = tk.Label(
                    main_frame,
                    text="Обработка файла",
                    font=('Arial', 14, 'bold'),
                    fg="white",
                    bg="#2C3E50"
                )
                title_label.pack(pady=(0, 10))
                
                # Прогресс-бар
                self.progress_var = tk.DoubleVar()
                self.progress_bar = ttk.Progressbar(
                    main_frame,
                    variable=self.progress_var,
                    maximum=100,
                    length=300
                )
                self.progress_bar.pack(pady=(0, 10))
                
                # Статус
                self.status_label = tk.Label(
                    main_frame,
                    text="Подготовка...",
                    font=('Arial', 10),
                    fg="white",
                    bg="#2C3E50"
                )
                self.status_label.pack()
            
            def update_progress(self, value, status):
                """Обновляет прогресс"""
                self.progress_var.set(value)
                self.status_label.config(text=status)
                self.window.update()
            
            def close(self):
                """Закрывает окно"""
                self.window.destroy()
        
        return ProgressWindow(self.root, title)
    
    def show_image_viewer(self, image_path):
        """Показывает изображение в встроенном просмотрщике"""
        try:
            self.logger.info(f"Показ изображения: {image_path}")
            
            # Проверяем, что файл существует
            if not os.path.exists(image_path):
                self.logger.error(f"Файл изображения не найден: {image_path}")
                messagebox.showerror("Ошибка", "Файл изображения не найден")
                return
            
            # Проверяем доступность PIL
            if not PIL_AVAILABLE:
                self.logger.warning("PIL недоступен, используем системный просмотрщик")
                # Если PIL недоступен, открываем в системном просмотрщике
                if os.name == 'nt':  # Windows
                    os.startfile(image_path)
                else:  # Linux/Mac
                    subprocess.Popen(['xdg-open', image_path])
                return
            
            # Создаем заголовок окна
            file_name = os.path.basename(image_path)
            title = f"Просмотр изображения - {file_name}"
            
            self.logger.info(f"Создание окна просмотрщика: {title}")
            
            # Создаем окно просмотрщика
            viewer = ImageViewer(self.root, image_path, title)
            
            # Фокусируемся на новом окне
            viewer.window.focus_force()
            
            self.logger.info(f"Окно просмотрщика успешно создано")
            
        except Exception as e:
            self.logger.error(f"Ошибка открытия изображения {image_path}: {e}")
            messagebox.showerror("Ошибка", f"Ошибка открытия изображения: {str(e)}")
    
    def show_video_viewer(self, video_path):
        """Показывает видео в встроенном просмотрщике"""
        try:
            self.logger.info(f"Показ видео: {video_path}")
            
            # Проверяем, что файл существует
            if not os.path.exists(video_path):
                self.logger.error(f"Файл видео не найден: {video_path}")
                messagebox.showerror("Ошибка", "Файл видео не найден")
                return
            
            # Проверяем доступность OpenCV
            try:
                import cv2
                cv2_available = True
            except ImportError:
                cv2_available = False
                self.logger.warning("OpenCV не установлен, используем системный просмотрщик")
            
            if not cv2_available:
                # Если OpenCV недоступен, открываем в системном просмотрщике
                if os.name == 'nt':  # Windows
                    os.startfile(video_path)
                else:  # Linux/Mac
                    subprocess.Popen(['xdg-open', video_path])
                return
            
            # Создаем заголовок окна
            file_name = os.path.basename(video_path)
            title = f"Просмотр видео - {file_name}"
            
            self.logger.info(f"Создание окна просмотрщика видео: {title}")
            
            # Создаем окно просмотрщика видео
            viewer = VideoViewer(self.root, video_path, title)
            
            # Фокусируемся на новом окне
            viewer.window.focus_force()
            
            self.logger.info(f"Окно просмотрщика видео успешно создано")
            
        except Exception as e:
            self.logger.error(f"Ошибка открытия видео {video_path}: {e}")
            messagebox.showerror("Ошибка", f"Ошибка открытия видео: {str(e)}")
    
    def open_in_explorer(self, path):
        """Открывает файл или папку в проводнике"""
        try:
            if os.path.exists(path):
                if os.name == 'nt':
                    subprocess.Popen(f'explorer "{path}"')
                else:
                    subprocess.Popen(['xdg-open', path])
            else:
                messagebox.showwarning("Предупреждение", "Файл не найден")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка открытия в проводнике: {str(e)}")
    
    def on_closing(self):
        """Обработчик закрытия окна - очищает временные файлы"""
        try:
            # Удаляем временные файлы
            if os.path.exists(self.temp_dir):
                import shutil
                shutil.rmtree(self.temp_dir)
                print(f"Временная папка удалена: {self.temp_dir}")
        except Exception as e:
            print(f"Ошибка при очистке временных файлов: {e}")
        
        # Закрываем окно
        self.root.destroy()
