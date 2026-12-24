// Rubber left on the road.
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, fog_disabled;
varying vec2 v_u;
varying float v_a;
void vertex() { v_u = UV; v_a = COLOR.a; }
void fragment() {
	float e = smoothstep(0.0, 0.35, v_u.x) * smoothstep(1.0, 0.65, v_u.x);
	ALBEDO = vec3(0.02);
	ALPHA = e * v_a * 0.55;
}
