// Rails, bridges, tunnels, parapets.  UV2 = (street lamp light, 1 - baked sun).
shader_type spatial;
render_mode unshaded, cull_back, fog_disabled;
#include "hs.gdshaderinc"
uniform float glow = 1.0;
varying vec3 v_alb;
varying vec3 v_s;
varying float v_ao;
varying vec3 v_wp;
varying vec3 v_n;
varying vec2 v_l;

void vertex() {
	float m = UV.y;
	v_alb = pow(COLOR.rgb, vec3(2.2));
	v_s = vec3(UV.x, m > 1.5 ? 0.0 : m, m > 1.5 ? m - 2.0 : 0.0);
	v_ao = COLOR.a;
	v_l = vec2(UV2.x, 1.0 - UV2.y);
	v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = MODEL_NORMAL_MATRIX * NORMAL;
}

void fragment() {
	vec3 n = normalize(v_n);
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wp);
	float dist = distance(CAMERA_POSITION_WORLD, v_wp);
	float gn = dist < 120.0 ? vn3(v_wp * vec3(1.3, 0.55, 1.3)) * 0.65 + vn3(v_wp * 9.0) * 0.35 : 0.5;
	float streak = dist < 60.0 ? vn(vec2((v_wp.x + v_wp.z) * 3.0, v_wp.y * 0.25)) : 0.5;
	vec3 c = v_alb * (0.72 + 0.56 * gn) * (1.0 - 0.22 * streak * (1.0 - abs(n.y)) * (1.0 - v_s.y));
	float r = clamp(v_s.x + (gn - 0.5) * 0.2, 0.06, 1.0);
	r = mix(r, r * 0.55, g_wet);
	vec3 f0 = mix(vec3(0.04), c, v_s.y);
	vec3 dif = c * (1.0 - v_s.y);
	float nv = max(dot(n, v), 0.001);
	float nl = max(dot(n, g_sun_dir), 0.0);
	vec3 hv = normalize(g_sun_dir + v);
	float sh = v_l.y * (dist < 110.0 ? shadow_at(v_wp, n) : 1.0);
	vec3 o = g_sun_col * sh * nl * (dif + f0 * min(d_ggx(max(dot(n, hv), 0.0), max(r * r, 0.03)), 10.0));
	float inside = smoothstep(0.0, 0.9, v_ao);
	o += ambient(n) * v_ao * v_ao * dif * mix(0.30, 1.0, inside);
	float fres = pow(1.0 - nv, 5.0);
	o += env_refl(reflect(-v, n), r, v_wp) * (f0 + (max(vec3(1.0 - r), f0) - f0) * fres) * (1.0 - r * 0.7) * v_ao * v_ao;
	o += g_lamp_col * v_l.x * dif * 0.9;
	o += g_lamp_col * v_l.x * 0.05 * fres;
	o += (cop_light(v_wp, n) + flash_light(v_wp, n) + headlight(v_wp, n)) * (dif + 0.02 + f0 * 0.5);
	if (v_s.z > 0.0) o = o * 0.15 + v_alb * v_s.z * glow * 1.4;
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
}
