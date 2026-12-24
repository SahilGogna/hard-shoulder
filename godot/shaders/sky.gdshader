// Sky dome: air, sun or moon, moving cloud, stars.  Pure arithmetic.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "hs.gdshaderinc"
uniform vec4 cloud = vec4(0.48, 0.55, 1.0, 0.0);   // cover, softness, brightness, storm
uniform vec3 cloud_lit = vec3(1.6, 1.05, 0.65);
uniform vec3 cloud_dark = vec3(0.30, 0.26, 0.32);
uniform float stars = 0.0;
uniform float sun_size = 1.0;
uniform vec3 city = vec3(0.0);
varying vec3 v_d;

void vertex() {
	v_d = VERTEX;
	POSITION = PROJECTION_MATRIX * vec4(mat3(VIEW_MATRIX) * VERTEX * 1000.0, 1.0);
	POSITION.z = CLIP_SPACE_FAR * POSITION.w * 0.999999;
}

float fb(vec2 p) {
	float s = 0.0, a = 0.5;
	for (int i = 0; i < 5; i++) { s += a * vn(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; }
	return s;
}

void fragment() {
	vec3 d = normalize(v_d);
	vec3 c = sky_dir(d);
	float s = max(dot(d, g_sun_dir), 0.0);
	c += g_sun_col * (smoothstep(0.99955, 0.99985, s) * 14.0 * sun_size + pow(s, 900.0) * 1.2 + pow(s, 90.0) * 0.10) * step(0.0, d.y + 0.02);
	if (stars > 0.01 && d.y > 0.0) {
		vec3 q = floor(d * 190.0);
		float h = h31(q);
		vec3 f = fract(d * 190.0) - 0.5;
		c += stars * step(0.993, h) * smoothstep(0.35, 0.0, length(f)) * (0.4 + 0.6 * sin(g_time * 3.0 + h * 900.0)) * smoothstep(0.0, 0.3, d.y);
	}
	if (d.y > 0.005) {
		vec2 uv = d.xz / (d.y + 0.11);
		vec2 dr = vec2(g_time * 0.004, g_time * 0.0015);
		float lo = fb(uv * 1.15 + dr);
		float w = fb(uv * 2.7 + lo * 1.8 + dr * 2.0);
		float dens = lo * 0.62 + w * 0.42;
		float k = smoothstep(cloud.x, cloud.x + cloud.y * 0.5, dens);
		// light through the edge towards the sun
		vec2 sd = normalize(g_sun_dir.xz + 1e-4) * 0.16;
		float d2 = fb((uv + sd) * 1.15 + dr) * 0.62 + w * 0.42;
		float lit = clamp(0.55 + (dens - d2) * 3.6, 0.0, 1.0);
		vec3 cc = mix(cloud_dark, cloud_lit, lit * (1.0 - 0.55 * smoothstep(0.0, 0.5, dens - cloud.x)));
		cc += g_fog_sun * pow(s, 10.0) * (1.0 - k) * 2.0;
		float hz = smoothstep(0.0, 0.16, d.y);
		c = mix(c, cc * cloud.z, k * 0.92 * hz);
		float hi = smoothstep(0.52, 0.80, fb(vec2(uv.x * 0.7 + uv.y * 0.2, uv.y * 2.6) * 0.8 + 7.0 + dr * 3.0));
		c = mix(c, cloud_lit * 0.85 * cloud.z, hi * 0.35 * hz * (1.0 - k));
	}
	c += city * exp(-max(d.y, 0.0) * 9.0);
	float hz2 = exp(-max(d.y, 0.0) * 14.0) * g_fog.w;
	c = mix(c, mix(g_fog_col, g_fog_sun, 0.75 * pow(s, 6.0)), hz2);
	if (d.y < 0.0) c = mix(c, mix(g_fog_col, g_fog_sun, 0.75 * pow(s, 6.0)), smoothstep(0.0, -0.02, d.y));
	ALBEDO = display(c);
	ALPHA = 1.0;
}
