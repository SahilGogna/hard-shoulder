// Contact darkness under anything that stands on the road.
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, fog_disabled;
uniform float power = 0.72;
varying float v_a;
void vertex() { v_a = COLOR.a; }
void fragment() { ALBEDO = vec3(0.0); ALPHA = v_a * v_a * (3.0 - 2.0 * v_a) * power; }
