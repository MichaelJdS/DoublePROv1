# data_fetcher.py — Blaze Double Real-Time Fetcher
# Baseado em CONEXAO_BLAZE_TECNICO.md
#
# Arquitetura:
#   1. WebSocket raw (WSS) com handshake Engine.IO manual
#   2. REST fallback a cada 15s (ou se WS cair)
#   3. JWT Bearer auth em tudo
#   4. Color: "RED" | "BLACK" | "WHITE"  →  converte para 1 | 2 | 0

import json
import logging
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
import websocket  # websocket-client

logger = logging.getLogger(__name__)

# ── Endpoints (doc: CONEXAO_BLAZE_TECNICO.md) ───────────────────────────────
WS_URL    = "wss://api-v2.blaze.com/replication/?EIO=3&transport=websocket"
REST_URLS = [
    "https://blaze.com/api/roulette_games/recent",
    "https://blaze.com/api/roulette_games/recent",
]

# ── Color mapping (Blaze usa strings) ───────────────────────────────────────
COLOR_MAP  = {"RED": 1, "BLACK": 2, "WHITE": 0}
COLOR_NAME = {0: "BRANCO", 1: "VERMELHO", 2: "PRETO"}

# ── Base HTTP headers ────────────────────────────────────────────────────────
BASE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/125.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "pt-BR,pt;q=0.9",
    "Origin": "https://blaze.com",
    "Referer": "https://blaze.com/pt/games/double",
}


def _load_config() -> dict:
    path = Path(__file__).parent / "config.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


class BlazeRealTimeFetcher:
    """
    Fetcher real-time para Blaze Double.

    Primário  : WebSocket WSS raw (handshake Engine.IO EIO=3)
    Secundário: REST polling a cada 15s (fallback ou sincronização)
    Auth      : JWT Bearer em headers
    """

    POLL_INTERVAL = 15   # segundos entre pollings REST (conforme doc)
    WS_PING_INTERVAL = 25  # keepalive ping ao servidor

    def __init__(self, db_path: str, jwt: str = "", poll_interval: int = 15):
        self.db_path       = db_path
        self.jwt           = jwt
        self.poll_interval = poll_interval

        # Estado interno
        self._running       = False
        self._ws_connected  = False
        self._new_count     = 0
        self._fetch_count   = 0
        self._last_fetch_ts = ""
        self._last_error    = ""
        self._lock          = threading.Lock()

        self._last_round_id = self._load_last_round_id()

        # Estado da rodada atual (atualizado via WS ou REST)
        self.current_game: dict = {
            "status":     "waiting",   # waiting | rolling | completed
            "color":      None,        # 0/1/2
            "color_name": "",
            "roll":       None,
            "uuid":       None,
            "updated_at": "",
        }

        # Threads
        self._ws_thread:   threading.Thread | None = None
        self._rest_thread: threading.Thread | None = None
        self._ws_app:      websocket.WebSocketApp | None = None

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _http_headers(self) -> dict:
        h = dict(BASE_HEADERS)
        if self.jwt:
            h["Authorization"] = f"Bearer {self.jwt}"
        return h

    def _ws_headers(self) -> dict:
        """websocket-client usa dict para extra_headers."""
        hdrs = {
            "User-Agent": BASE_HEADERS["User-Agent"],
            "Origin": "https://blaze.com",
        }
        if self.jwt:
            hdrs["Authorization"] = f"Bearer {self.jwt}"
        return hdrs

    def _load_last_round_id(self) -> str:
        try:
            with sqlite3.connect(self.db_path, check_same_thread=False) as c:
                row = c.execute(
                    "SELECT round_id FROM results_raw ORDER BY id DESC LIMIT 1"
                ).fetchone()
                return row[0] if row else ""
        except Exception:
            return ""

    # ── DB Save ───────────────────────────────────────────────────────────────

    def _parse_color(self, raw) -> int | None:
        """Converte 'RED'/'BLACK'/'WHITE' ou 0/1/2 → int."""
        if isinstance(raw, str):
            return COLOR_MAP.get(raw.upper().strip())
        if isinstance(raw, int) and raw in (0, 1, 2):
            return raw
        return None

    def _save_game(self, game: dict) -> bool:
        """
        Persiste uma rodada no banco.
        Retorna True se foi inserida como nova.
        """
        uuid = str(game.get("uuid") or game.get("id") or "").strip()
        if not uuid:
            return False

        status = str(game.get("status", "")).lower()
        color_raw = game.get("color")
        color = self._parse_color(color_raw)
        roll = game.get("roll", 0) or 0
        created_at = game.get("created_at") or datetime.now(timezone.utc).isoformat()

        # Atualiza estado ao vivo sempre
        self.current_game = {
            "status":     status,
            "color":      color if status == "completed" else None,
            "color_name": COLOR_NAME.get(color, "") if status == "completed" else "",
            "roll":       roll,
            "uuid":       uuid,
            "updated_at": datetime.now().strftime("%H:%M:%S"),
        }

        # Só persiste rodadas finalizadas com cor válida
        if status not in ("completed", "complete") or color is None:
            return False

        source = "live_ws" if self._ws_connected else "live_rest"
        now    = datetime.now(timezone.utc).isoformat()

        with self._lock:
            with sqlite3.connect(self.db_path, check_same_thread=False) as conn:
                exists = conn.execute(
                    "SELECT 1 FROM results_raw WHERE round_id = ?", (uuid,)
                ).fetchone()

                if not exists:
                    conn.execute(
                        """INSERT INTO results_raw
                           (round_id, color, roll, created_at, imported_at, source)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (uuid, color, roll, created_at, now, source),
                    )
                    conn.commit()
                    self._last_round_id = uuid
                    logger.info(
                        f"[Blaze] ✅ Novo giro via {source}: "
                        f"{COLOR_NAME.get(color,'?')} (roll={roll})"
                    )
                    return True

        return False

    def _save_batch(self, games: list) -> int:
        """Persiste lista de rodadas e retorna quantidade de novas."""
        count = 0
        for g in games:
            if isinstance(g, dict):
                if self._save_game(g):
                    count += 1
        if count:
            self._new_count += count
        return count

    # ── WebSocket ─────────────────────────────────────────────────────────────

    def _on_ws_open(self, ws):
        """
        Handshake Engine.IO v3 (EIO=3):
          → enviar "2probe"
          ← receber "3probe"
          → enviar "5" (ACK/upgrade)
        """
        logger.info("[WS] Conexão aberta — executando handshake EIO=3")
        try:
            ws.send("2probe")
        except Exception as e:
            logger.error(f"[WS] Erro no handshake: {e}")

    def _on_ws_message(self, ws, raw: str):
        """Processa mensagens do stream Engine.IO."""
        try:
            # ── Handshake ──
            if raw == "3probe":
                logger.info("[WS] Handshake OK — enviando ACK '5'")
                ws.send("5")
                self._ws_connected = True
                self._last_error   = ""
                logger.info("[WS] ⚡ CONECTADO — stream ao vivo ativo!")
                return

            if raw.startswith("0"):
                # Engine.IO open packet (contém session info)
                return

            if raw == "40":
                # Socket.IO connect confirmation
                sub_msg = '423["cmd", {"id":"subscribe", "payload":{"room":"double_v2"}}]'
                ws.send(sub_msg)
                logger.info(f"[WS] Enviado sub: {sub_msg}")
                return

            if raw in ("3", "pong"):
                return

            # ── Mensagens de dados (prefixo "42" = Socket.IO event) ──
            if raw.startswith("42"):
                idx = raw.find('[')
                if idx != -1:
                    payload_str = raw[idx:]
                else:
                    return
            else:
                return

            # Parse JSON do payload
            try:
                payload = json.loads(payload_str)
            except json.JSONDecodeError:
                return

            if isinstance(payload, list) and len(payload) >= 2:
                event_name = str(payload[0])
                data = payload[1]
            else:
                return

            logger.debug(f"[WS] event='{event_name}' data={str(data)[:120]}")

            # Processar dados de jogo
            if isinstance(data, dict):
                self._save_game(data)
                self._fetch_count += 1
                self._last_fetch_ts = datetime.now().strftime("%H:%M:%S")

            elif isinstance(data, list):
                self._save_batch(data)
                self._fetch_count += len(data)
                self._last_fetch_ts = datetime.now().strftime("%H:%M:%S")

        except Exception as e:
            logger.error(f"[WS] Erro ao processar mensagem: {e} | raw={raw[:80]}")

    def _on_ws_error(self, ws, error):
        self._ws_connected = False
        self._last_error   = f"WS: {str(error)[:80]}"
        logger.warning(f"[WS] Erro: {error}")

    def _on_ws_close(self, ws, code, msg):
        self._ws_connected = False
        logger.info(f"[WS] Fechado — code={code} msg={msg}")

    def _ws_loop(self):
        """Loop de conexão WebSocket com reconnect automático."""
        backoff = 3
        logger.info("[WS] Thread iniciada")

        while self._running:
            logger.info(f"[WS] Conectando em: {WS_URL}")
            try:
                self._ws_app = websocket.WebSocketApp(
                    WS_URL,
                    header=self._ws_headers(),
                    on_open=self._on_ws_open,
                    on_message=self._on_ws_message,
                    on_error=self._on_ws_error,
                    on_close=self._on_ws_close,
                )

                self._ws_app.run_forever()

            except Exception as e:
                self._ws_connected = False
                self._last_error   = str(e)[:80]
                logger.error(f"[WS] Exceção no loop: {e}")

            if self._running:
                logger.info(f"[WS] Reconectando em {backoff}s...")
                time.sleep(backoff)
                backoff = min(backoff * 1.5, 60)
            else:
                break

    # ── REST Fallback ──────────────────────────────────────────────────────────

    def _rest_fetch(self) -> int:
        """Busca últimas rodadas via REST. Usado como fallback e sincronização."""
        for url in REST_URLS:
            try:
                resp = requests.get(
                    url,
                    headers=self._http_headers(),
                    timeout=10,
                )

                if resp.status_code == 401:
                    self._last_error = "⚠️ JWT expirado — atualize config.json"
                    logger.error("[REST] 401 Unauthorized")
                    return 0

                if resp.status_code != 200:
                    continue

                data = resp.json()

                # API pode retornar lista direta ou dict com records/items
                if isinstance(data, list):
                    games = data
                elif isinstance(data, dict):
                    games = data.get("records",
                            data.get("items",
                            data.get("data", [])))
                else:
                    games = []

                if not isinstance(games, list):
                    games = []

                n = self._save_batch(games)
                self._fetch_count   += len(games)
                self._last_fetch_ts  = datetime.now().strftime("%H:%M:%S")
                self._last_error     = ""

                if n:
                    logger.info(f"[REST] {n} novo(s) giro(s) sincronizados")
                return n

            except requests.exceptions.ConnectionError:
                self._last_error = "Sem conexão com Blaze"
            except requests.exceptions.Timeout:
                self._last_error = "Timeout REST (>10s)"
            except Exception as e:
                self._last_error = str(e)[:80]
                logger.error(f"[REST] Erro em {url}: {e}")

        return 0

    def _rest_loop(self):
        """
        REST polling loop.
        Conforme doc: roda sempre a cada POLL_INTERVAL segundos para
        sincronizar lacunas, especialmente se WS cair.
        """
        logger.info("[REST] Thread iniciada")
        # Primeiro fetch imediato ao iniciar
        try:
            self._rest_fetch()
        except Exception as e:
            logger.error(f"[REST] Fetch inicial erro: {e}")

        while self._running:
            time.sleep(self.poll_interval)
            try:
                self._rest_fetch()
            except Exception as e:
                logger.error(f"[REST] Loop erro: {e}")

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def start(self):
        self._running = True

        # WebSocket (primário — real-time)
        self._ws_thread = threading.Thread(
            target=self._ws_loop, daemon=True, name="Blaze-WebSocket"
        )
        self._ws_thread.start()

        # REST fallback + sincronização
        self._rest_thread = threading.Thread(
            target=self._rest_loop, daemon=True, name="Blaze-REST"
        )
        self._rest_thread.start()

        logger.info("[Fetcher] ✅ Iniciado — WebSocket + REST fallback")

    def stop(self):
        self._running = False
        if self._ws_app:
            try:
                self._ws_app.close()
            except Exception:
                pass
        logger.info("[Fetcher] Parado")

    def update_jwt(self, new_jwt: str):
        """Atualiza JWT em runtime e persiste em config.json."""
        self.jwt = new_jwt
        cfg_path = Path(__file__).parent / "config.json"
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["jwt"] = new_jwt
            cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
            logger.info("[Fetcher] JWT atualizado")
        except Exception as e:
            logger.warning(f"[Fetcher] Não salvou JWT: {e}")

    # ── Status ────────────────────────────────────────────────────────────────

    def status(self) -> dict:
        return {
            "running":        self._running,
            "ws_connected":   self._ws_connected,
            "last_fetch":     self._last_fetch_ts,
            "last_round_id":  self._last_round_id,
            "fetch_count":    self._fetch_count,
            "last_error":     self._last_error,
            "new_since_start": self._new_count,
            "current_game":   dict(self.current_game),
        }
