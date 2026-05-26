# ⚡ CHEAT SHEET — 2 MINUTOS

## 🔗 COMO CONECTA AO BLAZE

```
JWT Token (blaze_token.json)
    ↓
WebSocket WSS:// (stream contínuo)
    ↓
SQLite DB (armazena cada rodada)
    ↓
REST Fallback (a cada 15s se cair)
```

---

## 📨 O QUE RECEBE

```json
{
  "uuid": "...",
  "color": "RED",      // RED | BLACK | WHITE
  "status": "completed",
  "created_at": "2026-05-25T10:30:45Z"
}
```

---

## 📊 O QUE EMITE

```json
{
  "signal": "ENTER",           // ENTER | EXIT
  "color": "RED",              // qual cor apostar
  "confidence": 0.78,          // 0-1 (0.74+ = sinal)
  "banca_level": "NORMAL"      // NORMAL | ALERT | LOCKDOWN
}
```

---

## 🧠 COMO FUNCIONA

| Passo | O Quê |
|-------|-------|
| 1 | Coletor recebe stream WebSocket |
| 2 | Salva última sequência em DB (~100 rodadas) |
| 3 | Analisador lê DB e chama 12 experts |
| 4 | Experts votam (Miner, Markov, Catalog, Chaos, Oracle, etc) |
| 5 | Quorum: mín 3 concordando + confidence >= 0.74 |
| 6 | Emite sinal ENTER (ou silêncio) |
| 7 | Próxima rodada volta ao passo 1 |

---

## 🤖 OS 12 EXPERTS

1. **Miner** — Mine padrões N-gram
2. **Catalog** — Estratégias validadas
3. **Markov** — Cadeia de Markov ordem 1-3
4. **Streak** — Continuação/reversão
5. **White** — Ciclo pós-branca
6. **Momentum** — Desvio distribuição
7. **Alternation** — Regime alternante
8. **Volatility** — Compressão/explosão
9. **AntiDrift** — Bloqueia quando "frio"
10. **Sybil** — Espectral/entropia
11. **Chaos** — Bifurcação detectada
12. **Hermes** — Mudança regime

---

## 🛡️ PROTEÇÕES

| Proteção | Acionada Quando |
|----------|-----------------|
| Correlation Guard | 2+ experts mesma fonte |
| Regime Freeze | Mudança detectada (8 rounds silêncio) |
| Threshold Adaptativo | Perdas + 0.025 cada |
| Banca 3-Níveis | Normal → Alert (3 perdas) → Lockdown (5 perdas) |
| Anti-Drift | Performance cai retraina |

---

## 📡 API (localhost:8765)

```
GET /signal         → Último sinal
GET /analysis       → Estado motor
GET /stats          → Totais e distribuição
GET /history        → Histórico sinais
GET /strategy_ranking → Padrões mining
```

---

## 🚀 SETUP (3 COMANDOS)

```bash
pip install -r requirements.txt
python set_token.py              # Cole JWT do Blaze
python start.py                  # Inicia coletor + analisador + otimizador
```

---

## ⚙️ ARQUIVOS CHAVE

| Arquivo | Função |
|---------|--------|
| `coletor.py` | Conecta Blaze, armazena DB |
| `analisador.py` | Motor 12 experts, votação |
| `pantheon_engine.py` | Orquestrador ensemble |
| `blaze_token.json` | JWT autenticação |
| `blaze_double.db` | Histórico SQLite |
| `agents/` | 12 experts independentes |

---

## 🔐 AUTENTICAÇÃO

- **JWT Token:** Bearer token obtido do navegador Blaze
- **Armazenado:** `blaze_token.json` (NÃO commitar)
- **Usado em:** Header Authorization de todos requests

---

## ⚠️ PONTOS CRÍTICOS

✅ JWT sempre atualizado (expira ~24h)  
✅ WebSocket se reconecta automaticamente  
✅ DB sincroniza gaps via REST fallback  
✅ Threshold sobe quando perde (proteção)  
✅ Banca lockdown silencia 35 rounds se perde muito  

---

## 🎯 RESUMÃO

**Sistema coleta Double Blaze em tempo real via JWT WebSocket, armazena em DB, roda análise com 12 IAs votando, emite sinal se 3+ concordam com confiança 0.74+, protege banca com 3 níveis de alerta.**

---

Feito. Pode compartilhar com a outra IA direto. 👍
