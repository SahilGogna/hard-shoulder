// Hard Shoulder: the mixing desk.  Plays sounds that were synthesized offline (see /sound), positions them, and rides the faders.
// The game calls HS.snd.* ; sixty times a second it sends one line of numbers describing what the bike is doing.
(() => {
'use strict';
const HS = (window.HS = window.HS || {});
const AC = window.AudioContext || window.webkitAudioContext;
const BAND = [0.20, 0.42, 0.68, 0.96];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const mixv = (a, b, t) => a + (b - a) * clamp(t, 0, 1);

class Loop {
	// A sound that never ends.  Costs nothing while it is silent.
	constructor(s, name, bus, filtered) {
		this.s = s; this.name = name; this.bus = bus; this.filtered = filtered;
		this.src = null; this.g = 0; this.r = 1; this.p = 0; this.c = 0; this.idle = 0;
	}
	start() {
		const s = this.s, x = s.ctx, b = s.pick(this.name);
		if (!b) return false;
		this.src = x.createBufferSource();
		this.src.buffer = b; this.src.loop = true;
		this.gain = x.createGain(); this.gain.gain.value = 0;
		let n = this.src;
		if (this.filtered) { this.f = x.createBiquadFilter(); this.f.type = 'lowpass'; this.f.Q.value = 0.4; this.f.frequency.value = 6000; n.connect(this.f); n = this.f; }
		n.connect(this.gain); n = this.gain;
		if (x.createStereoPanner) { this.pan = x.createStereoPanner(); n.connect(this.pan); n = this.pan; }
		n.connect(this.bus);
		this.src.start(0, Math.random() * b.duration);
		this.g = 0; this.r = 0; this.p = 9; this.c = 0;
		return true;
	}
	set(g, r = 1, p = 0, c = 0, tau = 0.035) {
		if (g < 0.0012) {
			if (!this.src) return;
			if (this.g !== 0) { this.gain.gain.setTargetAtTime(0, this.s.ctx.currentTime, 0.05); this.g = 0; }
			if (++this.idle > 90) this.stop();
			return;
		}
		this.idle = 0;
		if (!this.src && !this.start()) return;
		const t = this.s.ctx.currentTime;
		if (Math.abs(g - this.g) > 0.004 * (g + 0.02)) { this.gain.gain.setTargetAtTime(g, t, tau); this.g = g; }
		r = clamp(r, 0.05, 6);
		if (Math.abs(r - this.r) > 0.0008 * r) { this.src.playbackRate.setTargetAtTime(r, t, this.r ? 0.02 : 0.001); this.r = r; }
		if (this.pan && Math.abs(p - this.p) > 0.01) { this.pan.pan.setTargetAtTime(clamp(p, -1, 1), t, 0.03); this.p = p; }
		if (this.f && c && Math.abs(c - this.c) > 0.01 * c) { this.f.frequency.setTargetAtTime(c, t, 0.03); this.c = c; }
	}
	stop() {
		if (!this.src) return;
		try { this.src.stop(); } catch (e) { /* already gone */ }
		(this.pan || this.gain).disconnect();
		this.src = null; this.g = 0;
	}
}

class Engine {
	// Four recordings of the same motor at different speeds, blended by where the needle is.
	constructor(s, bus, bands) { this.s = s; this.bus = bus; this.bands = bands; this.tone = -1; this.v = []; }
	set(tone, rpm, load, g, pan, dop, dull = 1) {
		if (tone !== this.tone) {
			const old = this.v; old.forEach(q => q.set(0)); setTimeout(() => old.forEach(q => q.stop()), 400);
			this.tone = tone;
			this.v = tone < 0 ? [] : this.bands.map(b => new Loop(this.s, `eng${tone}_${b}`, this.bus, true));
		}
		if (tone < 0) return;
		const f = 0.125 + 0.90 * rpm;
		const cut = (520 + 1500 * rpm + (2200 + 9500 * rpm) * load * load) * dull;
		const L = g * (0.40 + 0.60 * load) * (0.55 + 0.45 * rpm);
		this.bands.forEach((b, i) => {
			const c = BAND[b], lo = i ? BAND[this.bands[i - 1]] : 0, hi = i < this.bands.length - 1 ? BAND[this.bands[i + 1]] : 9;
			let w = 1;
			if (f < c && lo) w = clamp(Math.log(f / lo) / Math.log(c / lo), 0, 1);
			else if (f > c && hi < 9) w = clamp(1 - Math.log(f / c) / Math.log(hi / c), 0, 1);
			this.v[i].set(L * Math.sin(w * Math.PI / 2), f / c * dop, pan, cut, 0.03);
		});
	}
	off() { this.v.forEach(q => q.set(0)); }
}

class Desk {
	constructor() {
		this.buf = {}; this.last = {}; this.when = {}; this.vol = { music: 0.7, sfx: 0.9 };
		this.songs = {}; this.now = null; this.want = ''; this.live = 0; this.ready = false; this.paused = false;
		this.duck = 1; this.duckTo = 0; this.heat = 0; this.slow = 1; this.down = 0; this.log = [];
	}
	boot(base) {
		this.base = base;
		if (!AC) return Promise.resolve();
		const x = this.ctx = new AC({ latencyHint: 'interactive' });
		const G = v => { const g = x.createGain(); g.gain.value = v; return g; };
		const LP = f => { const q = x.createBiquadFilter(); q.type = 'lowpass'; q.frequency.value = f; q.Q.value = 0.3; return q; };
		this.lim = x.createDynamicsCompressor();
		this.lim.threshold.value = -7; this.lim.ratio.value = 12; this.lim.attack.value = 0.002; this.lim.release.value = 0.14; this.lim.knee.value = 5;
		this.out = G(0.86); this.out.connect(this.lim); this.lim.connect(x.destination);
		this.fx = G(1); this.fxf = LP(20000); this.fx.connect(this.fxf); this.fxv = G(0.9); this.fxf.connect(this.fxv); this.fxv.connect(this.out);
		this.ui = G(0.9); this.ui.connect(this.out);
		this.mus = G(0.7); this.musf = LP(20000); this.musf.connect(this.mus); this.mus.connect(this.out);
		// concrete tube: a long tail with a slap off the far wall
		const n = x.sampleRate * 2.4 | 0, ir = x.createBuffer(2, n, x.sampleRate);
		for (let c = 0; c < 2; c++) {
			const d = ir.getChannelData(c); let y = 0;
			for (let i = 0; i < n; i++) { const t = i / x.sampleRate, k = 0.55 * Math.exp(-t * 1.1) + 0.05; y += k * ((Math.random() * 2 - 1) - y); d[i] = y * Math.exp(-t * 2.9) * (t < 0.012 ? 0 : 1); }
			for (const [t, a] of [[0.021, 0.8], [0.034, -0.6], [0.052, 0.5], [0.083, -0.35], [0.131, 0.25]]) d[(t + c * 0.0031) * x.sampleRate | 0] += a;
		}
		this.tube = x.createConvolver(); this.tube.buffer = ir; this.send = G(0); this.fx.connect(this.send); this.send.connect(this.tube); this.tube.connect(this.fxf);
		const wake = () => { if (x.state !== 'running') x.resume(); };
		for (const e of ['pointerdown', 'keydown', 'touchend', 'mousedown']) window.addEventListener(e, wake, { capture: true, passive: true });
		document.addEventListener('visibilitychange', () => { if (document.hidden) x.suspend(); else x.resume(); });
		this.eng = new Engine(this, this.fx, [0, 1, 2, 3]);
		this.riv = [0, 1, 2].map(() => new Engine(this, this.fx, [1, 2]));
		const L = (name, f) => new Loop(this, name, this.fx, f);
		this.l = { lo: L('wind_lo'), hi: L('wind_hi'), skid: L('skid'), gravel: L('gravel', true), ribs: L('ribs'), slide: L('slide', true), nerve: L('nerve'), siren: L('siren', true), rain: L('rain'), crowd: L('crowd', true) };
		this.car = [0, 1].map(() => ({ kind: -1, loop: null }));
		return fetch(base + 'fx.json').then(r => r.json()).then(j => { this.map = j.fx; this.songLen = j.songs; return fetch(base + 'fx.bin'); }).then(r => r.arrayBuffer()).then(all => {
			const jobs = [];
			for (const k in this.map) this.map[k].forEach(([o, z], i) => jobs.push(this.decode(all.slice(o, o + z)).then(b => { (this.buf[k] = this.buf[k] || [])[i] = b; })));
			return Promise.all(jobs);
		}).then(() => { this.ready = true; });
	}
	decode(b) { return new Promise((ok, no) => { const p = this.ctx.decodeAudioData(b, ok, no); if (p && p.catch) p.catch(no); }); }
	pick(k) {
		const v = this.buf[k];
		if (!v || !v.length) return null;
		let i = Math.random() * v.length | 0;
		if (v.length > 1 && i === this.last[k]) i = (i + 1) % v.length;
		this.last[k] = i;
		return v[i];
	}
	one(k, vol, rate, pan, cut, bus) {
		if (!this.ready || this.ctx.state !== 'running' || this.live > 30) return;
		const t = this.ctx.currentTime, w = `${k}|${Math.round(pan * 2)}`;
		if (t - (this.when[w] || -1) < 0.045) return;
		this.when[w] = t;
		const b = this.pick(k); if (!b) { this.log.push('missing ' + k); return; }
		const x = this.ctx, s = x.createBufferSource(), g = x.createGain();
		s.buffer = b; s.playbackRate.value = clamp(rate, 0.2, 4); g.gain.value = vol;
		let n = s;
		if (cut && cut < 16000) { const f = x.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = cut; f.Q.value = 0.3; n.connect(f); n = f; }
		n.connect(g); n = g;
		if (pan && x.createStereoPanner) { const p = x.createStereoPanner(); p.pan.value = clamp(pan, -1, 1); n.connect(p); n = p; }
		n.connect(bus);
		this.live++;
		s.onended = () => { this.live--; n.disconnect(); };
		s.start();
	}
	// ---- called by the game
	play(k, vol, rate) {
		const D = { ko: [1.3, 0.35], win: [3.6, 0.0], lose: [3.6, 0.0], go: [0.3, 0.8] }[k];
		if (D) this.hold(D[0], D[1]);
		this.one(k, vol, rate, 0, 0, k === 'ko' || k === 'whip' ? this.fx : this.ui);
	}
	at(k, vol, rate, pan, cut) { this.one(k, vol, rate * mixv(0.55, 1, this.slow), pan, cut, this.fx); }
	hold(sec, to) { this.duckTo = Math.max(this.duckTo, (this.ctx ? this.ctx.currentTime : 0) + sec); this.duck = to; }
	mix(music, sfx) { this.vol = { music, sfx }; if (this.ctx) this.faders(0.06); }
	hush(on) { this.paused = !!on; if (this.ctx) this.faders(0.08); }
	faders(tau) {
		const t = this.ctx.currentTime, held = t < this.duckTo ? this.duck : 1;
		const wet = this.paused ? 0 : this.slow;
		this.fxv.gain.setTargetAtTime(this.paused ? 0 : this.vol.sfx * this.vol.sfx * 1.05, t, tau);
		this.ui.gain.setTargetAtTime(this.vol.sfx * this.vol.sfx * 0.9, t, tau);
		this.mus.gain.setTargetAtTime(this.vol.music * this.vol.music * 1.15 * held * (this.paused ? 0.5 : 1) * mixv(0.55, 1, this.slow) * (1 - 0.35 * this.down), t, held < 1 ? 0.03 : 0.25);
		this.musf.frequency.setTargetAtTime(this.paused ? 420 : 420 * Math.pow(20000 / 420, clamp(wet, 0, 1) * (1 - 0.5 * this.down)), t, 0.09);
		this.fxf.frequency.setTargetAtTime(900 * Math.pow(20000 / 900, clamp(this.slow * 1.05, 0, 1)), t, 0.06);
		if (this.now) this.now.b.gain.setTargetAtTime(mixv(0.70, 1.55, this.heat), t, 0.6);
	}
	song(n) {
		if (!this.songs[n]) this.songs[n] = Promise.all(['a', 'b'].map(q => fetch(`${this.base}${n}_${q}.mp3`).then(r => r.arrayBuffer()).then(b => this.decode(b))));
		return this.songs[n];
	}
	cue(n) { if (this.ctx && n) this.song(n).catch(() => { delete this.songs[n]; }); }
	music(n) {
		if (!this.ctx || n === this.want) return;
		this.want = n;
		const x = this.ctx;
		if (this.now) { const o = this.now; o.g.gain.cancelScheduledValues(x.currentTime); o.g.gain.setTargetAtTime(0, x.currentTime, 0.22); setTimeout(() => { o.src.forEach(s => { try { s.stop(); } catch (e) { /* done */ } }); o.g.disconnect(); }, 1500); this.now = null; }
		if (!n) return;
		this.song(n).then(([a, b]) => {
			if (this.want !== n) return;
			const g = x.createGain(), gb = x.createGain(), len = this.songLen[n] / 44100, t = x.currentTime + 0.03;
			g.connect(this.musf); gb.connect(g); gb.gain.value = 0.7;
			const src = [a, b].map((q, i) => { const s = x.createBufferSource(); s.buffer = q; s.loop = true; s.loopStart = 0.25; s.loopEnd = 0.25 + len; s.connect(i ? gb : g); s.start(t, 0.5); return s; });
			this.now = { g, b: gb, src, n };
			for (const k in this.songs) if (k !== n && k !== 'title') delete this.songs[k];
		}).catch(e => { this.log.push('song ' + n + ' ' + e); delete this.songs[n]; this.want = ''; });
	}
	silence() { if (!this.ctx) return; this.eng.off(); this.riv.forEach(r => r.off()); for (const k in this.l) this.l[k].set(0); this.car.forEach(c => c.loop && c.loop.set(0)); }
	frame(str) {
		if (!this.ready || this.ctx.state !== 'running') return;
		const q = str.split(','); for (let i = 0; i < q.length; i++) q[i] = +q[i];
		const [vol, slow, tone, rpm, gas, shift, boost, v, air, skid, scrape, gravel, ribs, slide, tun, rain, crowd, cpan, heat, sg, sp, sr, helmet, down] = q;
		this.slow = slow; this.heat = heat; this.down = down;
		const tape = mixv(0.5, 1, slow), sp2 = clamp(v / 62, 0, 1.6);
		const load = clamp(gas, 0, 1) * (1 - 0.92 * shift);
		this.eng.set(tone, clamp(rpm + boost * 0.03, 0, 1.08), Math.max(load, boost), vol * (down ? 0.35 : 0.76) * (1 + 0.15 * boost), 0, tape * (1 + 0.02 * air), helmet ? 0.62 : 1);
		// shutting the throttle at speed makes it spit
		if (this.g0 > 0.6 && gas < 0.25 && rpm > 0.45 && !down) this.pops = 2 + Math.random() * 3 | 0;
		this.g0 = gas + (this.g0 - gas) * 0.6 || gas;
		if (this.pops > 0 && Math.random() < 0.22) { this.pops--; this.one('pop', vol * (0.15 + 0.35 * Math.random()), 0.8 + 0.5 * Math.random(), 0.01, 0, this.fx); }
		if (shift > 0.5 && !(this.s0 > 0.5)) this.one('shift', vol * 0.30, 0.9 + 0.2 * Math.random(), 0, 0, this.fx);
		if (boost && !this.b0) this.one('nerve_on', vol * 0.9, 1, 0, 0, this.fx);
		this.s0 = shift; this.b0 = boost;
		const l = this.l, k = helmet ? 1.35 : 1;
		l.lo.set(vol * 0.42 * k * Math.pow(sp2, 1.7), (0.75 + 0.45 * sp2) * tape);
		l.hi.set(vol * 0.17 * k * Math.pow(sp2, 2.6) * (1 + 0.5 * boost), (0.75 + 0.4 * sp2) * tape);
		l.skid.set(vol * 0.34 * skid, (0.86 + 0.22 * sp2) * tape);
		l.gravel.set(vol * 0.62 * gravel * clamp(v / 26, 0, 1), (0.7 + 0.6 * sp2) * tape, 0, 1800 + 9000 * sp2);
		l.ribs.set(vol * 0.55 * ribs, clamp(v / 30, 0.3, 2.4) * tape);
		l.slide.set(vol * 0.55 * Math.max(clamp(slide / 26, 0, 1), scrape), (0.75 + 0.35 * clamp(slide / 30, 0, 1)) * tape, 0, 2500 + 9000 * clamp(Math.max(slide, scrape * 30) / 30, 0, 1));
		l.nerve.set(vol * 0.50 * boost, tape * (1 + 0.1 * sp2), 0, 0, 0.08);
		l.siren.set(vol * sg, sr * tape, sp, 1200 + 9000 * clamp(sg * 3, 0, 1));
		l.rain.set(vol * rain * 0.22 * (1 - 0.8 * tun), tape);
		l.crowd.set(vol * 0.55 * crowd, tape, cpan, 1500 + 9000 * crowd, 0.1);
		let i = 24;
		for (const r of this.riv) { r.set(q[i], q[i + 1], 0.85, vol * q[i + 2] * 0.8, q[i + 3], q[i + 4] * tape, 0.85); i += 5; }
		for (const c of this.car) {
			if (q[i] !== c.kind) { if (c.loop) { const o = c.loop; o.set(0); setTimeout(() => o.stop(), 400); } c.kind = q[i]; c.loop = c.kind < 0 ? null : new Loop(this, c.kind ? 'truck' : 'car', this.fx, true); }
			if (c.loop) c.loop.set(vol * q[i + 1], q[i + 3] * tape, q[i + 2], 700 + 9000 * clamp(q[i + 1] * 2.2, 0, 1));
			i += 4;
		}
		const t = this.ctx.currentTime;
		if (Math.abs(tun - (this.t0 || 0)) > 0.01) { this.send.gain.setTargetAtTime(tun * 0.42, t, 0.12); this.t0 = tun; }
		if (!((this.n = (this.n || 0) + 1) % 3)) this.faders(0.05);
	}
}
HS.snd = new Desk();
})();
