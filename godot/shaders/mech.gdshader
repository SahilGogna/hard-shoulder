// Bikes, riders, cars and anything else that moves.  Nothing is sampled from an image: colour, roughness,
// metal, occlusion and edge wear come off the vertices, and fine grain is computed here.
shader_type spatial;
render_mode unshaded, cull_back, fog_disabled;
#include "hs.gdshaderinc"

uniform vec3 paint_a = vec3(0.55, 0.018, 0.010);
uniform vec3 paint_b = vec3(0.008, 0.009, 0.011);
uniform vec3 paint_c = vec3(0.85, 0.80, 0.70);
uniform float dirt = 0.25;
uniform vec3 dirt_col = vec3(0.11, 0.07, 0.035);
uniform float glow = 1.0;
uniform float brake = 0.0;
uniform float amb_k = 1.0;    // tunnel darkness
uniform float sun_k = 1.0;    // baked sun at this place
uniform float rim_k = 0.25;
uniform float flash_k = 0.0;
uniform vec3 flash_c = vec3(1.0);
uniform vec4 axle[7];         // wheel centres, model space
uniform float spin = 0.0;
uniform float steer_ang = 0.0;
uniform float flake = 1.0;
uniform float fade = 1.0;     // dissolves whatever is right in front of the lens

varying vec3 v_alb;
varying vec4 v_s;             // roughness, metal, emission, wear
varying float v_ao;
varying vec3 v_obj;
varying float v_paint;
varying vec3 v_wp;
varying vec3 v_n;

void vertex() {
	vec3 c = pow(COLOR.rgb, vec3(2.2));
	float ch = floor(UV2.x + 0.5);
	int ax = int(floor(ch / 10.0 + 0.01));
	ch -= float(ax) * 10.0;
	if (ax > 0) {
		vec3 o = axle[ax].xyz;
		vec3 p = VERTEX - o;
		float a = spin / max(axle[ax].w, 0.1);
		float cs = cos(a), sn = sin(a);
		p.yz = vec2(p.y * cs - p.z * sn, p.y * sn + p.z * cs);
		vec3 nn = NORMAL;
		nn.yz = vec2(nn.y * cs - nn.z * sn, nn.y * sn + nn.z * cs);
		VERTEX = p + o;
		NORMAL = nn;
	}
	if (ch > 2.5) c = paint_c; else if (ch > 1.5) c = paint_b; else if (ch > 0.5) c = paint_a;
	v_paint = step(0.5, ch);
	v_alb = c;
	float m = UV.y;
	float e = m > 1.5 ? m - 2.0 : 0.0;
	if (e > 0.0 && c.r > c.g * 4.0) e *= 0.30 + brake;
	v_s = vec4(UV.x, m > 1.5 ? 0.0 : m, e, UV2.y);
	v_ao = COLOR.a;
	v_obj = VERTEX;
	v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = MODEL_NORMAL_MATRIX * NORMAL;
}

void fragment() {
	if (fade < 0.99) {
		vec2 q = floor(FRAGCOORD.xy);
		if (fract(52.9829189 * fract(dot(q, vec2(0.06711056, 0.00583715)))) > fade) discard;
	}
	vec3 n = normalize(v_n);
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wp);
	float gn = vn3(v_obj * 23.0);
	float ao = v_ao * v_ao * (3.0 - 2.0 * v_ao);
	float low = smoothstep(0.75, 0.1, v_obj.y);
	float grime = dirt * clamp((1.0 - ao) * 0.9 + low * 0.55, 0.0, 1.0) * smoothstep(0.15, 0.8, gn + (1.0 - v_ao) * 0.4);
	vec3 c = v_alb;
	float worn = v_s.w * smoothstep(0.35, 0.9, gn) * (v_s.y > 0.5 ? 0.35 : 0.10);
	c = mix(c, c * 1.6 + 0.02, worn);
	c = mix(c, dirt_col, grime * (v_s.z > 0.0 ? 0.0 : 0.7));
	float r = clamp(v_s.x + grime * 0.45 + (gn - 0.5) * 0.10 * v_s.x, 0.05, 1.0);
	float wet = g_wet * smoothstep(-0.2, 0.6, n.y + gn * 0.5);
	r = mix(r, r * 0.45, wet);
	c *= mix(1.0, 0.75, wet * (1.0 - v_s.y));
	float metal = v_s.y * (1.0 - grime);
	float coat = v_paint * (1.0 - grime);
	vec3 f0 = mix(vec3(0.04), c, metal);
	vec3 dif = c * (1.0 - metal);
	// light
	float nv = max(dot(n, v), 0.001);
	float sh = shadow_at(v_wp, n) * sun_k;
	float nl = max(dot(n, g_sun_dir), 0.0);
	vec3 hv = normalize(g_sun_dir + v);
	float nh = max(dot(n, hv), 0.0), vh = max(dot(v, hv), 0.0);
	float a = max(r * r, 0.012);
	vec3 fr = f0 + (1.0 - f0) * pow(1.0 - vh, 5.0);
	vec3 sun = g_sun_col * sh;
	vec3 o = sun * nl * (dif + fr * min(d_ggx(nh, a) * 0.25 / max(nl + nv, 0.12) * 3.0, 24.0));
	// clear coat with metallic flake under it
	float fl = 0.0;
	if (coat > 0.01) {
		fl = step(0.965, h31(floor(v_obj * 900.0))) * smoothstep(9.0, 2.0, distance(v_wp, CAMERA_POSITION_WORLD)) * flake;
		o += coat * sun * nl * (0.04 + 0.96 * pow(1.0 - vh, 5.0)) * min(d_ggx(nh, 0.012) * 0.6, 40.0);
		o += coat * sun * fl * c * 5.0 * pow(nh, 12.0);
	}
	// sky
	vec3 am = ambient(n) * ao * amb_k;
	o += am * dif;
	vec3 rd = reflect(-v, n);
	float fres = pow(1.0 - nv, 5.0);
	vec3 er = env_refl(rd, r, v_wp) * amb_k * (0.35 + 0.65 * ao);
	o += er * (f0 + (max(vec3(1.0 - r), f0) - f0) * fres) * (1.0 - r * 0.55);
	if (coat > 0.01) o += coat * env_refl(rd, 0.04, v_wp) * amb_k * (0.045 + 0.75 * fres) * ao;
	o += g_sky_hor * rim_k * pow(1.0 - nv, 3.0) * ao * amb_k * (0.4 + 0.6 * max(n.y + 0.3, 0.0));
	// lamps, headlight, strobes, sparks
	vec2 l0 = punct(v_wp, n, v, r, g_lamp0, 26.0) + punct(v_wp, n, v, r, g_lamp1, 26.0) + punct(v_wp, n, v, r, g_lamp2, 26.0);
	o += g_lamp_col * (l0.x * dif + min(l0.y, 6.0) * mix(vec3(0.25), f0, metal) + coat * min(l0.y, 6.0) * 0.4);
	vec3 pl = cop_light(v_wp, n) + flash_light(v_wp, n) + headlight(v_wp, n) * 0.8;
	o += pl * (dif + f0 * 0.6 + 0.05 * coat);
	o = o * (v_s.z > 0.0 ? 0.15 : 1.0) + v_alb * v_s.z * glow * 1.5;
	o = mix(o, flash_c, flash_k);
	ALBEDO = display(fogged(o, v_wp, CAMERA_POSITION_WORLD));
}
