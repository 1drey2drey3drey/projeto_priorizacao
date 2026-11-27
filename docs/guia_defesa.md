# Guia para estudar e defender o projeto

## O projeto em uma frase

Comparamos oito estratégias de priorização que preservam todos os testes (incluindo versões aceleradas dos algoritmos gulosos) para revelar defeitos cedo e medimos a partir de qual duração de suíte o tempo gasto para calcular a ordem compensa.

## Por que o tema pertence a Análise e Projeto de Algoritmos?

O centro do trabalho combina **E5 (algoritmos gulosos)** com **E1 (análise de complexidade)**. Formalizamos entrada e saída, provamos terminação, permutação completa e equivalência exata entre as versões ingênuas e aceleradas, derivamos limites de tempo e espaço no modelo RAM, contamos operações elementares e confrontamos a teoria com medições empíricas.

## Por que não é seleção de testes?

Cada estratégia devolve uma permutação completa de todos os testes da entrada. Orçamentos (25%, 50%) limitam apenas o prefixo avaliado. Os tamanhos `n ∈ {20, 40, 80, 160, 320}` servem para analisar o crescimento do custo com `n`, mantendo os mesmos testes para todos os métodos comparados.

## Como funciona o adicional/custo e por que ele tem versão acelerada?

Na versão ingênua (`additional` e `cost_aware`), a cada rodada o algoritmo percorre todos os testes restantes, conta quantas linhas ainda não vistas (`unseen`) cada teste cobre e escolhe o maior ganho (ou `ganho / custo`). Quando todos têm ganho zero, restaura a cobertura de referência (`reset`). Isso leva a $\Theta(n^2)$ avaliações de pontuação e até $O(n^2(m+1))$ verificações.

Para mitigar esse gargalo mantendo **100% de equivalência exata**, criamos `additional_fast` e `cost_aware_fast` combinando três ideias:
1. **Máscaras de bits:** cada linha vira um bit; o ganho vira `(mask & unseen_mask).bit_count()`, em tempo $O(\lceil m/w\rceil)$ (constante para $m \le 64$).
2. **Classes de equivalência de cobertura ($k \le n$):** testes com exatamente o mesmo conjunto de linhas têm sempre o mesmo ganho; basta ordenar cada classe uma única vez e disputar apenas com seu melhor representante.
3. **Avaliação preguiçosa em dois heaps + reinício $O(1)$:** um *heap base* guarda as pontuações cheias das classes ainda não tocadas no ciclo e um *heap do ciclo* guarda as classes reavaliadas. Como o ganho só diminui dentro de um ciclo, qualquer chave nos heaps é uma cota superior otimista. Quando o topo reavaliado permanece $\le$ ao próximo mínimo dos heaps, ele é comprovadamente o vencedor exato. Com `rem_union_mask`, detectamos ganho zero global em $O(1)$ e devolvemos ao *heap base* só as classes tocadas no ciclo.

## A aceleração muda a ordem ou perde qualidade?

Não. Provamos equivalência exata (incluindo desempates lexicográficos e número de reinícios) e validamos por `assert` em todas as 50 instâncias experimentais e em 60 instâncias aleatórias em `tests/test_methods.py`. Os valores de APFD e APFDc são idênticos entre ingênuo e acelerado.

## O guloso encontra a melhor ordem possível?

Não há garantia de ótimo global em APFDc. A prova assegura permutação válida e equivalência exata entre ingênuo e acelerado. O limite harmônico $H(d)$ de Chvátal (1979) vale para cobertura de conjuntos de custo mínimo, não para maximização de APFDc sobre uma permutação completa.

## Qual a complexidade teórica das versões aceleradas (e o que ocorre se $k = n$)?

- **Tempo:** $O(nm + n\log n + nk(\log k + \lceil m/w\rceil))$.
- **Espaço auxiliar:** $O(n + m + k\lceil m/w\rceil)$, que se reduz a $O(n+m)$ quando $m = O(w)$.
- **Se $k \ll n$** (como no MiniPedidos, onde $k$ satura em 24 para $n=320$), o crescimento é quase linear em $n$: o tempo mediano em $n=320$ caiu **49×** (de `134,50 ms` para `2,76 ms`) e as avaliações caíram **54×** (`58.715 → 1.077`).
- **Se $k \approx n$** (pior caso em que cada teste tem cobertura distinta), o agrupamento por classes deixa de reduzir candidatos e o pior caso teórico volta a ser quadrático em $n$, restando principalmente o ganho das máscaras de bits e da avaliação preguiçosa.

## Por que o expoente log-log do acelerado deu ~0,89 (menor que 1)?

Custos fixos iniciais (construção do universo de 40 linhas, estruturas e heaps) somados à saturação de $k$ (de 12,3 em $n=20$ para 23,6 em $n=320$) elevam relativamente o tempo de $n=20$. O mesmo fenômeno explica `original` dar expoente `0,461` sendo $O(n)$. O ajuste em cinco pontos é uma checagem empírica, não prova matemática.

## Se `fastest` empatou em APFDc com `cost_aware` (`0,9834` vs `0,9814`, $p=0,5762$), por que usar guloso?

1. **Em APFD** (que independe das durações), `cost_aware` vence `fastest` em **10/10 sementes** (`0,9411` vs `0,7747`, $p=0,0020$). No MiniPedidos, os testes mais curtos por acaso já detectam a maioria dos 18 defeitos simples; em sistemas com muitos testes rápidos redundantes sobre as mesmas linhas, `fastest` desperdiça orçamento enquanto `cost_aware` força diversidade de cobertura.
2. **No ponto de equilíbrio (*break-even*):** `cost_aware` ingênuo só amortizava seus `134,5 ms` contra a referência em suítes acima de **1,15 s** (~3,58 ms/teste). Com a aceleração (`cost_aware_fast`), esse limiar despenca **50×**, para suítes de apenas **23,0 ms** (~72 µs/teste).

## Como funcionam o teste estatístico e o *break-even*?

- **Teste exato de permutação pareada:** para $r = 10$ repetições pareadas, enumeramos todas as $2^{10} = 1024$ combinações de sinais das diferenças (bicaudal, menor valor possível $p = 2/1024 \approx 0,0020$). Ele mede consistência interna entre as 10 sementes, mas como todas vêm do mesmo pool de 567 casos, não prova generalização para outros sistemas.
- **Break-even ($\alpha^*$):** escalando as durações dos testes por $\alpha > 0$ (mantendo a ordem e APFDc inalterados), a estratégia $A$ supera $B$ em tempo médio total ($P_A + \alpha \bar{T}_A \le P_B + \alpha \bar{T}_B$) para todo $\alpha \ge (P_A - P_B)/(\bar{T}_B - \bar{T}_A)$.

## Os tempos apresentados são reais?

Cobertura, durações individuais (lotes de 50), detecção dos 18 mutantes, tempo de priorização (aquecimento + mediana de 5 chamadas com ordem aleatorizada das estratégias) e memória auxiliar (`tracemalloc`) foram **medidos em execuções reais** na máquina dos autores (Windows 11, Intel Core i7-7700HQ, Python 3.14.7). Os instantes de detecção de cada permutação são **simulados por soma aditiva das medianas**, sem modelar inicialização de processos, E/S ou CI.

## Por que os resultados não têm sempre 18 defeitos?

Os 18 defeitos são detectáveis pela suíte completa de 567 casos. Uma subamostra de tamanho $n$ pode não conter detector para todos (em $n=320$, a média é `17,3`). O denominador $q$ das métricas é sempre o conjunto detectável daquela instância, pareado entre todas as estratégias.

## Como mitigamos as limitações apontadas no 1º bimestre (`mitigations_experiment.py`)?

1. **"$m$ fixo em 40 e $k \le 24$ (não testa pior caso $k=n$)"** → Rodamos estresse sintético com **$k = n = 320$** (zero ganho por classes de equivalência) variando $m \in \{40, 160, 640\}$. Mesmo no pior caso, `cost_aware_fast` atingiu **5,4×** ($m=40$), **7,3×** ($m=160$) e **12,7×** ($m=640$) de aceleração com saída 100% idêntica, validando empiricamente $\lceil m/w\rceil$ e a avaliação preguiçosa.
2. **"18 defeitos escolhidos à mão"** → Implementamos geração automática de mutantes via `ast` (operadores relacionais, aritméticos e booleanos): **32 mutantes detectáveis** sem viés humano. `cost_aware` liderou em APFDc (`0,9881` vs `0,9845` de `fastest`) e venceu em APFD (`0,9481` vs `0,7887`, $p=0,0020$).
3. **"Tempos das permutações apenas simulados"** → Executamos de verdade todas as **60 permutações** de $n=320$ em Python cronometrando os timestamps reais. O modelo aditivo teve correlação **$r = 0,9993$** ($\rho = 0,9917$, $\text{MAE} = 0,0042$), e na execução real `cost_aware` (`0,9774`) superou `fastest` (`0,9698`).
4. **"Severidade uniforme"** → Aplicamos o $\text{APFDc}_w$ completo de Elbaum et al. (2001): em falhas críticas com detector mais caro (peso 5 vs. 1), `cost_aware` venceu `fastest` em **10/10 sementes** (`0,9923` vs `0,9739`, $p=0,0020$).
