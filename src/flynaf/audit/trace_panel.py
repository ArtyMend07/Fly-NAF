import json

import cv2
import numpy as np

from flynaf import config

FONT = cv2.FONT_HERSHEY_SIMPLEX
TEXT_COLOUR = (230, 230, 230)


def recorded_frames(trace_path: str) -> list:
    with open(trace_path, encoding='utf-8') as trace:
        rows = (json.loads(line) for line in trace if line.strip())
        return [row for row in rows if row.get('kind') == 'frame']


def within(rows: list, start_sec: float, end_sec: float) -> list:
    return [row for row in rows if start_sec <= row['t'] <= end_sec]


def lane_value(row: dict, lane) -> float:
    if lane.style == 'level':
        return float(np.clip(row.get(lane.keys[0]) or 0.0, 0.0, 1.0))
    return float(any(row.get(key) for key in lane.keys))


def _x(second: float, now: float, left: int, width: int, window: float) -> int:
    return left + round((second - (now - window)) / window * width)


def _draw_lane(canvas, rows, lane, now, box, params):
    left, top, width, height = box
    cv2.putText(canvas, lane.label, (left, top - params.panel_margin // 2), FONT, params.panel_label_scale,
                TEXT_COLOUR, 1, cv2.LINE_AA)
    cv2.rectangle(canvas, (left, top), (left + width, top + height), params.panel_axis_colour, 1)
    points = []
    for row in rows:
        x = _x(row['t'], now, left, width, params.panel_window_sec)
        value = lane_value(row, lane)
        if lane.style == 'level':
            points.append((x, top + height - round(value * height)))
        elif value:
            thickness = params.spike_thickness + int(lane.style == 'band')
            cv2.line(canvas, (x, top + 1), (x, top + height - 1), lane.colour, thickness)
    if len(points) > 1:
        cv2.polylines(canvas, [np.array(points, dtype=np.int32)], False, lane.colour, params.spike_thickness,
                      cv2.LINE_AA)


def panel(rows: list, now: float, height: int, params=None) -> np.ndarray:
    params = params or config.NIGHT_CLIP
    canvas = np.full((height, params.panel_width, 3), params.panel_background, dtype=np.uint8)
    margin = params.panel_margin
    cv2.putText(canvas, params.panel_title, (margin, params.panel_title_height - margin), FONT,
                params.panel_title_scale, TEXT_COLOUR, 1, cv2.LINE_AA)
    shown = within(rows, now - params.panel_window_sec, now)
    plot_top = params.panel_title_height
    slot = (height - plot_top - params.panel_footer_height) // len(params.lanes)
    lane_height = slot - params.panel_label_height
    width = params.panel_width - 2 * margin
    for index, lane in enumerate(params.lanes):
        top = plot_top + index * slot + params.panel_label_height
        _draw_lane(canvas, shown, lane, now, (margin, top, width, lane_height), params)
    footer = f'last {params.panel_window_sec:.0f} s, now at the right edge'
    cv2.putText(canvas, footer, (margin, height - margin), FONT, params.panel_label_scale, TEXT_COLOUR, 1,
                cv2.LINE_AA)
    return canvas
