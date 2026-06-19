import cv2
import numpy as np
from PIL import Image, ImageTk

# преобразовние кадра из формата cv2 в tkinter
def cv2_to_image(img):
    try:
        _img = img.copy()
        _img = cv2.cvtColor(_img, cv2.COLOR_BGR2RGB)
        #img_cv2 = img_cv2[:, :, ::-1] # (медленнее)
        img_image = Image.fromarray(_img)
        img_out = ImageTk.PhotoImage(image=img_image)
        return img_out
    except Exception as err:
        print("[ERROR]: Ошибка преобразовани кадра из CV2 в ImageTk:", str(err))

# изменение размера фото
def resize(img, size):
    _img = img.copy()
    _img = cv2.resize(_img, size, interpolation=cv2.INTER_AREA)
    return _img

# изменение размера фото с сохранением пропорций
def img_resize_pr(img, w, h):
    try:
        _img = img.copy()
        (width, height) = np.size(_img, 1), np.size(_img, 0)
        k_resize = height/width
        blank = Image.new(mode="RGB", size=(w, h), color=(255,255,255))
        if height/width <= h/w:
            new_size = (w, int(w*k_resize))
            img_resize = cv2.resize(_img, new_size, interpolation=cv2.INTER_AREA)
            draw_img = Image.fromarray(img_resize)
            (width, height) = draw_img.size
            blank.paste(draw_img, (0, int(abs(h-height)/2)))
        else:
            new_size = (int(h/k_resize), h)
            img_resize = cv2.resize(_img, new_size, interpolation=cv2.INTER_AREA)
            draw_img = Image.fromarray(img_resize)
            (width, height) = draw_img.size
            blank.paste(draw_img, (int(abs(w-width)/2),0))
        return np.array(blank)
    except Exception as err:
        print("[ERROR]: Ошибка именения рзмера: ", str(err))
        return _img

# преобразовние кадра в оттенки серого в 3-х каналах
def bgr_to_gray(img):
    try:
        _img = img.copy()
        img_g = cv2.cvtColor(_img, cv2.COLOR_BGR2GRAY)
        _img = cv2.merge((img_g, img_g, img_g))
        return _img
    except Exception as err:
        print("[ERROR]: Ошибка преобразовани кадра из BGR в GRAY:", str(err))
        return img

# баланс белого
def white_balance(img):
    try:
        _img = img.copy()
        result = cv2.cvtColor(_img, cv2.COLOR_BGR2LAB)
        avg_a = np.average(result[:, :, 1])
        avg_b = np.average(result[:, :, 2])
        result[:, :, 1] = result[:, :, 1] - ((avg_a - 128) * (result[:, :, 0] / 255.0) * 1.1)
        result[:, :, 2] = result[:, :, 2] - ((avg_b - 128) * (result[:, :, 0] / 255.0) * 1.1)
        result = cv2.cvtColor(result, cv2.COLOR_LAB2BGR)
        return result
    except Exception as err:
        print("[ERROR]: Ошибка обработки кадра баланс белого:", str(err))
        return img

# Локальное выравнивание гистограммы
def clahe(img):
    try:
        img_lab_clahe = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        lab_split_clahe = list(cv2.split(img_lab_clahe))
        clahe = cv2.createCLAHE(clipLimit=1.0, tileGridSize=(16, 16)) # изменились значения (было clipLimit=1.0, tileGridSize=(8, 8))
        lab_split_clahe[0] = clahe.apply(lab_split_clahe[0])
        img_lab_clahe = cv2.merge(lab_split_clahe)
        img_bgr_clahe = cv2.cvtColor(img_lab_clahe, cv2.COLOR_LAB2BGR)
        return img_bgr_clahe
    except Exception as err:
        print("[ERROR]: Ошибка обработки кадра CLAHE:", str(err))

# Увеличение насыщенности цветов
def saturation(img):
    try:
        img_lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)  # переводим в Lab
        lab_split_clahe = list(cv2.split(img_lab))  # разделяем на L,a,b
        clahe = cv2.createCLAHE(clipLimit=1.0, tileGridSize=(8, 8))  # создаем clahe
        lab_split_clahe[1] = clahe.apply(lab_split_clahe[1])  # выравниваем канал a
        lab_split_clahe[2] = clahe.apply(lab_split_clahe[2])  # выравниваем канал b
        img_lab_clahe = cv2.merge(lab_split_clahe)  # склеиваем лбратно
        img_bgr_clahe = cv2.cvtColor(img_lab_clahe, cv2.COLOR_LAB2BGR)  # преобразуем в BGR
        return img_bgr_clahe
    except Exception as err:
        print("[ERROR]: Ошибка обработки кадра SATURATION:", str(err))
