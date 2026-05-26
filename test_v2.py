import websocket
import time
import threading

def on_message(ws, raw):
    print(f"[MSG] {raw}")
    if raw == "40":
        sub = '423["cmd", {"id":"subscribe", "payload":{"room":"double_v2"}}]'
        print(f"[SEND] {sub}")
        ws.send(sub)

def on_error(ws, error):
    print(f"[ERROR] {error}")

def on_close(ws, close_status_code, close_msg):
    print(f"[CLOSE] {close_status_code} {close_msg}")

def on_open(ws):
    print("[OPEN]")
    ws.send("2probe")
    def ping():
        while True:
            time.sleep(25)
            try:
                ws.send("2")
                print("[PING] sent 2")
            except:
                break
    threading.Thread(target=ping, daemon=True).start()

websocket.enableTrace(False)
ws = websocket.WebSocketApp(
    "wss://api-v2.blaze.com/replication/?EIO=3&transport=websocket",
    on_open=on_open,
    on_message=on_message,
    on_error=on_error,
    on_close=on_close,
    header=[
        "User-Agent: Mozilla/5.0",
        "Origin: https://blaze.com"
    ]
)
ws.run_forever()
