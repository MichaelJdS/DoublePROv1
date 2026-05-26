import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = sys.stdout

import time
import socketio

JWT = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6MTEyNDY5NzUsImlzUmVmcmVzaFRva2VuIjpmYWxzZSwiYmxvY2tzIjpbXSwidXVpZCI6ImJlZmM4NDc1LTBiY2UtNDdjZi04N2YyLTRiNDc3MTc0YjViNyIsImlhdCI6MTc3ODcxNzIzOCwiZXhwIjoxNzc4ODkwMDM4fQ.45dQlgLDZb-nqQf_-mnBN0JBB7-k0UsJ05fBC4ENnpc"
WS_SERVER = "https://api-gaming.blaze.bet.br/replication" # try with /replication

sio = socketio.Client(logger=True, engineio_logger=True)

@sio.event
def connect():
    print("[SIO] Conectado!", flush=True)
    # try to subscribe
    sio.emit('cmd', {'id': 'subscribe', 'payload': {'room': 'double_v2'}})
    sio.emit('subscribe', 'double_v2')
    sio.emit('subscribe', 'roulette_double_v2')

@sio.event
def disconnect():
    print("[SIO] Desconectado!", flush=True)

@sio.event
def connect_error(data):
    print(f"[SIO] Erro: {data}", flush=True)

@sio.on('*')
def catch_all(event, data):
    print(f"\n[EVENT] {event}: {data}", flush=True)

print("Conectando...", flush=True)
sio.connect(
    WS_SERVER,
    headers={
        "Authorization": f"Bearer {JWT}",
        "Origin": "https://blaze.bet.br",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/125.0.0.0"
    },
    transports=["websocket"],
    socketio_path="/"
)

sio.wait()
