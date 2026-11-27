import itertools
from pathlib import Path
import random
import types
import unittest

from src import subject
from src.cases import generate, passes
from src.metrics import breakeven_scale, evaluate, paired_permutation_test
from src.mitigations import (
    BUSINESS_SEVERITIES,
    evaluate_weighted_apfdc,
    generate_ast_mutants,
    measure_real_order_apfdc,
    pearson_r,
    spearman_rho,
    stress_benchmark_mk,
)
from src.mutations import MUTATIONS
from src.prioritizers import STRATEGIES, prioritize


class MethodTests(unittest.TestCase):
    def test_known_metrics(self):
        records = {
            "a": {"cost_ns": 2, "coverage": {1}},
            "b": {"cost_ns": 3, "coverage": {2}},
            "c": {"cost_ns": 5, "coverage": {3}},
        }
        m = evaluate(list(records), records, {"a": {"F1"}, "b": set(), "c": {"F2"}}, 7)
        self.assertAlmostEqual(m["apfd"], 0.5)
        self.assertAlmostEqual(m["apfdc"], 0.575)
        self.assertAlmostEqual(m["auc_completion"], 0.4)
        self.assertEqual(m["first_fault_ns"], 2)
        self.assertEqual(m["first_fault_with_overhead_ns"], 9)
        self.assertAlmostEqual(m["mean_fault_ns"], 6.0)
        self.assertAlmostEqual(m["mean_fault_with_overhead_ns"], 13.0)

    def test_permutations_and_coverage_stagnation(self):
        records = {
            "a": {"cost_ns": 3, "coverage": {1}},
            "b": {"cost_ns": 1, "coverage": {1}},
            "c": {"cost_ns": 2, "coverage": {2}},
            "d": {"cost_ns": 1, "coverage": set()},
        }
        for strategy in STRATEGIES:
            out, _ = prioritize(records, strategy)
            self.assertEqual(sorted(out), sorted(records))
        self.assertEqual(prioritize(records, "cost_aware")[0][0], "b")
        self.assertEqual(prioritize(records, "cost_aware_fast")[0][0], "b")

    def test_zero_gain_terminates(self):
        data = {str(i): {"cost_ns": 1, "coverage": set()} for i in range(10)}
        for s in STRATEGIES:
            out, counts = prioritize(data, s)
            self.assertEqual(len(out), 10)
            self.assertEqual(counts["resets"], 0)

    def test_metric_permutations_match_integral(self):
        data = {str(i): {"cost_ns": i + 1, "coverage": {i}} for i in range(4)}
        kills = {"0": {"x"}, "1": {"y"}, "2": {"x", "z"}, "3": set()}
        for order in itertools.permutations(data):
            seen = set()
            elapsed = 0
            area = 0
            for i in order:
                area += len(seen) * data[i]["cost_ns"]
                elapsed += data[i]["cost_ns"]
                seen |= kills[i]
            self.assertAlmostEqual(evaluate(order, data, kills)["auc_completion"], area / (3 * elapsed))

    def test_specification_anchors(self):
        self.assertEqual(subject.discount(10000, False, "PROMO10"), 9000)
        self.assertEqual(subject.discount(10000, True, "PROMO10"), 9500)
        self.assertEqual(subject.freight(20000, "local", 3, False), 0)
        self.assertEqual(subject.freight(20000, "local", 3, True), 2500)
        self.assertEqual(subject.checkout([[1000, 2, 10, 200]]), (2800, 2000, 0, 800, 8))

    def test_all_generated_cases(self):
        cases = generate()
        self.assertEqual(len(cases), 567)
        for case in cases:
            self.assertTrue(passes(subject, case), case["id"])

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            prioritize({"a": {"cost_ns": 1, "coverage": {1}}}, "inexistente")
        with self.assertRaises(ValueError):
            evaluate([], {}, {})
        with self.assertRaises(ValueError):
            evaluate(["a"], {"a": {"cost_ns": 1, "coverage": {1}}}, {"a": set()})

    def test_exact_equivalence_multiple_resets_and_zero_coverage(self):
        edge_cases = [
            # Um único teste com cobertura vazia
            {"T1": {"cost_ns": 10, "coverage": set()}},
            # Um único teste com cobertura não vazia
            {"T1": {"cost_ns": 10, "coverage": {1, 2}}},
            # Sobram linhas não cobertas por testes restantes + testes vazios no fim
            {
                "T1": {"cost_ns": 5, "coverage": {1, 2, 3}},
                "T2": {"cost_ns": 2, "coverage": {1}},
                "T3": {"cost_ns": 2, "coverage": {1}},
                "T4": {"cost_ns": 1, "coverage": set()},
                "T5": {"cost_ns": 9, "coverage": set()},
            },
            # Empates exatos de cobertura e de custo
            {
                "T03": {"cost_ns": 4, "coverage": {1, 2}},
                "T01": {"cost_ns": 4, "coverage": {1, 2}},
                "T02": {"cost_ns": 4, "coverage": {2, 3}},
                "T04": {"cost_ns": 2, "coverage": {3}},
                "T05": {"cost_ns": 2, "coverage": {1}},
            },
        ]
        for idx, records in enumerate(edge_cases):
            for naive, fast in (("additional", "additional_fast"), ("cost_aware", "cost_aware_fast")):
                o_naive, c_naive = prioritize(records, naive)
                o_fast, c_fast = prioritize(records, fast)
                self.assertEqual(o_naive, o_fast, f"Ordem divergiu no caso {idx} ({naive})")
                self.assertEqual(c_naive["resets"], c_fast["resets"], f"Resets divergiram no caso {idx} ({naive})")

    def test_exact_equivalence_naive_vs_fast_random_instances(self):
        rng = random.Random(20261123)
        for trial in range(60):
            n = rng.randint(1, 50)
            m = rng.choice([0, 3, 8, 25, 70])
            # Inclui tanto alta redundância de classes quanto perfis únicos.
            pool_size = rng.choice([3, 8, n])
            profiles = []
            for _ in range(pool_size):
                if m == 0 or rng.random() < 0.12:
                    profiles.append(set())
                else:
                    k = rng.randint(1, max(1, min(m, 12)))
                    profiles.append(set(rng.sample(range(1, m + 1), k)))

            records = {}
            for i in range(n):
                cov = set(rng.choice(profiles))
                cost = float(rng.choice([1, 2, 3, 5, 10, 25, 100, 1000]))
                records[f"T{i:03d}"] = {"coverage": cov, "cost_ns": cost}

            for naive, fast in (("additional", "additional_fast"), ("cost_aware", "cost_aware_fast")):
                o_naive, c_naive = prioritize(records, naive)
                o_fast, c_fast = prioritize(records, fast)
                self.assertEqual(o_naive, o_fast, f"Ordem divergiu no trial {trial} ({naive})")
                self.assertEqual(c_naive["resets"], c_fast["resets"], f"Resets divergiram no trial {trial} ({naive})")

    def test_fast_reduces_score_evaluations_on_redundant_suite(self):
        records = {}
        profiles = [{1, 2, 3}, {3, 4, 5}, {5, 6}, {1, 6, 7}, {7, 8}]
        for i in range(100):
            records[f"T{i:03d}"] = {
                "coverage": set(profiles[i % len(profiles)]),
                "cost_ns": float(100 + (i % 7) * 50),
            }
        for naive, fast in (("additional", "additional_fast"), ("cost_aware", "cost_aware_fast")):
            o_n, c_n = prioritize(records, naive)
            o_f, c_f = prioritize(records, fast)
            self.assertEqual(o_n, o_f)
            self.assertLess(c_f["score_evaluations"], c_n["score_evaluations"] / 5)

    def test_determinism_and_trace_invariance(self):
        records = {
            "A": {"coverage": {1, 2, 3}, "cost_ns": 6},
            "B": {"coverage": {1, 2}, "cost_ns": 1},
            "C": {"coverage": {3, 4}, "cost_ns": 2},
            "D": {"coverage": {4}, "cost_ns": 1},
            "E": {"coverage": set(), "cost_ns": 1},
        }
        for strategy in STRATEGIES:
            o1, _ = prioritize(records, strategy, seed=123)
            o2, _ = prioritize(records, strategy, seed=123)
            self.assertEqual(o1, o2)
        for greedy in ("additional", "cost_aware", "additional_fast", "cost_aware_fast"):
            events = []
            o_plain, _ = prioritize(records, greedy)
            o_traced, _ = prioritize(records, greedy, trace=events.append)
            self.assertEqual(o_plain, o_traced)
            self.assertTrue(any(e["event"] == "chosen" for e in events))

    def test_all_18_mutants_unique_and_detectable(self):
        source = Path(subject.__file__).read_text(encoding="utf-8")
        cases = generate()
        self.assertEqual(len(MUTATIONS), 18)
        for fid, _, old, new in MUTATIONS:
            self.assertEqual(source.count(old), 1, f"{fid} não tem substituição única")
            mutated = source.replace(old, new)
            module = types.ModuleType(fid)
            exec(compile(mutated, f"mutants/{fid}.py", "exec"), module.__dict__)
            detected = any(not passes(module, case) for case in cases)
            self.assertTrue(detected, f"{fid} não foi detectado por nenhum caso")

    def test_paired_permutation_test_properties(self):
        same = paired_permutation_test([1.0] * 10, [1.0] * 10)
        self.assertAlmostEqual(same["p_value_exact"], 1.0)
        self.assertEqual(same["ties"], 10)

        separated = paired_permutation_test([2.0] * 10, [1.0] * 10)
        self.assertAlmostEqual(separated["p_value_exact"], 2 / 1024)
        self.assertEqual(separated["wins_a"], 10)
        self.assertEqual(separated["wins_b"], 0)

    def test_breakeven_scale_properties(self):
        # A economiza 100 ns na detecção mas gasta 500 ns extras na priorização -> alpha = 5.0
        self.assertAlmostEqual(breakeven_scale(600, 100, 100, 200), 5.0)
        # A já é mais rápido na priorização e na detecção -> alpha = 0.0
        self.assertAlmostEqual(breakeven_scale(50, 100, 100, 200), 0.0)
        # A não melhora a detecção -> None
        self.assertIsNone(breakeven_scale(50, 250, 100, 200))

    def test_weighted_apfdc_matches_uniform_and_respects_weights(self):
        records = {
            "a": {"cost_ns": 2, "coverage": {1}},
            "b": {"cost_ns": 3, "coverage": {2}},
            "c": {"cost_ns": 5, "coverage": {3}},
        }
        kills = {"a": {"F1"}, "b": set(), "c": {"F2"}}
        uniform = evaluate_weighted_apfdc(["a", "b", "c"], records, kills, {"F1": 1.0, "F2": 1.0})
        self.assertAlmostEqual(uniform, evaluate(["a", "b", "c"], records, kills)["apfdc"])
        # Dar peso 5 para F1 (detectada cedo) aumenta APFDc_w em relação a peso 5 para F2 (tarde)
        early_heavy = evaluate_weighted_apfdc(["a", "b", "c"], records, kills, {"F1": 5.0, "F2": 1.0})
        late_heavy = evaluate_weighted_apfdc(["a", "b", "c"], records, kills, {"F1": 1.0, "F2": 5.0})
        self.assertGreater(early_heavy, uniform)
        self.assertLess(late_heavy, uniform)
        self.assertEqual(len(BUSINESS_SEVERITIES), 18)

    def test_ast_mutant_generator_produces_valid_detectable_mutants(self):
        source = Path(subject.__file__).read_text(encoding="utf-8")
        cases = generate()
        kills, catalog, compiled = generate_ast_mutants(source, cases)
        self.assertGreaterEqual(compiled, len(catalog))
        self.assertGreaterEqual(len(catalog), 20)
        self.assertTrue(all(item["detecting_tests"] >= 1 for item in catalog))
        self.assertEqual(len(kills), len(cases))

    def test_stress_benchmark_worst_case_k_eq_n_preserves_exact_order(self):
        rows = stress_benchmark_mk(n=30, m_values=(40, 100), repetitions=1, inner_repeats=1)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r["k"] == 30 and r["speedup"] > 0 for r in rows))

    def test_correlation_helpers_and_real_execution_measure(self):
        self.assertAlmostEqual(pearson_r([1, 2, 3, 4], [2, 4, 6, 8]), 1.0)
        self.assertAlmostEqual(spearman_rho([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(spearman_rho([1, 2, 3, 4], [40, 30, 20, 10]), -1.0)
        cases = generate()[:25]
        case_by_id = {c["id"]: c for c in cases}
        kills = {c["id"]: ({"F1"} if idx == 0 else set()) for idx, c in enumerate(cases)}
        apfdc_real, suite_ms = measure_real_order_apfdc([c["id"] for c in cases], case_by_id, kills, runs=2)
        self.assertGreater(apfdc_real, 0.5)
        self.assertGreater(suite_ms, 0.0)


if __name__ == "__main__":
    unittest.main()
