import asyncio
import logging
import os

import torch

from flynaf import brains, config, tuning
from flynaf.env.brain_view import SpikeFeed
from flynaf.env.cascade import CascadeTracer
from flynaf.env.frame_recorder import FrameRecorder, frames_folder
from flynaf.env.input_controller import FNAFController, start_worker
from flynaf.env.night_end import NightEndWatch
from flynaf.env.overlay import anchor_to_game, bring_game_forward
from flynaf.env.tablet_feed import TabletFeed
from flynaf.env.vision import FNAFVision
from flynaf.night.hallway import build_eye
from flynaf.night.memory import Memories, OrientationMemory
from flynaf.night.panel import brain_view_task
from flynaf.night.state import SaccadeRequest, SensoryState
from flynaf.night.tablet.senses import TabletSenses
from flynaf.night.tablet.watch import TabletWatch, build_gaze
from flynaf.night.tasks import engine_task, night_end_task, saccade_task, vision_task
from flynaf.recording.recorder import SessionRecorder
from flynaf.recording.telemetry import ConnectomeTelemetry

_log = logging.getLogger(__name__)


async def _run(telemetry: ConnectomeTelemetry, trace: SessionRecorder, brain: brains.BrainProfile,
               begin_night=None):
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    _log.info('brain core online, device=%s, brain=%s', device, brain.name)

    start_worker(bring_game_forward)
    engine = brains.build_engine(brain, device, paced=True)
    vision = FNAFVision()
    controller = FNAFController()
    state = SensoryState()
    shutdown = asyncio.Event()
    calibration_done = asyncio.Event()
    view_ready = asyncio.Event()
    shows_the_brain = brain.is_connectome and config.BRAIN_VIEW.enabled
    tracer = CascadeTracer.from_csr(engine.synapses) if shows_the_brain else None
    feed = SpikeFeed(engine.num_neurons, tracer)
    saccade = SaccadeRequest()
    tablet_feed = TabletFeed()
    memories = Memories(orientation=OrientationMemory(brains.memory_dynamics(brain)))
    tablet = TabletWatch(build_gaze(), tablet_feed, controller, telemetry, state, memories)
    night_end = NightEndWatch()
    night_end.start()

    async with asyncio.TaskGroup() as tg:
        tg.create_task(vision_task(
            vision, controller, state, shutdown, TabletSenses(tablet_feed), build_eye(),
        ))
        tg.create_task(saccade_task(
            engine, vision, controller, state, shutdown, telemetry, calibration_done,
            saccade, view_ready, begin_night, tablet_feed,
        ))
        tg.create_task(engine_task(
            engine, vision, controller, state, shutdown, telemetry, calibration_done,
            feed, saccade, trace, tablet, memories,
            brains.search_drive(brain, engine.sensory_span), brains.explore_drive(brain, state),
        ))
        tg.create_task(night_end_task(night_end, controller, state, shutdown, telemetry, trace))
        tg.create_task(brain_view_task(
            feed, shutdown, view_ready, vision.latest_patches, shows_the_brain,
        ))


def main(begin_night=None, record_frames: bool = False, brain_name: str = brains.FLYWIRE):
    tuning.load()
    brain = brains.profile(brain_name)
    trace = SessionRecorder(enabled=os.environ.get('FLYNAF_RECORD', '1') != '0', brain=brains.describe(brain))
    if anchor_to_game():
        _log.info('screen targets follow the game window, no calibration needed')
    else:
        _log.warning(
            'the game window was not found, so the screen targets in config.py are used as '
            'measured, which assumes a 1280x720 window at the top left of the display'
        )
    telemetry = ConnectomeTelemetry()
    telemetry.brain = brain.name
    if record_frames:
        FrameRecorder(frames_folder(trace.path), telemetry.start_time).start()
    try:
        asyncio.run(_run(telemetry, trace, brain, begin_night))
    except KeyboardInterrupt:
        _log.info('shutdown')
    finally:
        trace.close()
        path = telemetry.dump_report()
        _log.info('Telemetry report saved to %s', path)
