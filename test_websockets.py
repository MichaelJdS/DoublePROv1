import asyncio
import websockets
import json

JWT = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6MTEyNDY5NzUsImlzUmVmcmVzaFRva2VuIjpmYWxzZSwiYmxvY2tzIjpbXSwidXVpZCI6ImJlZmM4NDc1LTBiY2UtNDdjZi04N2YyLTRiNDc3MTc0YjViNyIsImlhdCI6MTc3ODcxNzIzOCwiZXhwIjoxNzc4ODkwMDM4fQ.45dQlgLDZb-nqQf_-mnBN0JBB7-k0UsJ05fBC4ENnpc"
WS_URL = "wss://api-gaming.blaze.bet.br/replication/?EIO=3&transport=websocket"

async def connect_websocket():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Origin": "https://blaze.bet.br",
        "Authorization": f"Bearer {JWT}"
    }
    
    print(f"Conectando: {WS_URL}", flush=True)
    async with websockets.connect(WS_URL, subprotocols=["chat"], additional_headers=headers) as ws:
        print("[OPEN] Conectado. Enviando 2probe...", flush=True)
        await ws.send("2probe")
        
        msg = await ws.recv()
        print(f"[RECV] {msg}", flush=True)
        
        # it might receive 0{sid...} first
        if "0{\"sid" in msg:
            msg2 = await ws.recv()
            print(f"[RECV2] {msg2}", flush=True)
            if msg2 == "3probe":
                print("[HANDSHAKE] Enviando 5", flush=True)
                await ws.send("5")
        elif msg == "3probe":
            print("[HANDSHAKE] Enviando 5", flush=True)
            await ws.send("5")
            
        print("[LOOP] Escutando stream infinito...", flush=True)
        count = 0
        while count < 10:
            data = await ws.recv()
            print(f"\n[STREAM] {data}", flush=True)
            if data == "2":
                await ws.send("3")
            count += 1

asyncio.run(connect_websocket())
