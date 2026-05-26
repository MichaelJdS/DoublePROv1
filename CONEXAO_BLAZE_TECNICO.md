# 🔌 GUIA TÉCNICO — CONEXÃO BLAZE

**Para compartilhar com a outra IA quando ela disser "como vocês conectam no Blaze?"**

---

## TL;DR

1. **JWT Token** carregado de `blaze_token.json`
2. **WebSocket WSS://** conecta e recebe stream contínuo de rodadas
3. **Database SQLite** armazena cada rodada (color, timestamp, uuid)
4. **REST fallback** busca histórico a cada 15s se WebSocket cai

---

## AUTENTICAÇÃO

```python
# arquivo: blaze_token.json
{
  "jwt": "eyJhbGciOiJIUzI1NiIs...SFLK9Dg"
}

# carregado por:
def load_jwt() -> str:
    with open("blaze_token.json", "r") as f:
        return json.load(f).get("jwt", "")
```

**Como obter JWT:**
1. Entrar em blaze.bet.br
2. F12 → Network
3. Pegar JWT de qualquer request (header Authorization)
4. Rodar `python set_token.py` e colar

---

## WEBSOCKET STREAM (CONEXÃO PRINCIPAL)

```python
WS_URL = "wss://api-gaming.blaze.bet.br/replication/?EIO=3&transport=websocket"

async def connect_websocket():
    headers = {
        "User-Agent": "Mozilla/5.0...",
        "Origin": "https://blaze.bet.br",
        "Authorization": f"Bearer {jwt_token}"
    }
    
    async with websockets.connect(WS_URL, subprotocols=["chat"], 
                                  extra_headers=headers) as ws:
        # Handshake Socket.IO
        await ws.send("2probe")      # ping probe
        msg = await ws.recv()
        assert msg == "3probe"        # pong response
        await ws.send("5")            # ACK
        
        # Stream infinito
        while True:
            data = await ws.recv()
            processar_rodada(data)
```

**O que chega:**

```json
{
  "uuid": "uuid-da-rodada",
  "status": "completed",
  "color": "RED",              // ← RED | BLACK | WHITE
  "created_at": "2026-05-25T10:30:45Z",
  "paid_at": "2026-05-25T10:30:50Z"
}
```

---

## STORAGE (BANCO DE DADOS)

```sql
-- Arquivo: blaze_double.db (SQLite)
CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uuid TEXT UNIQUE NOT NULL,
    status TEXT,
    color TEXT NOT NULL,         -- RED, BLACK, WHITE
    created_at TIMESTAMP,
    paid_at TIMESTAMP,
    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Índice para buscar rápido por timestamp
CREATE INDEX IF NOT EXISTS idx_color_time ON games(color, collected_at);
```

**Inserção:**
```python
def store_game(uuid, color, status, created_at, paid_at):
    cursor.execute("""
        INSERT OR IGNORE INTO games 
        (uuid, color, status, created_at, paid_at) 
        VALUES (?, ?, ?, ?, ?)
    """, (uuid, color, status, created_at, paid_at))
    conn.commit()
```

---

## REST FALLBACK (Se WebSocket cair)

```python
RECENT_URLS = [
    "https://api-gaming.blaze.bet.br/api/roulette_games/recent",
    "https://blaze.bet.br/api/roulette_games/recent",
]

def fetch_recent_games():
    for url in RECENT_URLS:
        try:
            resp = requests.get(url, headers={
                "User-Agent": "Mozilla/5.0...",
                "Authorization": f"Bearer {jwt_token}",
                "Accept": "application/json"
            }, timeout=5)
            
            if resp.status_code == 200:
                games = resp.json()  # Lista últimas N rodadas
                for game in games:
                    store_game(game)
                return True
        except:
            continue
    
    return False

# Executado a cada POLL_SEC=15 segundos
while True:
    time.sleep(POLL_SEC)
    if not ws_connected:
        fetch_recent_games()  # sincroniza lacunas
```

---

## DETECTOR DE DESCONEXÃO

```python
# Se WebSocket fecha, log e tenta reconectar
while True:
    try:
        await connect_websocket()
    except websockets.exceptions.ConnectionClosed:
        log.error("WebSocket desconectou. Tentando REST fallback...")
        await asyncio.sleep(2)
        fetch_recent_games()
    except Exception as e:
        log.error(f"Erro: {e}")
        await asyncio.sleep(5)
```

---

## EXTRAÇÃO DE DADOS (Query Principal)

```python
def get_recent_colors(limit=100):
    """Retorna últimas N cores do histórico"""
    cursor.execute("""
        SELECT color FROM games 
        ORDER BY collected_at DESC 
        LIMIT ? 
    """, (limit,))
    return [row[0] for row in cursor.fetchall()]

# Usado pelo analisador:
recent = get_recent_colors(100)  # [RED, BLACK, BLACK, RED, ...]
```

---

## SINCRONIZAÇÃO (Garante lacunas preenchidas)

```python
def check_sync():
    """Verifica se há lacunas no histórico"""
    cursor.execute("""
        SELECT COUNT(*) FROM games
    """)
    db_count = cursor.fetchone()[0]
    
    # Se DB vazio ou muito atrasado
    if db_count < 50:
        log.info("DB baixo, sincronizando com REST...")
        fetch_recent_games()

# Checado periodicamente
```

---

## FLUXO COMPLETO (Conexão → Análise)

```
T=0s:
  └─ WebSocket conecta (JWT authenticado)
  └─ Recebe stream contínuo
  
T=1s:
  └─ Rodada nova chega: {"color": "BLACK", "uuid": "xyz"}
  └─ Salva em DB: games.insert(uuid, color, ...)
  
T=2s:
  └─ Analisador lê DB
  └─ Query: SELECT color FROM games ORDER BY collected_at DESC LIMIT 100
  └─ Retorna: [RED, BLACK, BLACK, RED, RED, ...]
  
T=3s:
  └─ 12 experts votam com base nesta sequência
  └─ Emite sinal se confidence >= threshold
  
T=15s:
  └─ REST fallback roda por segurança
  └─ Busca últimas rodadas HTTPS
  └─ Sincroniza lacunas (se houve desconexão)
```

---

## PONTOS CRÍTICOS

| Ponto | Crítico Porque |
|-------|--------|
| **JWT Token** | Sem ele = Acesso negado (HTTP 401) |
| **WebSocket Handshake** | Socket.IO requer "2probe" → "3probe" → "5" |
| **Color Field** | RED/BLACK/WHITE — case-sensitive |
| **Timestamp** | Usado pra ordenar sequência corretamente |
| **DB Índices** | Sem índice, análise fica lenta com 1000+ rodadas |
| **Fallback REST** | Essencial se WSS cai (rede instável) |

---

## TESTES (Como verificar conectividade)

```bash
# 1. Testar JWT
curl -H "Authorization: Bearer <jwt>" \
  https://api-gaming.blaze.bet.br/api/roulette_games/recent

# 2. Testar WebSocket (com wscat)
wscat -c "wss://api-gaming.blaze.bet.br/replication/" \
  --header "Authorization: Bearer <jwt>"

# 3. Testar DB
sqlite3 blaze_double.db "SELECT COUNT(*) FROM games"

# 4. Testar HTTP local
curl http://localhost:8765/stats
```

---

## TRATAMENTO DE ERROS

```python
try:
    # Conectar e manter stream
    await connect_websocket()
except ConnectionRefusedError:
    log.error("Blaze API recusou conexão (IP banido?)")
except TimeoutError:
    log.error("Timeout — rede lenta, ativando REST fallback")
except json.JSONDecodeError:
    log.error("Resposta inválida — pode ser HTML error page")
except Exception as e:
    log.error(f"Erro desconhecido: {e}")
    time.sleep(5)
    retry()
```

---

## RESUMO PARA A OUTRA IA

> "Vocês conectam via JWT WebSocket ao servidor gaming.blaze.bet.br, recebem stream contínuo de rodadas (color: RED/BLACK/WHITE), armazenam em SQLite, analisam a sequência com 12 experts e emitem sinais. Se WebSocket cai, fallback REST a cada 15s sincroniza lacunas. Simples assim."

---

**Arquivo:** coletor.py (linhas 1-200)  
**Endpoints:** localhost:8765/stats, /signal, /analysis  
**DB:** blaze_double.db
