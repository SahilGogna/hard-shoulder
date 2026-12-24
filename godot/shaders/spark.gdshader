// Hot metal: tiny needles stretched along their own flight.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled;
#include "part.gdshaderinc"
void vertex() {
	vec3 o = MODEL_MATRIX[0].xyz, u = MODEL_MATRIX[1].xyz, a = MODEL_MATRIX[2].xyz, b = MODEL_MATRIX[3].xyz;
	float t = g_time - a.x;
	v_t = t / max(a.y, 0.01);
	vec3 vel;
	vec3 p = fly(o, u, max(t, 0.0), b.y + 0.02, b.z, 0.9, 0.38, vel);
	vec3 dir = normalize(vel + vec3(0.0, 0.001, 0.0));
	vec3 view = normalize(CAMERA_POSITION_WORLD - p);
	vec3 side = normalize(cross(dir, view) + vec3(1e-5));
	float on = step(0.0, t) * step(v_t, 1.0);
	float l = clamp(length(vel) * 0.020, 0.02, 0.55) * a.z;
	vec3 w = p + (dir * VERTEX.y * l + (side * VERTEX.x + cross(side, dir) * VERTEX.z) * 0.0085 * a.z * (1.0 - v_t * 0.6)) * on;
	v_c = COLOR;
	POSITION = on > 0.5 ? PROJECTION_MATRIX * (VIEW_MATRIX * vec4(w, 1.0)) : vec4(0.0, 0.0, 9.0, 1.0);
}
void fragment() {
	float k = 1.0 - v_t;
	vec3 c = v_c.rgb * mix(vec3(1.0, 0.28, 0.06), vec3(1.0, 0.92, 0.75), k * k) * (0.4 + 2.2 * k);
	ALBEDO = c;
	ALPHA = clamp(k * 2.0, 0.0, 1.0) * v_c.a;
}
