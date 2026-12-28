import argparse
import gzip
import json
import os
import shutil

from flynaf import config, provenance
from flynaf.recording import nights, recorder

AUDITS_FOLDER = os.path.join(config.PROJECT_ROOT, 'logs', 'audits')
FIXED_GZIP_TIME = 0


def audit_for(trace: str, audits_folder: str) -> str | None:
    path = os.path.join(audits_folder, f'audit_{nights.stamp_of(trace)}.json')
    return path if os.path.isfile(path) else None


def compressed_copy(trace: str, folder: str) -> str:
    name = os.path.basename(trace) + '.gz'
    with (
        open(trace, 'rb') as source,
        open(os.path.join(folder, name), 'wb') as raw,
        gzip.GzipFile(filename=os.path.basename(trace), mode='wb', fileobj=raw, mtime=FIXED_GZIP_TIME) as packed,
    ):
        shutil.copyfileobj(source, packed)
    return name


def collected(trace: str, audits_folder: str, folder: str) -> nights.RecordedNight:
    _header, frames, events = recorder.load_trace(trace)
    audit_path = audit_for(trace, audits_folder)
    audit = None
    if audit_path is not None:
        with open(audit_path, encoding='utf-8') as handle:
            audit = json.load(handle)
        shutil.copyfile(audit_path, os.path.join(folder, os.path.basename(audit_path)))
    ends_at, end_from = nights.end_of(events, audit)
    return nights.RecordedNight(
        trace=compressed_copy(trace, folder),
        night=audit['night'] if audit else None,
        frames=len(frames),
        ends_at_sec=ends_at,
        end_from=end_from,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Copy recorded nights into the repository, compressed, with their audits, and list where '
                    'each one ended: at its night over event, or where the frames show the power meter leaving '
                    'the screen. A night with neither is listed without an end and is not replayed.',
    )
    parser.add_argument('traces', nargs='+', help='traces written by run.py, logs/traces/trace_*.jsonl')
    parser.add_argument('--audits', default=AUDITS_FOLDER)
    parser.add_argument('--out', default=nights.NIGHTS_FOLDER)
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    collected_nights = [collected(trace, args.audits, args.out) for trace in sorted(args.traces)]
    record = provenance.stamp(vars(args), {f'trace {index}': trace for index, trace in enumerate(sorted(args.traces))})
    path = nights.write_catalogue(collected_nights, record, args.out)
    for night in collected_nights:
        end = 'end unknown' if night.ends_at_sec is None else f'ends at {night.ends_at_sec:.1f}s ({night.end_from})'
        print(f'{night.trace}: night {night.night or "?"}, {night.frames} frames, {end}')
    print(f'\nlisted in {path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
