import math

import torch


def shuffled_targets(weights: torch.Tensor, seed: int) -> torch.Tensor:
    synapses = weights.to('cpu').to_sparse_coo().coalesce()
    targets, sources = synapses.indices()
    order = torch.randperm(targets.numel(), generator=torch.Generator().manual_seed(seed))
    rewired = torch.sparse_coo_tensor(
        torch.stack([targets[order], sources]), synapses.values(), synapses.shape,
    ).coalesce()
    return rewired.to_sparse_csr().to(weights.device)


def shuffled_interior_targets(weights: torch.Tensor, seed: int, kept_sources, kept_targets) -> torch.Tensor:
    synapses = weights.to('cpu').to_sparse_coo().coalesce()
    targets, sources = synapses.indices()
    boundary = (torch.isin(sources, torch.as_tensor(list(kept_sources), dtype=sources.dtype))
                | torch.isin(targets, torch.as_tensor(list(kept_targets), dtype=targets.dtype)))
    movable = torch.nonzero(~boundary).flatten()
    order = torch.randperm(movable.numel(), generator=torch.Generator().manual_seed(seed))
    moved = targets.clone()
    moved[movable] = targets[movable[order]]
    rewired = torch.sparse_coo_tensor(
        torch.stack([moved, sources]), synapses.values(), synapses.shape,
    ).coalesce()
    return rewired.to_sparse_csr().to(weights.device)


def scaled(weights: torch.Tensor, factor: float) -> torch.Tensor:
    if math.isclose(factor, 1.0):
        return weights
    return torch.sparse_csr_tensor(
        weights.crow_indices(), weights.col_indices(), weights.values() * factor, weights.shape,
    )


def without_outgoing(weights: torch.Tensor, silenced: list) -> torch.Tensor:
    synapses = weights.to('cpu').to_sparse_coo().coalesce()
    targets, sources = synapses.indices()
    kept = ~torch.isin(sources, torch.as_tensor(silenced, dtype=sources.dtype))
    cut = torch.sparse_coo_tensor(
        torch.stack([targets[kept], sources[kept]]), synapses.values()[kept], synapses.shape,
    ).coalesce()
    return cut.to_sparse_csr().to(weights.device)
