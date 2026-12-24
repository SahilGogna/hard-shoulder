// Headlight pool on the road, and the shaft of lit air above it.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled;
#include "hs.gdshaderinc"
uniform vec3 col = vec3(1.0, 0.92, 0.78);
uniform float power = 0.4;
uniform float shaft = 0.0;
varying float v_a;
varying vec3 v_n;
varying vec3 v_wp;
void vertex() { v_a = COLOR.a; v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_n = MODEL_NORMAL_MATRIX * NORMAL; }
void fragment() {
	float a = v_a * v_a * power;
	if (shaft > 0.5) a *= pow(abs(dot(normalize(v_n), normalize(CAMERA_POSITION_WORLD - v_wp))), 1.5);
	ALBEDO = col * a;
	ALPHA = 1.0;
}
