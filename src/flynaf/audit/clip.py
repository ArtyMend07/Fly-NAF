import os

import cv2
import numpy as np

from flynaf import config
from flynaf.env.frame_recorder import FRAME_SUFFIX, frame_time

STILL_SUFFIX = '.jpg'


def frames_between(folder: str, start_sec: float, end_sec: float) -> list:
    names = sorted(name for name in os.listdir(folder) if name.endswith(FRAME_SUFFIX))
    return [name for name in names if start_sec <= frame_time(name) <= end_sec]


def evenly_kept(names: list, most: int) -> list:
    if len(names) <= most:
        return names
    picks = np.linspace(0, len(names) - 1, most).round().astype(int)
    return [names[index] for index in picks]


def scaled(frame: np.ndarray, width: int) -> np.ndarray:
    height = round(frame.shape[0] * width / frame.shape[1])
    return cv2.resize(frame, (width, height))


def captioned(image: np.ndarray, caption: str, params=None) -> np.ndarray:
    params = params or config.NIGHT_CLIP
    band = np.zeros((params.caption_height, image.shape[1], 3), dtype=np.uint8)
    baseline = params.caption_height - params.caption_margin
    cv2.putText(band, caption, (params.caption_margin, baseline), cv2.FONT_HERSHEY_SIMPLEX,
                params.caption_scale, params.caption_colour, 1, cv2.LINE_AA)
    return np.vstack([image, band])


def nearest(names: list, second: float) -> str:
    return min(names, key=lambda name: abs(frame_time(name) - second))


def write_still(folder: str, names: list, second: float, compose, clip_path: str) -> str:
    name = nearest(names, second)
    still_path = os.path.splitext(clip_path)[0] + STILL_SUFFIX
    cv2.imwrite(still_path, compose(cv2.imread(os.path.join(folder, name)), frame_time(name)))
    return still_path


def open_writer(out_path: str, size: tuple, params) -> cv2.VideoWriter:
    for codec in params.codecs:
        writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*codec), params.playback_fps, size)
        if writer.isOpened():
            return writer
        writer.release()
    raise RuntimeError(f'no video codec of {params.codecs} could write {out_path}')


def write_clip(folder: str, names: list, compose, out_path: str, params=None) -> int:
    params = params or config.NIGHT_CLIP
    if not names:
        raise ValueError(f'no frame in {folder} falls inside the requested window')
    writer = None
    try:
        for name in names:
            frame = compose(cv2.imread(os.path.join(folder, name)), frame_time(name))
            if writer is None:
                writer = open_writer(out_path, (frame.shape[1], frame.shape[0]), params)
            writer.write(frame)
    finally:
        if writer is not None:
            writer.release()
    return len(names)
