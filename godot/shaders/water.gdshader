// The sea.  A disc that follows the camera; the swell is real displacement, the glitter is computed.
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
#include "hs.gdshaderinc"
uniform vec3 deep = vec3(0.006, 0.050, 0.070);
uniform vec3 shallow = vec3(0.030, 0.170, 0.170);
uniform float swell = 1.0;
varying vec3 v_wp;
varying float v_h;

float wave(vec2 p) {
	return sin(dot(p, vec2(0.045, 0.021)) + g_time * 0.75) * 0.34 + sin(dot(p, vec2(-0.028, 0.083)) + g_time * 1.05) * 0.20 + sin(dot(p, vec2(0.13, -0.09)) + g_time * 1.6) * 0.09;
}

// each size of wave lies at its own angle, or the grid behind the noise shows
const mat2 RB = mat2(vec2(0.825, 0.565), vec2(-0.565, 0.825));
const mat2 RC = mat2(vec2(-0.323, 0.946), vec2(-0.946, -0.323));
const mat2 RE = mat2(vec2(-0.904, 0.427), vec2(-0.427, -0.904));

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float f = exp(-length(VERTEX.xz) * 0.0022);
	v_h = wave(w.xz) * f * swell;
	w.y += v_h - 0.15;
	v_wp = w;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
}

void fragment() {
	vec3 vv = CAMERA_POSITION_WORLD - v_wp;
	float dist = length(vv);
	vec3 v = vv / dist;
	vec2 p = v_wp.xz;
	// a wave smaller than a pixel cannot be drawn, only averaged: each size fades out before it breaks into speckle,
	// and what it would have done to the light (a duller mirror, a wider glitter path) is worked out instead
	float px = max(length(dFdx(p)), length(dFdy(p)));
	vec4 keep = smoothstep(vec4(0.95), vec4(0.28), px * vec4(0.055, 0.23, 0.95, 3.1));
	vec3 a = vnd(p * 0.055 + g_time * vec2(0.05, 0.03));
	vec3 b = keep.y > 0.0 ? vnd(RB * p * 0.23 + g_time * vec2(-0.12, 0.09)) : vec3(0.5, 0, 0);
	vec3 c = keep.z > 0.0 ? vnd(RC * p * 0.95 + g_time * vec2(0.30, -0.22)) : vec3(0.5, 0, 0);
	vec3 e = keep.w > 0.0 ? vnd(RE * p * 3.1 + g_time * vec2(-0.5, 0.4)) : vec3(0.5, 0, 0);
	// gusts: rough patches and slicks, long across the wind
	float gust = vn(p * vec2(0.0045, 0.011) + g_time * vec2(0.012, 0.008)) * 0.6 + vn(p * vec2(0.017, 0.040) - g_time * 0.02) * 0.4;
	gust = mix(0.5, gust, smoothstep(0.95, 0.28, px * 0.011));
	vec4 amp = vec4(0.10, 0.16, 0.20, 0.13) * (0.45 + 1.1 * gust);
	vec2 g = a.yz * amp.x * keep.x + b.yz * RB * amp.y * keep.y + c.yz * RC * amp.z * keep.z + e.yz * RE * amp.w * keep.w;
	float lost = dot(amp * amp, 1.0 - keep * keep) * 0.30, sl = sqrt(lost);
	vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
	float nv = max(dot(n, v), 0.02);
	float fr = 0.02 + 0.98 * pow(1.0 - nv, 5.0 * exp(-2.69 * sl)) / (1.0 + 22.7 * pow(sl, 1.5));
	fr = min(fr, 0.75);
	vec3 rd = reflect(-v, n);
	rd.y = abs(rd.y) + 0.02 + sl * 0.8;
	vec3 body = mix(deep, shallow, clamp(0.25 + v_h * 0.7 + (b.x - 0.5) * 0.4 * keep.y, 0.0, 1.0) * 0.8);
	vec3 o = body * (ambient(vec3(0.0, 1.0, 0.0)) * 0.8 + g_sun_col * max(g_sun_dir.y, 0.0) * 0.6);
	o = mix(o, sky_dir(normalize(rd)), fr);
	vec3 hv = normalize(g_sun_dir + v);
	float nh = max(dot(n, hv), 0.0);
	float e1 = 1.0 / (1.0 / 420.0 + lost), e2 = 1.0 / (1.0 / 60.0 + lost);
	o += g_sun_col * (pow(nh, e1) * 10.0 * e1 / 420.0 + pow(nh, e2) * 0.30 * e2 / 60.0) * (0.3 + 0.7 * fr);
	// foam: threads and holes, only where the big waves pile up
	float cap = smoothstep(0.60, 0.86, a.x * 0.62 + b.x * 0.38) * (0.4 + gust) * keep.z;
	if (cap > 0.01) {
		vec2 q = p + (c.yz * RC) * 0.35 + (b.yz * RB) * 0.8;
		float l1 = 1.0 - abs(vn(RE * q * 0.75 + g_time * 0.12) * 2.0 - 1.0), l2 = 1.0 - abs(vn(RB * q * 2.3 - g_time * 0.2) * 2.0 - 1.0);
		float lace = mix(0.35, smoothstep(0.72, 1.0, max(l1, l2 * 0.92) * (0.80 + 0.30 * e.x)), keep.w * 0.6 + 0.4);
		o = mix(o, (g_sun_col * 0.40 + ambient(vec3(0, 1, 0))) * 0.80, min(cap * lace, 0.85));
	}
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
}
