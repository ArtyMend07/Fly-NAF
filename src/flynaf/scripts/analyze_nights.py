import argparse
import json
import random
import statistics

RESAMPLES = 10_000
CONFIDENCE = 0.95
ANALYSIS_SEED = 0


def played_nights(results_path: str) -> list:
    with open(results_path, encoding='utf-8') as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    latest = {}
    for order, row in enumerate(rows):
        if row.get('status') == 'complete':
            latest[row.get('slot', order)] = row
    return list(latest.values())


def by_brain(nights: list) -> dict:
    grouped = {}
    for night in nights:
        grouped.setdefault(night['requested_brain'], []).append(night)
    return grouped


def summary(nights: list) -> dict:
    survived = [night['survived_sec'] for night in nights]
    return {
        'nights': len(nights),
        'won': sum(bool(night['won']) for night in nights),
        'win_rate': statistics.mean(bool(night['won']) for night in nights) if nights else None,
        'survived_mean_sec': statistics.mean(survived) if survived else None,
        'survived_sd_sec': statistics.stdev(survived) if len(survived) > 1 else None,
    }


def interval(values: list) -> tuple:
    ordered = sorted(values)
    tail = (1.0 - CONFIDENCE) / 2.0
    low = ordered[int(tail * (len(ordered) - 1))]
    high = ordered[int((1.0 - tail) * (len(ordered) - 1))]
    return low, high


def bootstrap_difference(first: list, second: list, rng: random.Random) -> dict:
    observed = statistics.mean(first) - statistics.mean(second)
    differences = [
        statistics.mean(rng.choices(first, k=len(first))) - statistics.mean(rng.choices(second, k=len(second)))
        for _ in range(RESAMPLES)
    ]
    low, high = interval(differences)
    return {'difference': observed, 'ci_low': low, 'ci_high': high}


def reading(difference: dict) -> str:
    if difference['ci_low'] > 0.0:
        return 'helps'
    if difference['ci_high'] < 0.0:
        return 'worse'
    return 'no difference'


def compare(flywire: list, others: list, rng: random.Random) -> dict:
    measures = {
        'survived_sec': lambda night: night['survived_sec'],
        'won': lambda night: 1.0 if night['won'] else 0.0,
    }
    compared = {}
    for name, value in measures.items():
        difference = bootstrap_difference([value(n) for n in flywire], [value(n) for n in others], rng)
        compared[name] = {**difference, 'reading': reading(difference)}
    return compared


def analyse(nights: list, null_brains: list, baseline: str) -> dict:
    grouped = by_brain(nights)
    flywire = grouped.get('FlyWire', [])
    nulls = [night for name in null_brains for night in grouped.get(name, [])]
    rule = grouped.get(baseline, [])
    if not flywire or not nulls or not rule:
        raise ValueError('the analysis needs nights of FlyWire, of the shuffles and of the baseline')
    rng = random.Random(ANALYSIS_SEED)
    return {
        'brains': {name: summary(rows) for name, rows in sorted(grouped.items())},
        'flywire_against_the_shuffles': compare(flywire, nulls, rng),
        'flywire_against_the_baseline': compare(flywire, rule, rng),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Read the nights played by flynaf.scripts.run_nights and compare the FlyWire brain with '
                    'the shuffled brains and with the rule, by bootstrap intervals fixed before the nights.',
    )
    parser.add_argument('results')
    parser.add_argument('--shuffles', nargs='+', required=True, metavar='NAME')
    parser.add_argument('--baseline', default='rule')
    parser.add_argument('--out', default=None)
    args = parser.parse_args()

    analysis = analyse(played_nights(args.results), args.shuffles, args.baseline)
    text = json.dumps(analysis, indent=1)
    print(text)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as handle:
            handle.write(text + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
