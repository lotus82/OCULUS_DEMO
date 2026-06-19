#from gtts import gTTS
#import mutagen.mp3
#import pygame
import os
import vlc
from threading import Thread

class Voiceover:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Voiceover.instance

    # инициализация
    def __init__(self, path):
        self.path = path
        self.player = None

    # Воспроизведение
    def __play(self, fn):
        try:
            self.player = vlc.MediaPlayer(os.path.join(self.path, fn))
            self.player.play()
            return True
        except Exception as err:
            print("[ERROR]: Ошибка воспроизведения голоса: ", os.path.join(self.path, fn), " ", str(err))
            return False

    # запуск плейера
    def start(self, fn):
        t = Thread(target=self.__play, args=(fn,))
        t.daemon = True
        t.start()

    # остановка воспроизведения
    def stop(self):
        self.player.stop()

'''
    # Ситез речи
    def synthesis(self, text, path):
        try:
            tts = gTTS(text, lang='ru')
            tts.save(path)
            # print("[INFO]: Ситез речи в файл tts_output.mp3 : ", text)
            return True
        except Exception as err:
            print("[ERROR]: Ошибка ситеза речи: ", text, " ", str(err))
            return False

    # Воспроизведение
    def play_(self, path):
        try:
            mp3 = mutagen.mp3.MP3(path)
            pygame.init()
            pygame.mixer.init(frequency=mp3.info.sample_rate)
            pygame.mixer.music.load(path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            #print("[INFO]: Успешное воспроизведение голоса: ", path)
            #os.remove(path)
            return True
        except Exception as err:
            print("[ERROR]: Ошибка воспроизведения голоса: ", path, " ", str(err))
            return False

    # Озвучка
    def get_voice(self, text, path):
        if self.synthesis(text, path):
            self.play(path)#'tts_output.mp3'
            
'''