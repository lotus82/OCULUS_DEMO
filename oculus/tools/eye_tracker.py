import math
from collections import deque


class EyeTracker:
    def __init__(self, max_history=10, iris_size_threshold=0.2, movement_threshold=0.3,
                 pupil_iris_distance_threshold=0.5):
        self.history = deque(maxlen=max_history)
        self.iris_size_threshold = iris_size_threshold
        self.movement_threshold = movement_threshold
        self.pupil_iris_distance_threshold = pupil_iris_distance_threshold

    # проверка кадра
    def validate_frame(self, pupil, iris):
        # Если детектор не нашел оба объекта, возвращаем последний валидный кадр
        if pupil is None or iris is None:
            return self._get_last_valid() if self.history else None

        p_x, p_y, p_rx, p_ry = pupil
        i_x, i_y, i_rx, i_ry = iris

        # Проверка анатомических ограничений
        if not self._check_anatomical_constraints(pupil, iris):
            return self._get_last_valid() if self.history else None

        # Проверка стабильности размера радужки
        if not self._check_iris_size_stability(iris):
            return self._get_last_valid() if self.history else None

        # Проверка плавности движения
        if not self._check_movement_smoothness(pupil, iris):
            return self._get_last_valid() if self.history else None

        # Если все проверки пройдены, добавляем кадр в историю
        valid_frame = (pupil, iris)
        self.history.append(valid_frame)
        return valid_frame

    # проверяем анатомию
    def _check_anatomical_constraints(self, pupil, iris):
        p_x, p_y, p_rx, p_ry = pupil
        i_x, i_y, i_rx, i_ry = iris

        # Размер зрачка не должен превышать размер радужки
        if p_rx > i_rx or p_ry > i_ry:
            return False

        # Центры должны быть близки
        distance = math.sqrt((p_x - i_x) ** 2 + (p_y - i_y) ** 2)
        avg_iris_radius = (i_rx + i_ry) / 2
        if distance > avg_iris_radius * self.pupil_iris_distance_threshold:
            return False

        return True

    # Сравниваем с средним размером из истории
    def _check_iris_size_stability(self, iris):
        if not self.history:
            return True

        # Сравниваем с средним размером из истории
        _, prev_iris = self.history[-1]
        i_rx, i_ry = iris[2], iris[3]
        prev_irx, prev_iry = prev_iris[2], prev_iris[3]

        avg_current = (i_rx + i_ry) / 2
        avg_prev = (prev_irx + prev_iry) / 2

        size_change = abs(avg_current - avg_prev) / avg_prev
        return size_change <= self.iris_size_threshold

    # Проверяем резкие перемещения относительно предыдущего кадра
    def _check_movement_smoothness(self, pupil, iris):
        if not self.history:
            return True

        # Проверяем резкие перемещения относительно предыдущего кадра
        prev_pupil, prev_iris = self.history[-1]

        # Для зрачка
        p_dx = pupil[0] - prev_pupil[0]
        p_dy = pupil[1] - prev_pupil[1]
        pupil_distance = math.sqrt(p_dx ** 2 + p_dy ** 2)

        # Для радужки
        i_dx = iris[0] - prev_iris[0]
        i_dy = iris[1] - prev_iris[1]
        iris_distance = math.sqrt(i_dx ** 2 + i_dy ** 2)

        avg_iris_radius = (prev_iris[2] + prev_iris[3]) / 2
        max_allowed_movement = avg_iris_radius * self.movement_threshold

        return pupil_distance <= max_allowed_movement and iris_distance <= max_allowed_movement

    # возвращаем последний валидный кадр
    def _get_last_valid(self):
        return self.history[-1] if self.history else None


if __name__ == "__main__":
    tracker = EyeTracker()
    for frame in video_stream:
        pupil = detector.get_pupil(frame) # (x, y, rx, ry)
        iris = detector.get_iris(frame) # (x, y, rx, ry)

        validated = tracker.validate_frame(pupil, iris)
        if validated:
            # Добавляем в список для трекинга
            tracking_list.append(validated)