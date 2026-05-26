import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = sys.stdout
import json, websocket, time, threading

JWT = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6MTEyNDY5NzUsImlzUmVmcmVzaFRva2VuIjpmYWxzZSwiYmxvY2tzIjpbXSwidXVpZCI6ImJlZmM4NDc1LTBiY2UtNDdjZi04N2YyLTRiNDc3MTc0YjViNyIsImlhdCI6MTc3ODcxNzIzOCwiZXhwIjoxNzc4ODkwMDM4fQ.45dQlgLDZb-nqQf_-mnBN0JBB7-k0UsJ05fBC4ENnpc"
WS_URL = "wss://api-gaming.blaze.bet.br/replication/?EIO=3&transport=websocket"
HEADERS = [
    "Authorization: Bearer " + JWT,
    "Origin: https://blaze.bet.br",
    "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/125.0.0.0",
]

payloads = [
    '42["cmd",{"id":"subscribe","payload":{"room":"double_v2"}}]',
    '42["cmd",{"id":"subscribe","payload":{"room":"roulette"}}]',
    '42["cmd",{"id":"subscribe","payload":{"room":"roulette_games"}}]',
    '42["cmd",{"id":"subscribe","payload":{"room":"game.double"}}]',
    '42["cmd",{"id":"subscribe","payload":{"room":"double"}}]',
    '42["subscribe","double_v2"]',
    '42["subscribe","roulette"]'
]

def on_open(ws):
    print("[OPEN] Conectado", flush=True)
    def ping_loop():
        while True:
            time.sleep(20)
            try: ws.send("2")
            except: break
    threading.Thread(target=ping_loop, daemon=True).start()

def on_message(ws, raw):
    print(f"[MSG] {repr(raw)[:200]}", flush=True)
    if raw == "40":
        for p in payloads:
            print(f"[SEND] {p}", flush=True)
            ws.send(p)
            time.sleep(0.5)

def on_close(ws, code, msg):
    print(f"[CLOSE] {code} {msg}", flush=True)

ws = websocket.WebSocketApp(WS_URL, header=HEADERS,
    on_open=on_open, on_message=on_message, on_close=on_close)

ws.run_forever()
