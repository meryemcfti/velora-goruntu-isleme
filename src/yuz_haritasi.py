import cv2
import numpy as np
import mediapipe as mp

from pathlib import Path
from functools import lru_cache
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


MODEL_YOLU = (
    Path(__file__).resolve().parents[1]
    / "models"
    / "face_landmarker.task"
)


@lru_cache(maxsize=1)
def yuz_haritasi_modeli():

    secenekler = vision.FaceLandmarkerOptions(
        base_options=python.BaseOptions(
            model_asset_path=str(MODEL_YOLU)
        ),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=2,
        min_face_detection_confidence=0.6,
        min_face_presence_confidence=0.6
    )

    return vision.FaceLandmarker.create_from_options(
        secenekler
    )


def yuz_haritasi_cikar(goruntu):

    if (
        not isinstance(goruntu, np.ndarray)
        or goruntu.size == 0
        or goruntu.ndim != 3
        or goruntu.shape[2] != 3
        or goruntu.dtype != np.uint8
    ):
        return []

    rgb = cv2.cvtColor(
        goruntu, cv2.COLOR_BGR2RGB
    )

    mp_goruntu = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb
    )

    sonuc = yuz_haritasi_modeli().detect(
        mp_goruntu
    )

    h, w = goruntu.shape[:2]

    return [
        np.array([
            [n.x * w, n.y * h, n.z * w]
            for n in yuz
        ], dtype=np.float32)
        for yuz in sonuc.face_landmarks
    ]
