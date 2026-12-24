// Broken plastic, glass and gravel: small tumbling solids that bounce once and skid.
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
#include "part.gdshaderinc"
void vertex() {
	vec3 o = MODEL_MATRIX[0].xyz, u = MODEL_MATRIX[1].xyz, a = MODEL_MATRIX[2].xyz, b = MODEL_MATRIX[3].xyz;
	float t = g_time - a.x;
	v_t = t / max(a.y, 0.01);
	vec3 vel;
	vec3 p = fly(o, u, max(t, 0.0), b.y + 0.03, b.z, 0.25, 0.42, vel);
	float on = step(0.0, t) * step(v_t, 1.0);
	vec3 ax = normalize(vec3(h21(vec2(b.x, 1.0)), h21(vec2(b.x, 2.0)), h21(vec2(b.x, 3.0))) - 0.5);
	float an = (6.0 + 16.0 * h21(vec2(b.x, 4.0))) * min(t, 1.6 + 0.4 * b.x);
	float cs = cos(an), sn = sin(an);
	vec3 st = vec3(0.5 + 0.9 * h21(vec2(b.x, 5.0)), 0.25 + 0.5 * h21(vec2(b.x, 6.0)), 0.5 + 0.9 * h21(vec2(b.x, 7.0)));
	vec3 q = VERTEX * st;
	q = q * cs + cross(ax, q) * sn + ax * dot(ax, q) * (1.0 - cs);
	vec3 nn = NORMAL * cs + cross(ax, NORMAL) * sn + ax * dot(ax, NORMAL) * (1.0 - cs);
	v_wp = p + q * a.z * smoothstep(1.0, 0.85, v_t);
	v_n = nn;
	v_c = COLOR;
	POSITION = on > 0.5 ? PROJECTION_MATRIX * (VIEW_MATRIX * vec4(v_wp, 1.0)) : vec4(0.0, 0.0, 9.0, 1.0);
}
void fragment() {
	vec3 n = normalize(v_n);
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wp);
	vec3 c = pow(v_c.rgb, vec3(2.2));
	vec3 o = c * (ambient(n) + g_sun_col * max(dot(n, g_sun_dir), 0.0) * shadow_at(v_wp, n));
	o += env_refl(reflect(-v, n), 0.2, v_wp) * (0.05 + v_c.a * 0.4);
	o += (headlight(v_wp, n) + cop_light(v_wp, n) + flash_light(v_wp, n)) * c;
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
}
