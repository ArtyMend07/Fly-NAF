import argparse
import gc
import json
import os

import numpy as np

from flynaf import brains, config, provenance


def edges(weights) -> tuple:
    synapses = weights.to('cpu').to_sparse_coo().coalesce()
    targets, sources = synapses.indices().numpy()
    return targets, sources, synapses.values().numpy().astype(np.float64)


def _keys(targets: np.ndarray, sources: np.ndarray, size: int) -> np.ndarray:
    return targets.astype(np.int64) * size + sources.astype(np.int64)


def boundary_kept(reference: tuple, rewired: tuple, size: int, inputs: list, readouts: list) -> float:
    def on_the_boundary(targets, sources, values):
        chosen = np.isin(sources, inputs) | np.isin(targets, readouts)
        keys = _keys(targets[chosen], sources[chosen], size)
        order = np.argsort(keys)
        return keys[order], values[chosen][order]

    reference_keys, reference_values = on_the_boundary(*reference)
    rewired_keys, rewired_values = on_the_boundary(*rewired)
    common, in_reference, in_rewired = np.intersect1d(reference_keys, rewired_keys, return_indices=True)
    same = np.isclose(reference_values[in_reference], rewired_values[in_rewired])
    return float(np.count_nonzero(same)) / max(1, reference_keys.size)


def comparison(reference: tuple, rewired: tuple, size: int, scale: float, inputs: list, readouts: list) -> dict:
    reference_targets, reference_sources, reference_values = reference
    targets, sources, values = rewired
    unscaled = (targets, sources, values / scale)
    out_strength = np.bincount(sources, weights=unscaled[2], minlength=size)
    reference_out_strength = np.bincount(reference_sources, weights=reference_values, minlength=size)
    return {
        'synapses': int(targets.size),
        'merged into another synapse': int(reference_targets.size - targets.size),
        'neurons whose in-degree changed': int(np.count_nonzero(
            np.bincount(targets, minlength=size) != np.bincount(reference_targets, minlength=size))),
        'neurons whose out-degree changed': int(np.count_nonzero(
            np.bincount(sources, minlength=size) != np.bincount(reference_sources, minlength=size))),
        'largest change in what a neuron sends': float(np.max(np.abs(out_strength - reference_out_strength))),
        'self connections': int(np.count_nonzero(targets == sources)),
        'share of boundary connections kept': boundary_kept(reference, unscaled, size, inputs, readouts),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Check what each rewired brain keeps of the FlyWire wiring: the synapse count, every '
                    'neuron\'s in-degree and out-degree, the weight each neuron sends, and the connections '
                    'out of the input neurons and into the readouts.',
    )
    parser.add_argument('brains', nargs='+', help='brains by name, as flynaf.brains resolves them')
    parser.add_argument('--device', default='cpu', choices=('cpu', 'cuda'))
    parser.add_argument('--out', default=os.path.join(config.PROJECT_ROOT, 'logs', 'shuffle_check.json'))
    args = parser.parse_args()
    try:
        chosen = [brains.profile(name) for name in args.brains]
    except ValueError as exc:
        parser.error(str(exc))

    record = provenance.stamp(vars(args))
    engine = brains.build_engine(brains.profile(brains.FLYWIRE), args.device)
    size = engine.num_neurons
    inputs, readouts = brains.boundary(engine.neurons)
    reference = edges(engine.synapses)
    results = {brains.FLYWIRE: comparison(reference, reference, size, 1.0, inputs, readouts)}
    for brain in chosen:
        rewire = brains.rewiring_for(brain)
        rewired = edges(rewire(engine.synapses, engine.neurons) if rewire else engine.synapses)
        results[brain.name] = comparison(reference, rewired, size, brain.weight_scale, inputs, readouts)
        del rewired
        gc.collect()

    print(f'{"":<44}' + ''.join(f'{name:>20}' for name in results))
    for key in results[brains.FLYWIRE]:
        print(f'{key:<44}' + ''.join(f'{results[name][key]:>20.6g}' for name in results))
    with open(args.out, 'w', encoding='utf-8') as handle:
        json.dump({'provenance': record, 'input_neurons': len(inputs), 'readout_neurons': len(readouts),
                   'results': results}, handle, indent=1)
    print(f'\nsaved to {args.out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
