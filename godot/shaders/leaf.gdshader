// Modelled foliage: moves in the wind, and glows when the sun is behind it.
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
#include "hs.gdshaderinc"
uniform float wind = 1.0;
uniform float snow = 0.0;
varying vec3 v_alb;
varying float v_ao;
varying vec3 v_wp;
varying vec3 v_n;
varying vec2 v_i;

void vertex() {
	v_alb = pow(COLOR.rgb, vec3(2.2));
	v_ao = COLOR.a;
	v_i = INSTANCE_CUSTOM.xy;
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = max(VERTEX.y, 0.0);
	float ph = dot(MODEL_MATRIX[3].xz, vec2(0.13, 0.17));
	float g = sin(g_time * 1.7 + ph) * 0.6 + sin(g_time * 3.9 + ph * 2.3 + wp.x * 0.5) * 0.3 + sin(g_time * 8.3 + wp.z * 2.1 + wp.x * 1.7) * 0.12;
	wp.xz += vec2(0.9, 0.4) * g * wind * min(h * 0.035 + h * h * 0.004, 0.35);
	v_wp = wp;
	v_n = MODEL_NORMAL_MATRIX * NORMAL;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(wp, 1.0)).xyz;
}

void fragment() {
	vec3 n = normalize(v_n);
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wp);
	float dist = distance(CAMERA_POSITION_WORLD, v_wp);
	vec3 c = v_alb * (0.75 + 0.5 * v_i.x) * mix(vec3(1.0), vec3(1.10, 0.98, 0.82), v_i.x);
	float ao = v_ao * v_ao;
	float sh = v_i.y * (dist < 90.0 ? shadow_at(v_wp, n) : 1.0);
	float nl = dot(n, g_sun_dir);
	float wrap = max(nl * 0.7 + 0.3, 0.0);
	float back = pow(max(dot(-v, g_sun_dir), 0.0), 3.0);
	vec3 o = g_sun_col * sh * (c * wrap + c * vec3(1.15, 1.25, 0.55) * back * 0.9 * (0.3 + 0.7 * v_ao)) * mix(0.45, 1.0, v_ao);
	o += ambient(normalize(n + vec3(0.0, 0.5, 0.0))) * ao * c * 1.15;
	o += g_sky_hor * 0.03 * pow(1.0 - max(dot(n, v), 0.0), 3.0) * ao;
	o += (cop_light(v_wp, n) + flash_light(v_wp, n) + headlight(v_wp, n)) * c;
	vec2 l0 = punct(v_wp, n, v, 1.0, g_lamp0, 26.0) + punct(v_wp, n, v, 1.0, g_lamp1, 26.0);
	o += g_lamp_col * l0.x * c;
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
}
