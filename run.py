import argparse
import logging
import os
from datetime import datetime

from flynaf import brains, config, launcher
from flynaf.env import desktop
from flynaf.recording import recorder
from flynaf.scripts import fetch_data

_log = logging.getLogger('run')

STORE_NOTE = """
Five Nights at Freddy's is a commercial game by Scott Cawthon and is not part of
this project. Buy it from Steam or itch.io. A copy outside Steam is opened
through GameLauncher.executable in config.py. Without the game, use --replay to
watch a recorded night instead.
"""


EXAMPLE_TRACE = os.path.join(config.PROJECT_ROOT, 'examples', 'night-3.jsonl')


def _latest_trace() -> str | None:
    own = recorder.latest_trace()
    if own:
        return own
    if os.path.isfile(EXAMPLE_TRACE):
        _log.info('no night of your own under logs/traces, replaying the night 3 that ships in examples/')
        return EXAMPLE_TRACE
    return None


def _report_platform():
    _log.info('platform backend: %s', desktop.name)
    if desktop.name == 'headless':
        _log.info('no display was found, so only the replay and verify paths will work')
    elif desktop.name == 'linux':
        _log.info('X11 backend in use, Wayland sessions are not supported')


def cmd_verify() -> int:
    from flynaf.scripts import verify_connectome
    verify_connectome.main()
    return 0


def _data_in_place() -> bool:
    if fetch_data.ready():
        return True
    fetch_data.print_status()
    if fetch_data.fetch():
        return True
    _log.error('the connectome data is incomplete, the fly cannot start without it')
    return False


def cmd_replay(trace: str | None) -> int:
    from flynaf.replay import playback
    if not _data_in_place():
        return 1
    path = trace or _latest_trace()
    if path is None:
        _log.error(
            'no recorded night was found under logs/traces. Run a night first, or point '
            '--replay at a trace file.'
        )
        return 1
    print(playback.report(playback.replay(path)))
    return 0


def _choose(session, mode: str | None):
    if mode:
        session.choose(mode)
        return None
    window = launcher.LauncherWindow(session)
    if not window.open():
        launcher.ask_in_terminal(session)
        return window
    session.chosen.wait()
    return window


def cmd_page(port: int) -> int:
    from flynaf.replay import page
    page.serve(port)
    return 0


def cmd_play(mode: str | None, record_frames: bool, brain_name: str = brains.FLYWIRE) -> int:
    from flynaf import main as main_module
    if not _data_in_place():
        return 1
    try:
        brains.profile(brain_name)
    except ValueError as exc:
        _log.error('%s', exc)
        return 1

    if desktop.name == 'headless':
        _log.error('playing needs a desktop session, there is no display here')
        return 1

    session = launcher.LauncherSession()
    window = _choose(session, mode)

    if session.mode == launcher.MANUAL:
        if window:
            window.close(linger_sec=1.5)
        main_module.main(record_frames=record_frames, brain_name=brain_name)
        return 0

    if not launcher.open_game(session):
        if window:
            window.close(linger_sec=4.0)
        print(STORE_NOTE)
        return 1
    if window:
        window.close(linger_sec=1.5)
    launcher.leave_fullscreen(session)
    main_module.main(begin_night=launcher.night_starter(session), record_frames=record_frames,
                     brain_name=brain_name)
    return 0


def _log_handlers() -> list:
    folder = os.path.join(config.PROJECT_ROOT, 'logs')
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    path = os.path.join(folder, f'run_{stamp}.log')
    return [logging.StreamHandler(), logging.FileHandler(path, encoding='utf-8')]


def main() -> int:
    logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
                        handlers=_log_handlers())
    parser = argparse.ArgumentParser(description='Run Fly-NAF, or one of the ways to inspect it.')
    parser.add_argument('--verify', action='store_true', help='check the connectome and exit')
    parser.add_argument('--replay', nargs='?', const='', metavar='TRACE',
                        help='replay a recorded night through the brain, no game needed')
    parser.add_argument('--page', nargs='?', const=0, type=int, metavar='PORT',
                        help='open the night 3 replay page in the browser, no data or game needed')
    parser.add_argument('--check-data', action='store_true', help='report which data files are present')
    parser.add_argument('--frames', action='store_true',
                        help='record the game window during the night for flynaf.scripts.audit_night')
    parser.add_argument('--brain', default=brains.FLYWIRE, metavar='NAME',
                        help='play with another brain: a shuffled or calibrated wiring, a lesion, or the '
                             'rule baseline with no connectome (see flynaf.brains)')
    start = parser.add_mutually_exclusive_group()
    start.add_argument('--new', dest='mode', action='store_const', const=launcher.NEW,
                       help='open the game and start a new game, skipping the launcher window')
    start.add_argument('--continue', dest='mode', action='store_const', const=launcher.CONTINUE,
                       help='open the game and continue the saved night, skipping the launcher window')
    start.add_argument('--manual', dest='mode', action='store_const', const=launcher.MANUAL,
                       help='skip the launcher and start the night yourself during the countdown')
    args = parser.parse_args()

    _report_platform()

    if args.check_data:
        fetch_data.print_status()
        return 0 if fetch_data.ready() else 1
    if args.verify:
        return cmd_verify()
    if args.replay is not None:
        return cmd_replay(args.replay or None)
    if args.page is not None:
        return cmd_page(args.page)
    return cmd_play(args.mode, args.frames, args.brain)


if __name__ == '__main__':
    raise SystemExit(main())
