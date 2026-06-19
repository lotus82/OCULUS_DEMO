"""
Графический интерфейс оператора OCULUS (Tkinter).
Содержит класс `Ui`, связывающий визуальные элементы с командами ядра приложения.
"""
from tkinter import font
from interface.tk.root_window import RootWindow
from interface.tk.report_window import ReportWindow
from interface.tk.login_window import LoginWindow
from interface.tk.setting_cam_window import SettingCamWindow
from interface.tk.manual_identification_window import ManualIdentificationWindow
from interface.tk.accounting_window import AccountingWindow
from interface.tk.biomicroscopy_window import BiomicroscopyWindow
from interface.tk.dataset_collector_window import DatasetCollectorWindow
from interface.tk.symptoms_window import SymptomsWindow
from interface.tk.dynamics_window import DynamicsWindow
from interface.tk.edit_window import EditWindow
import tkinter as tk
import os
from tkinter import filedialog
from tkinter.messagebox import showinfo, askyesno, askokcancel
from PIL import ImageFont, Image, ImageDraw, ImageTk, ImageFilter
from interface.tk.ui_scaling import ScalingManager
from interface.tk.ui_theme import ui_theme
from interface.tk.pdf_viewer_window import PdfViewerWindow


class Ui:
    """
    Основной класс UI-слоя. Реализует паттерн Singleton и регистрирует обработчики
    действий (команды) для элементов интерфейса. Экземпляр получает `master`,
    `commands` и `base_folder` через kwargs.
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Ui.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.master = kwargs['master']
        self.commands = kwargs['commands']
        self.base_folder = kwargs['base_folder']
        self.commands.update({
                                '__login_click': self.__login_click,
                                '__login_window_click': self.__login_window_click,
                                '__demo_click': self.__demo_click,
                                '__manual_click': self.__manual_click,
                                '__inspections_click': self.__inspections_click,
                                '__settings_click': self.__settings_click,
                                '__dataset_click': self.__dataset_click,
                                '__update_value_focus_position': self.__update_value_focus_position,
                                '__on_focus_change': self.__on_focus_change,
                                '__decrease_focus_click': self.__decrease_focus_click,
                                '__increase_focus_click': self.__increase_focus_click,

                                '__cam_click': self.__cam_click,
                                '__cam_config': self.__cam_config,  #
                                '__cam_on': self.__cam_on,
                                '__cam_off': self.__cam_off,

                                # запуск методик обследования
                                '__redness_click': self.__redness_click,
                                '__pupilometry_click': self.__pupilometry_click,
                                '__nystagmus_click': self.__nystagmus_click,
                                '__odg_click': self.__odg_click,
                                '__break_click': self.__break_click,

                                # набор датасетов
                                '__get_datasets_names': self.__get_datasets_names, # self.commands['get_datasets_names'],
                                '__get_dataset_tree': self.__get_dataset_tree, # self.commands['get_dataset_tree'],
                                '__get_dataset_tree_string': self.__get_dataset_tree_string, # self.commands['get_dataset_tree_string'],
                                '__get_dataset_info': self.__get_dataset_info, # self.commands['get_dataset_info'],
                                '__refresh_dataset_status': self.__refresh_dataset_status, # обновление статистики датасета
                                '__generate_dataset_filename': self.__generate_dataset_filename, # генерация имени файла для датасета
                                '__generate_dataset_video_filename': self.__generate_dataset_video_filename, # генерация имени видео файла для датасета
                                '__start_dataset_video_recording': self.__start_dataset_video_recording, # начало записи видео для датасета
                                '__pause_dataset_video_recording': self.__pause_dataset_video_recording, # пауза записи видео для датасета
                                '__resume_dataset_video_recording': self.__resume_dataset_video_recording, # возобновление записи видео для датасета
                                '__stop_dataset_video_recording': self.__stop_dataset_video_recording, # остановка записи видео для датасета
                                '__set_current_dataset': self.__set_current_dataset,
                                '__update_dataset_info': self.__update_dataset_info, # обновление информации о датасете

                                # идентификация обследуемых
                                '__manual_id_click': self.__manual_id_click,
                                '__manual_identification_window_click': self.__manual_identification_window_click,

                                # управление подсветкой
                                '__led_cam_click': self.__led_cam_click,
                                '__led_angle_click': self.__led_angle_click,

                                '__accounting_click': self.__biomicroscopy_click,
                                '__biomicroscopy_click': self.__biomicroscopy_click,
                                '__report_click': self.__report_click,
                                '__drawing': self.__drawing,
                                '__drawing_start': self.__drawing_start,
                                '__drawing_end': self.__drawing_end,
                                '__drawing_moving': self.__drawing_moving,

                                # окно настроек камеры
                                '__set_brightness': self.__set_brightness,
                                '__set_contrast': self.__set_contrast,
                                '__set_gain': self.__set_gain,
                                '__set_saturation': self.__set_saturation,
                                '__set_hue': self.__set_hue,
                                '__set_gamma': self.__set_gamma,
                                '__set_wbt_auto': self.__set_wbt_auto,
                                '__set_wbt': self.__set_wbt,
                                '__set_sharpness': self.__set_sharpness,
                                '__set_exposure_auto': self.__set_exposure_auto,
                                '__set_exposure_absolute': self.__set_exposure_absolute,
                                '__set_backlight_compensation': self.__set_backlight_compensation,
                                '__make_snapshot': self.__make_snapshot, # снимок
                                '__make_summshot': self.__make_summshot,  # снимок
                                '__cap_release': self.__cap_release, # отключение камеры
                                '__get_cameras': self.__get_cameras, # получение списка доступных камер
                                '__get_camera_capabilities': self.__get_camera_capabilities, # получение возможностей камеры
                                '__save_camera_params': self.__save_camera_params, # сохранение параметров камеры в файл
                                '__load_camera_params': self.__load_camera_params, # загрузка параметров камеры из файла
                                '__get_accurate_fps': self.__get_accurate_fps, #
                                '__get_camera_info': self.__get_camera_info, #
                                '__get_current_frame': self.__get_current_frame, #


                                '__iris_edit_click': self.__iris_edit_click,
                                '__pupil_edit_click': self.__pupil_edit_click,
                                '__fissure_width_edit_click': self.__fissure_width_edit_click,
                                '__fissure_lenght_edit_click': self.__fissure_lenght_edit_click,
                                '__result_symmetry_click': self.__result_symmetry_click,
                                '__iris_click': self.__iris_click,
                                '__pupil_click': self.__pupil_click,
                                '__fissure_click': self.__fissure_click,
                                '__vessels_click': self.__vessels_click,
                                '__save_result_click': self.__save_result_click,
                                '__report_symptoms_click': self.__report_symptoms_click,
                                '__dynamics_click': self.__dynamics_click,
                                '__symptom_check_click': self.__symptom_check_click,
                                '__add_check_click': self.__add_check_click,

                                '__exit_click': self.__exit_click})
        self.images = kwargs['images']
        self.config = kwargs['config']
        self.theme = ui_theme
        self.root_window = RootWindow(master=self.master, commands=self.commands, images=self.images, theme=self.theme)
        self.start_point = None
        self.end_point = None
        self.cv_img = None
        self.mode_edit = 'iris'
        self.mode_draw = 'line'

        self.pixel = tk.PhotoImage(width=1, height=1)
        # Инициализация системы масштабирования
        ScalingManager.initialize(self.master)

        # Получаем функции масштабирования для удобства
        self.scale = ScalingManager.scale
        self.scale_font = ScalingManager.scale_font_size

        # Масштабированные базовые размеры
        self.btn_size = self.scale(60)
        self.btn_padx = self.scale(10)
        self.btn_pady = self.scale(10)
        # Размер шрифта для эмодзи в кнопках (пропорционален размеру кнопки)
        self.btn_emoji_font_size = self.scale_font(32)
        
        # Состояние workflow для системы "следуй за зелеными кнопками"
        # 0 - не авторизован, 1 - авторизован, 2 - режим обследования, 3 - идентификация,
        # 4 - камера включена, 5 - покраснение, 6 - пупиллометрия, 7 - ОДГ, 8 - результаты
        self.workflow_step = 0

    def __update_workflow_state(self):
        """Обновляет состояние кнопок и информационную панель согласно текущему шагу workflow."""
        rw = self.root_window
        try:
            # Определяем, какие кнопки должны быть зелеными (free), синими (primary) или серыми (secondary)
            # Шаг 0: не авторизован - BTN_LOGIN зеленая
            # Шаг 1: авторизован - BTN_LOGIN синяя, BTN_INSPECTIONS зеленая
            # Шаг 2: режим обследования - BTN_INSPECTIONS синяя, BTN_MANUAL_ID зеленая
            # Шаг 3: идентификация - BTN_MANUAL_ID синяя, BTN_CAM зеленая
            # Шаг 4: камера включена - BTN_CAM синяя, BTN_REDNESS зеленая
            # Шаг 5: покраснение - BTN_REDNESS синяя, BTN_PUPIL зеленая
            # Шаг 6: пупиллометрия - BTN_PUPIL синяя, BTN_ODG зеленая
            # Шаг 7: ОДГ - BTN_ODG синяя, BTN_ACCOUNTING зеленая
            # Шаг 8: результаты - BTN_ACCOUNTING синяя
            
            # Обновляем кнопки в зависимости от шага
            if self.workflow_step == 0:
                # Не авторизован
                ui_theme.update_by_flag(rw.BTN_LOGIN, kind="free", flag_name='flag_login')
                self.write_info(text_1=None,
                              text_2='Не авторизовано',
                              text_3='Нажмите кнопку авторизации для входа в систему')
            elif self.workflow_step == 1:
                # Авторизован
                ui_theme.update_by_flag(rw.BTN_LOGIN, kind="primary", flag_name='flag_login')
                try:
                    if rw.BTN_INSPECTIONS.winfo_viewable():
                        ui_theme.update_by_flag(rw.BTN_INSPECTIONS, kind="free", flag_name='flag_inspections')
                except:
                    pass
                self.write_info(text_1=None,
                              text_2='Авторизовано',
                              text_3='Включите режим обследования')
            elif self.workflow_step == 2:
                # Режим обследования включен
                ui_theme.update_by_flag(rw.BTN_LOGIN, kind="primary", flag_name='flag_login')
                ui_theme.update_by_flag(rw.BTN_INSPECTIONS, kind="primary", flag_name='flag_inspections')
                try:
                    if rw.BTN_CAM.winfo_viewable():
                        ui_theme.update_by_flag(rw.BTN_CAM, kind="secondary", flag_name='flag_cam')
                except:
                    pass
                try:
                    if rw.BTN_MANUAL_ID.winfo_viewable():
                        ui_theme.update_by_flag(rw.BTN_MANUAL_ID, kind="free", flag_name='flag_manual_id')
                except:
                    pass
                self.write_info(text_1=None,
                              text_2='Режим обследования включен',
                              text_3='Выполните идентификацию обследуемого')
            elif self.workflow_step == 3:
                # Идентификация выполнена
                ui_theme.update_by_flag(rw.BTN_LOGIN, kind="primary", flag_name='flag_login')
                ui_theme.update_by_flag(rw.BTN_INSPECTIONS, kind="primary", flag_name='flag_inspections')
                ui_theme.update_by_flag(rw.BTN_MANUAL_ID, kind="primary", flag_name='flag_manual_id')
                try:
                    if rw.BTN_CAM.winfo_viewable():
                        ui_theme.update_by_flag(rw.BTN_CAM, kind="free", flag_name='flag_cam')
                except:
                    pass
                self.write_info(text_1=None,
                              text_2='Идентификация обследуемого выполнена',
                              text_3='Включите камеру')
            elif self.workflow_step == 4:
                # Камера включена
                ui_theme.update_by_flag(rw.BTN_LOGIN, kind="primary", flag_name='flag_login')
                ui_theme.update_by_flag(rw.BTN_INSPECTIONS, kind="primary", flag_name='flag_inspections')
                ui_theme.update_by_flag(rw.BTN_MANUAL_ID, kind="primary", flag_name='flag_manual_id')
                ui_theme.update_by_flag(rw.BTN_CAM, kind="primary", flag_name='flag_cam')
                try:
                    if rw.BTN_REDNESS.winfo_viewable():
                        ui_theme.update_by_flag(rw.BTN_REDNESS, kind="free", flag_name='flag_redness')
                except:
                    pass
                self.write_info(text_1=None,
                              text_2='Камера включена',
                              text_3='Запустите методику "Покраснение"')
            elif self.workflow_step == 5:
                # Покраснение выполнено
                ui_theme.update_by_flag(rw.BTN_LOGIN, kind="primary", flag_name='flag_login')
                ui_theme.update_by_flag(rw.BTN_INSPECTIONS, kind="primary", flag_name='flag_inspections')
                ui_theme.update_by_flag(rw.BTN_MANUAL_ID, kind="primary", flag_name='flag_manual_id')
                ui_theme.update_by_flag(rw.BTN_CAM, kind="primary", flag_name='flag_cam')
                ui_theme.update_by_flag(rw.BTN_REDNESS, kind="primary", flag_name='flag_redness')
                try:
                    if rw.BTN_PUPIL.winfo_viewable():
                        ui_theme.update_by_flag(rw.BTN_PUPIL, kind="free", flag_name='flag_pupil')
                except:
                    pass
                self.write_info(text_1=None,
                              text_2='Выполняется методика "Покраснение"',
                              text_3='Дождитесь завершения выполнения методики')
            elif self.workflow_step == 6:
                # Пупиллометрия выполнена
                ui_theme.update_by_flag(rw.BTN_LOGIN, kind="primary", flag_name='flag_login')
                ui_theme.update_by_flag(rw.BTN_INSPECTIONS, kind="primary", flag_name='flag_inspections')
                ui_theme.update_by_flag(rw.BTN_MANUAL_ID, kind="primary", flag_name='flag_manual_id')
                ui_theme.update_by_flag(rw.BTN_CAM, kind="primary", flag_name='flag_cam')
                ui_theme.update_by_flag(rw.BTN_REDNESS, kind="primary", flag_name='flag_redness')
                ui_theme.update_by_flag(rw.BTN_PUPIL, kind="primary", flag_name='flag_pupil')
                try:
                    if rw.BTN_ODG.winfo_viewable():
                        ui_theme.update_by_flag(rw.BTN_ODG, kind="free", flag_name='flag_odg')
                except:
                    pass
                self.write_info(text_1=None,
                              text_2='Выполняется методика "Пупиллометрия"',
                              text_3='Дождитесь завершения выполнения методики')
            elif self.workflow_step == 7:
                # ОДГ выполнено
                ui_theme.update_by_flag(rw.BTN_LOGIN, kind="primary", flag_name='flag_login')
                ui_theme.update_by_flag(rw.BTN_INSPECTIONS, kind="primary", flag_name='flag_inspections')
                ui_theme.update_by_flag(rw.BTN_MANUAL_ID, kind="primary", flag_name='flag_manual_id')
                ui_theme.update_by_flag(rw.BTN_CAM, kind="primary", flag_name='flag_cam')
                ui_theme.update_by_flag(rw.BTN_REDNESS, kind="primary", flag_name='flag_redness')
                ui_theme.update_by_flag(rw.BTN_PUPIL, kind="primary", flag_name='flag_pupil')
                ui_theme.update_by_flag(rw.BTN_ODG, kind="primary", flag_name='flag_odg')
                try:
                    if rw.BTN_ACCOUNTING.winfo_viewable():
                        ui_theme.update_by_flag(rw.BTN_ACCOUNTING, kind="free", flag_name='flag_accounting')
                except:
                    pass
                self.write_info(text_1=None,
                              text_2='Выполняется методика "Объем движения глаз"',
                              text_3='Дождитесь завершения выполнения методики')
            elif self.workflow_step == 8:
                # Результаты открыты
                ui_theme.update_by_flag(rw.BTN_LOGIN, kind="primary", flag_name='flag_login')
                ui_theme.update_by_flag(rw.BTN_INSPECTIONS, kind="primary", flag_name='flag_inspections')
                ui_theme.update_by_flag(rw.BTN_MANUAL_ID, kind="primary", flag_name='flag_manual_id')
                ui_theme.update_by_flag(rw.BTN_CAM, kind="primary", flag_name='flag_cam')
                ui_theme.update_by_flag(rw.BTN_REDNESS, kind="primary", flag_name='flag_redness')
                ui_theme.update_by_flag(rw.BTN_PUPIL, kind="primary", flag_name='flag_pupil')
                ui_theme.update_by_flag(rw.BTN_ODG, kind="primary", flag_name='flag_odg')
                ui_theme.update_by_flag(rw.BTN_ACCOUNTING, kind="primary", flag_name='flag_accounting')
                self.write_info(text_1=None,
                              text_2='Обследование завершено',
                              text_3='Результаты доступны в окне учета')
            
            # Остальные кнопки делаем серыми (secondary), если они не участвуют в текущем шаге
            ui_theme.update_by_flag(rw.BTN_DEMO, kind="secondary", flag_name='flag_demo')
            ui_theme.update_by_flag(rw.BTN_MANUAL, kind="secondary", flag_name='flag_manual')
            ui_theme.update_by_flag(rw.BTN_SETTINGS, kind="secondary", flag_name='flag_settings')
            #ui_theme.update_by_flag(rw.BTN_BREAK, kind="danger", flag_name='flag_break')
            
        except Exception as e:
            pass

    def __sync_main_buttons(self):
        """Синхронизирует цвета/состояния основных кнопок согласно теме."""
        self.__update_workflow_state()

    def __update_zoom_panel_visibility(self):
        """Показывает ZOOM_PANEL только в режиме обследования, иначе скрывает."""
        try:
            if self.root_window.BTN_INSPECTIONS.getvar('flag_inspections'):
                # показываем панель зума, если она ещё не упакована
                if str(self.root_window.ZOOM_PANEL.winfo_manager()) == '':
                    self.root_window.ZOOM_PANEL.pack(anchor='s', side='bottom', fill='y', expand=True,
                                                     padx=0, pady=(self.btn_pady, 0), ipady=0)
            else:
                self.root_window.ZOOM_PANEL.pack_forget()
        except Exception:
            pass

    def __update_zoom_panel_enabled(self):
        """Делает элементы ZOOM_PANEL активными только когда включены обследования и камера."""
        try:
            in_inspections = bool(self.root_window.BTN_INSPECTIONS.getvar('flag_inspections'))
            cam_on = bool(self.root_window.BTN_CAM.getvar('flag_cam'))
            state_value = 'normal' if (in_inspections and cam_on) else 'disabled'

            # Кнопки
            try:
                self.root_window.BTN_ZOOM_PLUS.configure(state=state_value)
            except Exception:
                pass
            try:
                self.root_window.BTN_ZOOM_MINUS.configure(state=state_value)
            except Exception:
                pass
            # Ползунок (ttk.Scale)
            try:
                self.root_window.SCALE_ZOOM.configure(state=state_value)
            except Exception:
                pass
        except Exception:
            pass

    def __sync_zoom_panel(self):
        self.__update_zoom_panel_visibility()
        self.__update_zoom_panel_enabled()

    def __update_focus_controls_visibility(self):
        """Показывает элементы автофокуса только в режиме обследования, иначе скрывает."""
        try:
            if self.root_window.BTN_INSPECTIONS.getvar('flag_inspections'):
                # Правый фокус-блок
                if str(self.root_window.FOCUS_FRAME_R.winfo_manager()) == '':
                    self.root_window.FOCUS_FRAME_R.pack(side='top', fill='both', expand=False, pady=(0, 0))

                # Левый фокус-блок
                if str(self.root_window.FOCUS_FRAME_L.winfo_manager()) == '':
                    self.root_window.FOCUS_FRAME_L.pack(side='top', fill='both', expand=False, pady=(0, 0))
            else:
                self.root_window.FOCUS_FRAME_R.pack_forget()
                self.root_window.FOCUS_FRAME_L.pack_forget()
        except Exception:
            pass

    def __update_focus_controls_enabled(self):
        """Активирует элементы автофокуса только при включённых обследованиях и камере."""
        try:
            in_inspections = bool(self.root_window.BTN_INSPECTIONS.getvar('flag_inspections'))
            cam_on = bool(self.root_window.BTN_CAM.getvar('flag_cam'))
            state_value = 'normal' if (in_inspections and cam_on) else 'disabled'

            # Правый глаз
            try:
                self.root_window.BTN_FOCUS_MINUS_R.configure(state=state_value)
            except Exception:
                pass
            try:
                self.root_window.BTN_FOCUS_PLUS_R.configure(state=state_value)
            except Exception:
                pass
            try:
                self.root_window.SCALE_FOCUS_R.configure(state=state_value)
            except Exception:
                pass

            # Левый глаз
            try:
                self.root_window.BTN_FOCUS_MINUS_L.configure(state=state_value)
            except Exception:
                pass
            try:
                self.root_window.BTN_FOCUS_PLUS_L.configure(state=state_value)
            except Exception:
                pass
            try:
                self.root_window.SCALE_FOCUS_L.configure(state=state_value)
            except Exception:
                pass
        except Exception:
            pass

    def __sync_focus_controls(self):
        self.__update_focus_controls_visibility()
        self.__update_focus_controls_enabled()

    # вывод информации
    def write_info(self, text_1=None, text_2=None, text_3=None):
        if not text_1 is None:
            self.root_window.label_info_2_text.set(f" {text_1}")
        if not text_2 is None:
            self.root_window.label_info_2_text.set(f" ◉ {text_2}")
        if not text_3 is None:
            self.root_window.label_info_3_text.set(f" ☛ {text_3}")

    ####################################################################################################################
    # управление фокусом камер
    ####################################################################################################################

    def __update_value_focus_position(self, eye, value):
        """Обновляет позицию лейбла значения относительно ползунка"""
        _value = int(float(value))
        
        # Проверяем, есть ли dataset_collector_window
        if hasattr(self, 'dataset_collector_win') and self.dataset_collector_win:
            # Получаем текущее значение и диапазон для dataset_collector_window
            if eye == 'right':
                min_val = int(self.dataset_collector_win.SCALE_FOCUS_R.cget('from'))
                max_val = int(self.dataset_collector_win.SCALE_FOCUS_R.cget('to'))
                # Используем ширину фрейма ползунка для расчета позиции
                try:
                    frame_width = self.dataset_collector_win.FRAME_FOCUS_R.winfo_width()
                    if frame_width <= 1:
                        # Если ширина еще не определена, используем ширину ползунка
                        frame_width = self.dataset_collector_win.SCALE_FOCUS_R.winfo_width()
                        if frame_width <= 1:
                            frame_width = self.dataset_collector_win.FOCUS_VALUE_FRAME_R.winfo_width()
                            if frame_width <= 1:
                                frame_width = 400  # Значение по умолчанию
                except:
                    frame_width = 400  # Значение по умолчанию
            elif eye == 'left':
                min_val = int(self.dataset_collector_win.SCALE_FOCUS_L.cget('from'))
                max_val = int(self.dataset_collector_win.SCALE_FOCUS_L.cget('to'))
                # Используем ширину фрейма ползунка для расчета позиции
                try:
                    frame_width = self.dataset_collector_win.FRAME_FOCUS_L.winfo_width()
                    if frame_width <= 1:
                        # Если ширина еще не определена, используем ширину ползунка
                        frame_width = self.dataset_collector_win.SCALE_FOCUS_L.winfo_width()
                        if frame_width <= 1:
                            frame_width = self.dataset_collector_win.FOCUS_VALUE_FRAME_L.winfo_width()
                            if frame_width <= 1:
                                frame_width = 400  # Значение по умолчанию
                except:
                    frame_width = 400  # Значение по умолчанию
            else:
                return
            
            # Вычисляем процент позиции
            percentage = (_value - min_val) / (max_val - min_val) if (max_val - min_val) > 0 else 0
            
            # Вычисляем позицию лейбла относительно фрейма метки
            # Учитываем, что ползунок находится в FRAME_FOCUS, а метка в FOCUS_VALUE_FRAME
            # Оба фрейма должны иметь одинаковую ширину, так как они в одном родительском контейнере
            label_x = 50 + (percentage * (frame_width - 30))  # 50 - отступ от левого края
            # Ограничиваем позицию в пределах фрейма
            label_x = max(10, min(label_x, frame_width + 30))
            
            # Обновляем позицию лейбла (place переопределяет pack)
            if eye == 'right':
                self.dataset_collector_win.FOCUS_LABEL_R.place(x=label_x, y=0)
            elif eye == 'left':
                self.dataset_collector_win.FOCUS_LABEL_L.place(x=label_x, y=0)
            return
        
        # Получаем текущее значение и диапазон для root_window или setting_cam_win
        if eye == 'right':
            min_val = int(self.root_window.SCALE_FOCUS_R.cget('from'))
            max_val = int(self.root_window.SCALE_FOCUS_R.cget('to'))
            scale_width = self.root_window.SCALE_FOCUS_R.winfo_width()  # длина ползунка
        elif eye == 'left':
            min_val = int(self.root_window.SCALE_FOCUS_L.cget('from'))
            max_val = int(self.root_window.SCALE_FOCUS_L.cget('to'))
            scale_width = self.root_window.SCALE_FOCUS_L.winfo_width()  # длина ползунка
        else:
            min_val = int(self.setting_cam_win.SCALE_FOCUS.cget('from'))
            max_val = int(self.setting_cam_win.SCALE_FOCUS.cget('to'))
            scale_width = self.setting_cam_win.SCALE_FOCUS.winfo_width()  # длина ползунка

        # Вычисляем процент позиции
        percentage = (_value - min_val) / (max_val - min_val) if (max_val - min_val) > 0 else 0

        # Вычисляем позицию лейбла
        label_x = 50 + (percentage * (scale_width - 30))  # 50 - отступ от левого края
        # Ограничиваем позицию в пределах фрейма
        label_x = max(10, min(label_x, scale_width + 30))

        # Обновляем позицию лейбла
        if eye == 'right':
            self.root_window.FOCUS_LABEL_R.place(x=label_x, y=0)
        elif eye == 'left':
            self.root_window.FOCUS_LABEL_L.place(x=label_x, y=0)
        else:
            self.setting_cam_win.FOCUS_LABEL.place(x=label_x, y=0)

    def __on_focus_change(self, eye, value):
        """Обработчик изменения значения ползунка"""
        _value = int(float(value))
        
        # Проверяем, есть ли dataset_collector_window
        if hasattr(self, 'dataset_collector_win') and self.dataset_collector_win:
            if eye == 'right':
                self.dataset_collector_win.current_focus_right = _value
                self.dataset_collector_win.FOCUS_LABEL_R.config(text=f"{_value}")
            elif eye == 'left':
                self.dataset_collector_win.current_focus_left = _value
                self.dataset_collector_win.FOCUS_LABEL_L.config(text=f"{_value}")
        elif eye == 'right':
            self.root_window.current_focus_right = _value
            self.root_window.FOCUS_LABEL_R.config(text=f"{_value}")
        elif eye == 'left':
            self.root_window.current_focus_left = _value
            self.root_window.FOCUS_LABEL_L.config(text=f"{_value}")
        else:
            self.setting_cam_win.current_focus = _value
            self.setting_cam_win.FOCUS_LABEL.config(text=f"{_value}")

        # Обновляем позицию лейбла относительно ползунка
        self.__update_value_focus_position(eye, value)

        self.commands['on_focus_change'](eye, value)

    def __increase_focus_click(self, eye):
        """Увеличивает значение на 1"""
        # Проверяем, есть ли dataset_collector_window
        if hasattr(self, 'dataset_collector_win') and self.dataset_collector_win:
            if eye == 'right':
                self.dataset_collector_win.current_focus_right += 1
                new_value = min(self.dataset_collector_win.current_focus_right, float(self.dataset_collector_win.SCALE_FOCUS_R.cget('to')))
                self.dataset_collector_win.current_focus_right = new_value
                self.dataset_collector_win.SCALE_FOCUS_R.set(new_value)
                self.dataset_collector_win.FOCUS_LABEL_R.config(text=f"{int(new_value)}")
            elif eye == 'left':
                self.dataset_collector_win.current_focus_left += 1
                new_value = min(self.dataset_collector_win.current_focus_left, float(self.dataset_collector_win.SCALE_FOCUS_L.cget('to')))
                self.dataset_collector_win.current_focus_left = new_value
                self.dataset_collector_win.SCALE_FOCUS_L.set(new_value)
                self.dataset_collector_win.FOCUS_LABEL_L.config(text=f"{int(new_value)}")
        elif eye == 'right':
            self.root_window.current_focus_right += 1
            new_value = min(self.root_window.current_focus_right, float(self.root_window.SCALE_FOCUS_R.cget('to')))
            self.root_window.current_focus_right = new_value
            self.root_window.SCALE_FOCUS_R.set(new_value)
        elif eye == 'left':
            self.root_window.current_focus_left += 1
            new_value = min(self.root_window.current_focus_left, float(self.root_window.SCALE_FOCUS_L.cget('to')))
            self.root_window.current_focus_left = new_value
            self.root_window.SCALE_FOCUS_L.set(new_value)
        else:
            self.setting_cam_win.current_focus += 1
            new_value = min(self.setting_cam_win.current_focus, float(self.setting_cam_win.SCALE_FOCUS.cget('to')))
            self.setting_cam_win.current_focus_left = new_value
            self.setting_cam_win.SCALE_FOCUS.set(new_value)
        self.commands['on_focus_change'](eye, new_value)

    def __decrease_focus_click(self, eye):
        """Уменьшает значение на 1"""
        # Проверяем, есть ли dataset_collector_window
        if hasattr(self, 'dataset_collector_win') and self.dataset_collector_win:
            if eye == 'right':
                self.dataset_collector_win.current_focus_right -= 1
                new_value = max(self.dataset_collector_win.current_focus_right, float(self.dataset_collector_win.SCALE_FOCUS_R.cget('from')))
                self.dataset_collector_win.current_focus_right = new_value
                self.dataset_collector_win.SCALE_FOCUS_R.set(new_value)
                self.dataset_collector_win.FOCUS_LABEL_R.config(text=f"{int(new_value)}")
            elif eye == 'left':
                self.dataset_collector_win.current_focus_left -= 1
                new_value = max(self.dataset_collector_win.current_focus_left, float(self.dataset_collector_win.SCALE_FOCUS_L.cget('from')))
                self.dataset_collector_win.current_focus_left = new_value
                self.dataset_collector_win.SCALE_FOCUS_L.set(new_value)
                self.dataset_collector_win.FOCUS_LABEL_L.config(text=f"{int(new_value)}")
        elif eye == 'right':
            self.root_window.current_focus_right -= 1
            new_value = max(self.root_window.current_focus_right, float(self.root_window.SCALE_FOCUS_R.cget('from')))
            self.root_window.current_focus_right = new_value
            self.root_window.SCALE_FOCUS_R.set(new_value)
        elif eye == 'left':
            self.root_window.current_focus_left -= 1
            new_value = max(self.root_window.current_focus_left, float(self.root_window.SCALE_FOCUS_L.cget('from')))
            self.root_window.current_focus_left = new_value
            self.root_window.SCALE_FOCUS_L.set(new_value)
        else:
            self.setting_cam_win.current_focus -= 1
            new_value = max(self.setting_cam_win.current_focus, float(self.setting_cam_win.SCALE_FOCUS.cget('from')))
            self.setting_cam_win.current_focus_left = new_value
            self.setting_cam_win.SCALE_FOCUS.set(new_value)
        self.commands['on_focus_change'](eye, new_value)



    # TODO: не отображать кнопку демо, когда авторизованы
    # нажатие на кнопку "АВТОРИЗАЦИЯ"
    def __login_click(self, event):
        if not self.root_window.BTN_LOGIN.getvar('flag_login'):  # если не авторизованы

            self.root_window.BTN_EXIT.pack_forget()

            # атворизуемся
            self.root_window.BTN_LOGIN.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_LOGIN.configure(text="🔐", image=self.pixel)
            self.root_window.BTN_LOGIN.setvar('flag_login', False)
            self.root_window.BTN_LOGIN["state"] = "disabled"
            self.root_window.BTN_LOGIN.unbind('<Button-1>')

            # блокируем
            #self.root_window.BTN_DEMO.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            #self.root_window.BTN_DEMO["state"] = "disabled"
            #self.root_window.BTN_DEMO.unbind('<Button-1>')

            #self.root_window.BTN_MANUAL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            #self.root_window.BTN_MANUAL["state"] = "disabled"
            #self.root_window.BTN_MANUAL.unbind('<Button-1>')

            self.root_window.BTN_INSPECTIONS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS["state"] = "disabled"
            self.root_window.BTN_INSPECTIONS.unbind('<Button-1>')

            self.root_window.BTN_SETTINGS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
            self.root_window.BTN_SETTINGS["state"] = "disabled"
            self.root_window.BTN_SETTINGS.unbind('<Button-1>')

            self.root_window.BTN_DATASET.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_DATASET.configure(text="🗄️", image=self.pixel)
            self.root_window.BTN_DATASET.setvar('flag_dataset', False)
            self.root_window.BTN_DATASET['state'] = 'disabled'
            self.root_window.BTN_DATASET.unbind('<Button-1>')


            self.root_window.BTN_EXIT.pack(anchor='s', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_EXIT.configure(text="🚪", image=self.pixel)
            self.root_window.BTN_EXIT.setvar('flag_exit', False)
            self.root_window.BTN_EXIT["state"] = "disabled"
            self.root_window.BTN_EXIT.unbind('<Button-1>')


            # прячем
            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()

            self.LOGIN_WINDOW = tk.Toplevel(self.master)
            self.LOGIN_WINDOW.title('АВТОРИЗАЦИЯ')
            self.LOGIN_WINDOW.geometry("300x300+110+60")
            self.LOGIN_WINDOW.configure(bg='#ccc')
            self.LOGIN_WINDOW.wm_protocol("WM_DELETE_WINDOW", self.on_close_login_win)
            self.login_win = LoginWindow(master=self.LOGIN_WINDOW, images=self.images, commands=self.commands)



            def key_event(event):
                #print(event.keysym)
                #print('focus=', self.LOGIN_WINDOW.focus_get())
                #print('widget=', event.widget)
                if event.keysym == 'Tab':
                    print('focus=',self.LOGIN_WINDOW.focus_get())
                    if '.!frame.!text' in str(self.LOGIN_WINDOW.focus_get()):
                        self.login_win.TEXTBOX_PASSWORD.focus()
                    else:
                        self.login_win.TEXTBOX_LOGIN.focus()
                    return 'break'
                if event.keysym == 'Return':
                    self.__login_window_click(event)
                    return 'break'
                if event.keysym == 'Escape':
                    self.on_close_login_win()


            self.LOGIN_WINDOW.transient(self.master)
            self.LOGIN_WINDOW.wait_visibility()
            self.LOGIN_WINDOW.grab_set()
            self.LOGIN_WINDOW.focus_set()
            self.login_win.TEXTBOX_LOGIN.focus()
            self.login_win.TEXTBOX_LOGIN.bind("<Key>", key_event)
            self.login_win.TEXTBOX_PASSWORD.bind("<Key>", key_event)
            self.LOGIN_WINDOW.wait_window()
            
            # Используем after() для отложенного обновления состояния кнопки
            # Это необходимо, так как после wait_window() события мыши могут еще обрабатываться
            def fix_button_state():
                self.__sync_main_buttons()
                self.root_window.BTN_LOGIN.configure(relief=tk.RAISED, overrelief=tk.RAISED)
                self.root_window.BTN_LOGIN.update_idletasks()
            
            self.master.after(10, fix_button_state)
            
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()
            
        else: # если авторизованы
            # Сброс workflow при выходе
            self.workflow_step = 0
            self.write_info(text_1=None,
                            text_2='Не авторизовано',
                            text_3='Выполните авторизацию')
            # выходим
            self.root_window.BTN_LOGIN.configure(text="🔐", image=self.pixel)
            self.root_window.BTN_LOGIN.setvar('flag_login', False)
            self.root_window.BTN_LOGIN.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_LOGIN.update_idletasks()
            self.master.update_idletasks()

            # прячем
            #self.root_window.BTN_MANUAL.pack_forget()
            self.root_window.BTN_INSPECTIONS.pack_forget()
            self.root_window.BTN_SETTINGS.pack_forget()
            self.root_window.BTN_DATASET.pack_forget()

            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()

            # отображаем
            #self.root_window.BTN_DEMO.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO["state"] = "disabled" # временно!
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            ##self.root_window.BTN_DEMO.bind('<Button-1>', lambda e, mode="manual": self.__demo_click(e, ))
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()

    def on_close_login_win(self):
        # Освобождаем grab перед закрытием окна, чтобы события мыши обрабатывались корректно
        try:
            self.LOGIN_WINDOW.grab_release()
        except:
            pass
        # Обновляем главное окно перед закрытием модального
        self.master.update_idletasks()
        self.LOGIN_WINDOW.destroy()
        self.LOGIN_WINDOW.update()
        # Сброс workflow при закрытии окна авторизации без входа
        self.workflow_step = 0
        # прячем
        #self.root_window.BTN_MANUAL.pack_forget()
        self.root_window.BTN_INSPECTIONS.pack_forget()
        self.root_window.BTN_SETTINGS.pack_forget()
        self.root_window.BTN_DATASET.pack_forget()

        self.root_window.BTN_CAM.pack_forget()
        self.root_window.BTN_REDNESS.pack_forget()
        self.root_window.BTN_PUPIL.pack_forget()
        self.root_window.BTN_NYSTAGMUS.pack_forget()
        self.root_window.BTN_ODG.pack_forget()
        self.root_window.BTN_BREAK.pack_forget()
        self.root_window.BTN_MANUAL_ID.pack_forget()
        self.root_window.BTN_ACCOUNTING.pack_forget()

        # отображаем
        #self.root_window.BTN_DEMO.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
        #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
        #self.root_window.BTN_DEMO["state"] = "disabled" # временно!
        #self.root_window.BTN_DEMO.setvar('flag_demo', False)
        ##self.root_window.BTN_DEMO.bind('<Button-1>', lambda e, mode="manual": self.__demo_click(e, ))

        self.root_window.BTN_LOGIN.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.root_window.BTN_LOGIN.configure(text="🔐", image=self.pixel)
        self.root_window.BTN_LOGIN.setvar('flag_login', False)
        self.root_window.BTN_LOGIN["state"] = "normal"
        self.root_window.BTN_LOGIN.bind('<Button-1>', lambda e, mode="login": self.__login_click(e, ))

        self.root_window.BTN_EXIT["state"] = "normal"
        self.root_window.BTN_EXIT.bind('<Button-1>', lambda e, mode="exit": self.commands['__exit_click'](e, ))
        
        # Используем after() для отложенного обновления состояния кнопки
        def fix_button_state():
            self.__sync_main_buttons()
            self.root_window.BTN_LOGIN.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_LOGIN.update_idletasks()
        
        self.master.after(10, fix_button_state)
        
        self.__sync_main_buttons()
        self.__sync_zoom_panel()
        self.__sync_focus_controls()

    # нажатие на кнопку "ВОЙТИ" в окне "АВТОРИЗАЦИЯ"
    def __login_window_click(self, event):
        if self.commands['login_click'](self.login_win.TEXTBOX_LOGIN.get("1.0", "end-1c"), self.login_win.TEXTBOX_PASSWORD.get()):

            self.write_info(text_1=None,
                            text_2='Авторизовано',
                            text_3='Выберите режим работы')

            # атворизуемся
            self.root_window.BTN_LOGIN.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_LOGIN.configure(text="🔓", image=self.pixel)
            self.root_window.BTN_LOGIN.setvar('flag_login', True)
            self.root_window.BTN_LOGIN.bind('<Button-1>', lambda e, mode="login": self.__login_click(e, ))
            self.root_window.BTN_LOGIN["state"] = "normal"

            # отображаем
            #self.root_window.BTN_DEMO.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            ##self.root_window.BTN_DEMO.bind('<Button-1>', lambda e, mode="manual": self.__demo_click(e, ))
            #self.root_window.BTN_DEMO["state"] = "disabled" # временно!

            #self.root_window.BTN_MANUAL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            ##self.root_window.BTN_MANUAL.bind('<Button-1>', lambda e, mode="manual": self.__manual_click(e, ))
            #self.root_window.BTN_MANUAL["state"] = "disabled" # временно!

            self.root_window.BTN_INSPECTIONS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="manual": self.__inspections_click(e, ))
            self.root_window.BTN_INSPECTIONS["state"] = "normal"

            self.root_window.BTN_SETTINGS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
            self.root_window.BTN_SETTINGS.bind('<Button-1>', lambda e, mode="settings": self.__settings_click(e, ))
            self.root_window.BTN_SETTINGS["state"] = "normal"

            self.root_window.BTN_DATASET.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_DATASET.configure(text=self.theme.button_texts["dataset"], image=self.pixel)
            self.root_window.BTN_DATASET.setvar('flag_dataset', False)
            self.root_window.BTN_DATASET.bind('<Button-1>', lambda e, mode="dataset": self.__dataset_click(e, ))
            self.root_window.BTN_DATASET['state'] = 'normal'


            # прячем
            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()
            self.root_window.BTN_EXIT["state"] = "normal"
            self.root_window.BTN_EXIT.bind('<Button-1>', lambda e, mode="exit": self.commands['__exit_click'](e, ))

            # Освобождаем grab перед закрытием окна
            try:
                self.LOGIN_WINDOW.grab_release()
            except:
                pass
            self.master.update_idletasks()
            self.LOGIN_WINDOW.destroy()
            self.LOGIN_WINDOW.update()

            # Переход к следующему шагу workflow
            self.workflow_step = 1
            
            # Используем after() для отложенного обновления состояния кнопки
            def fix_button_state():
                self.__sync_main_buttons()
                self.root_window.BTN_LOGIN.configure(relief=tk.RAISED, overrelief=tk.RAISED)
                self.root_window.BTN_LOGIN.update_idletasks()
            
            self.master.after(10, fix_button_state)
            
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()
        else:
            self.login_win.label_login_string_var.set('Неверный логин/пароль!')
            self.login_win.LABEL_LOGIN.config(fg="#f00")

    # нажатие на кнопку "ДЕМО РЕЖИМ"
    def __demo_click(self, event):
        if not self.root_window.BTN_DEMO.getvar('flag_demo'):  # если "ДЕМО РЕЖИМ" не включен
            # включаем "ДЕМО РЕЖИМ"
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', True)
            #self.root_window.BTN_DEMO['state'] = 'normal'
            #self.root_window.BTN_DEMO.bind('<Button-1>', lambda e, mode="demo": self.__demo_click(e, ))

            # прячем
            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            #self.root_window.BTN_MANUAL['state'] = 'disabled'
            #self.root_window.BTN_MANUAL.unbind('<Button 1>')

            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS['state'] = 'disabled'
            self.root_window.BTN_INSPECTIONS.unbind('<Button 1>')

            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
            self.root_window.BTN_SETTINGS['state'] = 'disabled'
            self.root_window.BTN_SETTINGS.unbind('<Button 1>')


            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()

            # отображаем
            self.root_window.BTN_CAM.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_CAM.configure(text="📹", image=self.pixel)
            self.root_window.BTN_CAM.setvar('flag_cam', False)
            self.root_window.BTN_CAM["state"] = "normal"
            self.root_window.BTN_CAM.bind('<Button-1>', lambda e, mode="cam": self.__cam_click(e, ))
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()

        else:  # если "ДЕМО РЕЖИМ" включен
            # выключаем "ДЕМО РЕЖИМ"
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            #self.root_window.BTN_DEMO['state'] = 'normal'
            #self.root_window.BTN_DEMO.bind('<Button-1>', lambda e, mode="demo": self.__demo_click(e, ))

            # отображаем
            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            #self.root_window.BTN_MANUAL["state"] = "normal"
            #self.root_window.BTN_MANUAL.bind('<Button-1>', lambda e, mode="manual": self.__manual_click(e, ))

            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS["state"] = "normal"
            self.root_window.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="inspections": self.__inspections_click(e, ))

            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
            self.root_window.BTN_SETTINGS["state"] = "normal"
            self.root_window.BTN_SETTINGS.bind('<Button-1>', lambda e, mode="settings": self.__settings_click(e, ))

            # прячем
            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()

        self.commands['demo_click'](event)
        self.__sync_main_buttons()
        self.__sync_zoom_panel()
        self.__sync_focus_controls()

    # нажатие на кнопку "РУЧНОЙ РЕЖИМ"
    def __manual_click(self, event):
        if not self.root_window.BTN_MANUAL.getvar('flag_manual'):  # если "РУЧНОЙ РЕЖИМ" не включен
            # включаем "РУЧНОЙ РЕЖИМ"
            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', True)
            #self.root_window.BTN_MANUAL['state'] = 'normal'
            #self.root_window.BTN_MANUAL.bind('<Button-1>', lambda e, mode="manual": self.__manual_click(e, ))

            # прячем
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            #self.root_window.BTN_DEMO['state'] = 'disabled'
            #self.root_window.BTN_DEMO.unbind('<Button 1>')

            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS['state'] = 'disabled'
            self.root_window.BTN_INSPECTIONS.unbind('<Button 1>')

            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
            self.root_window.BTN_SETTINGS['state'] = 'disabled'
            self.root_window.BTN_SETTINGS.unbind('<Button 1>')

            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()

            # отображаем
            self.root_window.BTN_CAM.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_CAM.configure(text="📹", image=self.pixel)
            self.root_window.BTN_CAM.setvar('flag_cam', False)
            self.root_window.BTN_CAM["state"] = "normal"
            self.root_window.BTN_CAM.bind('<Button-1>', lambda e, mode="cam": self.__cam_click(e, ))
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()

        else:  # если "РУЧНОЙ РЕЖИМ" включен
            # выключаем "РУЧНОЙ РЕЖИМ"
            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            #self.root_window.BTN_MANUAL['state'] = 'normal'
            #self.root_window.BTN_MANUAL.bind('<Button-1>', lambda e, mode="manual": self.__manual_click(e, ))

            # отображаем
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            #self.root_window.BTN_DEMO["state"] = "normal"
            #self.root_window.BTN_DEMO.bind('<Button-1>', lambda e, mode="manual": self.__demo_click(e, ))

            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS["state"] = "normal"
            self.root_window.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="manual": self.__inspections_click(e, ))

            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
            self.root_window.BTN_SETTINGS["state"] = "normal"
            self.root_window.BTN_SETTINGS.bind('<Button-1>', lambda e, mode="settings": self.__settings_click(e, ))

            # прячем
            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()

        self.commands['manual_click']()
        self.__sync_main_buttons()
        self.__sync_zoom_panel()
        self.__sync_focus_controls()

    # нажатие на кнопку "ОБСЛЕДОВАНИЯ"
    def __inspections_click(self, event):
        if not self.root_window.BTN_INSPECTIONS.getvar('flag_inspections'):  # если режим "ОБСЛЕДОВАНИЯ" не включен
            # включаем режим "ОБСЛЕДОВАНИЯ"
            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', True)
            self.root_window.BTN_INSPECTIONS['state'] = 'normal'
            self.root_window.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="manual": self.__inspections_click(e, ))

            # прячем
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            #self.root_window.BTN_DEMO['state'] = 'disabled'
            #self.root_window.BTN_DEMO.unbind('<Button 1>')

            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            #self.root_window.BTN_MANUAL["state"] = "disabled"
            #self.root_window.BTN_MANUAL.unbind("<Button 1>")

            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
            self.root_window.BTN_SETTINGS['state'] = 'disabled'
            self.root_window.BTN_SETTINGS.unbind('<Button 1>')

            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_FILL_R.pack_forget()
            self.root_window.BTN_FILL.pack_forget()

            # отображаем
            self.root_window.BTN_CAM.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_CAM.configure(text="📹", image=self.pixel)
            self.root_window.BTN_CAM.setvar('flag_cam', False)
            self.root_window.BTN_CAM["state"] = "disabled"
            self.root_window.BTN_CAM.unbind('<Button-1>')

            self.root_window.BTN_MANUAL_ID.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_MANUAL_ID.configure(text="👤", image=self.pixel)
            self.root_window.BTN_MANUAL_ID.setvar('flag_manual_id', False)
            self.root_window.BTN_MANUAL_ID["state"] = "normal"
            self.root_window.BTN_MANUAL_ID.bind('<Button-1>', lambda e, mode="manual_id": self.__manual_id_click(e, ))

            self.root_window.BTN_ACCOUNTING.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_ACCOUNTING.configure(text="📜", image=self.pixel)
            self.root_window.BTN_ACCOUNTING.setvar('flag_accounting', False)
            self.root_window.BTN_ACCOUNTING["state"] = "normal"
            self.root_window.BTN_ACCOUNTING.bind('<Button-1>', lambda e, mode="accounting": self.__report_click(e, ))

            # Включение панели зума и видимости фокус-блоков согласно новой логике
            self.__sync_zoom_panel()
            self.__sync_focus_controls()
            #self.root_window.BTN_ACCOUNTING["state"] = "normal"


            # Переход к следующему шагу workflow
            if self.workflow_step == 1:
                self.workflow_step = 2
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()
        else:  # если режим "ОБСЛЕДОВАНИЯ" включен
            # Возврат к предыдущему шагу workflow
            if self.workflow_step >= 2:
                self.workflow_step = 1
            # выключаем режим "ОБСЛЕДОВАНИЯ"
            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS["state"] = "normal"
            self.root_window.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="manual": self.__inspections_click(e, ))

            # отображаем
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            #self.root_window.BTN_DEMO["state"] = "disabled" # временно!
            ##self.root_window.BTN_DEMO.bind('<Button-1>', lambda e, mode="manual": self.__demo_click(e, ))

            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            #self.root_window.BTN_MANUAL["state"] = "disabled" # временно!
            ##self.root_window.BTN_MANUAL.bind('<Button-1>', lambda e, mode="manual": self.__manual_click(e, ))

            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
            self.root_window.BTN_SETTINGS["state"] = "normal" # временно!
            self.root_window.BTN_SETTINGS.bind('<Button-1>', lambda e, mode="settings": self.__settings_click(e, ))

            # прячем
            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()
            # Скрытие панели зума и фокус-блоков согласно новой логике
            self.__sync_zoom_panel()
            self.__sync_focus_controls()

        self.__sync_main_buttons()
        self.commands['inspection_click']()

    # нажатие на кнопку "НАСТРОЙКИ"
    def __settings_click(self, event):
        self.commands['settings_click']()
        if not self.root_window.BTN_SETTINGS.getvar('flag_settings'):  # если режим "НАСТРОЙКИ" не включен
            # включаем режим "НАСТРОЙКИ"
            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', True)
            self.root_window.BTN_SETTINGS['state'] = 'normal'
            self.root_window.BTN_SETTINGS.bind('<Button-1>', lambda e, mode="settings": self.__settings_click(e, ))

            # прячем
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            #self.root_window.BTN_DEMO['state'] = 'disabled'
            #self.root_window.BTN_DEMO.unbind('<Button 1>')

            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            #self.root_window.BTN_MANUAL["state"] = "disabled"
            #self.root_window.BTN_MANUAL.unbind("<Button 1>")

            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS['state'] = 'disabled'
            self.root_window.BTN_INSPECTIONS.unbind('<Button 1>')

            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()

            # создание окна настроек камер
            setting_cam_toplevel = tk.Toplevel(self.master)
            setting_cam_toplevel.title('КАЛИБРАТОР СТЕРЕОКАМЕРЫ')
            setting_cam_toplevel.geometry("1920x1080+0+0")
            setting_cam_toplevel.configure(bg=self.theme.window_bg)
            # Добавляем обработчик закрытия окна
            setting_cam_toplevel.protocol("WM_DELETE_WINDOW", self.__close_settings_window)
            self.setting_cam_win = SettingCamWindow(master=setting_cam_toplevel, images=self.images, commands=self.commands, params=self.config['config']['cam'], theme=self.theme)
            self.setting_cam_toplevel = setting_cam_toplevel  # Сохраняем ссылку на Toplevel окно
            setting_cam_toplevel.transient(self.master)
            setting_cam_toplevel.wait_visibility()
            setting_cam_toplevel.grab_set()
            setting_cam_toplevel.focus_set()
            #self.setting_cam_toplevel.wait_window()
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()

        else:  # если режим "НАСТРОЙКИ" включен
            # выключаем режим "НАСТРОЙКИ"
            self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
            self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
            self.root_window.BTN_SETTINGS["state"] = "normal"
            self.root_window.BTN_SETTINGS.bind('<Button-1>', lambda e, mode="settings": self.__settings_click(e, ))
            # Возвращаем кнопку в "отжатое" состояние
            self.root_window.BTN_SETTINGS.configure(relief=tk.RAISED)

            # отображаем
            #self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            #self.root_window.BTN_DEMO.setvar('flag_demo', False)
            #self.root_window.BTN_DEMO["state"] = "normal"
            #self.root_window.BTN_DEMO.bind('<Button-1>', lambda e, mode="manual": self.__demo_click(e, ))

            #self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            #self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            #self.root_window.BTN_MANUAL["state"] = "normal"
            #self.root_window.BTN_MANUAL.bind('<Button-1>', lambda e, mode="manual": self.__manual_click(e, ))

            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS["state"] = "normal"
            self.root_window.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="manual": self.__inspections_click(e, ))

            # прячем
            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()
            try:
                if hasattr(self, 'setting_cam_toplevel'):
                    self.setting_cam_toplevel.destroy()
                    self.setting_cam_toplevel.update()
            except:
                pass
            # Сброс workflow при выходе из настроек
            if self.workflow_step > 0:
                self.workflow_step = 1
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()

    # обработчик закрытия окна настроек камеры
    def __close_settings_window(self):
        """Обработчик закрытия окна настроек камеры через крестик"""
        # Вызываем команду для установки режима ожидания
        self.commands['settings_click']()
        
        # Выключаем режим "НАСТРОЙКИ"
        self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
        self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
        self.root_window.BTN_SETTINGS["state"] = "normal"
        self.root_window.BTN_SETTINGS.bind('<Button-1>', lambda e, mode="settings": self.__settings_click(e, ))
        # Возвращаем кнопку в "отжатое" состояние
        self.root_window.BTN_SETTINGS.configure(relief=tk.RAISED)

        # Отображаем кнопку "ОБСЛЕДОВАНИЯ"
        self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
        self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
        self.root_window.BTN_INSPECTIONS["state"] = "normal"
        self.root_window.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="manual": self.__inspections_click(e, ))

        # Прячем дополнительные кнопки
        self.root_window.BTN_CAM.pack_forget()
        self.root_window.BTN_REDNESS.pack_forget()
        self.root_window.BTN_PUPIL.pack_forget()
        self.root_window.BTN_NYSTAGMUS.pack_forget()
        self.root_window.BTN_ODG.pack_forget()
        self.root_window.BTN_BREAK.pack_forget()
        self.root_window.BTN_MANUAL_ID.pack_forget()
        self.root_window.BTN_ACCOUNTING.pack_forget()
        
        # Закрываем окно
        try:
            if hasattr(self, 'setting_cam_toplevel'):
                self.setting_cam_toplevel.destroy()
        except:
            pass
        
        # Сброс workflow при выходе из настроек
        if self.workflow_step > 0:
            self.workflow_step = 1
        self.__sync_main_buttons()
        self.__sync_zoom_panel()
        self.__sync_focus_controls()

    # нажатие на кнопку "ДАТАСЕТ"
    def __dataset_click(self, event):
        self.commands['dataset_click']()
        if not self.root_window.BTN_DATASET.getvar('flag_dataset'):  # если режим "ДАТАСЕТ" не включен
            # включаем режим "ДАТАСЕТ"
            self.root_window.BTN_DATASET.configure(text=self.theme.button_texts["dataset"], image=self.pixel)
            self.root_window.BTN_DATASET.setvar('flag_dataset', True)
            self.root_window.BTN_DATASET['state'] = 'normal'
            self.root_window.BTN_DATASET.bind('<Button-1>', lambda e, mode="dataset": self.__dataset_click(e, ))

            # прячем
            # self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            # self.root_window.BTN_DEMO.setvar('flag_demo', False)
            # self.root_window.BTN_DEMO['state'] = 'disabled'
            # self.root_window.BTN_DEMO.unbind('<Button 1>')

            # self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            # self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            # self.root_window.BTN_MANUAL["state"] = "disabled"
            # self.root_window.BTN_MANUAL.unbind("<Button 1>")

            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS['state'] = 'disabled'
            self.root_window.BTN_INSPECTIONS.unbind('<Button 1>')

            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()

            # создание окна настроек камер
            dataset_collector_toplevel = tk.Toplevel(self.master)
            dataset_collector_toplevel.title('НАБОР СЫРЫХ ДАННЫХ ДЛЯ ДАТАСЕТА')
            dataset_collector_toplevel.geometry("1920x1080+0+0")
            dataset_collector_toplevel.configure(bg=self.theme.window_bg)
            dataset_collector_toplevel.protocol("WM_DELETE_WINDOW", self.__close_dataset_collector_window)
            self.dataset_collector_win = DatasetCollectorWindow(master=dataset_collector_toplevel, images=self.images, commands=self.commands, params=self.config['config']['cam'], theme=self.theme)
            self.dataset_collector_toplevel = dataset_collector_toplevel  # Сохраняем ссылку на Toplevel окно
            dataset_collector_toplevel.transient(self.master)
            dataset_collector_toplevel.wait_visibility()
            dataset_collector_toplevel.grab_set()
            dataset_collector_toplevel.focus_set()
            # self.dataset_collector_toplevel.wait_window()
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()

        else:  # если режим "ДАТАСЕТ" включен
            # выключаем режим "ДАТАСЕТ"
            self.root_window.BTN_DATASET.configure(text=self.theme.button_texts["dataset"], image=self.pixel)
            self.root_window.BTN_DATASET.setvar('flag_dataset', False)
            self.root_window.BTN_DATASET["state"] = "normal"
            self.root_window.BTN_DATASET.bind('<Button-1>', lambda e, mode="dataset": self.__dataset_click(e, ))
            # Возвращаем кнопку в "отжатое" состояние
            self.root_window.BTN_DATASET.configure(relief=tk.RAISED)

            # отображаем
            # self.root_window.BTN_DEMO.configure(text="📺", image=self.pixel)
            # self.root_window.BTN_DEMO.setvar('flag_demo', False)
            # self.root_window.BTN_DEMO["state"] = "normal"
            # self.root_window.BTN_DEMO.bind('<Button-1>', lambda e, mode="manual": self.__demo_click(e, ))

            # self.root_window.BTN_MANUAL.configure(text="✋", image=self.pixel)
            # self.root_window.BTN_MANUAL.setvar('flag_manual', False)
            # self.root_window.BTN_MANUAL["state"] = "normal"
            # self.root_window.BTN_MANUAL.bind('<Button-1>', lambda e, mode="manual": self.__manual_click(e, ))

            self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
            self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
            self.root_window.BTN_INSPECTIONS["state"] = "normal"
            self.root_window.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="manual": self.__inspections_click(e, ))

            # прячем
            self.root_window.BTN_CAM.pack_forget()
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()
            self.root_window.BTN_MANUAL_ID.pack_forget()
            self.root_window.BTN_ACCOUNTING.pack_forget()
            try:
                if hasattr(self, 'dataset_collector_toplevel'):
                    self.dataset_collector_toplevel.destroy()
                    self.dataset_collector_toplevel.update()
            except:
                pass
            # Сброс workflow при выходе из настроек
            if self.workflow_step > 0:
                self.workflow_step = 1
            self.__sync_main_buttons()
            self.__sync_zoom_panel()
            self.__sync_focus_controls()

    # обработчик закрытия окна датасета
    def __close_dataset_collector_window(self):
        """Обработчик закрытия окна датасета через крестик"""
        # Вызываем команду для установки режима ожидания
        self.commands['dataset_click']()

        # Выключаем режим "ДАТАСЕТ"
        self.root_window.BTN_DATASET.configure(text=self.theme.button_texts["dataset"], image=self.pixel)
        self.root_window.BTN_DATASET.setvar('flag_dataset', False)
        self.root_window.BTN_DATASET["state"] = "normal"
        self.root_window.BTN_DATASET.bind('<Button-1>', lambda e, mode="dataset": self.__dataset_click(e, ))
        # Возвращаем кнопку в "отжатое" состояние
        self.root_window.BTN_DATASET.configure(relief=tk.RAISED)

        # Отображаем кнопку "ОБСЛЕДОВАНИЯ"
        self.root_window.BTN_INSPECTIONS.configure(text="🔬", image=self.pixel)
        self.root_window.BTN_INSPECTIONS.setvar('flag_inspections', False)
        self.root_window.BTN_INSPECTIONS["state"] = "normal"
        self.root_window.BTN_INSPECTIONS.bind('<Button-1>', lambda e, mode="inspections": self.__inspections_click(e, ))

        # Отображаем кнопку "НАСТРОЙКИ"
        self.root_window.BTN_SETTINGS.configure(text="⚙️", image=self.pixel)
        self.root_window.BTN_SETTINGS.setvar('flag_settings', False)
        self.root_window.BTN_SETTINGS["state"] = "normal"
        self.root_window.BTN_SETTINGS.bind('<Button-1>', lambda e, mode="settings": self.__settings_click(e, ))

        # Прячем дополнительные кнопки
        self.root_window.BTN_CAM.pack_forget()
        self.root_window.BTN_REDNESS.pack_forget()
        self.root_window.BTN_PUPIL.pack_forget()
        self.root_window.BTN_NYSTAGMUS.pack_forget()
        self.root_window.BTN_ODG.pack_forget()
        self.root_window.BTN_BREAK.pack_forget()
        self.root_window.BTN_MANUAL_ID.pack_forget()
        self.root_window.BTN_ACCOUNTING.pack_forget()

        # Закрываем окно
        try:
            if hasattr(self, 'dataset_collector_toplevel'):
                self.dataset_collector_toplevel.destroy()
        except:
            pass

        # Сброс workflow при выходе из настроек
        if self.workflow_step > 0:
            self.workflow_step = 1
        self.__sync_main_buttons()
        self.__sync_zoom_panel()
        self.__sync_focus_controls()

    # нажатие на кнопку "ВЫКЛЮЧЕНИЕ"
    def __exit_click(self, event):
        if self.root_window.BTN_EXIT.getvar('flag_exit'):
            self.root_window.BTN_EXIT.configure(text="🚪", image=self.pixel)
            self.root_window.BTN_EXIT.setvar('flag_exit', False)
        else:
            self.root_window.BTN_EXIT.configure(text="🚪", image=self.pixel)
            self.root_window.BTN_EXIT.setvar('flag_exit', True)
        self.commands['exit_click']()




    # нажатие на кнопку "ВЫБРАТЬ ИСТОЧНИК: КАМЕРА"
    def __cam_click(self, event):
        if not self.root_window.BTN_CAM.getvar('flag_cam'):  # если источник "КАМЕРА" не выбран
            # включаем источник "КАМЕРА"
            self.root_window.BTN_CAM.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_CAM.configure(text="📹", image=self.pixel)
            self.root_window.BTN_CAM.setvar('flag_cam', True)
            self.root_window.BTN_CAM["state"] = "normal"
            self.root_window.BTN_CAM.bind('<Button-1>', lambda e, mode="cam": self.__cam_click(e, ))

            # Переход к следующему шагу workflow
            if self.workflow_step == 3:
                self.workflow_step = 4

            # отображаем
            if self.root_window.BTN_INSPECTIONS.getvar('flag_inspections'):
                self.root_window.BTN_REDNESS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
                self.root_window.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
                #self.root_window.BTN_NYSTAGMUS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
                self.root_window.BTN_ODG.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
                self.root_window.BTN_BREAK.pack(anchor='s', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
                #self.root_window.ZOOM_PANEL["state"] = "normal"

        else:  # если выбран источник "КАМЕРА"
            # выключаем источник "КАМЕРА"
            # Возврат к предыдущему шагу workflow
            if self.workflow_step >= 4:
                self.workflow_step = 3
            self.root_window.BTN_CAM.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_CAM.configure(text="📹", image=self.pixel)
            self.root_window.BTN_CAM.setvar('flag_cam', False)
            self.root_window.BTN_CAM["state"] = "normal"
            self.root_window.BTN_CAM.bind('<Button-1>', lambda e, mode="cam": self.__cam_click(e, ))
            #self.root_window.ZOOM_PANEL["state"] = "disabled"

            # прячем
            self.root_window.BTN_REDNESS.pack_forget()
            self.root_window.BTN_PUPIL.pack_forget()
            self.root_window.BTN_NYSTAGMUS.pack_forget()
            self.root_window.BTN_ODG.pack_forget()
            self.root_window.BTN_BREAK.pack_forget()

        self.__sync_main_buttons()
        self.__sync_zoom_panel()
        self.__sync_focus_controls()
        self.commands['cam_click']()

    # нажатие на кнопку "РЕЖИМ ПОКРАСНЕНИЯ"
    def __redness_click(self, event):
        if not self.root_window.BTN_REDNESS.getvar('flag_redness'):  # если "РЕЖИМ ПОКРАСНЕНИЯ" не выбран
            # включаем "РЕЖИМ ПОКРАСНЕНИЯ"
            self.root_window.BTN_REDNESS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_REDNESS.configure(text="🔴", image=self.pixel)
            self.root_window.BTN_REDNESS.setvar('flag_redness', True)
            self.root_window.BTN_REDNESS["state"] = "normal"
            self.root_window.BTN_REDNESS.unbind('<Button-1>')

            # прячем
            self.root_window.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_PUPIL.configure(text="👁", image=self.pixel)
            self.root_window.BTN_PUPIL.setvar('flag_pupil', False)
            self.root_window.BTN_PUPIL["state"] = "disabled"
            self.root_window.BTN_PUPIL.unbind('<Button-1>')

            #self.root_window.BTN_NYSTAGMUS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            #self.root_window.BTN_NYSTAGMUS.configure(image=self.images['btn_img_nystagmus_disable'])
            #self.root_window.BTN_NYSTAGMUS.setvar('flag_nystagmus', False)
            #self.root_window.BTN_NYSTAGMUS["state"] = "disabled"
            #self.root_window.BTN_NYSTAGMUS.unbind('<Button-1>')

            self.root_window.BTN_ODG.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_ODG.configure(text="👀", image=self.pixel)
            self.root_window.BTN_ODG.setvar('flag_odg', False)
            self.root_window.BTN_ODG["state"] = "disabled"
            self.root_window.BTN_ODG.unbind('<Button-1>')

            self.root_window.BTN_MANUAL_ID.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_MANUAL_ID.configure(text="👤", image=self.pixel)
            self.root_window.BTN_MANUAL_ID.setvar('flag_manual_id', False)
            self.root_window.BTN_MANUAL_ID["state"] = "disabled"
            self.root_window.BTN_MANUAL_ID.unbind('<Button-1>')

            self.root_window.BTN_ACCOUNTING.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_ACCOUNTING.configure(text="📜", image=self.pixel)
            self.root_window.BTN_ACCOUNTING.setvar('flag_accounting', False)
            self.root_window.BTN_ACCOUNTING["state"] = "disabled"
            self.root_window.BTN_ACCOUNTING.unbind('<Button-1>')

            # отображаем
            self.root_window.BTN_BREAK.pack(anchor='s', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_BREAK.configure(text="❌", image=self.pixel)
            self.root_window.BTN_BREAK.setvar('flag_break', False)
            self.root_window.BTN_BREAK["state"] = "normal"
            self.root_window.BTN_BREAK.bind('<Button-1>', lambda e, mode="break": self.commands['__break_click'](e, ))

            # Переход к следующему шагу workflow
            if self.workflow_step == 4:
                self.workflow_step = 5
            self.__sync_main_buttons()
            self.commands['redness_click']()

    # нажатие на кнопку "РЕЖИМ ПУПИЛЛОМЕТРИЯ"
    def __pupilometry_click(self, event):
        if not self.root_window.BTN_PUPIL.getvar('flag_pupil'):  # если "РЕЖИМ ПУПИЛЛОМЕТРИЯ" не выбран
            # включаем "РЕЖИМ ПУПИЛЛОМЕТРИЯ"
            self.root_window.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_PUPIL.configure(text="👁", image=self.pixel)
            self.root_window.BTN_PUPIL.setvar('flag_pupil', True)
            self.root_window.BTN_PUPIL["state"] = "normal"
            self.root_window.BTN_PUPIL.unbind('<Button-1>')

            # прячем
            self.root_window.BTN_REDNESS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_REDNESS.configure(text="🔴", image=self.pixel)
            self.root_window.BTN_REDNESS.setvar('flag_redness', False)
            self.root_window.BTN_REDNESS["state"] = "disabled"
            self.root_window.BTN_REDNESS.unbind('<Button-1>')

            #self.root_window.BTN_NYSTAGMUS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            #self.root_window.BTN_NYSTAGMUS.configure(image=self.images['btn_img_nystagmus_disable'])
            #self.root_window.BTN_NYSTAGMUS.setvar('flag_nystagmus', False)
            #self.root_window.BTN_NYSTAGMUS["state"] = "disabled"
            #self.root_window.BTN_NYSTAGMUS.unbind('<Button-1>')

            self.root_window.BTN_ODG.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_ODG.configure(text="👀", image=self.pixel)
            self.root_window.BTN_ODG.setvar('flag_odg', False)
            self.root_window.BTN_ODG["state"] = "disabled"
            self.root_window.BTN_ODG.unbind('<Button-1>')

            self.root_window.BTN_MANUAL_ID.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_MANUAL_ID.configure(text="👤", image=self.pixel)
            self.root_window.BTN_MANUAL_ID.setvar('flag_manual_id', False)
            self.root_window.BTN_MANUAL_ID["state"] = "disabled"
            self.root_window.BTN_MANUAL_ID.unbind('<Button-1>')

            self.root_window.BTN_ACCOUNTING.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_ACCOUNTING.configure(text="📜", image=self.pixel)
            self.root_window.BTN_ACCOUNTING.setvar('flag_accounting', False)
            self.root_window.BTN_ACCOUNTING["state"] = "disabled"
            self.root_window.BTN_ACCOUNTING.unbind('<Button-1>')

            # отображаем
            self.root_window.BTN_BREAK.pack(anchor='s', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_BREAK.configure(text="❌", image=self.pixel)
            self.root_window.BTN_BREAK.setvar('flag_break', False)
            self.root_window.BTN_BREAK["state"] = "normal"
            self.root_window.BTN_BREAK.bind('<Button-1>', lambda e, mode="break": self.commands['__break_click'](e, ))

            # Переход к следующему шагу workflow
            if self.workflow_step == 5:
                self.workflow_step = 6
            self.__sync_main_buttons()
            self.commands['pupilometry_click']()

    # нажатие на кнопку "РЕЖИМ НИСТАГМОГРАФИЯ"
    def __nystagmus_click(self, event):
        if not self.root_window.BTN_NYSTAGMUS.getvar('flag_nystagmus'):  # если "РЕЖИМ НИСТАГМОГРАФИЯ" не выбран
            # включаем "РЕЖИМ НИСТАГМОГРАФИЯ"
            #self.root_window.BTN_NYSTAGMUS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            #self.root_window.BTN_NYSTAGMUS.configure(image=self.images['btn_img_nystagmus'])
            #self.root_window.BTN_NYSTAGMUS.setvar('flag_nystagmus', True)
            #self.root_window.BTN_NYSTAGMUS["state"] = "normal"
            #self.root_window.BTN_NYSTAGMUS.unbind('<Button-1>')

            # прячем
            self.root_window.BTN_REDNESS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_REDNESS.configure(text="🔴", image=self.pixel)
            self.root_window.BTN_REDNESS.setvar('flag_redness', False)
            self.root_window.BTN_REDNESS["state"] = "disabled"
            self.root_window.BTN_REDNESS.unbind('<Button-1>')

            self.root_window.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_PUPIL.configure(text="👁", image=self.pixel)
            self.root_window.BTN_PUPIL.setvar('flag_pupil', False)
            self.root_window.BTN_PUPIL["state"] = "disabled"
            self.root_window.BTN_PUPIL.unbind('<Button-1>')

            self.root_window.BTN_ODG.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_ODG.configure(text="👀", image=self.pixel)
            self.root_window.BTN_ODG.setvar('flag_odg', False)
            self.root_window.BTN_ODG["state"] = "disabled"
            self.root_window.BTN_ODG.unbind('<Button-1>')

            self.root_window.BTN_MANUAL_ID.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_MANUAL_ID.configure(text="👤", image=self.pixel)
            self.root_window.BTN_MANUAL_ID.setvar('flag_manual_id', False)
            self.root_window.BTN_MANUAL_ID["state"] = "disabled"
            self.root_window.BTN_MANUAL_ID.unbind('<Button-1>')

            self.root_window.BTN_ACCOUNTING.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_ACCOUNTING.configure(text="📜", image=self.pixel)
            self.root_window.BTN_ACCOUNTING.setvar('flag_accounting', False)
            self.root_window.BTN_ACCOUNTING["state"] = "disabled"
            self.root_window.BTN_ACCOUNTING.unbind('<Button-1>')

            # отображаем
            self.root_window.BTN_BREAK.pack(anchor='s', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_BREAK.configure(text="❌", image=self.pixel)
            self.root_window.BTN_BREAK.setvar('flag_break', False)
            self.root_window.BTN_BREAK["state"] = "normal"
            self.root_window.BTN_BREAK.bind('<Button-1>', lambda e, mode="break": self.commands['__break_click'](e, ))

    # нажатие на кнопку "РЕЖИМ ОДГ"
    def __odg_click(self, event):
        if not self.root_window.BTN_ODG.getvar('flag_odg'):  # если "РЕЖИМ ОДГ" не выбран
            # включаем "РЕЖИМ ОДГ"
            self.root_window.BTN_ODG.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_ODG.configure(text="👀", image=self.pixel)
            self.root_window.BTN_ODG.setvar('flag_odg', True)
            self.root_window.BTN_ODG["state"] = "normal"
            self.root_window.BTN_ODG.unbind('<Button-1>')

            # прячем
            self.root_window.BTN_REDNESS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_REDNESS.configure(text="🔴", image=self.pixel)
            self.root_window.BTN_REDNESS.setvar('flag_redness', False)
            self.root_window.BTN_REDNESS["state"] = "disabled"
            self.root_window.BTN_REDNESS.unbind('<Button-1>')

            self.root_window.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_PUPIL.configure(text="👁", image=self.pixel)
            self.root_window.BTN_PUPIL.setvar('flag_pupil', False)
            self.root_window.BTN_PUPIL["state"] = "disabled"
            self.root_window.BTN_PUPIL.unbind('<Button-1>')

            #self.root_window.BTN_NYSTAGMUS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            #self.root_window.BTN_NYSTAGMUS.configure(image=self.images['btn_img_nystagmus_disable'])
            #self.root_window.BTN_NYSTAGMUS.setvar('flag_nystagmus', False)
            #self.root_window.BTN_NYSTAGMUS["state"] = "disabled"
            #self.root_window.BTN_NYSTAGMUS.unbind('<Button-1>')

            self.root_window.BTN_MANUAL_ID.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
            self.root_window.BTN_MANUAL_ID.configure(text="👤", image=self.pixel)
            self.root_window.BTN_MANUAL_ID.setvar('flag_manual_id', False)
            self.root_window.BTN_MANUAL_ID["state"] = "disabled"
            self.root_window.BTN_MANUAL_ID.unbind('<Button-1>')

            self.root_window.BTN_ACCOUNTING.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_ACCOUNTING.configure(text="📜", image=self.pixel)
            self.root_window.BTN_ACCOUNTING.setvar('flag_accounting', False)
            self.root_window.BTN_ACCOUNTING["state"] = "disabled"
            self.root_window.BTN_ACCOUNTING.unbind('<Button-1>')

            # отображаем
            self.root_window.BTN_BREAK.pack(anchor='s', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.root_window.BTN_BREAK.configure(text="❌", image=self.pixel)
            self.root_window.BTN_BREAK.setvar('flag_break', False)
            self.root_window.BTN_BREAK["state"] = "normal"
            self.root_window.BTN_BREAK.bind('<Button-1>', lambda e, mode="break": self.commands['__break_click'](e, ))

            # Переход к следующему шагу workflow
            if self.workflow_step == 6:
                self.workflow_step = 7
            self.__sync_main_buttons()
            self.commands['odg_click']()

    # изменение состояния кнопок при нажатии на кнопку "ПРЕРВАТЬ ТЕКУЩУЮ МЕТОДИКУ ОБСЛЕДОВАНИЯ"
    def break_ui(self):
        self.root_window.BTN_REDNESS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
        self.root_window.BTN_REDNESS.configure(text="🔴", image=self.pixel)
        self.root_window.BTN_REDNESS.setvar('flag_redness', False)
        self.root_window.BTN_REDNESS["state"] = "normal"
        self.root_window.BTN_REDNESS.bind('<Button-1>', lambda e, mode="redness": self.commands['__redness_click'](e, ))

        self.root_window.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
        self.root_window.BTN_PUPIL.configure(text="👁", image=self.pixel)
        self.root_window.BTN_PUPIL.setvar('flag_pupil', False)
        self.root_window.BTN_PUPIL["state"] = "normal"
        self.root_window.BTN_PUPIL.bind('<Button-1>', lambda e, mode="pupil": self.commands['__pupilometry_click'](e, ))

        #self.root_window.BTN_NYSTAGMUS.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
        #self.root_window.BTN_NYSTAGMUS.configure(image=self.images['btn_img_nystagmus_disable'])
        #self.root_window.BTN_NYSTAGMUS.setvar('flag_nystagmus', False)
        #self.root_window.BTN_NYSTAGMUS["state"] = "disabled"
        #self.root_window.BTN_NYSTAGMUS.bind('<Button-1>', lambda e, mode="nystagmus": self.commands['__nystagmus_click'](e, ))

        self.root_window.BTN_ODG.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
        self.root_window.BTN_ODG.configure(text="👀", image=self.pixel)
        self.root_window.BTN_ODG.setvar('flag_odg', False)
        self.root_window.BTN_ODG["state"] = "normal"
        self.root_window.BTN_ODG.bind('<Button-1>', lambda e, mode="odg": self.commands['__odg_click'](e, ))

        self.root_window.BTN_MANUAL_ID.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.root_window.BTN_MANUAL_ID.configure(text="👤", image=self.pixel)
        self.root_window.BTN_MANUAL_ID.setvar('flag_manual_id', False)
        self.root_window.BTN_MANUAL_ID["state"] = "normal"
        self.root_window.BTN_MANUAL_ID.bind('<Button-1>', lambda e, mode="manual_id": self.__manual_id_click(e, ))

        self.root_window.BTN_ACCOUNTING.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
        self.root_window.BTN_ACCOUNTING.configure(text="📜", image=self.pixel)
        self.root_window.BTN_ACCOUNTING.setvar('flag_accounting', False)
        self.root_window.BTN_ACCOUNTING["state"] = "normal"
        self.root_window.BTN_ACCOUNTING.bind('<Button-1>', lambda e, mode="accounting": self.__report_click(e, ))
        self.__sync_main_buttons()

    # нажатие на кнопку "ПРЕРВАТЬ ТЕКУЩУЮ МЕТОДИКУ ОБСЛЕДОВАНИЯ"
    def __break_click(self, event):
        self.break_ui()
        self.commands['break_click']()

    # нажатие на кнопки подсветки камеры
    def __led_cam_click(self, event, color="off"):
        self.btns_color = ("red", "green", "blue", "white", "ir", "flash", "ring")
        self.led_color = (self.commands['led_red'], self.commands['led_green'], self.commands['led_blue'], self.commands['led_white'], self.commands['led_ir'], self.commands['led_flash'], self.commands['led_ring_all'])
        self.btns_color_tuple = (self.dataset_collector_win.BTN_RED, self.dataset_collector_win.BTN_GREEN, self.dataset_collector_win.BTN_BLUE, self.dataset_collector_win.BTN_WHITE, self.dataset_collector_win.BTN_IR, self.dataset_collector_win.BTN_FLASH, self.dataset_collector_win.BTN_RING)
        for c, b, l in zip(self.btns_color, self.btns_color_tuple, self.led_color):
            if c == 'flash':
                t = '🗲'
            elif c == 'ring':
                t = '⭕'
            else:
                t = '💡'
            if (c == color):
                if not (b.getvar('color') == color):
                    b.setvar('color', color)
                    clr = self.theme.header if c == 'white' else self.theme.header_text
                    b.configure(bg = self.theme.window_bg, fg=clr, text=t, image=self.images['btn_img_' + c], font=('Arial', self.scale(18), 'bold'))
                    #b.configure(image=self.images['btn_img_' + c])
                    l() if not color == "flash" else l(0.05)
                else:
                    b.setvar('color', 'none')
                    clrd = c if c in ["red", "green", "blue", "white"] else self.theme.header
                    b.configure(bg=self.theme.window_bg, fg=clrd, text=t, image=self.images['btn_img_angle_disable'], font=('Arial', self.scale(18)))
                    #b.configure(image=self.images['btn_img_' + c + '_disable'])
                    l() if not color == "flash" else l(0.05)
            else:
                clrd = c if c in ["red", "green", "blue", "white"] else self.theme.header
                b.configure(bg=self.theme.window_bg, fg=clrd, text=t, image=self.images['btn_img_angle_disable'], font=('Arial', self.scale(18)))
                #b.configure(image=self.images['btn_img_' + c + '_disable'])

    # нажатие на кнопки подсветки кольца
    def __led_angle_click(self, event, angle='off'):
        self.btns_angle = ('0', '45', '90', '135', '180', '225', '270', '315', 'off')
        self.btns_angle_tuple = (
        self.root_window.btn_0, self.root_window.btn_45, self.root_window.btn_90, self.root_window.btn_135,
        self.root_window.btn_180, self.root_window.btn_225, self.root_window.btn_270, self.root_window.btn_315)
        for a, b in zip(self.btns_angle, self.btns_angle_tuple):
            if (a == angle):
                if not (b.setvar('angle') == angle):
                    b.setvar('angle', angle)
                    b.configure(image=self.images['btn_img_angle'])
                    self.commands['led_angle_click'](angle)
                else:
                    b.setvar('color', 'none')
                    b.configure(image=self.images['btn_img_angle_disable'])
                    self.commands['led_angle_click']('off')
            else:
                if not a=='off':
                    b.configure(image=self.images['btn_img_angle_disable'])

    # нажатие на кнопку "РУЧНАЯ ИДЕНТИФИКАЦИЯ"
    def __manual_id_click(self, event):
        self.MANUAL_IDENTIFICATION_WINDOW = tk.Toplevel(self.master)
        self.MANUAL_IDENTIFICATION_WINDOW.title('ИДЕНТИФИКАЦИЯ ОБСЛЕДУЕМОГО')
        self.MANUAL_IDENTIFICATION_WINDOW.geometry("320x300+1450+60")
        self.MANUAL_IDENTIFICATION_WINDOW.configure(bg='#ccc')
        # Добавляем обработчик закрытия окна
        self.MANUAL_IDENTIFICATION_WINDOW.protocol("WM_DELETE_WINDOW", self.on_close_manual_id_win)
        self.manual_identification_win = ManualIdentificationWindow(master=self.MANUAL_IDENTIFICATION_WINDOW,
                                                                    images=self.images, commands=self.commands)

        def key_event(event):
            if event.keysym in ['Return', 'KP_Enter']:
                self.__manual_identification_window_click(event)
                return 'break'
            if event.keysym == 'Escape':
                self.on_close_manual_id_win()

        self.MANUAL_IDENTIFICATION_WINDOW.transient(self.master)
        self.MANUAL_IDENTIFICATION_WINDOW.wait_visibility()
        # self.MANUAL_IDENTIFICATION_WINDOW.wm_attributes("-topmost", True)
        self.MANUAL_IDENTIFICATION_WINDOW.grab_set()
        self.MANUAL_IDENTIFICATION_WINDOW.focus_set()
        self.manual_identification_win.TEXTBOX_PHONE.focus()
        self.manual_identification_win.TEXTBOX_PHONE.bind("<Key>", key_event)
        self.MANUAL_IDENTIFICATION_WINDOW.wait_window()
        
        # Используем after() для отложенного обновления состояния кнопки
        def fix_button_state():
            self.__sync_main_buttons()
            self.root_window.BTN_MANUAL_ID.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_MANUAL_ID.update_idletasks()
        
        self.master.after(10, fix_button_state)
        self.__sync_main_buttons()

    # обработчик закрытия окна идентификации
    def on_close_manual_id_win(self):
        """Обработчик закрытия окна идентификации через крестик или Escape"""
        # Освобождаем grab перед закрытием окна
        try:
            if hasattr(self, 'MANUAL_IDENTIFICATION_WINDOW'):
                self.MANUAL_IDENTIFICATION_WINDOW.grab_release()
        except:
            pass
        try:
            if hasattr(self, 'MANUAL_IDENTIFICATION_WINDOW'):
                self.master.update_idletasks()
                self.MANUAL_IDENTIFICATION_WINDOW.destroy()
                self.MANUAL_IDENTIFICATION_WINDOW.update()
        except:
            pass
        
        # Используем after() для отложенного обновления состояния кнопки
        def fix_button_state():
            self.__sync_main_buttons()
            self.root_window.BTN_MANUAL_ID.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_MANUAL_ID.update_idletasks()
        
        self.master.after(10, fix_button_state)
        self.__sync_main_buttons()

    # нажатие на кнопку
    def __manual_identification_window_click(self, event):
        id = self.manual_identification_win.TEXTBOX_PHONE.get("1.0", "end-1c")
        info = self.commands['manual_id_click'](id)
        if not info is None:
            # Переход к следующему шагу workflow
            if self.workflow_step == 2:
                self.workflow_step = 3
            
            # Освобождаем grab перед закрытием окна
            try:
                self.MANUAL_IDENTIFICATION_WINDOW.grab_release()
            except:
                pass
            self.master.update_idletasks()
            self.MANUAL_IDENTIFICATION_WINDOW.destroy()
            self.MANUAL_IDENTIFICATION_WINDOW.update()
            
            # Используем after() для отложенного обновления состояния кнопки
            def fix_button_state():
                self.__sync_main_buttons()
                self.root_window.BTN_MANUAL_ID.configure(relief=tk.RAISED, overrelief=tk.RAISED)
                self.root_window.BTN_MANUAL_ID.update_idletasks()
            
            self.master.after(10, fix_button_state)
            self.__sync_main_buttons()
            
            self.after_identification()
        else:
            self.manual_identification_win.label_info_string_var.set(
                'Обследуемый с таким\n номером \n не зарегистрирован!')

    #
    def after_identification(self):
        # отображаем кнопку "ИСТОЧНИК КАМЕРА"
        self.root_window.BTN_CAM.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(0, 0), ipady=0)
        self.root_window.BTN_CAM.configure(text="📹", image=self.pixel)
        self.root_window.BTN_CAM.setvar('flag_cam', False)
        self.root_window.BTN_CAM["state"] = "normal"
        self.root_window.BTN_CAM.bind('<Button-1>', lambda e, mode="cam": self.__cam_click(e, ))

        # прячем
        self.root_window.BTN_REDNESS.pack_forget()
        self.root_window.BTN_PUPIL.pack_forget()
        self.root_window.BTN_NYSTAGMUS.pack_forget()
        self.root_window.BTN_ODG.pack_forget()
        self.root_window.BTN_BREAK.pack_forget()

        self.commands['reset']()

    #
    def on_close_edit_win(self):
        self.EDIT_WINDOW.destroy()
        self.EDIT_WINDOW.update()
        #print('***refresh***')
        #self.results_win.refresh()



    ####################################################################################################################
    # НАСТРОЙКИ КАМЕРЫ
    ####################################################################################################################

    #
    def __set_brightness(self, cam_index, value):
        brightness = int(value)
        self.commands['set_brightness'](cam_index, brightness)

    #
    def __set_contrast(self, cam_index, value):
        contrast = int(value)
        self.commands['set_contrast'](cam_index, contrast)

    #
    def __set_gain(self, cam_index, value):
        gain = int(value)
        self.commands['set_gain'](cam_index, gain)

    #
    def __set_saturation(self, cam_index, value):
        saturation = int(value)
        self.commands['set_saturation'](cam_index, saturation)

    #
    def __set_hue(self, cam_index, value):
        hue = int(value)
        self.commands['set_hue'](cam_index, hue)

    #
    def __set_gamma(self, cam_index, value):
        gamma = int(value)
        self.commands['set_gamma'](cam_index, gamma)

    #
    def __set_wbt_auto(self, cam_index, value):
        wbt_auto = int(value)
        self.commands['set_wbt_auto'](cam_index, wbt_auto)

    #
    def __set_wbt(self, cam_index, value):
        wbt = int(value)
        self.commands['set_wbt'](cam_index, wbt)

    #
    def __set_sharpness(self, cam_index, value):
        sharpness = int(value)
        self.commands['set_sharpness'](cam_index, sharpness)

    #
    def __set_exposure_auto(self, cam_index, value):
        exposure_auto = int(value)
        self.commands['set_exposure_auto'](cam_index, exposure_auto)

    #
    def __set_exposure_absolute(self, cam_index, value):
        exposure_absolute = int(value)
        self.commands['set_exposure_absolute'](cam_index, exposure_absolute)

    #
    def __set_backlight_compensation(self, cam_index, value):
        backlight_compensation = int(value)
        self.commands['set_backlight_compensation'](cam_index, backlight_compensation)



    ####################################################################################################################
    # НАБОР ДАТАСЕТОВ
    ####################################################################################################################


    def __get_datasets_names(self):
        text = 'СПИСОК ДАТАСЕТОВ:\n'
        names = self.commands['get_datasets_names']()
        for name in names:
            text = text + '➤ ' + name + '\n'
        return text

    def __get_dataset_tree(self):
        return self.commands['get_dataset_tree']

    def __get_dataset_tree_string(self):
        return self.commands['get_dataset_tree_string']

    def __get_dataset_info(self):
        return self.commands['get_dataset_info']

    def __refresh_dataset_status(self):
        """
        Обновляет статистику текущего датасета.
        """
        self.commands['refresh_dataset_status']()

    def __generate_dataset_filename(self, eye, extension='png'):
        """
        Генерирует имя файла для датасета по паттерну.
        """
        return self.commands['generate_dataset_filename'](eye, extension)

    def __generate_dataset_video_filename(self, eye, extension='mp4'):
        """
        Генерирует имя видео файла для датасета по паттерну.
        """
        return self.commands['generate_dataset_video_filename'](eye, extension)

    def __start_dataset_video_recording(self, filename):
        """
        Начинает запись видео для датасета.
        """
        return self.commands['start_dataset_video_recording'](filename)

    def __pause_dataset_video_recording(self):
        """
        Ставит запись видео для датасета на паузу.
        """
        return self.commands['pause_dataset_video_recording']()

    def __resume_dataset_video_recording(self):
        """
        Возобновляет запись видео для датасета.
        """
        return self.commands['resume_dataset_video_recording']()

    def __stop_dataset_video_recording(self):
        """
        Останавливает запись видео для датасета.
        """
        return self.commands['stop_dataset_video_recording']()

    def __set_current_dataset(self, name):
        """
        Установить текущий датасет по имени.
        """
        return self.commands['set_current_dataset'](name)

    def __update_dataset_info(self):
        """
        Обновляет информацию о датасете в окне dataset_collector_window после сохранения.
        """
        if hasattr(self, 'dataset_collector_win') and self.dataset_collector_win:
            self.dataset_collector_win.update_dataset_info_if_selected()




    # снимок
    def __make_snapshot(self, num_shots):
        return self.commands['make_snapshot'](num_shots)

    # снимок
    def __make_summshot(self, num_shots):
        return self.commands['make_summshot'](num_shots)

    # отключение камеры
    def __cap_release(self):
        self.commands['cap_release']()

    # получение списка доступных камер
    def __get_cameras(self):
        return self.commands['get_cameras']()

    # получение возможностей камеры
    def __get_camera_capabilities(self, camera_index):
        return self.commands['get_camera_capabilities'](camera_index)

    # сохранение параметров камеры в файл
    def __save_camera_params(self, params):
        self.commands['save_camera_params'](params)

    # загрузка параметров камеры из файла
    def __load_camera_params(self):
        return self.commands['load_camera_params']()

    #
    def __cam_config(self, config):
        self.commands['cam_config'](config)

    #
    def __cam_on(self):
        self.commands['cam_on']()

    #
    def __cam_off(self):
        self.commands['cam_off']()

    #
    def __get_accurate_fps(self):
        return self.commands['get_accurate_fps']()

    #
    def __get_camera_info(self):
        return self.commands['get_camera_info']()

    #
    def __get_current_frame(self):
        return self.commands['get_current_frame']()


    # проверка точки на выход за пределы
    def check_point(self, point):
        _point = [point[0], point[1]]
        if point[0] < 0:
            _point[0] = 0
        if point[0] > 1600:
            _point[0] = 1600
        if point[1] < 0:
            _point[1] = 0
        if point[1] > 900:
            _point[1] = 900
        return tuple(_point)

    # рисование
    def __drawing(self, event, img_path):
        if self.start_point:
            #try:
            self.end_point = (event.x, event.y)
            if self.mode_edit in ['iris', 'pupil']:
                _draw_img_cv = self.commands['drawing'](img=self.cv_img, mode='circle', start_point=self.start_point, end_point=self.end_point)
                _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
                self.edit_win.PANEL.configure(image=_img)
                self.edit_win.PANEL.image = _img
                self.edit_win.PANEL.update()
            elif self.mode_edit == 'fissure_width':
                if self.mode_draw == 'line':
                    if self.start_point:
                        self.end_point = (event.x, event.y)
                        self.end_point = self.check_point(self.end_point)
                        _draw_img_cv = self.commands['drawing'](img=self.cv_img, mode='line', start_point=self.start_point, end_point=self.end_point)
                        _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
                        self.edit_win.PANEL.configure(image=_img)
                        self.edit_win.PANEL.image = _img
                        self.edit_win.PANEL.update()
                    else:
                        self.start_point = (event.x, event.y)
                        self.start_point = self.check_point(self.start_point)

                #_draw_img_cv = self.commands['drawing'](img=self.cv_img, mode='obb', start_point=self.start_point, end_point=self.end_point)
            else:
                _draw_img_cv = self.commands['drawing'](img=self.cv_img, mode='line', start_point=self.start_point, end_point=self.end_point)
                _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
                self.edit_win.PANEL.configure(image=_img)
                self.edit_win.PANEL.image = _img
                self.edit_win.PANEL.update()
            #except Exception as err:
            #    print("[ERROR]: Ошибка рисования: ", err)
        else:
            self.start_point = (event.x, event.y)

    # начало рисования (нажатие на левую кнопку мыши)
    def __drawing_start(self, event, img_path):
        print('*****__drawing_start')
        if self.mode_draw == 'line':
            print('*****__drawing_start_line')
            self.cv_img = self.commands['drawing_start'](img_path=img_path)
            _img = ImageTk.PhotoImage(Image.fromarray(self.cv_img))
            self.start_point = None
            self.end_point = None
            self.edit_win.PANEL.configure(image=_img)
            self.edit_win.PANEL.image = _img
            self.edit_win.PANEL.update()
        if self.mode_draw == 'circle':
            self.start_point = None
            self.end_point = None

    # окончание рисования (отпускание левой кнопки мыши)
    def __drawing_end(self, event):
        if self.mode_edit == 'fissure_width':
            if self.mode_draw == 'obb_2':
                self.mode_draw = 'end'
                cursor_point = (event.x, event.y)
                _draw_img_cv = self.commands['drawing_moving'](img=self.cv_img, mode='end', start_point=self.start_point, end_point=self.end_point, cursor_point=cursor_point)

                _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
                self.edit_win.PANEL.configure(image=_img)
                self.edit_win.PANEL.image = _img
                self.edit_win.PANEL.update()
            if self.mode_draw == 'obb_1':
                self.mode_draw = 'obb_2'
            if self.mode_draw == 'line':
                self.mode_draw = 'obb_1'
        #self.commands['drawing_end'](mode=self.mode, start_point=self.start_point, end_point=self.end_point)
        #self.commands['drawing_end'](mode=self.mode, start_point=self.start_point, end_point=self.end_point)

    #
    def __drawing_moving(self, event):
        #try:
        cursor_point = (event.x, event.y)
        if event.x is not None and event.y is not None and self.start_point is not None and self.end_point is not None:
            if self.mode_draw == 'obb_1':
                if cursor_point[1] < self.end_point[1]:
                    _draw_img_cv = self.commands['drawing_moving'](img=self.cv_img, mode='obb_1', start_point=self.start_point,
                                                                   end_point=self.end_point,
                                                                   cursor_point=cursor_point)
                    _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
                    self.edit_win.PANEL.configure(image=_img)
                    self.edit_win.PANEL.image = _img
                    self.edit_win.PANEL.update()
            if self.mode_draw == 'obb_2':
                if cursor_point[1] > self.end_point[1]:
                    _draw_img_cv = self.commands['drawing_moving'](img=self.cv_img, mode='obb_2', start_point=self.start_point,
                                                                   end_point=self.end_point,
                                                                   cursor_point=cursor_point)
                    _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
                    self.edit_win.PANEL.configure(image=_img)
                    self.edit_win.PANEL.image = _img
                    self.edit_win.PANEL.update()
        #except Exception as err:
        #    print("[ERROR]: Ошибка рисования obb: ", err)






    #
    def get_draw_results_mode(self):
        mode = 'orig'
        if self.edit_win.BTN_IRIS.getvar('flag_iris') and not self.edit_win.BTN_PUPIL.getvar('flag_pupil') and not self.edit_win.BTN_FISSURE.getvar('flag_fissure') and not self.edit_win.BTN_VESSELS.getvar('flag_vessels'):
            mode = 'iris'
        if not self.edit_win.BTN_IRIS.getvar('flag_iris') and self.edit_win.BTN_PUPIL.getvar('flag_pupil') and not self.edit_win.BTN_FISSURE.getvar('flag_fissure') and not self.edit_win.BTN_VESSELS.getvar('flag_vessels'):
            mode = 'pupil'
        if not self.edit_win.BTN_IRIS.getvar('flag_iris') and not self.edit_win.BTN_PUPIL.getvar('flag_pupil') and self.edit_win.BTN_FISSURE.getvar('flag_fissure') and not self.edit_win.BTN_VESSELS.getvar('flag_vessels'):
            mode = 'fissure'
        if not self.edit_win.BTN_IRIS.getvar('flag_iris') and not self.edit_win.BTN_PUPIL.getvar('flag_pupil') and not self.edit_win.BTN_FISSURE.getvar('flag_fissure') and self.edit_win.BTN_VESSELS.getvar('flag_vessels'):
            mode = 'vessels'
        if self.edit_win.BTN_IRIS.getvar('flag_iris') and self.edit_win.BTN_PUPIL.getvar('flag_pupil') and not self.edit_win.BTN_FISSURE.getvar('flag_fissure') and not self.edit_win.BTN_VESSELS.getvar('flag_vessels'):
            mode = 'iris_pupil'
        if self.edit_win.BTN_IRIS.getvar('flag_iris') and not self.edit_win.BTN_PUPIL.getvar('flag_pupil') and self.edit_win.BTN_FISSURE.getvar('flag_fissure') and not self.edit_win.BTN_VESSELS.getvar('flag_vessels'):
            mode = 'iris_fissure'
        if not self.edit_win.BTN_IRIS.getvar('flag_iris') and self.edit_win.BTN_PUPIL.getvar('flag_pupil') and self.edit_win.BTN_FISSURE.getvar('flag_fissure') and not self.edit_win.BTN_VESSELS.getvar('flag_vessels'):
            mode = 'pupil_fissure'
        if self.edit_win.BTN_IRIS.getvar('flag_iris') and self.edit_win.BTN_PUPIL.getvar('flag_pupil') and self.edit_win.BTN_FISSURE.getvar('flag_fissure') and not self.edit_win.BTN_VESSELS.getvar('flag_vessels'):
            mode = 'iris_pupil_fissure'
        return mode

    #
    def __iris_click(self, event, img_path, eye):
        if not self.edit_win.BTN_IRIS.getvar('flag_iris'):
            self.reset_edit_buttons(img_path, eye)
            self.edit_win.BTN_IRIS.grid(row=0, column=0, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_IRIS.configure(image=self.images['btn_img_iris'])
            self.edit_win.BTN_IRIS.setvar('flag_iris', True)
            mode = self.get_draw_results_mode()
            self.edit_win.BTN_IRIS["state"] = "normal"
            self.edit_win.BTN_IRIS.bind('<Button-1>', lambda e, mode=mode: self.commands['__iris_click'](e, img_path, eye))
        else:
            self.edit_win.BTN_IRIS.grid(row=0, column=0, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_IRIS.configure(image=self.images['btn_img_iris_disable'])
            self.edit_win.BTN_IRIS.setvar('flag_iris', False)
            mode = self.get_draw_results_mode()
            self.edit_win.BTN_IRIS["state"] = "normal"
            self.edit_win.BTN_IRIS.bind('<Button-1>', lambda e, mode=mode: self.commands['__iris_click'](e, img_path, eye))
        self.draw_result_mode(img_path=img_path, mode=mode, eye=eye)

    #
    def __pupil_click(self, event, img_path, eye):
        if not self.edit_win.BTN_PUPIL.getvar('flag_pupil'):
            self.reset_edit_buttons(img_path, eye)
            self.edit_win.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.edit_win.BTN_PUPIL.configure(image=self.images['btn_img_pupil'])
            self.edit_win.BTN_PUPIL.setvar('flag_pupil', True)
            mode = self.get_draw_results_mode()
            self.edit_win.BTN_PUPIL["state"] = "normal"
            self.edit_win.BTN_PUPIL.bind('<Button-1>', lambda e, mode=mode: self.commands['__pupil_click'](e, img_path, eye))
        else:
            self.edit_win.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
            self.edit_win.BTN_PUPIL.configure(image=self.images['btn_img_pupil_disable'])
            self.edit_win.BTN_PUPIL.setvar('flag_pupil', False)
            mode = self.get_draw_results_mode()
            self.edit_win.BTN_PUPIL["state"] = "normal"
            self.edit_win.BTN_PUPIL.bind('<Button-1>', lambda e, mode=mode: self.commands['__pupil_click'](e, img_path, eye))
        self.draw_result_mode(img_path=img_path, mode=mode, eye=eye)

    #
    def __fissure_click(self, event, img_path, eye):
        if not self.edit_win.BTN_FISSURE.getvar('flag_fissure'):
            self.reset_edit_buttons(img_path, eye)
            self.edit_win.BTN_FISSURE.grid(row=0, column=2, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_FISSURE.configure(image=self.images['btn_img_fissure'])
            self.edit_win.BTN_FISSURE.setvar('flag_fissure', True)
            mode = self.get_draw_results_mode()
            self.edit_win.BTN_FISSURE["state"] = "normal"
            self.edit_win.BTN_FISSURE.bind('<Button-1>', lambda e, mode=mode: self.commands['__fissure_click'](e, img_path, eye))
        else:
            self.edit_win.BTN_FISSURE.grid(row=0, column=2, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_FISSURE.configure(image=self.images['btn_img_fissure_disable'])
            self.edit_win.BTN_FISSURE.setvar('flag_fissure', False)
            mode = self.get_draw_results_mode()
            self.edit_win.BTN_FISSURE["state"] = "normal"
            self.edit_win.BTN_FISSURE.bind('<Button-1>', lambda e, mode=mode: self.commands['__fissure_click'](e, img_path, eye))
        self.draw_result_mode(img_path=img_path, mode=mode, eye=eye)

    #
    def __vessels_click(self, event, img_path, eye):
        if not self.edit_win.BTN_VESSELS.getvar('flag_vessels'):
            self.reset_edit_buttons(img_path, eye)
            self.edit_win.BTN_VESSELS.grid(row=0, column=3, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_VESSELS.configure(image=self.images['btn_img_fissure'])
            self.edit_win.BTN_VESSELS.setvar('flag_vessels', True)
            mode = self.get_draw_results_mode()
            self.edit_win.BTN_VESSELS["state"] = "normal"
            self.edit_win.BTN_VESSELS.bind('<Button-1>', lambda e, mode=mode: self.commands['__vessels_click'](e, img_path, eye))
        else:
            self.edit_win.BTN_VESSELS.grid(row=0, column=3, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_VESSELS.configure(image=self.images['btn_img_fissure_disable'])
            self.edit_win.BTN_VESSELS.setvar('flag_vessels', False)
            mode = self.get_draw_results_mode()
            self.edit_win.BTN_VESSELS["state"] = "normal"
            self.edit_win.BTN_VESSELS.bind('<Button-1>', lambda e, mode=mode: self.commands['__vessels_click'](e, img_path, eye))
        self.draw_result_mode(img_path=img_path, mode=mode, eye=eye)

    # сбрасываем кнопки отображения
    def reset_show_buttons(self, img_path, eye):
        self.edit_win.BTN_IRIS.grid(row=0, column=0, padx=(10, 0), pady=(10, 0))
        self.edit_win.BTN_IRIS.configure(image=self.images['btn_img_iris_disable'])
        self.edit_win.BTN_IRIS.setvar('flag_iris', False)
        self.edit_win.BTN_IRIS["state"] = "normal"
        self.edit_win.BTN_IRIS.bind('<Button-1>', lambda e, mode='': self.commands['__iris_click'](e, img_path, eye))

        self.edit_win.BTN_PUPIL.pack(anchor='n', side='top', fill='none', expand=False, padx=0, pady=(self.btn_pady, 0), ipady=0)
        self.edit_win.BTN_PUPIL.configure(image=self.images['btn_img_pupil_disable'])
        self.edit_win.BTN_PUPIL.setvar('flag_pupil', False)
        self.edit_win.BTN_PUPIL["state"] = "normal"
        self.edit_win.BTN_PUPIL.bind('<Button-1>', lambda e, mode='': self.commands['__pupil_click'](e, img_path, eye))

        self.edit_win.BTN_FISSURE.grid(row=0, column=2, padx=(10, 0), pady=(10, 0))
        self.edit_win.BTN_FISSURE.configure(image=self.images['btn_img_fissure_disable'])
        self.edit_win.BTN_FISSURE.setvar('flag_fissure', False)
        self.edit_win.BTN_FISSURE["state"] = "normal"
        self.edit_win.BTN_FISSURE.bind('<Button-1>', lambda e, mode='': self.commands['__fissure_click'](e, img_path, eye))

        self.edit_win.BTN_VESSELS.grid(row=0, column=3, padx=(10, 0), pady=(10, 0))
        self.edit_win.BTN_VESSELS.configure(image=self.images['btn_img_fissure_disable'])
        self.edit_win.BTN_VESSELS.setvar('flag_vessels', False)
        self.edit_win.BTN_VESSELS["state"] = "normal"
        self.edit_win.BTN_VESSELS.bind('<Button-1>', lambda e, mode='': self.commands['__vessels_click'](e, img_path, eye))

    # сбрасываем кнопки редактирования
    def reset_edit_buttons(self, img_path, eye):
        self.edit_win.BTN_IRIS_EDIT.grid(row=1, column=0, padx=(10, 0), pady=(10, 0))
        self.edit_win.BTN_IRIS_EDIT.configure(image=self.images['btn_img_iris_edit_disable'])
        self.edit_win.BTN_IRIS_EDIT.setvar('flag_iris_edit', False)
        self.edit_win.BTN_IRIS_EDIT["state"] = "normal"
        self.edit_win.BTN_IRIS_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__iris_edit_click'](e, img_path, eye))

        self.edit_win.BTN_PUPIL_EDIT.grid(row=1, column=1, padx=(10, 0), pady=(10, 0))
        self.edit_win.BTN_PUPIL_EDIT.configure(image=self.images['btn_img_pupil_edit_disable'])
        self.edit_win.BTN_PUPIL_EDIT.setvar('flag_pupil_edit', False)
        self.edit_win.BTN_PUPIL_EDIT["state"] = "normal"
        self.edit_win.BTN_PUPIL_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__pupil_edit_click'](e, img_path, eye))

        self.edit_win.BTN_FISSURE_WIDTH_EDIT.grid(row=1, column=2, padx=(10, 0), pady=(10, 0))
        self.edit_win.BTN_FISSURE_WIDTH_EDIT.configure(image=self.images['btn_img_fissure_width_edit_disable'])
        self.edit_win.BTN_FISSURE_WIDTH_EDIT.setvar('flag_fissure_width_edit', False)
        self.edit_win.BTN_FISSURE_WIDTH_EDIT["state"] = "normal"
        self.edit_win.BTN_FISSURE_WIDTH_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__fissure_width_edit_click'](e, img_path, eye))

        self.edit_win.BTN_FISSURE_LENGHT_EDIT.grid(row=1, column=3, padx=(10, 0), pady=(10, 0))
        self.edit_win.BTN_FISSURE_LENGHT_EDIT.configure(image=self.images['btn_img_fissure_lenght_edit_disable'])
        self.edit_win.BTN_FISSURE_LENGHT_EDIT.setvar('flag_fissure_lenght_edit', False)
        self.edit_win.BTN_FISSURE_LENGHT_EDIT["state"] = "normal"
        self.edit_win.BTN_FISSURE_LENGHT_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__fissure_lenght_edit_click'](e, img_path, eye))

    # отображение элементов результата
    def draw_result_mode(self, img_path, mode, eye):
        self.cv_img = self.commands['draw_results'](img_path=img_path, mode=mode, eye=eye)
        _img = ImageTk.PhotoImage(Image.fromarray(self.cv_img))
        self.edit_win.PANEL.configure(image=_img)
        self.edit_win.PANEL.image = _img
        self.edit_win.PANEL.update()

    # нажатие на кнопку "РЕЖИМ РЕДАКТИРОВАНИЯ IRIS"
    def __iris_edit_click(self, event, img_path, eye):
        if not self.edit_win.BTN_IRIS_EDIT.getvar('flag_iris_edit'):
            self.reset_show_buttons(img_path, eye)
            self.edit_win.BTN_IRIS_EDIT.grid(row=1, column=0, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_IRIS_EDIT.configure(image=self.images['btn_img_iris_edit'])
            self.edit_win.BTN_IRIS_EDIT.setvar('flag_iris_edit', True)
            self.edit_win.BTN_IRIS_EDIT["state"] = "normal"
            self.edit_win.BTN_IRIS_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__iris_edit_click'](e, img_path, eye))
            self.mode_edit = 'iris'
            self.mode_draw = 'circle'
        else:
            self.edit_win.BTN_IRIS_EDIT.grid(row=1, column=0, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_IRIS_EDIT.configure(image=self.images['btn_img_iris_edit_disable'])
            self.edit_win.BTN_IRIS_EDIT.setvar('flag_iris_edit', False)
            self.edit_win.BTN_IRIS_EDIT["state"] = "normal"
            self.edit_win.BTN_IRIS_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__iris_edit_click'](e, img_path, eye))

        self.draw_result_mode(img_path=img_path, mode='orig', eye=eye)


    # нажатие на кнопку "РЕЖИМ РЕДАКТИРОВАНИЯ PUPIL"
    def __pupil_edit_click(self, event, img_path, eye):
        if not self.edit_win.BTN_PUPIL_EDIT.getvar('flag_pupil_edit'):
            self.reset_show_buttons(img_path, eye)
            self.edit_win.BTN_PUPIL_EDIT.grid(row=1, column=1, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_PUPIL_EDIT.configure(image=self.images['btn_img_pupil_edit'])
            self.edit_win.BTN_PUPIL_EDIT.setvar('flag_pupil_edit', True)
            self.edit_win.BTN_PUPIL_EDIT["state"] = "normal"
            self.edit_win.BTN_PUPIL_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__pupil_edit_click'](e, img_path, eye))
            self.mode_edit = 'pupil'
            self.mode_draw = 'circle'
        else:
            self.edit_win.BTN_PUPIL_EDIT.grid(row=1, column=1, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_PUPIL_EDIT.configure(image=self.images['btn_img_pupil_edit_disable'])
            self.edit_win.BTN_PUPIL_EDIT.setvar('flag_pupil_edit', False)
            self.edit_win.BTN_PUPIL_EDIT["state"] = "normal"
            self.edit_win.BTN_PUPIL_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__pupil_edit_click'](e, img_path, eye))

        self.draw_result_mode(img_path=img_path, mode='orig', eye=eye)


    # нажатие на кнопку "РЕЖИМ РЕДАКТИРОВАНИЯ FISSURE WIDTH"
    def __fissure_width_edit_click(self, event, img_path, eye):
        if not self.edit_win.BTN_FISSURE_WIDTH_EDIT.getvar('flag_fissure_width_edit'):
            self.reset_show_buttons(img_path, eye)
            self.edit_win.BTN_FISSURE_WIDTH_EDIT.grid(row=1, column=2, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_FISSURE_WIDTH_EDIT.configure(image=self.images['btn_img_fissure_width_edit'])
            self.edit_win.BTN_FISSURE_WIDTH_EDIT.setvar('flag_fissure_width_edit', True)
            self.edit_win.BTN_FISSURE_WIDTH_EDIT["state"] = "normal"
            self.edit_win.BTN_FISSURE_WIDTH_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__fissure_width_edit_click'](e, img_path, eye))
            self.mode_edit = 'fissure_width'
            self.mode_draw = 'line'
        else:
            self.edit_win.BTN_FISSURE_WIDTH_EDIT.grid(row=1, column=2, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_FISSURE_WIDTH_EDIT.configure(image=self.images['btn_img_fissure_width_edit_disable'])
            self.edit_win.BTN_FISSURE_WIDTH_EDIT.setvar('flag_fissure_width_edit', False)
            self.edit_win.BTN_FISSURE_WIDTH_EDIT["state"] = "normal"
            self.edit_win.BTN_FISSURE_WIDTH_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__fissure_width_edit_click'](e, img_path, eye))

        self.draw_result_mode(img_path=img_path, mode='symmetry', eye=eye)


    # нажатие на кнопку "РЕЖИМ РЕДАКТИРОВАНИЯ FISSURE LENGHT"
    def __fissure_lenght_edit_click(self, event, img_path, eye):
        if not self.edit_win.BTN_FISSURE_LENGHT_EDIT.getvar('flag_fissure_lenght_edit'):
            self.reset_show_buttons(img_path, eye)
            self.edit_win.BTN_FISSURE_LENGHT_EDIT.grid(row=1, column=3, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_FISSURE_LENGHT_EDIT.configure(image=self.images['btn_img_fissure_lenght_edit'])
            self.edit_win.BTN_FISSURE_LENGHT_EDIT.setvar('flag_fissure_lenght_edit', True)
            self.edit_win.BTN_FISSURE_LENGHT_EDIT["state"] = "normal"
            self.edit_win.BTN_FISSURE_LENGHT_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__fissure_lenght_edit_click'](e, img_path, eye))
            self.mode_edit = 'fissure_lenght'
            self.mode_draw = 'line'
        else:
            self.edit_win.BTN_FISSURE_LENGHT_EDIT.grid(row=1, column=3, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_FISSURE_LENGHT_EDIT.configure(image=self.images['btn_img_fissure_lenght_edit_disable'])
            self.edit_win.BTN_FISSURE_LENGHT_EDIT.setvar('flag_fissure_lenght_edit', False)
            self.edit_win.BTN_FISSURE_LENGHT_EDIT["state"] = "normal"
            self.edit_win.BTN_FISSURE_LENGHT_EDIT.bind('<Button-1>', lambda e, mode='': self.commands['__fissure_lenght_edit_click'](e, img_path, eye))

        self.draw_result_mode(img_path=img_path, mode='orig', eye=eye)

    # нажатие на кнопку "СИММЕТРИЯ РЕЗУЛЬТАТОВ"
    def __result_symmetry_click(self, event, img_path, eye):
        if not self.edit_win.BTN_RESULT_SYMMETRY.getvar('flag_result_symmetry'):
            self.reset_show_buttons(img_path, eye)
            self.edit_win.BTN_RESULT_SYMMETRY.grid(row=1, column=3, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_RESULT_SYMMETRY.configure(image=self.images['btn_img_result_symmetry'])
            self.edit_win.BTN_RESULT_SYMMETRY.setvar('flag_result_symmetry', True)
            self.edit_win.BTN_RESULT_SYMMETRY["state"] = "normal"
            self.edit_win.BTN_RESULT_SYMMETRY.bind('<Button-1>', lambda e, mode='': self.commands['__result_symmetry_click'](e, img_path, eye))
            self.draw_result_mode(img_path=img_path, mode='symmetry', eye=eye)
        else:
            self.edit_win.BTN_RESULT_SYMMETRY.grid(row=1, column=3, padx=(10, 0), pady=(10, 0))
            self.edit_win.BTN_RESULT_SYMMETRY.configure(image=self.images['btn_img_result_symmetry_disable'])
            self.edit_win.BTN_RESULT_SYMMETRY.setvar('flag_result_symmetry', False)
            self.edit_win.BTN_RESULT_SYMMETRY["state"] = "normal"
            self.edit_win.BTN_RESULT_SYMMETRY.bind('<Button-1>', lambda e, mode='': self.commands['__result_symmetry_click'](e, img_path, eye))
            self.draw_result_mode(img_path=img_path, mode='orig', eye=eye)

    #
    def __save_result_click(self, event, eye):
        self.commands['save_result_click'](eye, self.mode_edit)



    # нажатие на кнопку "БУХГАЛТЕРИЯ>"
    def __accounting_click(self, event):
        # Переход к следующему шагу workflow
        if self.workflow_step == 7:
            self.workflow_step = 8
        self.ACCOUNTING_WIN = tk.Toplevel(self.master)
        self.ACCOUNTING_WIN.title('УЧЕТ ОБСЛЕДОВАНИЙ')
        self.ACCOUNTING_WIN.geometry('1000x850+400+50')
        self.ACCOUNTING_WIN.configure(bg='#ccc')
        # Добавляем обработчик закрытия окна
        self.ACCOUNTING_WIN.protocol("WM_DELETE_WINDOW", self.on_close_accounting_win)
        self.accounting_win = AccountingWindow(master=self.ACCOUNTING_WIN, images=self.images, commands=self.commands, data_folder=os.path.join(self.base_folder, 'data'))
        self.ACCOUNTING_WIN.transient(self.master)
        self.ACCOUNTING_WIN.wait_visibility()
        self.ACCOUNTING_WIN.grab_set()
        self.ACCOUNTING_WIN.focus_set()
        self.ACCOUNTING_WIN.wait_window()
        
        # Используем after() для отложенного обновления состояния кнопки
        def fix_button_state():
            self.__sync_main_buttons()
            self.root_window.BTN_ACCOUNTING.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_ACCOUNTING.update_idletasks()
        
        self.master.after(10, fix_button_state)
        self.__sync_main_buttons()

        #self.commands['accounting_click']()

    # обработчик закрытия окна учета
    def on_close_accounting_win(self):
        """Обработчик закрытия окна учета через крестик"""
        # Освобождаем grab перед закрытием окна
        try:
            if hasattr(self, 'ACCOUNTING_WIN'):
                self.ACCOUNTING_WIN.grab_release()
        except:
            pass
        try:
            if hasattr(self, 'ACCOUNTING_WIN'):
                self.master.update_idletasks()
                self.ACCOUNTING_WIN.destroy()
                self.ACCOUNTING_WIN.update()
        except:
            pass
        
        # Используем after() для отложенного обновления состояния кнопки
        def fix_button_state():
            self.__sync_main_buttons()
            self.root_window.BTN_ACCOUNTING.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_ACCOUNTING.update_idletasks()
        
        self.master.after(10, fix_button_state)
        self.__sync_main_buttons()

    # нажатие на кнопку "БУХГАЛТЕРИЯ>"
    def __biomicroscopy_click(self, event):
        # Переход к следующему шагу workflow
        if self.workflow_step == 7:
            self.workflow_step = 8
        self.BIOMICROSCOPY_WIN = tk.Toplevel(self.master)
        self.BIOMICROSCOPY_WIN.title('БИОМИКРОСКОПИЯ ГЛАЗ')
        self.BIOMICROSCOPY_WIN.geometry('1920x1080+0+0')
        self.BIOMICROSCOPY_WIN.configure(bg='#ccc')
        # Добавляем обработчик закрытия окна
        self.BIOMICROSCOPY_WIN.protocol("WM_DELETE_WINDOW", self.on_close_biomicroscopy_win)
        self.biomicroscopy_win = BiomicroscopyWindow(master=self.BIOMICROSCOPY_WIN, images=self.images,
                                               commands=self.commands, theme=self.theme,
                                               data_folder=os.path.join(self.base_folder, 'data'))
        self.BIOMICROSCOPY_WIN.transient(self.master)
        self.BIOMICROSCOPY_WIN.wait_visibility()
        self.BIOMICROSCOPY_WIN.grab_set()
        self.BIOMICROSCOPY_WIN.focus_set()
        self.BIOMICROSCOPY_WIN.wait_window()

        # Используем after() для отложенного обновления состояния кнопки
        def fix_button_state():
            self.__sync_main_buttons()
            self.root_window.BTN_ACCOUNTING.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_ACCOUNTING.update_idletasks()

        self.master.after(10, fix_button_state)
        self.__sync_main_buttons()

        # self.commands['accounting_click']()

    # нажатие на кнопку "БУХГАЛТЕРИЯ>"
    def __report_click(self, event):
        pdf_path = os.path.join(self.commands['get_current_folder'](), 'result.pdf')
        #pdf_path = os.path.join(self.base_folder, 'data', 'result.pdf')
        # Переход к следующему шагу workflow
        if self.workflow_step == 7:
            self.workflow_step = 8
        self.PDF_VIEWER_WIN = tk.Toplevel(self.master)
        self.PDF_VIEWER_WIN.title('РЕЗУЛЬТАТЫ ОБСЛЕДОВАНИЯ')
        self.PDF_VIEWER_WIN.geometry('1920x1080+0+0')
        self.PDF_VIEWER_WIN.configure(bg='#ccc')
        # Добавляем обработчик закрытия окна
        self.PDF_VIEWER_WIN.protocol("WM_DELETE_WINDOW", self.on_close_pdf_viewer_win)
        self.pdf_viewer_win = PdfViewerWindow(master=self.PDF_VIEWER_WIN, theme=self.theme, pdf_path=pdf_path)
        self.PDF_VIEWER_WIN.transient(self.master)
        self.PDF_VIEWER_WIN.wait_visibility()
        self.PDF_VIEWER_WIN.grab_set()
        self.PDF_VIEWER_WIN.focus_set()
        self.PDF_VIEWER_WIN.wait_window()

        # Используем after() для отложенного обновления состояния кнопки
        def fix_button_state():
            self.__sync_main_buttons()
            self.root_window.BTN_ACCOUNTING.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_ACCOUNTING.update_idletasks()

        self.master.after(10, fix_button_state)
        self.__sync_main_buttons()

        # self.commands['accounting_click']()

    # обработчик закрытия окна учета
    def on_close_biomicroscopy_win(self):
        """Обработчик закрытия окна учета через крестик"""
        # Освобождаем grab перед закрытием окна
        try:
            if hasattr(self, 'BIOMICROSCOPY_WIN'):
                self.BIOMICROSCOPY_WIN.grab_release()
        except:
            pass
        try:
            if hasattr(self, 'BIOMICROSCOPY_WIN'):
                self.master.update_idletasks()
                self.BIOMICROSCOPY_WIN.destroy()
                self.BIOMICROSCOPY_WIN.update()
        except:
            pass

        # Используем after() для отложенного обновления состояния кнопки
        def fix_button_state():
            self.__sync_main_buttons()
            self.root_window.BTN_ACCOUNTING.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_ACCOUNTING.update_idletasks()

        self.master.after(10, fix_button_state)
        self.__sync_main_buttons()

    # обработчик закрытия окна просмотра pdf-файла
    def on_close_pdf_viewer_win(self):
        """Обработчик закрытия окна просмотра pdf-файла через крестик"""
        # Освобождаем grab перед закрытием окна
        try:
            if hasattr(self, 'PDF_VIEWER_WIN'):
                self.PDF_VIEWER_WIN.grab_release()
        except:
            pass
        try:
            if hasattr(self, 'PDF_VIEWER_WIN'):
                self.master.update_idletasks()
                self.PDF_VIEWER_WIN.destroy()
                self.PDF_VIEWER_WIN.update()
        except:
            pass

        # Используем after() для отложенного обновления состояния кнопки
        def fix_button_state():
            self.__sync_main_buttons()
            self.root_window.BTN_ACCOUNTING.configure(relief=tk.RAISED, overrelief=tk.RAISED)
            self.root_window.BTN_ACCOUNTING.update_idletasks()

        self.master.after(10, fix_button_state)
        self.__sync_main_buttons()




    # нажатие на кнопку "ОКНО СИМПТОМОВ"
    def __report_symptoms_click(self, event):
        self.SYMPTOMS_WIN = tk.Toplevel(self.master)
        self.SYMPTOMS_WIN.title('КАРТА СИМПТОМОВ')
        self.SYMPTOMS_WIN.geometry('1915x940+0+20')
        self.SYMPTOMS_WIN.configure(bg='#ccc')
        # self.SYMPTOMS_WIN.wm_protocol("WM_DELETE_WINDOW", self.on_close_accounting_win)
        data = self.commands['report_symptoms_click']()
        self.symptoms_win = SymptomsWindow(master=self.SYMPTOMS_WIN, images=self.images, commands=self.commands, date_answers=data['date_answers'], answers=data['answers'], form_exo=data['form_exo'])
        #self.SYMPTOMS_WIN.transient(self.RESULTS_WINDOW)
        self.SYMPTOMS_WIN.wait_visibility()
        self.SYMPTOMS_WIN.grab_set()
        self.SYMPTOMS_WIN.focus_set()
        self.SYMPTOMS_WIN.wait_window()

    # нажатие на кнопку "ОКНО ДИНАМИКИ СОСТОЯНИЯ"
    def __dynamics_click(self, event):
        self.DINAMICS_WIN = tk.Toplevel(self.master)
        self.DINAMICS_WIN.title('ДИНАМИКА СОСТОЯНИЯ')
        self.DINAMICS_WIN.geometry('1915x940+0+20')
        self.DINAMICS_WIN.configure(bg='#ccc')
        self.dynamics_win = DynamicsWindow(master=self.DINAMICS_WIN, images=self.images)
        #self.DINAMICS_WIN.transient(self.SYMPTOMS_WIN)
        self.DINAMICS_WIN.wait_visibility()
        self.DINAMICS_WIN.grab_set()
        self.DINAMICS_WIN.focus_set()
        self.DINAMICS_WIN.wait_window()

    def __symptom_check_click(self, t):
        form_exo = self.commands['symptom_check_click'](t)
        self.symptoms_win.LABEL_CONCLUSION_3_ANS.configure(text=form_exo)
        self.symptoms_win.LABEL_CONCLUSION_2 = tk.Label(self.symptoms_win.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='normal'), anchor='w', justify='left', text='диагноз:')
        self.symptoms_win.LABEL_CONCLUSION_2.grid(row=0, column=0, padx=(0, 0), pady=(0, 0))
        self.symptoms_win.LABEL_CONCLUSION_3 = tk.Label(self.symptoms_win.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='normal'), anchor='w', justify='left', text='форма:')
        self.symptoms_win.LABEL_CONCLUSION_3.grid(row=1, column=0, padx=(0, 0), pady=(0, 0))
        self.symptoms_win.LABEL_CONCLUSION_4 = tk.Label(self.symptoms_win.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='normal'), anchor='w', justify='left', text='стадия:')
        self.symptoms_win.LABEL_CONCLUSION_4.grid(row=2, column=0, padx=(0, 0), pady=(0, 0))
        self.symptoms_win.PANEL_M_BOTTOM_2.update()

    def __add_check_click(self, t):
        form_exo = self.commands['add_check_click'](t)
        self.symptoms_win.LABEL_CONCLUSION_3_ANS.configure(text=form_exo)
        self.symptoms_win.LABEL_CONCLUSION_2 = tk.Label(self.symptoms_win.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='normal'), anchor='w', justify='left', text='диагноз:')
        self.symptoms_win.LABEL_CONCLUSION_2.grid(row=0, column=0, padx=(0, 0), pady=(0, 0))
        self.symptoms_win.LABEL_CONCLUSION_3 = tk.Label(self.symptoms_win.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='normal'), anchor='w', justify='left', text='форма:')
        self.symptoms_win.LABEL_CONCLUSION_3.grid(row=1, column=0, padx=(0, 0), pady=(0, 0))
        self.symptoms_win.LABEL_CONCLUSION_4 = tk.Label(self.symptoms_win.PANEL_M_BOTTOM_2, font=font.Font(size=12, weight='normal'), anchor='w', justify='left', text='стадия:')
        self.symptoms_win.LABEL_CONCLUSION_4.grid(row=2, column=0, padx=(0, 0), pady=(0, 0))
        self.symptoms_win.PANEL_M_BOTTOM_2.update()

    def __report_send_tg_click(self, event):
        self.commands['report_send_tg_click']()

    def __report_send_email_click(self, event):
        self.commands['report_send_email_click']()


# =====================================НОВЫЕ КЛАССЫ ДЛЯ УПРАВЛЕНИЯ ДАННЫМИ=====================================

class OculusDataUI:
    """
    Основной класс интерфейса OCULUS для управления данными
    """
    
    def __init__(self, root):
        self.root = root
        self.root.title("OCULUS - Управление данными")
        self.root.geometry("1200x800")
        
        # Инициализация базы данных
        self.db_app = DatabaseApp()
        
        # Создание интерфейса
        self.create_menu()
        self.create_main_frame()
        
    def create_menu(self):
        """Создание главного меню"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Меню управления
        manage_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Управление", menu=manage_menu)
        manage_menu.add_command(label="Пользователи", command=self.show_users_window)
        manage_menu.add_command(label="Пациенты", command=self.show_patients_window)
        manage_menu.add_command(label="Обследования", command=self.show_inspections_window)
        
        # Меню аудита
        audit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Аудит", menu=audit_menu)
        audit_menu.add_command(label="Журнал аудита", command=self.show_audit_window)
        audit_menu.add_command(label="Статистика", command=self.show_stats_window)
        
        # Меню справки
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Справка", menu=help_menu)
        help_menu.add_command(label="О программе", command=self.show_about)
    
    def create_main_frame(self):
        """Создание главного фрейма"""
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Заголовок
        title_label = ttk.Label(self.main_frame, text="OCULUS - Система управления медицинскими данными", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Кнопки быстрого доступа
        ttk.Button(self.main_frame, text="Управление пользователями", 
                  command=self.show_users_window).grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(self.main_frame, text="Управление пациентами", 
                  command=self.show_patients_window).grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        ttk.Button(self.main_frame, text="Управление обследованиями", 
                  command=self.show_inspections_window).grid(row=1, column=2, padx=5, pady=5, sticky="ew")
        
        # Статистика
        self.show_main_stats()
    
    def show_main_stats(self):
        """Отображение основной статистики"""
        try:
            stats = self.db_app.get_database_stats()
            
            stats_frame = ttk.LabelFrame(self.main_frame, text="Статистика системы", padding="10")
            stats_frame.grid(row=2, column=0, columnspan=3, pady=20, sticky="ew")
            
            ttk.Label(stats_frame, text=f"Активных пользователей: {stats.get('active_users', 0)}").grid(row=0, column=0, sticky="w")
            ttk.Label(stats_frame, text=f"Активных пациентов: {stats.get('active_patients', 0)}").grid(row=0, column=1, sticky="w", padx=(20, 0))
            ttk.Label(stats_frame, text=f"Завершенных обследований: {stats.get('completed_inspections', 0)}").grid(row=0, column=2, sticky="w", padx=(20, 0))
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить статистику: {e}")
    
    def show_users_window(self):
        """Окно управления пользователями"""
        UsersWindow(self.root, self.db_app)
    
    def show_patients_window(self):
        """Окно управления пациентами"""
        PatientsWindow(self.root, self.db_app)
    
    def show_inspections_window(self):
        """Окно управления обследованиями"""
        InspectionsWindow(self.root, self.db_app)
    
    def show_audit_window(self):
        """Окно журнала аудита"""
        AuditWindow(self.root, self.db_app)
    
    def show_stats_window(self):
        """Окно статистики"""
        StatsWindow(self.root, self.db_app)
    
    def show_about(self):
        """Окно о программе"""
        messagebox.showinfo("О программе", 
                           "OCULUS - Система управления медицинскими данными\n\n"
                           "Версия: 1.0.0\n"
                           "Соответствует требованиям ФЗ-152 и приказу Минздрава РФ № 1034н")


class UsersWindow:
    """Окно управления пользователями"""
    
    def __init__(self, parent, db_app):
        self.parent = parent
        self.db_app = db_app
        
        self.window = tk.Toplevel(parent)
        self.window.title("Управление пользователями")
        self.window.geometry("900x600")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_users()
    
    def create_widgets(self):
        """Создание виджетов окна"""
        # Панель поиска и фильтров
        search_frame = ttk.Frame(self.window, padding="10")
        search_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(search_frame, text="Поиск:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side="left", padx=(5, 10))
        
        ttk.Label(search_frame, text="Роль:").pack(side="left")
        self.role_var = tk.StringVar()
        self.role_combo = ttk.Combobox(search_frame, textvariable=self.role_var, width=15)
        self.role_combo['values'] = ['Все', 'administrator', 'operator', 'doctor']
        self.role_combo.set('Все')
        self.role_combo.pack(side="left", padx=(5, 10))
        
        ttk.Button(search_frame, text="Поиск", command=self.search_users).pack(side="left", padx=(5, 10))
        ttk.Button(search_frame, text="Сброс", command=self.reset_search).pack(side="left")
        
        # Кнопки управления
        btn_frame = ttk.Frame(self.window, padding="10")
        btn_frame.pack(fill="x", padx=10)
        
        ttk.Button(btn_frame, text="Добавить пользователя", command=self.add_user).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Редактировать", command=self.edit_user).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Удалить", command=self.delete_user).pack(side="left", padx=(0, 5))
        ttk.Button(btn_frame, text="Обновить", command=self.load_users).pack(side="right")
        
        # Таблица пользователей
        table_frame = ttk.Frame(self.window, padding="10")
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Создание Treeview
        columns = ('ID', 'Имя пользователя', 'ФИО', 'Роль', 'Email', 'Телефон', 'Статус')
        self.users_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        # Настройка колонок
        for col in columns:
            self.users_tree.heading(col, text=col)
            self.users_tree.column(col, width=100)
        
        # Скроллбары
        v_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.users_tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.users_tree.xview)
        self.users_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Размещение
        self.users_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Привязка событий
        self.users_tree.bind('<Double-1>', self.on_user_double_click)
    
    def load_users(self):
        """Загрузка списка пользователей"""
        try:
            # Очищаем таблицу
            for item in self.users_tree.get_children():
                self.users_tree.delete(item)
            
            # Получаем пользователей
            users = self.db_app.get_users_list()
            
            # Заполняем таблицу
            for user in users:
                status = "Активен" if user['is_active'] else "Неактивен"
                self.users_tree.insert('', 'end', values=(
                    user['id'],
                    user['username'],
                    f"{user['last_name']} {user['first_name']}",
                    user['role_name'],
                    user['email'] or '',
                    user['phone'] or '',
                    status
                ))
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить пользователей: {e}")
    
    def search_users(self):
        """Поиск пользователей"""
        try:
            search_term = self.search_var.get().strip()
            role_filter = self.role_var.get()
            
            # Очищаем таблицу
            for item in self.users_tree.get_children():
                self.users_tree.delete(item)
            
            # Получаем отфильтрованных пользователей
            users = self.db_app.get_users_list(
                search_term=search_term,
                role_filter=role_filter if role_filter != 'Все' else ""
            )
            
            # Заполняем таблицу
            for user in users:
                status = "Активен" if user['is_active'] else "Неактивен"
                self.users_tree.insert('', 'end', values=(
                    user['id'],
                    user['username'],
                    f"{user['last_name']} {user['first_name']}",
                    user['role_name'],
                    user['email'] or '',
                    user['phone'] or '',
                    status
                ))
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка поиска: {e}")
    
    def reset_search(self):
        """Сброс поиска"""
        self.search_var.set("")
        self.role_var.set("Все")
        self.load_users()
    
    def add_user(self):
        """Добавление пользователя"""
        UserDialog(self.window, self.db_app, callback=self.load_users)
    
    def edit_user(self):
        """Редактирование пользователя"""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите пользователя для редактирования")
            return
        
        user_id = self.users_tree.item(selection[0])['values'][0]
        UserDialog(self.window, self.db_app, user_id=user_id, callback=self.load_users)
    
    def delete_user(self):
        """Удаление пользователя"""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите пользователя для удаления")
            return
        
        user_id = self.users_tree.item(selection[0])['values'][0]
        username = self.users_tree.item(selection[0])['values'][1]
        
        if messagebox.askyesno("Подтверждение", f"Вы действительно хотите удалить пользователя '{username}'?"):
            try:
                if self.db_app.delete_user(user_id):
                    messagebox.showinfo("Успех", "Пользователь успешно удален")
                    self.load_users()
                else:
                    messagebox.showerror("Ошибка", "Не удалось удалить пользователя")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка удаления: {e}")
    
    def on_user_double_click(self, event):
        """Двойной клик по пользователю"""
        self.edit_user()


class UserDialog:
    """Диалог добавления/редактирования пользователя"""
    
    def __init__(self, parent, db_app, user_id=None, callback=None):
        self.parent = parent
        self.db_app = db_app
        self.user_id = user_id
        self.callback = callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("Добавление пользователя" if user_id is None else "Редактирование пользователя")
        self.window.geometry("400x500")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        if user_id:
            self.load_user_data()
    
    def create_widgets(self):
        """Создание виджетов диалога"""
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill="both", expand=True)
        
        # Поля ввода
        ttk.Label(main_frame, text="Имя пользователя:").grid(row=0, column=0, sticky="w", pady=5)
        self.username_var = tk.StringVar()
        self.username_entry = ttk.Entry(main_frame, textvariable=self.username_var, width=30)
        self.username_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Пароль:").grid(row=1, column=0, sticky="w", pady=5)
        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(main_frame, textvariable=self.password_var, width=30, show="*")
        self.password_entry.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Фамилия:").grid(row=2, column=0, sticky="w", pady=5)
        self.last_name_var = tk.StringVar()
        self.last_name_entry = ttk.Entry(main_frame, textvariable=self.last_name_var, width=30)
        self.last_name_entry.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Имя:").grid(row=3, column=0, sticky="w", pady=5)
        self.first_name_var = tk.StringVar()
        self.first_name_entry = ttk.Entry(main_frame, textvariable=self.first_name_var, width=30)
        self.first_name_entry.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Отчество:").grid(row=4, column=0, sticky="w", pady=5)
        self.middle_name_var = tk.StringVar()
        self.middle_name_entry = ttk.Entry(main_frame, textvariable=self.middle_name_var, width=30)
        self.middle_name_entry.grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Email:").grid(row=5, column=0, sticky="w", pady=5)
        self.email_var = tk.StringVar()
        self.email_entry = ttk.Entry(main_frame, textvariable=self.email_var, width=30)
        self.email_entry.grid(row=5, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Телефон:").grid(row=6, column=0, sticky="w", pady=5)
        self.phone_var = tk.StringVar()
        self.phone_entry = ttk.Entry(main_frame, textvariable=self.phone_var, width=30)
        self.phone_entry.grid(row=6, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Роль:").grid(row=7, column=0, sticky="w", pady=5)
        self.role_var = tk.StringVar()
        self.role_combo = ttk.Combobox(main_frame, textvariable=self.role_var, width=27)
        self.role_combo['values'] = ['operator', 'doctor', 'administrator']
        self.role_combo.set('operator')
        self.role_combo.grid(row=7, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Кнопки
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=8, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Сохранить", command=self.save_user).pack(side="left", padx=(0, 10))
        ttk.Button(btn_frame, text="Отмена", command=self.window.destroy).pack(side="left")
        
        # Настройка колонок
        main_frame.grid_columnconfigure(1, weight=1)
    
    def load_user_data(self):
        """Загрузка данных пользователя для редактирования"""
        try:
            user = self.db_app.db.get_user_by_id(self.user_id)
            if user:
                self.username_var.set(user['username'])
                self.last_name_var.set(user['last_name'])
                self.first_name_var.set(user['first_name'])
                self.middle_name_var.set(user['middle_name'] or '')
                self.email_var.set(user['email'] or '')
                self.phone_var.set(user['phone'] or '')
                
                # Получаем роль
                roles = {'administrator': 1, 'operator': 2, 'doctor': 3}
                for role_name, role_id in roles.items():
                    if role_id == user['role_id']:
                        self.role_var.set(role_name)
                        break
                
                # Пароль не загружаем для безопасности
                self.password_entry.config(state="disabled")
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить данные пользователя: {e}")
    
    def save_user(self):
        """Сохранение пользователя"""
        try:
            # Валидация
            if not self.username_var.get().strip():
                messagebox.showerror("Ошибка", "Введите имя пользователя")
                return
            
            if not self.password_var.get() and not self.user_id:
                messagebox.showerror("Ошибка", "Введите пароль")
                return
            
            if not self.last_name_var.get().strip():
                messagebox.showerror("Ошибка", "Введите фамилию")
                return
            
            if not self.first_name_var.get().strip():
                messagebox.showerror("Ошибка", "Введите имя")
                return
            
            # Подготовка данных
            user_data = {
                'username': self.username_var.get().strip(),
                'first_name': self.first_name_var.get().strip(),
                'last_name': self.last_name_var.get().strip(),
                'middle_name': self.middle_name_var.get().strip(),
                'email': self.email_var.get().strip(),
                'phone': self.phone_var.get().strip(),
                'role_id': {'administrator': 1, 'operator': 2, 'doctor': 3}[self.role_var.get()]
            }
            
            if self.password_var.get():
                user_data['password'] = self.password_var.get()
            
            # Сохранение
            if self.user_id:
                # Редактирование
                if self.db_app.update_user(self.user_id, user_data):
                    messagebox.showinfo("Успех", "Пользователь успешно обновлен")
                    self.window.destroy()
                    if self.callback:
                        self.callback()
                else:
                    messagebox.showerror("Ошибка", "Не удалось обновить пользователя")
            else:
                # Создание
                if self.db_app.create_user(user_data):
                    messagebox.showinfo("Успех", "Пользователь успешно создан")
                    self.window.destroy()
                    if self.callback:
                        self.callback()
                else:
                    messagebox.showerror("Ошибка", "Не удалось создать пользователя")
                    
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сохранения: {e}")


# Запуск приложения для управления данными
#if __name__ == "__main__":
    #root = tk.Tk()
    #app = OculusDataUI(root)
    #root.mainloop()