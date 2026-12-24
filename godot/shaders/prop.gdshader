// Roadside scenery, drawn as instances.  INSTANCE_CUSTOM = variation, baked sun, heading, unused.
shader_type spatial;
render_mode unshaded, cull_back, fog_disabled;
#include "hs.gdshaderinc"
#include "rooms.gdshaderinc"
uniform float glow = 1.0;
varying vec3 v_alb;
varying vec3 v_s;
varying float v_ao;
varying vec3 v_wp;
varying vec3 v_n;
varying vec2 v_i;
varying vec2 v_q;
varying flat float v_seed;

void vertex() {
	v_q = UV2;
	v_seed = floor(MODEL_MATRIX[3].x * 0.37) + floor(MODEL_MATRIX[3].z * 0.53) + dot(NORMAL, vec3(3.0, 0.0, 7.0));
	vec3 c = pow(COLOR.rgb, vec3(2.2));
	float m = UV.y;
	v_s = vec3(UV.x, m > 1.5 ? 0.0 : m, m > 1.5 ? m - 2.0 : 0.0);
	v_i = INSTANCE_CUSTOM.xy;
	v_alb = c * (v_s.z > 0.0 ? 1.0 : 0.86 + 0.28 * v_i.x);
	v_ao = COLOR.a;
	v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = MODEL_NORMAL_MATRIX * NORMAL;
}

void fragment() {
	vec3 n = normalize(v_n);
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wp);
	float dist = distance(CAMERA_POSITION_WORLD, v_wp);
	float gn = dist < 70.0 ? vn3(v_wp * 3.1) * 0.6 + vn3(v_wp * 13.0) * 0.4 : 0.5;
	vec3 c = v_alb * (0.80 + 0.40 * gn);
	float r = clamp(v_s.x + (gn - 0.5) * 0.15, 0.06, 1.0);
	float wet = g_wet * smoothstep(-0.3, 0.5, n.y + gn * 0.4);
	r = mix(r, r * 0.5, wet);
	c *= mix(1.0, 0.7, wet);
	vec3 f0 = mix(vec3(0.04), c, v_s.y);
	vec3 dif = c * (1.0 - v_s.y);
	float nv = max(dot(n, v), 0.001);
	bool pane = v_q.x > 4.0;
	vec3 inside = vec3(0.0);
	if (pane) {
		vec4 cloth;
		inside = room(v_q, -v, n, v_seed, dist * 0.0013 / max(nv, 0.25), cloth);
		dif = mix(vec3(0.006, 0.007, 0.009), cloth.rgb * 0.30, cloth.a);      // nobody home: a dark room, or the back of a curtain
		r = 0.08;
	}
	float nl = max(dot(n, g_sun_dir), 0.0);
	vec3 hv = normalize(g_sun_dir + v);
	float sh = v_i.y * (dist < 90.0 ? shadow_at(v_wp, n) : 1.0);
	vec3 sun = g_sun_col * sh * nl;
	vec3 o = sun * (dif + f0 * min(d_ggx(max(dot(n, hv), 0.0), max(r * r, 0.03)), 12.0));
	float ao = v_ao * v_ao * (3.0 - 2.0 * v_ao);
	o += ambient(n) * ao * dif;
	float fres = pow(1.0 - nv, 5.0);
	o += env_refl(reflect(-v, n), r, v_wp) * (f0 + (max(vec3(1.0 - r), f0) - f0) * fres) * (1.0 - r * 0.7) * ao;
	vec2 l0 = punct(v_wp, n, v, r, g_lamp0, 26.0) + punct(v_wp, n, v, r, g_lamp1, 26.0);
	o += g_lamp_col * l0.x * dif;
	o += (cop_light(v_wp, n) + flash_light(v_wp, n) + headlight(v_wp, n)) * (dif + 0.02);
	if (pane) o += inside * v_alb * v_s.z * glow * 1.25;
	else if (v_s.z > 0.0) o = o * 0.15 + v_alb * v_s.z * (v_s.z < 2.5 ? glow * (0.75 + 0.5 * h31(floor(v_wp * 0.31 + n * 0.5))) : 1.4);
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
}
