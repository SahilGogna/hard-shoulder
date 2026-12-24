// What is behind a window: a room worked out from where you stand, so it slides past like a real one.
// Walls, a ceiling light, a door, pictures, furniture, blinds, curtains, and now and then somebody.
// Panes carry their place on the facade in UV2: x = 8 + 16 * (which BAY) + bay number, y = floor number, the fractions are the spot in the room.
const float BAY[8] = float[8](1.7, 2.3, 3.0, 3.4, 4.4, 5.2, 6.2, 7.6);

float boxd(vec2 p, vec2 b) { vec2 d = abs(p) - b; return max(d.x, d.y); }

// q = UV2, rd = from the eye, n = out of the wall, px = metres per pixel.  Returns the light of a lit room; cloth = what hangs at the glass (rgb, a = there or not).
vec3 room(vec2 q, vec3 rd, vec3 n, float seed, float px, out vec4 cloth) {
	float W = BAY[int(clamp(floor((q.x - 8.0) / 16.0), 0.0, 7.0))], H = 3.3;
	vec2 id = floor(q), f = fract(q);
	vec3 h = vec3(h21(id + seed), h21(id.yx * 1.37 + seed * 1.9 + 5.0), h21(id * 2.11 + seed * 0.7 + 31.0));
	float D = 2.6 + 3.4 * h.y;
	vec3 o = vec3(f * vec2(W, H), 0.0);
	vec3 d = vec3(dot(rd, cross(vec3(0.0, 1.0, 0.0), n)), rd.y, max(-dot(rd, n), 0.03));
	d.xy += vec2(lessThan(abs(d.xy), vec2(1e-4))) * 2e-4;
	vec3 e = (step(vec3(0.0), d) * vec3(W, H, D) - o) / d;
	float s = min(e.x, min(e.y, e.z));
	vec3 p = o + d * s, l = p - vec3(W * 0.5, H - 0.05, D * 0.5);
	vec3 wall = h.z < 0.30 ? vec3(0.84, 0.77, 0.63) : h.z < 0.55 ? vec3(0.60, 0.70, 0.62) : h.z < 0.80 ? vec3(0.82, 0.60, 0.46) : vec3(0.62, 0.67, 0.78);
	float soft = max(px, 0.006);
	vec3 c;
	if (s == e.y) {
		c = d.y > 0.0 ? wall * 0.7 + 3.2 * smoothstep(soft, -soft, boxd(l.xz, vec2(min(W * 0.28, 0.62), 0.17))) : vec3(0.32, 0.21, 0.13) * (0.85 + 0.3 * step(0.5, fract(p.x * 2.2)));
	} else if (s == e.z) {
		c = wall;
		float dx = W * (0.2 + 0.6 * h.x);
		c = mix(c, wall * vec3(0.40, 0.32, 0.27), smoothstep(soft, -soft, boxd(p.xy - vec2(dx, 1.02), vec2(0.42, 1.02))) * step(0.4, h.y));
		float pic = boxd(p.xy - vec2(fract(dx / W + 0.45) * W, 1.70), vec2(0.30 + 0.30 * h.z, 0.25));
		c = mix(c, vec3(0.09, 0.07, 0.06), smoothstep(soft, -soft, pic - 0.04));
		c = mix(c, 0.15 + 0.7 * vec3(h.y, fract(h.y * 7.0), fract(h.y * 13.0)), smoothstep(soft, -soft, pic));
	} else c = wall * 0.80;
	c *= 1.9 / (0.9 + dot(l, l) * 0.30);
	// what stands in it, dark against the light
	float sf = min(0.45 + 1.5 * h.x, D - 0.3) / d.z;
	if (sf < s) {
		vec2 m = (o + d * sf).xy;
		float who = fract(h.z * 17.0), b;
		vec2 r = m - vec2(W * (0.24 + 0.52 * h.z), 0.0);
		if (who < 0.17) {                       // somebody, shifting from foot to foot
			float sway = 0.06 * sin(g_time * 0.8 + h.x * 40.0);
			b = min(length((r - vec2(sway * 1.3, 1.67)) * vec2(1.0, 0.84)) - 0.115, boxd(r - vec2(sway, 1.13), vec2(0.15, 0.27)) - 0.08);
		} else if (who < 0.48) {                // a plant
			b = min(boxd(r - vec2(0.0, 0.78), vec2(0.13, 0.16)), length(r - vec2(0.0, 1.38)) - 0.20 - 0.22 * abs(sin(atan(r.x, r.y - 0.95) * 4.0 + h.y * 9.0)));
		} else if (who < 0.80) b = min(boxd(r - vec2(0.0, 0.46), vec2(0.85, 0.50)), boxd(r - vec2(0.30, 1.20), vec2(0.27, 0.17)));      // a desk with a screen on it
		else b = boxd(r - vec2(0.0, 1.0), vec2(0.42, 1.02));      // shelves
		c = mix(c, c * 0.10 + wall * 0.03, smoothstep(soft, -soft, b));
	}
	// blinds and curtains hang a hand's width behind the glass
	vec2 g = f + d.xy * (0.10 / d.z) / vec2(W, H);
	cloth = vec4(0.0);
	if (h.x < 0.34) {
		float sl = fract(g.y * H / 0.085), low = 0.72 - 0.46 * fract(h.x * 23.0);
		cloth = vec4(vec3(0.86, 0.82, 0.74) * mix(smoothstep(0.06, 0.30, sl) * (0.45 + 0.55 * sl), 0.55, smoothstep(0.014, 0.05, px)), smoothstep(low - soft, low + soft, g.y));
	} else if (h.x < 0.64) {
		float a = 0.24 + 0.20 * fract(h.x * 31.0), b = 0.24 + 0.20 * fract(h.x * 57.0), fold = mix(0.5 + 0.5 * sin(g.x * W * 30.0 + sin(g.y * 6.0) * 0.8), 0.5, smoothstep(0.03, 0.10, px));
		vec3 dye = h.y < 0.35 ? vec3(0.80, 0.30, 0.20) : h.y < 0.6 ? vec3(0.86, 0.74, 0.50) : h.y < 0.8 ? vec3(0.32, 0.50, 0.52) : vec3(0.78, 0.74, 0.70);
		cloth = vec4(dye * (0.45 + 0.55 * fold), max(smoothstep(a + soft, a - soft, g.x), smoothstep(1.0 - b - soft, 1.0 - b + soft, g.x)));
	} else if (h.x < 0.73) cloth = vec4(vec3(0.92, 0.80, 0.58) * (0.95 - 0.35 * g.y), 1.0);
	c = mix(c, cloth.rgb * 0.62, cloth.a * 0.94);
	// a television
	if (fract(h.y * 29.0) < 0.12) c *= vec3(0.50, 0.72, 1.15) * (0.55 + 0.6 * vn(vec2(g_time * 6.0, h.x * 50.0)));
	return mix(c, wall * (0.45 + 0.6 * h.x), smoothstep(0.10, 0.28, px));      // too far off to see in
}
