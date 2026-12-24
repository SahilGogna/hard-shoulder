// Plays the web build in headless Chrome and takes screenshots.
// node drive.mjs scenario.json   |   node drive.mjs '{"url":"?x=1","steps":[["wait",3000],["shot","/abs/a.png"]]}'
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { spawn } from 'node:child_process';
const arg = process.argv[2]; const sc = JSON.parse(arg.trim().startsWith('{') ? arg : fs.readFileSync(arg, 'utf8'));
const root = path.resolve(sc.root || path.join(path.dirname(new URL(import.meta.url).pathname), '../web'));
const [W, H] = sc.size || [1600, 900];
const mime = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm', '.pck': 'application/octet-stream', '.png': 'image/png', '.mp3': 'audio/mpeg' };
const srv = http.createServer((q, r) => {
  const p = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html'));
  if (!p.startsWith(root) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': mime[path.extname(p)] || 'application/octet-stream', 'Content-Length': fs.statSync(p).size, 'Cache-Control': 'no-store' }); fs.createReadStream(p).pipe(r);
});
await new Promise(r => srv.listen(0, '127.0.0.1', r));
const port = srv.address().port;
const base = process.env.TMPDIR_DRIVE || os.tmpdir(); const prof = fs.mkdtempSync(path.join(base, 'hs-chrome-'));
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-sync', '--mute-audio', '--autoplay-policy=no-user-gesture-required', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', ...(sc.uncap ? ['--disable-frame-rate-limit', '--disable-gpu-vsync'] : []), `--user-data-dir=${prof}`, '--remote-debugging-port=0', `--window-size=${W},${H}`, 'about:blank'], { stdio: 'ignore' });
const bye = c => { try { chrome.kill('SIGKILL'); } catch {} srv.close(); setTimeout(() => { try { fs.rmSync(prof, { recursive: true, force: true }); } catch {} process.exit(c); }, 200); };
const limit = setTimeout(() => { console.log('DRIVER TIMEOUT'); bye(3); }, sc.timeout || 110000);
let ap; for (let i = 0; i < 100; i++) { try { ap = fs.readFileSync(path.join(prof, 'DevToolsActivePort'), 'utf8').split('\n'); if (ap[1]) break; } catch {} await new Promise(r => setTimeout(r, 100)); }
const list = await (await fetch(`http://127.0.0.1:${ap[0]}/json`)).json();
const ws = new WebSocket(list.find(t => t.type === 'page').webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const pend = new Map(); const logs = [];
const quiet = sc.quiet || [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { pend.get(m.id)?.(m.result || m.error); pend.delete(m.id); return; }
  if (m.method === 'Runtime.consoleAPICalled') { const s = m.params.args.map(a => a.value ?? a.description ?? '').join(' '); logs.push(s); if (!quiet.some(q => s.includes(q))) console.log(`[${m.params.type}]`, s.slice(0, 600)); }
  if (m.method === 'Runtime.exceptionThrown') console.log('[exception]', JSON.stringify(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 800));
  if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') console.log('[log]', m.params.entry.text.slice(0, 400)); };
const cdp = (method, params = {}) => new Promise(r => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
await cdp('Runtime.enable'); await cdp('Log.enable'); await cdp('Page.enable');
await cdp('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: sc.dpr || 1, mobile: false });
await cdp('Page.navigate', { url: `http://127.0.0.1:${port}/${sc.url || ''}` });
const KEY = { ArrowUp: 38, ArrowDown: 40, ArrowLeft: 37, ArrowRight: 39, Space: 32, Enter: 13, Escape: 27, ShiftLeft: 16, Tab: 9 };
const kev = (type, k) => { const code = k.length === 1 ? 'Key' + k.toUpperCase() : k; const key = k === 'Space' ? ' ' : k === 'ShiftLeft' ? 'Shift' : k; const vk = KEY[k] || k.toUpperCase().charCodeAt(0); return cdp('Input.dispatchKeyEvent', { type, code: /^\d$/.test(k) ? 'Digit' + k : code, key, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk }); };
const sleep = t => new Promise(r => setTimeout(r, t));
for (const [op, a, b, c] of sc.steps) {
  if (op === 'wait') await sleep(a);
  else if (op === 'log') { const t0 = Date.now(); while (!logs.some(l => l.includes(a))) { if (Date.now() - t0 > (b || 60000)) { console.log('NO LOG', a); break; } await sleep(50); } }
  else if (op === 'shot') { const r = await cdp('Page.captureScreenshot', { format: a.endsWith('.jpg') ? 'jpeg' : 'png', quality: a.endsWith('.jpg') ? 88 : undefined }); fs.writeFileSync(a, Buffer.from(r.data, 'base64')); }
  else if (op === 'down') await kev('keyDown', a); else if (op === 'up') await kev('keyUp', a);
  else if (op === 'key') { await kev('keyDown', a); await sleep(b || 60); await kev('keyUp', a); }
  else if (op === 'click') { for (const t of ['mouseMoved', 'mousePressed', 'mouseReleased']) { await cdp('Input.dispatchMouseEvent', { type: t, x: a, y: b, button: t === 'mouseMoved' ? 'none' : 'left', clickCount: t === 'mouseMoved' ? 0 : 1 }); await sleep(40); } }
  else if (op === 'move') await cdp('Input.dispatchMouseEvent', { type: 'mouseMoved', x: a, y: b });
  else if (op === 'eval') { const r = await cdp('Runtime.evaluate', { expression: a, returnByValue: true, awaitPromise: true }); console.log('EVAL', JSON.stringify(r.result?.value ?? r.exceptionDetails?.exception?.description)); }
  else if (op === 'rec') await cdp('Runtime.evaluate', { expression: `(() => { const d = HS.snd, x = d.ctx, n = x.createScriptProcessor(4096, 2, 2); window.__tape = []; n.onaudioprocess = e => { const L = e.inputBuffer.getChannelData(0), R = e.inputBuffer.getChannelData(1), o = new Int16Array(L.length * 2); for (let i = 0; i < L.length; i++) { o[2 * i] = Math.max(-1, Math.min(1, L[i])) * 32767; o[2 * i + 1] = Math.max(-1, Math.min(1, R[i])) * 32767; } window.__tape.push(o); }; (${JSON.stringify(a || 'lim')} in d ? d[${JSON.stringify(a || 'lim')}] : d.lim).connect(n); n.connect(x.destination); window.__rec = n; })()` });
  else if (op === 'tape') {       // what the game actually sounded like, as a WAV file
    const r = await cdp('Runtime.evaluate', { returnByValue: true, expression: `(() => { window.__rec.disconnect(); const n = window.__tape.reduce((a, b) => a + b.length, 0), all = new Int16Array(n); let o = 0; for (const c of window.__tape) { all.set(c, o); o += c.length; } const u = new Uint8Array(all.buffer); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return HS.snd.ctx.sampleRate + '|' + btoa(s); })()` });
    const [sr, b64] = r.result.value.split('|'); const d = Buffer.from(b64, 'base64'); const h = Buffer.alloc(44);
    h.write('RIFF', 0); h.writeUInt32LE(36 + d.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(+sr, 24); h.writeUInt32LE(sr * 4, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(d.length, 40);
    fs.writeFileSync(a, Buffer.concat([h, d]));
  }
  else if (op === 'ride') {        // a robot with a keyboard: looks 25 times a second, reacts late, steers with two arrow keys
    const o = { late: 3, skill: 1, shots: '', every: 0, max: 240, ...a }; const held = new Set(); const past = []; let last = 0, hits = 0, downs = 0, was = 1, t0 = Date.now(), n = 0, places = [], busy = 0, log = [];
    const hold = async (k, on) => { if (on && !held.has(k)) { held.add(k); await kev('keyDown', k); } else if (!on && held.has(k)) { held.delete(k); await kev('keyUp', k); } };
    while (Date.now() - t0 < o.max * 1000) {
      const r = await cdp('Runtime.evaluate', { expression: 'window.HS.tele||null', returnByValue: true }); const now = r.result?.value; await sleep(28);
      if (!now) continue;
      if (now.mode === 5) { log.push('RESULT'); break; }
      past.push(now); if (past.length > o.late) past.shift(); const q = past[0];
      if (now.st === 2 && was !== 2) { downs++; log.push(`${now.why} ${now.s | 0} m ${now.t.toFixed(0)} s v${q.v | 0} d${q.d.toFixed(1)} bike ${now.bike | 0}`); } was = now.st;
      if (now.t > last + 10) { last = now.t; places.push(now.pl); if (o.shots) { const c = await cdp('Page.captureScreenshot', { format: 'jpeg', quality: 80 }); fs.writeFileSync(`${o.shots}_${String(n++).padStart(2, '0')}.jpg`, Buffer.from(c.data, 'base64')); } }
      if (now.st === 2) { for (const k of [...held]) await hold(k, false); await kev('keyDown', 'j'); await sleep(50); await kev('keyUp', 'j'); await sleep(60); continue; }
      const risk = x => { let c = 0;       // would I hit something over there in the next three seconds?
        for (const [ds, d, al, w, l] of q.cars) { const gap = ds - l / 2; if (ds < -l / 2 - 2 || ds > 190) continue; const cl = q.v - al; if (Math.abs(x - d) < w / 2 + .8 && cl > .5) { const tt = Math.max(gap, 0) / cl; if (tt < 3) c += (3 - tt) * 9; } if (Math.abs(ds) < l / 2 + 4 && (d - q.d) * (d - x) < 0) c += 25; }
        return c; };
      const opts = [-3.3, 1.65, 3.3, 5.0, 8.0].filter(x => Math.abs(x) < q.lim[x > 0 ? 1 : 0] - .6); let best = 3.3, bc = 1e9;
      for (const x of opts) { const c = Math.abs(x - q.d) * .5 + (x < 0 ? 4 : 0) + (x > 7 ? 1.2 : 0) + risk(x); if (c < bc) { bc = c; best = x; } }
      const near = q.rid.find(e => Math.abs(e[0]) < 5);
      if (near && o.skill > .5) { const x = Math.max(.9, Math.min(6.4, near[1] + (q.d > near[1] ? 1.35 : -1.35))); if (risk(x) < 1) best = x; }
      const e = best - q.d - q.k * q.v * q.v * .02; await hold('ArrowRight', e > .45); await hold('ArrowLeft', e < -.45);
      const danger = q.cars.some(([ds, d, al, w, l]) => ds > 0 && Math.abs(q.d - d) < w / 2 + .5 && (ds - l / 2) / Math.max(q.v - al, .1) < .9);
      await hold('ArrowUp', !danger); await hold('ArrowDown', danger);
      await hold('Space', q.rage > (held.has('Space') ? .05 : .5) && !danger && Math.abs(q.k) < .006);
      if (near && Math.abs(near[0]) < 2 && Math.abs(near[1] - q.d) < 2.2 && Date.now() - busy > 420) { busy = Date.now(); const k = Math.random() < .3 ? 'k' : 'j'; await kev('keyDown', k); await sleep(30); await kev('keyUp', k); hits++; }
    }
    for (const k of [...held]) await hold(k, false);
    const f = (await cdp('Runtime.evaluate', { expression: 'window.HS.tele', returnByValue: true })).result?.value || {};
    console.log('RIDE', JSON.stringify({ place: f.pl, time: +(f.t || 0).toFixed(1), at: f.s | 0, end: f.end, cash: f.cash, bike: f.bike | 0, blows: hits, downs, places: places.join(' '), log }));
  }
  else if (op === 'size') await cdp('Emulation.setDeviceMetricsOverride', { width: a, height: b, deviceScaleFactor: 1, mobile: false });
}
clearTimeout(limit); bye(0);
