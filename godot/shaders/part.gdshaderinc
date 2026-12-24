// Ballistic bits.  The instance matrix is a parcel: x = where it began, y = how fast, z = (born, lives, size), w = (seed, ground, pull).
#include "hs.gdshaderinc"
varying vec4 v_c;
varying vec3 v_wp;
varying vec3 v_n;
varying float v_t;

vec3 fly(vec3 o, vec3 u, float t, float gy, float pull, float drag, float bounce, out vec3 vel) {
	float k = drag > 0.0 ? (1.0 - exp(-drag * t)) / drag : t;
	vec3 p = o + u * k;
	p.y -= 0.5 * pull * t * t;
	vel = u * exp(-drag * t) - vec3(0.0, pull * t, 0.0);
	if (p.y < gy && pull > 0.0) {
		// one honest bounce, then it skids
		float a = 0.5 * pull, b = -u.y, c = gy - o.y;
		float h = max((-b + sqrt(max(b * b - 4.0 * a * c, 0.0))) / (2.0 * a), 0.0);
		h = min(h, t);
		float t2 = t - h;
		float vy = (pull * h - u.y) * bounce;
		vec3 q = o + u * (drag > 0.0 ? (1.0 - exp(-drag * h)) / drag : h);
		vec2 uh = u.xz * exp(-drag * h) * 0.6;
		float ks = (1.0 - exp(-2.4 * t2)) / 2.4;
		p = vec3(q.x + uh.x * ks, max(gy, gy + vy * t2 - 0.5 * pull * t2 * t2), q.z + uh.y * ks);
		vel = vec3(uh.x, vy - pull * t2, uh.y) * exp(-2.4 * t2);
	}
	return p;
}
