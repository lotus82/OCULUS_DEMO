"""
Окно просмотра PDF-файлов.
"""
from tools.pdf_viewer import PdfViewer
import os
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from interface.tk.ui_scaling import ScalingManager


class PdfViewerWindow:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return PdfViewerWindow.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        if hasattr(self, '_initialized'):
            return
        
        self.master = kwargs['master']
        self.pdf_path = kwargs['pdf_path']
        self.theme = kwargs['theme']  # тема для интерфейса from interface.tk.ui_theme import ui_theme

        # Установка полноэкранного режима
        if os.name == 'nt':  # Windows
            self.master.attributes('-fullscreen', True)
        else:  # Linux
            self.master.attributes('-zoomed', True)

        # Инициализация системы масштабирования
        ScalingManager.initialize(self.master)

        # Получаем функции масштабирования для удобства
        self.scale = ScalingManager.scale
        self.scale_font = ScalingManager.scale_font_size

        # Переменные для масштабирования и прокрутки
        self.scale_factor = 1.0
        self.default_scale_factor = None  # Будет вычислен при первой загрузке
        self.min_zoom = 0.2
        self.max_zoom = 5.0
        self.zoom_step = 0.1

        self.offset_x = 0
        self.offset_y = 0
        self.is_dragging = False
        self.image_x = None  # Абсолютная позиция изображения на Canvas (None = не инициализировано)
        self.image_y = None  # Абсолютная позиция изображения на Canvas (None = не инициализировано)
        self.was_centered = True  # Флаг, указывающий, что изображение было отцентровано
        
        # Переменные для отображения
        self.current_image = None
        self.photo_image = None
        self.canvas_image_id = None
        self.is_first_load = True  # Флаг для установки начального масштаба
        
        # Инициализация просмотрщика PDF
        try:
            self.pdf_viewer = PdfViewer(self.pdf_path)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить PDF-файл:\n{e}")
            self._initialized = False
            return
        
        self._initialized = True
        self.create_widgets()
        
        # Обновление состояния кнопок навигации
        self.update_navigation_buttons()
        
        # Загружаем первую страницу после полной инициализации виджетов
        self.master.after(100, lambda: self.load_page(0))

    def create_widgets(self):
        """Создание виджетов окна."""
        # Главный фрейм
        main_frame = tk.Frame(self.master, bg=self.theme.window_bg)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=self.scale(10), pady=self.scale(10))

        # Панель управления (верх)
        control_frame = tk.Frame(main_frame, bg=self.theme.window_bg)
        control_frame.pack(fill=tk.X, pady=(0, self.scale(10)))

        # Кнопки навигации
        nav_frame = tk.Frame(control_frame, bg=self.theme.window_bg)
        nav_frame.pack(side=tk.LEFT)

        btn_font_size = self.scale_font(12)
        btn_padx = self.scale(5)
        btn_pady = self.scale(5)

        self.btn_prev = tk.Button(
            nav_frame,
            text="◀ Назад",
            font=('Arial', btn_font_size),
            bg=self.theme.active,
            fg=self.theme.header_text,
            activebackground=self.theme.header,
            activeforeground=self.theme.header_text,
            relief=tk.RAISED,
            bd=2,
            command=self.prev_page,
            padx=btn_padx,
            pady=btn_pady
        )
        self.btn_prev.pack(side=tk.LEFT, padx=(0, btn_padx))

        # Информация о странице
        self.page_label = tk.Label(
            nav_frame,
            text="Страница 1 из 1",
            font=('Arial', btn_font_size),
            bg=self.theme.window_bg,
            fg=self.theme.header
        )
        self.page_label.pack(side=tk.LEFT, padx=btn_padx)

        self.btn_next = tk.Button(
            nav_frame,
            text="Вперед ▶",
            font=('Arial', btn_font_size),
            bg=self.theme.active,
            fg=self.theme.header_text,
            activebackground=self.theme.header,
            activeforeground=self.theme.header_text,
            relief=tk.RAISED,
            bd=2,
            command=self.next_page,
            padx=btn_padx,
            pady=btn_pady
        )
        self.btn_next.pack(side=tk.LEFT, padx=btn_padx)

        # Панель масштабирования (справа)
        zoom_frame = tk.Frame(control_frame, bg=self.theme.window_bg)
        zoom_frame.pack(side=tk.RIGHT)

        self.btn_zoom_out = tk.Button(
            zoom_frame,
            text="➖",
            font=('Arial', btn_font_size, 'bold'),
            bg=self.theme.active,
            fg=self.theme.header_text,
            activebackground=self.theme.header,
            activeforeground=self.theme.header_text,
            relief=tk.RAISED,
            bd=2,
            command=self.zoom_out,
            padx=btn_padx,
            pady=btn_pady
        )
        self.btn_zoom_out.pack(side=tk.LEFT, padx=(0, btn_padx))

        self.zoom_label = tk.Label(
            zoom_frame,
            text="100%",
            font=('Arial', btn_font_size),
            bg=self.theme.window_bg,
            fg=self.theme.header,  # Белый текст для видимости на светлом фоне
            width=8
        )
        self.zoom_label.pack(side=tk.LEFT, padx=btn_padx)

        self.btn_zoom_in = tk.Button(
            zoom_frame,
            text="➕",
            font=('Arial', btn_font_size, 'bold'),
            bg=self.theme.active,
            fg=self.theme.header_text,
            activebackground=self.theme.header,
            activeforeground=self.theme.header_text,
            relief=tk.RAISED,
            bd=2,
            command=self.zoom_in,
            padx=btn_padx,
            pady=btn_pady
        )
        self.btn_zoom_in.pack(side=tk.LEFT, padx=btn_padx)

        self.btn_zoom_reset = tk.Button(
            zoom_frame,
            text="🔄",
            font=('Arial', btn_font_size, 'bold'),
            bg=self.theme.info,
            fg=self.theme.header_text,
            activebackground=self.theme.header,
            activeforeground=self.theme.header_text,
            relief=tk.RAISED,
            bd=2,
            command=self.zoom_reset,
            padx=btn_padx,
            pady=btn_pady
        )
        self.btn_zoom_reset.pack(side=tk.LEFT, padx=btn_padx)

        # Кнопка закрытия
        self.btn_close = tk.Button(
            zoom_frame,
            text="✕ Закрыть",
            font=('Arial', btn_font_size, 'bold'),
            bg=self.theme.danger,
            fg=self.theme.header_text,
            activebackground=self.theme.header,
            activeforeground=self.theme.header_text,
            relief=tk.RAISED,
            bd=2,
            command=self.destroy,
            padx=btn_padx,
            pady=btn_pady
        )
        self.btn_close.pack(side=tk.LEFT, padx=(self.scale(20), 0))

        # Фрейм для Canvas и скроллбаров
        canvas_frame = tk.Frame(main_frame, bg=self.theme.window_bg)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        # Горизонтальный скроллбар
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        # Вертикальный скроллбар
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Canvas для отображения PDF
        self.canvas = tk.Canvas(
            canvas_frame,
            bg=self.theme.active,
            highlightthickness=0,
            xscrollcommand=h_scrollbar.set,
            yscrollcommand=v_scrollbar.set
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        h_scrollbar.config(command=self.canvas.xview)
        v_scrollbar.config(command=self.canvas.yview)

        # Привязка прокрутки колесиком мыши
        self.canvas.bind("<MouseWheel>", self.on_mousewheel)  # Windows
        self.canvas.bind("<Button-4>", self.on_mousewheel_linux_up)  # Linux вверх
        self.canvas.bind("<Button-5>", self.on_mousewheel_linux_down)  # Linux вниз

        # Привязка масштабирования колесиком с Ctrl
        self.canvas.bind("<Control-MouseWheel>", self.on_ctrl_mousewheel)
        self.canvas.bind("<Control-Button-4>", self.on_ctrl_mousewheel_linux_up)
        self.canvas.bind("<Control-Button-5>", self.on_ctrl_mousewheel_linux_down)

        # Привязка изменения размера окна для перецентровки изображения
        self.canvas.bind("<Configure>", self.on_canvas_configure)

        # Привязка событий мыши для перетаскивания изображения
        self.canvas.bind("<Button-1>", lambda event, : self.start_drag(event))
        self.canvas.bind("<B1-Motion>", lambda event, : self.drag(event))
        self.canvas.bind("<ButtonRelease-1>", lambda event, : self.stop_drag(event))

        # Фокус на Canvas для обработки событий клавиатуры
        self.canvas.focus_set()
        self.canvas.bind("<KeyPress>", self.on_key_press)

    def load_page(self, page_num: int):
        """Загружает страницу PDF."""
        if not hasattr(self, 'pdf_viewer') or self.pdf_viewer is None:
            return
        try:
            self.pdf_viewer.set_page(page_num)
            # Получаем изображение страницы с базовым масштабом
            self.current_image = self.pdf_viewer.get_page_image(page_num, zoom=2.0)
            
            # Вычисляем начальный масштаб для первой загрузки
            if self.is_first_load:
                self.calculate_default_zoom()
                self.is_first_load = False
            
            self.update_display()
            self.update_page_label()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить страницу:\n{e}")

    def calculate_default_zoom(self):
        """Вычисляет масштаб по умолчанию (80% ширины окна)."""
        if self.current_image is None:
            return
        
        # Ждем, пока Canvas будет отображен и получит размеры
        self.master.update_idletasks()
        
        # Получаем ширину Canvas
        canvas_width = self.canvas.winfo_width()
        
        # Если Canvas еще не отрисован, пытаемся получить размеры окна
        if canvas_width <= 1:
            # Используем ширину окна минус примерные отступы (панель управления + скроллбар + паддинги)
            window_width = self.master.winfo_width()
            if window_width > 1:
                # Вычитаем примерные отступы: панель управления (~50px), скроллбар (~20px), паддинги (~20px)
                canvas_width = window_width - self.scale(90)
            else:
                # Если окно еще не отрисовано, используем стандартную ширину
                canvas_width = 800
        
        # Вычисляем масштаб так, чтобы изображение занимало 90% ширины Canvas
        target_width = canvas_width * 0.9
        image_width = self.current_image.width
        if image_width > 0:
            self.default_scale_factor = target_width / image_width
            self.scale_factor = self.default_scale_factor

    def _is_image_larger_than_canvas(self, img_width, img_height, canvas_width, canvas_height):
        """Проверяет, больше ли изображение Canvas хотя бы по одному измерению."""
        return img_width > canvas_width or img_height > canvas_height

    def _get_min_scale_for_drag(self, canvas_width, canvas_height):
        """Вычисляет минимальный scale_factor, при котором изображение больше Canvas."""
        if self.current_image is None:
            return 1.0
        scale_x = canvas_width / self.current_image.width if self.current_image.width > 0 else 1.0
        scale_y = canvas_height / self.current_image.height if self.current_image.height > 0 else 1.0
        # Берем больший коэффициент, чтобы изображение точно было больше Canvas
        return max(scale_x, scale_y) + 0.01  # Небольшой запас

    def update_display(self, skip_scroll=False):
        """Обновляет отображение страницы с учетом масштаба, центрирования и перетаскивания."""
        if self.current_image is None:
            return

        # Получаем размеры Canvas
        self.master.update_idletasks()
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # Если Canvas еще не отрисован, откладываем обновление
        if canvas_width <= 1 or canvas_height <= 1:
            self.master.after(50, lambda: self.update_display(skip_scroll=skip_scroll))
            return

        # Применяем масштаб к изображению
        img_width = int(self.current_image.width * self.scale_factor)
        img_height = int(self.current_image.height * self.scale_factor)
        
        resized_image = self.current_image.resize((img_width, img_height), Image.Resampling.LANCZOS)
        
        # Конвертируем в PhotoImage
        self.photo_image = ImageTk.PhotoImage(resized_image)
        
        # Удаляем старое изображение с Canvas
        if self.canvas_image_id:
            self.canvas.delete(self.canvas_image_id)
        
        # Проверяем, больше ли изображение Canvas
        is_larger = self._is_image_larger_than_canvas(img_width, img_height, canvas_width, canvas_height)
        min_scale_for_drag = self._get_min_scale_for_drag(canvas_width, canvas_height)
        
        # Вычисляем координаты позиционирования изображения
        if not is_larger or self.scale_factor < min_scale_for_drag:
            # При масштабе, когда изображение меньше или равно Canvas, центрируем
            self.image_x = canvas_width // 2
            self.image_y = canvas_height // 2
            anchor = tk.CENTER
            # Сбрасываем смещения, так как перетаскивание не нужно
            self.offset_x = 0
            self.offset_y = 0
            self.was_centered = True
        else:
            # При масштабе, когда изображение больше Canvas, используем абсолютные координаты
            # Если изображение было отцентровано или позиция не инициализирована, центрируем
            # НО только если не идет перетаскивание (чтобы не сбрасывать позицию во время drag)
            # И только если was_centered еще True (чтобы не сбрасывать позицию после drag)
            if (self.was_centered or self.image_x is None or self.image_y is None) and not self.is_dragging:
                if self.was_centered:
                    print(f"[update_display] Resetting to center: was_centered={self.was_centered}")
                    self.image_x = canvas_width // 2
                    self.image_y = canvas_height // 2
                    self.offset_x = 0
                    self.offset_y = 0
                    self.was_centered = False
                elif self.image_x is None or self.image_y is None:
                    # Инициализируем позицию, если она не установлена
                    self.image_x = canvas_width // 2
                    self.image_y = canvas_height // 2
            
            # Ограничиваем смещения в допустимых границах (всегда, чтобы границы не выходили за Canvas)
            self._clamp_offsets()
            
            # Применяем смещения к позиции изображения
            # ВАЖНО: всегда вычисляем позицию из offset, чтобы она была корректной
            self.image_x = canvas_width // 2 + self.offset_x
            self.image_y = canvas_height // 2 + self.offset_y
            anchor = tk.CENTER
        
        print(f"[update_display] skip_scroll={skip_scroll}, is_dragging={self.is_dragging}")
        print(f"[update_display] offset_x={self.offset_x}, offset_y={self.offset_y}")
        print(f"[update_display] image_x={self.image_x}, image_y={self.image_y}")
        
        # Добавляем изображение на Canvas
        self.canvas_image_id = self.canvas.create_image(
            self.image_x, 
            self.image_y, 
            anchor=anchor, 
            image=self.photo_image
        )
        
        # Обновляем область прокрутки (для скроллбаров, если изображение больше Canvas)
        img_bbox = self.canvas.bbox(self.canvas_image_id)
        if img_bbox:
            # Расширяем область прокрутки с небольшим отступом
            padding = 10
            # Убеждаемся, что область прокрутки включает весь Canvas и изображение
            scroll_left = min(0, img_bbox[0] - padding)
            scroll_top = min(0, img_bbox[1] - padding)
            scroll_right = max(canvas_width, img_bbox[2] + padding)
            scroll_bottom = max(canvas_height, img_bbox[3] + padding)
            
            self.canvas.config(scrollregion=(
                scroll_left,
                scroll_top,
                scroll_right,
                scroll_bottom
            ))
            
            # Если изображение больше Canvas, прокручиваем к нужной позиции (только если не перетаскиваем)
            if is_larger and not skip_scroll and not self.is_dragging:
                # Вычисляем позицию прокрутки с учетом смещений
                total_width = scroll_right - scroll_left
                total_height = scroll_bottom - scroll_top
                
                if total_width > canvas_width:
                    # Позиция прокрутки по X зависит от позиции изображения
                    x_pos = (self.image_x - scroll_left - canvas_width / 2) / (total_width - canvas_width)
                    x_pos = max(0, min(1, x_pos))
                    self.canvas.xview_moveto(x_pos)
                
                if total_height > canvas_height:
                    # Позиция прокрутки по Y зависит от позиции изображения
                    y_pos = (self.image_y - scroll_top - canvas_height / 2) / (total_height - canvas_height)
                    y_pos = max(0, min(1, y_pos))
                    self.canvas.yview_moveto(y_pos)
        
        # Обновляем метку масштаба
        self.update_zoom_label()



    def on_canvas_configure(self, event):
        """Обрабатывает изменение размера Canvas и перецентровывает изображение."""
        if self.current_image is not None and self.canvas_image_id:
            # Перецентровываем изображение при изменении размера окна
            self.update_display()

    def update_page_label(self):
        """Обновляет метку с информацией о странице."""
        current = self.pdf_viewer.get_current_page() + 1
        total = self.pdf_viewer.get_page_count()
        self.page_label.config(text=f"Страница {current} из {total}")
        self.update_navigation_buttons()

    def update_navigation_buttons(self):
        """Обновляет состояние кнопок навигации."""
        if not hasattr(self, 'pdf_viewer'):
            return
        current = self.pdf_viewer.get_current_page()
        total = self.pdf_viewer.get_page_count()
        
        # Отключаем кнопки, если достигнуты границы
        if hasattr(self, 'btn_prev'):
            self.btn_prev.config(state=tk.NORMAL if current > 0 else tk.DISABLED)
        if hasattr(self, 'btn_next'):
            self.btn_next.config(state=tk.NORMAL if current < total - 1 else tk.DISABLED)

    def update_zoom_label(self):
        """Обновляет метку масштаба."""
        zoom_percent = int(self.scale_factor * 100)
        self.zoom_label.config(text=f"{zoom_percent}%")

    def prev_page(self):
        """Переход на предыдущую страницу."""
        current = self.pdf_viewer.get_current_page()
        if current > 0:
            self.load_page(current - 1)

    def next_page(self):
        """Переход на следующую страницу."""
        current = self.pdf_viewer.get_current_page()
        total = self.pdf_viewer.get_page_count()
        if current < total - 1:
            self.load_page(current + 1)

    def zoom_in(self):
        """Увеличивает масштаб."""
        if self.scale_factor < self.max_zoom:
            prev_max_x, prev_max_y = self._get_max_offsets()
            self.scale_factor = min(self.max_zoom, self.scale_factor + self.zoom_step)
            self._rescale_and_clamp_offsets(prev_max_x, prev_max_y)
            # Помечаем, что нужно пересчитать центрирование при изменении масштаба
            canvas_w = self.canvas.winfo_width()
            canvas_h = self.canvas.winfo_height()
            if canvas_w > 1 and canvas_h > 1:
                if not self._is_image_larger_than_canvas(
                    int(self.current_image.width * self.scale_factor),
                    int(self.current_image.height * self.scale_factor),
                    canvas_w,
                    canvas_h
                ):
                    self.was_centered = True
            self.update_display()

    def zoom_out(self):
        """Уменьшает масштаб."""
        if self.scale_factor > self.min_zoom:
            prev_max_x, prev_max_y = self._get_max_offsets()
            self.scale_factor = max(self.min_zoom, self.scale_factor - self.zoom_step)
            self._rescale_and_clamp_offsets(prev_max_x, prev_max_y)
            # Помечаем, что нужно пересчитать центрирование при изменении масштаба
            canvas_w = self.canvas.winfo_width()
            canvas_h = self.canvas.winfo_height()
            if canvas_w > 1 and canvas_h > 1:
                if not self._is_image_larger_than_canvas(
                    int(self.current_image.width * self.scale_factor),
                    int(self.current_image.height * self.scale_factor),
                    canvas_w,
                    canvas_h
                ):
                    self.was_centered = True
            self.update_display()

    def zoom_reset(self):
        """Сбрасывает масштаб до значения по умолчанию (90% ширины окна)."""
        prev_max_x, prev_max_y = self._get_max_offsets()
        if self.default_scale_factor is not None:
            self.scale_factor = self.default_scale_factor
        else:
            self.scale_factor = 1.0
        self._rescale_and_clamp_offsets(prev_max_x, prev_max_y)
        # Сбрасываем смещения при сбросе масштаба
        self.offset_x = 0
        self.offset_y = 0
        self.was_centered = True
        self.update_display()

    def on_mousewheel(self, event):
        """Обрабатывает прокрутку колесиком мыши (Windows)."""
        if hasattr(event, 'delta'):
            # Windows: прокрутка по вертикали
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def on_mousewheel_linux_up(self, event):
        """Обрабатывает прокрутку вверх на Linux."""
        self.canvas.yview_scroll(-1, "units")

    def on_mousewheel_linux_down(self, event):
        """Обрабатывает прокрутку вниз на Linux."""
        self.canvas.yview_scroll(1, "units")

    def on_ctrl_mousewheel(self, event):
        """Обрабатывает масштабирование колесиком мыши с Ctrl (Windows)."""
        if hasattr(event, 'delta'):
            if event.delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()

    def on_ctrl_mousewheel_linux_up(self, event):
        """Обрабатывает увеличение масштаба с Ctrl на Linux."""
        self.zoom_in()

    def on_ctrl_mousewheel_linux_down(self, event):
        """Обрабатывает уменьшение масштаба с Ctrl на Linux."""
        self.zoom_out()

    def on_key_press(self, event):
        """Обрабатывает нажатия клавиш."""
        if event.keysym == 'Left' or event.keysym == 'Prior':  # Стрелка влево или Page Up
            self.prev_page()
        elif event.keysym == 'Right' or event.keysym == 'Next':  # Стрелка вправо или Page Down
            self.next_page()
        elif event.keysym == 'plus' or event.keysym == 'equal':  # + или =
            self.zoom_in()
        elif event.keysym == 'minus':  # -
            self.zoom_out()
        elif event.keysym == '0':  # 0 для сброса масштаба
            self.zoom_reset()

    def start_drag(self, event):
        """Начинает перетаскивание"""
        if self.current_image is None:
            return
        
        # Получаем размеры Canvas и изображения
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        img_width = int(self.current_image.width * self.scale_factor)
        img_height = int(self.current_image.height * self.scale_factor)
        
        # Проверяем, больше ли изображение Canvas
        is_larger = self._is_image_larger_than_canvas(img_width, img_height, canvas_width, canvas_height)
        min_scale_for_drag = self._get_min_scale_for_drag(canvas_width, canvas_height)
        
        # Перетаскивание работает только когда изображение больше Canvas
        if is_larger and self.scale_factor >= min_scale_for_drag:
            self.is_dragging = True
            # Сохраняем координаты мыши относительно Canvas (event.x и event.y уже относительно Canvas)
            self.drag_start_x = event.x
            self.drag_start_y = event.y
            self.drag_start_offset_x = self.offset_x
            self.drag_start_offset_y = self.offset_y
            print(f"[start_drag] event.x={event.x}, event.y={event.y}, offset_x={self.offset_x}, offset_y={self.offset_y}")
            # Меняем курсор на "рука с указателем"
            self.canvas.config(cursor="hand2")

    def drag(self, event):
        """Обрабатывает перетаскивание"""
        if not self.is_dragging or self.current_image is None:
            return
        
        # Получаем текущие координаты мыши относительно Canvas
        # event.x и event.y дают координаты относительно видимой области Canvas
        current_x = event.x
        current_y = event.y
        
        # Вычисляем смещение мыши от начальной позиции
        dx = current_x - self.drag_start_x
        dy = current_y - self.drag_start_y
        
        print(f"[drag] event.x={event.x}, event.y={event.y}, dx={dx}, dy={dy}")
        print(f"[drag] drag_start_x={self.drag_start_x}, drag_start_y={self.drag_start_y}")
        print(f"[drag] drag_start_offset_x={self.drag_start_offset_x}, drag_start_offset_y={self.drag_start_offset_y}")
        
        # Применяем смещение к offset
        # Когда мышь двигается вправо (dx > 0), изображение должно двигаться вправо (offset_x увеличивается)
        # Когда мышь двигается вниз (dy > 0), изображение должно двигаться вниз (offset_y увеличивается)
        self.offset_x = self.drag_start_offset_x + dx
        self.offset_y = self.drag_start_offset_y + dy
        
        print(f"[drag] before clamp: offset_x={self.offset_x}, offset_y={self.offset_y}")
        
        # Ограничиваем смещения в допустимых границах во время перетаскивания
        # чтобы границы изображения не выходили за Canvas
        self._clamp_offsets()
        
        print(f"[drag] after clamp: offset_x={self.offset_x}, offset_y={self.offset_y}")
        
        # Обновляем отображение изображения (без автоматической прокрутки)
        self.update_display(skip_scroll=True)

    def stop_drag(self, event):
        """Завершает перетаскивание"""
        print(f"[stop_drag] before: offset_x={self.offset_x}, offset_y={self.offset_y}")
        print(f"[stop_drag] was_centered={self.was_centered}")
        print(f"[stop_drag] image_x={self.image_x}, image_y={self.image_y}")
        
        # Сохраняем текущие offset перед завершением перетаскивания
        saved_offset_x = self.offset_x
        saved_offset_y = self.offset_y
        
        # Устанавливаем флаг, что изображение больше не центрировано (ВАЖНО: до завершения is_dragging)
        self.was_centered = False
        
        # Завершаем перетаскивание
        self.is_dragging = False
        
        # Восстанавливаем сохраненные offset
        self.offset_x = saved_offset_x
        self.offset_y = saved_offset_y
        
        print(f"[stop_drag] after restore: offset_x={self.offset_x}, offset_y={self.offset_y}")
        
        # Возвращаем стандартный курсор
        self.canvas.config(cursor="")
        
        # Обновляем отображение (offset будет ограничен внутри update_display)
        # Используем skip_scroll=True, чтобы не сбрасывать позицию автоматической прокруткой Canvas
        self.update_display(skip_scroll=True)
        
        print(f"[stop_drag] final: offset_x={self.offset_x}, offset_y={self.offset_y}, was_centered={self.was_centered}")
        print(f"[stop_drag] final image_x={self.image_x}, image_y={self.image_y}")

    # -------------------------- ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ДЛЯ ПАНОРАМИРОВАНИЯ/МАСШТАБА -----------------------------------
    def _get_panel_size(self):
        try:
            w = int(self.canvas.winfo_width())
            h = int(self.canvas.winfo_height())
            # На ранней инициализации могут быть нули
            if w <= 0 or h <= 0:
                w, h = 800, 600
            return w, h
        except Exception:
            return 800, 600

    def _get_max_offsets(self):
        """Возвращает максимально допустимые смещения по X/Y при текущем масштабе."""
        if self.current_image is None:
            return 0, 0
        
        # Получаем реальные размеры Canvas
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # Если Canvas еще не отрисован, используем размеры из _get_panel_size
        if canvas_width <= 1 or canvas_height <= 1:
            panel_w, panel_h = self._get_panel_size()
            canvas_width = panel_w
            canvas_height = panel_h
        
        # Вычисляем размеры изображения при текущем масштабе
        img_width = int(self.current_image.width * self.scale_factor)
        img_height = int(self.current_image.height * self.scale_factor)
        
        # Если изображение меньше или равно Canvas, смещения не нужны
        if img_width <= canvas_width and img_height <= canvas_height:
            return 0, 0
        
        # Поскольку изображение позиционируется с anchor=CENTER относительно центра Canvas,
        # максимальное смещение должно быть таким, чтобы границы изображения не выходили за Canvas
        
        # Для X: центр изображения = canvas_width/2 + offset_x
        # Левая граница изображения = (canvas_width/2 + offset_x) - img_width/2 >= 0
        # => offset_x >= img_width/2 - canvas_width/2
        # Правая граница изображения = (canvas_width/2 + offset_x) + img_width/2 <= canvas_width
        # => offset_x <= canvas_width/2 - img_width/2
        # Максимальное смещение: (img_width - canvas_width) / 2
        
        # Для Y: аналогично
        # Максимальное смещение: (img_height - canvas_height) / 2
        
        margin_x = (img_width - canvas_width) / 2.0 if img_width > canvas_width else 0
        margin_y = (img_height - canvas_height) / 2.0 if img_height > canvas_height else 0
        
        print(f"[_get_max_offsets] canvas_w={canvas_width}, canvas_h={canvas_height}, img_width={img_width}, img_height={img_height}")
        print(f"[_get_max_offsets] margin_x={margin_x}, margin_y={margin_y}")
        
        return margin_x, margin_y

    def _clamp_offsets(self):
        max_x, max_y = self._get_max_offsets()
        print(f"[_clamp_offsets] before: offset_x={self.offset_x}, offset_y={self.offset_y}, max_x={max_x}, max_y={max_y}")
        
        if max_x == 0 and max_y == 0:
            self.offset_x = 0
            self.offset_y = 0
            print(f"[_clamp_offsets] after (reset): offset_x={self.offset_x}, offset_y={self.offset_y}")
            return
        
        old_offset_x = self.offset_x
        old_offset_y = self.offset_y
        
        if self.offset_x > max_x:
            self.offset_x = max_x
        if self.offset_x < -max_x:
            self.offset_x = -max_x
        if self.offset_y > max_y:
            self.offset_y = max_y
        if self.offset_y < -max_y:
            self.offset_y = -max_y
        
        if old_offset_x != self.offset_x or old_offset_y != self.offset_y:
            print(f"[_clamp_offsets] after (clamped): offset_x={self.offset_x}, offset_y={self.offset_y}")
        else:
            print(f"[_clamp_offsets] after (no change): offset_x={self.offset_x}, offset_y={self.offset_y}")

    def _rescale_and_clamp_offsets(self, prev_max_x, prev_max_y):
        """Сохраняем относительную позицию при изменении масштаба и ограничиваем по новым границам."""
        new_max_x, new_max_y = self._get_max_offsets()
        if prev_max_x > 0 and new_max_x >= 0:
            ratio_x = self.offset_x / prev_max_x
            self.offset_x = int(ratio_x * new_max_x)
        else:
            self.offset_x = 0
        if prev_max_y > 0 and new_max_y >= 0:
            ratio_y = self.offset_y / prev_max_y
            self.offset_y = int(ratio_y * new_max_y)
        else:
            self.offset_y = 0
        self._clamp_offsets()

    def destroy(self):
        """Закрывает окно и освобождает ресурсы."""
        if hasattr(self, 'pdf_viewer'):
            self.pdf_viewer.close()
        if hasattr(self, 'master'):
            self.master.destroy()