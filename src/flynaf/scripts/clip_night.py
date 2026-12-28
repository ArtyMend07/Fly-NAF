import argparse
import os

import numpy as np

from flynaf import config
from flynaf.audit import clip, trace_panel
from flynaf.env.frame_recorder import frames_folder


def composer(rows: list, caption: str, speed: float, params):
    def compose(frame: np.ndarray, second: float) -> np.ndarray:
        game = clip.scaled(frame, params.width)
        brain = trace_panel.panel(rows, second, game.shape[0], params)
        return clip.captioned(np.hstack([game, brain]), f'{caption}   t = {second:.0f} s   x{speed:.0f}', params)
    return compose


def main() -> int:
    params = config.NIGHT_CLIP
    parser = argparse.ArgumentParser(
        description='Cut a short MP4 from the frames a night saved with --frames, the game beside what its trace '
                    f'recorded of the brain, sped up so it lasts at most {params.longest_clip_sec} seconds.',
    )
    parser.add_argument('trace', help='the trace of the night, which names its frames folder')
    parser.add_argument('--start', type=float, required=True, help='first second of the night to show')
    parser.add_argument('--end', type=float, required=True, help='last second of the night to show')
    parser.add_argument('--caption', required=True, help='text shown under every frame')
    parser.add_argument('--out', required=True, help='where to write the MP4')
    parser.add_argument('--still', type=float, help='also save the frame nearest this second as a JPEG beside it')
    args = parser.parse_args()

    folder = frames_folder(args.trace)
    if not os.path.isdir(folder):
        print(f'no frames at {folder}, the night has to be played with --frames')
        return 1
    most = int(params.longest_clip_sec * params.playback_fps)
    names = clip.evenly_kept(clip.frames_between(folder, args.start, args.end), most)
    if not names:
        print(f'no frame in {folder} falls between {args.start} and {args.end} s')
        return 1
    speed = (args.end - args.start) / (len(names) / params.playback_fps)
    rows = trace_panel.recorded_frames(args.trace)
    compose = composer(rows, args.caption, speed, params)
    written = clip.write_clip(folder, names, compose, args.out, params)
    print(f'{written} frames, {written / params.playback_fps:.1f} s, written to {args.out}')
    if args.still is not None:
        print(f'still written to {clip.write_still(folder, names, args.still, compose, args.out)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
