// Windscreens, visors and car glass.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
#include "hs.gdshaderinc"
uniform float amb_k = 1.0;
uniform float sun_k = 1.0;
varying vec3 v_c;
varying vec3 v_wp;
varying vec3 v_n;
void vertex() {
	v_c = pow(COLOR.rgb, vec3(2.2));
	v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = MODEL_NORMAL_MATRIX * NORMAL;
}
void fragment() {
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wp);
	vec3 n = normalize(v_n);
	n *= sign(dot(n, v) + 1e-5);
	float fr = 0.05 + 0.95 * pow(1.0 - max(dot(n, v), 0.0), 4.0);
	vec3 rd = reflect(-v, n);
	vec3 o = v_c * ambient(n) * 0.6 * amb_k + env_refl(rd, 0.03, v_wp) * fr * amb_k;
	o += g_sun_col * sun_k * pow(max(dot(rd, g_sun_dir), 0.0), 600.0) * 9.0;
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
	ALPHA = clamp(0.24 + fr * 0.85, 0.0, 0.95);
}
