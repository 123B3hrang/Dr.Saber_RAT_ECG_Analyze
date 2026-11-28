import subprocess
import time
import os
import sys
import json
import urllib.request
import asyncio
import websockets
import base64

async def test_dialogs():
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
        user_data = os.path.abspath("reports/evidence/chrome_v602_profile")
        os.makedirs(user_data, exist_ok=True)
        
        print("3. Launching Chrome with remote debugging on port 9222...")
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
                    if ws_url:
                        break
            except Exception:
                pass

        if not ws_url:
            print("[ERROR] Could not connect to Chrome CDP")
            return

        print(f"5. Connected to Chrome CDP: {ws_url}")
        async with websockets.connect(ws_url, max_size=50_000_000) as ws:
            pending_responses = {}
            
            async def reader():
                try:
                    while True:
                        msg = await ws.recv()
                        data = json.loads(msg)
                        msg_id = data.get("id")
                        if msg_id in pending_responses:
                            pending_responses[msg_id].set_result(data)
                        
                        if data.get("method") == "Runtime.consoleAPICalled":
                            args = [str(a.get("value", a.get("description", ""))) for a in data["params"].get("args", [])]
                            print(f"[CONSOLE {data['params']['type']}] {' '.join(args)}")
                        elif data.get("method") == "Runtime.exceptionThrown":
                            desc = data["params"]["exceptionDetails"].get("exception", {}).get("description", "")
                            print(f"[EXCEPTION] {desc}")
                except (asyncio.CancelledError, Exception):
                    pass

            reader_task = asyncio.create_task(reader())

            async def call_cdp(method, params=None, msg_id=None):
                nonlocal msg_id_counter
                if msg_id is None:
                    msg_id_counter += 1
                    msg_id = msg_id_counter
                fut = asyncio.get_running_loop().create_future()
                pending_responses[msg_id] = fut
                payload = {"id": msg_id, "method": method}
                if params:
                    payload["params"] = params
                await ws.send(json.dumps(payload))
                return await fut

            msg_id_counter = 100

            await call_cdp("Page.enable")
            await call_cdp("Runtime.enable")
            await call_cdp("Log.enable")

            print("6. Waiting 8 seconds for initial load...")
            await asyncio.sleep(8)

            # 6.1 Take screenshot of Main Workstation
            print("6.1 Capturing Main Workstation screenshot...")
            res = await call_cdp("Page.captureScreenshot", {"format": "png"})
            img_b64 = res["result"]["data"]
            main_out = os.path.abspath("reports/evidence/v6_0_2_screenshot.png")
            with open(main_out, "wb") as f:
                f.write(base64.b64decode(img_b64))
            print(f"Main screenshot saved: {main_out} ({os.path.getsize(main_out)} bytes)")

            # Click 25 MATRIX button
            print("7. Clicking '25 MATRIX' button...")
            eval_click_matrix = """
            (() => {
                const btns = Array.from(document.querySelectorAll('button'));
                const btn = btns.find(b => b.innerText && b.innerText.includes('25 MATRIX'));
                if (btn) {
                    btn.click();
                    return 'Clicked 25 MATRIX';
                }
                return '25 MATRIX button not found';
            })()
            """
            res = await call_cdp("Runtime.evaluate", {"expression": eval_click_matrix, "returnByValue": True})
            print("Eval result:", res.get("result", {}).get("result", {}).get("value"))
            await asyncio.sleep(3)

            # Take screenshot of matrix
            print("8. Capturing 25 MATRIX screenshot...")
            res = await call_cdp("Page.captureScreenshot", {"format": "png"})
            img_b64 = res["result"]["data"]
            out_path = os.path.abspath("reports/evidence/v6_0_2_matrix_screenshot.png")
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(img_b64))
            print(f"Matrix screenshot saved: {out_path} ({os.path.getsize(out_path)} bytes)")

            # Check DOM of table inside dialog
            eval_inspect_table = """
            (() => {
                const dialog = document.querySelector('.q-dialog');
                if (!dialog) return 'No dialog found';
                const table = dialog.querySelector('.q-table');
                const tbody = dialog.querySelector('tbody');
                const rows = dialog.querySelectorAll('tbody tr');
                const card = dialog.querySelector('.q-card');
                return {
                    hasTable: !!table,
                    hasTbody: !!tbody,
                    rowCount: rows.length,
                    cardHeight: card ? card.offsetHeight : 0,
                    cardScrollHeight: card ? card.scrollHeight : 0
                };
            })()
            """
            table_info = await call_cdp("Runtime.evaluate", {"expression": eval_inspect_table, "returnByValue": True})
            print("Table DOM Info:", json.dumps(table_info.get("result", {}).get("result", {}).get("value"), indent=2))

            # Close dialog and open BUILD ARRHYTHMIA
            print("9. Clicking BUILD ARRHYTHMIA button...")
            eval_click_builder = """
            (() => {
                const closeBtn = document.querySelector('.q-dialog .q-btn--round');
                if (closeBtn) closeBtn.click();
                setTimeout(() => {
                    const btns = Array.from(document.querySelectorAll('button'));
                    const b = btns.find(x => x.innerText && (x.innerText.includes('BUILD ARRHYTHMIA') || x.innerText.includes('BUILDER')));
                    if (b) b.click();
                }, 500);
            })()
            """
            await call_cdp("Runtime.evaluate", {"expression": eval_click_builder})
            await asyncio.sleep(3)

            # Take screenshot of builder
            print("10. Capturing BUILDER screenshot...")
            res = await call_cdp("Page.captureScreenshot", {"format": "png"})
            img_b64 = res["result"]["data"]
            out_path = os.path.abspath("reports/evidence/v6_0_2_builder_screenshot.png")
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(img_b64))
            print(f"Builder screenshot saved: {out_path} ({os.path.getsize(out_path)} bytes)")

            # Check DOM of builder dialog
            eval_inspect_builder = """
            (() => {
                const dialog = document.querySelector('.q-dialog');
                if (!dialog) return 'No builder dialog found';
                const card = dialog.querySelector('.q-card');
                const inputs = dialog.querySelectorAll('input');
                const selects = dialog.querySelectorAll('.q-select');
                return {
                    hasCard: !!card,
                    cardHeight: card ? card.offsetHeight : 0,
                    cardScrollHeight: card ? card.scrollHeight : 0,
                    inputCount: inputs.length,
                    selectCount: selects.length
                };
            })()
            """
            builder_info = await call_cdp("Runtime.evaluate", {"expression": eval_inspect_builder, "returnByValue": True})
            print("Builder DOM Info:", json.dumps(builder_info.get("result", {}).get("result", {}).get("value"), indent=2))

            reader_task.cancel()

    finally:
        print("Cleaning up processes...")
        if chrome:
            try:
                subprocess.run(f"taskkill /F /T /PID {chrome.pid}", shell=True, capture_output=True)
            except Exception:
                pass
        if server:
            try:
                subprocess.run(f"taskkill /F /T /PID {server.pid}", shell=True, capture_output=True)
            except Exception:
                pass

if __name__ == "__main__":
    asyncio.run(test_dialogs())
