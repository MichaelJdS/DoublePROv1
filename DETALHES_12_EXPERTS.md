# 🧬 DETALHES DOS 12 EXPERTS (Agents)

Para a outra IA entender como cada análise funciona por trás.

---

## ESTRUTURA

```
agents/
├── agent_sybil.py   ← Expert Sybil (espectral)
├── agent_chaos.py   ← Expert Chaos (bifurcação)
├── agent_hermes.py  ← Expert Hermes (mudança regime)
├── agent_oracle.py  ← Oracle Q-Learning (pesos adaptativos)
├── agent_atlas.py   ← Expert Atlas (árvore padrões)
└── agent_titan.py   ← Expert Titan (pattern discovery)

+ em analisador.py:
├── expert_miner      ← Mine N-grams locais
├── expert_catalog    ← Estratégias validadas
├── expert_markov     ← Cadeia Markov
├── expert_streak     ← Streaks e reversão
├── expert_white_cycle ← Ciclo branca
├── expert_momentum   ← Momentum/desvio
├── expert_alternation ← Regime alternante
├── expert_volatility ← Volatilidade
└── expert_antidrift  ← Anti-drift neural
```

---

## 🔴 EXPERT 1: MINER (Minerador Local)

**Arquivo:** `analisador.py`

**O que faz:**
- Mine padrões N-gram (2-grams, 3-grams, 4-grams) do histórico
- Procura sequências que se repetem
- Exemplo: [RED, RED, BLACK] → foi visto X vezes na história

**Como vota:**
```python
def expert_miner(colors):
    # colors = [RED, BLACK, RED, RED, BLACK, ...]
    
    # Extrai N-grams
    pairs = [colors[i:i+2] for i in range(len(colors)-1)]  # 2-grams
    
    # Conta frequências
    freq = Counter(pairs)
    
    # Último par: [RED, BLACK]
    last_pair = colors[-2:]
    
    # Próxima cor mais comum após este padrão?
    next_after = count_next_color(last_pair, history)
    
    # Retorna voto
    return next_after, confidence
```

**Exemplo real:**
```
Histórico: RED, BLACK, RED, RED, BLACK, RED, BLACK, ...
Mining: padrão [RED, BLACK] foi seguido por RED em 7/10 vezes
Última: [RED, BLACK]
Voto: RED com 0.70 confiança
```

---

## 🗂️ EXPERT 2: CATALOG (Catálogo Validado)

**Arquivo:** `analisador.py`

**O que faz:**
- Usa estratégias mineradas e validadas pelo otimizador
- Cada estratégia tem histórico de performance (win%)
- Seleciona estratégia mais relevante para o estado atual

**Fluxo:**
```
Otimizador (background)
    ↓
Mine estratégias walk-forward
    ↓
Valida em período de teste
    ↓
Salva em "GLOBAL_CATALOG_STRATS"
    ↓
Catalog Expert lê + vota
```

**Exemplo:**
```json
{
  "strategy_001": {
    "pattern": [RED, RED, BLACK],
    "next_prediction": "RED",
    "win_rate": 0.68,
    "last_used": "2026-05-25T10:30:00Z"
  }
}
```

---

## 🔗 EXPERT 3: MARKOV (Cadeia de Markov)

**Arquivo:** `analisador.py`

**O que faz:**
- Modela como cores transitam uma pra outra
- Ordem 1: P(X[t] | X[t-1])
- Ordem 2: P(X[t] | X[t-1], X[t-2])
- Ordem 3: P(X[t] | X[t-1], X[t-2], X[t-3])

**Matriz de transição (Ordem 1):**
```
       RED  BLACK  WHITE
RED    0.3  0.6    0.1
BLACK  0.5  0.2    0.3
WHITE  0.4  0.4    0.2
```

**Como vota:**
```python
def expert_markov(colors):
    # Últimas cores: [..., BLACK]
    last_color = colors[-1]
    
    # Probabilidade de RED após BLACK?
    p_red_after_black = matrix[BLACK][RED]  # 0.5
    
    # Voto: RED, confiança 0.5
    return "RED", 0.5
```

---

## 📊 EXPERT 4: STREAK (Reversão de Sequências)

**Arquivo:** `analisador.py`

**O que faz:**
- Detecta streaks (sequências mesma cor)
- Exemplo: RED, RED, RED, RED (streak 4)
- Usa Bayes pra prever reversão vs continuação

**Lógica:**
```
Se streak RED com tamanho 4:
   P(reversão) = 1 - P(continua)
   P(continua) = modelo_histórico_streak_length(4)
   
   Exemplo: streaks RED de tamanho 4 foram seguidos por
   - BLACK em 70% dos casos
   - RED em 30% dos casos
   
   → Voto: BLACK com 0.70
```

---

## ⚪ EXPERT 5: WHITE_CYCLE (Ciclo Branca)

**Arquivo:** `analisador.py`

**O que faz:**
- Detecta comportamento pós-branca
- Estatisticamente, após WHITE há padrões previsíveis
- Usa Poisson hazard pra modelar tempo até próxima WHITE

**Exemplo:**
```
Se WHITE apareceu:
   Proximo branca em: ~8 rodadas (modelo Poisson)
   Padrão pós-branca: RED mais provável
   
   → Voto: RED com 0.65
```

---

## 📈 EXPERT 6: MOMENTUM (Desvio de Distribuição)

**Arquivo:** `analisador.py`

**O que faz:**
- Compara distribuição recente vs histórico global
- Se RED apareceu 70% nas últimas 20, mas é 50% global
- Interpreta como "momentum RED"

**Fórmula:**
```
recent_ratio[RED] = 0.70
global_ratio[RED] = 0.50
deviation = 0.70 - 0.50 = +0.20

Se deviation > threshold:
   → Continue com RED (momentum), confiança 0.68
```

---

## 🔄 EXPERT 7: ALTERNATION (Regime Alternante)

**Arquivo:** `analisador.py`

**O que faz:**
- Detecta se sequência está alternando (RED, BLACK, RED, BLACK)
- Adaptativo: ajusta expectativa conforme vê
- Exemplo: 5 cores alternadas → próximo deve ser oposto

**Lógica:**
```
cores = [RED, BLACK, RED, BLACK, RED, ...]
alternation_ratio = 4/5 = 0.80 (muito alternado)

Se ratio > 0.75:
   → Próximo deve ser oposto do último
   → Último é RED
   → Voto: BLACK com 0.76
```

---

## ⚡ EXPERT 8: VOLATILITY (Volatilidade)

**Arquivo:** `analisador.py`

**O que faz:**
- Detecta períodos de compressão ou explosão
- Compressão: sequência previsível, baixa variação
- Explosão: sequência caótica, alta variação

**Detecção:**
```
volatility = std(últimas_100_cores)

Se volatility BAIXA:
   → Sequência comprimida (padrões fortes)
   → Confia mais em sinais
   → confidence *= 1.1

Se volatility ALTA:
   → Sequência caótica (padrões fracos)
   → Reduz confiança
   → confidence *= 0.7
```

---

## 🛡️ EXPERT 9: ANTIDRIFT (Anti-Drift Neural)

**Arquivo:** `analisador.py`

**O que faz:**
- Detecta quando performance do sistema degrada
- "Jogo está frio" = sinais não estão funcionando
- Bloqueia sinais se detecção alta

**Mecanismo:**
```
win_rate_recent = 0.42  (últimas 20 sinais)
expected_win_rate = 0.55

Se win_rate cai demais:
   → Sistema em "drift"
   → Aumenta threshold (0.74 → 0.80)
   → Bloqueia sinais fracos
   
Neural weights recalibram:
   gradient = (expected - actual) * learning_rate
   pesos += gradient
```

---

## 🌊 EXPERT 10: SYBIL (Espectral/Entropia)

**Arquivo:** `agents/agent_sybil.py`

**O que faz:**
- Análise espectral da sequência
- Usa biblioteca `ordpy` para entropia ordinal
- Detecta ordem/caos na sequência

**Exemplo:**
```
from ordpy import entropy_permutation

colors_encoded = [0 if c=='RED' else 1 for c in colors]
ent = entropy_permutation(colors_encoded, order=3)

Se ent BAIXA:
   → Sequência ordenada (previsível)
   → Confia em padrões
   
Se ent ALTA:
   → Sequência aleatória (caótica)
   → Reduz confiança
```

---

## 🌪️ EXPERT 11: CHAOS (Bifurcação/Caos)

**Arquivo:** `agents/agent_chaos.py`

**O que faz:**
- Detecta bifurcação em sistemas dinâmicos
- Analisa Lyapunov exponent
- Identifica quando sistema muda de comportamento

**Conceito:**
```
Se duas sequências muito similares
   divergem depois de alguns passos
   → Sistema em bifurcação
   → Próximo regime pode ser diferente

Reduz confiança e sugere pausa
```

---

## 🔮 EXPERT 12: HERMES (Mudança de Regime)

**Arquivo:** `agents/agent_hermes.py`

**O que faz:**
- Detector de mudança de regime CUSUM (Cumulative Sum)
- Identifica quando o padrão estatístico muda
- Acionador de Regime-Shift Freeze

**Algoritmo CUSUM:**
```python
cusum_pos = 0
cusum_neg = 0
threshold = 5

for color in colors:
    diff = 1 if color == RED else -1
    
    cusum_pos = max(0, cusum_pos + diff)
    cusum_neg = max(0, cusum_neg - diff)
    
    if cusum_pos > threshold:
        → Mudança detectada para RED
        → CONGELAMENTO 8 rounds
```

---

## 🧠 ORACLE (Sistema de Pesos Adaptativos)

**Arquivo:** `agents/agent_oracle.py`

**O que faz:**
- Aprende peso de cada expert com Q-Learning
- Expert A vota RED → confiança 0.9 → resultado RED
  - Oracle aumenta peso de A
- Expert B vota RED → confiança 0.8 → resultado BLACK
  - Oracle diminui peso de B

**Fórmula:**
```
reward = 1 if expert_correct else 0
weight[expert] += learning_rate * (reward - predicted_reward)

# Assim, experts que acertam mais ganham mais voto
```

---

## 🌳 ATLAS (Árvore de Padrões)

**Arquivo:** `agents/agent_atlas.py`

**O que faz:**
- Constrói árvore de decisão dos padrões
- Cada nó é uma cor, cada ramo é próxima cor
- Encontra caminhos mais freqüentes

**Exemplo:**
```
       ROOT
      /    \
    RED     BLACK
    / \      / \
  R   B    R   B
 0.6 0.4  0.5 0.5
```

---

## 🗻 TITAN (Pattern Discovery)

**Arquivo:** `agents/agent_titan.py`

**O que faz:**
- Descobre padrões complexos (mais de 4-grams)
- Integra com ATLAS (árvore)
- Encontra "super-padrões"

---

## 🎯 VOTAÇÃO FINAL (Como se combinam)

```python
votes = []

for expert in EXPERTS_12:
    voto, confiança = expert(colors)
    weight = oracle.get_weight(expert)
    
    weighted_confidence = confiança * weight
    votes.append((expert, voto, weighted_confidence))

# Quorum: mínimo 3 concordando
concordância = votes.count("RED")

if concordância >= 3:
    média = mean([c for v,c in votes if v == "RED"])
    
    if média >= THRESHOLD:
        SINAL = "ENTER RED"
    else:
        SINAL = "SILÊNCIO"
```

---

## 🔐 CORRELATION GUARD

Para evitar redundância (2+ experts mesma fonte):

```python
CORRELATION_GROUPS = {
    "pattern":     [Miner, Titan, Atlas],
    "statistical": [Markov, Streak, Alternation],
    "spectral":    [Sybil, Chaos],
    "contextual":  [Momentum, Volatility],
    "protective":  [AntiDrift, Hermes],
    "catalog":     [Catalog, White],
}

# Se 2+ do mesmo grupo votam igual → penaliza
if consensus_same_group > 1:
    weighted_confidence *= 0.8
```

---

## 📊 RESUMO DE DECISÃO

```
1. Cada expert vota em paralelo
2. Oracle calibra peso
3. Correlation Guard penaliza redundância
4. Quorum: mín 3 concordando
5. Threshold: confidence >= 0.74
6. Regime Freeze: pausa 8 rounds se mudança detectada
7. Banca Level: ajusta threshold conforme nível
8. Output: SIGNAL ou SILÊNCIO
```

---

**Código:** `/agents/` + `analisador.py`  
**Orquestrador:** `pantheon_engine.py`  
**Total experts:** 12  
**Votação:** Quorum + Dempster-Shafer Fusion
