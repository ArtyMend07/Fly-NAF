import numpy as np

from flynaf import config


def reads_closed(pixels: np.ndarray, margin: float | None = None) -> bool | None:
    margin = config.VISION_DYNAMICS.door_button_colour_margin if margin is None else margin
    _blue, green, red = pixels.reshape(-1, pixels.shape[-1])[:, :3].astype(np.float64).mean(axis=0)
    if green > red + margin:
        return True
    if red > green + margin:
        return False
    return None


def patch_around(frame: np.ndarray, side: str) -> np.ndarray:
    motor = config.MOTOR_CALIBRATION
    x = getattr(motor, f'{side}_door_button_x')
    y = getattr(motor, f'{side}_door_button_y')
    half = config.VISION_DYNAMICS.door_button_half_size
    return frame[y - half:y + half, x - half:x + half]
