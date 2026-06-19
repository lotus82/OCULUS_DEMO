"""
Модуль сценариев обследований (Inspection): координирует запуск методик (покраснение, пупиллометрия,
нистагмография, ОДГ), собирает результаты и метаданные обследования.
"""
from datetime import datetime
from threading import Thread, Event
import uuid
from modes.inspections.methods.redness.redness import Redness
from modes.inspections.methods.pupillometry.pupillometry import Pupillometry
from modes.inspections.methods.nystagmography.nystagmography import Nystagmography
from modes.inspections.methods.odg.odg import Odg

class Inspection:
    """
    Оркестратор обследования. Управляет жизненным циклом обследования пациента,
    параметрами съемки и агрегирует результаты методик в единую структуру.
    """

    '''
    result: {
             'guid': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049',
             'date': '25-04-2024_11:32:06',
             'subject': '158',
             'result': {
                        'geometry': {
                                     'right': {
                                               'width': 10.2,
                                               'length': 29.7,
                                               'square': 278.3,
                                               'angle': 15
                                              },
                                     'left': {
                                              'width': 10.9,
                                              'length':29.1,
                                              'square': 281.2,
                                              'angle':16
                                             }
                                    },
                        'redness': {
                                    'right': {
                                              'level': 7.8
                                             },
                                    'left': {
                                             'level': 8.1
                                            }
                                   },
                        'pupillometry': {
                                         'parameters': {
                                                         'lighting': {
                                                                      'ir': 850,
                                                                      'flash': 'white'
                                                                     },
                                                         'time': {
                                                                  'until': 1500,
                                                                  'flash': 0.05,
                                                                  'after': 2500
                                                                 },
                                                         'cam': {
                                                                 'fps': 30,
                                                                 'width': 640,
                                                                 'height': 480
                                                                }
                                                        },
                                         'right': {
                                                   'graph': [[1, 0.0, 5.31, 315, 238], [2, 0.0, 5.31, 314, 237]],
                                                   'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_pupillometry_right_center_25-04-2024_11-32-06.mp4',
                                                   'D_initial': 5.31,
                                                   'T_latency': 0.28,
                                                   'A_contraction': 1.41,
                                                   'T_contraction': 0.49,
                                                   'T_expansion': 2.25,
                                                   'V_contraction': 2.93,
                                                   'V_expansion': 0.65,
                                                   'D_final': 4.96
                                                  },
                                         'left': {
                                                  'graph': [[1, 0.0, 5.30, 343, 245], [2, 0.0, 5.31, 342, 246]],
                                                  'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_pupillometry_left_center_25-04-2024_11-32-06.mp4',
                                                  'D_initial': 5.30,
                                                  'T_latency': 0.29,
                                                  'A_contraction': 1.39,
                                                  'T_contraction': 0.48,
                                                  'T_expansion': 2.23,
                                                  'V_contraction': 2.91,
                                                  'V_expansion': 0.63,
                                                  'D_final': 4.95
                                                 }
                                        },
                        'nystagmography': {
                                           'right': {},
                                           'left': {}
                                          },
                        'odg': {
                                'parameters': {
                                               'lighting': {
                                                            'ir': 850,
                                                            'ring': 'white'
                                                           },
                                               'time': {
                                                        'between': 5000
                                                       },
                                               'cam': {
                                                       'fps': 30,
                                                       'width': 1920,
                                                       'height': 1080
                                                      }
                                              },
                                'right': {
                                          'center': {
                                                     'inner_corner': [768, 329],
                                                     'outer_corner': [1312, 718],
                                                     'pupil_center': [975, 501],
                                                     'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_right_center_25-04-2024_11-33-00.jpg'
                                                    },
                                          '0': {
                                                'inner_corner': [768, 329],
                                                'outer_corner': [1312, 718],
                                                'pupil_center': [970, 452],
                                                'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_right_0_25-04-2024_11-33-05.jpg'
                                               },
                                          '45': {
                                                 'inner_corner': [768, 329],
                                                 'outer_corner': [1312, 718],
                                                 'pupil_center': [1051, 623],
                                                 'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_right_45_25-04-2024_11-33-10.jpg'
                                                },
                                          '90': {
                                                 'inner_corner': [768, 329],
                                                 'outer_corner': [1312, 718],
                                                 'pupil_center': [975, 501],
                                                 'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_right_90_25-04-2024_11-33-15.jpg'
                                                },
                                          '135': {
                                                  'inner_corner': [768, 329],
                                                  'outer_corner': [1312, 718],
                                                  'pupil_center': [975, 501],
                                                  'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_right_135_25-04-2024_11-33-20.jpg'
                                                 },
                                          '180': {
                                                  'inner_corner': [768, 329],
                                                  'outer_corner': [1312, 718],
                                                  'pupil_center': [972, 623],
                                                  'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_right_180_25-04-2024_11-33-25.jpg'
                                                 },
                                          '225': {
                                                  'inner_corner': [768, 329],
                                                  'outer_corner': [1310, 718],
                                                  'pupil_center': [973, 501],
                                                  'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_right_225_25-04-2024_11-33-30.jpg'
                                                 },
                                          '270': {
                                                  'inner_corner': [768, 329],
                                                  'outer_corner': [1314, 718],
                                                  'pupil_center': [974, 501],
                                                  'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_right_270_25-04-2024_11-33-35.jpg'
                                                 },
                                          '315': {
                                                  'inner_corner': [768, 329],
                                                  'outer_corner': [1312, 718],
                                                  'pupil_center': [975, 501],
                                                  'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_right_315_25-04-2024_11-33-40.jpg'
                                                 },
                                          'graph': [[0, 27], [45, 31], [90, 48], [135, 34], [180, 29], [225, 32], [270, 51], [315, 33]]
                                         },
                                'left': {
                                         center': {
                                                    'inner_corner': [768, 329],
                                                    'outer_corner': [1312, 718],
                                                    'pupil_center': [975, 501],
                                                    'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_left_center_25-04-2024_11-33-00.jpg'
                                                   },
                                         '0': {
                                               'inner_corner': [768, 329],
                                               'outer_corner': [1312, 718],
                                               'pupil_center': [970, 452],
                                               'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_left_0_25-04-2024_11-33-05.jpg'
                                              },
                                         '45': {
                                                'inner_corner': [768, 329],
                                                'outer_corner': [1312, 718],
                                                'pupil_center': [1051, 623],
                                                'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_left_45_25-04-2024_11-33-10.jpg'
                                               },
                                         '90': {
                                                'inner_corner': [768, 329],
                                                'outer_corner': [1312, 718],
                                                'pupil_center': [975, 501],
                                                'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_left_90_25-04-2024_11-33-15.jpg'
                                               },
                                         '135': {
                                                 'inner_corner': [768, 329],
                                                 'outer_corner': [1312, 718],
                                                 'pupil_center': [975, 501],
                                                 'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_left_135_25-04-2024_11-33-20.jpg'
                                                },
                                         '180': {
                                                 'inner_corner': [768, 329],
                                                 'outer_corner': [1312, 718],
                                                 'pupil_center': [972, 623],
                                                 'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_left_180_25-04-2024_11-33-25.jpg'
                                                },
                                         '225': {
                                                 'inner_corner': [768, 329],
                                                 'outer_corner': [1310, 718],
                                                 'pupil_center': [973, 501],
                                                 'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_left_225_25-04-2024_11-33-30.jpg'
                                                },
                                         '270': {
                                                 'inner_corner': [768, 329],
                                                 'outer_corner': [1314, 718],
                                                 'pupil_center': [974, 501],
                                                 'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_left_270_25-04-2024_11-33-35.jpg'
                                                },
                                         '315': {
                                                 'inner_corner': [768, 329],
                                                 'outer_corner': [1312, 718],
                                                 'pupil_center': [975, 501],
                                                 'file': 'b199cdbf-5103-4689-9a7d-b6a5cae0a049_158_odg_left_315_25-04-2024_11-33-40.jpg'
                                                },
                                         'graph': [[0, 29], [45, 30], [90, 47], [135, 34], [180, 27], [225, 31], [270, 53], [315, 32]]
                                        }
                               }
                       }
            }
    '''

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Inspection.instance

    # инициализация
    def __init__(self, subject, led):
        self.__subject = subject
        self.led = led
        self.method = None  # режим обследования
        self.status_redness = False
        self.status_pupillometry = False
        self.status_nystagmus = False
        self.status_odg = False
        self.uuid = None
        self.date = self.get_date_str()
        self.event_terminate = Event()
        self.scenario = ['pupillometry'] # empty, in_process, cancelled, finished
        self.status = 'waiting' # waiting, instructing, in_progress, terminated, completed
        self.process = None
        self.result = {}
        self._frame_getter = None  # источник кадров для проверки готовности

    # установка сгенерированного идентификатора обследования
    def set_uuid(self):
        _uuid = str(uuid.uuid4().hex)
        self.uuid = _uuid

    # установка даты и времени начала обследования
    def set_date_and_time(self):
        _date_and_time = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        self.date = _date_and_time

    # получение текущей даты в ввиде строки
    def get_date_str(self):
        current_datetime = datetime.now()
        return current_datetime.strftime("%d-%m-%Y_%H-%M-%S")

    # установка сценария проведения обследования
    def set_scenario(self, methods_list):
        self.scenario = methods_list

    # передача источника кадров для ожидания готовности камеры
    def set_frame_getter(self, frame_getter):
        self._frame_getter = frame_getter

    #
    def __regulation_scenario(self):
        for method in self.scenario:
            if self.event_terminate.is_set():
                self.status = 'terminated'
                return self
            self.method = method
            self.process = Pupillometry(self.__subject)
            self.process.start()
        self.status = 'completed'

    #
    def check_status(self):
        if self.status_redness and self.status_pupillometry and self.status_odg:
            return True
        else:
            return False

    # запуск обследования
    def start(self):
        self.event_terminate.clear()
        # ожидание готовности камеры (если передан источник кадров)
        try:
            if self._frame_getter is not None:
                self.status = 'waiting_camera'
                # ждем до 5 секунд готовности камеры
                self._frame_getter.wait_ready(timeout=5.0)
        except Exception:
            pass
        # ...

    # завершение обследования
    def stop(self):
        self.event_terminate.set()


