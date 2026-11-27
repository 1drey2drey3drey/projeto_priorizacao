"""Métricas sobre falhas detectáveis pela instância; severidade uniforme."""

import itertools
import statistics


def evaluate(order, records, kills, overhead_ns=0):
    detectable = set().union(*(kills[i] for i in order))
    total = sum(records[i]["cost_ns"] for i in order)
    if not order or not detectable:
        raise ValueError("APFD exige suíte e conjunto detectável não vazios")
    if total <= 0:
        raise ValueError("APFDc exige custo total positivo")

    positions, completion, midpoints = {}, {}, {}
    elapsed = 0
    coverage = set()
    allcov = set().union(*(records[i]["coverage"] for i in order))
    checkpoints = {f"faults_{int(b * 100)}": 0 for b in (0.1, 0.25, 0.5, 0.75)}
    seen = set()

    for pos, i in enumerate(order, 1):
        cost = records[i]["cost_ns"]
        for fault in kills[i] - seen:
            positions[fault] = pos
            completion[fault] = elapsed + cost
            midpoints[fault] = elapsed + cost / 2
        elapsed += cost
        seen |= kills[i]
        for b in (0.1, 0.25, 0.5, 0.75):
            if elapsed <= total * b:
                checkpoints[f"faults_{int(b * 100)}"] = len(seen) / len(detectable)
        if elapsed <= total * 0.25:
            coverage |= records[i]["coverage"]

    n, m = len(order), len(detectable)
    first_fault = min(completion.values())
    mean_fault = sum(completion.values()) / m
    return {
        "detectable_faults": m,
        "suite_ns": total,
        "apfd": 1 - sum(positions.values()) / (n * m) + 1 / (2 * n),
        "apfdc": 1 - sum(midpoints.values()) / (m * total),
        "auc_completion": 1 - sum(completion.values()) / (m * total),
        "first_fault_ns": first_fault,
        "first_fault_with_overhead_ns": overhead_ns + first_fault,
        "mean_fault_ns": mean_fault,
        "mean_fault_with_overhead_ns": overhead_ns + mean_fault,
        "coverage_25": len(coverage) / len(allcov) if allcov else 0,
        **checkpoints,
    }


def paired_permutation_test(xs, ys):
    """Teste exato de permutação pareada (sinal-permutação, bicaudal).

    Indicado para amostras pareadas pequenas (ex.: r = 10 -> 2^10 = 1024 combinações).
    Não requer normalidade nem bibliotecas estatísticas externas.
    """
    if len(xs) != len(ys) or not xs:
        raise ValueError("amostras pareadas devem ter mesmo tamanho não vazio")
    diffs = [x - y for x, y in zip(xs, ys)]
    r = len(diffs)
    if r > 18:
        raise ValueError("enumeração exata limitada a r <= 18")
    obs = sum(diffs) / r
    abs_obs = abs(obs)
    extreme = 0
    total = 1 << r
    for signs in itertools.product((-1, 1), repeat=r):
        val = sum(s * d for s, d in zip(signs, diffs)) / r
        if abs(val) >= abs_obs - 1e-12:
            extreme += 1
    return {
        "n_pairs": r,
        "mean_diff": obs,
        "median_diff": statistics.median(diffs),
        "p_value_exact": extreme / total,
        "wins_a": sum(d > 0 for d in diffs),
        "wins_b": sum(d < 0 for d in diffs),
        "ties": sum(d == 0 for d in diffs),
    }


def breakeven_scale(overhead_a, fault_time_a, overhead_b, fault_time_b):
    """Fator de escala mínimo alpha >= 0 para que A supere B:

        overhead_a + alpha * fault_time_a <= overhead_b + alpha * fault_time_b

    Retorna None se fault_time_a >= fault_time_b (A não reduz o tempo de detecção).
    """
    if fault_time_a >= fault_time_b:
        return None
    if overhead_a <= overhead_b:
        return 0.0
    return (overhead_a - overhead_b) / (fault_time_b - fault_time_a)
