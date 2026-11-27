# Roteiro Oral — Seminário Final (15 minutos · 15 slides)

**Projeto:** Priorização de Casos de Teste com Algoritmo Guloso Sensível a Custo: Eficácia, Aceleração Algorítmica e Ponto de Equilíbrio Temporal  
**Disciplina:** Análise e Projeto de Algoritmos — CESUPA (Ciência da Computação)  
**Eixo Principal:** E5 (Algoritmos Gulosos) · **Eixo de Apoio:** E1 (Análise de Complexidade)  
**Arquivo de slides:** `slides/apresentacao_seminario_final.pptx` (15 slides, 16:9)

---

## 1. Divisão de Falas e Cronograma (3 blocos contínuos · só 2 trocas · Meta: 14:45 + 15 s = 15:00)

> **Organização da apresentação:** cada integrante apresenta **um único bloco contínuo**, seguindo a ordem lógica do trabalho (Contexto e Problema → Teoria, Algoritmo e QP1 → Desempenho, Mitigações e Conclusão).

| Bloco | Apresentador | Slides | Faixa de Tempo | Duração | Foco Central |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **Bloco 1** | **Andrey de Matos Gonçalves** *(contexto, problema & fluxo)* | 1 a 4 | `00:00 – 03:50` | 3 min 50 s | Capa, **contexto prático (CI/CD + MiniPedidos)**, problema visual do orçamento $B$ e visão geral do fluxo + QPs |
| **Bloco 2** | **Andrey Lourival Andrade Garcia** *(teoria, algoritmo & QP1)* | 5 a 9 | `03:50 – 09:20` | 5 min 30 s | Literatura (Chvátal 1979 + recentes), metodologia, aceleração `49×`, **tabela de complexidades** e resultados QP1 |
| **Bloco 3** | **Igor Cecim Vilhena** *(desempenho, mitigações & fecho)* | 10 a 15 | `09:20 – 14:45` | 5 min 25 s | QP2 (teoria × prática e desvios), QP3 (*break-even*), **4 mitigações extras**, ameaças à validade e conclusão |

> **Regra de ouro da apresentação (Pedagogia Visual aplicada):**
> Os slides usam **Assertion-Evidence** (Michael Alley) + **Aprendizagem Multimídia** (Richard Mayer — Coerência, Redundância, Modalidade e Sinalização):
> - **O título do slide já afirma a conclusão**; o centro mostra a evidência visual; **a explicação está na sua fala**.
> - **Nunca leia as caixas palavra por palavra** — olhe para a banca, aponte o elemento colorido no slide e explique de forma natural.

---

## 2. Roteiro Slide a Slide

---

### BLOCO 1 (Contexto, Problema & Fluxo) — Andrey de Matos Gonçalves (`00:00 – 03:50`)

#### Slide 1 — Capa (`00:00 – 00:25` · 25 s)
- **Onde apontar:** Título e os nomes da equipe.
- **Fala objetiva:**
  1. Cumprimentar a banca e apresentar o time: *"Olá a todos! Eu sou o Andrey Gonçalves, e junto com o Andrey Garcia e o Igor Vilhena vamos apresentar nosso trabalho sobre priorização de testes automatizados sob restrição de tempo."*
  2. Resumir o objetivo em 1 frase simples: *"Nosso projeto investiga em que ordem rodar uma bateria de testes para descobrir bugs o mais cedo possível — e garante que o tempo gasto para ordenar realmente compense."*
  3. Anunciar os 3 blocos contínuos: *"Eu abro com o contexto, o problema e o fluxo geral; o Andrey Garcia mostra a literatura, a metodologia, a aceleração do algoritmo e os primeiros resultados; e o Igor fecha com desempenho, mitigações e conclusão."*

#### Slide 2 — Contexto do Projeto (`00:25 – 01:35` · 1 min 10 s)
- **Onde apontar:** Primeiro os 4 blocos do topo (**CI/CD**), depois a caixa azul embaixo (**MiniPedidos**) e por fim o painel verde (**Ambiente Controlado**).
- **Fala objetiva:**
  1. **O cenário do dia a dia (topo):** *"No desenvolvimento de software moderno, toda vez que alguém sobe um commit, uma pipeline de integração contínua roda centenas de testes automáticos. Conforme o sistema cresce, essa bateria fica demorada — mas o desenvolvedor precisa saber logo se algo quebrou."*
  2. **Nosso estudo de caso (base esquerda):** *"Para estudar isso de forma controlada e 100% reproduzível, construímos o **MiniPedidos**, um motor de pedidos em centavos com 4 partes: desconto, frete, estoque e checkout."*
  3. **Por que esse contexto importa (base direita):** *"Testes simples de desconto e frete são muito rápidos, enquanto testes completos de checkout são bem mais longos. Ao todo, temos 567 casos de teste, 40 linhas cobertas e 50 bugs (18 manuais e 32 gerados automaticamente)."*
- **Gancho:** *"Com esse cenário na cabeça, vamos ver exatamente o que acontece quando o tempo da pipeline aperta."*

#### Slide 3 — O Problema sob Restrição de Tempo (`01:35 – 02:40` · 1 min 05 s)
- **Onde apontar:** A linha laranja tracejada (**Orçamento B**), o bloco vermelho **T4** na linha de cima e o bloco verde **T4** na linha de baixo.
- **Fala objetiva:**
  1. **Olhando a linha de cima:** *"Imaginem 4 testes e um orçamento de tempo $B$ (a linha laranja). Na ordem original, o teste `T4` — justamente o que revela a falha — fica no final. Quando o prazo estoura, o defeito passa despercebido."*
  2. **Olhando a linha de baixo:** *"A priorização traz o `T4` para o começo. Um detalhe essencial: **nenhum teste é removido** — rodamos os mesmos 4 testes, só que numa ordem mais inteligente. É isso que diferencia priorização de seleção ou minimização."*
  3. **A questão prática:** *"Mas calcular essa ordem também leva tempo. Para testar tudo de forma justa e sem trapaça, separamos nosso fluxo em três etapas."*

#### Slide 4 — Fluxo do Trabalho e Perguntas de Pesquisa (`02:40 – 03:50` · 1 min 10 s)
- **Onde apontar:** As 3 caixas da esquerda para a direita, a **linha pontilhada vermelha** (*Barreira sem vazamento de dados*) e os 3 cartões de QP na base.
- **Fala objetiva:**
  1. **Caixa 1 (Entrada):** *"O algoritmo recebe apenas os testes, quais linhas de código cada teste cobre e quanto tempo cada teste demora."*
  2. **Caixa 2 (Priorizador) + Barreira Vermelha:** *"Ele devolve todos os testes reordenados — e reparem na linha vermelha: **o algoritmo nunca vê onde estão os bugs**. Isso garante zero vazamento de dados."*
  3. **Caixa 3 (Avaliação) + 3 Perguntas:** *"Só depois que a ordem fica pronta é que medimos o resultado, respondendo a três perguntas simples: **QP1** (qual estratégia acha bugs antes?), **QP2** (quanto tempo ela gasta para ordenar?) e **QP3** (somando tudo, a partir de que tamanho de suíte compensa?)."*
- **Transição para Andrey Garcia:** *"Agora o Andrey Garcia apresenta o que diz a literatura, nosso protocolo experimental, como aceleramos o algoritmo guloso em 49 vezes e os resultados da QP1."*

---

### BLOCO 2 (Teoria, Metodologia, Algoritmo & QP1) — Andrey Lourival Andrade Garcia (`03:50 – 09:20`)

#### Slide 5 — Fundamentação Teórica e Lacuna (`03:50 – 04:50` · 1 min 00 s)
- **Onde apontar:** Os 4 cartões coloridos e a faixa azul inferior.
- **Fala objetiva:**
  1. **Rothermel (2001) e Elbaum (2001, 2002):** formalizam priorização sem remoção e definem o **APFDc**, que pondera custo e severidade.
  2. **Chvátal (1979) — clássico de E5:** inspira a razão gulosa ganho/custo ($\text{ganho}/c_i$), mas **alertamos que a garantia harmônica $H(d)$ vale para Set Cover e não se transfere automaticamente para APFDc**.
  3. **Inozemtseva (2014) e Just (2014):** mostram que cobertura não garante detecção — justificando avaliar defeitos à parte e gerar mutantes automáticos.
  4. **Li et al. (2022, AGA) e Ahmed (2022):** destacam que o recálculo repetido do guloso adicional pesa na prática — exatamente a lacuna atacada no trabalho.
- **Gancho:** *"Para responder às três perguntas com rigor, montamos o protocolo experimental do próximo slide."*

#### Slide 6 — Metodologia e Ambiente Experimental (`04:50 – 05:50` · 1 min 00 s)
- **Onde apontar:** Fluxo superior (1 → 4) e os 4 blocos das **8 estratégias** (destacando o verde ★).
- **Fala objetiva:**
  1. **Escala e execução local:** 5 tamanhos ($n \in \{20, 40, 80, 160, 320\}$) × 10 sementes pareadas × 8 estratégias = **400 configurações**, todas executadas localmente (Windows 11, i7-7700HQ, Python 3.14).
  2. **Controles de rigor do 2º bimestre:** ordem das estratégias aleatorizada por instância, aquecimento, mediana de 5 chamadas, **18 testes unitários** e teste exato de permutação pareada ($2^{10}=1024$).
  3. **As 8 estratégias:** 2 baselines lineares ($O(n)$), 2 ordenações ($O(n\log n)$), 2 gulosos ingênuos ($O(n^2 m)$) e os **2 gulosos acelerados** propostos agora.
- **Gancho:** *"Vamos ver agora como resolvemos o gargalo quadrático criando as versões aceleradas."*

#### Slide 7 — Projeto da Aceleração Algorítmica (`05:50 – 07:10` · 1 min 20 s)
- **Onde apontar:** Lado esquerdo vermelho (`134,50 ms`), seta verde (`49×`), os 3 pilares no topo direito e a caixa `Prova de Equivalência`.
- **Fala objetiva:**
  1. **O gargalo do ingênuo:** a cada rodada ele varre todos os candidatos restantes com interseção de conjuntos Python. Em $n = 320$ ($m = 40$), ocorrem de 61 a 95 reinícios de cobertura → **58.715 avaliações** e **134,50 ms**.
  2. **Os 3 mecanismos combinados:**
     - **Bitmasks:** interseção vira `(mask & unseen).bit_count()` em C ($O(\lceil m/w\rceil)$).
     - **Classes de equivalência ($k \le n$):** testes com cobertura idêntica competem apenas pelo melhor representante (em $n = 320$, 320 testes colapsam em no máximo **$k = 24$ classes**).
     - **Dois heaps preguiçosos + reset $O(1)$:** como `unseen` só encolhe dentro do ciclo, a chave no heap é cota superior válida — só reavaliamos o topo se ficar desatualizado, e no reset devolvemos apenas as classes tocadas via `rem_union_mask`.
  3. **Corretude garantida:** equivalência exata provada por dominância + monotonicidade e verificada por `assert` em 110+ instâncias → **134,50 ms → 2,76 ms (49×)** e **54× menos avaliações**.
- **Gancho:** *"Vejamos como isso se reflete formalmente na tabela comparativa de complexidades."*

#### Slide 8 — Tabela Comparativa de Complexidades [Obrigatório] (`07:10 – 08:15` · 1 min 05 s)
- **Onde apontar:** Linhas vermelhas (ingênuos) vs. linhas verdes (acelerados) e o rodapé cinza (**Leitura E1**).
- **Fala objetiva:**
  1. **Baselines e ordenações:** Referência e Aleatória são $O(n)$; Menor duração e Cobertura total são $O(n\log n)$ (`len(set)` é $O(1)$ em Python sobre cobertura já materializada).
  2. **Salto nos gulosos:** de $O(n^2(m+1))$ no ingênuo para $O(nm + n\log n + nk(\log k + \lceil m/w\rceil))$ em tempo e $O(n + m + k\lceil m/w\rceil)$ em espaço auxiliar.
  3. **Leitura E1:** explicitamos $k\lceil m/w\rceil$ no espaço para o caso geral em que $m > w$. Quando $k \ll n$ e $m = O(w)$, cai para $O(n\log n + nk\log k)$ e espaço $O(n+m)$; no pior caso ($k = n$), o ganho ainda vem de $\lceil m/w\rceil$ e da avaliação preguiçosa.
- **Gancho:** *"Com a teoria fechada, vamos ao primeiro resultado empírico: a QP1, sobre detecção de defeitos."*

#### Slide 9 — Resultados QP1: Antecipação de Defeitos (`08:15 – 09:20` · 1 min 05 s)
- **Onde apontar:** Curvas coincidentes no topo do gráfico, `Cobertura total` embaixo (`0,7066`) e os KPIs à direita (`0,9814` e `0,9411`).
- **Fala objetiva:**
  1. **Equivalência visual:** no gráfico, ingênuo e acelerado se sobrepõem perfeitamente.
  2. **Cobertura total é a pior em APFDc (`0,7066`):** joga testes lentos de checkout para o início, atrasando a detecção em tempo.
  3. **Adic./custo vs. Menor duração:** em APFDc uniforme empatam estatisticamente (`0,9814` vs. `0,9834`, $p = 0{,}5762$). Já em **APFD** (número de testes), Adic./custo **vence em 10/10 sementes** (`0,9411` vs. `0,7747`, $p = 0{,}0020$), pois evita empilhar testes rápidos redundantes no começo.
- **Transição para Igor:** *"Agora o Igor apresenta o desempenho em tempo e memória na QP2, o ponto de equilíbrio na QP3, as quatro mitigações das limitações e a conclusão."*

---

### BLOCO 3 (Desempenho, Mitigações & Conclusão) — Igor Cecim Vilhena (`09:20 – 14:45`)

#### Slide 10 — Resultados QP2: Teoria vs. Prática e Desvios (`09:20 – 10:25` · 1 min 05 s)
- **Onde apontar:** Gráfico esquerdo (`tempo_priorizacao.png`), gráfico direito (`operacoes.png`) e os 3 KPIs na base (`b = 2,01 → 0,90`, `49,2×`, `-57%`).
- **Fala objetiva:**
  1. **Confirmação quadrática:** no log-log à esquerda, os ingênuos têm inclinação $b = 2{,}01$ ($R^2 > 0{,}999$), confirmando $O(n^2 m)$.
  2. **Ganhos da aceleração:** tempo mediano em $n = 320$ cai **49,2×** (`134,5 → 2,76 ms`, $p = 0{,}0020$), avaliações caem **54×** (`58.715 → 1.077`) e memória auxiliar cai **57%** (`52,6 → 22,8 KiB`).
  3. **Discussão obrigatória dos desvios ($b = 0{,}90 < 1$):** por que o acelerado ficou *abaixo* da reta linear em $n \in [20, 320]$? Porque o número de classes satura cedo em $k \le 24$ e o custo fixo de inicialização pesa relativamente mais em $n = 20$, achatando o expoente aparente.
- **Gancho:** *"Como essa queda de 49× muda o custo total quando somamos priorização + execução? Isso é a QP3."*

#### Slide 11 — Resultados QP3: Ponto de Equilíbrio (Break-even) (`10:25 – 11:20` · 55 s)
- **Onde apontar:** Gráfico `breakeven.png` (deslocamento da curva vermelha sólida para a tracejada à esquerda) e os 3 KPIs.
- **Fala objetiva:**
  1. **Na escala real do MiniPedidos (`2,78 ms`):** testes individuais duram microssegundos, então até `2,76 ms` de priorização ainda empata com rodar a suíte toda — nessa faixa extrema, `Menor duração` (`0,10 ms`) ganha em tempo total.
  2. **Análise de break-even (escala $\alpha$):** quanto a suíte precisa durar para o ganho de antecipar falhas pagar o overhead $P$?
  3. **Queda de 50× no limiar:** o ingênuo exigia **1,15 s** de suíte (~3,58 ms/teste); o acelerado já compensa a partir de apenas **23 ms de suíte** (**~72 µs por teste** — menos que um único acesso simples a banco ou disco).
- **Gancho:** *"Além disso, construímos 4 experimentos extras que mitigam diretamente as limitações apontadas no 1º bimestre."*

#### Slide 12 — Mitigações 1 e 2: Pior Caso ($k = n$) e Mutantes AST (`11:20 – 12:20` · 1 min 00 s)
- **Onde apontar:** Painel esquerdo (barras subindo `5,4× → 7,3× → 12,7×`) e painel direito (`0,9881` em azul no topo).
- **Fala objetiva:**
  1. **Mitigação 1 — Pior caso $k = n = 320$ (esquerda):** forçamos zero redundância (320 máscaras únicas) variando $m \in \{40, 160, 640\}$. Mesmo sem nenhum colapso de classes, o acelerado mantém **5,4× até 12,7×** de ganho graças às bitmasks $\lceil m/w\rceil$ e aos dois heaps preguiçosos.
  2. **Mitigação 2 — 32 mutantes automáticos via AST (direita):** para eliminar viés dos 18 defeitos manuais, geramos mutantes automaticamente na árvore sintática do Python (32 detectáveis). **Adic./custo liderou isolado em APFDc (`0,9881`)** e venceu Menor duração em APFD (`0,9481` vs. `0,7887`, $p = 0{,}0020$).
- **Gancho:** *"As outras duas mitigações validaram o modelo aditivo em execução real e testaram severidades diferentes."*

#### Slide 13 — Mitigações 3 e 4: Execução Real e Severidades (`12:20 – 13:20` · 1 min 00 s)
- **Onde apontar:** Painel esquerdo (seta verde `Real: 0,9774 > 0,9698`) e painel direito (caixa vermelha `10/10 sementes`).
- **Fala objetiva:**
  1. **Mitigação 3 — Simulado vs. Execução Real (esquerda):** cronometramos na prática todas as **60 permutações** de $n = 320$. A correlação entre modelo e execução real foi **$r = 0{,}9993$** (MAE `0,0041`). E no tempo real, **Adic./custo (`0,9774`) superou Menor duração (`0,9698`)** porque testes ultracurtos em sequência amplificam o overhead fixo de chamada.
  2. **Mitigação 4 — Severidades heterogêneas (direita):** usando o APFDc ponderado de Elbaum (2001), quando falhas críticas têm detector mais caro (peso 5 vs. 1), **Adic./custo vence Menor duração em 10/10 sementes** (`0,9923` vs. `0,9739`, $p = 0{,}0020$).
- **Gancho:** *"Mesmo com essas quatro mitigações, mantemos total transparência sobre o que ainda permanece em aberto."*

#### Slide 14 — Ameaças à Validade (`13:20 – 14:00` · 40 s)
- **Onde apontar:** Coluna verde (esquerda: mitigado) e coluna âmbar (direita: limites abertos).
- **Fala objetiva:**
  1. **Lado verde (mitigado no 2º bimestre):** atacamos diretamente 5 grandes ameaças com código e experimentos reproduzíveis (overhead quadrático, ruído/ordem, viés manual, modelo aditivo e severidade uniforme).
  2. **Lado âmbar (limites abertos):** mantemos honestidade científica sobre 3 limites — único sistema pequeno em Python sem E/S ou CI real; gerador e oráculo compartilham a mesma especificação; e como as subamostras vêm do mesmo pool de 567 casos, os $p$-valores medem **consistência interna**, não generalização universal. Próximo passo: portar a aceleração para projetos open-source reais.
- **Gancho:** *"Para encerrar, sintetizamos as três mensagens principais do trabalho."*

#### Slide 15 — Conclusão, Reprodutibilidade e Uso de IA (`14:00 – 14:45` · 45 s)
- **Onde apontar:** Os 3 cartões de KPI no topo (`49× / 54×`, `23 ms`, `10 / 10`) e a caixa escura com o link do GitHub.
- **Fala objetiva:**
  1. **Mensagem central:** eficácia de ordenação e custo computacional de priorização devem ser projetados juntos.
  2. **Os 3 números-resumo:**
     - **49× mais rápido** (54× menos avaliações, 57% menos memória, 12,7× no pior caso $k=n$) com **saída 100% idêntica**.
     - **23 ms de suíte:** ponto de equilíbrio 50× menor (~72 µs por teste).
     - **10/10:** Adicional/custo acelerado lidera em APFD, mutantes AST (`0,9881`), execução real (`0,9774`) e falhas críticas (`0,9923`, $p = 0{,}0020$).
  3. **Reprodutibilidade e transparência:** código, 18 testes, dados e artigo SBC (12 págs.) públicos no GitHub exibido; uso transparente de ferramentas de IA como apoio em revisão, depuração e testes, com execução e validação integral pelos autores.
  4. **Encerramento:** *"Obrigado pela atenção! Ficamos à disposição para perguntas da banca."*

---

## 3. Conferência Rápida com a Lauda do Trabalho

| Requisito da Lauda (Seminário Final · 15 min) | Onde está coberto |
| :--- | :---: |
| Participação equilibrada e contínua de todos os integrantes | Bloco 1: Gonçalves (1–4) · Bloco 2: Garcia (5–9) · Bloco 3: Igor (10–15) |
| Contexto prático + motivação + problema | Slides 2 e 3 |
| Formalização (entrada, saída, restrições, tamanho da instância) | Slide 4 |
| Estado da arte / trabalhos relacionados (com clássico Chvátal 1979) | Slide 5 |
| Protocolo experimental (5 tamanhos, 10 reps, ambiente, 18 testes) | Slide 6 |
| Projeto algorítmico (E5 + E1) | Slide 7 |
| **Tabela comparativa de complexidades (obrigatório)** | **Slide 8** |
| Resultados principais (QP1, QP2, QP3) + **discussão explícita dos desvios** | Slides 9, **10** e 11 |
| Mitigações das limitações (extra do monitor) | Slides 12 e 13 |
| Ameaças à validade e limitações | Slide 14 |
| Conclusão, repositório público e declaração de uso de IA | Slide 15 |

---

## 4. Cola Rápida para Arguição da Banca (Respostas de 15 segundos)

> **Dica para a banca:** perguntas de contexto/problema → Andrey Gonçalves; perguntas de literatura/algoritmo/complexidade/QP1 → Andrey Garcia; perguntas de tempo/desvios/break-even/mitigações → Igor Vilhena.

1. **"Por que usar o guloso se `Menor duração` empatou em APFDc no experimento base?"** *(Andrey Garcia / Igor)*
   > O empate (`0,9834` vs. `0,9814`, $p=0{,}5762$) só ocorre com severidade uniforme e modelo aditivo. Em **APFD** (`0,9411` vs. `0,7747`, 10/10), nos **32 mutantes AST** (`0,9881` líder), na **execução real** (`0,9774` vs. `0,9698`) e em **falhas críticas** (`0,9923` vs. `0,9739`, 10/10), o guloso Adicional/custo vence consistentemente.

2. **"A aceleração não depende de $k$ ser pequeno? E se todos os testes tiverem coberturas diferentes ($k = n$)?"** *(Andrey Garcia / Igor)*
   > Testamos isso na **Mitigação 1** ($k = n = 320$, zero redundância) para $m \in \{40, 160, 640\}$. O acelerado ainda entrega **5,4× a 12,7×** de speedup porque mantém operações bit-a-bit em C ($\lceil m/w\rceil$) e avaliação preguiçosa nos dois heaps.

3. **"Por que o expoente empírico do acelerado deu $b = 0{,}90 < 1$, se a complexidade teórica tem $O(n\log n)$?"** *(Igor)*
   > Por dois efeitos finitos em $n \in [20, 320]$: o número de classes satura cedo em $k \le 24$, e o custo fixo de inicialização pesa proporcionalmente mais em $n = 20$, reduzindo a inclinação aparente na regressão log-log.

4. **"Por que o espaço auxiliar do acelerado é $O(n + m + k\lceil m/w\rceil)$ e não só $O(n+m)$?"** *(Andrey Garcia)*
   > No modelo RAM com palavra de $w$ bits, guardar uma máscara de $m$ bits por classe custa $k\lceil m/w\rceil$ palavras. No `MiniPedidos` ($m = 40 \le 64$), $\lceil m/w\rceil = 1$ e reduz-se a $O(n+m)$ — explicitar o termo mantém rigor quando $m \gg w$.

5. **"O limite $H(d)$ de Chvátal (1979) prova que o guloso é ótimo para APFDc?"** *(Andrey Garcia)*
   > Não. Ele vale para *Weighted Set Cover* (cobrir $U$ uma única vez com custo mínimo). Em priorização há reinícios sucessivos de cobertura e a métrica depende da detecção de defeitos, não só de linhas — logo Chvátal é inspiração heurística, avaliada empiricamente.

6. **"Os $p$-valores provam generalização para qualquer projeto real?"** *(Igor)*
   > Não, e deixamos isso explícito no Slide 14: como as 10 subamostras vêm do mesmo pool de 567 casos, o teste exato de permutação ($2^{10}=1024$) mede **consistência interna** no benchmark, não generalização universal.

7. **"Como reproduzimos o projeto ao vivo?"** *(Andrey Garcia)*
   > Em `projeto_priorizacao`: `py -m unittest discover -s tests -v` roda os 18 testes unitários (incluindo equivalência exata) e `py demo.py` demonstra ao vivo as 8 estratégias no `MiniPedidos`.
