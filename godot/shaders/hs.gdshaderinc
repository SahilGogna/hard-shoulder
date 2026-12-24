// HARD SHOULDER lighting.  Every surface in the game is lit by these functions, in one pass.
// Colours are linear light until display(), which grades and tone-maps for the screen.
global uniform vec3 g_sun_dir;
global uniform vec3 g_sun_col;
global uniform vec3 g_sky_top;
global uniform vec3 g_sky_hor;
global uniform vec3 g_sky_gnd;
global uniform vec3 g_fog_col;
global uniform vec3 g_fog_sun;
global uniform vec4 g_fog;        // density, base height, height falloff, horizon haze
global uniform mat4 g_shadow_mat;
global uniform vec4 g_shadow;     // strength, map size, depth bias, on/off
global uniform vec3 g_lamp_col;
global uniform vec4 g_lamp0;
global uniform vec4 g_lamp1;
global uniform vec4 g_lamp2;
global uniform vec4 g_head_pos;   // xyz, power
global uniform vec4 g_head_dir;   // xyz, spread
global uniform vec4 g_cop;        // xyz, power
global uniform vec4 g_flash;      // xyz, power
global uniform vec3 g_flash_col;
global uniform vec4 g_grade;      // exposure, saturation, contrast, number of colour round trips to undo
global uniform vec3 g_lift;
global uniform vec3 g_gain;
global uniform float g_wet;
global uniform float g_time;
global uniform float g_glow;      // how much emissive things exceed white

uniform sampler2D shadow_tex : filter_nearest, repeat_disable, hint_default_white;

const float PI_ = 3.14159265;

vec3 lin(vec3 c) { return c * (c * (c * 0.305306 + 0.682171) + 0.012523); }

// ---------------------------------------------------------------- noise (arithmetic only)
float h21(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float h31(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float vn(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y);
}

// value noise with its slope: x = value, yz = derivative
vec3 vnd(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f), du = 6.0 * f * (1.0 - f);
	float a = h21(i), b = h21(i + vec2(1, 0)), c = h21(i + vec2(0, 1)), d = h21(i + vec2(1, 1));
	return vec3(a + (b - a) * u.x + (c - a) * u.y + (a - b - c + d) * u.x * u.y, du * (vec2(b - a, c - a) + (a - b - c + d) * u.yx));
}

vec2 h22(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.xx + q.yz) * q.zy);
}

// fractured stone: x = distance to the nearest crack, y = random per block, zw = tilt of the block's face
vec4 shatter(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	float d1 = 9.0, d2 = 9.0;
	vec2 id = vec2(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 g = vec2(float(x), float(y));
			vec2 r = g + h22(i + g) * 0.9 - f;
			float d = max(abs(r.x) * 0.86 + r.y * 0.35, abs(r.y)) + length(r) * 0.35;
			if (d < d1) { d2 = d1; d1 = d; id = i + g; } else if (d < d2) { d2 = d; }
		}
	}
	return vec4(d2 - d1, h21(id + 0.5), h22(id + 5.7) - 0.5);
}

float vn3(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(h31(i), h31(i + vec3(1, 0, 0)), f.x), mix(h31(i + vec3(0, 1, 0)), h31(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(h31(i + vec3(0, 0, 1)), h31(i + vec3(1, 0, 1)), f.x), mix(h31(i + vec3(0, 1, 1)), h31(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// ---------------------------------------------------------------- shadows (own shadow map, 16 bit depth packed in two channels)
float sh_tap(ivec2 t, float z) {
	vec2 r = texelFetch(shadow_tex, t, 0).rg;
	float d = (floor(r.x * 63.0 + 0.5) + clamp(r.y * 1.02 - 0.01, 0.0, 1.0)) / 64.0;
	return step(z, d);
}

float shadow_at(vec3 wp, vec3 n) {
	if (g_shadow.w < 0.5) return 1.0;
	vec3 q = (g_shadow_mat * vec4(wp + n * 0.035, 1.0)).xyz;
	vec2 e = min(q.xy, 1.0 - q.xy);
	float edge = min(e.x, e.y);
	if (edge < 0.004 || q.z > 0.995 || q.z < 0.0) return 1.0;
	vec2 p = q.xy * g_shadow.y - 0.5;
	ivec2 i = ivec2(floor(p));
	vec2 f = fract(p);
	float z = q.z - g_shadow.z;
	// 3x3 tent
	float s = 0.0;
	vec3 wx = vec3(1.0 - f.x, 1.0, f.x), wy = vec3(1.0 - f.y, 1.0, f.y);
	for (int y = 0; y < 3; y++)
		for (int x = 0; x < 3; x++)
			s += sh_tap(i + ivec2(x, y) + ivec2(0), z) * wx[x] * wy[y];
	s *= 0.25;
	return mix(1.0, s, smoothstep(0.004, 0.06, edge));
}

// ---------------------------------------------------------------- sky, ambient and reflections
vec3 sky_dir(vec3 d) {
	float h = max(d.y, 0.0);
	vec3 c = mix(g_sky_hor, g_sky_top, 1.0 - pow(1.0 - h, 3.2));
	float s = max(dot(d, g_sun_dir), 0.0);
	c += g_fog_sun * (0.35 * pow(s, 5.0) + 0.6 * pow(s, 40.0)) * (0.4 + 0.6 * exp(-h * 3.0));
	return c;
}

vec3 ambient(vec3 n) {
	vec3 c = n.y > 0.0 ? mix(g_sky_hor * 0.72, g_sky_top, n.y * 0.75) : mix(g_sky_hor * 0.72, g_sky_gnd, -n.y);
	float s = max(dot(n, normalize(g_sun_dir * vec3(1.0, 0.2, 1.0))), 0.0);
	return (c + g_fog_sun * 0.10 * s) * g_shadow.x;
}

// What polished things see: sky, a broken skyline and the road.
vec3 env_refl(vec3 d, float rough, vec3 wp) {
	vec3 up = sky_dir(d);
	float az = atan(d.x, d.z) * 6.0 + (wp.x - wp.z) * 0.035;
	float line = 0.05 + 0.10 * vn(vec2(az, 3.0)) + 0.05 * vn(vec2(az * 4.0, 9.0));
	float w = 0.015 + rough * 0.55;
	vec3 dn = mix(g_sky_gnd * 0.75, g_sky_hor * 0.22, smoothstep(-0.35, 0.0, d.y));
	float k = smoothstep(line - w, line + w, d.y);
	return mix(dn, up, k);
}

float d_ggx(float nh, float a) {
	float k = a / max(1.0 - nh * nh + nh * nh * a * a, 1e-5);
	return k * k * 0.31831;
}

// one punctual light, returns diffuse in rgb-scale x and specular in y
vec2 punct(vec3 wp, vec3 n, vec3 v, float rough, vec4 l, float range) {
	vec3 d = l.xyz - wp;
	float r2 = dot(d, d);
	float r = sqrt(r2);
	vec3 ld = d / max(r, 0.01);
	float att = l.w * clamp(1.0 - r / range, 0.0, 1.0) / (1.0 + r2 * 0.035);
	float nl = max(dot(n, ld), 0.0);
	float nh = max(dot(n, normalize(ld + v)), 0.0);
	return vec2(nl * 0.85 + 0.15, d_ggx(nh, max(rough * rough, 0.02)) * nl) * att;
}

vec3 headlight(vec3 wp, vec3 n) {
	if (g_head_pos.w < 0.01) return vec3(0.0);
	vec3 d = wp - g_head_pos.xyz;
	float r = length(d);
	vec3 u = d / max(r, 0.01);
	float c = dot(u, g_head_dir.xyz);
	float cone = smoothstep(g_head_dir.w, 0.985, c);
	float hot = smoothstep(0.975, 0.999, c);
	float up = smoothstep(0.10, -0.02, u.y - g_head_dir.y);
	return vec3(1.0, 0.93, 0.80) * g_head_pos.w * (cone * 0.55 + hot) * (0.25 + 0.75 * up) * max(dot(n, -u) * 0.6 + 0.4, 0.0) / (1.0 + r * r * 0.0022) * smoothstep(120.0, 40.0, r);
}

vec3 cop_light(vec3 wp, vec3 n) {
	if (g_cop.w < 0.01) return vec3(0.0);
	vec3 d = g_cop.xyz - wp;
	float r2 = dot(d, d);
	float f = g_cop.w * max(dot(n, normalize(d)) * 0.6 + 0.4, 0.0) / (1.0 + r2 * 0.05);
	float b = step(0.5, fract(g_time * 2.6));
	float str = step(0.5, fract(g_time * 10.4));
	return mix(vec3(1.0, 0.04, 0.02), vec3(0.05, 0.15, 1.0), b) * f * str;
}

vec3 flash_light(vec3 wp, vec3 n) {
	if (g_flash.w < 0.01) return vec3(0.0);
	vec3 d = g_flash.xyz - wp;
	return g_flash_col * g_flash.w * max(dot(n, normalize(d)) * 0.7 + 0.3, 0.0) / (1.0 + dot(d, d) * 0.10);
}

// ---------------------------------------------------------------- air
vec3 fogged(vec3 c, vec3 wp, vec3 cam) {
	vec3 v = wp - cam;
	float d = length(v);
	vec3 r = v / max(d, 0.001);
	float a = exp(-max(cam.y - g_fog.y, 0.0) * g_fog.z), b = exp(-max(wp.y - g_fog.y, 0.0) * g_fog.z);
	float t = 1.0 - exp(-d * g_fog.x * (0.35 + 0.65 * 0.5 * (a + b)));
	float s = max(dot(r, g_sun_dir), 0.0);
	vec3 f = mix(g_fog_col, g_fog_sun, 0.75 * pow(s, 6.0));
	return mix(c, f, t);
}

// ---------------------------------------------------------------- film
// The web renderer converts sRGB > linear > sRGB with a rough fit that crushes shadows; this undoes it.
vec3 comp(vec3 x) { return x + 0.027 * exp(-10.0 * x); }

vec3 display(vec3 c) {
	c *= g_grade.x;
	float hot = max(max(c.r, max(c.g, c.b)) - 1.6, 0.0);
	vec3 x = max(c - 0.002, 0.0);
	x = (x * (6.2 * x + 0.5)) / (x * (6.2 * x + 1.7) + 0.06);
	float l = dot(x, vec3(0.30, 0.59, 0.11));
	x = mix(vec3(l), x, g_grade.y);
	x = mix(x, x * x * (3.0 - 2.0 * x), g_grade.z);
	x = mix(g_lift, g_gain, x);
	x += c / (hot + 2.2) * min(hot, 5.0) * 0.32 * g_glow;
	x = comp(x);
	return g_grade.w > 1.5 ? comp(x) : x;
}
