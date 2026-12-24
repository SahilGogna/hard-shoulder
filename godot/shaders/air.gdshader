// Things in the air: rain needles, snow, dust, embers.  Tiny solids, wrapped round the camera, moved by arithmetic.
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, fog_disabled;
#include "hs.gdshaderinc"
uniform vec3 box = vec3(34.0, 16.0, 34.0);
uniform vec3 fall = vec3(0.0, -9.0, 0.0);
uniform vec3 cam_vel = vec3(0.0);
uniform vec3 centre = vec3(0.0);
uniform vec3 drift = vec3(0.0);
uniform float width = 0.004;
uniform float len_k = 0.022;
uniform float len_min = 0.02;
uniform float wobble = 0.0;
uniform vec3 col = vec3(0.6, 0.65, 0.75);
uniform float alpha = 0.4;
uniform float lit = 1.0;
uniform float clear_r = 0.0;   // keep the middle of the view empty
uniform vec3 axis = vec3(0.0, 0.0, -1.0);
varying float v_a;
varying vec3 v_wp;

void vertex() {
	float id = float(INSTANCE_ID);
	vec3 r = vec3(h21(vec2(id, 1.7)), h21(vec2(id, 5.3)), h21(vec2(id, 9.1)));
	vec3 p = r * box + drift + vec3(sin(g_time * (0.8 + r.y) + r.x * 40.0), 0.0, cos(g_time * (0.7 + r.x) + r.z * 40.0)) * wobble;
	p = mod(p - centre, box) - box * 0.5 + centre;
	vec3 vr = fall * (0.8 + 0.4 * r.y) - cam_vel;
	float sp = length(vr);
	vec3 dir = vr / max(sp, 0.01);
	vec3 view = normalize(CAMERA_POSITION_WORLD - p);
	vec3 side = normalize(cross(dir, view) + vec3(1e-4));
	vec3 up = cross(side, dir);
	float l = max(len_min, sp * len_k);
	vec3 w = p + dir * (VERTEX.y * l) + (side * VERTEX.x + up * VERTEX.z) * width * (0.6 + 0.8 * r.x);
	vec3 e = abs(p - centre) / (box * 0.5);
	float dc = distance(CAMERA_POSITION_WORLD, p);
	v_a = (1.0 - smoothstep(0.75, 1.0, max(e.x, max(e.y, e.z)))) * smoothstep(0.9, 3.0, dc);
	if (clear_r > 0.0) {
		vec3 o = p - CAMERA_POSITION_WORLD;
		v_a *= smoothstep(clear_r, clear_r * 2.2, length(o - axis * dot(o, axis)));
	}
	v_wp = w;
	POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(w, 1.0));
}

void fragment() {
	vec3 n = vec3(0.0, 1.0, 0.0);
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wp);
	vec3 o = col * (ambient(n) * 1.2 + g_sun_col * 0.35 * lit * (0.3 + pow(max(dot(-v, g_sun_dir), 0.0), 6.0) * 2.0));
	vec3 l3 = vec3(0.0);
	l3 += g_lamp_col * (punct(v_wp, n, v, 0.6, g_lamp0, 22.0).x + punct(v_wp, n, v, 0.6, g_lamp1, 22.0).x);
	l3 += headlight(v_wp, n) * 1.4 + cop_light(v_wp, n) + flash_light(v_wp, n);
	o += l3 * col;
	ALBEDO = display(o);
	ALPHA = clamp(v_a * alpha, 0.0, 1.0);
}
