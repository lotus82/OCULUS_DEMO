import tkinter as tk
from annotator_window import AnnotatorWindow
import os
from tkinter import filedialog
from tkinter.messagebox import showinfo, askyesno, askokcancel
from PIL import ImageFont, Image, ImageDraw, ImageTk, ImageFilter

class AnnotatorUi:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return AnnotatorUi.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.master = kwargs['master']
        self.commands = kwargs['commands']
        self.base_folder = kwargs['base_folder']
        self.commands.update({'__open_folder_click': self.__open_folder_click,
                              '__drawing': self.__drawing,
                              '__drawing_start': self.__drawing_start,
                              '__drawing_end': self.__drawing_end,
                              '__drawing_moving': self.__drawing_moving,
                              '__drawing_clear': self.__drawing_clear,
                              '__next_click': self.__next_click,
                              '__prev_click': self.__prev_click,
                              '__save_click': self.__save_click,
                              '__exit_click': self.__exit_click})
        self.images = kwargs['images']
        self.annotator_window = AnnotatorWindow(master=self.master, commands=self.commands, images=self.images, base_folder=self.base_folder)
        self.start_point = None
        self.end_point = None
        self.info = []
        self.mode = 'line'

    # нажатие на кнопку "ВЫКЛЮЧЕНИЕ"
    def __exit_click(self, event):
        if self.annotator_window.BTN_EXIT.getvar('flag_exit'):
            self.annotator_window.BTN_EXIT.configure(image=self.images['btn_img_exit_disable'])
            self.annotator_window.BTN_EXIT.setvar('flag_exit', False)
        else:
            self.annotator_window.BTN_EXIT.configure(image=self.images['btn_img_exit'])
            self.annotator_window.BTN_EXIT.setvar('flag_exit', True)
        self.commands['exit_click']()

    # нажатие на кнопку "ОТКРЫТИЕ ПАПКИ"
    def __open_folder_click(self, event):

        def _open():
            #dirname = ''
            self.annotator_window.BTN_OPEN.grid(row=0, column=0, padx=(10, 10), pady=(10, 0))
            self.annotator_window.BTN_OPEN.configure(image=self.images['btn_img_open_folder'])
            self.annotator_window.BTN_OPEN.setvar('flag_open_folder', True)
            self.annotator_window.BTN_OPEN['state'] = 'disabled'
            self.annotator_window.BTN_OPEN.unbind('<Button-1>')
            dirname = filedialog.askdirectory()
            # TODO: добавить фильтр по типу файла в окне
            if dirname != '':
                os.chdir(dirname)
                self.info = self.commands['open_folder_click'](dirname)
                _img_cv = self.info[0]
                _img = ImageTk.PhotoImage(Image.fromarray(_img_cv))
                self.annotator_window.PANEL.configure(image=_img)
                self.annotator_window.PANEL.image = _img
                self.annotator_window.PANEL.update()
            self.annotator_window.BTN_OPEN.grid(row=0, column=0, padx=(10, 10), pady=(10, 0))
            self.annotator_window.BTN_OPEN.configure(image=self.images['btn_img_open_folder_disable'])
            self.annotator_window.BTN_OPEN.setvar('flag_open_folder', False)
            self.annotator_window.BTN_OPEN['state'] = 'normal'
            self.annotator_window.BTN_OPEN.bind('<Button-1>', lambda e, mode="open": self.__open_folder_click(e, ))
            self.annotator_window.dirname_text.set(dirname)
            self.annotator_window.PANEL.update()
            return dirname

        dirname = _open()

        self.refresh_widgets()
        self.annotator_window.dirname_text.set(dirname)
        self.annotator_window.label_dirname = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.dirname_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.annotator_window.label_dirname.place(x=10, y=310)

        self.annotator_window.filename_text.set('(1 из ' + str(self.info[2]) + '):\n' + self.info[1])
        self.annotator_window.label_filename = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.filename_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.annotator_window.label_filename.place(x=10, y=400)

        self.annotator_window.counter_text.set(str(self.info[4]) + ' из ' + str(self.info[2]))
        self.annotator_window.label_counter = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.counter_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.annotator_window.label_counter.place(x=10, y=490)
        self.mode = 'line'

    # нажатие на кнопку "ОТКРЫТИЕ ФАЙЛА"
    def __open_file_click(self, event):

        def _open():
            self.annotator_window.BTN_OPEN.grid(row=0, column=0, padx=(10, 10), pady=(10, 0))
            self.annotator_window.BTN_OPEN.configure(image=self.images['btn_img_open_folder'])
            self.annotator_window.BTN_OPEN.setvar('flag_open_folder', True)
            self.annotator_window.BTN_OPEN['state'] = 'disabled'
            self.annotator_window.BTN_OPEN.unbind('<Button-1>')
            filepath = filedialog.askopenfilename()
            # TODO: добавить фильтр по типу файла в окне
            if filepath != '' and filepath.lower().endswith(('png', 'jpg', 'jpeg', 'bmp')):
                dirname, fname = os.path.split(filepath)
                os.chdir(dirname)
                _img_cv = self.commands['open_file_click'](filepath, dirname)
                _img = ImageTk.PhotoImage(Image.fromarray(_img_cv))
                self.annotator_window.PANEL.configure(image=_img)
                self.annotator_window.PANEL.image = _img
                self.annotator_window.PANEL.update()
            self.annotator_window.BTN_OPEN.grid(row=0, column=0, padx=(10, 10), pady=(10, 0))
            self.annotator_window.BTN_OPEN.configure(image=self.images['btn_img_open_folder_disable'])
            self.annotator_window.BTN_OPEN.setvar('flag_open_folder', False)
            self.annotator_window.BTN_OPEN['state'] = 'normal'
            self.annotator_window.BTN_OPEN.bind('<Button-1>', lambda e, mode="open": self.__open_folder_click(e, ))

        _open()

    # нажатие на кнопку "СЛЕДУЮЩИЙ ФАЙЛ"
    def __next_click(self, event):
        next_info = self.commands['next_click']()
        _img_cv = next_info[0]
        _img = ImageTk.PhotoImage(Image.fromarray(_img_cv))
        self.annotator_window.PANEL.configure(image=_img)
        self.annotator_window.PANEL.image = _img
        self.annotator_window.PANEL.update()
        self.refresh_widgets()

        self.annotator_window.filename_text.set('')
        self.annotator_window.filename_text.set('(' + str(next_info[1]) + ' из ' + str(self.info[2]) + '):\n' + next_info[2])
        self.annotator_window.label_filename = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.filename_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.annotator_window.label_filename.place(x=10, y=400)

        self.annotator_window.dirname_text.set('')
        self.annotator_window.dirname_text.set(self.info[3])
        self.annotator_window.label_dirname = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.dirname_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.annotator_window.label_dirname.place(x=10, y=310)

        self.annotator_window.counter_text.set('')
        self.annotator_window.counter_text.set(str(self.info[4]) + ' из ' + str(self.info[2]))
        self.annotator_window.label_counter = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.counter_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.annotator_window.label_counter.place(x=10, y=490)

        self.annotator_window.PANEL_R.update()
        self.mode = 'line'

    # нажатие на кнопку "ПРЕДЫДУЩИЙ ФАЙЛ"
    def __prev_click(self, event):
        prev_info = self.commands['prev_click']()
        _img_cv = prev_info[0]
        _img = ImageTk.PhotoImage(Image.fromarray(_img_cv))
        self.annotator_window.PANEL.configure(image=_img)
        self.annotator_window.PANEL.image = _img
        self.annotator_window.PANEL.update()
        self.refresh_widgets()

        self.annotator_window.filename_text.set('')
        self.annotator_window.filename_text.set('(' + str(prev_info[1]) + ' из ' + str(self.info[2]) + '):\n' + prev_info[2])
        self.annotator_window.label_filename = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.filename_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.annotator_window.label_filename.place(x=10, y=400)

        self.annotator_window.dirname_text.set('')
        self.annotator_window.dirname_text.set(self.info[3])
        self.annotator_window.label_dirname = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.dirname_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.annotator_window.label_dirname.place(x=10, y=310)

        self.annotator_window.counter_text.set('')
        self.annotator_window.counter_text.set(str(self.info[4]) + ' из ' + str(self.info[2]))
        self.annotator_window.label_counter = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.counter_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
        self.annotator_window.label_counter.place(x=10, y=490)

        self.annotator_window.PANEL_R.update()
        self.mode = 'line'

    # нажатие на кнопку "СОХРАНИТЬ"
    def __save_click(self, event):
        if self.mode == 'end':
            cnt = self.commands['save_click'](mode=self.mode)
            self.refresh_widgets()
            self.annotator_window.counter_text.set('')
            self.annotator_window.counter_text.set(str(cnt) + ' из ' + str(self.info[2]))
            self.annotator_window.label_counter = tk.Label(self.annotator_window.PANEL_R, textvariable=self.annotator_window.counter_text, fg="#000", bg="#EEE", font=("Arial", 10, ""))
            self.annotator_window.label_counter.place(x=10, y=490)
            self.annotator_window.PANEL_R.update()
            self.mode = 'line'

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
    def __drawing(self, event):
        try:
            if self.mode == 'line':
                if self.start_point:
                    self.end_point = (event.x, event.y)
                    self.end_point = self.check_point(self.end_point)
                    _draw_img_cv = self.commands['drawing'](mode='line', start_point=self.start_point, end_point=self.end_point)
                    _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
                    self.annotator_window.PANEL.configure(image=_img)
                    self.annotator_window.PANEL.image = _img
                    self.annotator_window.PANEL.update()
                else:
                    self.start_point = (event.x, event.y)
                    self.start_point = self.check_point(self.start_point)
        except Exception as err:
            print("[ERROR]: Ошибка рисования: ", err)

    # начало рисования (нажатие на левую кнопку мыши)
    def __drawing_start(self, event):
        if self.mode == 'line':
            _draw_img_cv = self.commands['drawing_start'](self.mode)
            _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
            self.start_point = None
            self.end_point = None
            self.annotator_window.PANEL.configure(image=_img)
            self.annotator_window.PANEL.image = _img
            self.annotator_window.PANEL.update()

    # окончание рисования (отпускание левой кнопки мыши)
    def __drawing_end(self, event):
        if self.mode == 'obb_2':
            self.mode = 'end'
        if self.mode == 'obb_1':
            self.mode = 'obb_2'
        if self.mode == 'line':
            self.mode = 'obb_1'
        self.commands['drawing_end'](mode=self.mode, start_point=self.start_point, end_point=self.end_point)

    #
    def __drawing_moving(self, event):
        try:
            cursor_point=(event.x, event.y)
            if event.x is not None and event.y is not None and self.start_point is not None and self.end_point is not None:
                if self.mode == 'obb_1':
                    if cursor_point[1] < self.end_point[1]:
                        _draw_img_cv = self.commands['drawing_moving'](mode='obb_1', start_point=self.start_point, end_point=self.end_point, cursor_point=cursor_point)
                        _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
                        self.annotator_window.PANEL.configure(image=_img)
                        self.annotator_window.PANEL.image = _img
                        self.annotator_window.PANEL.update()
                if self.mode == 'obb_2':
                    if cursor_point[1] > self.end_point[1]:
                        _draw_img_cv = self.commands['drawing_moving'](mode='obb_2', start_point=self.start_point, end_point=self.end_point, cursor_point=cursor_point)
                        _img = ImageTk.PhotoImage(Image.fromarray(_draw_img_cv))
                        self.annotator_window.PANEL.configure(image=_img)
                        self.annotator_window.PANEL.image = _img
                        self.annotator_window.PANEL.update()
        except Exception as err:
            print("[ERROR]: Ошибка рисования obb: ", err)

    #
    def __drawing_clear(self, event):
        self.mode = 'line'






    #
    def refresh_widgets(self):
        self.annotator_window.BTN_OPEN = tk.Button(self.annotator_window.PANEL_R, bg="#47bac1", image=self.images['btn_img_open_folder_disable'], border=0, height=56, width=56)
        self.annotator_window.BTN_OPEN.grid(row=0, column=0, padx=(10, 0), pady=(10, 0))
        self.annotator_window.BTN_OPEN.bind('<Button-1>', lambda e, mode="open": self.commands['__open_folder_click'](e, ))
        self.annotator_window.BTN_OPEN.setvar('flag_open_folder', False)

        self.annotator_window.BTN_DELETE = tk.Button(self.annotator_window.PANEL_R, bg="#47bac1", image=self.images['btn_img_delete_disable'], border=0, height=56, width=56)
        self.annotator_window.BTN_DELETE.grid(row=0, column=1, padx=(10, 0), pady=(10, 0))
        self.annotator_window.BTN_DELETE.bind('<Button-1>', lambda e, mode="delete": self.commands['__delete_click'](e, ))
        self.annotator_window.BTN_DELETE.setvar('flag_delete', False)

        self.annotator_window.BTN_EXIT = tk.Button(self.annotator_window.PANEL_R, bg="#47bac1", image=self.images['btn_img_exit_disable'], border=0, height=56, width=56)
        self.annotator_window.BTN_EXIT.grid(row=0, column=2, padx=(10, 0), pady=(10, 0))
        self.annotator_window.BTN_EXIT.bind('<Button-1>', lambda e, mode="exit": self.commands['__exit_click'](e, ))
        self.annotator_window.BTN_EXIT.setvar('flag_exit', False)

        self.annotator_window.BTN_PREV = tk.Button(self.annotator_window.PANEL_R, bg="#47bac1", image=self.images['btn_img_prev_disable'], border=0, height=56, width=56)
        self.annotator_window.BTN_PREV.grid(row=1, column=0, padx=(10, 0), pady=(10, 0))
        self.annotator_window.BTN_PREV.bind('<Button-1>', lambda e, mode="prev": self.commands['__prev_click'](e, ))
        self.annotator_window.BTN_PREV.setvar('flag_prev', False)

        self.annotator_window.BTN_NEXT = tk.Button(self.annotator_window.PANEL_R, bg="#47bac1", image=self.images['btn_img_next_disable'], border=0, height=56, width=56)
        self.annotator_window.BTN_NEXT.grid(row=1, column=1, padx=(10, 0), pady=(10, 0))
        self.annotator_window.BTN_NEXT.bind('<Button-1>', lambda e, mode="next": self.commands['__next_click'](e, ))
        self.annotator_window.BTN_NEXT.setvar('flag_next', False)

        self.annotator_window.BTN_SAVE = tk.Button(self.annotator_window.PANEL_R, bg="#47bac1", image=self.images['btn_img_save'], border=0, height=56, width=56)
        self.annotator_window.BTN_SAVE.grid(row=2, column=0, padx=(10, 0), pady=(10, 0))
        self.annotator_window.BTN_SAVE.bind('<Button-1>', lambda e, mode="save": self.commands['__save_click'](e, ))

        self.annotator_window.BTN_CLEAR = tk.Button(self.annotator_window.PANEL_R, bg="#47bac1", image=self.images['btn_img_clear_disable'], border=0, height=56, width=56)
        self.annotator_window.BTN_CLEAR.grid(row=2, column=1, padx=(10, 0), pady=(10, 0))
        self.annotator_window.BTN_CLEAR.bind('<Button-1>', lambda e, mode="clear": self.commands['__drawing_start'](e, ))

        self.annotator_window.label_dirname_header = tk.Label(self.annotator_window.PANEL_R, text='Путь к папке:', fg="#000", bg="#EEE", font=("Arial", 14, ""))
        self.annotator_window.label_dirname_header.place(x=10, y=270)
        self.annotator_window.dirname_text = tk.StringVar()
        self.annotator_window.label_dirname.place_forget()

        self.annotator_window.label_filename_header = tk.Label(self.annotator_window.PANEL_R, text='Файл:', fg="#000", bg="#EEE", font=("Arial", 14, ""))
        self.annotator_window.label_filename_header.place(x=10, y=360)
        self.annotator_window.filename_text = tk.StringVar()
        self.annotator_window.label_filename.place_forget()

        self.annotator_window.label_counter_header = tk.Label(self.annotator_window.PANEL_R, text='Обработано:', fg="#000", bg="#EEE", font=("Arial", 14, ""))
        self.annotator_window.label_counter_header.place(x=10, y=450)
        self.annotator_window.counter_text = tk.StringVar()


