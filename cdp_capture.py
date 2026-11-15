import subprocess
import time
import os
import sys
import json
import urllib.request
import asyncio
import websockets
import base64

async def capture_cdp():
    print("1. Launching saber_nicegui server on port 8085...")
    server = subprocess.Popen(
        [sys.executable, "saber_nicegui.py", "--web"]
    )
    
    chrome = None
    try:
        print("2. Polling for server readiness on http://127.0.0.1:8085/...")
        for _ in range(30):
            time.sleep(0.5)
            try:
                with urllib.request.urlopen("http://127.0.0.1:8085/", timeout=1) as r:
                    if r.status == 200:
                        print("Server ready!")
                        break
            except Exception:
                pass

        chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        user_data = os.path.abspath("reports/evidence/chrome_profile_live")
        os.makedirs(user_data, exist_ok=True)
        
        print("3. Launching Chrome with remote debugging on port 9222 (1600x960)...")
        chrome = subprocess.Popen([
            chrome_path,
            "--headless=new",
            "--disable-gpu",
            "--remote-debugging-port=9222",
            f"--user-data-dir={user_data}",
            "--window-size=1600,960",
            "http://localhost:8085/"
        ])

        print("4. Waiting for Chrome CDP endpoint...")
        ws_url = None
        for _ in range(25):
            time.sleep(0.5)
            try:
                with urllib.request.urlopen("http://localhost:9222/json", timeout=1) as r:
                    pages = json.loads(r.read().decode())
                    for p in pages:
                        if p.get("type") == "page" and "8085" in p.get("url", ""):
                            ws_url = p.get("webSocketDebuggerUrl")
                            break
                    if not ws_url and pages:
                        ws_url = pages[0].get("webSocketDebuggerUrl")
                    if ws_url:
                        break
            except Exception:
                pass

        if not ws_url:
            print("[ERROR] Could not connect to Chrome CDP")
            return

        print(f"5. Connected to Chrome CDP: {ws_url}")
        async with websockets.connect(ws_url, max_size=50_000_000) as ws:
            await ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
            await ws.send(json.dumps({"id": 2, "method": "Runtime.enable"}))

            print("6. Waiting 12 seconds for NiceGUI processing and Plotly rendering...")
            await asyncio.sleep(12)

            print("7. Capturing full screenshot via Page.captureScreenshot...")
            await ws.send(json.dumps({
                "id": 4,
                "method": "Page.captureScreenshot",
                "params": {"format": "png"}
            }))
            
            while True:
                msg = await ws.recv()
                data = json.loads(msg)
                if data.get("id") == 4:
                    img_b64 = data["result"]["data"]
                    out_path = os.path.abspath("reports/evidence/v6_0_1_screenshot.png")
                    os.makedirs(os.path.dirname(out_path), exist_ok=True)
                    with open(out_path, "wb") as f:
                        f.write(base64.b64decode(img_b64))
                    print(f"[SUCCESS] Screenshot captured successfully via CDP! Size: {os.path.getsize(out_path)} bytes")
                    break

    finally:
        print("8. Cleaning up processes...")
        if chrome:
            chrome.terminate()
            try:
                chrome.wait(timeout=2)
            except Exception:
                chrome.kill()
        if server:
            server.terminate()
            try:
                server.wait(timeout=2)
            except Exception:
                server.kill()

if __name__ == "__main__":
    asyncio.run(capture_cdp())
