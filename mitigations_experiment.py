"""Executa as 4 mitigações de limitações e salva results/mitigations.json."""
import json
from pathlib import Path
import statistics
import time

from src import subject
from src.metrics import evaluate, paired_permutation_test
from src.mitigations import (
    BUSINESS_SEVERITIES,
    evaluate_weighted_apfdc,
    generate_ast_mutants,
    measure_real_order_apfdc,
    pearson_r,
    spearman_rho,
    stress_benchmark_mk,
)

ROOT = Path(__file__).resolve().parent
DISTINCT_STRATEGIES = ("original", "random", "fastest", "total", "additional", "cost_aware")


def main():
    t0 = time.perf_counter()
    cases = json.loads((ROOT / "data/cases.json").read_text(encoding="utf-8"))
    case_by_id = {c["id"]: c for c in cases}
    raw_records = json.loads((ROOT / "data/coverage_costs.json").read_text(encoding="utf-8"))
    records = {k: {"coverage": set(v["coverage"]), "cost_ns": v["cost_ns"]} for k, v in raw_records.items()}
    manual_kills = {k: set(v) for k, v in json.loads((ROOT / "data/fault_matrix.json").read_text(encoding="utf-8")).items()}
    orders_all = json.loads((ROOT / "results/orders.json").read_text(encoding="utf-8"))

    # Filtra as permutações de n = 320 para as 6 ordens distintas (ingênuo == acelerado).
    orders_320 = {s: {} for s in DISTINCT_STRATEGIES}
    for entry in orders_all:
        if entry["n"] == 320 and entry["strategy"] in orders_320:
            orders_320[entry["strategy"]][entry["rep"]] = entry["order"]

    # 1. Benchmark de estresse em m e pior caso k = n
    stress_rows = stress_benchmark_mk(n=320, m_values=(40, 160, 640), repetitions=5, inner_repeats=3)
    stress_summary = []
    for m in (40, 160, 640):
        for fam in ("additional", "cost_aware"):
            g = [r for r in stress_rows if r["m"] == m and r["family"] == fam]
            stress_summary.append({
                "n": 320,
                "m": m,
                "k": 320,
                "family": fam,
                "naive_ms_median": statistics.median(r["naive_ms"] for r in g),
                "fast_ms_median": statistics.median(r["fast_ms"] for r in g),
                "speedup_median": statistics.median(r["speedup"] for r in g),
                "naive_evals_median": statistics.median(r["naive_evals"] for r in g),
                "fast_evals_median": statistics.median(r["fast_evals"] for r in g),
                "eval_reduction_median": statistics.median(r["eval_reduction"] for r in g),
            })

    # 2. Mutação automática por AST (sem viés de seleção manual)
    source_text = Path(subject.__file__).read_text(encoding="utf-8")
    ast_kills, ast_catalog, ast_compiled = generate_ast_mutants(source_text, cases)
    ast_by_strategy = {}
    for s in DISTINCT_STRATEGIES:
        apfds, apfdcs, dets = [], [], []
        for rep in range(10):
            order = orders_320[s][rep]
            local = {tid: records[tid] for tid in order}
            m = evaluate(order, local, ast_kills)
            apfds.append(m["apfd"])
            apfdcs.append(m["apfdc"])
            dets.append(m["detectable_faults"])
        ast_by_strategy[s] = {
            "apfd_mean": statistics.mean(apfds),
            "apfd_sd": statistics.stdev(apfds),
            "apfdc_mean": statistics.mean(apfdcs),
            "apfdc_sd": statistics.stdev(apfdcs),
            "detectable_mean": statistics.mean(dets),
            "apfd_values": apfds,
            "apfdc_values": apfdcs,
        }
    ast_tests = {
        "cost_aware_vs_fastest_apfdc": paired_permutation_test(
            ast_by_strategy["cost_aware"]["apfdc_values"],
            ast_by_strategy["fastest"]["apfdc_values"],
        ),
        "cost_aware_vs_fastest_apfd": paired_permutation_test(
            ast_by_strategy["cost_aware"]["apfd_values"],
            ast_by_strategy["fastest"]["apfd_values"],
        ),
        "cost_aware_vs_original_apfdc": paired_permutation_test(
            ast_by_strategy["cost_aware"]["apfdc_values"],
            ast_by_strategy["original"]["apfdc_values"],
        ),
    }

    # 3. Validação por execução real cronometrada das permutações (60 execuções em n = 320)
    real_sim_pairs = []
    real_by_strategy = {}
    for s in DISTINCT_STRATEGIES:
        sims, reals, diffs, real_suites = [], [], [], []
        for rep in range(10):
            order = orders_320[s][rep]
            local = {tid: records[tid] for tid in order}
            sim_apfdc = evaluate(order, local, manual_kills)["apfdc"]
            real_apfdc, real_suite_ms = measure_real_order_apfdc(order, case_by_id, manual_kills, runs=3)
            sims.append(sim_apfdc)
            reals.append(real_apfdc)
            diffs.append(abs(real_apfdc - sim_apfdc))
            real_suites.append(real_suite_ms)
            real_sim_pairs.append({
                "strategy": s, "rep": rep,
                "sim_apfdc": sim_apfdc, "real_apfdc": real_apfdc,
                "abs_error": abs(real_apfdc - sim_apfdc),
                "real_suite_ms": real_suite_ms,
            })
        real_by_strategy[s] = {
            "sim_apfdc_mean": statistics.mean(sims),
            "real_apfdc_mean": statistics.mean(reals),
            "mae": statistics.mean(diffs),
            "max_abs_error": max(diffs),
            "real_suite_ms_median": statistics.median(real_suites),
        }

    all_sim = [p["sim_apfdc"] for p in real_sim_pairs]
    all_real = [p["real_apfdc"] for p in real_sim_pairs]
    real_validation_summary = {
        "n": 320,
        "total_orders_executed": len(real_sim_pairs),
        "mae_overall": statistics.mean(p["abs_error"] for p in real_sim_pairs),
        "max_abs_error_overall": max(p["abs_error"] for p in real_sim_pairs),
        "pearson_r": pearson_r(all_sim, all_real),
        "spearman_rho": spearman_rho(all_sim, all_real),
        "by_strategy": real_by_strategy,
    }

    # 4. Análise de sensibilidade a severidades heterogêneas (negócio + cenário adversário)
    # Cenário adversário: defeitos cujo menor detector é mais caro recebem peso 5 (demais peso 1).
    min_detector_cost = {}
    for tid, faults in manual_kills.items():
        c = records[tid]["cost_ns"]
        for f in faults:
            if f not in min_detector_cost or c < min_detector_cost[f]:
                min_detector_cost[f] = c
    median_min_cost = statistics.median(min_detector_cost.values())
    hard_fault_severities = {
        f: (5.0 if c > median_min_cost else 1.0) for f, c in min_detector_cost.items()
    }

    severity_summary = {"business": {}, "hard_faults_heavy": {}}
    for label, sev_map in (("business", BUSINESS_SEVERITIES), ("hard_faults_heavy", hard_fault_severities)):
        for s in DISTINCT_STRATEGIES:
            vals = []
            for rep in range(10):
                order = orders_320[s][rep]
                local = {tid: records[tid] for tid in order}
                vals.append(evaluate_weighted_apfdc(order, local, manual_kills, sev_map))
            severity_summary[label][s] = {
                "apfdc_w_mean": statistics.mean(vals),
                "apfdc_w_sd": statistics.stdev(vals),
                "values": vals,
            }
    severity_tests = {
        "business_cost_aware_vs_fastest": paired_permutation_test(
            severity_summary["business"]["cost_aware"]["values"],
            severity_summary["business"]["fastest"]["values"],
        ),
        "hard_cost_aware_vs_fastest": paired_permutation_test(
            severity_summary["hard_faults_heavy"]["cost_aware"]["values"],
            severity_summary["hard_faults_heavy"]["fastest"]["values"],
        ),
    }

    # Remove listas brutas para manter JSON limpo e legível
    for s in DISTINCT_STRATEGIES:
        ast_by_strategy[s].pop("apfd_values", None)
        ast_by_strategy[s].pop("apfdc_values", None)
        severity_summary["business"][s].pop("values", None)
        severity_summary["hard_faults_heavy"][s].pop("values", None)

    payload = {
        "date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_seconds": time.perf_counter() - t0,
        "stress_worst_case_k_eq_n": {
            "summary": stress_summary,
            "raw_rows_count": len(stress_rows),
        },
        "ast_auto_mutants": {
            "compiled_candidates": ast_compiled,
            "detectable_mutants": len(ast_catalog),
            "catalog": ast_catalog,
            "by_strategy_n320": ast_by_strategy,
            "paired_tests": ast_tests,
        },
        "real_execution_validation": real_validation_summary,
        "severity_sensitivity": {
            "business_weights": BUSINESS_SEVERITIES,
            "hard_fault_weights": hard_fault_severities,
            "by_scenario_n320": severity_summary,
            "paired_tests": severity_tests,
        },
    }

    out_path = ROOT / "results/mitigations.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== 1. STRESS WORST CASE (k = n = 320) ===")
    for r in stress_summary:
        print(
            f"m={r['m']:>3} {r['family']:<10} naive={r['naive_ms_median']:7.2f}ms "
            f"fast={r['fast_ms_median']:6.2f}ms speedup={r['speedup_median']:5.1f}x "
            f"evals={r['naive_evals_median']:.0f}->{r['fast_evals_median']:.0f} ({r['eval_reduction_median']:.1f}x)"
        )
    print(f"\n=== 2. AST AUTO MUTANTS (compiled={ast_compiled}, detectable={len(ast_catalog)}) ===")
    for s, v in ast_by_strategy.items():
        print(f"{s:<12} APFD={v['apfd_mean']:.4f}  APFDc={v['apfdc_mean']:.4f} (+/-{v['apfdc_sd']:.4f})")
    print("AST tests:", json.dumps(ast_tests, indent=2))
    print("\n=== 3. REAL EXECUTION VALIDATION (60 orders, n=320) ===")
    print(
        f"MAE={real_validation_summary['mae_overall']:.5f}  "
        f"MaxErr={real_validation_summary['max_abs_error_overall']:.5f}  "
        f"Pearson_r={real_validation_summary['pearson_r']:.5f}  "
        f"Spearman_rho={real_validation_summary['spearman_rho']:.5f}"
    )
    for s, v in real_by_strategy.items():
        print(f"{s:<12} sim={v['sim_apfdc_mean']:.4f}  real={v['real_apfdc_mean']:.4f}  MAE={v['mae']:.5f}")
    print("\n=== 4. SEVERITY SENSITIVITY (n=320) ===")
    for label in ("business", "hard_faults_heavy"):
        print(f"-- {label} --")
        for s, v in severity_summary[label].items():
            print(f"  {s:<12} APFDc_w={v['apfdc_w_mean']:.4f} (+/-{v['apfdc_w_sd']:.4f})")
    print("Severity tests:", json.dumps(severity_tests, indent=2))


if __name__ == "__main__":
    main()
