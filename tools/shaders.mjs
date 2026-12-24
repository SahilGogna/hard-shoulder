// Writes the list of every shader program the game uses, so the page can have them compiled while the game is still arriving.
// node shaders.mjs <web folder> <list.bin>        plays the menu and all four roads in headless Chrome and listens in
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import z from 'node:zlib'; import { spawn } from 'node:child_process';
const root = path.resolve(process.argv[2]), out = process.argv[3], bin = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
if (!fs.existsSync(bin)) { console.log('  no Chrome here: set CHROME to its program'); process.exit(1); }
const mime = { '.html': 'text/html', '.js': 'text/javascript' }, sleep = t => new Promise(r => setTimeout(r, t));
const srv = http.createServer((q, r) => {
	const p = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html'));
	if (!p.startsWith(root) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); }
	r.writeHead(200, { 'Content-Type': mime[path.extname(p)] || 'application/octet-stream', 'Content-Length': fs.statSync(p).size }); fs.createReadStream(p).pipe(r);
});
await new Promise(r => srv.listen(0, '127.0.0.1', r));
const prof = fs.mkdtempSync(path.join(process.env.TMPDIR_DRIVE || os.tmpdir(), 'hs-list-'));
const chrome = spawn(bin, ['--headless=new', '--enable-gpu', '--ignore-gpu-blocklist', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-sync', '--mute-audio', '--remote-debugging-port=0', `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
const bye = c => { try { chrome.kill('SIGKILL'); } catch {} srv.close(); setTimeout(() => { try { fs.rmSync(prof, { recursive: true, force: true }); } catch {} process.exit(c); }, 200); };
let ap; for (let i = 0; i < 100; i++) { try { ap = fs.readFileSync(path.join(prof, 'DevToolsActivePort'), 'utf8').split('\n'); if (ap[1]) break; } catch {} await sleep(100); }
if (!ap?.[1]) { console.log('  Chrome did not start'); bye(1); await sleep(1e6); }

const LISTEN = `(() => { const P = WebGL2RenderingContext.prototype, src = new WeakMap(), sh = new WeakMap(), tf = new WeakMap(), odd = new Set(); window.LIST = [];
	const on = (n, f) => { const o = P[n]; P[n] = function (...a) { f.call(this, ...a); return o.apply(this, a); }; };
	on('shaderSource', (s, t) => src.set(s, t));
	on('attachShader', function (p, s) { sh.set(p, { ...sh.get(p), [this.getShaderParameter(s, this.SHADER_TYPE) === this.VERTEX_SHADER ? 'v' : 'f']: s }); });
	on('transformFeedbackVaryings', (p, v, m) => tf.set(p, [[...v], m])); on('bindAttribLocation', p => odd.add(p));
	on('linkProgram', p => { const s = sh.get(p); if (!odd.has(p)) LIST.push([src.get(s.v), src.get(s.f), tf.get(p) || 0]); }); })()`;
const visit = async (url, wait) => {
	const t = await (await fetch(`http://127.0.0.1:${ap[0]}/json/new?about:blank`, { method: 'PUT' })).json(), ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
	let id = 0, ready = false; const pend = new Map();
	ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { pend.get(m.id)?.(m.result || m.error); pend.delete(m.id); } else if (m.method === 'Runtime.consoleAPICalled' && m.params.args.some(a => String(a.value).includes('READY'))) ready = true; };
	const cdp = (method, params = {}) => new Promise(r => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
	await cdp('Runtime.enable'); await cdp('Page.enable'); await cdp('Page.addScriptToEvaluateOnNewDocument', { source: LISTEN });
	await cdp('Emulation.setDeviceMetricsOverride', { width: 960, height: 540, deviceScaleFactor: 1, mobile: false });
	await cdp('Page.navigate', { url: `http://127.0.0.1:${srv.address().port}/${url}` });
	const t0 = Date.now(); while (!ready && Date.now() - t0 < 70000) await sleep(50); await sleep(wait);
	const r = await cdp('Runtime.evaluate', { expression: 'JSON.stringify(LIST)', returnByValue: true }); ws.close(); await fetch(`http://127.0.0.1:${ap[0]}/json/close/${t.id}`);
	if (!ready) throw new Error('the game did not start at ' + url);
	return JSON.parse(r.result.value);
};
try {
	const first = await visit('?nowarm&fresh', 1500);
	const rest = []; for (const t of ['saltback', 'kiln', 'mercy', 'widow']) rest.push(await visit(`?nowarm&race=${t}&skip&auto&fresh&nofocus`, 4000));      // one after the other: Chrome only draws the page in front
	const seen = new Set(), line = new Map(), lines = [], text = new Map(), texts = [], programs = [];
	const row = l => { let i = line.get(l); if (i === undefined) { line.set(l, i = lines.length); lines.push(l); } return i; };
	const put = t => { let i = text.get(t); if (i !== undefined) return i; text.set(t, i = texts.length); const r = [];
		for (const l of t.split('\n').map(row)) { const n = r.length; if (n && r[n - 2] + r[n - 1] === l) r[n - 1]++; else r.push(l, 1); } texts.push(r); return i; };
	for (const p of [...first, ...rest.flat()]) { const k = JSON.stringify(p); if (seen.has(k)) continue; seen.add(k); programs.push([put(p[0]), put(p[1]), ...(p[2] ? [p[2]] : [])]); }
	const raw = Buffer.from(JSON.stringify({ lines: lines.join('\n'), texts, programs })), gz = z.gzipSync(raw, { level: 9 }); gz.fill(0, 4, 8);
	fs.writeFileSync(out, gz); console.log(`  ${programs.length} shader programs (${first.length} at the start), ${(gz.length / 1e3).toFixed(0)} KB`); bye(0);
} catch (e) { console.log('  ' + e.message); bye(1); }
