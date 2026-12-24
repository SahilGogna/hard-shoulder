// The same road, drawn after everything else so it can mirror the finished picture.
shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, depth_draw_always;
#include "hs.gdshaderinc"
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear;
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
float lz(float d, mat4 ip) {
	float e = d * 2.0 - 1.0;
	return -(ip[2][2] * e + ip[3][2]) / (ip[2][3] * e + ip[3][3]);
}
#define MIRROR
#include "road.gdshaderinc"
