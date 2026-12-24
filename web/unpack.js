// Unpacks the squeezed game that tools/squeeze.mjs writes.
// Models are tables: every row a corner, every column a number.  The download stores each column on its own, as the
// difference from the row above, which ordinary gzip packs about three times better than the table itself.
(root => {
'use strict';
// A layout names the columns of one row:  B byte as it is, b byte difference, s 16 bit difference,
// 8 a f d = a 32 bit fraction that is a whole number of 1/256, 1/1024, 1/8192 or 1/65536.
const LAYOUTS = ['', 'aaa', 'ddd', 'ss', 'bbbb', 'BBBB', 'bbbb8888', 'BBBB8888', 'bbbbaaaa', 'BBBBaaaa', 's', 'sss', 'aaaaaaaaaaaaaaaaaaaa', 'ssssssss', 'BBBBBBBBBBBBBBBB',
	'8', 'a', 'd', 'bbbbbbbb', 'BBBBBBBB', 'bbbbbbbbbbbb', 'BBBBBBBBBBBB', 'ssss', '888', 'f', 'bbbbbbbbbbbbbbbbbbbb', 'BBBBBBBBBBBBBBBBBBBB', 'bbbbbbbbbbbbbbbb', 'BB', 'BBBBssss', 'bbbbssss', 'sssB', 'sssBB'];
const SIZE = { B: 1, b: 1, s: 2, 8: 4, a: 4, d: 4, f: 4 }, SHIFT = { 8: 8, a: 10, d: 13, f: 16 };
const F = new Float32Array(1), FB = new Uint8Array(F.buffer);

// Puts one table back: n bytes from a[at...] into o[to...]
function restore(layout, a, at, o, to, n) {
	const cols = LAYOUTS[layout];
	let stride = 0, r = at, c = to;
	for (const t of cols) stride += SIZE[t];
	const rows = stride ? Math.floor(n / stride) : 0;
	for (const t of cols) {
		let q = c, v = 0;
		if (t === 'B') for (let i = 0; i < rows; i++, q += stride) o[q] = a[r + i];
		else if (t === 'b') for (let i = 0; i < rows; i++, q += stride) o[q] = v = (v + a[r + i]) & 255;
		else if (t === 's') for (let i = 0; i < rows; i++, q += stride) {
			const z = a[r + i] | (a[r + rows + i] << 8);
			v = (v + ((z >> 1) ^ -(z & 1))) & 65535;
			o[q] = v & 255; o[q + 1] = v >> 8;
		}
		else {
			const m = Math.pow(2, -SHIFT[t]), r1 = r + rows, r2 = r1 + rows, r3 = r2 + rows;
			for (let i = 0; i < rows; i++, q += stride) {
				const z = a[r + i] | (a[r1 + i] << 8) | (a[r2 + i] << 16) | (a[r3 + i] << 24);
				v = (v + ((z >>> 1) ^ -(z & 1))) | 0;
				F[0] = v * m;
				o[q] = FB[0]; o[q + 1] = FB[1]; o[q + 2] = FB[2]; o[q + 3] = FB[3];
			}
		}
		r += rows * SIZE[t]; c += SIZE[t];
	}
	const done = rows * stride;
	if (done < n) o.set(a.subarray(at + done, at + n), to + done);
}

// address -> bytes, counting packed bytes as they arrive
async function gunzip(url, size, tick) {
	const res = await fetch(url);
	if (!res.ok) throw new Error(url + ' did not arrive (' + res.status + ')');
	const meter = new TransformStream({ transform(c, q) { tick(c.byteLength); q.enqueue(c); } });
	const rd = res.body.pipeThrough(meter).pipeThrough(new DecompressionStream('gzip')).getReader();
	const out = new Uint8Array(size);
	let n = 0;
	for (;;) {
		const { done, value } = await rd.read();
		if (done) break;
		out.set(value, n); n += value.length;
	}
	if (n !== size) throw new Error(url + ' arrived damaged');
	return out;
}

// A part = how many tables, then for each table its layout (top 8 bits) and length (24 bits), then the tables.
async function unpack(parts, total, tick) {
	const out = new Uint8Array(total);
	await Promise.all(parts.map(async p => {
		const a = await gunzip(p.url, p.size, tick), head = new Uint32Array(a.buffer, 0, 1 + new Uint32Array(a.buffer, 0, 1)[0]);
		let r = head.length * 4, w = p.at;
		for (let i = 1; i < head.length; i++) {
			const n = head[i] & 0xffffff;
			restore(head[i] >>> 24, a, r, out, w, n);
			r += n; w += n;
			if (i % 64 === 0) await 0;
		}
	}));
	return out;
}

// A graphics driver turns every shader into its own code the first time it meets it.  Godot waits for them one by one, which is
// ten seconds or more on somebody's first visit.  Asked for all together, while the game is still arriving, they take about two,
// and Godot finds them done.  tools/shaders.mjs writes the list: shared lines, texts as [first line, how many] runs, programs.
async function shaders(file, tick) {
	const gl = document.createElement('canvas').getContext('webgl2'), par = gl && gl.getExtension('KHR_parallel_shader_compile');
	if (!par) return () => {};
	const list = JSON.parse(new TextDecoder().decode(await gunzip(file.url, file.size, () => {}))), lines = list.lines.split('\n'), made = {};
	const make = (type, i) => {
		if (made[i]) return made[i];
		const runs = list.texts[i], text = [], s = made[i] = gl.createShader(type);
		for (let r = 0; r < runs.length; r += 2) for (let n = 0; n < runs[r + 1]; n++) text.push(lines[runs[r] + n]);
		gl.shaderSource(s, text.join('\n')); gl.compileShader(s);
		return s;
	};
	const all = list.programs.map(([v, f, out]) => {
		const p = gl.createProgram();
		gl.attachShader(p, make(gl.VERTEX_SHADER, v)); gl.attachShader(p, make(gl.FRAGMENT_SHADER, f));
		if (out) gl.transformFeedbackVaryings(p, out[0], out[1]);
		gl.linkProgram(p);
		return p;
	});
	gl.flush();
	const end = performance.now() + 25000;
	for (let left = all; left.length && performance.now() < end && !gl.isContextLost();) {
		await new Promise(r => setTimeout(r, 40));
		left = left.filter(p => !gl.getProgramParameter(p, par.COMPLETION_STATUS_KHR) || void gl.getProgramParameter(p, gl.LINK_STATUS));
		tick(1 - left.length / all.length);
	}
	return () => { const x = gl.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); };      // call it once the game has its own
}
Object.assign(root, { LAYOUTS, SIZE, SHIFT, restore, gunzip, unpack, shaders });
})(typeof module === 'object' ? module.exports : (window.HSpack = {}));
