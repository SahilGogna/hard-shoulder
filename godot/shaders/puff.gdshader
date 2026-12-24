// Dust, smoke, spray: round solids whose edges fade, so a cloud of them reads as one soft volume.
shader_type spatial;
render_mode unshaded, blend_mix, cull_back, depth_draw_never, fog_disabled;
#include "part.gdshaderinc"
varying float v_near;
void vertex() {
	vec3 o = MODEL_MATRIX[0].xyz, u = MODEL_MATRIX[1].xyz, a = MODEL_MATRIX[2].xyz, b = MODEL_MATRIX[3].xyz;
	float t = g_time - a.x;
	v_t = clamp(t / max(a.y, 0.01), 0.0, 1.0);
	float on = step(0.0, t) * step(t, a.y);
	float k = (1.0 - exp(-2.2 * max(t, 0.0))) / 2.2;
	vec3 p = o + u * k + vec3(0.0, -b.z * t * t * 0.5, 0.0);
	float r = a.z * (0.30 + 1.25 * sqrt(v_t));
	vec3 q = VERTEX * (0.82 + 0.36 * vn3(VERTEX * 1.7 + b.x * 31.0 + g_time * 0.25));
	vec3 w = p + q * r;
	w.y = max(w.y, b.y - 0.05);
	v_wp = w;
	v_n = normalize(VERTEX);
	v_c = COLOR;
	v_near = smoothstep(0.4, 2.4, distance(CAMERA_POSITION_WORLD, p) - r);
	POSITION = on > 0.5 ? PROJECTION_MATRIX * (VIEW_MATRIX * vec4(w, 1.0)) : vec4(0.0, 0.0, 9.0, 1.0);
}
void fragment() {
	vec3 n = normalize(v_n);
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wp);
	float nv = max(dot(n, v), 0.0);
	float brk = vn3(v_wp * 2.3 - g_time * 0.4) * 0.6 + vn3(v_wp * 6.1) * 0.4;
	float a = pow(nv, 1.7) * smoothstep(0.10, 0.75, brk + nv * 0.3) * (1.0 - v_t) * (1.0 - v_t) * smoothstep(0.0, 0.08, v_t);
	vec3 c = pow(v_c.rgb, vec3(2.2));
	float wrap = max(dot(n, g_sun_dir) * 0.6 + 0.4, 0.0);
	float back = pow(max(dot(-v, g_sun_dir), 0.0), 5.0);
	vec3 o = c * (ambient(vec3(0.0, 1.0, 0.0)) * 1.1 + g_sun_col * (0.42 * wrap + 0.6 * back) + headlight(v_wp, n) * 0.7 + cop_light(v_wp, n) + flash_light(v_wp, n));
	o += c * g_lamp_col * (punct(v_wp, n, v, 0.8, g_lamp0, 24.0).x + punct(v_wp, n, v, 0.8, g_lamp1, 24.0).x);
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
	ALPHA = clamp(a * v_c.a * v_near, 0.0, 1.0);
}
