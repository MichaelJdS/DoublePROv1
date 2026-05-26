import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = sys.stdout
import json, websocket, time, threading

JWT = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6MTEyNDY5NzUsImlzUmVmcmVzaFRva2VuIjpmYWxzZSwiYmxvY2tzIjpbXSwidXVpZCI6ImJlZmM4NDc1LTBiY2UtNDdjZi04N2YyLTRiNDc3MTc0YjViNyIsImlhdCI6MTc3ODcxNzIzOCwiZXhwIjoxNzc4ODkwMDM4fQ.45dQlgLDZb-nqQf_-mnBN0JBB7-k0UsJ05fBC4ENnpc"

WS_URL = "wss://api-gaming.blaze.bet.br/replication/?EIO=3&transport=websocket"

HEADERS = {
    "Authorization": "Bearer " + JWT,
    "Origin": "https://blaze.bet.br",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/125.0.0.0",
}

count = [0]

def on_open(ws):
    print("[OPEN] Conectado! Enviando apenas o ack 5 após o ping", flush=True)

def on_message(ws, raw):
    count[0] += 1
    short = repr(raw[:400])
    print(f"\n[MSG {count[0]}] {short}", flush=True)
    
    if "0{\"sid\"" in raw:
        print("[HANDSHAKE] Engine.IO open frame", flush=True)
        # Nao mandamos subscribe! A doc diz que recebe stream continuo
    
    if raw == "2":
        print("[PING] Respondendo pong", flush=True)
        ws.send("3")

def on_error(ws, error):
    print(f"[ERROR] {type(error).__name__}: {error}", flush=True)

def on_close(ws, code, msg):
    print(f"[CLOSE] code={code}", flush=True)

print(f"URL: {WS_URL}", flush=True)
ws = websocket.WebSocketApp(WS_URL, header=list(f"{k}: {v}" for k,v in HEADERS.items()), subprotocols=["chat"],
    on_open=on_open, on_message=on_message,
    on_error=on_error, on_close=on_close)
ws.run_forever(ping_interval=25, ping_timeout=10)
print(f"DONE. msgs={count[0]}", flush=True)
