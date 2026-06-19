import os
from annotator_app import AnnotatorApp
import tkinter as tk
from threading import Thread
from PIL import Image, ImageTk
import json

BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))  # директория запуска риложения

# Проверка перед загрузкой
def preload():
    global images, config
    _im, images = get_images(os.path.join(BASE_FOLDER, 'interface', 'tk', 'images'))
    if _im == False:
        return False
    else:
        return True

# Чтение картинок
def get_images(path):
    try:
        _images = {}
        files = os.listdir(path)  # список всех файлов в папке
        for f in files:
            img = ImageTk.PhotoImage(Image.open(os.path.join(path, f)))
            _images.update({f[:-4]: img})
        print("[INFO]: Картинки успешно заружены: ", path)
        return (True, _images)
    except Exception as err:
        print("Ошибка загрузки картинок: " + path + ": " + str(err))
        return (False, False)

# главный цикл
def tk_loop(win):
    win.title('АННОТАТОР ИЗОБРАЖЕНИЙ')
    win.geometry("1915x940+0+20")
    win.configure(bg='white')
    if os.name == 'posix': # если Linux
        win.attributes('-zoomed', True)
    if os.name == 'nt': # если Windows
        win.attributes('-fullscreen', True)
    win.wait_visibility()
    win.grab_set()
    win.focus_set()
    main_app = AnnotatorApp(master=win, imgs=images)
    win.wm_protocol("WM_DELETE_WINDOW", main_app.on_exit)
    win.mainloop()

if __name__ == '__main__':
    ROOTWIN = tk.Tk()
    if preload():
        print("Запуск приложения")
        Thread(tk_loop(ROOTWIN)).start()
    else:
        print('Ошибка запуска приложения')
        quit()



