"""Quick headless screenshots of a page state (CDP), for checking layouts the preview pane renders poorly.
    python scripts/olympus_shot.py OUT.png URL WxH [JS-to-run-after-load] [dpr]"""
import asyncio, base64, json, subprocess, sys, tempfile, time, urllib.request
import websockets

OUT, URL, WH = sys.argv[1], sys.argv[2], sys.argv[3]
JS = sys.argv[4] if len(sys.argv) > 4 else ''
DPR = float(sys.argv[5]) if len(sys.argv) > 5 else 1
W, H = map(int, WH.split('x'))
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

async def cdp(ws, method, params=None, _id=[0]):
    _id[0] += 1; i = _id[0]
    await ws.send(json.dumps({'id': i, 'method': method, 'params': params or {}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get('id') == i:
            if 'error' in m: raise RuntimeError(m['error'])
            return m.get('result', {})

async def ev(ws, expr):
    r = await cdp(ws, 'Runtime.evaluate', {'expression': expr, 'awaitPromise': True, 'returnByValue': True})
    if 'exceptionDetails' in r: raise RuntimeError(str(r['exceptionDetails'])[:600])
    return r['result'].get('value')

async def main():
    port = 9338
    proc = subprocess.Popen([CHROME, '--headless=new', f'--remote-debugging-port={port}', f'--user-data-dir={tempfile.mkdtemp()}',
                             '--hide-scrollbars', '--mute-audio', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try: urllib.request.urlopen(f'http://127.0.0.1:{port}/json/version', timeout=1); break
            except Exception: await asyncio.sleep(0.2)
        tab = json.load(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/json/new?about:blank', method='PUT')))
        async with websockets.connect(tab['webSocketDebuggerUrl'], max_size=None) as ws:
            await cdp(ws, 'Emulation.setDeviceMetricsOverride', {'width': W, 'height': H, 'deviceScaleFactor': DPR, 'mobile': False})
            await cdp(ws, 'Page.navigate', {'url': URL})
            for _ in range(80):
                if await ev(ws, "document.querySelectorAll('.board__grid img').length >= 30"): break
                await asyncio.sleep(0.5)
            await asyncio.sleep(2.5)
            if JS:
                rv = await ev(ws, f"(async () => {{ {JS} }})()")
                if rv is not None: print(rv)
            await asyncio.sleep(1.0)
            shot = await cdp(ws, 'Page.captureScreenshot', {'format': 'png'})
            open(OUT, 'wb').write(base64.b64decode(shot['data']))
    finally:
        proc.terminate()

asyncio.run(main())
