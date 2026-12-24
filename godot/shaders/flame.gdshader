// Fire: a string of hot solids that shrink and cool as they leave the pipe.  Reads from any side, most of all from behind.
shader_type spatial;
render_mode unshaded, blend_add, cull_back, depth_draw_never, fog_disabled;
#include "hs.gdshaderinc"
uniform float power = 1.0;
uniform vec3 hot = vec3(0.55, 0.80, 1.0);
uniform vec3 cool = vec3(1.0, 0.30, 0.05);
varying float v_t;
varying vec3 v_n;
varying vec3 v_wp;
varying vec3 v_o;
void vertex() {
	v_t = UV.x;                                  // 0 at the pipe, 1 at the tip
	float a = g_time * 31.0 + UV.y;
	vec3 c = vec3(0.0, 0.0, UV.x);
	c.xy += (vec2(vn(vec2(UV.x * 4.0 - g_time * 15.0, 1.0)), vn(vec2(UV.x * 4.0 - g_time * 15.0, 7.0))) - 0.5) * UV.x * 0.22;
	c.z *= 0.75 + 0.35 * vn(vec2(g_time * 19.0, 3.0));
	VERTEX = c + VERTEX * (0.80 + 0.35 * vn(vec2(a, 11.0)));
	v_o = VERTEX;
	v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = MODEL_NORMAL_MATRIX * NORMAL;
}
void fragment() {
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wp);
	float nv = clamp(dot(normalize(v_n), v), 0.0, 1.0);
	float n = vn3(vec3(v_o.xy * 13.0, v_o.z * 5.0 - g_time * 21.0));
	float k = pow(nv, 1.7) * smoothstep(v_t * 0.85 - 0.05, v_t * 0.85 + 0.35, n + 0.12);
	vec3 c = mix(hot * 2.6, cool * 2.3, smoothstep(0.02, 0.34, v_t));
	c += vec3(1.0, 0.85, 0.55) * 1.6 * pow(nv, 5.0) * (1.0 - v_t);
	ALBEDO = c;
	ALPHA = clamp(k * power * (1.0 - v_t * 0.55), 0.0, 1.0);
}
