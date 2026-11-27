"""Ordenação completa dos testes; nenhuma estratégia recebe dados de defeitos."""

from collections import defaultdict
import heapq
import random

STRATEGIES = (
    "original",
    "random",
    "fastest",
    "total",
    "additional",
    "cost_aware",
    "additional_fast",
    "cost_aware_fast",
)


def _prioritize_greedy_naive(records, ids, cost_aware, trace):
    counts = {"score_evaluations": 0, "membership_checks": 0, "resets": 0}
    remaining = set(ids)
    universe = set().union(*(record["coverage"] for record in records.values()))
    unseen = universe.copy()
    order = []
    round_number = 0

    while remaining:
        round_number += 1

        def best(stage="normal"):
            scored = []
            candidates_for_trace = []

            # Não ordenamos remaining antes de pontuar: isso acrescentaria custo
            # desnecessário ao algoritmo. O identificador já desempata em min().
            for test_id in remaining:
                coverage = records[test_id]["coverage"]
                gain = sum(element in unseen for element in coverage)
                cost = records[test_id]["cost_ns"]
                score = gain / cost if cost_aware else gain

                counts["membership_checks"] += len(coverage)
                counts["score_evaluations"] += 1
                scored.append((-score, test_id, gain))
                if trace is not None:
                    candidates_for_trace.append({
                        "test": test_id,
                        "gain": gain,
                        "cost": cost,
                        "score": score,
                    })

            if trace is not None:
                # A ordenação é apenas para apresentar a trilha em ordem legível;
                # só acontece quando a demonstração solicita rastreamento.
                candidates_for_trace.sort(key=lambda row: row["test"])
                trace({
                    "event": "scores",
                    "round": round_number,
                    "stage": stage,
                    "unseen": sorted(unseen),
                    "candidates": candidates_for_trace,
                })
            return min(scored)

        _, chosen, gain = best()

        # Se nenhum teste restante acrescenta cobertura, reiniciamos a referência
        # de cobertura para que os testes restantes também recebam uma ordem.
        if gain == 0 and unseen != universe:
            if trace is not None:
                trace({"event": "reset", "round": round_number})
            unseen = universe.copy()
            counts["resets"] += 1
            _, chosen, gain = best("after_reset")

        new_lines = records[chosen]["coverage"] & unseen
        order.append(chosen)
        remaining.remove(chosen)
        unseen.difference_update(records[chosen]["coverage"])

        if trace is not None:
            trace({
                "event": "chosen",
                "round": round_number,
                "test": chosen,
                "gain": gain,
                "new_lines": sorted(new_lines),
            })

    return order, counts


def _prioritize_greedy_fast(records, ids, cost_aware, trace):
    """Versão acelerada dos gulosos com equivalência exata de saída.

    Combina três técnicas:
      1. Máscaras de bits para cobertura (interseção e contagem de bits em C).
      2. Agrupamento por classes de equivalência de cobertura (testes com o
         mesmo conjunto de linhas têm sempre o mesmo ganho; apenas o melhor
         representante da classe concorre na rodada).
      3. Avaliação preguiçosa com dois heaps (base de pontuações cheias +
         heap do ciclo atual) e detecção O(1) de reinício via contagem de
         classes ativas por linha.
    """
    counts = {"score_evaluations": 0, "membership_checks": 0, "resets": 0}
    if not ids:
        return [], counts

    universe_list = sorted(set().union(*(record["coverage"] for record in records.values())))
    m_lines = len(universe_list)
    line_to_bit = {line: 1 << idx for idx, line in enumerate(universe_list)}
    universe_mask = (1 << m_lines) - 1

    groups = defaultdict(list)
    costs = {}
    for test_id in ids:
        coverage = records[test_id]["coverage"]
        mask = 0
        for line in coverage:
            mask |= line_to_bit[line]
        counts["membership_checks"] += len(coverage)
        costs[test_id] = records[test_id]["cost_ns"]
        groups[mask].append(test_id)

    # Ordena cada classe em ordem reversa para extrair o melhor representante em O(1).
    zero_group = sorted(groups.pop(0, []), reverse=True)
    class_members = {}
    class_popcount = {}
    line_counts = [0] * m_lines

    for mask, members in groups.items():
        if cost_aware:
            members.sort(key=lambda tid: (costs[tid], tid), reverse=True)
        else:
            members.sort(reverse=True)
        class_members[mask] = members
        class_popcount[mask] = mask.bit_count()
        tmp = mask
        while tmp:
            lsb = tmp & -tmp
            line_counts[lsb.bit_length() - 1] += 1
            tmp ^= lsb

    def full_key(mask):
        rep = class_members[mask][-1]
        gain = class_popcount[mask]
        score = gain / costs[rep] if cost_aware else gain
        return (-score, rep, mask)

    rem_union_mask = universe_mask
    base_heap = [full_key(mask) for mask in class_members]
    heapq.heapify(base_heap)
    cycle_heap = []
    touched = []
    active_classes = set(class_members)
    unseen_mask = universe_mask
    order = []
    round_number = 0

    def peek_clean(heap):
        while heap and heap[0][2] not in active_classes:
            heapq.heappop(heap)
        return heap[0] if heap else None

    while active_classes:
        round_number += 1

        if (unseen_mask & rem_union_mask) == 0 and unseen_mask != universe_mask:
            if trace is not None:
                trace({"event": "reset", "round": round_number})
            unseen_mask = universe_mask
            counts["resets"] += 1
            for mask in touched:
                if mask in active_classes:
                    heapq.heappush(base_heap, full_key(mask))
            cycle_heap.clear()
            touched.clear()

        while True:
            b = peek_clean(base_heap)
            c = peek_clean(cycle_heap)
            if c is None or (b is not None and b <= c):
                _, _, mask = heapq.heappop(base_heap)
                touched.append(mask)
            else:
                _, _, mask = heapq.heappop(cycle_heap)

            rep = class_members[mask][-1]
            cur_gain = (mask & unseen_mask).bit_count()
            cur_score = cur_gain / costs[rep] if cost_aware else cur_gain
            cur_key = (-cur_score, rep, mask)
            counts["score_evaluations"] += 1
            counts["membership_checks"] += 1

            b2 = peek_clean(base_heap)
            c2 = peek_clean(cycle_heap)
            next_min = c2 if b2 is None else (b2 if c2 is None else (b2 if b2 <= c2 else c2))

            if next_min is None or cur_key <= next_min:
                chosen_mask = mask
                chosen_gain = cur_gain
                break
            heapq.heappush(cycle_heap, cur_key)

        chosen = class_members[chosen_mask].pop()
        if trace is not None:
            new_bits = chosen_mask & unseen_mask
            new_lines = [universe_list[i] for i in range(m_lines) if new_bits & (1 << i)]
            trace({
                "event": "chosen",
                "round": round_number,
                "test": chosen,
                "gain": chosen_gain,
                "new_lines": new_lines,
            })

        order.append(chosen)
        unseen_mask &= ~chosen_mask

        if class_members[chosen_mask]:
            new_rep = class_members[chosen_mask][-1]
            heapq.heappush(cycle_heap, (0.0 if cost_aware else 0, new_rep, chosen_mask))
        else:
            active_classes.remove(chosen_mask)
            tmp = chosen_mask
            while tmp:
                lsb = tmp & -tmp
                idx = lsb.bit_length() - 1
                line_counts[idx] -= 1
                if line_counts[idx] == 0:
                    rem_union_mask &= ~lsb
                tmp ^= lsb

    if zero_group:
        if unseen_mask != universe_mask:
            round_number += 1
            if trace is not None:
                trace({"event": "reset", "round": round_number})
            counts["resets"] += 1
            unseen_mask = universe_mask
        while zero_group:
            chosen = zero_group.pop()
            if trace is not None:
                trace({
                    "event": "chosen",
                    "round": round_number,
                    "test": chosen,
                    "gain": 0,
                    "new_lines": [],
                })
            order.append(chosen)

    return order, counts


def prioritize(records, strategy, seed=0, trace=None):
    """Retorna (ordem, contadores).

    Se ``trace`` for uma função, ela recebe eventos gerados DURANTE a execução
    real do algoritmo. Isso permite demonstrar as escolhas sem reimplementar o
    algoritmo em demo.py. Sem callback, o comportamento é o mesmo de antes.
    """
    if strategy not in STRATEGIES:
        raise ValueError("estratégia desconhecida")

    ids = list(records)
    counts = {"score_evaluations": 0, "membership_checks": 0, "resets": 0}

    if strategy == "original":
        return ids, counts
    if strategy == "random":
        random.Random(seed).shuffle(ids)
        return ids, counts
    if strategy == "fastest":
        return sorted(ids, key=lambda i: (records[i]["cost_ns"], i)), counts
    if strategy == "total":
        return sorted(ids, key=lambda i: (-len(records[i]["coverage"]), i)), counts
    if strategy in ("additional", "cost_aware"):
        return _prioritize_greedy_naive(records, ids, strategy == "cost_aware", trace)
    return _prioritize_greedy_fast(records, ids, strategy == "cost_aware_fast", trace)
