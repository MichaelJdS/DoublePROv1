# 🎨 FLUXO VISUAL COMPLETO

Para a outra IA entender a orquestração toda.

---

## 1️⃣ INICIALIZAÇÃO

```
python start.py
    │
    ├─→ python coletor.py           [Porta 8765]
    │        └─ Conecta Blaze WSS
    │        └─ Armazena DB
    │        └─ Serve HTTP API
    │
    ├─→ python analisador.py         [Loop infinito]
    │        └─ Lê DB
    │        └─ Roda 12 experts
    │        └─ Emite sinais
    │
    ├─→ python otimizador_estrategias.py [Background --watch]
    │        └─ Mine padrões
    │        └─ Valida walk-forward
    │        └─ Alimenta Catalog
    │
    └─→ Abre navegador
             ├─ blaze-dashboard.html
             └─ simulador.html
```

---

## 2️⃣ COLETA EM TEMPO REAL

```
BLAZE API
   │ WebSocket (WSS)
   │ Dados: {"color": "RED", "uuid": "...", ...}
   │
   └─→ COLETOR (async)
        │
        ├─ Handshake Socket.IO
        │  ├─ Envia: "2probe"
        │  ├─ Recebe: "3probe"
        │  └─ Confirma: "5"
        │
        ├─ Loop infinito
        │  └─ Recebe data
        │  └─ Parse JSON
        │  └─ Validação
        │  └─ STORE em DB
        │
        └─ Se WSS cair
           └─ Fallback REST a cada 15s
           └─ GET /api/roulette_games/recent
           └─ Sincroniza gaps
```

---

## 3️⃣ ARMAZENAMENTO (DB)

```
SQLite: blaze_double.db

Tabela GAMES
┌────────────────────────────────────┐
│ id  │ uuid  │ color │ created_at   │
├─────┼───────┼───────┼──────────────┤
│ 1   │ abc-1 │ RED   │ 10:30:00     │
│ 2   │ def-2 │ BLACK │ 10:30:15     │
│ 3   │ ghi-3 │ RED   │ 10:30:30     │
│ 4   │ jkl-4 │ WHITE │ 10:30:45     │
│ 5   │ mno-5 │ BLACK │ 10:31:00     │
│ ... │ ...   │ ...   │ ...          │
└────────────────────────────────────┘

Índice: (color, collected_at)
```

---

## 4️⃣ ANÁLISE (Loop Principal)

```
ANALISADOR
   │
   T=0s  Lê DB
         Query: SELECT color FROM games 
                ORDER BY collected_at DESC LIMIT 100
         Retorna: [RED, BLACK, RED, RED, BLACK, ...]
         └─ Sequência de 100 cores
   │
   T=1s  Executar 12 experts em PARALELO
         │
         ├─→ Expert1 (Miner)      → voto, confiança
         ├─→ Expert2 (Catalog)    → voto, confiança
         ├─→ Expert3 (Markov)     → voto, confiança
         ├─→ Expert4 (Streak)     → voto, confiança
         ├─→ Expert5 (White)      → voto, confiança
         ├─→ Expert6 (Momentum)   → voto, confiança
         ├─→ Expert7 (Alternation) → voto, confiança
         ├─→ Expert8 (Volatility) → voto, confiança
         ├─→ Expert9 (AntiDrift)  → voto, confiança
         ├─→ Expert10 (Sybil)     → voto, confiança
         ├─→ Expert11 (Chaos)     → voto, confiança
         └─→ Expert12 (Hermes)    → voto, confiança
   │
   T=2s  Oracle aplica PESOS
         └─ weight[expert] = oracle.get_weight(expert)
         └─ Experts que acertaram ganham peso
   │
   T=3s  VOTAÇÃO
         │
         RED:   [3 experts concordando]
         BLACK: [2 experts concordando]
         
         Quorum = 3+ concordando? SIM (RED)
   │
   T=4s  CORRELATION GUARD
         │
         Verifica redundância:
         ├─ Experts pattern [Miner, Titan, Atlas]
         │  └─ Quantos votaram RED? 2
         │  └─ Penaliza? SIM (-20% confiança)
         │
         └─ RED confiança: 0.78 → 0.62
   │
   T=5s  THRESHOLD CHECK
         │
         Confidence RED = 0.62
         Threshold atual = 0.74 (NORMAL level)
         0.62 < 0.74?
         └─ SIM → SILÊNCIO (não emite sinal)
   │
   T=6s  Resultado para próxima rodada:
         └─ NADA EMITIDO
```

---

## 5️⃣ CENÁRIO: SINAL EMITIDO

```
[Mesma sequência de análise, MAS resultado diferente]

Expert votes:
├─ RED: Miner (0.82), Markov (0.76), Catalog (0.79)
└─ BLACK: Alternation (0.65), Volatility (0.68)

Quorum: 3+ RED → SIM

Correlation Guard:
└─ Pattern group tem 2 (Miner, Catalog)
└─ Penaliza: 0.78 × 0.9 = 0.70

Threshold Check:
├─ Confidence: 0.78
├─ Threshold: 0.74
└─ 0.78 >= 0.74? SIM ✅

SINAL EMITIDO:
```json
{
  "signal": "ENTER",
  "color": "RED",
  "confidence": 0.78,
  "experts_voting": ["miner", "markov", "catalog"],
  "threshold_used": 0.74,
  "banca_level": "NORMAL",
  "timestamp": "2026-05-25T10:32:15Z"
}
```

---

## 6️⃣ PROTEÇÃO: BANCA LEVELS

```
STATUS: NORMAL
├─ Threshold: 0.74
├─ Pode emitir sinais livremente
└─ Transição: 3 perdas consecutivas → ALERT

         ↓

STATUS: ALERT
├─ Threshold: 0.78 (+0.04)
├─ Silêncio: 15 rounds (não emite)
├─ Recovery: 4 wins tira para NORMAL
└─ Transição: 5 perdas consecutivas → LOCKDOWN

         ↓

STATUS: LOCKDOWN
├─ Threshold: 0.82 (+0.08)
├─ Silêncio: 35 rounds (proteção máxima)
├─ Recovery: 4 wins em ALERT depois volta
└─ Max stay: até recuperação
```

---

## 7️⃣ REGIME-SHIFT FREEZE

```
Hermes detecta mudança de regime
         │
         └─ CUSUM > threshold
         └─ Padrão estatístico mudou
         │
         ACIONADO:
         ├─ Pausa 8 rounds
         ├─ Não emite sinal
         ├─ Recolhe dados novo regime
         └─ Volta ao normal após 8 rounds
```

---

## 8️⃣ ANTI-DRIFT NEURAL

```
Monitor performance:
├─ Win rate últimas 20: 42%
├─ Expected: 55%
└─ Delta: -13%

ACIONADO:
├─ Recalibra neural weights
├─ gradient = (0.55 - 0.42) × learning_rate
├─ pesos += gradient
├─ Aumenta threshold temporariamente
└─ Bloqueia sinais fracos
```

---

## 9️⃣ CONSULTAS API (localhost:8765)

```
GET /signal
─────────────
Último sinal emitido (ou NULL se silêncio)

GET /analysis
──────────────
Estado completo do motor:
- regime detectado
- confidence de cada expert
- fusion_confidence
- signal_ready (bool)

GET /stats
──────────
Totais:
- total_games
- reds, blacks, whites
- recent_win_rate
- current_streak

GET /history
────────────
Array de últimos sinais (últimas 50)

GET /leviathan_meta
────────────────────
Metadados do motor:
- version
- experts_active
- regime_shift_freeze_until
- banca_level
- threshold_current
```

---

## 🔟 DASHBOARD (blaze-dashboard.html)

Visualiza em tempo real:

```
┌──────────────────────────────────────────┐
│ BLAZE DOUBLE AI v3.2 — DASHBOARD         │
├──────────────────────────────────────────┤
│                                          │
│ Status: RODANDO                          │
│ Últimas cores: RED BLACK RED RED BLACK   │
│ Total jogos: 245                         │
│                                          │
│ Sinal Atual: [ENTER] RED conf: 0.78      │
│ Banca Level: NORMAL                      │
│ Regime: streak_black_short                │
│                                          │
│ Experts:                                 │
│ ✅ Miner       0.82                      │
│ ✅ Markov      0.76                      │
│ ✅ Catalog     0.79                      │
│ ❌ Alternation 0.65                      │
│ ...                                      │
│                                          │
│ Performance: Win 65% | Loss 35%          │
│                                          │
└──────────────────────────────────────────┘
```

---

## 1️⃣1️⃣ OTIMIZADOR (Background)

```
Otimizador Strategy Mining
         │
         T=0  Lê histórico completo
              │
              └─ Extrai padrões walk-forward
         │
         T=5  Valida cada padrão
              │
              └─ Teste em período holdout
              └─ Calcula win%, drawdown
         │
         T=10 Ranking por performance
              │
              └─ Top 100 estratégias
              └─ Salva em JSON
         │
         T=15 Feedback ao Catalog Expert
              │
              └─ Alimenta com top estratégias
         │
         Loop infinito (--watch)
```

---

## 1️⃣2️⃣ CICLO COMPLETO (1 rodada)

```
T=0s:    Blaze: nova rodada "BLACK"
         └─ Coletor recebe WSS
         └─ Salva DB

T=1s:    Analisador lê DB (últimas 100)
         └─ [RED, BLACK, RED, RED, BLACK]

T=2s:    12 experts votam paralelo
         └─ RED: 4 votos (Miner, Markov, Catalog, Sybil)
         └─ BLACK: 2 votos (Alternation, Chaos)

T=3s:    Oracle pesa + Correlation Guard
         └─ RED confiança: 0.76

T=4s:    Threshold check
         └─ 0.76 >= 0.74? SIM

T=5s:    SINAL EMITIDO
         └─ {"signal": "ENTER", "color": "RED", ...}
         └─ Telegram enviado (se ativado)

T=6s:    Dashboard atualizado
         └─ API /signal retorna novo sinal
         └─ HTML renderiza

T=7s:    Otimizador roda validação
         └─ Atualiza catálogo

T=8s:    [AGUARDA próxima rodada]
         └─ Blaze: nova rodada chega
         └─ Loop reinicia
```

---

## 🎯 ESTRUTURA RESUMIDA

```
                 BLAZE
                   │
        ┌──────────┴──────────┐
        │                     │
    WebSocket            REST API
        │                     │
        └──────────┬──────────┘
                   │
              COLETOR
             │  │  │
             │  │  └─ HTTP Server (8765)
             │  └──── Database
             └─────── Validation

                   DB
                   │
              ANALISADOR
             ├─ 12 Experts
             ├─ Oracle Weights
             ├─ Votação
             ├─ Fusion D-S
             ├─ Threshold
             ├─ Banca Level
             ├─ Regime Freeze
             └─ Anti-Drift

                 SINAL
                   │
        ┌──────────┼──────────┐
        │          │          │
    Dashboard   Telegram    History
```

---

**Arquivo principal:** `pantheon_engine.py`  
**Ciclo:** ~2-3 segundos por rodada  
**Experts:** 12 em paralelo  
**Output:** Signal ENTER/EXIT ou SILÊNCIO
