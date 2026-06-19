import json
from typing import Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum

from sympy import false


class PupilReaction(Enum):
    """Перечисление для зрачковой реакции"""
    PRESENT = "есть"
    ABSENT = "нет"


class AmplitudeSign(Enum):
    """Перечисление для амплитудного признака"""
    MIOSIS = "миоз"
    MYDRIASIS = "мидриаз"
    WEAK_REACTION = "слабая реакция"
    NORMAL = "нормальная"


class VelocitySign(Enum):
    """Перечисление для скоростного признака"""
    ABSENT = "отсутствует"
    SLOW = "замедленная"
    INCREASED = "увеличена"
    NORMAL = "нормальная"


class LatentPeriod(Enum):
    """Перечисление для латентного периода"""
    INCREASED = "увеличенный"
    NORMAL = "нормальный"


class UpperEyelidPosition(Enum):
    """Перечисление для положения верхнего века"""
    PTOSIS = "птоз"
    RETRACTION = "ретракция"
    NORMAL = "норма"


class EyeMovementVolume(Enum):
    """Перечисление для объема движения глаз"""
    LIMITED = "ограниченный"
    NORMAL = "нормальный"


@dataclass
class AnalysisResults:
    """Структура для хранения результатов анализа"""
    pupil_reaction: PupilReaction
    amplitude_sign: AmplitudeSign
    velocity_sign: VelocitySign
    latent_period: LatentPeriod
    asymmetry_pupilogram: float
    asymmetry_velocity: float
    upper_eyelid_position: UpperEyelidPosition
    eye_movement_volume: EyeMovementVolume
    vascular_reaction: str
    conclusion: str


class Features:
    """
    Класс для анализа результатов исследования переднего сегмента глаза
    """

    def __init__(self, pupillometry_result: Dict[str, Any],
                 odg_result: Dict[str, Any],
                 redness_result: Dict[str, int],
                 geometry_result: Dict[str, Any]):
        """
        Инициализация класса с результатами исследований

        Args:
            pupillometry_result: Результаты пупиллометрии
            odg_result: Результаты объема движения глаз
            redness_result: Результаты покраснений
            geometry_result: Результаты геометрии глазной щели
        """
        self.pupillometry_result = pupillometry_result
        self.odg_result = odg_result
        self.redness_result = redness_result
        self.geometry_result = geometry_result
        self.results = None
        self.analyze()
        self.generate_conclusion()
        self.to_dict()

    def _check_pupil_reaction(self) -> PupilReaction:
        """Определение наличия зрачковой реакции"""
        right_eye = self.pupillometry_result.get("right_eye", {})
        left_eye = self.pupillometry_result.get("left_eye", {})

        # Проверяем наличие изменений диаметра зрачка
        right_change = abs(right_eye.get("initial_diameter", 0) - right_eye.get("min_diameter", 0))
        left_change = abs(left_eye.get("initial_diameter", 0) - left_eye.get("min_diameter", 0))

        # Если изменение диаметра больше 0.5 мм, считаем что реакция есть
        if right_change > 0.5 or left_change > 0.5:
            return PupilReaction.PRESENT
        return PupilReaction.ABSENT

    def _check_amplitude_sign(self) -> AmplitudeSign:
        """Определение амплитудного признака зрачковой реакции"""
        if self._check_pupil_reaction() == PupilReaction.ABSENT:
            # Определяем миоз или мидриаз по начальному диаметру
            right_initial = self.pupillometry_result.get("right_eye", {}).get("initial_diameter", 5.0)
            left_initial = self.pupillometry_result.get("left_eye", {}).get("initial_diameter", 5.0)

            # Проверяем каждый глаз отдельно
            if right_initial < 3.0 or left_initial < 3.0:
                return AmplitudeSign.MIOSIS
            elif right_initial > 7.0 or left_initial > 7.0:
                return AmplitudeSign.MYDRIASIS
            else:
                return AmplitudeSign.NORMAL
        else:
            # Определяем силу реакции по амплитуде сужения
            right_amplitude = abs(self.pupillometry_result.get("right_eye", {}).get("initial_diameter", 0) -
                                  self.pupillometry_result.get("right_eye", {}).get("min_diameter", 0))
            left_amplitude = abs(self.pupillometry_result.get("left_eye", {}).get("initial_diameter", 0) -
                                 self.pupillometry_result.get("left_eye", {}).get("min_diameter", 0))
            avg_amplitude = (right_amplitude + left_amplitude) / 2

            if avg_amplitude < 1.0:
                return AmplitudeSign.WEAK_REACTION
            else:
                return AmplitudeSign.NORMAL

    def _check_velocity_sign(self) -> VelocitySign:
        """Определение скоростного признака зрачковой реакции"""
        right_velocity = self.pupillometry_result.get("right_eye", {}).get("constriction_velocity", 0)
        left_velocity = self.pupillometry_result.get("left_eye", {}).get("constriction_velocity", 0)
        avg_velocity = (right_velocity + left_velocity) / 2

        if avg_velocity == 0:
            return VelocitySign.ABSENT
        elif avg_velocity < 0.3:
            return VelocitySign.SLOW
        elif avg_velocity > 1.0:
            return VelocitySign.INCREASED
        else:
            return VelocitySign.NORMAL

    def _check_latent_period(self) -> LatentPeriod:
        """Определение латентного периода"""
        right_latent = self.pupillometry_result.get("right_eye", {}).get("latent_period", 0)
        left_latent = self.pupillometry_result.get("left_eye", {}).get("latent_period", 0)
        avg_latent = (right_latent + left_latent) / 2

        if avg_latent > 0.2:
            return LatentPeriod.INCREASED
        else:
            return LatentPeriod.NORMAL

    def _calculate_asymmetry(self) -> Tuple[float, float]:
        """Расчет асимметрии зрачковых реакций по амплитуде и скорости"""
        right_eye = self.pupillometry_result.get("right_eye", {})
        left_eye = self.pupillometry_result.get("left_eye", {})

        # Асимметрия по амплитуде
        right_amplitude = abs(right_eye.get("initial_diameter", 0) - right_eye.get("min_diameter", 0))
        left_amplitude = abs(left_eye.get("initial_diameter", 0) - left_eye.get("min_diameter", 0))

        if right_amplitude + left_amplitude > 0:
            asymmetry_pupilogram = abs(right_amplitude - left_amplitude) / (right_amplitude + left_amplitude) * 100
        else:
            asymmetry_pupilogram = 0

        # Асимметрия по скорости
        right_velocity = right_eye.get("constriction_velocity", 0)
        left_velocity = left_eye.get("constriction_velocity", 0)

        if right_velocity + left_velocity > 0:
            asymmetry_velocity = abs(right_velocity - left_velocity) / (right_velocity + left_velocity) * 100
        else:
            asymmetry_velocity = 0

        return asymmetry_pupilogram, asymmetry_velocity

    def _check_upper_eyelid_position(self) -> UpperEyelidPosition:
        """Определение положения верхнего века"""
        right_upper = self.geometry_result.get("right_eye", {}).get("upper_eyelid", 0)
        left_upper = self.geometry_result.get("left_eye", {}).get("upper_eyelid", 0)

        # Проверяем каждый глаз отдельно
        if right_upper > 5.0 or left_upper > 5.0:
            return UpperEyelidPosition.RETRACTION
        elif right_upper < 3.0 or left_upper < 3.0:
            return UpperEyelidPosition.PTOSIS
        else:
            return UpperEyelidPosition.NORMAL

    def _check_eye_movement_volume(self) -> EyeMovementVolume:
        """Определение объема движения глаз"""

        if self.odg_result.get("right_eye", {}).get("limitation", False) or self.odg_result.get("left_eye", {}).get("limitation", False):
            return EyeMovementVolume.LIMITED
        else:
            return EyeMovementVolume.NORMAL

    def _determine_vascular_reaction(self) -> str:
        """Определение сосудистой реакции по шкале Ефрона"""
        right_redness = self.redness_result.get("right_eye", 0)
        left_redness = self.redness_result.get("left_eye", 0)
        avg_redness = (right_redness + left_redness) / 2

        if avg_redness < 10:
            return "0 степени (норма)"
        elif avg_redness < 20:
            return "1 степени (легкая гиперемия)"
        elif avg_redness < 30:
            return "2 степени (умеренная гиперемия)"
        elif avg_redness < 40:
            return "3 степени (выраженная гиперемия)"
        else:
            return "4 степени (резко выраженная гиперемия)"

    def analyze(self) -> AnalysisResults:
        """Проведение полного анализа"""
        pupil_reaction = self._check_pupil_reaction()
        amplitude_sign = self._check_amplitude_sign()
        velocity_sign = self._check_velocity_sign()
        latent_period = self._check_latent_period()
        asymmetry_pupilogram, asymmetry_velocity = self._calculate_asymmetry()
        upper_eyelid_position = self._check_upper_eyelid_position()
        eye_movement_volume = self._check_eye_movement_volume()
        vascular_reaction = self._determine_vascular_reaction()

        self.results = AnalysisResults(
            pupil_reaction=pupil_reaction,
            amplitude_sign=amplitude_sign,
            velocity_sign=velocity_sign,
            latent_period=latent_period,
            asymmetry_pupilogram=asymmetry_pupilogram,
            asymmetry_velocity=asymmetry_velocity,
            upper_eyelid_position=upper_eyelid_position,
            eye_movement_volume=eye_movement_volume,
            vascular_reaction=vascular_reaction,
            conclusion=""
        )

    def generate_conclusion(self) -> str:
        """Формирование текстового заключения"""
        if not self.results:
            self.analyze()

        conclusion = "ЗАКЛЮЧЕНИЕ ПО РЕЗУЛЬТАТАМ ИССЛЕДОВАНИЯ ПЕРЕДНЕГО СЕГМЕНТА ГЛАЗА\n\n"

        # Зрачковая реакция
        conclusion += f"1. Зрачковая реакция: {self.results.pupil_reaction.value}.\n"

        # Амплитудный признак
        conclusion += f"2. Амплитудный признак зрачковой реакции: {self.results.amplitude_sign.value}.\n"

        # Скоростной признак
        conclusion += f"3. Скоростной признак зрачковой реакции: {self.results.velocity_sign.value}.\n"

        # Латентный период
        conclusion += f"4. Латентный период: {self.results.latent_period.value}.\n"

        # Асимметрия
        conclusion += f"5. Асимметрия зрачковых реакций: по амплитуде - {self.results.asymmetry_pupilogram:.1f}%, "
        conclusion += f"по скорости - {self.results.asymmetry_velocity:.1f}%.\n"

        # Положение верхнего века
        #conclusion += f"6. Положение верхнего века: {self.results.upper_eyelid_position.value}.\n"

        # Объем движения глаз
        conclusion += f"7. Объем движения глаз: {self.results.eye_movement_volume.value}.\n"

        # Сосудистая реакция
        #conclusion += f"8. Сосудистая реакция: {self.results.vascular_reaction}.\n\n"

        # Обоснование с числовыми значениями
        #conclusion += "ОБОСНОВАНИЕ:\n"

        right_eye = self.pupillometry_result.get("right_eye", {})
        left_eye = self.pupillometry_result.get("left_eye", {})

        #conclusion += f"- Начальный диаметр зрачка: правый глаз - {right_eye.get('initial_diameter', 0)} мм, "
        #conclusion += f"левый глаз - {left_eye.get('initial_diameter', 0)} мм.\n"

        #conclusion += f"- Минимальный диаметр зрачка: правый глаз - {right_eye.get('min_diameter', 0)} мм, "
        #conclusion += f"левый глаз - {left_eye.get('min_diameter', 0)} мм.\n"

        #conclusion += f"- Скорость сужения: правый глаз - {right_eye.get('constriction_velocity', 0)} мм/с, "
        #conclusion += f"левый глаз - {left_eye.get('constriction_velocity', 0)} мм/с.\n"

        #conclusion += f"- Латентный период: правый глаз - {right_eye.get('latent_period', 0)} с, "
        #conclusion += f"левый глаз - {left_eye.get('latent_period', 0)} с.\n"

        #conclusion += f"- Покраснение склеры: правый глаз - {self.redness_result.get('right_eye', 0)}%, "
        #conclusion += f"левый глаз - {self.redness_result.get('left_eye', 0)}%.\n"

        #conclusion += f"- Положение верхнего века: правый глаз - {self.geometry_result.get('right_eye', {}).get('upper_eyelid', 0)} мм, "
        #conclusion += f"левый глаз - {self.geometry_result.get('left_eye', {}).get('upper_eyelid', 0)} мм.\n"

        self.results.conclusion = conclusion

    def to_json(self) -> str:
        """Преобразование результатов в JSON формат"""
        if not self.results:
            self.analyze()

        result = {
            "analysis_results": {
                "pupil_reaction": self.results.pupil_reaction.value,
                "amplitude_sign": self.results.amplitude_sign.value,
                "velocity_sign": self.results.velocity_sign.value,
                "latent_period": self.results.latent_period.value,
                "asymmetry_pupilogram": round(self.results.asymmetry_pupilogram, 1),
                "asymmetry_velocity": round(self.results.asymmetry_velocity, 1),
                "upper_eyelid_position": self.results.upper_eyelid_position.value,
                "eye_movement_volume": self.results.eye_movement_volume.value,
                "vascular_reaction": self.results.vascular_reaction
            },
            "input_data": {
                "pupillometry_result": self.pupillometry_result,
                "odg_result": self.odg_result,
                "redness_result": self.redness_result,
                "geometry_result": self.geometry_result
            },
            "conclusion": self.generate_conclusion()
        }

        return json.dumps(result, ensure_ascii=False, indent=2)

    def to_dict(self) -> str:
        """Преобразование результатов в JSON формат"""
        if not self.results:
            self.analyze()

        result = {
            "analysis_results": {
                "pupil_reaction": self.results.pupil_reaction.value,
                "amplitude_sign": self.results.amplitude_sign.value,
                "velocity_sign": self.results.velocity_sign.value,
                "latent_period": self.results.latent_period.value,
                "asymmetry_pupilogram": round(self.results.asymmetry_pupilogram, 1),
                "asymmetry_velocity": round(self.results.asymmetry_velocity, 1),
                "upper_eyelid_position": self.results.upper_eyelid_position.value,
                "eye_movement_volume": self.results.eye_movement_volume.value,
                "vascular_reaction": self.results.vascular_reaction
            },
            "input_data": {
                "pupillometry_result": self.pupillometry_result,
                "odg_result": self.odg_result,
                "redness_result": self.redness_result,
                "geometry_result": self.geometry_result
            },
            "conclusion": self.results.conclusion
        }
        self.results = result