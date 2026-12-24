// The road: asphalt, paint, wear, patches, rumble strips and rain are all computed from (lateral, along) metres.
// COLOR = (tunnel, bridge, street lamp light / 2, occlusion), UV2.x = baked sun.
uniform vec3 dust = vec3(0.30, 0.21, 0.13);
uniform float dust_amt = 1.0;
uniform vec3 shoulder = vec3(0.115, 0.058, 0.040);
uniform vec3 centre_col = vec3(0.72, 0.47, 0.07);
uniform float snow = 0.0;
uniform float puddles = 0.0;
varying vec4 v_c;
varying vec2 v_uv;
varying float v_sun;
varying vec3 v_wp;
varying vec3 v_n;

void vertex() {
	v_c = COLOR;
	v_uv = UV;
	v_sun = UV2.x;
	v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = MODEL_NORMAL_MATRIX * NORMAL;
}

float line(float x, float c, float w, float aa) { return smoothstep(w + aa, w - aa, abs(x - c)); }

void fragment() {
	vec3 n = normalize(v_n);
	vec3 vv = CAMERA_POSITION_WORLD - v_wp;
	float dist = length(vv);
	vec3 v = vv / dist;
	float d = v_uv.x, s = v_uv.y, ad = abs(d);
	float aa = max(fwidth(d) * 0.75, 0.004), as = max(fwidth(s) * 0.75, 0.01);
	float near = smoothstep(55.0, 6.0, dist), mid = smoothstep(260.0, 40.0, dist);
	float big = vn(v_wp.xz * 0.07), med = vn(v_wp.xz * vec2(0.6));
	vec2 g = vec2(0.0);
	float grain = 0.5;
	if (near > 0.01) {
		vec3 a = vnd(v_wp.xz * 38.0), b = vnd(v_wp.xz * 105.0);
		grain = a.x * 0.55 + b.x * 0.45;
		g = (a.yz * 0.16 + b.yz * 0.20) * near;
	}
	// asphalt
	vec3 c = vec3(0.060, 0.059, 0.060) * (0.78 + 0.34 * big + 0.22 * (med - 0.5)) * mix(1.0, 0.45 + 1.1 * grain, near);
	float rough = 0.78;
	// wheel tracks and the oily strip between them
	float lane = abs(mod(ad, 3.3) - 1.65);
	float on_lane = smoothstep(6.7, 6.5, ad);
	float track = exp(-pow((lane - 0.78) / 0.30, 2.0)) * on_lane;
	float oil = exp(-pow(lane / 0.34, 2.0)) * on_lane * smoothstep(0.25, 0.8, med);
	c *= 1.0 + 0.14 * track - 0.30 * oil;
	rough -= 0.12 * track + 0.10 * oil;
	// repairs
	vec2 cell = vec2(floor((d + 9.0) / 3.3), floor(s / 9.0));
	float hp = h21(cell + floor(v_wp.xz / 256.0) * 0.0 + 3.0);
	if (hp > 0.86 && ad < 6.4) {
		vec2 q = vec2(fract((d + 9.0) / 3.3) * 3.3, fract(s / 9.0) * 9.0);
		float in_ = step(0.35, q.x) * step(q.x, 2.8 - hp) * step(1.0, q.y) * step(q.y, 4.0 + 20.0 * (hp - 0.86));
		c = mix(c, c * 0.62, in_ * 0.8 * mid);
		rough -= 0.06 * in_;
	}
	// sealed cracks: long ones that wander along the lanes, short ones across them
	float snake = 0.0;
	if (mid > 0.01) {
		float w1 = (vn(vec2(s * 0.35, 3.0)) - 0.5) * 0.30 + (vn(vec2(s * 1.7, 8.0)) - 0.5) * 0.07;
		float seg = smoothstep(0.52, 0.60, vn(vec2(s * 0.045 + v_wp.x * 0.004, floor((d + 9.0) / 1.65) * 7.3)));
		float lx = mod(d + 9.0 + w1, 1.65) - 0.82;
		snake = smoothstep(0.030 + aa, 0.012, abs(lx)) * seg;
		float cid = floor(s / 12.8);
		float h1 = h21(vec2(cid, floor(v_wp.x * 0.004) + floor(v_wp.z * 0.004)));
		float sy = mod(s, 12.8) - 2.0 - h1 * 8.0 + (vn(vec2(d * 0.8, cid * 5.0)) - 0.5) * 0.5 + (vn(vec2(d * 3.7, cid)) - 0.5) * 0.12;
		snake = max(snake, smoothstep(0.030 + as, 0.012, abs(sy)) * step(0.45, h1) * smoothstep(0.35, 0.45, vn(vec2(d * 0.35 + cid * 3.0, 1.0))));
		snake *= on_lane * mid;
	}
	c = mix(c, vec3(0.016), snake * 0.75);
	rough -= 0.30 * snake;
	// the hard shoulder is its own colour, so you always know when you are on it
	float sh_ = smoothstep(6.85 - aa, 6.85 + aa, ad);
	vec3 sc = shoulder * (0.75 + 0.5 * med) * mix(1.0, 0.5 + grain, near);
	c = mix(c, sc, sh_ * 0.92);
	// paint
	float wearn = vn(v_wp.xz * 3.1) * 0.6 + vn(v_wp.xz * 11.0) * 0.4 * near + 0.2 * (1.0 - near);
	float wear = smoothstep(0.18, 0.42, wearn);
	float edge = line(ad, 6.68, 0.085, aa);
	float dash = line(ad, 3.3, 0.065, aa) * smoothstep(4.0 + as, 4.0 - as, mod(s, 12.8)) * smoothstep(-as, as, mod(s, 12.8));
	float cen = line(ad, 0.16, 0.062, aa);
	vec3 white = vec3(0.70, 0.69, 0.65);
	float pw = max(edge, dash) * wear, pc = cen * wear;
	c = mix(c, white * (0.85 + 0.25 * grain), pw * 0.93);
	c = mix(c, centre_col * (0.85 + 0.25 * grain), pc * 0.93);
	rough = mix(rough, 0.55, max(pw, pc));
	// rumble strip
	float rb = line(ad, 7.05, 0.17, aa);
	float rib = 0.5 + 0.5 * sin(s * 6.28318 / 0.32);
	c *= 1.0 - rb * mix(0.22, 0.55 * rib, smoothstep(40.0, 15.0, dist));
	// reflector studs: a plastic block in a dab of tar, with a lens on each sloping face
	vec2 st = vec2(min(abs(ad - 3.3), abs(ad - 6.45)), abs(mod(s + 4.4, 12.8) - 0.2));
	float soft = max(aa, as) * 0.7;
	float tar = smoothstep(0.105 + soft, 0.085 - soft, length(st)) * near;
	float body = smoothstep(0.058 + soft, 0.050 - soft, max(st.x, st.y)) * near;
	float stud = body * smoothstep(0.020 - soft, 0.024 + soft, st.y) * smoothstep(0.050 + soft, 0.042 - soft, st.x);
	c = mix(c, vec3(0.014), tar * 0.85);
	c = mix(c, mix(vec3(0.34, 0.33, 0.30), vec3(0.62, 0.30, 0.03), stud), body);
	rough = mix(rough, 0.30, body);
	// what the wind leaves at the sides
	float dn = vn(v_wp.xz * 0.35) * 0.55 + vn(v_wp.xz * 1.9) * 0.45;
	float dus = smoothstep(7.4 + dn * 1.2, 9.4, ad + dn * 0.9) * (1.0 - v_c.r) * dust_amt;
	dus = max(dus, smoothstep(0.62, 0.95, dn) * 0.35 * dust_amt * smoothstep(5.0, 8.0, ad) * (1.0 - v_c.r));
	c = mix(c, dust * (0.7 + 0.6 * grain), clamp(dus, 0.0, 0.92));
	rough = mix(rough, 0.95, clamp(dus, 0.0, 1.0));
	if (snow > 0.5) {
		float sn = smoothstep(0.42, 0.72, dn * 0.7 + 0.42 * smoothstep(6.3, 8.8, ad) + 0.10 * smoothstep(0.9, 0.0, ad) - 0.35 * track - 0.15) * (1.0 - v_c.r) * (1.0 - v_c.g * 0.4);
		c = mix(c, vec3(0.66, 0.72, 0.80) * (0.8 + 0.3 * grain), sn * 0.9);
		rough = mix(rough, 0.8, sn);
		c *= mix(0.8, 1.0, sn);
		rough -= 0.22 * (1.0 - sn) * smoothstep(0.3, 0.7, med);
	}
	// rain
	float wet = g_wet * (1.0 - v_c.r * 0.85);
	float pud = wet * puddles * smoothstep(0.50, 0.64, vn(v_wp.xz * vec2(0.16, 0.16)) * 0.65 + vn(v_wp.xz * 0.9) * 0.25 + track * 0.10);
	c *= mix(1.0, 0.50, wet) * mix(1.0, 0.55, pud);
	rough = mix(rough, 0.34, wet);
	rough = mix(rough, 0.05, pud);
	g *= 1.0 - 0.75 * wet;
	g *= 1.0 - 0.95 * pud;
	if (pud > 0.05 && near > 0.0) {      // drops landing
		vec2 q = v_wp.xz * 3.0;
		vec2 id = floor(q);
		float t = fract(g_time * 1.7 + h21(id));
		vec2 o2 = fract(q) - 0.3 - 0.4 * vec2(h21(id + 3.0), h21(id + 7.0));
		float rr = length(o2);
		float ring = sin((rr - t * 0.5) * 60.0) * smoothstep(0.08, 0.0, abs(rr - t * 0.5)) * (1.0 - t);
		g += normalize(o2 + 1e-4) * ring * 0.10 * pud * near;
	}
	g.y += 0.0;
	if (stud > 0.01) {      // which way the road runs, so the lenses can lean along it
		vec3 px = dFdx(v_wp), py = dFdy(v_wp);
		vec3 run = normalize(cross(py, n) * dFdx(s) + cross(n, px) * dFdy(s) + 1e-6);
		n = normalize(n + run * sign(mod(s + 4.4, 12.8) - 0.2) * stud * 0.85);
	}
	n = normalize(n - vec3(g.x, 0.0, g.y) * 0.55 * (1.0 - body));
	float nv = max(dot(n, v), 0.001);
	float nl = max(dot(n, g_sun_dir), 0.0);
	vec3 hv = normalize(g_sun_dir + v);
	float vh = max(dot(v, hv), 0.0);
	float sh = v_sun * (dist < 110.0 ? shadow_at(v_wp, n) : 1.0);
	float a = max(rough * rough, 0.004);
	float fs = 0.04 + 0.96 * pow(1.0 - vh, 5.0);
	vec3 o = g_sun_col * sh * nl * (c + fs * min(d_ggx(max(dot(n, hv), 0.0), a) * 0.25 / max(nl + nv, 0.06) * 3.0, 14.0));
	float ao = v_c.a * v_c.a;
	o += ambient(n) * ao * c * mix(1.0, 0.45, v_c.r);
	float fres = pow(1.0 - nv, 5.0);
	o += env_refl(reflect(-v, n), rough, v_wp) * (0.035 + max(0.96 - rough, 0.0) * fres) * (1.0 - rough * 0.75) * ao;
	float lamp = v_c.b * 2.0;
	o += g_lamp_col * lamp * (c + 0.02 * (1.0 - rough) + fres * (1.0 - rough) * 0.35);
#ifdef MIRROR
	// rain-soaked asphalt mirrors whatever is really there: march the picture itself,
	// in steps that are even on the screen, so that small lamps are not stepped over
	if (wet > 0.05) {
		// the ray bends with slow ripples; the grain itself is too fine to follow and goes into the streak below
		vec3 flat_ = normalize(v_n);
		vec2 rip = vec2(sin(v_wp.x * 2.3 + 1.7 * sin(v_wp.z * 1.1)), sin(v_wp.z * 2.7 + 1.3 * sin(v_wp.x * 1.9)));
		vec3 nr = normalize(flat_ + vec3(rip.x, 0.0, rip.y) * 0.010 * (1.0 - 0.8 * pud) + (n - flat_) * mix(0.06, 0.16, pud));
		vec3 rd = reflect(-v, nr);
		rd.y = max(rd.y, 0.012);
		vec2 fc = FRAGCOORD.xy + 5.588238 * floor(fract(g_time) * 60.0);
		float jit = fract(52.9829189 * fract(dot(fc, vec2(0.06711056, 0.00583715))));
		vec4 q0 = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(v_wp, 1.0));
		vec4 qd = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(rd, 0.0));
		float away = max(qd.w, 0.12);
		float far_ = 150.0 * away / (q0.w + 150.0 * away) / 30.0;
		float t = 0.0, ok = 0.0;
		vec2 huv = vec2(0.5);
		for (int i = 0; i < 30; i++) {
			float f = (float(i) + 0.35 + jit) * far_;
			float t1 = q0.w * f / (away * max(1.0 - f, 0.004));
			vec4 q = q0 + qd * t1;
			if (q.w < 0.05) break;
			vec2 uv = q.xy / q.w * 0.5 + 0.5;
			if (uv.x < 0.0 || uv.x > 1.0 || uv.y > 1.0) break;
			float dz = q.w - lz(texture(depth_tex, uv).r, INV_PROJECTION_MATRIX);
			huv = uv;
			float span = (t1 - t) * away;
			t = t1;
			if (dz > 0.0 && dz < span * 1.6 + 0.6) { ok = 1.0; break; }
			ok = 0.55;
		}
		// rough water pulls every light into a streak
		float spread = mix(0.032, 0.004, pud) * (0.45 + min(t * 0.05, 0.75));
		vec3 m = vec3(0.0);
		for (int i = 0; i < 9; i++) {
			float y = (float(i) + jit) / 4.5 - 1.0;
			float x = fract(jit * 5.0 + float(i) * 0.618034) - 0.5;
			vec3 k = texture(screen_tex, clamp(huv + vec2(x * 0.35, y * 2.5) * spread, vec2(0.002), vec2(0.998))).rgb;
			m += k * k * (1.0 + 1.6 * dot(k, vec3(0.33))) * (1.0 - y * y);
		}
		m *= 5.0 / 6.0;
		float fr2 = 0.05 + 0.95 * pow(1.0 - max(dot(nr, v), 0.0), 4.0);
		o = o * (1.0 - fr2 * 0.6 * wet) + m * 0.2 * ok * fr2 * mix(0.62, 1.15, pud) * wet * mix(0.55, 1.0, near + 0.3) * smoothstep(0.0, 0.04, huv.x) * smoothstep(1.0, 0.96, huv.x);
	}
#endif
	vec3 hl = headlight(v_wp, n);
	o += (hl + cop_light(v_wp, n) + flash_light(v_wp, n)) * (c + 0.012 + fres * (1.0 - rough) * 0.12);
	o += hl * stud * 3.0;
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
#ifdef MIRROR
	ALPHA = 1.0;
#endif
}
