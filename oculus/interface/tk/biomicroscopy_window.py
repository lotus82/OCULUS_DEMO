"""
Окно биомикроскопии для отметки признаков.
"""
import os
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from interface.tk.ui_scaling import ScalingManager
from tools.img_processor import ImgProcessor


class BiomicroscopyWindow:
    """Окно биомикроскопии с виджетами для отметки признаков."""

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return BiomicroscopyWindow.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.root = kwargs['master']
        self.commands = kwargs.get('commands', {})
        self.theme = kwargs['theme']
        self.frame_r = ImgProcessor.create_image((1920, 1080))
        self.frame_l = ImgProcessor.create_image((1920, 1080))

        self.pixel = tk.PhotoImage(width=1, height=1)
        
        # Установка полноэкранного режима
        if os.name == 'nt':  # Windows
            self.root.attributes('-fullscreen', True)
        else:  # Linux
            self.root.attributes('-zoomed', True)
        
        # Инициализация системы масштабирования
        ScalingManager.initialize(self.root)
        
        # Получаем функции масштабирования для удобства
        self.scale = ScalingManager.scale
        self.scale_font = ScalingManager.scale_font_size
        self.scale_factor_ui = ScalingManager.get_scale_factor()

        self.scale_factor = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.is_dragging = False
        
        # Словарь для хранения значений RadioButton и Entry
        self.values = {}
        
        self.create_widgets()
        # Отложенный вызов show_imgs после полной инициализации виджетов
        # Используем update_idletasks для гарантии, что виджеты обновлены
        def init_show_imgs():
            self.root.update_idletasks()
            self.show_imgs()
        self.root.after(150, init_show_imgs)

    def create_widgets(self):
        """Создание виджетов окна."""
        # Масштабированные константы
        main_pad = 0 #self.scale(15)
        title_font_size = self.scale_font(20)
        section_font_size = self.scale_font(14)
        label_font_size = self.scale_font(11)
        
        # Главный фрейм
        main_frame = tk.Frame(self.root, bg=self.theme.active)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=main_pad, pady=main_pad)
        
        # Заголовок
        #title_frame = tk.Frame(main_frame, bg=self.theme.window_bg)
        #title_frame.pack(fill=tk.X, pady=(0, self.scale(10)))
        #title_label = tk.Label(
        #    title_frame,
        #    text="🔬 БИОМИКРОСКОПИЯ",
        #    font=('Arial', title_font_size, 'bold'),
        #    fg=self.theme.header,
        #    bg=self.theme.window_bg
        #)
        #title_label.pack()
        
        # PanedWindow для разделения пространства 50/50
        paned = tk.PanedWindow(
            main_frame,
            orient=tk.VERTICAL,
            bg=self.theme.active,
            sashwidth=self.scale(1),
            sashrelief=tk.RAISED
        )
        paned.pack(fill=tk.BOTH, expand=True, pady=(0, 0))
        
        # Область для изображений глаз (50% высоты окна)
        images_frame = tk.Frame(paned, bg=self.theme.active)
        paned.add(images_frame, minsize=self.scale(200))
        
        # Настройка grid для равномерного распределения фреймов
        images_frame.columnconfigure(0, weight=1, uniform="eye_frames")
        images_frame.columnconfigure(1, weight=0)  # Колонка для ZOOM_PANEL
        images_frame.columnconfigure(2, weight=1, uniform="eye_frames")
        images_frame.rowconfigure(0, weight=1)

        # Фрейм для правого глаза
        self.right_eye_frame = tk.LabelFrame(
            images_frame,
            labelanchor=tk.NE,
            text=" ПРАВЫЙ ГЛАЗ (OD) 👁 ",
            font=('Arial', self.scale_font(14), 'bold'),
            fg=self.theme.header_text,
            bg=self.theme.active,
            relief=tk.RAISED,
            bd=2
        )
        self.right_eye_frame.grid(row=0, column=0, sticky='nsew', padx=(self.scale(20), self.scale(10)), pady=(self.scale(10), self.scale(20)))

        self.right_eye_label = tk.Label(
            self.right_eye_frame,
            text="👁️",
            font=('Arial', self.scale_font(100)),
            fg=self.theme.header,
            bg=self.theme.window_bg,
            cursor="hand2"
        )
        self.right_eye_label.pack(expand=True, fill=tk.BOTH, padx=(self.scale(5), self.scale(5)), pady=(self.scale(5), self.scale(5)))
        # Привязка событий мыши для перетаскивания изображения
        self.right_eye_label.bind("<Button-1>", lambda event, arg='right': self.start_drag(event, arg))
        self.right_eye_label.bind("<B1-Motion>", lambda event, arg='right': self.drag(event, arg))
        self.right_eye_label.bind("<ButtonRelease-1>", lambda event, arg='right': self.stop_drag(event, arg))
        # Привязка колесика мыши для масштабирования (Windows и Linux)
        self.right_eye_label.bind("<MouseWheel>", lambda event, arg='left': self.on_mousewheel(event, arg))
        # Linux: Button-4 (вверх) и Button-5 (вниз)
        self.right_eye_label.bind("<Button-4>", lambda event, arg='left': self.on_mousewheel_linux_up(event, arg))
        self.right_eye_label.bind("<Button-5>", lambda event, arg='left': self.on_mousewheel_linux_down(event, arg))

        # ----------------------------слайдер зума----------------------------------------------------------------------
        self.ZOOM_PANEL = tk.Frame(images_frame, bg=self.theme.window_bg, relief=tk.SUNKEN, width=self.scale(30), bd=3)
        self.ZOOM_PANEL.grid(row=0, column=1, sticky='ns', padx=0, pady=(self.scale(20), self.scale(20)), ipady=0)
        self.BTN_ZOOM_PLUS = tk.Button(self.ZOOM_PANEL, bg=self.theme.header, border=0,
                                       font=('Arial', self.scale(14), 'bold'), text="➕", image=self.pixel,
                                       command=self.zoom_in, relief=tk.RAISED, height=self.scale(30), width=self.scale(30), fg=self.theme.header_text, compound="c")
        self.BTN_ZOOM_PLUS.pack(anchor='n', side='top', fill='y', expand=False, padx=self.scale(5), pady=self.scale(5))
        # Фрейм для ползунка и метки значения
        zoom_slider_frame = tk.Frame(self.ZOOM_PANEL, bg=self.theme.window_bg)
        zoom_slider_frame.pack(side='top', fill='y', expand=True, padx=(self.scale(10), self.scale(10)), pady=(0, 0))
        # Метка для отображения значения масштаба (сверху от ползунка)
        self.ZOOM_LABEL = tk.Label(zoom_slider_frame, text=f'{self.scale_factor:.2f}x', bg=self.theme.window_bg, fg=self.theme.header, font=('Arial', self.scale(10), 'bold'))
        self.ZOOM_LABEL.pack(side='top', fill='x', expand=False, pady=(5, 0))
        # Ползунок с обратным направлением (снизу вверх)
        # value=5 соответствует масштабу 1.0 (внизу ползунка)
        self.SCALE_ZOOM = ttk.Scale(zoom_slider_frame, orient='vertical', from_=1.0, to=5.0, value=5, command=self.on_zoom_scale_changed)
        self.SCALE_ZOOM.pack(anchor='center', side='top', fill='y', expand=True, padx=(0, 0), pady=(0, 0))
        self.BTN_ZOOM_MINUS = tk.Button(self.ZOOM_PANEL, bg=self.theme.header, border=0,
                                        font=('Arial', self.scale(14), 'bold'), text="➖", image=self.pixel,
                                        command=self.zoom_out, relief=tk.RAISED, height=self.scale(60) // 2,
                                        width=self.scale(60) // 2, fg=self.theme.header_text, compound="c")
        self.BTN_ZOOM_MINUS.pack(anchor='s', side='bottom', fill='y', expand=False, padx=(10, 10), pady=(10, 10), ipady=0)
        self.ZOOM_PANEL.update()
        # Начальная синхронизация ползунка и метки с текущим масштабом
        try:
            self.SCALE_ZOOM.set(6.0 - float(self.scale_factor))
            self.update_zoom_label()
        except Exception:
            pass


        # Фрейм для левого глаза
        self.left_eye_frame = tk.LabelFrame(
            images_frame,
            text=" 👁 ЛЕВЫЙ ГЛАЗ (OS) ",
            font=('Arial', self.scale_font(14), 'bold'),
            fg=self.theme.header_text,
            bg=self.theme.active,
            relief=tk.RAISED,
            bd=2
        )
        self.left_eye_frame.grid(row=0, column=2, sticky='nsew', padx=(self.scale(10), self.scale(20)), pady=(self.scale(10), self.scale(20)))
        
        self.left_eye_label = tk.Label(
            self.left_eye_frame,
            text="👁️",
            font=('Arial', self.scale_font(100)),
            fg=self.theme.header,
            bg=self.theme.window_bg,
            cursor="hand2"
        )
        self.left_eye_label.pack(expand=True, fill=tk.BOTH, padx=(self.scale(5), self.scale(5)), pady=(self.scale(5), self.scale(5)))
        # Привязка событий мыши для перетаскивания изображения
        self.left_eye_label.bind("<Button-1>", lambda event, arg='left': self.start_drag(event, arg))
        self.left_eye_label.bind("<B1-Motion>", lambda event, arg='left': self.drag(event, arg))
        self.left_eye_label.bind("<ButtonRelease-1>", lambda event, arg='left': self.stop_drag(event, arg))
        # Привязка колесика мыши для масштабирования (Windows и Linux)
        self.left_eye_label.bind("<MouseWheel>", lambda event, arg='left': self.on_mousewheel(event, arg))
        # Linux: Button-4 (вверх) и Button-5 (вниз)
        self.left_eye_label.bind("<Button-4>", lambda event, arg='left': self.on_mousewheel_linux_up(event, arg))
        self.left_eye_label.bind("<Button-5>", lambda event, arg='left': self.on_mousewheel_linux_down(event, arg))

        
        # Canvas с прокруткой для контента (оставшиеся 50% высоты)
        canvas_frame = tk.Frame(paned, bg=self.theme.active)
        paned.add(canvas_frame, minsize=self.scale(200))
        
        # Сохраняем ссылку на paned для настройки разделения 50/50
        self.paned = paned

        canvas = tk.Canvas(
            canvas_frame,
            bg=self.theme.active,
            highlightthickness=0
        )
        scrollbar = ttk.Scrollbar(
            canvas_frame,
            orient="vertical",
            command=canvas.yview
        )
        scrollable_frame = tk.Frame(canvas, bg=self.theme.active)
        
        # Сохраняем ссылки для обновления ширины
        self.canvas = canvas
        self.scrollable_frame = scrollable_frame
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        # Создаем окно в канвасе с настройкой ширины
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        # Функция для обновления ширины scrollable_frame при изменении размера канваса
        def update_scrollable_frame_width(event=None):
            canvas_width = canvas.winfo_width()
            if canvas_width > 1:  # Избегаем деления на ноль
                canvas.itemconfig(canvas_window, width=canvas_width)
        
        canvas.bind('<Configure>', update_scrollable_frame_width)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Упаковка: canvas слева (занимает все свободное место), scrollbar справа от canvas, button_frame справа от scrollbar
        canvas.pack(side="left", fill="both", expand=True, padx=(self.scale(20), self.scale(10)) ,pady=(self.scale(0),  self.scale(20)))
        scrollbar.pack(side="left", fill="y", padx=(0, 0), pady=(0, 20))
        
        # Привязка прокрутки колесиком мыши (Windows)
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Привязка прокрутки для Linux (Button-4 и Button-5)
        def _on_mousewheel_linux_up(event):
            canvas.yview_scroll(-1, "units")
        def _on_mousewheel_linux_down(event):
            canvas.yview_scroll(1, "units")
        canvas.bind_all("<Button-4>", _on_mousewheel_linux_up)
        canvas.bind_all("<Button-5>", _on_mousewheel_linux_down)
        
        # Контент
        self.content_frame = scrollable_frame
        
        # Создание разделов
        self._create_section_structures_around_eye()
        self._create_section_eyeball_position()
        self._create_section_anterior_segment()
        self._create_section_sclera()
        self._create_section_cornea()
        self._create_section_anterior_chamber()
        self._create_section_iris()
        
        # Кнопки управления (справа от scrollbar)
        self._create_control_buttons(canvas_frame)
        
        # Настройка разделения PanedWindow на 50/50 после отрисовки
        self.root.after(100, self._set_paned_50_50)

    # -------------------------- МЕТОДЫ ДЛЯ МАСШТАБИРОВАНИЯ ------------------------------------------------------------

    def show_imgs(self):
        """Обновляет отображение изображений с учетом масштаба и смещений."""
        try:
            # Проверяем, что виджеты созданы и имеют размеры
            if not hasattr(self, 'right_eye_label') or not hasattr(self, 'left_eye_label'):
                return
            
            _width = self.right_eye_label.winfo_width()
            _height = self.right_eye_label.winfo_height()
            
            # Если виджеты еще не отрисованы, откладываем вызов
            if _width <= 1 or _height <= 1:
                self.root.after(50, self.show_imgs)
                return
            
            _frame_r = self.frame_r.copy()
            _frame_l = self.frame_l.copy()
            
            # При масштабе 1.0 изображение просто вписывается в размер фрейма
            if self.scale_factor <= 1.0:
                _img_r = ImgProcessor.resize_aspect(_frame_r, (_width, _height), self.theme.header_dec)
                _img_l = ImgProcessor.resize_aspect(_frame_l, (_width, _height), self.theme.header_dec)
            else:
                # При масштабе > 1.0 масштабируем и обрезаем
                _w = int(_width * self.scale_factor)
                _h = int(_height * self.scale_factor)
                _img_r = ImgProcessor.resize_aspect(_frame_r, (_w, _h), self.theme.header_dec)
                _img_l = ImgProcessor.resize_aspect(_frame_l, (_w, _h), self.theme.header_dec)
                # Вычисляем координаты обрезки с учетом смещений
                x = int(((_w - _width) / 2) - self.offset_x)
                y = int(((_h - _height) / 2) - self.offset_y)
                _img_r = ImgProcessor.crop_image(_img_r, x, y, _width, _height)
                _img_l = ImgProcessor.crop_image(_img_l, x, y, _width, _height)

            img_r = ImgProcessor.cv2_to_tk(_img_r)
            img_l = ImgProcessor.cv2_to_tk(_img_l)

            self.right_eye_label.configure(background=self.theme.header, image=img_r, text='')
            self.right_eye_label.image = img_r
            self.left_eye_label.configure(background=self.theme.header, image=img_l, text='')
            self.left_eye_label.image = img_l
        except Exception as e:
            print(f"Ошибка в show_imgs: {e}")



    def start_drag(self, event, eye):
        """Начинает перетаскивание"""
        if self.scale_factor > 1.0:  # Перетаскивание только при увеличении
            self.is_dragging = True
            self.drag_start_x = event.x
            self.drag_start_y = event.y
            # Меняем курсор на «сжатую руку» для соответствующего глаза
            try:
                if eye == 'left' and hasattr(self, 'left_eye_label'):
                    self.left_eye_label.config(cursor="fleur")
                elif eye == 'right' and hasattr(self, 'right_eye_label'):
                    self.right_eye_label.config(cursor="fleur")
            except Exception:
                pass

    def drag(self, event, eye):
        """Обрабатывает перетаскивание"""
        if self.is_dragging and self.scale_factor > 1.0:
            dx = event.x - self.drag_start_x
            dy = event.y - self.drag_start_y

            self.offset_x += dx
            self.offset_y += dy

            # Ограничиваем смещения в допустимых границах
            self._clamp_offsets()

            self.drag_start_x = event.x
            self.drag_start_y = event.y
            
            # Обновляем отображение изображений
            self.show_imgs()

    def stop_drag(self, event, eye):
        """Завершает перетаскивание"""
        self.is_dragging = False
        # Возвращаем курсор «рука» для обоих глаз
        try:
            if hasattr(self, 'left_eye_label'):
                self.left_eye_label.config(cursor="hand2")
            if hasattr(self, 'right_eye_label'):
                self.right_eye_label.config(cursor="hand2")
        except Exception:
            pass
        print(
            f'*** [stop_drag]: scale_factor={self.scale_factor} | offset_x={self.offset_x} | offset_y={self.offset_y} ***')

    def on_mousewheel(self, event, eye):
        """Обрабатывает колесико мыши для масштабирования (Windows)"""
        # Windows: event.delta (положительное вверх, отрицательное вниз)
        if hasattr(event, 'delta'):
            if event.delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()
        # Останавливаем дальнейшую обработку события (чтобы не прокручивался нижний canvas)
        return "break"

    def on_mousewheel_linux_up(self, event, eye):
        """Обрабатывает прокрутку вверх на Linux (Button-4)"""
        self.zoom_in()
        # Останавливаем дальнейшую обработку события (чтобы не прокручивался нижний canvas)
        return "break"

    def on_mousewheel_linux_down(self, event, eye):
        """Обрабатывает прокрутку вниз на Linux (Button-5)"""
        self.zoom_out()
        # Останавливаем дальнейшую обработку события (чтобы не прокручивался нижний canvas)
        return "break"

    def update_zoom_label(self):
        """Обновляет метку значения масштаба"""
        if hasattr(self, 'ZOOM_LABEL'):
            self.ZOOM_LABEL.config(text=f'{self.scale_factor:.2f}x')

    def on_zoom_scale_changed(self, value):
        """Обработчик изменения ползунка масштаба (обратное направление)"""
        try:
            # Конвертируем обратное значение ползунка в нормальный масштаб
            # Ползунок: 5.0 (внизу) = масштаб 1.0, 1.0 (вверху) = масштаб 5.0
            slider_value = float(value)
            prev_max_x, prev_max_y = self._get_max_offsets()
            # Обратная линейная зависимость: scale = 6 - slider (1..5 -> 5..1)
            self.scale_factor = max(1.0, min(5.0, 6.0 - slider_value))
            # Пересчитываем смещения пропорционально доступным границам
            self._rescale_and_clamp_offsets(prev_max_x, prev_max_y)
            self.update_zoom_label()
            # Обновляем отображение изображений
            self.show_imgs()
        except:
            pass

    def zoom_in(self):
        """Увеличивает масштаб"""
        if self.scale_factor < 4.9:
            prev_max_x, prev_max_y = self._get_max_offsets()
            self.scale_factor = min(5.0, self.scale_factor * 1.1)
            self._rescale_and_clamp_offsets(prev_max_x, prev_max_y)
            # Обновляем ползунок и метку (конвертируем в обратное значение)
            if hasattr(self, 'SCALE_ZOOM'):
                # slider = 6 - scale
                slider_value = 6.0 - self.scale_factor
                self.SCALE_ZOOM.set(slider_value)
            self.update_zoom_label()
            # Обновляем отображение изображений
            self.show_imgs()
            print(
                f'*** [zoom_in]: scale_factor={self.scale_factor} | offset_x={self.offset_x} | offset_y={self.offset_y} ***')

    def zoom_out(self):
        """Уменьшает масштаб"""
        if self.scale_factor > 1.0:
            prev_max_x, prev_max_y = self._get_max_offsets()
            self.scale_factor = max(1.0, self.scale_factor / 1.1)
            self._rescale_and_clamp_offsets(prev_max_x, prev_max_y)
            # Обновляем ползунок и метку (конвертируем в обратное значение)
            if hasattr(self, 'SCALE_ZOOM'):
                # slider = 6 - scale
                slider_value = 6.0 - self.scale_factor
                self.SCALE_ZOOM.set(slider_value)
            self.update_zoom_label()
            # Обновляем отображение изображений
            self.show_imgs()
            print(
                f'*** [zoom_out]: scale_factor={self.scale_factor} | offset_x={self.offset_x} | offset_y={self.offset_y} ***')

    # -------------------------- ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ДЛЯ ПАНОРАМИРОВАНИЯ/МАСШТАБА -----------------------------------
    def _get_panel_size(self):
        try:
            w = int(self.right_eye_label.winfo_width())
            h = int(self.right_eye_label.winfo_height())
            # На ранней инициализации могут быть нули
            if w <= 0 or h <= 0:
                w, h = 800, 600
            return w, h
        except Exception:
            return 800, 600

    def _get_max_offsets(self):
        """Возвращает максимально допустимые смещения по X/Y при текущем масштабе."""
        panel_w, panel_h = self._get_panel_size()
        if self.scale_factor <= 1.0:
            return 0, 0
        margin_x = int((panel_w * (self.scale_factor - 1.0)) / 2.0)
        margin_y = int((panel_h * (self.scale_factor - 1.0)) / 2.0)
        return margin_x, margin_y

    def _clamp_offsets(self):
        max_x, max_y = self._get_max_offsets()
        if max_x == 0 and max_y == 0:
            self.offset_x = 0
            self.offset_y = 0
            return
        if self.offset_x > max_x:
            self.offset_x = max_x
        if self.offset_x < -max_x:
            self.offset_x = -max_x
        if self.offset_y > max_y:
            self.offset_y = max_y
        if self.offset_y < -max_y:
            self.offset_y = -max_y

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




    def _set_paned_50_50(self):
        """Устанавливает разделение PanedWindow на 50/50."""
        try:
            if hasattr(self, 'paned'):
                self.paned.update_idletasks()
                total_height = self.paned.winfo_height()
                if total_height > 100:  # Минимальная высота для работы
                    # Устанавливаем sash на 50% высоты (для вертикального PanedWindow)
                    sash_position = total_height // 2
                    # sash_place(index, x, y) - для вертикального x=0, y=позиция
                    self.paned.sash_place(0, 0, sash_position)
                    # Обновляем отображение изображений после установки размеров
                    self.root.after(50, self.show_imgs)
        except Exception as e:
            # Повторяем попытку через некоторое время, если окно еще не полностью отрисовано
            self.root.after(200, self._set_paned_50_50)

    def _update_wraplength(self, parent, labels):
        """Обновление wraplength для всех labels при изменении размера."""
        parent.update_idletasks()
        # Используем ширину scrollable_frame, если доступна, иначе ширину родительского фрейма
        if hasattr(self, 'scrollable_frame') and self.scrollable_frame.winfo_width() > 100:
            parent_width = self.scrollable_frame.winfo_width()
        else:
            parent_width = parent.winfo_width()
        
        if parent_width > 100:
            # Вычитаем отступы, размер радиокнопки и дополнительные отступы
            wraplength = parent_width - self.scale(60)
            for label in labels:
                label.config(wraplength=wraplength)

    def _create_radio_group(self, parent, section_name, param_name, options, row_start=0):
        """Создание группы RadioButton с переносом текста."""
        # Используем специальное значение, которое не совпадает ни с одним option,
        # чтобы визуально ни одна радиокнопка не была выбрана при открытии окна.
        var = tk.StringVar(value="__none__")
        self.values[f"{section_name}_{param_name}"] = var
        
        # Получаем ширину scrollable_frame для расчета wraplength, если доступна
        parent.update_idletasks()
        if hasattr(self, 'scrollable_frame') and self.scrollable_frame.winfo_width() > 100:
            parent_width = self.scrollable_frame.winfo_width()
        else:
            parent_width = parent.winfo_width()
        
        if parent_width < 100:  # Если еще не отрисован, используем примерную ширину
            parent_width = self.scale(600)
        
        # Вычитаем отступы и размер радиокнопки
        wraplength = parent_width - self.scale(60)
        
        labels_list = []  # Список для хранения всех labels для обновления wraplength
        
        radio_buttons = []
        for i, option in enumerate(options):
            # Создаем фрейм для радиокнопки и текста
            rb_frame = tk.Frame(parent, bg=self.theme.window_bg)
            rb_frame.grid(row=row_start + i, column=0, columnspan=2, sticky='ew', padx=(self.scale(20), self.scale(20)), pady=self.scale(2))
            
            # Настраиваем веса колонок для правильного растяжения
            rb_frame.columnconfigure(1, weight=1)
            
            # Радиокнопка без текста
            rb = tk.Radiobutton(
                rb_frame,
                variable=var,
                value=option,
                bg=self.theme.window_bg,
                activebackground=self.theme.window_bg,
                selectcolor=self.theme.window_bg,
                command=lambda v=option: var.set(v)
            )
            rb.grid(row=0, column=0, sticky='w', padx=(0, self.scale(5)))
            
            # Label с текстом и переносом
            text_label = tk.Label(
                rb_frame,
                text=option,
                bg=self.theme.window_bg,
                fg=self.theme.header,
                font=('Arial', self.scale_font(14)),
                anchor='w',
                justify='left',
                wraplength=wraplength
            )
            text_label.grid(row=0, column=1, sticky='ew')
            labels_list.append(text_label)
            
            # Привязываем клик по тексту к радиокнопке
            text_label.bind("<Button-1>", lambda e, v=option: var.set(v))
            text_label.config(cursor="hand2")
            
            radio_buttons.append((rb, text_label))
        
        # Привязываем обновление wraplength при изменении размера родительского фрейма
        def on_configure(event):
            self._update_wraplength(parent, labels_list)
        
        parent.bind("<Configure>", on_configure)
        
        return var, radio_buttons

    def _create_entry_field(self, parent, section_name, param_name, label_text, row, width=30):
        """Создание поля ввода Entry."""
        label = tk.Label(
            parent,
            text=label_text,
            bg=self.theme.window_bg,
            fg=self.theme.header,
            font=('Arial', self.scale_font(14)),
            anchor='w'
        )
        label.grid(row=row, column=0, sticky='w', padx=(self.scale(20), self.scale(10)), pady=self.scale(5))
        
        entry = tk.Entry(
            parent,
            width=width,
            bg=self.theme.window_bg,
            fg=self.theme.header,
            font=('Arial', self.scale_font(14)),
            relief=tk.SOLID,
            bd=1
        )
        entry.grid(row=row, column=1, sticky='ew', padx=(0, self.scale(20)), pady=self.scale(5))
        
        self.values[f"{section_name}_{param_name}"] = entry
        return entry

    def _create_section_frame(self, parent, title):
        """Создание фрейма для раздела."""
        section = tk.LabelFrame(
            parent,
            text=title,
            font=('Arial', self.scale_font(14), 'bold'),
            fg=self.theme.header_text,
            bg=self.theme.active,
            relief=tk.RAISED,
            bd=2
        )
        section.pack(fill=tk.X, expand=True, padx=self.scale(0), pady=self.scale(10))

        section_frame = tk.Frame(section, bg=self.theme.window_bg)
        section_frame.pack(fill=tk.X, expand=True, padx=self.scale(5), pady=(self.scale(10), self.scale(5)))
        return section_frame

    def _create_subsection_frame(self, parent, title):
        """Создание фрейма для подраздела."""
        subsection_frame = tk.LabelFrame(
            parent,
            text=title,
            font=('Arial', self.scale_font(12), 'bold'),
            fg=self.theme.header,
            bg=self.theme.window_bg,
            relief=tk.FLAT,
            bd=1
        )
        subsection_frame.pack(fill=tk.X, expand=True, padx=self.scale(10), pady=self.scale(10))
        # Настройка весов колонок для правильного выравнивания
        subsection_frame.columnconfigure(0, weight=0)
        subsection_frame.columnconfigure(1, weight=1)
        return subsection_frame

    def _create_section_structures_around_eye(self):
        """Создание раздела: СОСТОЯНИЕ СТРУКТУР ОКРУЖАЮЩИХ ГЛАЗ."""
        section = self._create_section_frame(
            self.content_frame,
            "СОСТОЯНИЕ СТРУКТУР ОКРУЖАЮЩИХ ГЛАЗ"
        )
        
        # НАДБРОВНАЯ ОБЛАСТЬ
        subsection = self._create_subsection_frame(section, "НАДБРОВНАЯ ОБЛАСТЬ")
        self._create_radio_group(
            subsection, "supraorbital", "state",
            ["Не изменена", "Имеются изменения (какие)"],
            row_start=0
        )
        self._create_entry_field(
            subsection, "supraorbital", "changes",
            "Изменения:", row=2, width=40
        )
        
        # СОСТОЯНИЕ ВЕК
        subsection = self._create_subsection_frame(section, "СОСТОЯНИЕ ВЕК")
        self._create_radio_group(
            subsection, "eyelids", "state",
            [
                "Правильное положение век",
                "Лагофтальм (lagophthalmus), или «заячий глаз», несмыкание век, зияние глазной щели, наблюдающееся при параличе п. facialis",
                "Птоз (ptosis) — опущение верхнего века, отмечающееся при поражении п. oculomotorius и синдроме Горнера",
                "Широкая глазная щель, наблюдающаяся при раздражении симпатического нерва и базедовой болезни",
                "Сужение глазной щели - спастический блефароспазм, который возникает при воспалении конъюнктивы и роговицы",
                "Энтропион - выворот века, чаще нижнего; может быть старческим вследствие атонии круговой мышцы глаза, паралитическим после паралича n. facialis, рубцовым при тракционных воздействиях после ожогов и травм и, наконец, спастическим - в тех случаях, когда блефароспазм сочетается с выраженным отёком конъюнктивы",
                "Эктропион — заворот века; бывает старческим, когда при атрофии ретробульбарной клетчатки и некотором западении глазных яблок возникает спазм риолановой мышцы, прижимающей край века к поверхности глазного яблока; рубцовым, при котором рубцы, располагающиеся со стороны конъюнктивы тянут веко кнутри, и спастическим",
                "Колобома век - врождённый дефект век в виде треугольника; опасный, когда роговица во время сна остаётся неприкрытой, может высыхать и деэпителизироваться, что в случае присоединения вторичной инфекции может привести к развитию тяжёлых заболеваний (язва роговой оболочки)"
            ],
            row_start=0
        )
        
        # РАЗМЕРЫ ГЛАЗНОЙ ЩЕЛИ
        subsection = self._create_subsection_frame(section, "РАЗМЕРЫ ГЛАЗНОЙ ЩЕЛИ")
        self._create_entry_field(
            subsection, "palpebral_fissure", "width",
            "Ширина (мм):", row=0, width=15
        )
        self._create_entry_field(
            subsection, "palpebral_fissure", "length",
            "Длина (мм):", row=1, width=15
        )
        
        # РОСТ РЕСНИЦ
        subsection = self._create_subsection_frame(section, "РОСТ РЕСНИЦ")
        self._create_radio_group(
            subsection, "eyelashes", "growth",
            ["Правильный рост", "Неправильный рост"],
            row_start=0
        )
        self._create_radio_group(
            subsection, "eyelashes", "quantity",
            ["Нормальное количество ресниц", "Уменьшенное количество или даже облысение (madarosis)"],
            row_start=2
        )
        
        # ПОДВИЖНОСТЬ
        subsection = self._create_subsection_frame(section, "ПОДВИЖНОСТЬ")
        self._create_radio_group(
            subsection, "mobility", "state",
            ["В норме", "Ограничена"],
            row_start=0
        )
        
        # СОСТОЯНИЕ КОЖНОГО ПОКРОВА ВЕК
        subsection = self._create_subsection_frame(section, "СОСТОЯНИЕ КОЖНОГО ПОКРОВА ВЕК")
        self._create_radio_group(
            subsection, "eyelid_skin", "state",
            [
                "В норме. Кожа век тонкая, нежная, под ней расположена рыхлая подкожная клетчатка",
                "Двусторонние отёки кожи век, кожа век светлая (при общих заболеваниях (болезнях почек и сердечно-сосудистой системы) и аллергическом отёке Квинке)",
                "Цвет кожи век от розового до ярко-красного (при воспалительных процессах)",
                "Усиление пигментации (во время беременности, при базедовой болезни и болезни Аддисона)",
                "Уменьшение пигментации (при альбинизме)"
            ],
            row_start=0
        )
        
        # ИНТЕРМАРГИНАЛЬНОЕ ПРОСТРАНСТВО
        subsection = self._create_subsection_frame(section, "ИНТЕРМАРГИНАЛЬНОЕ ПРОСТРАНСТВО")
        self._create_radio_group(
            subsection, "intermarginal", "state",
            [
                "В норме",
                "Ресничный край гиперемирован",
                "Ресничный край покрыт чешуйками или корочками, после удаления которых могут обнаруживаться кровоточащие язвочки"
            ],
            row_start=0
        )
        
        # НАЛИЧИЕ НОВООБРАЗОВАНИЙ
        subsection = self._create_subsection_frame(section, "НАЛИЧИЕ НОВООБРАЗОВАНИЙ")
        self._create_radio_group(
            subsection, "neoplasms", "presence",
            ["Имеются", "Отсутствуют"],
            row_start=0
        )
        
        # ТРАВМАТИЧЕСКИЕ ПОВРЕЖДЕНИЯ
        subsection = self._create_subsection_frame(section, "ТРАВМАТИЧЕСКИЕ ПОВРЕЖДЕНИЯ")
        self._create_radio_group(
            subsection, "trauma", "presence",
            ["Имеются", "Отсутствуют"],
            row_start=0
        )

    def _create_section_eyeball_position(self):
        """Создание раздела: ПОЛОЖЕНИЕ ГЛАЗНОГО ЯБЛОКА В ОРБИТЕ."""
        section = self._create_section_frame(
            self.content_frame,
            "ПОЛОЖЕНИЕ ГЛАЗНОГО ЯБЛОКА В ОРБИТЕ"
        )
        
        # ВЫСТОЯНИЕ
        subsection = self._create_subsection_frame(section, "ВЫСТОЯНИЕ")
        self._create_radio_group(
            subsection, "protrusion", "state",
            ["Экзофтальм (выстояние глаза кпереди)", "Энофтальм (западение глазного яблока)"],
            row_start=0
        )
        
        # БОКОВЫЕ СМЕЩЕНИЯ ГЛАЗНОГО ЯБЛОКА
        subsection = self._create_subsection_frame(section, "БОКОВЫЕ СМЕЩЕНИЯ ГЛАЗНОГО ЯБЛОКА")
        self._create_radio_group(
            subsection, "lateral_displacement", "direction",
            ["Наружу", "Внутрь", "Вниз", "Вверх"],
            row_start=0
        )

    def _create_section_anterior_segment(self):
        """Создание раздела: ИССЛЕДОВАНИЕ ПЕРЕДНЕГО ОТДЕЛА ГЛАЗА."""
        section = self._create_section_frame(
            self.content_frame,
            "ИССЛЕДОВАНИЕ ПЕРЕДНЕГО ОТДЕЛА ГЛАЗА"
        )
        
        # КОНЬЮНКТИВАЛЬНАЯ ИНЪЕКЦИЯ
        subsection = self._create_subsection_frame(section, "КОНЬЮНКТИВАЛЬНАЯ ИНЪЕКЦИЯ")
        self._create_radio_group(
            subsection, "conjunctival_injection", "presence",
            ["Отсутствует", "Имеется"],
            row_start=0
        )
        
        # ОТДЕЛЯЕМОЕ
        subsection = self._create_subsection_frame(section, "ОТДЕЛЯЕМОЕ")
        self._create_radio_group(
            subsection, "discharge", "presence",
            ["Отсутствует", "Имеется"],
            row_start=0
        )

    def _create_section_sclera(self):
        """Создание раздела: ИССЛЕДОВАНИЕ СКЛЕРЫ."""
        section = self._create_section_frame(
            self.content_frame,
            "ИССЛЕДОВАНИЕ СКЛЕРЫ"
        )
        
        # ИЗМЕНЕНИЯ СКЛЕРЫ
        subsection = self._create_subsection_frame(section, "ИЗМЕНЕНИЯ СКЛЕРЫ")
        self._create_radio_group(
            subsection, "sclera", "changes",
            ["Отсутствуют", "Имеются"],
            row_start=0
        )

    def _create_section_cornea(self):
        """Создание раздела: ИССЛЕДОВАНИЕ РОГОВОЙ ОБОЛОЧКИ."""
        section = self._create_section_frame(
            self.content_frame,
            "ИССЛЕДОВАНИЕ РОГОВОЙ ОБОЛОЧКИ"
        )
        
        # ВРАСТАНИЕ СОСУДОВ В РОГОВИЦУ
        subsection = self._create_subsection_frame(section, "ВРАСТАНИЕ СОСУДОВ В РОГОВИЦУ")
        self._create_radio_group(
            subsection, "cornea", "vascularization",
            ["Отсутствуют", "Имеются"],
            row_start=0
        )
        
        # ДЕФЕКТЫ ЭПИТЕЛИЯ РОГОВОЙ ОБОЛОЧКИ
        subsection = self._create_subsection_frame(section, "ДЕФЕКТЫ ЭПИТЕЛИЯ РОГОВОЙ ОБОЛОЧКИ")
        self._create_radio_group(
            subsection, "cornea", "epithelial_defects",
            ["Отсутствуют", "Имеются"],
            row_start=0
        )
        
        # ПОМУТНЕНИЯ
        subsection = self._create_subsection_frame(section, "ПОМУТНЕНИЯ")
        self._create_radio_group(
            subsection, "cornea", "opacities",
            [
                "Различной локализации, размера, формы и интенсивности",
                "В виде облачка (nubekula)",
                "Пятна (macula)",
                "Бельмо (leucoma)",
                "Отсутствуют"
            ],
            row_start=0
        )

    def _create_section_anterior_chamber(self):
        """Создание раздела: ИССЛЕДОВАНИЕ ПЕРЕДНЕЙ КАМЕРЫ ГЛАЗА."""
        section = self._create_section_frame(
            self.content_frame,
            "ИССЛЕДОВАНИЕ ПЕРЕДНЕЙ КАМЕРЫ ГЛАЗА"
        )
        
        # ГЛУБИНА ПЕРЕДНЕЙ КАМЕРЫ ГЛАЗА
        subsection = self._create_subsection_frame(section, "ГЛУБИНА ПЕРЕДНЕЙ КАМЕРЫ ГЛАЗА")
        self._create_radio_group(
            subsection, "anterior_chamber", "depth",
            [
                "Нормальная",
                "Уменьшение (при проникающих ранениях роговой оболочки, некоторых послеоперационных состояниях, остром приступе глаукомы)"
            ],
            row_start=0
        )
        
        # ВЛАГА ПЕРЕДНЕЙ КАМЕРЫ ГЛАЗА
        subsection = self._create_subsection_frame(section, "ВЛАГА ПЕРЕДНЕЙ КАМЕРЫ ГЛАЗА")
        self._create_radio_group(
            subsection, "anterior_chamber", "humor",
            [
                "Норма (в норме влага передней камеры прозрачная)",
                "Патология (при патологических процессах в ней может присутствовать кровь (гифема), экссудата вплоть до гнойного (гипопион))"
            ],
            row_start=0
        )

    def _create_section_iris(self):
        """Создание раздела: ИССЛЕДОВАНИЕ РАДУЖНОЙ ОБОЛОЧКИ."""
        section = self._create_section_frame(
            self.content_frame,
            "ИССЛЕДОВАНИЕ РАДУЖНОЙ ОБОЛОЧКИ"
        )
        
        # ИЗМЕНЕНИЯ РАДУЖНОЙ ОБОЛОЧКИ
        subsection = self._create_subsection_frame(section, "ИЗМЕНЕНИЯ РАДУЖНОЙ ОБОЛОЧКИ")
        self._create_radio_group(
            subsection, "iris", "changes",
            [
                "Не изменена",
                "Изменение цвета радужной оболочки одного из глаз анизохромия. Чаще всего это состояние врождённое, реже приобретённое",
                "Дефекты, чаще послеоперационные и посттравматические. Дефекты радужки называются колобомами",
                "Отрыв радужки у корня - циклодиализом. Они могут быть периферическими и полными. Полные колобомы бывают врождёнными и послеоперационными. Врождённые колобомы всегда направлены вниз на 6 ч с сохранением по её краю пигментной каймы, послеоперационные направлены на 12 ч, пигментная кайма сохранена только в области зрачка",
                "Дрожание радужки (иридодонез). Отмечают при афакии и подвывихе хрусталика. Особенно заметно при движении глаз"
            ],
            row_start=0
        )
        
        # СОСТОЯНИЕ ОКОЛОЗРАЧКОВОЙ ЗОНЫ
        subsection = self._create_subsection_frame(section, "СОСТОЯНИЕ ОКОЛОЗРАЧКОВОЙ ЗОНЫ")
        self._create_radio_group(
            subsection, "iris", "peripupillary_zone",
            ["Не изменена", "Эксфолиации"],
            row_start=0
        )

    def _create_control_buttons(self, parent):
        """Создание кнопок управления."""
        button_frame = tk.Frame(parent, bg=self.theme.active)
        button_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(self.scale(10), self.scale(20)), pady=self.scale(10))
        
        button_style = {
            'font': ('Arial', self.scale_font(18), 'bold'),
            'width': self.scale(200),
            'height': self.scale(50),
            'relief': tk.RAISED,
            'bd': 2,
            'cursor': 'hand2'
        }

        # Кнопка сохранения
        save_btn = tk.Button(
            button_frame,
            text="💾 Сохранить",
            image=self.pixel,
            command=self.save_data,
            bg=self.theme.info,
            fg=self.theme.header_text,
            activebackground='#1976D2',
            compound = "c",
            **button_style
        )
        save_btn.pack(side=tk.TOP, padx=self.scale(5), pady=self.scale(10))
        
        # Кнопка очистки
        clear_btn = tk.Button(
            button_frame,
            text="🗑 Очистить",
            image=self.pixel,
            command=self.clear_data,
            bg='#9C27B0',
            fg='white',
            activebackground='#F57C00',
            compound="c",
            **button_style
        )
        clear_btn.pack(side=tk.TOP, padx=self.scale(5), pady=self.scale(10))
        
        # Кнопка загрузки
        load_btn = tk.Button(
            button_frame,
            text="📂 Загрузить",
            image=self.pixel,
            command=self.load_data,
            bg='#FF9800',
            fg='white',
            activebackground='#7B1FA2',
            compound="c",
            **button_style
        )
        load_btn.pack(side=tk.TOP, padx=self.scale(5), pady=self.scale(10))

        # Кнопка закрыть окно
        close_btn = tk.Button(
            button_frame,
            text="❌ Закрыть",
            image=self.pixel,
            command=self.close_window,
            bg=self.theme.danger,
            fg='white',
            activebackground='#7B1FA2',
            compound="c",
            **button_style
        )
        close_btn.pack(side=tk.TOP, padx=self.scale(5), pady=self.scale(10))

    def _get_readable_field_name(self, key):
        """Преобразует ключ поля в читаемое название."""
        # Словарь для преобразования ключей в читаемые названия
        field_names = {
            "supraorbital_state": "Надбровная область - Состояние",
            "eyelids_state": "Состояние век",
            "eyelashes_growth": "Рост ресниц",
            "eyelashes_quantity": "Количество ресниц",
            "mobility_state": "Подвижность",
            "eyelid_skin_state": "Состояние кожного покрова век",
            "intermarginal_state": "Интермаргинальное пространство",
            "neoplasms_presence": "Наличие новообразований",
            "trauma_presence": "Травматические повреждения",
            "protrusion_state": "Выстояние",
            "lateral_displacement_direction": "Боковые смещения глазного яблока",
            "conjunctival_injection_presence": "Конъюнктивальная инъекция",
            "discharge_presence": "Отделяемое",
            "sclera_changes": "Изменения склеры",
            "cornea_vascularization": "Врастание сосудов в роговицу",
            "cornea_epithelial_defects": "Дефекты эпителия роговой оболочки",
            "cornea_opacities": "Помутнения",
            "anterior_chamber_depth": "Глубина передней камеры глаза",
            "anterior_chamber_humor": "Влага передней камеры глаза",
            "iris_changes": "Изменения радужной оболочки",
            "iris_peripupillary_zone": "Состояние околозрачковой зоны"
        }
        
        # Если есть точное совпадение, используем его
        if key in field_names:
            return field_names[key]
        
        # Иначе преобразуем ключ в читаемый формат
        parts = key.split('_')
        if len(parts) >= 2:
            # Преобразуем части ключа в читаемый формат
            readable_parts = []
            for part in parts:
                # Заменяем некоторые известные части на русские эквиваленты
                replacements = {
                    "state": "Состояние",
                    "presence": "Наличие",
                    "growth": "Рост",
                    "quantity": "Количество",
                    "changes": "Изменения",
                    "direction": "Направление",
                    "depth": "Глубина",
                    "humor": "Влага",
                    "vascularization": "Врастание сосудов",
                    "epithelial_defects": "Дефекты эпителия",
                    "opacities": "Помутнения",
                    "peripupillary_zone": "Околозрачковая зона"
                }
                if part in replacements:
                    readable_parts.append(replacements[part])
                else:
                    readable_parts.append(part.capitalize())
            return " - ".join(readable_parts)
        else:
            return key.replace('_', ' ').title()

    def _check_all_radio_buttons_filled(self):
        """Проверка заполнения всех радиобаттонов."""
        unfilled_fields = []
        for key, widget in self.values.items():
            if isinstance(widget, tk.StringVar):
                value = widget.get()
                # "__none__" — специальное значение «ничего не выбрано»
                if (not value or value.strip() == "" or value == "__none__"):
                    field_name = self._get_readable_field_name(key)
                    unfilled_fields.append(field_name)
        return unfilled_fields

    def save_data(self):
        """Сохранение данных формы."""
        # Проверка заполнения всех радиобаттонов
        unfilled_fields = self._check_all_radio_buttons_filled()
        if unfilled_fields:
            fields_list = "\n".join(f"• {field}" for field in unfilled_fields)
            messagebox.showwarning(
                "Неполное заполнение формы",
                f"Пожалуйста, заполните все обязательные поля:\n\n{fields_list}\n\n"
                "Все радиобаттоны должны быть выбраны перед сохранением."
            )
            return
        
        data = {}
        for key, widget in self.values.items():
            if isinstance(widget, tk.StringVar):
                value = widget.get()
                # "__none__" не сохраняем как значение, интерпретируем как пустое
                data[key] = "" if value == "__none__" else value
            elif isinstance(widget, tk.Entry):
                data[key] = widget.get()
        
        # Здесь можно добавить логику сохранения в файл или БД
        if '__save_biomicroscopy_data' in self.commands:
            self.commands['__save_biomicroscopy_data'](data)
        else:
            print("Данные биомикроскопии:", data)

    def load_data(self):
        """Загрузка данных формы."""
        # Здесь можно добавить логику загрузки из файла или БД
        if '__load_biomicroscopy_data' in self.commands:
            data = self.commands['__load_biomicroscopy_data']()
            for key, value in data.items():
                if key in self.values:
                    widget = self.values[key]
                    if isinstance(widget, tk.StringVar):
                        # Пустое значение при загрузке трактуем как «ничего не выбрано»
                        widget.set("__none__" if (value is None or value == "") else value)
                    elif isinstance(widget, tk.Entry):
                        widget.delete(0, tk.END)
                        widget.insert(0, value)

    def clear_data(self):
        """Очистка всех полей формы."""
        # Показываем подтверждающее окно
        result = messagebox.askyesno(
            "Подтверждение очистки",
            "Вы уверены, что хотите очистить все значения?"
        )
        
        if result:  # Если пользователь нажал "Да"
            for key, widget in self.values.items():
                if isinstance(widget, tk.StringVar):
                    # Возвращаем состояние «ничего не выбрано»
                    widget.set("__none__")
                elif isinstance(widget, tk.Entry):
                    widget.delete(0, tk.END)

    def close_window(self):
        """Закрытие окна биомикроскопии."""
        try:
            # Освобождаем grab перед закрытием окна
            if hasattr(self.root, 'grab_release'):
                self.root.grab_release()
        except Exception:
            pass
        
        try:
            # Закрываем окно
            if self.root:
                self.root.destroy()
        except Exception:
            pass
