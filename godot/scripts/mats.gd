class_name Mats
## Materials and the shared lighting state every shader reads.

static var shaders := {}
static var shadow_tex: Texture2D
static var live: Array = []

static func make(sh: String, params := {}) -> ShaderMaterial:
	if not shaders.has(sh):
		shaders[sh] = load("res://shaders/%s.gdshader" % sh)
	var m := ShaderMaterial.new()
	m.shader = shaders[sh]
	for k in params:
		m.set_shader_parameter(k, params[k])
	if shadow_tex and sh != "depth":
		m.set_shader_parameter("shadow_tex", shadow_tex)
	return m

static func g(k: StringName, v: Variant) -> void:
	RenderingServer.global_shader_parameter_set(k, v)

static func lin(c: Color) -> Vector3:
	return Vector3(pow(c.r, 2.2), pow(c.g, 2.2), pow(c.b, 2.2))

static func hexv(h: String) -> Vector3:
	return lin(Color(h))

## Give every surface of a model the right material by the name it was exported with.
static func dress(root: Node, table: Dictionary) -> void:
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var me := mi.mesh
		for i in me.get_surface_count():
			var sm := me.surface_get_material(i)
			var nm := sm.resource_name if sm else "vcol"
			mi.set_surface_override_material(i, table.get(nm, table.get("vcol")))
