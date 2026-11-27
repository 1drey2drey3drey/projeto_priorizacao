# Priorização de testes automatizados sob restrição de tempo

Projeto de Análise e Projeto de Algoritmos (CESUPA), com eixo principal **E5 — algoritmos gulosos** e apoio de **E1 — ordens assintóticas e complexidade**.

Repositório público: https://github.com/1drey2drey3drey/projeto_priorizacao

O repositório reúne implementação executável (oito estratégias, incluindo versões aceleradas dos gulosos com equivalência exata), suíte com 18 testes automatizados, experimento executado localmente, dados brutos, análise estatística pareada e de ponto de equilíbrio (*break-even*), 4 mitigações complementares, artigo completo em formato SBC, matriz bibliográfica e apresentação final de 15 minutos com roteiro oral.

## Comece por aqui

1. Leia `docs/especificacao.md` para conhecer o protótipo MiniPedidos.
2. Execute os testes e a demonstração didática (`py demo.py --passo-a-passo` para inspecionar rodada a rodada).
3. Consulte `artigo/artigo_completo.pdf` (12 páginas, formato SBC) e `artigo/artigo_completo.tex`, comparando suas tabelas com `results/summary.csv`, `results/stats_and_breakeven.json` e `results/mitigations.json`.
4. Para recompilar o PDF localmente, execute `pdflatex` + `bibtex` (ou `tectonic`) em `artigo/artigo_completo.tex` (ou envie `artigo/` e `figures/` ao Overleaf).

## Arquivos do projeto

| Arquivo | Finalidade |
|---|---|
| `src/prioritizers.py` | 8 estratégias: referência, aleatória, menor duração, total, adicional (ingênuo e acelerado) e adicional/custo (ingênuo e acelerado) |
| `src/metrics.py` | APFD, APFDc, AUC em degraus, tempo médio/primeiro defeito, teste exato de permutação pareada e *break-even* |
| `src/mitigations.py` e `mitigations_experiment.py` | 4 mitigações complementares: estresse $k=n$ ($m\in\{40,160,640\}$), 32 mutantes AST, execução real das 60 ordens e APFDc ponderado por severidade |
| `tests/test_methods.py` | 18 testes unitários (métricas, invariantes, 18 mutantes manuais, 4 mitigações e equivalência exata em 60 instâncias aleatórias) |
| `experiment.py` | Coleta de cobertura, tempos, mutantes e execução das 400 configurações ($5\times 10\times 8$) |
| `analyze.py` | Resumos, ajustes log-log, testes pareados, *break-even* e gráficos em `figures/` |
| `demo.py` | Exemplo didático rápido das 8 estratégias (com `--passo-a-passo`) |
| `artigo/artigo_parcial.pdf` | Artigo parcial (1º bimestre, metodologia proposta, 5 páginas) |
| `artigo/artigo_completo.tex` e `.pdf` | Artigo completo atualizado em LaTeX SBC e PDF compilado (12 páginas) |
| `artigo/referencias.bib` | 12 referências científicas em formato SBC |
| `docs/matriz_referencias.xlsx` e `.pdf` | Matriz analítica e cruzamento conceito × referência |
| `slides/apresentacao_seminario_final.pptx` | Apresentação final do seminário (15 slides, 16:9, padrão Assertion-Evidence + notas do orador) |
| `slides/roteiro_seminario_final.md` | Roteiro oral objetivo dividido entre os 3 autores (15 min) + cola de arguição |
| `slides/apresentacao_artigo_parcial_sem_extras.pptx` e `.pdf` | Apresentação do 1º bimestre (11 slides) |
| `slides/roteiro_apresentacao.md` | Roteiro oral do 1º bimestre |
| `docs/guia_defesa.md` e `docs/conformidade.md` | Guia de estudo/defesa e conferência de requisitos |

## Executar no Windows

Os testes e o experimento usam apenas a biblioteca padrão do Python (3.12+). `numpy` e `matplotlib` são necessários somente para `analyze.py`.

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python demo.py
.venv\Scripts\python demo.py --passo-a-passo
```

## Executar no Linux ou macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python demo.py
.venv/bin/python demo.py --passo-a-passo
```

## Reproduzir o experimento

Os comandos abaixo regeneram `data/`, `results/` e `figures/`:

```powershell
py experiment.py
py analyze.py
```

O protocolo executa cinco tamanhos (`20, 40, 80, 160, 320`), dez repetições, oito estratégias (em ordem aleatorizada por instância), uma chamada de aquecimento e mediana de cinco medições internas por priorizador, totalizando **400 linhas** em `results/raw_results.csv`. A cada instância, o script verifica automaticamente que `additional_fast` e `cost_aware_fast` produzem exatamente a mesma permutação que `additional` e `cost_aware`.

Para reconstruir apenas tabelas, estatísticas e gráficos a partir do CSV já salvo, execute somente `py analyze.py`.

## O que foi medido e o que foi simulado

- **Medidos por execução real:** cobertura de linhas, duração individual dos testes (mediana de 10 lotes de 50 execuções), detecção dos 18 defeitos semeados, tempo de priorização e pico de memória auxiliar (`tracemalloc`).
- **Simulados por modelo aditivo:** instantes de detecção de cada permutação somando custos medianos do programa-base, além da escala proporcional $\alpha$ na análise de ponto de equilíbrio (*break-even*).
- Todos os testes de cada instância permanecem na ordem gerada (priorização completa, sem descarte).

## Resultados de referência (execução local, n = 320)

Executado em 23/11/2026 (Python 3.14.7, Windows 11, Intel Core i7-7700HQ @ 2.80 GHz):

- **Qualidade da ordem:** `cost_aware` e `cost_aware_fast` produziram permutações idênticas com APFDc médio de **0,9814** e APFD de **0,9411**; `fastest` alcançou APFDc de **0,9834** ($p=0,5762$ em APFDc vs. `cost_aware`, sem diferença consistente) e APFD de **0,7747** ($p=0,0020$).
- **Aceleração dos gulosos:** combinando máscaras de bits, classes de equivalência de cobertura ($k \le 24$ em $n=320$), avaliação preguiçosa em dois heaps e detecção $O(1)$ de reinício, o tempo mediano de priorização caiu **48,9×** no adicional (**130,20 ms → 2,61 ms**) e **49,2×** no adicional/custo (**134,50 ms → 2,76 ms**), com redução de **~54×** nas avaliações de pontuação e queda de memória auxiliar de ~50–53 KiB para ~22,8 KiB.
- **Ponto de equilíbrio (*break-even*) contra referência (tempo médio de detecção + priorização):** `cost_aware_fast` compensa o *overhead* a partir de suítes de **23,0 ms** (~0,072 ms/teste), contra **1.146 ms** (~3,58 ms/teste) da versão ingênua — melhora de **~50×**.
- **Mitigações complementares (`py mitigations_experiment.py` -> `results/mitigations.json`):**
  - *Pior caso $k=n=320$ ($m\in\{40,160,640\}$):* aceleração de **5,4×** a **12,7×** no `cost_aware_fast` mantendo saída 100% idêntica mesmo sem redundância de classes.
  - *Mutação automática via AST:* **32 mutantes detectáveis** sem seleção manual; `cost_aware` lidera APFDc (**0,9881**) e vence `fastest` em APFD ($p=0,0020$).
  - *Execução real cronometrada das 60 ordens ($n=320$):* valida o modelo aditivo ($r=0,9992$, $\rho=0,9917$, MAE `0,0041`), com `cost_aware` real (**0,9774**) superando `fastest` (**0,9698**).
  - *Severidades heterogêneas ($\mathrm{APFDc}_w$):* em falhas críticas com detector mais caro (peso 5 vs. 1), `cost_aware` vence `fastest` em **10/10 sementes** (**0,9923** vs. **0,9739**, $p=0,0020$).

Detalhes completos estão em `results/environment.json`, `results/summary.csv`, `results/fits.json`, `results/stats_and_breakeven.json` e `results/report.json`.

## Compilar o artigo (formato SBC)

Os arquivos usam `sbc-template.sty` e `sbc.bst` oficiais da SBC:

```bash
cd artigo
pdflatex artigo_completo.tex
bibtex artigo_completo
pdflatex artigo_completo.tex
pdflatex artigo_completo.tex
```

No Overleaf, envie as pastas `artigo/` e `figures/` mantendo a estrutura relativa (`../figures/*.pdf`).

## Uso de ferramentas de IA

Ferramentas de IA generativa (ChatGPT, Claude e Gemini/Antigravity) auxiliaram na revisão redacional, depuração, estruturação de testes automatizados e visualização dos dados. Todas as referências possuem DOI/acesso verificado, o experimento foi executado localmente e todo o conteúdo final é de responsabilidade dos autores.
