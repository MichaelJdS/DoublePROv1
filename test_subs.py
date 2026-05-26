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
    '42["subscribe","double_v2"]',
    '42["subscribe",{"room":"double_v2"}]',
    '42["cmd",{"id":"subscribe","payload":{"room":"roulette"}}]',
    '42["subscribe","roulette"]',
    '42["subscribe","game.double"]'
]

print("Testando TODOS os payloads em sequencia rápida...", flush=True)

def on_open(ws):
    print("[OPEN]", flush=True)

def on_message(ws, raw):
    print(f"[MSG] {repr(raw[:200])}", flush=True)
    if raw == "40":
        for p in payloads:
            print(f"[SEND] {p}", flush=True)
            ws.send(p)
            time.sleep(0.5)
    elif raw == "2":
        ws.send("3")
    elif raw.startswith("42"):
        print(f"[SUCCESS] Recebemos evento! {raw[:200]}", flush=True)

def on_close(ws, code, msg):
    print(f"[CLOSE] {code} {msg}", flush=True)
    
ws = websocket.WebSocketApp(WS_URL, header=HEADERS, subprotocols=["chat"],
    on_open=on_open, on_message=on_message, on_close=on_close)

# Roda por 15 segundos e fecha
def stop_ws():
    time.sleep(15)
    print("[TIMEOUT] Encerrando.", flush=True)
    ws.close()
    
threading.Thread(target=stop_ws).start()
ws.run_forever()
