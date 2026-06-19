

class Eop():

    def __init__(self):
        self.questions = ['1️⃣ Повышенная возбудимость',
                          '2️⃣ Эмоциональная лабильность',
                          '3️⃣ Плаксивость',
                          '4️⃣ Беспокойство',
                          '5️⃣ Нарушение сна',
                          '6️⃣ Суетливость',
                          '7️⃣ Нарушение концентрации внимания',
                          '8️⃣ Слабость',
                          '9️⃣ Потливость',
                          '🔟 Нарушение сердцебиения',
                          '1️⃣1️⃣ Дрожь в теле',
                          '1️⃣2️⃣ Потеря веса',
                          '1️⃣3️⃣ Частый стул',
                          '1️⃣4️⃣ Нарушение менструального цикла',
                          '1️⃣5️⃣ Нарушение потенции',
                          '1️⃣6️⃣ Мышечная слабость',
                          '1️⃣7️⃣ Выпячивание глаза (или двух)',
                          '1️⃣8️⃣ Неожиданная боль за глазом',
                          '1️⃣9️⃣ Боль при движении глаз',
                          '2️⃣0️⃣ Покраснение век',
                          '2️⃣1️⃣ Покраснение конъюнктивы',
                          '2️⃣2️⃣ Отек век',
                          '2️⃣3️⃣ Отек слизистой оболочки глаза',
                          '2️⃣4️⃣ Чувство сухости',
                          '2️⃣5️⃣ Редкое мигание',
                          '2️⃣6️⃣ Непостоянное двоение (утром)',
                          '2️⃣7️⃣ Отеки век (утром)'
                          ]
        self.types_exo = ['Тиреотоксический экзофтальм',
                          'Отечный экзофтальм',
                          'Эндокринная миопатия']
        self.key_tireo = []
        self.key_otech = []
        self.key_mio = []
        self.card_tireo = 15 * [0]  # 7 вопросов, 4 симптома, 2 доп, 2 измерение
        self.card_otech = 14 * [0]  # 3 вопроса, 3 симптома, 5 доп, 3 измерения
        self.card_mio = 9 * [0]  # 4 вопроса, 1 симптом, 2 доп, 2 измерения
        self.symptoms_card = 18 * [0]
        self.add_card = 6 * [0]

    def set_symptoms_card(self, symptoms_card):
        self.symptoms_card = symptoms_card
        print('symptoms_card =', symptoms_card)
        self.check_symptoms()
        return self.get_full_type_exo()

    def set_add_card(self, add_card):
        self.add_card = add_card
        print('add_card =', add_card)
        self.check_add()
        return self.get_full_type_exo()

    def get_type_exo(self, answers):
        for key, value in answers.items():
            if key == self.questions[0] and value in ['⚠️', '🚩', '⛔']:
                self.key_tireo.append(True)
                self.card_tireo[0] = 1
            if key == self.questions[4] and value in ['⚠️', '🚩', '⛔']:
                self.key_tireo.append(True)
                self.card_tireo[1] = 1
            if key == self.questions[9] and value in ['⚠️', '🚩', '⛔']:
                self.key_tireo.append(True)
                self.card_tireo[2] = 1
            if key == self.questions[10] and value in ['⚠️', '🚩', '⛔']:
                self.key_tireo.append(True)
                self.card_tireo[3] = 1
            if key == self.questions[13] and value in ['⚠️', '🚩', '⛔']:
                self.key_tireo.append(True)
                self.card_tireo[4] = 1
            if key == self.questions[16] and value in ['⚠️', '🚩']:
                self.key_tireo.append(True)
                self.card_tireo[5] = 1
            if key == self.questions[24] and value in ['⚠️', '🚩', '⛔']:
                self.key_tireo.append(True)
                self.card_tireo[6] = 1

            if key == self.questions[16] and value in ['⚠️', '🚩', '⛔']:
                self.key_otech.append(True)
                self.card_otech[0] = 1
            if key == self.questions[25] and value in ['⚠️', '🚩', '⛔']:
                self.key_otech.append(True)
                self.card_otech[1] = 1
            if key == self.questions[26] and value in ['⚠️', '🚩', '⛔']:
                self.key_otech.append(True)
                self.card_otech[2] = 1

            if key == self.questions[14] and value in ['⚠️', '🚩', '⛔']:
                self.key_mio.append(True)
                self.card_mio[0] = 1
            if key == self.questions[16] and value in ['⚠️', '🚩', '⛔']:
                self.key_mio.append(True)
                self.card_mio[1] = 1
            if key == self.questions[22] and value in ['⚠️', '🚩', '⛔']:
                self.key_mio.append(True)
                self.card_mio[2] = 1
            if key == self.questions[25] and value in ['⚠️', '🚩', '⛔']:
                self.key_mio.append(True)
                self.card_mio[3] = 1
        res = ''
        if len(self.key_tireo) >= 3:
            res = self.types_exo[0]
        else:
            if len(self.key_tireo) > 0 or len(self.key_otech) > 0 or len(self.key_mio) > 0:
                tireo_perc = (len(self.key_tireo) / 7) * 100
                otech_perc = (len(self.key_otech) / 3) * 100
                mio_perc = (len(self.key_mio) / 4) * 100
                print('tireo_perc =', tireo_perc, 'otech_perc =', otech_perc, 'mio_perc =', mio_perc)
                res_perc = tireo_perc
                res = self.types_exo[0]
                if otech_perc > res_perc:
                    res_perc = otech_perc
                    res = self.types_exo[1]
                if mio_perc > res_perc:
                    res_perc = mio_perc
                    res = self.types_exo[2]
        return res

    def check_symptoms(self):
        if self.symptoms_card[3] == 1:  # Дальримпль. Широко раскрытые глазные щели
            self.card_tireo[7] = 1
            self.card_otech[3] = 1
            self.card_mio[4] = 1
        else:
            self.card_tireo[7] = 0
            self.card_otech[3] = 0
            self.card_mio[4] = 0

        if self.symptoms_card[2] == 1:  # Роденбаха. Дрожание верхнего века
            self.card_tireo[8] = 1
            self.card_otech[4] = 1
        else:
            self.card_tireo[8] = 0
            self.card_otech[4] = 0

        if self.symptoms_card[4] == 1:  # Грефе. При движении глаз книзу, видна склеральная полоска
            self.card_tireo[9] = 1
        else:
            self.card_tireo[9] = 0

        if self.symptoms_card[8] == 1:  # Штельвага. Редкое мигание
            self.card_tireo[10] = 1
        else:
            self.card_tireo[10] = 0

        if self.symptoms_card[0] == 1:  # Гифферда-Энроса. Отек век (максимальный – утром)
            self.card_otech[5] = 1
        else:
            self.card_otech[5] = 0

    def check_add(self):

        if self.add_card[4] == 1:  # Пристальный взгляд
            self.card_tireo[11] = 1
        else:
            self.card_tireo[11] = 0

        if self.add_card[0] == 1:  # Глазная щель не закрывается полностью
            self.card_otech[6] = 1
            self.card_mio[5] = 1
        else:
            self.card_otech[6] = 0
            self.card_mio[5] = 0

        if self.add_card[3] == 1:  # При взгляде вверх ВД повышается на 36 мм рт.ст.
            self.card_otech[7] = 1
        else:
            self.card_otech[7] = 0

        if self.add_card[2] == 1:  # Оптическая нейропатия
            self.card_otech[8] = 1
        else:
            self.card_otech[8] = 0

        if self.add_card[1] == 1:  # Кератопатия или язва роговицы
            self.card_otech[9] = 1
        else:
            self.card_otech[9] = 0

        if self.add_card[5] == 1:  # Экзофтальм
            self.card_tireo[12] = 1
            self.card_otech[10] = 1
            self.card_mio[6] = 1
        else:
            self.card_tireo[12] = 0
            self.card_otech[10] = 0
            self.card_mio[6] = 0

    def get_full_type_exo(self):
        _form = 'подозрения на ЭОП отсутствуют'
        v_tireo = sum(1 for i in self.card_tireo if i == 1) / len(self.card_tireo)
        v_otech = sum(1 for i in self.card_otech if i == 1) / len(self.card_otech)
        v_mio = sum(1 for i in self.card_mio if i == 1) / len(self.card_mio)
        print('v_tireo=', v_tireo)
        print('v_otech=', v_otech)
        print('v_mio=', v_mio)
        if v_tireo > 0 or v_otech > 0 or v_mio > 0:
            if v_otech <= v_tireo >= v_mio:
                _form = 'Тиреотоксический экзофтальм'
            elif v_tireo <= v_otech >= v_mio:
                _form = 'Отечный экзофтальм'
            elif v_tireo <= v_mio >= v_otech:
                _form = 'Эндокринная миопатия'
        return _form

