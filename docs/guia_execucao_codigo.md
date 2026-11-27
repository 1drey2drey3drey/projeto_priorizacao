# Guia de estudo prático — execução e defesa do projeto

**Projeto:** Priorização de Testes Automatizados sob Restrição de Tempo  
**Autores:** Andrey Lourival Andrade Garcia, Igor Cecim Vilhena e Andrey de Matos Gonçalves  
**Repositório:** https://github.com/1drey2drey3drey/projeto_priorizacao  
**Finalidade:** complementar o seminário final. Material de consulta para estudo, execução e perguntas da banca.

## 1. Comandos essenciais

Execute no PowerShell dentro de `projeto_priorizacao/`:

| Comando | O que faz | Quando usar |
|---|---|---|
| `py demo.py` | Executa as **8 estratégias** em 4 testes didáticos, mostra equivalência ingênuo vs. acelerado e redução de avaliações. | Demonstração curta durante a apresentação. |
| `py demo.py --passo-a-passo` | Exibe rodada a rodada as pontuações calculadas dentro das heurísticas gulosas. | Quando o professor pedir para ver uma decisão local do guloso. |
| `py -B -m unittest discover -s tests -v` | Executa os **18 testes unitários** (métricas, invariantes, 18 mutantes manuais, 4 mitigações, *break-even*, permutação pareada e equivalência em 60 instâncias aleatórias). | Validação rápida antes ou durante a defesa. |
| `py experiment.py` | Reexecuta todo o protocolo (5 tamanhos × 10 repetições × 8 estratégias = **400 configurações**) e sobrescreve `data/` e `results/`. | Apenas para reprodução fora da apresentação (~35 s). |
| `py analyze.py` | Reconstrói resumos, ajustes log-log, testes exatos de permutação pareada, *break-even* e gráficos a partir de `results/raw_results.csv`. | Para regenerar tabelas e figuras sem refazer medições. |
| `py mitigations_experiment.py` | Executa as **4 mitigações complementares** (estresse $k=n$, 32 mutantes AST, execução real de 60 ordens e $\mathrm{APFDc}_w$) e gera `results/mitigations.json`. | Para reproduzir a validação adicional da Seção 4.4. |

> **Regra prática:** `demo.py` ensina; `tests/` valida; `experiment.py` mede; `analyze.py` resume, testa estatisticamente e plota.

## 2. O que cada módulo faz

- **`src/subject.py` (MiniPedidos):** quatro funções (`discount`, `freight`, `reserve`, `checkout`) usando centavos inteiros.
- **`src/cases.py`:** gera 567 casos determinísticos e implementa o oráculo independente da implementação.
- **`src/mutations.py`:** 18 mutações isoladas (`F01`–`F18`), todas detectáveis pela suíte completa.
- **`src/prioritizers.py`:** implementa as 8 estratégias (`original`, `random`, `fastest`, `total`, `additional`, `cost_aware`, `additional_fast`, `cost_aware_fast`). Nenhuma recebe a matriz de defeitos.
- **`src/metrics.py`:** calcula `apfd`, `apfdc`, `auc_completion`, `first_fault_ns`, `mean_fault_ns`, versões somadas ao `overhead_ns`, frações em 10%/25%/50%/75%, `paired_permutation_test` (exato, $2^{10}=1024$) e `breakeven_scale`.
- **`experiment.py`:** coleta cobertura (`sys.settrace`), mede durações (aquecimento + 10 lotes de 50), avalia os 18 mutantes, aleatoriza a ordem das estratégias por instância, aquece cada priorizador, toma mediana de 5 chamadas internas, mede memória auxiliar (`tracemalloc`) e valida por `assert` a equivalência exata entre ingênuo e acelerado em todas as 50 instâncias.
- **`analyze.py`:** gera `results/summary.csv`, `results/fits.json`, `results/stats_and_breakeven.json`, `results/report.json` e as figuras em `figures/` (`apfdc`, `tempo_priorizacao`, `operacoes`, `feedback_total`, `breakeven`, `falhas_orcamento`).
- **`src/mitigations.py` e `mitigations_experiment.py`:** executam as 4 mitigações complementares (estresse $k=n=320$ com $m\in\{40,160,640\}$, geração automática de 32 mutantes via AST, execução real cronometrada das 60 ordens em $n=320$ e sensibilidade a severidades heterogêneas $\mathrm{APFDc}_w$), gravando `results/mitigations.json`.

## 3. Os 18 testes unitários (`tests/test_methods.py`)

1. `test_known_metrics` — valida APFD, APFDc, AUC, primeira falha e tempo médio de falha em caso fechado.
2. `test_permutations_and_coverage_stagnation` — verifica permutação completa nas 8 estratégias e escolha sensível ao custo.
3. `test_zero_gain_terminates` — garante término sem reinício espúrio quando toda cobertura é vazia.
4. `test_metric_permutations_match_integral` — confronta `auc_completion` com a integral exata em todas as 24 permutações de 4 testes.
5. `test_specification_anchors` — confere regras-chave do MiniPedidos.
6. `test_all_generated_cases` — confirma que todos os 567 casos passam no programa-base.
7. `test_invalid_inputs_raise` — verifica tratamento de estratégia desconhecida e entradas vazias.
8. `test_exact_equivalence_multiple_resets_and_zero_coverage` — casos extremos de empates, reinícios e cobertura vazia (ingênuo = acelerado).
9. `test_exact_equivalence_naive_vs_fast_random_instances` — valida equivalência exata (ordem e reinícios) em 60 instâncias aleatórias.
10. `test_fast_reduces_score_evaluations_on_redundant_suite` — garante redução expressiva de avaliações no acelerado.
11. `test_determinism_and_trace_invariance` — confirma determinismo por semente e que o callback `trace` não altera a ordem.
12. `test_all_18_mutants_unique_and_detectable` — garante que cada mutante aplica patch único e é detectado.
13. `test_paired_permutation_test_properties` — valida p-valores exatos em casos idênticos (`1.0`) e totalmente separados (`2/1024`).
14. `test_breakeven_scale_properties` — valida fórmula algébrica de ponto de equilíbrio e casos limites (`0.0` e `None`).
15. `test_weighted_apfdc_matches_uniform_and_respects_weights` — confirma que $\mathrm{APFDc}_w$ coincide com APFDc uniforme e recompensa antecipação de falhas de maior peso.
16. `test_ast_mutant_generator_produces_valid_detectable_mutants` — verifica a geração automática de mutantes detectáveis via AST.
17. `test_stress_benchmark_worst_case_k_eq_n_preserves_exact_order` — confirma $k=n$ e equivalência exata no estresse sintético.
18. `test_correlation_helpers_and_real_execution_measure` — valida Pearson, Spearman e a cronometragem real de permutações.

## 4. Tabela de complexidade (resumo para consulta rápida)

| Estratégia | Tempo | Espaço auxiliar |
|---|---|---|
| Referência (`original`) | $O(n)$ | $O(n)$ |
| Aleatória (`random`) | $O(n)$ | $O(n)$ |
| Menor duração (`fastest`) | $O(n \log n)$ | $O(n)$ |
| Cobertura total (`total`) | $O(n \log n)$ | $O(n)$ |
| Adicional / Adic. custo (ingênuos) | $O(n^2 (m+1))$ | $O(n+m)$ |
| Adicional / Adic. custo (acelerados) | $O(nm + n\log n + nk(\log k + \lceil m/w\rceil))$ | $O(n+m+k\lceil m/w\rceil)$ |

*(Onde $k \le n$ é o número de assinaturas distintas de cobertura e $w$ é o tamanho da palavra em bits; para $m = O(w)$, o espaço auxiliar reduz-se a $O(n+m)$).*

## 5. Resultados locais de referência (`n = 320`)

- **Equivalência:** 100% idêntica entre ingênuo e acelerado em todas as 50 instâncias experimentais.
- **APFD / APFDc:** `cost_aware` = `0,9411` / `0,9814`; `fastest` = `0,7747` / `0,9834` ($p=0,5762$ em APFDc; $p=0,0020$ em APFD a favor de `cost_aware`); `additional` = `0,9196` / `0,9158`; `total` = `0,7775` / `0,7066`.
- **Aceleração:** `130,20 ms → 2,61 ms` (**48,9×**) no adicional e `134,50 ms → 2,76 ms` (**49,2×**) no adicional/custo; avaliações caem **54×** (`61.845 → 1.134` e `58.715 → 1.077`); memória auxiliar cai de `50,5–52,6 KiB` para `22,8 KiB`.
- **Break-even contra referência ($P + \bar{T}$):** `fastest` a partir de `0,93 ms` de suíte; `cost_aware_fast` a partir de **`23,0 ms`** (~72 µs/teste) contra **`1.146 ms`** (~3,58 ms/teste) da versão ingênua (**50× menor**).
