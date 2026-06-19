"""
OCULUS — приложение цифровой биомикроскопии глаза.
Точка входа GUI на Tkinter: загрузка конфигурации и ресурсов, запуск основного окна и класса `App`.
"""
import os
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
from app import App
import tkinter as tk
from threading import Thread
from PIL import Image, ImageTk
import json
from tools.updater import Updater

BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))  # директория запуска приложения

# Проверка перед загрузкой
def preload():
    """
    Загружает ресурсы (иконки/изображения интерфейса) и конфигурацию приложения.

    Возвращает:
        bool: True, если и изображения, и конфиг успешно загружены; иначе False.
    """
    global images, config
    _im, images = get_images(os.path.join(BASE_FOLDER, 'interface', 'resources', 'images'))
    _cfg, config = get_config(os.path.join(BASE_FOLDER, 'config.json'))
    if (_im == False) or (_cfg == False):
        return False
    else:
        return True

# Чтение картинок
def get_images(path):
    """
    Загружает все изображения из папки `path` в словарь для использования в UI.

    Аргументы:
        path (str): Путь к директории с изображениями.

    Возвращает:
        tuple[bool, dict|bool]: (True, dict[str, ImageTk.PhotoImage]) при успехе,
        иначе (False, False).
    """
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

# Чение файла конфиграции
def get_config(path):
    """
    Загружает JSON-конфигурацию приложения из файла.

    Аргументы:
        path (str): Путь к файлу конфигурации `config.json`.

    Возвращает:
        tuple[bool, dict|bool]: (True, dict) при успехе, иначе (False, False).
    """
    try:
        with open(path, "r") as read_config:
            _config = json.load(read_config)
        return (True, _config)
    except Exception as err:
        print("Ошибка загрузки конфигурации: " + path + ": " + str(err))
        return (False, False)

# главный цикл
def tk_loop(win):
    """
    Инициализирует главное окно Tkinter и запускает основной цикл.

    Аргументы:
        win (tk.Tk): Экземпляр корневого окна.
    """
    win.title('ЦИФРОВАЯ БИОМИКРОСКОПИЯ ГЛАЗ')
    win.geometry("1920x1080")
    win.configure(bg='#1a1a1a')
    if os.name == 'nt': # если Windows
        win.attributes('-fullscreen', True)
    else: # если Linux
        win.attributes('-zoomed', True)
        win.attributes('-fullscreen', True)
    main_app = App(master=win, imgs=images, conf=config)
    win.wm_protocol("WM_DELETE_WINDOW", main_app.on_exit)
    win.mainloop()

if __name__ == '__main__':
    '''
    updater = Updater(
        app_id='oculus_client_001',
        app_key='your_app_key_here',
        current_version='1.0.0',
        github={
            'enabled': True,
            'repo': 'lotus82/OCULUS',
            'current_tag': 'v1.0.0'
        },
        ftp={
            'enabled': False,
            'host': 'ftp.example.com',
            'user': 'user',
            'password': 'password',
            'path': '/updates',
            'version_file': 'version.json'
        }
    )
    updater.run_update_check()
    '''
    ROOTWIN = tk.Tk()
    if preload():
        print("Запуск приложения")
        Thread(tk_loop(ROOTWIN)).start()
    else:
        print('Ошибка запуска приложения')
        quit()



