"""Olympus Thunder · Tides 2/3 -> layered captures for Figma (client 2026-11-20).

Every visual part of a live page state is captured on its own by Chrome itself (everything else
visibility:hidden, transparent background) at its exact place, so the board in Figma looks exactly
like the build: CSS gradients, gradient text, filters, glows and blend all come out as rendered.

    python scripts/olympus_figma_layers.py VARIANT OUT_DIR [BASE_URL]      (VARIANT = tides2 | tides3 | r3)
r3 (round 3): Solid only, logo 1 only, + free-spins intro / total popups, the jackpot wheel, the Buy Bonus slot.

States: {glass, solid} x {desk, mob} x {base, fs}, popups (glass) x {desk, mob} x 7, logos x 3.
Output: OUT_DIR/<state>/NN_<layer>.png + layers.json  (built into one SVG by olympus_figma_board.py)
"""
import asyncio, base64, json, os, subprocess, sys, tempfile, time, urllib.request
import websockets

VAR, OUT = sys.argv[1], sys.argv[2]
BASE = sys.argv[3] if len(sys.argv) > 3 else 'http://127.0.0.1:4620'
API = 'https://api-production-ea3c.up.railway.app/api/v1'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
VIEWS = {'desk': (1920, 1080), 'mob': (780, 1688)}        # mob = 390x844 phone at 2x
ONLY = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else None

GRID = [["helmet", "ruby", "lyre", "emerald", "amphora", "sapphire"],
        ["citrine", "wreath", "scatter", "amethyst", "ruby", "lyre"],
        ["emerald", "orb_5", "helmet", "citrine", "eagle", "wreath"],
        ["sapphire", "amphora", "ruby", "lyre", "amethyst", "citrine"],
        ["wreath", "emerald", "sapphire", "orb_25", "helmet", "ruby"]]

FINISH = """document.getAnimations().forEach(a => { try { const it = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming().iterations : 1;
  if (it !== Infinity) a.finish(); else { a.currentTime = 0; a.pause(); } } catch (e) {} });"""
COMMON = f"""
document.querySelectorAll('.dt-root,.demo-switch,.to-catalog-btn,#access-gate').forEach(e => e.remove());
await Board.dropOut(); await Board.dropIn({json.dumps(GRID)}, () => {{}});
await new Promise(r => setTimeout(r, 600));
"""
FS = """OTGame.setMode('fs'); OTGame.setTotalMult(12); document.getElementById('fsLeft').textContent = '12';
OTGame.plate.set(125000, 'ВЫИГРЫШ БОНУСА'); await new Promise(r => setTimeout(r, 1600));"""
def POP(k):
    if k in ('fs', 'super', 'more', 'total'):
        call = {'fs': "UI.popup('fs', { count: 15 })", 'super': "UI.popup('super', { count: 15 })", 'more': "UI.popup('fs', { count: '+5' })",
                'total': "UI.popup('total', { amount: 4860000, sub: 'ИТОГ БОНУСА · МНОЖИТЕЛЬ ×27' })"}[k]
        return f"""window.__holdPop = true; {call};
await new Promise(r => setTimeout(r, 2600)); T2Pop.still();"""
    call = f"UI.popup('{k}', {{ amount: {dict(big=150000, mega=400000, epic=1200000)[k]} }})" if k in ('big', 'mega', 'epic') else \
        f"UI.popup('jackpot', {{ amount: {dict(mini=200000, minor=500000, major=2500000, grand=10000000)[k]}, sub: '{k.upper()} JACKPOT' }})"
    return f"""window.__holdPop = true; {call};
await new Promise(r => setTimeout(r, 1300)); document.querySelector('.t2pop').click();
await new Promise(r => setTimeout(r, 1500)); T2Pop.still();"""

# (name, view, query, setup)
R3 = VAR == 'r3'
WHEEL = """UI.buildWheel(null, { mini: 20, minor: 50, major: 250, grand: 1000 }); UI.dim(true);
document.getElementById('wheelScene').hidden = false; await new Promise(r => setTimeout(r, 900));"""
STATES = []
for under in (('solid',) if R3 else ('glass', 'solid')):
    for view in VIEWS:
        STATES.append((f'{under}_{view}_base', view, f'under={under}', ''))
        STATES.append((f'{under}_{view}_fs', view, f'under={under}', FS))
PU = 'solid' if R3 else 'glass'
for view in VIEWS:
    for k in ('big', 'mega', 'epic', 'mini', 'minor', 'major', 'grand') + (('fs', 'super', 'more', 'total') if R3 else ()):
        STATES.append((f'pop_{view}_{k}', view, f'under={PU}', POP(k)))
    if R3: STATES.append((f'wheel_{view}', view, f'under={PU}', WHEEL))
for t in ((1,) if R3 else (1, 2, 3)):
    STATES.append((f'logo_{t}', 'desk', f'under={PU}&title={t}', ''))

# name, selector(s) — bottom to top (stacking order of the page)
COLLECT = r"""
(() => {
  const q = (s) => document.querySelector(s), qa = (s) => [...document.querySelectorAll(s)];
  const mode = document.getElementById('screen').dataset.mode;
  const pop = !document.querySelector('.t2pop').hidden;
  const wheel = !document.getElementById('wheelScene').hidden;
  const logoOnly = location.search.includes('logo=1');
  const L = [];
  const vis = (el) => { if (!el) return false; const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    return r.width > 1 && r.height > 1 && cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0.01; };
  const add = (name, els, off) => { els = (Array.isArray(els) ? els : [els]).filter(vis); if (!els.length) return;
    const id = 'L' + L.length; els.forEach(e => e.classList.add('iso-' + id)); (off || []).forEach(e => e && e.classList.add('iso-off-' + id));
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    els.forEach(e => { const r = e.getBoundingClientRect(); x0 = Math.min(x0, r.left); y0 = Math.min(y0, r.top); x1 = Math.max(x1, r.right); y1 = Math.max(y1, r.bottom); });
    L.push({ id, name, x: x0, y: y0, w: x1 - x0, h: y1 - y0 }); };
  if (logoOnly) { add('logo', q('#logo')); return L; }
  if (pop) {
    add('screen_under_popup', [q('#screen'), q('#v3Bar')]);
    add('dim', q('#screenDim'));
    add('coins_fx', q('#fxFront'));
    add('popup_lightning', q('.t2pop__fx'));
    qa('.t2pop__cl.is-used').forEach((c, i) => add('popup_cloud_' + c.className.match(/--(\w+)/)[1], c));
    add('popup_title', q('.t2pop__title'));
    add('popup_amount_cloud', q('.t2pop__cloud img'));
    add('popup_amount', q('.t2pop__amount'));
    add('popup_subtitle', q('.t2pop__sub'));
    add('popup_hint', q('.t2pop__hint'));
    return L;
  }
  if (wheel) {
    add('screen_under_wheel', [q('#screen'), q('#v3Bar')]);
    add('dim', q('#screenDim'));
    add('wheel_title', q('.wheel-scene__title'));
    add('wheel_disc', q('#wheelDisc img'));
    qa('.wheel__label').forEach((l, i) => add(`wheel_label_${i + 1}_${l.dataset.tier}`, l.querySelector('span')));
    add('wheel_rim', q('.wheel__rim'));
    add('wheel_hub', q('.wheel__hub'));
    add('wheel_pointer', q('.wheel__pointer'));
    return L;
  }
  add(mode === 'fs' ? 'background_bonus' : 'background', q(mode === 'fs' ? '#skyFs' : '#skyBase'));
  add('sky_clouds', q('.layer.clouds'));
  add('sky_bolt', q('.sky-bolt'));
  qa('.jp').forEach(j => add('jackpot_' + j.dataset.tier, j));
  add('fs_counter', q('#fsCounter'));
  add('zeus_clouds_back', q('.zeus__clouds--back'));
  add('zeus', q('#zeusFallback'));
  add('zeus_clouds_front', q('.zeus__clouds--front'));
  add('reel_frame_glass', q('#board'), [q('#grid'), q('.garland'), q('#boardFx')]);
  qa('#grid .cell').forEach((c, i) => add(`symbol_${String(i + 1).padStart(2, '0')}_${c.dataset.code}`, c));
  add('win_plate', q('#winPlate'));
  add('multiplier', q('#medallion'));
  add('logo', q('#logo'));
  add('buy_bonus_slot', q('#buySlot'));
  add('ui_bar_bg', q('#v3Bar'), [q('.v3-row'), q('.v3-readout')]);
  add('btn_menu', q('.v3-menu'));
  add('btn_auto', q('#v3AutoBtn'));
  add('btn_spin', q('.v3-spin'));
  add('btn_turbo', q('#v3TurboBtn'));
  add('btn_bet', q('#v3BetBtn'));
  add('balance', q('.v3-readout__col:not(.v3-readout__col--right)'));
  add('bet', q('.v3-readout__col--right'));
  return L;
})()
"""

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
    if 'exceptionDetails' in r: raise RuntimeError(str(r['exceptionDetails'])[:800])
    return r['result'].get('value')

async def build(port, name, view, query, setup):
    W, H = VIEWS[view]
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    tab = json.load(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/json/new?about:blank', method='PUT')))
    async with websockets.connect(tab['webSocketDebuggerUrl'], max_size=None) as ws:
        await cdp(ws, 'Emulation.setDeviceMetricsOverride', {'width': W, 'height': H, 'deviceScaleFactor': 1, 'mobile': False})
        extra = '&logo=1' if name.startswith('logo') else ''
        await cdp(ws, 'Page.navigate', {'url': f'{BASE}/olympus-thunder-{VAR}.html?shot=1&{query}{extra}&api={API}&t={time.time()}'})
        for _ in range(120):
            if await ev(ws, "!!(window.Board && window.OTGame && window.T2Pop) && document.querySelectorAll('.board__grid img').length >= 30"): break
            await asyncio.sleep(0.5)
        await asyncio.sleep(2.0)
        await ev(ws, f"(async () => {{ {COMMON} {setup} {FINISH} }})()")
        await asyncio.sleep(0.8)
        await ev(ws, FINISH)
        layers = await ev(ws, COLLECT)
        css = ["html.iso, html.iso body, html.iso .screen { background: transparent !important; }",
               "html.iso *, html.iso *::before, html.iso *::after { visibility: hidden !important; }"]
        for L in layers:
            i = L['id']
            css.append(f"html.iso.on-{i} .iso-{i}, html.iso.on-{i} .iso-{i} *, html.iso.on-{i} .iso-{i}::before, html.iso.on-{i} .iso-{i}::after,"
                       f" html.iso.on-{i} .iso-{i} *::before, html.iso.on-{i} .iso-{i} *::after {{ visibility: visible !important; }}")
            css.append(f"html.iso.on-{i} .iso-off-{i}, html.iso.on-{i} .iso-off-{i} *, html.iso.on-{i} .iso-off-{i} *::before, html.iso.on-{i} .iso-off-{i} *::after {{ visibility: hidden !important; }}")
        await ev(ws, f"(() => {{ const s = document.createElement('style'); s.textContent = {json.dumps(chr(10).join(css))}; document.head.appendChild(s); return 1; }})()")
        await cdp(ws, 'Emulation.setDefaultBackgroundColorOverride', {'color': {'r': 0, 'g': 0, 'b': 0, 'a': 0}})
        shot = await cdp(ws, 'Page.captureScreenshot', {'format': 'png'})
        open(os.path.join(d, 'full.png'), 'wb').write(base64.b64decode(shot['data']))
        out = []
        for k, L in enumerate(layers):
            await ev(ws, f"document.documentElement.className = 'iso on-{L['id']}'; 1")
            await asyncio.sleep(0.12)
            pad = 0 if L['name'].startswith(('background', 'screen_under', 'dim')) else 60
            x0, y0 = max(0, int(L['x'] - pad)), max(0, int(L['y'] - pad))
            x1, y1 = min(W, int(L['x'] + L['w'] + pad + 1)), min(H, int(L['y'] + L['h'] + pad + 1))
            if L['name'] in ('popup_lightning',): x0, y0, x1, y1 = 0, 0, W, H
            if x1 - x0 < 2 or y1 - y0 < 2: continue
            shot = await cdp(ws, 'Page.captureScreenshot', {'format': 'png', 'clip': {'x': x0, 'y': y0, 'width': x1 - x0, 'height': y1 - y0, 'scale': 1}})
            fn = f'{k:02d}_{L["name"]}.png'
            open(os.path.join(d, fn), 'wb').write(base64.b64decode(shot['data']))
            out.append({'name': L['name'], 'file': fn, 'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0})
        await ev(ws, "document.documentElement.className = ''; 1")
        json.dump({'width': W, 'height': H, 'layers': out}, open(os.path.join(d, 'layers.json'), 'w'), indent=1)
        print(name, len(out), 'layers', flush=True)
    urllib.request.urlopen(f'http://127.0.0.1:{port}/json/close/{tab["id"]}')

async def main():
    port = 9336
    prof = tempfile.mkdtemp(prefix='otlay-')
    proc = subprocess.Popen([CHROME, '--headless=new', f'--remote-debugging-port={port}', f'--user-data-dir={prof}', '--hide-scrollbars',
                             '--mute-audio', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try: urllib.request.urlopen(f'http://127.0.0.1:{port}/json/version', timeout=1); break
            except Exception: await asyncio.sleep(0.2)
        for st in STATES:
            if ONLY and st[0] not in ONLY: continue
            await build(port, *st)
    finally:
        proc.terminate()

asyncio.run(main())
