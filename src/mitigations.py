"""Mitigações experimentais para as limitações declaradas no estudo.

1. Benchmark de estresse variando m e pior caso k = n (sem redundância de classes).
2. Geração automática de mutantes via AST (reduz viés de seleção manual de defeitos).
3. Validação por execução real cronometrada das permutações vs. modelo aditivo.
4. Análise de sensibilidade a severidades heterogêneas (APFDc ponderado, Elbaum et al. 2001).
"""

import ast
import copy
import math
from pathlib import Path
import random
import statistics
import time
import types

from src import subject
from src.cases import passes
from src.prioritizers import prioritize

# Classificação de severidade de negócio para os 18 defeitos do MiniPedidos:
# 5 = cálculo financeiro/cobrança incorreto; 3 = fronteira comercial/estoque; 1 = validação de entrada.
BUSINESS_SEVERITIES = {
    "F01": 1.0, "F02": 5.0, "F03": 3.0, "F04": 5.0, "F05": 5.0, "F06": 3.0,
    "F07": 3.0, "F08": 5.0, "F09": 5.0, "F10": 5.0, "F11": 3.0, "F12": 3.0,
    "F13": 1.0, "F14": 1.0, "F15": 5.0, "F16": 5.0, "F17": 5.0, "F18": 1.0,
}


def evaluate_weighted_apfdc(order, records, kills, severities):
    """Calcula APFDc ponderado por severidade conforme Elbaum et al. (2001)."""
    detectable = set().union(*(kills[i] for i in order))
    total_cost = sum(records[i]["cost_ns"] for i in order)
    if not order or not detectable:
        raise ValueError("APFDc ponderado exige suíte e falhas detectáveis não vazias")
    if total_cost <= 0:
        raise ValueError("custo total deve ser positivo")

    midpoints = {}
    elapsed = 0.0
    seen = set()
    for tid in order:
        cost = records[tid]["cost_ns"]
        for fault in kills[tid] - seen:
            midpoints[fault] = elapsed + cost / 2.0
        elapsed += cost
        seen |= kills[tid]

    total_weight = sum(severities.get(f, 1.0) for f in detectable)
    if total_weight <= 0:
        raise ValueError("soma de severidades deve ser positiva")
    weighted_sum = sum(severities.get(f, 1.0) * midpoints[f] for f in detectable)
    return 1.0 - weighted_sum / (total_weight * total_cost)


def generate_ast_mutants(source_text, cases):
    """Gera automaticamente mutantes por substituição de operadores via AST.

    Retorna (kills_by_test, catalog_of_detectable_mutants, total_candidates_compiled).
    """
    tree = ast.parse(source_text)

    cmp_swaps = {
        ast.Lt: ast.LtE, ast.LtE: ast.Lt,
        ast.Gt: ast.GtE, ast.GtE: ast.Gt,
        ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
        ast.In: ast.NotIn, ast.NotIn: ast.In,
    }
    bin_swaps = {
        ast.Add: ast.Sub, ast.Sub: ast.Add,
        ast.Mult: ast.FloorDiv, ast.FloorDiv: ast.Mult,
    }
    bool_swaps = {
        ast.And: ast.Or, ast.Or: ast.And,
    }

    # Identifica todos os pontos de mutação elegíveis na AST original.
    sites = []
    for idx, node in enumerate(ast.walk(tree)):
        if isinstance(node, ast.Compare):
            for op_idx, op in enumerate(node.ops):
                if type(op) in cmp_swaps:
                    sites.append(("cmp", idx, op_idx, type(op).__name__, cmp_swaps[type(op)]))
        elif isinstance(node, ast.BinOp) and type(node.op) in bin_swaps:
            sites.append(("bin", idx, 0, type(node.op).__name__, bin_swaps[type(node.op)]))
        elif isinstance(node, ast.BoolOp) and type(node.op) in bool_swaps:
            sites.append(("bool", idx, 0, type(node.op).__name__, bool_swaps[type(node.op)]))

    kills = {c["id"]: set() for c in cases}
    catalog = []
    compiled_count = 0

    for kind, target_idx, op_idx, old_name, new_cls in sites:
        mutated_tree = copy.deepcopy(tree)
        for cur_idx, node in enumerate(ast.walk(mutated_tree)):
            if cur_idx == target_idx:
                if kind == "cmp":
                    node.ops[op_idx] = new_cls()
                elif kind == "bin":
                    node.op = new_cls()
                elif kind == "bool":
                    node.op = new_cls()
                lineno = getattr(node, "lineno", -1)
                break
        ast.fix_missing_locations(mutated_tree)
        try:
            code_obj = compile(mutated_tree, f"ast_mutants/M{compiled_count + 1:03d}.py", "exec")
        except Exception:
            continue
        compiled_count += 1
        mod = types.ModuleType(f"ast_mutant_{compiled_count}")
        try:
            exec(code_obj, mod.__dict__)
        except Exception:
            continue

        detected = []
        for case in cases:
            try:
                ok = passes(mod, case)
            except ZeroDivisionError:
                ok = False
            except Exception:
                ok = False
            if not ok:
                detected.append(case["id"])

        if detected:
            fid = f"A{len(catalog) + 1:02d}"
            for tid in detected:
                kills[tid].add(fid)
            catalog.append({
                "id": fid,
                "kind": kind,
                "line": lineno,
                "swap": f"{old_name}->{new_cls.__name__}",
                "detecting_tests": len(detected),
            })

    return kills, catalog, compiled_count


def stress_benchmark_mk(n=320, m_values=(40, 160, 640), repetitions=5, inner_repeats=3, seed=20261127):
    """Avalia o pior caso sem redundância de classes (k = n) variando m."""
    rows = []
    for m in m_values:
        # Cada teste cobre ~1/8 das linhas (cresce com m) garantindo k = n máscaras únicas.
        cov_size = max(5, min(m - 1, m // 8))
        for rep in range(repetitions):
            rng = random.Random(seed + m * 100 + rep)
            seen_profiles = set()
            records = {}
            for i in range(n):
                while True:
                    profile = frozenset(rng.sample(range(1, m + 1), cov_size))
                    if profile not in seen_profiles:
                        seen_profiles.add(profile)
                        break
                cost = float(rng.randint(50, 5000))
                records[f"S{i:04d}"] = {"coverage": set(profile), "cost_ns": cost}

            assert len(seen_profiles) == n, "esperado k == n classes distintas"

            for naive_s, fast_s in (("additional", "additional_fast"), ("cost_aware", "cost_aware_fast")):
                # Aquecimento + medição alternada por paridade de rep
                pair = [(naive_s, fast_s), (fast_s, naive_s)][rep % 2]
                measured = {}
                for strat in pair:
                    prioritize(records, strat)
                    times = []
                    for _ in range(inner_repeats):
                        t0 = time.perf_counter_ns()
                        order, counts = prioritize(records, strat)
                        times.append(time.perf_counter_ns() - t0)
                    measured[strat] = (order, counts, statistics.median(times))

                assert measured[naive_s][0] == measured[fast_s][0], f"Divergência k=n m={m} rep={rep}"
                naive_ns = measured[naive_s][2]
                fast_ns = measured[fast_s][2]
                naive_ev = measured[naive_s][1]["score_evaluations"]
                fast_ev = measured[fast_s][1]["score_evaluations"]
                rows.append({
                    "n": n,
                    "m": m,
                    "k": n,
                    "cov_size": cov_size,
                    "rep": rep,
                    "family": naive_s,
                    "naive_ms": naive_ns / 1e6,
                    "fast_ms": fast_ns / 1e6,
                    "speedup": naive_ns / fast_ns,
                    "naive_evals": naive_ev,
                    "fast_evals": fast_ev,
                    "eval_reduction": naive_ev / fast_ev,
                })
    return rows


def measure_real_order_apfdc(order, case_by_id, kills, runs=3):
    """Cronometra a execução REAL da permutação no programa-base e calcula o APFDc medido."""
    detectable = set().union(*(kills[tid] for tid in order))
    if not order or not detectable:
        raise ValueError("ordem ou falhas detectáveis vazias")

    # Aquecimento rápido da ordem
    for tid in order:
        passes(subject, case_by_id[tid])

    apfdc_samples = []
    suite_ms_samples = []
    for _ in range(runs):
        midpoints = {}
        seen = set()
        t_start = time.perf_counter_ns()
        prev = t_start
        for tid in order:
            passes(subject, case_by_id[tid])
            now = time.perf_counter_ns()
            new_faults = kills[tid] - seen
            if new_faults:
                mid = ((prev - t_start) + (now - t_start)) / 2.0
                for fault in new_faults:
                    midpoints[fault] = mid
                seen |= new_faults
            prev = now
        total_ns = prev - t_start
        apfdc_samples.append(1.0 - sum(midpoints.values()) / (len(detectable) * total_ns))
        suite_ms_samples.append(total_ns / 1e6)

    return statistics.median(apfdc_samples), statistics.median(suite_ms_samples)


def pearson_r(xs, ys):
    mx = statistics.mean(xs)
    my = statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return num / den if den > 0 else 0.0


def spearman_rho(xs, ys):
    def ranks(vals):
        order = sorted(range(len(vals)), key=lambda i: vals[i])
        out = [0.0] * len(vals)
        i = 0
        while i < len(vals):
            j = i
            while j + 1 < len(vals) and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg_rank = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                out[order[k]] = avg_rank
            i = j + 1
        return out
    return pearson_r(ranks(xs), ranks(ys))
