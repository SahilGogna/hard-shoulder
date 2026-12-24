// Writes distance from the sun into the shadow map (16 bits over two channels).
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
global uniform mat4 g_shadow_mat;
uniform vec4 axle[7];
varying float v_z;
void vertex() { v_z = (g_shadow_mat * MODEL_MATRIX * vec4(VERTEX, 1.0)).z; }
void fragment() {
	float d = clamp(v_z, 0.0, 0.999) * 64.0;
	vec3 x = vec3(floor(d) / 63.0, fract(d), 0.0);
	ALBEDO = x + 0.027 * exp(-10.0 * x);
}
