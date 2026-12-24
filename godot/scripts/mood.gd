class_name Mood
## Light, air and colour for each level.  All colours are linear light.

const DEF := {
	"saltback": {
		sun = Vector3(4.3, 2.55, 1.20), top = Vector3(0.085, 0.19, 0.40), hor = Vector3(0.62, 0.40, 0.27), gnd = Vector3(0.17, 0.12, 0.085),
		fog = Vector3(0.60, 0.40, 0.29), fog_sun = Vector3(1.55, 0.86, 0.40), air = Vector4(0.00021, 0.0, 0.010, 0.75),
		grade = Vector3(0.92, 1.10, 0.30), lift = Vector3(0.000, 0.004, 0.016), gain = Vector3(1.03, 1.0, 0.955),
		cloud = Vector4(0.50, 0.50, 1.0, 0.0), lit = Vector3(1.65, 1.02, 0.62), dark = Vector3(0.36, 0.27, 0.32), stars = 0.0, sunsize = 1.0, city = Vector3.ZERO,
		win = 0.45, amb = 1.18, wet = 0.0, lamp = Vector3(2.6, 1.25, 0.42), glow = 1.0, dust = Vector3(0.36, 0.26, 0.155), dust_amt = 0.85, head = 0.0, wind = 1.0, bloom = 0.55},
	"kiln": {
		sun = Vector3(4.4, 3.65, 2.60), top = Vector3(0.10, 0.27, 0.58), hor = Vector3(0.58, 0.55, 0.50), gnd = Vector3(0.34, 0.19, 0.11),
		fog = Vector3(0.66, 0.52, 0.40), fog_sun = Vector3(1.0, 0.78, 0.54), air = Vector4(0.00018, 20.0, 0.008, 0.7),
		grade = Vector3(0.80, 1.12, 0.34), lift = Vector3(0.006, 0.002, 0.010), gain = Vector3(1.03, 1.0, 0.95),
		cloud = Vector4(0.60, 0.40, 1.0, 0.0), lit = Vector3(1.5, 1.35, 1.15), dark = Vector3(0.55, 0.50, 0.50), stars = 0.0, sunsize = 1.2, city = Vector3.ZERO,
		win = 0.35, amb = 1.25, wet = 0.0, lamp = Vector3(2.6, 1.25, 0.42), glow = 0.9, dust = Vector3(0.46, 0.235, 0.115), dust_amt = 1.25, head = 0.0, wind = 0.8, bloom = 0.5},
	"mercy": {
		sun = Vector3(0.17, 0.24, 0.42), top = Vector3(0.016, 0.024, 0.052), hor = Vector3(0.078, 0.066, 0.108), gnd = Vector3(0.040, 0.034, 0.042),
		fog = Vector3(0.050, 0.040, 0.066), fog_sun = Vector3(0.07, 0.07, 0.10), air = Vector4(0.0011, 0.0, 0.012, 0.9),
		grade = Vector3(1.45, 1.12, 0.22), lift = Vector3(0.000, 0.004, 0.020), gain = Vector3(1.0, 1.0, 1.02),
		cloud = Vector4(0.38, 0.55, 1.0, 1.0), lit = Vector3(0.075, 0.055, 0.080), dark = Vector3(0.018, 0.016, 0.028), stars = 0.0, sunsize = 0.0, city = Vector3(0.10, 0.045, 0.060),
		win = 0.55, amb = 2.5, wet = 1.0, lamp = Vector3(1.95, 1.75, 2.05), glow = 1.35, dust = Vector3(0.05, 0.05, 0.055), dust_amt = 0.35, head = 1.0, wind = 1.0, bloom = 0.8},
	"widow": {
		sun = Vector3(3.1, 2.55, 2.05), top = Vector3(0.14, 0.25, 0.46), hor = Vector3(0.56, 0.61, 0.70), gnd = Vector3(0.40, 0.45, 0.54),
		fog = Vector3(0.52, 0.59, 0.70), fog_sun = Vector3(1.15, 0.92, 0.72), air = Vector4(0.00050, 60.0, 0.006, 0.9),
		grade = Vector3(0.80, 1.04, 0.26), lift = Vector3(0.000, 0.006, 0.018), gain = Vector3(1.0, 1.0, 1.0),
		cloud = Vector4(0.42, 0.55, 1.0, 0.3), lit = Vector3(1.35, 1.22, 1.12), dark = Vector3(0.42, 0.47, 0.56), stars = 0.0, sunsize = 0.8, city = Vector3.ZERO,
		win = 0.8, amb = 1.15, wet = 0.0, lamp = Vector3(2.6, 1.25, 0.42), glow = 0.9, dust = Vector3(0.66, 0.71, 0.80), dust_amt = 0.8, head = 0.0, wind = 0.6, bloom = 0.45},
	"garage": {
		sun = Vector3(5.2, 4.5, 3.7), top = Vector3(0.050, 0.056, 0.070), hor = Vector3(0.040, 0.040, 0.046), gnd = Vector3(0.035, 0.028, 0.022),
		fog = Vector3(0.012, 0.012, 0.014), fog_sun = Vector3(0.03, 0.02, 0.015), air = Vector4(0.012, 0.0, 0.05, 0.0),
		grade = Vector3(1.0, 1.08, 0.30), lift = Vector3(0.0, 0.003, 0.010), gain = Vector3(1.03, 1.0, 0.96),
		cloud = Vector4(2.0, 0.5, 0.0, 0.0), lit = Vector3.ZERO, dark = Vector3.ZERO, stars = 0.0, sunsize = 0.0, city = Vector3.ZERO,
		win = 0.8, amb = 1.0, wet = 0.0, lamp = Vector3(2.4, 1.5, 0.8), glow = 1.1, dust = Vector3(0.3, 0.2, 0.1), dust_amt = 0.0, head = 0.0, wind = 0.0, bloom = 0.7},
}

static func apply(id: String, sun_dir: Vector3, sky: ShaderMaterial, env: Environment, glow_on: bool) -> Dictionary:
	var m: Dictionary = DEF[id]
	Mats.g(&"g_sun_dir", sun_dir.normalized())
	Mats.g(&"g_sun_col", m.sun)
	Mats.g(&"g_sky_top", m.top)
	Mats.g(&"g_sky_hor", m.hor)
	Mats.g(&"g_sky_gnd", m.gnd)
	Mats.g(&"g_fog_col", m.fog)
	Mats.g(&"g_fog_sun", m.fog_sun)
	Mats.g(&"g_fog", m.air)
	Mats.g(&"g_grade", Vector4(m.grade.x, m.grade.y, m.grade.z, 2.0 if glow_on else 1.0))
	Mats.g(&"g_lift", m.lift)
	Mats.g(&"g_gain", m.gain)
	Mats.g(&"g_wet", m.wet)
	Mats.g(&"g_lamp_col", m.lamp)
	Mats.g(&"g_glow", m.glow if glow_on else 0.35)
	for k in [&"g_lamp0", &"g_lamp1", &"g_lamp2", &"g_cop", &"g_flash", &"g_head_pos"]:
		Mats.g(k, Vector4.ZERO)
	if sky:
		sky.set_shader_parameter("cloud", m.cloud)
		sky.set_shader_parameter("cloud_lit", m.lit)
		sky.set_shader_parameter("cloud_dark", m.dark)
		sky.set_shader_parameter("stars", m.stars)
		sky.set_shader_parameter("sun_size", m.sunsize)
		sky.set_shader_parameter("city", m.city)
	if env:
		env.glow_enabled = glow_on
		env.glow_intensity = m.bloom
	return m
