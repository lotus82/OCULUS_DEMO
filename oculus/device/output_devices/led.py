import os
import time
import subprocess

class Led:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Led.instance

    # инициализация
    def __init__(self, leds):
        self.leds = leds
        self.flag_ring = False
        self.pins = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 23, 24, 25, 26, 27]
        t = 0.005
        for pin in self.pins:
            subprocess.run(f'gpio mode {str(pin)} out', shell=True)
            #os.system(f'gpio mode {str(pin)} out')
            time.sleep(t)
            subprocess.run(f'gpio write {str(pin)} 0', shell=True)
            #os.system(f'gpio write {str(pin)} 0')
            time.sleep(t)

    # =============================================================================================#
    # ПОДСВЕТКА КОЛЬЦА
    # =============================================================================================#

    #
    def l_angle(self, angle):
        if angle == 'off':
            t = 0.005
            subprocess.run(f'gpio write {self.leds["ring"]["0"]} 0', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["45"]} 0', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["90"]} 0', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["135"]} 0', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["180"]} 0', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["225"]} 0', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["270"]} 0', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["315"]} 0', shell=True)
            time.sleep(t)
        if angle == '0':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["ring"]["0"]} 1', shell=True)
        if angle == '45':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["ring"]["45"]} 1', shell=True)
        if angle == '90':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["ring"]["90"]} 1', shell=True)
        if angle == '135':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["ring"]["135"]} 1', shell=True)
        if angle == '180':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["ring"]["180"]} 1', shell=True)
        if angle == '225':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["ring"]["225"]} 1', shell=True)
        if angle == '270':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["ring"]["270"]} 1', shell=True)
        if angle == '315':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["ring"]["315"]} 1', shell=True)

    # 0
    def l_0(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["ring"]["0"]} 1', shell=True)
        #os.system(f'gpio write {self.leds["ring"]["0"]} 1')

    # 45
    def l_45(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["ring"]["45"]} 1', shell=True)
        #os.system(f'gpio write {self.leds["ring"]["45"]} 1')

    # 90
    def l_90(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["ring"]["90"]} 1', shell=True)
        #os.system(f'gpio write {self.leds["ring"]["90"]} 1')

    # 135
    def l_135(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["ring"]["135"]} 1', shell=True)
        #os.system(f'gpio write {self.leds["ring"]["135"]} 1')

    # 180
    def l_180(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["ring"]["180"]} 1', shell=True)
        #os.system(f'gpio write {self.leds["ring"]["180"]} 1')

    # 225
    def l_225(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["ring"]["225"]} 1', shell=True)
        #os.system(f'gpio write {self.leds["ring"]["225"]} 1')

    # 270
    def l_270(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["ring"]["270"]} 1', shell=True)
        #os.system(f'gpio write {self.leds["ring"]["270"]} 1')

    # 315
    def l_315(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["ring"]["315"]} 1', shell=True)
        #os.system(f'gpio write {self.leds["ring"]["315"]} 1')

    # Все колцо
    def l_ring_all(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["ring"]["0"]} 1', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["45"]} 1', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["90"]} 1', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["135"]} 1', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["180"]} 1', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["225"]} 1', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["270"]} 1', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["315"]} 1', shell=True)

    # Выклчить все осветители кольца
    def l_off(self):
        subprocess.run(f'gpio write {self.leds["ring"]["0"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["45"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["90"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["135"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["180"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["225"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["270"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["315"]} 0', shell=True)
        #os.system(f'gpio write {self.leds["ring"]["0"]} 0')
        #os.system(f'gpio write {self.leds["ring"]["45"]} 0')
        #os.system(f'gpio write {self.leds["ring"]["90"]} 0')
        #os.system(f'gpio write {self.leds["ring"]["135"]} 0')
        #os.system(f'gpio write {self.leds["ring"]["180"]} 0')
        #os.system(f'gpio write {self.leds["ring"]["225"]} 0')
        #os.system(f'gpio write {self.leds["ring"]["270"]} 0')
        #os.system(f'gpio write {self.leds["ring"]["315"]} 0')

    # =============================================================================================#
    # ПОДСВЕТКА КАМЕРЫ
    # =============================================================================================#

    # Белый
    def l_white(self):
        state = str(os.popen(f'gpio read {self.leds["cams"]["white"]}').read()[0])
        if state == '0':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["cams"]["white"]} 1', shell=True)
        else:
            subprocess.run(f'gpio write {self.leds["cams"]["white"]} 0', shell=True)

    # Красный
    def l_red(self):
        state = str(os.popen(f'gpio read {self.leds["cams"]["red"]}').read()[0])
        if state == '0':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["cams"]["red"]} 1', shell=True)
        else:
            subprocess.run(f'gpio write {self.leds["cams"]["red"]} 0', shell=True)

    # Зеленый
    def l_green(self):
        state = str(os.popen(f'gpio read {self.leds["cams"]["green"]}').read()[0])
        if state == '0':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["cams"]["green"]} 1', shell=True)
        else:
            subprocess.run(f'gpio write {self.leds["cams"]["green"]} 0', shell=True)

    # Синий
    def l_blue(self):
        state = str(os.popen(f'gpio read {self.leds["cams"]["blue"]}').read()[0])
        if state == '0':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["cams"]["blue"]} 1', shell=True)
        else:
            subprocess.run(f'gpio write {self.leds["cams"]["blue"]} 0', shell=True)

    # Инфракрасный
    def l_ir(self):
        state = str(os.popen(f'gpio read {self.leds["cams"]["ir"]}').read()[0])
        if state == '0':
            self.l_close()
            subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 1', shell=True)
        else:
            subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 0', shell=True)

    # Вспышка
    def l_flash(self, t):
        subprocess.run(f'gpio write {self.leds["cams"]["white"]} 1', shell=True)
        #self.l_close()
        #self.l_ring_all()
        time.sleep(t)
        subprocess.run(f'gpio write {self.leds["cams"]["white"]} 0', shell=True)
        #self.l_close()
        subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 1', shell=True)

    # =============================================================================================#
    # РЕЖИМЫ
    # =============================================================================================#

    # Ожидание авторизации (Синий)
    def l_waiting(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["cams"]["blue"]} 1', shell=True)

    # Авторизация по радужке
    def l_auth(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["cams"]["white"]} 1', shell=True)

    # Начало обследования (Зеленый)
    def l_begin(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["cams"]["green"]} 1', shell=True)

    # Режим "зрачковые реакции"
    def l_pupil(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 1', shell=True)

    # Режим "нистагмография"
    def l_nistagm(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 1', shell=True)

    # Режим "покраснения"
    def l_redness_right(self):
        try:
            self.l_close()
            #t = 0.005
            #time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["90"]} 1', shell=True)
            #subprocess.run(f'gpio write {self.leds["ring"]["270"]} 1', shell=True)
            #subprocess.run(f'gpio write {self.leds["ring"]["0"]} 1', shell=True)
            #subprocess.run(f'gpio write {self.leds["ring"]["180"]} 1', shell=True)
        except Exception as err:
            print(err)

    def l_redness_left(self):
        try:
            self.l_close()
            #t = 0.005
            #time.sleep(t)
            #subprocess.run(f'gpio write {self.leds["ring"]["90"]} 1', shell=True)
            subprocess.run(f'gpio write {self.leds["ring"]["270"]} 1', shell=True)
            #subprocess.run(f'gpio write {self.leds["ring"]["0"]} 1', shell=True)
            #subprocess.run(f'gpio write {self.leds["ring"]["180"]} 1', shell=True)
        except Exception as err:
            print(err)

    def l_redness_center(self):
        self.l_close()
        subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 1', shell=True)

    def l_redness_center_white(self):
        self.l_close()
        self.l_ring_all()

    def l_redness_center_old(self):
        try:
            self.l_close()
            t = 0.005
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["0"]} 1', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["45"]} 1', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["90"]} 1', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["135"]} 1', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["180"]} 1', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["225"]} 1', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["270"]} 1', shell=True)
            time.sleep(t)
            subprocess.run(f'gpio write {self.leds["ring"]["315"]} 1', shell=True)
        except Exception as err:
            print(err)

    # Режим "ОДГ"
    def l_odg(self, angle):
        if angle == "center_white":
            self.l_close()
            subprocess.run(f'gpio write {self.leds["cams"]["white"]} 1', shell=True)
        if angle == "center":
            subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 1', shell=True)
            self.l_ring_all()
        if angle == "center_ir":
            self.l_close()
            subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 1', shell=True)
        if angle == "0":
            self.l_odg_close()
            subprocess.run(f'gpio write {self.leds["ring"]["0"]} 1', shell=True)
        if angle == "45":
            self.l_odg_close()
            subprocess.run(f'gpio write {self.leds["ring"]["45"]} 1', shell=True)
        if angle == "90":
            self.l_odg_close()
            subprocess.run(f'gpio write {self.leds["ring"]["90"]} 1', shell=True)
        if angle == "135":
            self.l_odg_close()
            subprocess.run(f'gpio write {self.leds["ring"]["135"]} 1', shell=True)
        if angle == "180":
            self.l_odg_close()
            subprocess.run(f'gpio write {self.leds["ring"]["180"]} 1', shell=True)
        if angle == "225":
            self.l_odg_close()
            subprocess.run(f'gpio write {self.leds["ring"]["225"]} 1', shell=True)
        if angle == "270":
            self.l_odg_close()
            subprocess.run(f'gpio write {self.leds["ring"]["270"]} 1', shell=True)
        if angle == "315":
            self.l_odg_close()
            subprocess.run(f'gpio write {self.leds["ring"]["315"]} 1', shell=True)
        if angle == "360":
            self.l_odg_close()
            subprocess.run(f'gpio write {self.leds["ring"]["0"]} 1', shell=True)

    # Выключение всех осветителей
    def l_close(self):
        t = 0.005
        time.sleep(t)
        subprocess.run(f'gpio write {self.leds["cams"]["white"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["cams"]["red"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["cams"]["green"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["cams"]["blue"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["ring"]["0"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["ring"]["45"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["ring"]["90"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["ring"]["135"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["ring"]["180"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["ring"]["225"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["ring"]["270"]} 0', shell=True)
        #time.sleep(t)
        subprocess.run(f'gpio write {self.leds["ring"]["315"]} 0', shell=True)
        #time.sleep(t)

    # Выключение всех осветителей
    def l_odg_close(self):
        subprocess.run(f'gpio write {self.leds["cams"]["ir"]} 1', shell=True)
        subprocess.run(f'gpio write {self.leds["cams"]["white"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["0"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["45"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["90"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["135"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["180"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["225"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["270"]} 0', shell=True)
        subprocess.run(f'gpio write {self.leds["ring"]["315"]} 0', shell=True)

