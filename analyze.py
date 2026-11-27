"""Resumo, testes pareados, ponto de equilíbrio e gráficos a partir dos CSV existentes."""
import csv
import json
import statistics
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.metrics import breakeven_scale, paired_permutation_test

ROOT = Path(__file__).resolve().parent

NAMES = {
    "original": "Referência",
    "random": "Aleatória",
    "fastest": "Menor duração",
    "total": "Cobertura total",
    "additional": "Adicional (ing.)",
    "cost_aware": "Adic./custo (ing.)",
    "additional_fast": "Adicional (acel.)",
    "cost_aware_fast": "Adic./custo (acel.)",
}

COLORS = {
    "original": "#6b7280",
    "random": "#9333ea",
    "fastest": "#d97706",
    "total": "#0284c7",
    "additional": "#15803d",
    "cost_aware": "#b91c1c",
    "additional_fast": "#22c55e",
    "cost_aware_fast": "#ef4444",
}

LINESTYLES = {
    "original": "-",
    "random": "-",
    "fastest": "-",
    "total": "-",
    "additional": "-",
    "cost_aware": "-",
    "additional_fast": "--",
    "cost_aware_fast": "--",
}

MARKERS = {
    "original": "o",
    "random": "s",
    "fastest": "^",
    "total": "v",
    "additional": "D",
    "cost_aware": "P",
    "additional_fast": "o",
    "cost_aware_fast": "X",
}

METRICS = [
    "apfd",
    "apfdc",
    "auc_completion",
    "prioritization_ns",
    "peak_aux_bytes",
    "first_fault_ns",
    "first_fault_with_overhead_ns",
    "mean_fault_ns",
    "mean_fault_with_overhead_ns",
    "faults_25",
    "faults_50",
    "coverage_25",
    "score_evaluations",
    "membership_checks",
    "resets",
    "distinct_coverage_classes",
    "detectable_faults",
    "suite_ns",
]


def main():
    with (ROOT / "results/raw_results.csv").open(encoding="utf-8") as f:
        rows = [{k: (v if k == "strategy" else float(v)) for k, v in row.items()} for row in csv.DictReader(f)]

    sizes = sorted({int(r["n"]) for r in rows})
    present_strategies = [s for s in NAMES if any(r["strategy"] == s for r in rows)]
    summaries = []

    for n in sizes:
        for strategy in present_strategies:
            group = [r for r in rows if int(r["n"]) == n and r["strategy"] == strategy]
            out = {"n": n, "strategy": strategy, "count": len(group)}
            for metric in METRICS:
                if metric not in group[0]:
                    continue
                values = [r[metric] for r in group]
                out[metric + "_mean"] = statistics.mean(values)
                out[metric + "_median"] = statistics.median(values)
                out[metric + "_sd"] = statistics.stdev(values) if len(values) > 1 else 0.0
            summaries.append(out)

    with (ROOT / "results/summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)

    # Ajustes log-log de tempo de priorização vs. n
    fits = []
    for strategy in present_strategies:
        data = [r for r in summaries if r["strategy"] == strategy]
        x = np.log([r["n"] for r in data])
        y = np.log([r["prioritization_ns_median"] for r in data])
        slope, intercept = np.polyfit(x, y, 1)
        pred = slope * x + intercept
        denom = np.sum((y - y.mean()) ** 2)
        fits.append({
            "strategy": strategy,
            "loglog_exponent": float(slope),
            "r2_loglog": float(1 - np.sum((y - pred) ** 2) / denom) if denom else None,
        })
    (ROOT / "results/fits.json").write_text(json.dumps(fits, indent=2), encoding="utf-8")

    # Testes pareados exatos de permutação em n_max
    n_max = max(sizes)
    by_strat_max = {}
    for strategy in present_strategies:
        g = sorted(
            [r for r in rows if int(r["n"]) == n_max and r["strategy"] == strategy],
            key=lambda r: int(r["rep"]),
        )
        by_strat_max[strategy] = g

    comparisons_spec = [
        ("cost_aware", "fastest", "apfdc"),
        ("cost_aware", "fastest", "apfd"),
        ("cost_aware", "additional", "apfdc"),
        ("cost_aware", "original", "apfdc"),
        ("cost_aware", "original", "mean_fault_ns"),
        ("additional", "additional_fast", "prioritization_ns"),
        ("cost_aware", "cost_aware_fast", "prioritization_ns"),
        ("cost_aware_fast", "fastest", "first_fault_with_overhead_ns"),
        ("cost_aware_fast", "original", "mean_fault_with_overhead_ns"),
    ]
    paired_tests = []
    for a, b, metric in comparisons_spec:
        if a in by_strat_max and b in by_strat_max and metric in by_strat_max[a][0]:
            xs = [r[metric] for r in by_strat_max[a]]
            ys = [r[metric] for r in by_strat_max[b]]
            res = paired_permutation_test(xs, ys)
            paired_tests.append({"a": a, "b": b, "metric": metric, **res})

    # Análise de ponto de equilíbrio (break-even) contra a ordem de referência em n_max
    breakeven = []
    if "original" in by_strat_max:
        orig_rows = by_strat_max["original"]
        for strategy in ("fastest", "additional", "additional_fast", "cost_aware", "cost_aware_fast"):
            if strategy not in by_strat_max:
                continue
            s_rows = by_strat_max[strategy]
            alphas_mean, alphas_first = [], []
            test_ms_mean, suite_ms_mean = [], []
            for rs, ro in zip(s_rows, orig_rows):
                a_mean = breakeven_scale(
                    rs["prioritization_ns"], rs["mean_fault_ns"],
                    ro["prioritization_ns"], ro["mean_fault_ns"],
                )
                a_first = breakeven_scale(
                    rs["prioritization_ns"], rs["first_fault_ns"],
                    ro["prioritization_ns"], ro["first_fault_ns"],
                )
                if a_mean is not None:
                    alphas_mean.append(a_mean)
                    suite_ms_mean.append((a_mean * ro["suite_ns"]) / 1e6)
                    test_ms_mean.append((a_mean * (ro["suite_ns"] / n_max)) / 1e6)
                if a_first is not None:
                    alphas_first.append(a_first)
            breakeven.append({
                "strategy": strategy,
                "baseline": "original",
                "n": n_max,
                "valid_mean_fault_reps": len(alphas_mean),
                "median_scale_mean_fault": statistics.median(alphas_mean) if alphas_mean else None,
                "median_avg_test_ms_mean_fault": statistics.median(test_ms_mean) if test_ms_mean else None,
                "median_suite_ms_mean_fault": statistics.median(suite_ms_mean) if suite_ms_mean else None,
                "valid_first_fault_reps": len(alphas_first),
                "median_scale_first_fault": statistics.median(alphas_first) if alphas_first else None,
            })

    # Speedups dos acelerados em n_max
    speedups = {}
    for naive_s, fast_s in (("additional", "additional_fast"), ("cost_aware", "cost_aware_fast")):
        if naive_s in by_strat_max and fast_s in by_strat_max:
            ratios_t = [
                rn["prioritization_ns"] / rf["prioritization_ns"]
                for rn, rf in zip(by_strat_max[naive_s], by_strat_max[fast_s])
            ]
            ratios_e = [
                rn["score_evaluations"] / rf["score_evaluations"]
                for rn, rf in zip(by_strat_max[naive_s], by_strat_max[fast_s])
            ]
            ratios_m = [
                rn["membership_checks"] / rf["membership_checks"]
                for rn, rf in zip(by_strat_max[naive_s], by_strat_max[fast_s])
            ]
            speedups[fast_s] = {
                "time_speedup_median": statistics.median(ratios_t),
                "eval_reduction_median": statistics.median(ratios_e),
                "ops_reduction_median": statistics.median(ratios_m),
            }

    stats_payload = {
        "n_max": n_max,
        "paired_permutation_tests": paired_tests,
        "breakeven_vs_original": breakeven,
        "speedups": speedups,
    }
    (ROOT / "results/stats_and_breakeven.json").write_text(
        json.dumps(stats_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Gráficos
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })

    # 1. APFDc (os acelerados produzem ordem idêntica; exibimos as 6 ordens distintas e anotamos a equivalência)
    fig, ax = plt.subplots(figsize=(7.6, 4.1))
    apfdc_strategies = [s for s in ("original", "random", "fastest", "total", "additional", "cost_aware") if s in present_strategies]
    apfdc_labels = {
        "original": "Referência",
        "random": "Aleatória",
        "fastest": "Menor duração",
        "total": "Cobertura total",
        "additional": "Adicional (ing. = acel.)",
        "cost_aware": "Adic./custo (ing. = acel.)",
    }
    for strategy in apfdc_strategies:
        data = [r for r in summaries if r["strategy"] == strategy]
        ax.errorbar(
            sizes,
            [r["apfdc_mean"] for r in data],
            yerr=[r["apfdc_sd"] for r in data],
            marker=MARKERS[strategy],
            capsize=3,
            label=apfdc_labels[strategy],
            color=COLORS[strategy],
        )
    ax.set_xlabel("Número de testes n")
    ax.set_ylabel("APFDc (maior é melhor)")
    ax.grid(alpha=0.2)
    ax.legend(ncols=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.24), frameon=False)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/apfdc.png", dpi=180)
    fig.savefig(ROOT / "figures/apfdc.pdf")
    plt.close(fig)

    # 2. Tempo de priorização (todas as 8 estratégias)
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    for strategy in present_strategies:
        data = [r for r in summaries if r["strategy"] == strategy]
        ax.plot(
            sizes,
            [r["prioritization_ns_median"] / 1e6 for r in data],
            marker=MARKERS[strategy],
            linestyle=LINESTYLES[strategy],
            label=NAMES[strategy],
            color=COLORS[strategy],
        )
    ax.set_yscale("log")
    ax.set_xlabel("Número de testes n")
    ax.set_ylabel("Tempo de priorização (ms)")
    ax.grid(alpha=0.2)
    ax.legend(ncols=4, fontsize=7.6, loc="upper center", bbox_to_anchor=(0.5, 1.26), frameon=False)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/tempo_priorizacao.png", dpi=180)
    fig.savefig(ROOT / "figures/tempo_priorizacao.pdf")
    plt.close(fig)

    # 3. Operações dos gulosos (ingênuo vs. acelerado) + referência n² e n
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    greedy_strategies = [s for s in ("additional", "cost_aware", "additional_fast", "cost_aware_fast") if s in present_strategies]
    for strategy in greedy_strategies:
        data = [r for r in summaries if r["strategy"] == strategy]
        ax.plot(
            sizes,
            [r["score_evaluations_median"] for r in data],
            marker=MARKERS[strategy],
            linestyle=LINESTYLES[strategy],
            label=NAMES[strategy],
            color=COLORS[strategy],
        )
    start_naive = next(r["score_evaluations_median"] for r in summaries if r["n"] == sizes[0] and r["strategy"] == "additional")
    ax.plot(sizes, [start_naive * (n / sizes[0]) ** 2 for n in sizes], linestyle=":", color="#333333", label="Ref. quadrática (n²)")
    if "additional_fast" in present_strategies:
        start_fast = next(r["score_evaluations_median"] for r in summaries if r["n"] == sizes[0] and r["strategy"] == "additional_fast")
        ax.plot(sizes, [start_fast * (n / sizes[0]) for n in sizes], linestyle="-.", color="#64748b", label="Ref. linear (n)")
    ax.set_yscale("log")
    ax.set_xlabel("Número de testes n")
    ax.set_ylabel("Avaliações de pontuação (mediana)")
    ax.grid(alpha=0.2)
    ax.legend(ncols=3, fontsize=7.8, loc="upper center", bbox_to_anchor=(0.5, 1.26), frameon=False)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/operacoes.png", dpi=180)
    fig.savefig(ROOT / "figures/operacoes.pdf")
    plt.close(fig)

    # 4. Feedback total até 1ª falha (incluindo priorização)
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    for strategy in present_strategies:
        data = [r for r in summaries if r["strategy"] == strategy]
        ax.plot(
            sizes,
            [r["first_fault_with_overhead_ns_median"] / 1e6 for r in data],
            marker=MARKERS[strategy],
            linestyle=LINESTYLES[strategy],
            label=NAMES[strategy],
            color=COLORS[strategy],
        )
    ax.set_yscale("log")
    ax.set_xlabel("Número de testes n")
    ax.set_ylabel("Primeira falha + priorização (ms)")
    ax.grid(alpha=0.2)
    ax.legend(ncols=4, fontsize=7.6, loc="upper center", bbox_to_anchor=(0.5, 1.26), frameon=False)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/feedback_total.png", dpi=180)
    fig.savefig(ROOT / "figures/feedback_total.pdf")
    plt.close(fig)

    # 5. Gráfico de Ponto de Equilíbrio (Break-even) em n = n_max
    if "original" in by_strat_max:
        base_avg_test_ms = statistics.median(r["suite_ns"] / n_max for r in by_strat_max["original"]) / 1e6
        scales = np.logspace(0, 4.5, 120)
        avg_test_ms_axis = scales * base_avg_test_ms
        fig, ax = plt.subplots(figsize=(7.6, 4.1))
        for strategy in ("original", "fastest", "cost_aware", "cost_aware_fast", "additional_fast"):
            if strategy not in by_strat_max:
                continue
            p_ms = statistics.median(r["prioritization_ns"] for r in by_strat_max[strategy]) / 1e6
            mf_ms = statistics.median(r["mean_fault_ns"] for r in by_strat_max[strategy]) / 1e6
            curve = p_ms + scales * mf_ms
            ax.plot(
                avg_test_ms_axis,
                curve,
                linestyle=LINESTYLES[strategy],
                linewidth=2.0 if "fast" in strategy or strategy == "original" else 1.5,
                label=NAMES[strategy],
                color=COLORS[strategy],
            )
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Duração média simulada por teste (ms, escala proporcional)")
        ax.set_ylabel("Priorização + tempo médio de detecção (ms)")
        ax.grid(alpha=0.2)
        ax.legend(ncols=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.24), frameon=False)
        fig.tight_layout()
        fig.savefig(ROOT / "figures/breakeven.png", dpi=180)
        fig.savefig(ROOT / "figures/breakeven.pdf")
        plt.close(fig)

    # 6. Barras de falhas até 25% do orçamento (n = n_max)
    selected = [r for r in summaries if r["n"] == n_max]
    fig, ax = plt.subplots(figsize=(7.8, 4.2))
    x = np.arange(len(selected))
    ax.bar(x, [r["faults_25_mean"] for r in selected], color=[COLORS[r["strategy"]] for r in selected])
    ax.set_xticks(x, [NAMES[r["strategy"]] for r in selected], rotation=20, ha="right")
    ax.set_ylabel("Fração das falhas detectáveis revelada")
    ax.set_ylim(0, 1.08)
    ax.set_title(f"Falhas até 25% do tempo da suíte (n = {n_max})", fontsize=11)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/falhas_orcamento.png", dpi=180)
    plt.close(fig)

    report = {
        "n_max": n_max,
        "summary_max": selected,
        "fits": fits,
        "stats_and_breakeven": stats_payload,
    }
    (ROOT / "results/report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"=== RESUMO n = {n_max} ===")
    for r in selected:
        print(
            f"{r['strategy']:<16} APFDc={r['apfdc_mean']:.4f}  APFD={r['apfd_mean']:.4f}  "
            f"P_med={r['prioritization_ns_median']/1e6:8.4f}ms  "
            f"evals={r['score_evaluations_median']:7.1f}  "
            f"first+P={r['first_fault_with_overhead_ns_median']/1e6:8.4f}ms"
        )
    print("\n=== SPEEDUPS (n_max) ===")
    print(json.dumps(speedups, indent=2))
    print("\n=== BREAK-EVEN vs ORIGINAL (n_max) ===")
    print(json.dumps(breakeven, indent=2))


if __name__ == "__main__":
    main()
