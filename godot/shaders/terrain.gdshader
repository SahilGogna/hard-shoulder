// Ground, cliffs, beaches, snow.  COLOR = base colour + occlusion, UV = (rock, grass), UV2 = (baked sun, street lamp light).
shader_type spatial;
render_mode unshaded, cull_back, fog_disabled;
#include "hs.gdshaderinc"
uniform float sea = 0.0;       // 1 where there is a shoreline
uniform float snow = 0.0;
uniform float strata = 0.0;
uniform vec3 grass_tip = vec3(0.60, 0.50, 0.20);
varying vec3 v_alb;
varying float v_ao;
varying vec4 v_k;
varying vec3 v_wp;
varying vec3 v_n;

void vertex() {
	v_alb = pow(COLOR.rgb, vec3(2.2));
	v_ao = COLOR.a;
	v_k = vec4(UV, UV2);
	v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = MODEL_NORMAL_MATRIX * NORMAL;
}

void fragment() {
	vec3 n = normalize(v_n);
	vec3 vv = CAMERA_POSITION_WORLD - v_wp;
	float dist = length(vv);
	vec3 v = vv / dist;
	float near = smoothstep(90.0, 12.0, dist), mid = smoothstep(420.0, 60.0, dist);
	float rock = v_k.x, grass = v_k.y;
	vec3 c = v_alb;
	vec3 big = vnd(v_wp.xz * 0.11);
	c *= 0.86 + 0.28 * big.x;
	if (mid > 0.01) {
		vec3 a = vnd(v_wp.xz * 0.9 + big.x * 3.0);
		vec3 b = near > 0.01 ? vnd(v_wp.xz * 5.3) : vec3(0.5, 0.0, 0.0);
		vec3 d = near > 0.01 ? vnd(v_wp.xz * 27.0) : vec3(0.5, 0.0, 0.0);
		float flatk = 1.0 - rock;
		// soil and stones
		float t = a.x * 0.5 + b.x * 0.3 * near + d.x * 0.2 * near + 0.25 * (1.0 - near);
		c *= mix(1.0, 0.62 + 0.76 * t, mid * flatk);
		vec2 g = (a.yz * 0.20 + b.yz * 0.30 * near + d.yz * 0.35 * near) * mid * flatk * mix(1.0, 0.45, snow);
		float lush = smoothstep(0.42, 0.72, vn(v_wp.xz * 0.027 + 5.0) * 0.65 + vn(v_wp.xz * 0.11) * 0.35);
		c = mix(c, c * mix(vec3(1.06, 0.93, 0.82), vec3(0.62, 0.86, 0.66), lush), grass * (1.0 - snow));
		// blades catch the light, gaps go dark
		float tuft = smoothstep(0.35, 0.85, b.x * 0.6 + d.x * 0.5);
		c = mix(c, c * mix(vec3(0.55), vec3(1.0) + grass_tip, tuft), grass * near * 0.75);
		float peb = near * flatk * (1.0 - grass) * (1.0 - snow) * smoothstep(0.80, 0.86, d.x);
		c = mix(c, vec3(dot(c, vec3(0.4))) * 1.7 + 0.02, peb * 0.6);
		if (rock > 0.02) {
			vec3 an = abs(n);
			bool sx = an.x > an.z;
			vec2 p = an.y > 0.82 ? v_wp.xz : (sx ? v_wp.zy : v_wp.xy);
			// beds of different hardness: some stand proud, some crumble back
			float sag = (vn(vec2(p.x * 0.05, 2.0)) - 0.5) * 7.0 + p.x * 0.045;
			float bed = (p.y + sag) * 0.62 + vn(p * vec2(0.22, 0.9)) * 0.9;
			float bi = floor(bed), bf = fract(bed);
			float hard = h21(vec2(bi, 7.0));
			float ledge = smoothstep(0.16, 0.0, bf) * (0.35 + 0.65 * hard);
			// warp hard enough that no joint runs straight for long
			vec3 w1 = vnd(p * 0.55), w2 = vnd(p * 1.9 + 7.0);
			p += (w1.yz * 0.55 + w2.yz * 0.13);
			vec4 A = shatter(p * mix(vec2(0.22, 0.40), vec2(0.13, 0.42), strata) + vec2(bi * 3.7, 0.0) * 0.4);
			vec4 B = near > 0.0 || mid > 0.35 ? shatter(p * mix(vec2(1.25, 1.75), vec2(0.60, 1.70), strata)) : vec4(1.0, 0.5, 0.0, 0.0);
			vec3 f1 = vnd(p * 2.6), f2 = near > 0.01 ? vnd(p * 9.5) : vec3(0.5, 0.0, 0.0);
			float r1 = vn(p * 0.17 + 3.0);
			// joints open and close along their length, most of them are hairlines
			float open_ = smoothstep(0.42, 0.78, vn(p * 0.31 + 21.0)), open2 = smoothstep(0.40, 0.75, vn(p * 0.9 + 4.0));
			float crack = smoothstep(0.03 + 0.10 * open_, 0.0, A.x) * (0.18 + 0.72 * open_) * mid + smoothstep(0.09, 0.0, B.x) * 0.42 * open2 * mid;
			vec3 rc = c * (0.68 + 0.26 * r1 + 0.16 * A.y + 0.12 * B.y + 0.20 * hard + 0.42 * (f1.x - 0.5) * mid + 0.34 * (f2.x - 0.5) * near);
			rc *= 1.0 - 0.62 * crack;
			rc *= 1.0 - (0.22 + 0.16 * strata) * ledge * mid;
			// rust and water marks run down from the top
			float run = smoothstep(0.58, 0.86, vn(vec2(p.x * 1.3, p.y * 0.10)));
			rc = mix(rc, rc * vec3(0.70, 0.62, 0.56), run * 0.55);
			c = mix(c, rc, rock);
			vec2 t2 = (A.zw * 0.34 + B.zw * 0.30 - f1.yz * 0.30 - f2.yz * 0.22 * near + vec2(0.0, ledge * 0.55 - 0.10 * hard)) * mid;
			vec3 rn = an.y > 0.82 ? vec3(t2.x, 0.0, t2.y) : (sx ? vec3(0.0, t2.y, t2.x) : vec3(t2.x, t2.y, 0.0));
			vec3 nr = normalize(n + rn * rock);
			// a block may turn from the sun but never as if it were midnight behind it
			float keep = max(dot(n, g_sun_dir), 0.0), now = dot(nr, g_sun_dir);
			n = now < keep * 0.38 ? normalize(mix(nr, n, clamp((keep * 0.38 - now) / max(keep - now, 0.001), 0.0, 1.0))) : nr;
			g *= 1.0 - rock;
		}
		n = normalize(n - vec3(g.x, 0.0, g.y) * 0.9);
	}
	float wet = 0.0;
	if (sea > 0.5 && v_wp.y < 4.0) {
		// surf running up the beach
		float ph = g_time * 0.55 + vn(v_wp.xz * 0.045) * 5.0;
		float run = 0.45 + 0.50 * sin(ph) + 0.22 * sin(ph * 2.3 + 1.0);
		float e = v_wp.y - run;
		float foamn = mix(0.5, vn(v_wp.xz * 1.6 + g_time * 0.3), smoothstep(420.0, 120.0, dist)) * 0.6 + mix(0.5, vn(v_wp.xz * 5.0 - g_time * 0.5), smoothstep(140.0, 40.0, dist)) * 0.4;
		wet = smoothstep(1.3, 0.2, e);
		c *= mix(1.0, 0.45, wet);
		float foam = smoothstep(0.55, 0.0, abs(e)) * smoothstep(0.32, 0.62, foamn) + smoothstep(0.0, -0.8, e) * smoothstep(0.45, 0.7, foamn) * 0.8;
		c = mix(c, vec3(0.86, 0.88, 0.86), clamp(foam, 0.0, 0.95));
	}
	float nl = max(dot(n, g_sun_dir), 0.0);
	float sh = v_k.z * (dist < 100.0 ? shadow_at(v_wp, n) : 1.0);
	float ao = v_ao * mix(1.0, v_ao, 0.6);
	vec3 o = g_sun_col * sh * nl * c;
	// grass and snow glow against the light
	float bk = pow(max(dot(-v, g_sun_dir), 0.0), 4.0);
	o += g_sun_col * sh * c * bk * (grass * 0.55 + snow * 0.10) * (0.3 + 0.7 * nl);
	o += ambient(n) * ao * c;
	float gw = max(g_wet * 0.8 * (1.0 - rock * 0.5), wet * 0.8);
	float nv = max(dot(n, v), 0.001);
	if (gw > 0.01) {
		float fr = 0.03 + 0.6 * pow(1.0 - nv, 5.0);
		o = mix(o, o * 0.7, gw) + env_refl(reflect(-v, n), 0.35, v_wp) * fr * gw * ao;
	}
	if (snow > 0.5) {
		vec3 hv = normalize(g_sun_dir + v);
		float sp = step(0.985, h31(floor(v_wp * 34.0))) * smoothstep(30.0, 6.0, dist) * (1.0 - rock);
		o += g_sun_col * sh * sp * pow(max(dot(n, hv), 0.0), 8.0) * 1.6;
	}
	o += g_lamp_col * v_k.w * c;
	o += (cop_light(v_wp, n) + flash_light(v_wp, n) + headlight(v_wp, n)) * c;
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
}
