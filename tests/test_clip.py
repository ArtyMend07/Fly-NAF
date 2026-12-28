import dataclasses
import os

import cv2
import numpy as np
import pytest

from flynaf import config
from flynaf.audit import clip
from flynaf.env.frame_recorder import frame_name


@pytest.fixture
def frames(tmp_path):
    for second in (1.0, 2.0, 3.0, 4.0, 5.0):
        cv2.imwrite(os.path.join(tmp_path, frame_name(second)), np.zeros((72, 128, 3), dtype=np.uint8))
    return str(tmp_path)


def test_only_frames_inside_the_window_are_taken(frames):
    assert clip.frames_between(frames, 2.0, 4.0) == [frame_name(2.0), frame_name(3.0), frame_name(4.0)]


@pytest.mark.parametrize('most, expected', [
    (10, ['a', 'b', 'c', 'd', 'e']),
    (3, ['a', 'c', 'e']),
    (2, ['a', 'e']),
])
def test_a_long_window_is_thinned_evenly_and_keeps_both_ends(most, expected):
    assert clip.evenly_kept(['a', 'b', 'c', 'd', 'e'], most) == expected


def test_a_frame_is_scaled_to_the_clip_width_keeping_its_shape():
    assert clip.scaled(np.zeros((72, 128, 3), dtype=np.uint8), 256).shape == (144, 256, 3)


def test_a_caption_adds_a_written_band_below_the_image():
    params = config.NIGHT_CLIP
    framed = clip.captioned(np.zeros((72, 128, 3), dtype=np.uint8), 'night 3')
    assert framed.shape == (72 + params.caption_height, 128, 3)
    assert framed[-params.caption_height:].max() > 0


def test_the_clip_holds_every_chosen_frame(frames, tmp_path):
    out = str(tmp_path / 'night.mp4')
    names = clip.frames_between(frames, 1.0, 5.0)
    assert clip.write_clip(frames, names, lambda frame, second: frame, out) == len(names)
    assert int(cv2.VideoCapture(out).get(cv2.CAP_PROP_FRAME_COUNT)) == len(names)


@pytest.mark.parametrize('codecs', [('avc1', 'mp4v'), ('????', 'mp4v')])
def test_the_clip_falls_back_to_the_next_codec(frames, tmp_path, codecs):
    out = str(tmp_path / 'night.mp4')
    params = dataclasses.replace(config.NIGHT_CLIP, codecs=codecs)
    names = clip.frames_between(frames, 1.0, 5.0)
    clip.write_clip(frames, names, lambda frame, second: frame, out, params)
    assert cv2.VideoCapture(out).read()[0]


def test_a_clip_no_codec_can_write_is_an_error(frames, tmp_path):
    params = dataclasses.replace(config.NIGHT_CLIP, codecs=())
    names = clip.frames_between(frames, 1.0, 5.0)
    with pytest.raises(RuntimeError):
        clip.write_clip(frames, names, lambda frame, second: frame, str(tmp_path / 'night.mp4'), params)


@pytest.mark.parametrize('second, expected', [(2.4, 2.0), (2.6, 3.0), (99.0, 5.0)])
def test_the_still_is_the_frame_nearest_the_second_asked(frames, second, expected):
    assert clip.nearest(clip.frames_between(frames, 0.0, 10.0), second) == frame_name(expected)


def test_the_still_is_saved_beside_the_clip(frames, tmp_path):
    names = clip.frames_between(frames, 0.0, 10.0)
    still = clip.write_still(frames, names, 3.0, lambda frame, second: frame, str(tmp_path / 'night.mp4'))
    assert still == str(tmp_path / 'night.jpg')
    assert cv2.imread(still).shape == (72, 128, 3)


def test_an_empty_window_is_refused(frames, tmp_path):
    with pytest.raises(ValueError):
        clip.write_clip(frames, [], lambda frame, second: frame, str(tmp_path / 'night.mp4'))
