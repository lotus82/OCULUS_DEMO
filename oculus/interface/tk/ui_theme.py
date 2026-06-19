"""
Централизованное управление темой интерфейса OCULUS (Tkinter).

Включает:
- Цвета окна и базовых элементов
- Три типа кнопок: primary, secondary, default
- Цвета для состояний: normal, active (выбран), disabled
- Курсор для кнопок
- Текстовые метки кнопок (если потребуется централизованно управлять)
- Поддержка темной и светлой темы

Использование:
    from interface.tk.ui_theme import ui_theme
    ui_theme.style_button(button, kind="primary")
    ui_theme.update_state(button, kind="primary", enabled=True, active=False)
    ui_theme.update_by_flag(button, kind="secondary", flag_name="flag_demo")
    
    # Создание темы с выбором:
    ui_theme = UITheme(theme="light")  # или "dark"
"""

from dataclasses import dataclass
import tkinter as tk

@dataclass(frozen=True)
class ButtonPalette:
    bg: str
    fg: str
    active_bg: str
    active_fg: str
    disabled_bg: str
    disabled_fg: str


class UITheme:
    def __init__(self, theme: str = "light"):
        """
        Инициализация темы интерфейса.
        
        Args:
            theme: "dark" для темной темы (по умолчанию) или "light" для светлой медицинской темы
        """
        self.theme_name = theme
        self._init_theme(theme)

    def _init_theme(self, theme: str):
        """Инициализация цветов в зависимости от выбранной темы."""
        if theme == "light":
            self._init_light_theme()
        else:
            self._init_dark_theme()

    def _init_dark_theme(self):
        """Инициализация темной темы (оригинальная)."""
        # Цвета окна
        self.window_bg = "#1a1a1a"
        self.top_bg = "#dddddd"
        self.panel_bg = "#0a0a0a"
        self.text_info_fg = "#00ff88"
        self.header = "#0F172A"
        self.main = "#888888"
        self.header_text = "#00ff88"
        self.active = "#2BB673"
        self.danger = "#AF111C"
        self.info = "#007bff"

        # Курсоры
        self.button_cursor = "hand2"

        # Палитры для типов кнопок
        self.palettes = {
            "primary": ButtonPalette(
                bg="#2a2a2a", fg="#ffffff",
                active_bg="#3c6e71", active_fg="#ffffff",
                disabled_bg="#444444", disabled_fg="#888888",
            ),
            "secondary": ButtonPalette(
                bg="#2a2a2a", fg="#ffffff",
                active_bg="#5a7d9a", active_fg="#ffffff",
                disabled_bg="#3a3a3a", disabled_fg="#888888",
            ),
            "default": ButtonPalette(
                bg="#2a2a2a", fg="#ffffff",
                active_bg="#2f5d62", active_fg="#ffffff",
                disabled_bg="#2e2e2e", disabled_fg="#777777",
            ),
            "danger": ButtonPalette(
                bg="#AF111C", fg="#ffffff",  # Медицинский красный (цвет крови)
                active_bg="#AF111C", active_fg="#ffffff",  # Темно-зеленый при активации
                disabled_bg="#dee2e6", disabled_fg="#ced4da",  # Светло-серый
            ),
            "free": ButtonPalette(
                bg="#2BB673", fg="#ffffff",  # Медицинский зеленый
                active_bg="#2BB673", active_fg="#ffffff",  # Темно-зеленый при активации
                disabled_bg="#dee2e6", disabled_fg="#ced4da",  # Светло-серый
            ),
        }

        # Инициализация общих элементов (тексты кнопок одинаковы для всех тем)
        self._init_common_elements()

    def _init_light_theme(self):
        """Инициализация светлой медицинской темы (современный стиль)."""
        # Цвета окна - светлые тона для медицинского интерфейса
        self.window_bg = "#F7FAFC"  # Очень светлый серо-белый "#f8f9fa"
        self.top_bg = "#e9ecef"     # Светло-серый для верхней панели "#e9ecef"
        self.panel_bg = "#ffffff"    # Чистый белый для панелей видео "#ffffff"
        self.text_info_fg = "#007bff"  # Медицинский синий для информационного текста "#007bff"
        self.header = "#0F172A"
        self.main = "#6c757d"
        self.header_text = "#ffffff"
        self.active = "#2BB673"
        self.danger = "#AF111C"
        self.info = "#007bff"

        self.window_bg_dec = self.__convert_color_hex_to_dec(self.window_bg)  # Очень светлый серо-белый "#f8f9fa"
        self.top_bg_dec = self.__convert_color_hex_to_dec(self.top_bg)  # Светло-серый для верхней панели "#e9ecef"
        self.panel_bg_dec = self.__convert_color_hex_to_dec(self.panel_bg)  # Чистый белый для панелей видео "#ffffff"
        self.text_info_fg_dec = self.__convert_color_hex_to_dec(self.text_info_fg)  # Медицинский синий для информационного текста "#007bff"
        self.header_dec = self.__convert_color_hex_to_dec(self.header)
        self.main_dec = self.__convert_color_hex_to_dec(self.main)
        self.header_text_dec = self.__convert_color_hex_to_dec(self.header_text)

        # Курсоры
        self.button_cursor = "hand2"

        # Палитры для типов кнопок - современные медицинские цвета
        self.palettes = {
            "primary": ButtonPalette(
                bg="#007bff", fg="#ffffff",  # Медицинский синий
                active_bg="#007bff", active_fg="#ffffff",  # Более темный синий при активации
                disabled_bg="#6c757d", disabled_fg="#F7FAFC",  # Светло-серый для отключенных
            ),
            "secondary": ButtonPalette(
                bg="#6c757d", fg="#ffffff",  # Нейтральный серый
                active_bg="#6c757d", active_fg="#ffffff",  # Голубой при активации
                disabled_bg="#6c757d", disabled_fg="#F7FAFC",  # Очень светло-серый
            ),
            "default": ButtonPalette(
                bg="#28a745", fg="#ffffff",  # Медицинский зеленый
                active_bg="#28a745", active_fg="#ffffff",  # Темно-зеленый при активации
                disabled_bg="#6c757d", disabled_fg="#F7FAFC",  # Светло-серый
            ),
            "danger": ButtonPalette(
                bg="#AF111C", fg="#ffffff",  # Медицинский красный (цвет крови)
                active_bg="#AF111C", active_fg="#ffffff",  # Темно-зеленый при активации
                disabled_bg="#6c757d", disabled_fg="#F7FAFC",  # Светло-серый
            ),
            "free": ButtonPalette(
                bg="#2BB673", fg="#ffffff",  # Медицинский зеленый
                active_bg="#2BB673", active_fg="#ffffff",  # Темно-зеленый при активации
                disabled_bg="#6c757d", disabled_fg="#F7FAFC",  # Светло-серый
            ),
        }

        # Инициализация общих элементов (тексты кнопок одинаковы для всех тем)
        self._init_common_elements()

    def _init_common_elements(self):
        """Инициализация общих элементов для всех тем."""
        # Тексты кнопок (если нужно централизованно менять подписи)
        self.button_texts = {
            "login": "🔐", # 🔓 🔐 🔑 🔒
            "login_unlocked": "🔓",
            "demo": "📺",
            "manual": "✋",
            "inspections": "🔬",
            "settings": "⚙️",
            "exit": "🚪",
            "cam": "🎥",
            "redness": "🔴",
            "pupil": "👁",
            "nystagmus": "↔️",
            "odg": "👀",
            "break": "❌", # ❎ ❌ 🛑 ⛔ 🚫
            "manual_id": "👤",
            "accounting": "📜", # 📚 📖 📜 📰 💼 📦 🗃 🗄
            "dataset": "⛃" # 📼 ⛁ ⛃ 🛢 🛢️ 🗄️ 🗄
        }

    # Базовое применение палитры к кнопке (без учёта состояния)
    def style_button(self, btn, kind: str = "default"):
        palette = self.palettes.get(kind, self.palettes["default"])
        try:
            btn.configure(
                bg=palette.bg,
                fg=palette.fg,
                activebackground=palette.active_bg,
                activeforeground=palette.active_fg,
                disabledforeground=palette.disabled_fg,
                cursor=self.button_cursor,
                relief=tk.RAISED,
                overrelief=tk.RAISED,
            )
        except Exception:
            # На случай, если какой-то виджет не поддерживает атрибут
            pass

    # Обновление состояний цветов по enabled/active
    def update_state(self, btn, kind: str, enabled: bool, active: bool):
        palette = self.palettes.get(kind, self.palettes["default"])

        if not enabled:
            try:
                btn.configure(
                    state="disabled",
                    bg=palette.disabled_bg,
                    fg=palette.disabled_fg,
                    activebackground=palette.disabled_bg,
                    activeforeground=palette.disabled_fg,
                    relief=tk.RAISED,
                    overrelief=tk.RAISED,
                )
            except Exception:
                pass
            return

        # enabled = True
        try:
            btn.configure(state="normal")
        except Exception:
            pass

        if active:
            try:
                btn.configure(bg=palette.active_bg, fg=palette.active_fg, relief=tk.RAISED, overrelief=tk.RAISED)
            except Exception:
                pass
        else:
            try:
                btn.configure(bg=palette.bg, fg=palette.fg, relief=tk.RAISED, overrelief=tk.RAISED)
            except Exception:
                pass

    # Удобный метод: определяет active по getvar(flag_name) и enabled по state
    def update_by_flag(self, btn, kind: str, flag_name: str):
        try:
            state_str = str(btn["state"]).lower() if "state" in btn.keys() else "normal"
            enabled = state_str == "normal"
        except Exception:
            enabled = True
        try:
            active = bool(btn.getvar(flag_name))
        except Exception:
            active = False
        self.update_state(btn, kind=kind, enabled=enabled, active=active)

    def __convert_color_hex_to_dec(self, color_hex):
        """Преобразует HEX-строку цвета в кортеж десятичных RGB.

        Поддерживаются форматы:
        - "#RRGGBB" или "RRGGBB"
        - "#RGB" или "RGB" (короткая запись, каждый символ дублируется)

        Raises:
            ValueError: при некорректном типе/формате входных данных.
        """
        # Проверка типа
        if not isinstance(color_hex, str):
            raise ValueError("Ожидается строка с HEX-кодом цвета.")

        s = color_hex.strip()
        if not s:
            raise ValueError("Пустая строка недопустима для HEX-кода цвета.")

        # Убираем ведущий '#'
        if s.startswith('#'):
            s = s[1:]

        length = len(s)
        if length not in (3, 6):
            raise ValueError("HEX-код должен иметь длину 3 или 6 символов (без '#').")

        # Проверка допустимых символов
        allowed = set("0123456789abcdefABCDEF")
        if any(ch not in allowed for ch in s):
            raise ValueError("HEX-код содержит недопустимые символы. Разрешены 0-9, A-F.")

        # Преобразование короткой записи RGB -> RRGGBB
        if length == 3:
            s = ''.join(ch * 2 for ch in s)

        r = int(s[0:2], 16)
        g = int(s[2:4], 16)
        b = int(s[4:6], 16)
        return (b, r, g)

    def __convert_color_dec_to_hex(self, color_dec):
        """Преобразует кортеж/список RGB (0..255) в строку HEX формата "#RRGGBB".

        Args:
            color_dec: итерируемый объект из трёх целых чисел [R, G, B].

        Raises:
            ValueError: при некорректном типе/значениях.
        """
        # Базовая проверка контейнера и длины
        if not isinstance(color_dec, (tuple, list)):
            raise ValueError("Ожидается кортеж или список из трёх чисел для RGB.")
        if len(color_dec) != 3:
            raise ValueError("RGB должен состоять ровно из трёх компонентов.")

        r, g, b = color_dec

        # Проверка каждого компонента
        for name, v in (('R', r), ('G', g), ('B', b)):
            if isinstance(v, bool):
                # Исключаем bool как подтип int
                raise ValueError(f"Компонент {name} не должен быть логическим значением.")
            if not isinstance(v, int):
                raise ValueError(f"Компонент {name} должен быть целым числом.")
            if not (0 <= v <= 255):
                raise ValueError(f"Компонент {name} должен быть в диапазоне 0..255.")

        return f"#{r:02X}{g:02X}{b:02X}"


# Глобальный экземпляр темы
ui_theme = UITheme()


