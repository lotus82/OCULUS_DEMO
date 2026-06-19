import os
from PIL import ImageFont, Image, ImageDraw, ImageTk
from fpdf import FPDF
from typing import Dict, Any, Tuple
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

class Converter:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Converter.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.result_folder = kwargs['result_folder']
        self.width = 2480
        self.height = 3508
        self.pdf_path = os.path.join(self.result_folder, 'result.pdf')

    #
    def create_pdf(self, img_list):
        pdf = FPDF()
        for image in img_list:
            pdf.add_page()
            pdf.image(image, 0, 0, self.width, self.height)
        pdf.output("yourfile.pdf", "F")

    #
    def images_to_pdf(self, img_list):
        img_list[0].save(self.pdf_path, "PDF", resolution=100.0, save_all=True, append_images=img_list[1:])

    #
    def answers_to_pdf(self,
            patient_data: Dict[str, str],
            questionnaire_date: str,
            medical_org_data: Dict[str, str],
            logo_path: str,
            answers: Dict[str, str],
            font_path: str,
            out_path: str
    ) -> None:
        """
        Генерирует PDF-отчет с результатами медицинского опросника.

        Args:
            patient_data (Dict[str, str]): Данные пациента (ФИО, телефон, возраст)
            questionnaire_date (str): Дата прохождения опросника
            medical_org_data (Dict[str, str]): Данные медицинской организации
            logo_path (str): Путь к файлу логотипа
            answers (Dict[str, str]): Ответы пациента в формате JSON
            font_path (str): Путь к файлу шрифта
        """

        # Регистрируем шрифт
        pdfmetrics.registerFont(TTFont('CustomFont', font_path))

        # Создаем документ
        doc = SimpleDocTemplate(
            out_path,
            pagesize=A4,
            rightMargin=70,
            leftMargin=70,
            topMargin=70,
            bottomMargin=70
        )

        # Создаем стили
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(
            name='CustomStyle',
            fontName='CustomFont',
            fontSize=12,
            leading=14
        ))

        # Список элементов для добавления в документ
        elements = []

        # Добавляем логотип
        logo = Image(logo_path, width=105, height=70)
        elements.append(logo)
        elements.append(Spacer(1, 20))

        # Добавляем информацию о медицинской организации
        org_info = f"{medical_org_data.get('name', '')}\n{medical_org_data.get('address', '')}"
        elements.append(Paragraph(org_info, styles['CustomStyle']))
        elements.append(Spacer(1, 20))

        # Добавляем заголовок
        elements.append(Paragraph("РЕЗУЛЬТАТЫ ОБСЛЕДОВАНИЯ", styles['CustomStyle']))
        elements.append(Spacer(1, 20))

        # Добавляем информацию о пациенте
        patient_info = f"""
        Пациент: {patient_data.get('fio', '')}
        Телефон: {patient_data.get('phone', '')}
        Возраст: {patient_data.get('age', '')}
        Дата опроса: {questionnaire_date}
        """
        elements.append(Paragraph(patient_info, styles['CustomStyle']))
        elements.append(Spacer(1, 20))

        # Добавляем разделительную линию
        elements.append(Paragraph("_" * 60, styles['CustomStyle']))
        elements.append(Spacer(1, 20))

        # Добавляем ответы на вопросы
        elements.append(Paragraph("Результаты опросника:", styles['CustomStyle']))
        elements.append(Spacer(1, 10))

        # Создаем таблицу с ответами
        table_data = [["Вопрос", "Ответ"]]
        for question, answer in answers.items():
            # Очищаем вопрос от эмодзи и форматирования
            clean_question = question.split('\n')[0].split(' ')[1:]
            clean_question = ' '.join(clean_question)
            table_data.append([clean_question, answer])

        # Создаем таблицу
        table = Table(table_data, colWidths=[300, 200])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'CustomFont'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'CustomFont'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))

        elements.append(table)

        # Создаем PDF
        doc.build(elements)