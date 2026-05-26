# 🔥 RADIMI — BLAZE DOUBLE AI v3.2
## Guia Executivo para Explicar a Outra IA

---

## 📊 VISÃO GERAL DO SISTEMA

**Blaze Double AI** é um sistema integrado que coleta dados em tempo real do jogo **Double da Blaze**, analisa padrões através de múltiplos agentes de IA e emite sinais de entrada/saída.

```
┌─────────────────────────────────────────────────────────────────┐
│  BLAZE API (WebSocket + REST)                                   │
│  └─ Dados do Double em tempo real                               │
└────────────────┬────────────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────────────┐
│  COLETOR (coletor.py) — Porta 8765                              │
│  └─ Conecta via JWT + WebSocket WSS://                          │
│  └─ Armazena na DB (blaze_double.db)                            │
│  └─ Serve API HTTP (stats, analysis, signal, history)           │
└────────────────┬────────────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────────────┐
│  ANALISADOR (analisador.py) — Motor de IA PANTHEON              │
│  └─ 12 EXPERTS votando em paralelo                              │
│  └─ Fusion Dempster-Shafer                                      │
│  └─ Confidence Calibration + Proteção de Banca                  │
│  └─ Emite SINAIs (ENTER/EXIT)                                   │
└────────────────┬────────────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────────────┐
│  OTIMIZADOR (otimizador_estrategias.py) — Catálogo de Padrões   │
│  └─ Mine estratégias do histórico                               │
│  └─ Walk-forward validation                                      │
│  └─ Alimenta ExpertCatalog                                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔗 CONEXÃO COM BLAZE (PARTE MAIS IMPORTANTE)

### 1️⃣ AUTENTICAÇÃO
- **Arquivo**: `blaze_token.json`
- **Conteúdo**: JWT token (JSON Web Token)
- **Função**: Autoriza WebSocket e REST requests na API Blaze
- **Como obter**: Executar `python set_token.py` e inserir JWT do navegador

### 2️⃣ ENDPOINTS BLAZE UTILIZADOS

| URL | Tipo | Função |
|-----|------|--------|
| `wss://api-gaming.blaze.bet.br/replication/` | WebSocket | Stream ao vivo de rodadas |
| `https://api-gaming.blaze.bet.br/api/roulette_games/recent` | REST | Histórico recente (fallback) |
| `https://blaze.bet.br/api/roulette_games/recent` | REST | Histórico (mirror) |

### 3️⃣ FLUXO DE CONEXÃO

```python
# 1. Carregar JWT do arquivo
jwt_token = load_jwt()  # de blaze_token.json

# 2. Conectar WebSocket com headers
headers = {
    "Authorization": f"Bearer {jwt_token}",
    "User-Agent": "Mozilla/5.0...",
    "Origin": "https://blaze.bet.br"
}

# 3. Stream contínuo de mensagens
async def stream():
    async with websockets.connect(WS_URL, subprotocols=["chat"]) as ws:
        await ws.send("2probe")  # handshake
        msg = await ws.recv()
        if msg == "3probe":
            await ws.send("5")   # ACK
        
        # Loop infinito de dados
        while True:
            data = await ws.recv()
            processar_rodada(data)  # salvar na DB

# 4. Se WebSocket cair, fallback REST a cada 15 segundos
GET https://api-gaming.blaze.bet.br/api/roulette_games/recent
└─ Busca últimas N rodadas
└─ Sincroniza lacunas
```

### 4️⃣ ESTRUTURA DE DADOS (O que é coletado)

```json
{
  "uuid": "abc-123",
  "status": "completed",
  "color": "black",           // ← CRUCIAL: red/black/white (parity)
  "created_at": "2026-05-25T10:30:45Z",
  "paid_at": "2026-05-25T10:30:50Z"
}
```

**Armazenado na DB** (`blaze_double.db`):
```sql
CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY,
    uuid TEXT UNIQUE,
    status TEXT,
    color TEXT,
    created_at TIMESTAMP,
    paid_at TIMESTAMP,
    collected_at TIMESTAMP
);
```

---

## 🧠 MOTOR DE ANÁLISE (PANTHEON ENGINE)

### 12 EXPERTS VOTANDO

| # | Expert | Função | Fonte |
|----|--------|--------|-------|
| 1 | **Miner** | Mine padrões N-gram no histórico | Local |
| 2 | **Catalog** | Estratégias walk-forward validadas | Otimizador |
| 3 | **Markov** | Cadeia de Markov ordem 1/2/3 | Histórico |
| 4 | **Streak** | Reversão/continuação de sequências | Bayes profundo |
| 5 | **White Cycle** | Padrão pós-branca com hazard Poisson | Estatístico |
| 6 | **Momentum** | Desvio da distribuição esperada | Recente vs global |
| 7 | **Alternation** | Regime alternante detector | Adaptativo |
| 8 | **Volatility** | Compressão/explosão detectada | Histórico |
| 9 | **AntiDrift** | Bloqueia quando jogo está "frio" | Neural |
| 10 | **Sybil** | Análise espectral e entropia | Ordpy |
| 11 | **Chaos** | Detector de caos e bifurcação | Nonlinear |
| 12 | **Hermes** | Detector de mudança de regime | CUSUM/adaptive |

### COMO VOTAM

```
1. Cada expert analisa o histórico
   ↓
2. Retorna: (voto_RED/BLACK, confidence_0-1)
   ↓
3. Quorum Voting: mínimo 3 experts concordando
   ↓
4. Fusion Dempster-Shafer: combina evidências
   ↓
5. Threshold: confidence >= 0.74 ?
   ├─ SIM  → GERA SINAL (ENTER)
   └─ NÃO  → SILÊNCIO (aguarda próxima rodada)
   ↓
6. Output: {"signal": "ENTER", "color": "RED", "confidence": 0.78}
```

### PROTEÇÕES CONTRA PERDA

| Proteção | Acionador | Ação |
|----------|-----------|------|
| **Correlation Guard** | 2+ experts mesma fonte | Penaliza voto redundante |
| **Regime Shift Freeze** | Mudança de regime detectada | Pausa 8 rounds |
| **Threshold Adaptativo** | Perdas consecutivas | Aumenta threshold |
| **Banca Level** | Loss counter | NORMAL → ALERT → LOCKDOWN |
| **Anti-Drift Neural** | Performance degradação | Reajusta pesos dos experts |

---

## 🔄 FLUXO COMPLETO (Passo a Passo)

### INICIALIZAÇÃO (start.py)

```bash
python start.py
```

**O que acontece:**

1. **start.py** inicia 3 processos paralelos:
   - `coletor.py` (coleta de dados WebSocket)
   - `analisador.py` (motor de IA)
   - `otimizador_estrategias.py` (mining de padrões)

2. **Abre dashboard** no navegador
   - `blaze-dashboard.html` (visualização em tempo real)
   - `simulador.html` (backtesting)

### EM TEMPO REAL (Loop Principal)

```
T=0s:  Coletor recebe rodada nova via WebSocket
       └─ color: "BLACK"
       └─ uuid: "xyz-789"
       └─ Salva em DB

T=1s:  Analisador lê DB
       └─ Última sequência: [RED, RED, BLACK, BLACK, BLACK]
       └─ Calcula features dos 12 experts

T=1.5s: Votação
       └─ Miner:  "RED" (0.72)
       └─ Markov: "RED" (0.76)
       └─ Streak: "BLACK" (0.68)
       └─ ...
       └─ RESULTADO: RED ganha com 3+ votos + conf 0.76

T=2s:  Emite SINAL
       └─ {"signal": "ENTER", "color": "RED", "confidence": 0.76}
       └─ Salva em history
       └─ Envia Telegram (se notificador ativo)

T=3s:  Otimizador atualiza catálogo
       └─ Mine novas estratégias
       └─ Valida com walk-forward
       └─ Feedback ao ExpertCatalog
```

---

## 📡 API HTTP EXPOSTA (localhost:8765)

### GET /signal
Último sinal gerado:
```json
{
  "signal": "ENTER",
  "color": "RED",
  "confidence": 0.76,
  "threshold_used": 0.74,
  "timestamp": "2026-05-25T10:32:15Z",
  "experts_voting": ["miner", "markov", "titan"],
  "banca_level": "NORMAL"
}
```

### GET /analysis
Estado completo do motor:
```json
{
  "total_games": 245,
  "recent_colors": [BLACK, RED, RED, BLACK, WHITE, RED],
  "regime": "streak_black_short",
  "experts_confidence": {
    "miner": 0.72,
    "markov": 0.76,
    "catalog": 0.69,
    ...
  },
  "fusion_confidence": 0.76,
  "signal_ready": true
}
```

### GET /stats
Estatísticas básicas:
```json
{
  "total_games": 245,
  "reds": 123,
  "blacks": 110,
  "whites": 12,
  "recent_wins": 5,
  "recent_losses": 2,
  "current_streak": 5
}
```

### GET /history
Histórico de sinais:
```json
[
  {"signal": "ENTER", "color": "RED", "confidence": 0.76, "timestamp": "..."},
  {"signal": "EXIT", "color": "RED", "confidence": 0.65, "timestamp": "..."},
  ...
]
```

---

## ⚙️ CONFIGURAÇÃO INICIAL

### Passo 1: Instalar dependências
```bash
pip install -r requirements.txt
```

### Passo 2: Obter JWT do Blaze
```bash
python set_token.py
```

**Instrução:**
1. Abrir navegador → blaze.bet.br
2. Fazer login
3. Abrir DevTools (F12)
4. Network → Pegar JWT de qualquer request header
5. Colar no prompt do set_token.py

**Resultado:** `blaze_token.json` criado

### Passo 3: Opcional - Telegram
```bash
python set_token.py
```
(Pedir chave Groq e token Telegram Bot se quiser notificações)

### Passo 4: Iniciar sistema
```bash
python start.py
```

---

## 📊 DASHBOARD (blaze-dashboard.html)

Visualiza em tempo real:
- ✅ Última rodada coletada
- ✅ Sequência recente de cores
- ✅ Sinal atual (com confiança)
- ✅ Histograma de distribuição
- ✅ Status dos 12 experts
- ✅ Regime detectado
- ✅ Nível de proteção de banca
- ✅ Performance (win rate)

---

## 🛡️ PROTEÇÃO DE BANCA (Crucial!)

### Mecanismo de 3 Níveis

**NORMAL:**
- Funciona normalmente
- Threshold: 0.74 (padrão)
- Transitions on: 3 perdas consecutivas

**ALERT:**
- Threshold sobe para 0.78
- Silêncio de 15 rounds (não emite sinal)
- Regenera depois de 4 wins
- Transitions on: 5 perdas consecutivas

**LOCKDOWN:**
- Threshold sobe para 0.82
- Silêncio de 35 rounds (proteção agressiva)
- Só sai com: 4 wins em ALERT depois
- Transitions on: Recuperação via wins

### Proteção Anti-Drift
```python
# Se neural weights degradam:
if performance < threshold:
    recalibrate_weights()      # Aprende novo gradient
    reset_expert_votes()        # Reseta votação
```

---

## 🔐 SEGURANÇA

| Item | Proteção |
|------|----------|
| **JWT Token** | Armazenado localmente em `blaze_token.json` (NÃO commitar) |
| **DB** | SQLite local, sem comunicação externa |
| **Sensibilidade** | Sistema pensa em sinais, NÃO em R$ valores |
| **Rate Limit** | WebSocket mantém conexão viva; REST fallback a 15s |

---

## 📈 FLUXO DE APRENDIZADO

```
1. Coleta histórico inicial (últimas 100+ rodadas)
   ↓
2. Oracle Q-Learning calibra pesos de experts
   ↓
3. Inicia votação com pesos adaptativos
   ↓
4. Monitora performance (win rate)
   ↓
5. Se performance ↓ → recalibra weights
   ↓
6. Adapta threshold conforme banca_level
   ↓
7. Loop infinito até parar manualmente
```

---

## 🎯 RESUMO EXECUTIVO

| Aspecto | Resposta |
|---------|----------|
| **O que faz?** | Analisa Double da Blaze em tempo real com 12 IAs votando |
| **Como conecta Blaze?** | JWT WebSocket WSS:// + REST fallback + armazena DB |
| **Saída?** | Sinais ENTER/EXIT com confiança 0-1 e regime |
| **Proteção?** | Threshold adaptativo, banca 3-níveis, anti-drift neural |
| **API?** | HTTP localhost:8765 (stats, signal, analysis, history) |
| **Setup?** | 3 passos: install → set_token.py → start.py |

---

**Desenvolvido por:** Maico  
**Versão:** 3.2  
**Data:** 25/05/2026  
**Motor:** PANTHEON ENGINE (12 EXPERTS)
