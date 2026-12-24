// The name, cut from plate and lit like a sign at dusk.  Lit in the camera's own space so it always reads.
shader_type spatial;
render_mode unshaded, cull_back, fog_disabled;
#include "hs.gdshaderinc"
uniform float lift = 1.0;      // the menus lay a shade over the left of the screen; this gets the name back out from under it
varying vec3 v_alb;
varying float v_ao;
varying vec3 v_n;
varying vec3 v_p;
varying vec2 v_s;

void vertex() {
	float ch = floor(UV2.x + 0.5);
	vec3 c = pow(COLOR.rgb, vec3(2.2));
	if (ch > 2.5) c = vec3(0.90, 0.84, 0.72); else if (ch > 0.5) c = vec3(0.60, 0.028, 0.012);
	v_alb = c;
	v_ao = COLOR.a;
	v_s = UV;
	v_p = VERTEX;
	v_n = normalize(mat3(VIEW_MATRIX) * (MODEL_NORMAL_MATRIX * NORMAL));
	vec4 q = PROJECTION_MATRIX * (VIEW_MATRIX * (MODEL_MATRIX * vec4(VERTEX, 1.0)));
	q.z = q.z * 0.02 + q.w * 0.98 * (CLIP_SPACE_FAR > 0.5 ? -1.0 : 1.0);
	POSITION = q;
}

void fragment() {
	vec3 n = normalize(v_n);
	float gn = vn3(v_p * vec3(5.0, 5.0, 5.0)) * 0.55 + vn3(v_p * 23.0) * 0.45;
	float chip = smoothstep(0.66, 0.74, vn3(v_p * 3.3) * 0.6 + vn3(v_p * 17.0) * 0.4 + max(-v_p.y * 0.08, 0.0));
	vec3 c = mix(v_alb * (0.86 + 0.28 * gn), vec3(0.055, 0.050, 0.048), chip * 0.55 * step(0.2, max(v_alb.r, v_alb.g)));
	vec3 l1 = normalize(vec3(-0.45, 0.72, 0.62)), l2 = normalize(vec3(0.9, 0.10, 0.10));
	float d1 = max(dot(n, l1), 0.0), d2 = max(dot(n, l2), 0.0);
	vec3 h1 = normalize(l1 + vec3(0.0, 0.0, 1.0));
	vec3 o = c * (vec3(3.3, 2.95, 2.45) * d1 + vec3(2.4, 0.95, 0.32) * d2 + vec3(0.34, 0.36, 0.44) * (0.5 + 0.5 * n.y));
	o += vec3(1.0, 0.92, 0.8) * pow(max(dot(n, h1), 0.0), 60.0) * 0.5 * (1.0 - chip);
	o *= v_ao * v_ao * lift;
	ALBEDO = display(o / g_grade.x);
}
