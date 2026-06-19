"""
Класс для работы с PDF-файлами.
"""
import os
try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None
from PIL import Image
import io


class PdfViewer:

    # Создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return PdfViewer.instance

    def __init__(self, pdf_path: str):
        """
        Инициализация класса просмотрщика pdf-файлов.

        Args:
            pdf_path: Путь к PDF-файлу
        """
        if hasattr(self, '_initialized'):
            return
        
        if fitz is None:
            raise ImportError("PyMuPDF (fitz) не установлен. Установите его: pip install PyMuPDF")
        
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF-файл не найден: {pdf_path}")
        
        self.pdf_path = pdf_path
        self.doc = None
        self.page_count = 0
        self.current_page = 0
        
        self._load_pdf()
        self._initialized = True

    def _load_pdf(self):
        """Загружает PDF-документ."""
        try:
            self.doc = fitz.open(self.pdf_path)
            self.page_count = len(self.doc)
            self.current_page = 0
        except Exception as e:
            raise Exception(f"Ошибка при загрузке PDF: {e}")

    def get_page_count(self) -> int:
        """Возвращает количество страниц в PDF."""
        return self.page_count

    def get_current_page(self) -> int:
        """Возвращает номер текущей страницы (0-based)."""
        return self.current_page

    def set_page(self, page_num: int):
        """
        Устанавливает текущую страницу.

        Args:
            page_num: Номер страницы (0-based)
        """
        if 0 <= page_num < self.page_count:
            self.current_page = page_num
        else:
            raise ValueError(f"Номер страницы должен быть от 0 до {self.page_count - 1}")

    def get_page_image(self, page_num: int = None, zoom: float = 2.0) -> Image.Image:
        """
        Получает изображение страницы PDF.

        Args:
            page_num: Номер страницы (0-based). Если None, используется текущая страница.
            zoom: Коэффициент масштабирования (по умолчанию 2.0 для лучшего качества)

        Returns:
            PIL.Image: Изображение страницы
        """
        if self.doc is None:
            raise Exception("PDF-документ не загружен")
        
        if page_num is None:
            page_num = self.current_page
        
        if not (0 <= page_num < self.page_count):
            raise ValueError(f"Номер страницы должен быть от 0 до {self.page_count - 1}")
        
        try:
            page = self.doc[page_num]
            # Конвертируем страницу в изображение с заданным масштабом
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            
            # Конвертируем в PIL Image
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            
            return img
        except Exception as e:
            raise Exception(f"Ошибка при получении изображения страницы: {e}")

    def close(self):
        """Закрывает PDF-документ."""
        if self.doc is not None:
            self.doc.close()
            self.doc = None
