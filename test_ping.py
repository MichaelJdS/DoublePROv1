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

def on_open(ws):
    print("[OPEN] Conectado!", flush=True)
    def ping_loop():
        while True:
            time.sleep(20)
            print("[PING] Enviando 2", flush=True)
            try:
                ws.send("2")
            except:
                break
    threading.Thread(target=ping_loop, daemon=True).start()

def on_message(ws, raw):
    print(f"[MSG] {repr(raw)}", flush=True)
    if raw.startswith("0{"):
        print("[HANDSHAKE] Recebido open", flush=True)
    elif raw == "40":
        sub = '42["cmd",{"id":"subscribe","payload":{"room":"double_v2"}}]'
        print(f"[SEND] {sub}", flush=True)
        ws.send(sub)
    elif raw == "3":
        print("[PONG] Recebido 3", flush=True)

def on_close(ws, code, msg):
    print(f"[CLOSE] {code} {msg}", flush=True)

ws = websocket.WebSocketApp(WS_URL, header=HEADERS,
    on_open=on_open, on_message=on_message, on_close=on_close)

ws.run_forever()
