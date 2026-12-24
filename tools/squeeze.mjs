// Makes the downloadable game: build/game (Godot's export) -> web/ (a third of the size; the page unpacks it itself).
// node tools/squeeze.mjs <from> <to>             needs nothing but Node; tools/build.sh calls it
import fs from 'node:fs'; import path from 'node:path'; import z from 'node:zlib'; import vm from 'node:vm'; import os from 'node:os'; import { promisify } from 'node:util';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
const here = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const mod = { exports: {} }; vm.runInNewContext(fs.readFileSync(path.join(here, 'shell/unpack.js'), 'utf8'), { module: mod, Uint8Array, Float32Array, Uint32Array, Math });
const { LAYOUTS, SIZE, SHIFT, restore } = mod.exports;
const PART = 18e6;       // raw bytes in one download, about
const F = new Float32Array(1), FB = Buffer.from(F.buffer);

// The opposite of restore().  Returns null when a column does not hold what the layout says.
function arrange(layout, d) {
	const cols = LAYOUTS[layout]; if (!cols) return d;
	let stride = 0; for (const t of cols) stride += SIZE[t];
	const n = d.length, rows = Math.floor(n / stride), o = Buffer.allocUnsafe(n); let r = 0, c = 0;
	for (const t of cols) {
		let q = c, v = 0;
		if (t === 'B') for (let i = 0; i < rows; i++, q += stride) o[r + i] = d[q];
		else if (t === 'b') for (let i = 0; i < rows; i++, q += stride) { o[r + i] = d[q] - v; v = d[q]; }
		else if (t === 's') for (let i = 0; i < rows; i++, q += stride) { const x = d[q] | (d[q + 1] << 8), e = ((x - v) << 16) >> 16, u = ((e << 1) ^ (e >> 31)) & 65535; o[r + i] = u & 255; o[r + rows + i] = u >> 8; v = x; }
		else {
			const m = Math.pow(2, SHIFT[t]);
			for (let i = 0; i < rows; i++, q += stride) {
				FB[0] = d[q]; FB[1] = d[q + 1]; FB[2] = d[q + 2]; FB[3] = d[q + 3]; const x = F[0] * m;
				if (!Number.isInteger(x) || Math.abs(x) > 5e8 || Object.is(x, -0)) return null;
				const e = (x - v) | 0, u = ((e << 1) ^ (e >> 31)) >>> 0; o[r + i] = u & 255; o[r + rows + i] = (u >>> 8) & 255; o[r + 2 * rows + i] = (u >>> 16) & 255; o[r + 3 * rows + i] = u >>> 24; v = x;
			}
		}
		r += rows * SIZE[t]; c += SIZE[t];
	}
	d.copy(o, rows * stride, rows * stride); return o;
}
const L = (...a) => [0, ...a.map(x => { const i = LAYOUTS.indexOf(x); if (i < 0) throw new Error('no layout ' + x); return i; })];
const TRY = { pos: L('aaa', 'ddd'), nrm: L('ss', 'bbbb', 'BBBB'), attr: L('bbbb8888', 'BBBB8888', 'bbbbaaaa', 'BBBBaaaa', 'bbbbbbbbbbbbbbbbbbbb', 'BBBBBBBBBBBBBBBBBBBB'), idx: L('s', 'sss', 'BB'), cpos: L('ssss', 'sssBB'), cattr: L('BBBBBBBBBBBB', 'bbbbbbbbbbbb', 'BBBBssss', 'bbbbssss'), skin: L('BBBBBBBBBBBBBBBB', 'ssssssss'), inst: L('aaaaaaaaaaaaaaaaaaaa'), num: L('8', 'a', 'BBBB', 'bbbb', 's'), any: L('ss', 's', 'bbbb', 'BBBB', 'bbbbbbbb', 'BBBBBBBB', 'ssss', 'BBBBBBBBBBBB', 'bbbbbbbbbbbb', 'BB') };

// Where the tables are inside the pck: [offset, length, what kind]
function tables(b) {
	const out = []; let p = 96; const u32 = o => b.readUInt32LE(o), n = u32(p); p += 4; const base = Number(b.readBigUInt64LE(24));
	const files = []; for (let i = 0; i < n; i++) { const k = u32(p); const name = b.toString('utf8', p + 4, p + 4 + k).replace(/\0+$/, ''); p += 4 + k; files.push({ name, o: base + Number(b.readBigUInt64LE(p)), s: Number(b.readBigUInt64LE(p + 8)) }); p += 36; }
	const find = (key, from, to) => { const i = b.subarray(from, to).indexOf(key + '\0', 0, 'latin1'); return i < 0 ? -1 : from + i + key.length + 1; };
	for (const { name, o, s } of files) {
		const e = o + s;
		if (name.endsWith('.scn')) {
			let q = o;
			while ((q = find('vertex_data', q, e)) > 0) {
				if (u32(q) !== 31) continue; const len = u32(q + 4), at = q + 8; q = at + len;
				const c = find('vertex_count', q, Math.min(e, q + 64)); const vc = c > 0 && u32(c) === 3 ? u32(c + 4) : 0; if (!vc) continue;
				const ad = find('attribute_data', c, Math.min(e, c + 200)), small = ad > 0 && u32(ad) === 31 && u32(ad + 4) === vc * 12;      // Godot's compact corners
				if (small && len === vc * 12) out.push([at, vc * 8, 'cpos'], [at + vc * 8, vc * 4, 'nrm']);
				else if (len === vc * 16 || len === vc * 20 || len === vc * 12) { out.push([at, vc * 12, 'pos']); if (len > vc * 12) out.push([at + vc * 12, len - vc * 12, 'nrm']); } else out.push([at, len, 'any']);
				let end = find('vertex_data', q, e); if (end < 0) end = e;
				for (const [key, kind] of [['skin_data', 'skin'], ['attribute_data', 'attr'], ['index_data', 'idx']]) { const k = find(key, c, end); if (k > 0 && u32(k) === 31) { const m = u32(k + 4); out.push([k + 8, m, kind === 'attr' && m !== vc * 20 ? (m === vc * 12 ? 'cattr' : 'any') : kind]); q = Math.max(q, k + 8 + m); } }
				let k = q; while ((k = find('index_data', k, end)) > 0) { if (u32(k) === 31) { const m = u32(k + 4); out.push([k + 8, m, 'idx']); k += 8 + m; q = k; } }
			}
		} else if (name.startsWith('tracks/')) {
			const j = u32(o), head = JSON.parse(b.toString('utf8', o + 4, o + 4 + j)), body = o + 4 + j; const g0 = Math.min(...head.groups.map(g => g.o)) * 4, g1 = Math.max(...head.groups.map(g => (g.o + g.n * 20) * 4));
			for (const [at, cnt] of Object.values(head.arr)) out.push([body + at, cnt * 4 <= e - body - at ? cnt * 4 : cnt, 'num']);
			for (let i = g0; i < g1; i += 80 * 1600) out.push([body + i, Math.min(80 * 1600, g1 - i), 'inst']);
		}
	}
	out.sort((a, c) => a[0] - c[0]);
	const all = []; let at = 0; const gap = (a, c) => { for (let i = a; i < c; i += 65536) all.push([i, Math.min(65536, c - i), c - a < 600 ? 'raw' : 'any']); };
	for (const t of out) { if (t[0] < at || t[1] < 64) continue; gap(at, t[0]); all.push(t); at = t[0] + t[1]; }
	gap(at, b.length); return all;
}

if (!isMainThread) {
	const { buf, jobs } = workerData; const all = Buffer.from(buf);
	for (const job of jobs) {
		const head = [], body = []; const use = {};
		for (const [at, len, kind] of job.t) {
			const d = all.subarray(at, at + len); let best = 0, keep = d; const bite = d.subarray(0, 40000);
			const rank = kind === 'raw' ? [] : TRY[kind].map(k => { const t = arrange(k, bite); return [t ? z.deflateRawSync(t, { level: 3 }).length : Infinity, k]; }).filter(r => r[0] < Infinity).sort((x, y) => x[0] - y[0]);      // a bite tells which layout suits it
			for (const [, k] of rank) { const t = arrange(k, d); if (t) { best = k; keep = t; break; } }
			if (best) { const back = new Uint8Array(len); restore(best, keep, 0, back, 0, len); if (Buffer.compare(Buffer.from(back.buffer), d) !== 0) throw new Error('a table does not come back the same: ' + LAYOUTS[best]); }
			head.push(((best << 24) | len) >>> 0); body.push(Buffer.from(keep)); const u = use[kind + ':' + LAYOUTS[best]] ||= [0, 0]; u[0] += len; if (workerData.verbose) u[1] += z.deflateRawSync(keep, { level: 4 }).length;
		}
		const h = Buffer.from(new Uint32Array([head.length, ...head]).buffer), raw = Buffer.concat([h, ...body]);
		parentPort.postMessage({ id: job.id, at: job.t[0][0], size: raw.length, gz: z.gzipSync(raw, { level: 9, memLevel: 9 }), use });
	}
} else {
	const src = path.resolve(process.argv[2] || path.join(here, 'build/game')), dst = path.resolve(process.argv[3] || path.join(here, 'web')); const t0 = Date.now();
	const pck = fs.readFileSync(path.join(src, 'index.pck')); const shared = new SharedArrayBuffer(pck.length); Buffer.from(shared).set(pck);
	const jobs = []; let cur = null, sum = 0; for (const t of tables(pck)) { if (!cur || sum > PART) { cur = { id: jobs.length, t: [] }; jobs.push(cur); sum = 0; } cur.t.push(t); sum += t[1]; }
	const nw = Math.min(jobs.length, Math.max(2, os.cpus().length - 2)); const done = [];
	await Promise.all(Array.from({ length: nw }, (_, w) => new Promise((ok, no) => { const wk = new Worker(new URL(import.meta.url), { workerData: { buf: shared, jobs: jobs.filter((_, i) => i % nw === w), verbose: !!process.env.VERBOSE } }); wk.on('message', m => done.push(m)); wk.on('error', no); wk.on('exit', ok); })));
	done.sort((a, b) => a.id - b.id);
	const wasm = fs.readFileSync(path.join(src, 'index.wasm')); const wgz = await promisify(z.gzip)(wasm, { level: 9, memLevel: 9 });
	fs.rmSync(dst, { recursive: true, force: true }); fs.mkdirSync(path.join(dst, 'game'), { recursive: true });
	const parts = done.map(p => { const url = `game/road${String(p.id).padStart(2, '0')}.bin`; fs.writeFileSync(path.join(dst, url), p.gz); return { url, size: p.size, at: p.at, packed: p.gz.length }; });
	fs.writeFileSync(path.join(dst, 'game/engine.bin'), wgz);
	const plan = { parts, total: pck.length, engine: { url: 'game/engine.bin', size: wasm.length, packed: wgz.length }, packed: wgz.length + parts.reduce((a, p) => a + p.packed, 0) };
	const list = path.join(src, 'shaders.bin'); if (fs.existsSync(list)) plan.shaders = { url: 'shaders.bin', size: z.gunzipSync(fs.readFileSync(list)).length };
	for (const f of fs.readdirSync(src)) if (!/^index\.(pck|wasm|html|png)$|^\./.test(f)) fs.cpSync(path.join(src, f), path.join(dst, f), { recursive: true });
	fs.copyFileSync(path.join(here, 'shell/unpack.js'), path.join(dst, 'unpack.js'));
	const html = fs.readFileSync(path.join(src, 'index.html'), 'utf8'); if (!html.includes('const PLAN = null;')) throw new Error('the page has no place for the plan');
	fs.writeFileSync(path.join(dst, 'index.html'), html.replace('const PLAN = null;', () => 'const PLAN = ' + JSON.stringify(plan) + ';'));
	const size = d => fs.readdirSync(d, { withFileTypes: true }).reduce((a, e) => a + (e.isDirectory() ? size(path.join(d, e.name)) : fs.statSync(path.join(d, e.name)).size), 0);
	console.log(`game ${(pck.length / 1e6).toFixed(1)} -> ${((plan.packed - wgz.length) / 1e6).toFixed(1)} MB in ${parts.length} parts, engine ${(wasm.length / 1e6).toFixed(1)} -> ${(wgz.length / 1e6).toFixed(1)} MB, whole folder ${(size(dst) / 1e6).toFixed(1)} MB, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
	if (process.env.VERBOSE) { const u = {}; for (const p of done) for (const k in p.use) { const a = u[k] ||= [0, 0]; a[0] += p.use[k][0]; a[1] += p.use[k][1]; } for (const [k, a] of Object.entries(u).sort((a, b) => b[1][1] - a[1][1])) console.log(k.padEnd(28), (a[0] / 1e6).toFixed(2).padStart(8), '->', (a[1] / 1e6).toFixed(2)); }
}
