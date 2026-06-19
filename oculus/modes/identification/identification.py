"""
Идентификация по радужной оболочке: загрузка ONNX-модели, предобработка и вычисление эмбеддингов,
оценка сходства для правого/левого глаза.
"""
from pydantic import BaseModel
import lancedb
import pyarrow as pa
import time
from PIL import Image
import numpy as np
import os
import glob
import numpy as np
from oml.registry.transforms import get_transforms_for_pretrained
import onnxruntime


class Identification():
    """
    Singleton-класс для идентификации по радужке. Загружает ONNX-модель и трансформации,
    предоставляет метод `iris_id` для вычисления сходства двух изображений радужки.
    """

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Identification.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.base_folder: str = kwargs['base_folder']
        self.modeltype: str = 'vits16_dino'
        self.model, self.transform = self.__get_model(self.base_folder)
        self.status: str = 'empty'
        self.similarity_right: float = 0.0
        self.similarity_left: float = 0.0
        self.embeddings_right: list | None = None
        self.embeddings_left: list | None = None

    # создаем модель идентификации
    def __get_model(self, base_folder: str):
        try:
            path_onnxweights = os.path.join(base_folder, 'modes', 'identification', 'models', 'iris_vits16_cpu.onnx')
            model = onnxruntime.InferenceSession(path_onnxweights)
            transform, _ = get_transforms_for_pretrained(self.modeltype)
            return model, transform
        except Exception as err:
            print("[ERROR]: Ошибка создания модели идентификации: " + str(err))

    # идентификация по радужной оболочке
    def iris_id(self, iris_right: np.ndarray, iris_left: np.ndarray) -> None:
        """
        Вычисляет эмбеддинги и оценивает сходство для правого и левого глаза.
        """
        self.embeddings_right = self.__get_embeddings(iris_right)
        self.embeddings_left = self.__get_embeddings(iris_left)
        self.similarity_right = self.__get_similarity(self.embeddings_right)
        self.similarity_left = self.__get_similarity(self.embeddings_left)

    # подготовка фото для нейронной сети
    def __img_preprocessing(self, img: np.ndarray):
        img_pil = Image.fromarray(img)
        tens = self.transform(img_pil)
        return tens

    # извлечение эмбеддингов
    def __get_embeddings(self, img: np.ndarray):
        tens = self.__img_preprocessing(img)
        ort_inputs = {self.model.get_inputs()[0].name: tens.unsqueeze(0).numpy()}
        embeddings = self.model.run(None, ort_inputs)[0][0].tolist()
        return embeddings

    # определение сходства
    def __get_similarity(self, emb: list | None) -> float:
        similarity = 0.0
        #....
        return similarity