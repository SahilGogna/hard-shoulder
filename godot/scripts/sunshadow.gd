class_name SunShadow
extends SubViewport
## Our own shadow map: an orthographic camera on the sun that sees only the depth-writing copies on layer 11.

const LAYER := 1 << 10
var cam := Camera3D.new()
var span := 64.0
var depth := 220.0
var dir := Vector3.UP
var on := true

func _init() -> void:
	size = Vector2i(2048, 2048)
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	render_target_clear_mode = SubViewport.CLEAR_MODE_ALWAYS
	msaa_3d = Viewport.MSAA_DISABLED
	positional_shadow_atlas_size = 0
	disable_3d = false
	gui_disable_input = true
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color.WHITE
	e.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	cam.environment = e
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.cull_mask = LAYER
	add_child(cam)

func _ready() -> void:
	cam.current = true
	Mats.shadow_tex = get_texture()

func resize(px: int) -> void:
	size = Vector2i(px, px)

func enable(v: bool) -> void:
	on = v
	render_target_update_mode = SubViewport.UPDATE_ALWAYS if v else SubViewport.UPDATE_DISABLED

## Aim at a point; the map slides in whole texels so edges never crawl.
func aim(centre: Vector3, ambient := 1.0) -> void:
	cam.size = span
	cam.near = 0.5
	cam.far = depth
	var z := dir.normalized()
	var x := Vector3.UP.cross(z).normalized() if absf(z.y) < 0.98 else Vector3.RIGHT
	var y := z.cross(x)
	var b := Basis(x, y, z)
	var tx := span / float(size.x)
	var l := Vector3(x.dot(centre), y.dot(centre), z.dot(centre))
	l.x = snappedf(l.x, tx)
	l.y = snappedf(l.y, tx)
	var o := x * l.x + y * l.y + z * (l.z + depth * 0.5)
	cam.global_transform = Transform3D(b, o)
	# world to (u, v, depth 0..1), v runs downwards like the stored picture
	var inv := cam.global_transform.affine_inverse()
	var s := 1.0 / span
	var m := Projection(Vector4(s, 0, 0, 0), Vector4(0, -s, 0, 0), Vector4(0, 0, -1.0 / depth, 0), Vector4(0.5, 0.5, 0, 1))
	Mats.g(&"g_shadow_mat", m * Projection(inv))
	Mats.g(&"g_shadow", Vector4(ambient, float(size.x), 0.00045, 1.0 if on else 0.0))

## Add an invisible depth-only twin so an object casts a shadow.
static func twin(mi: MeshInstance3D, mat: ShaderMaterial) -> MeshInstance3D:
	var t := MeshInstance3D.new()
	t.mesh = mi.mesh
	t.skin = mi.skin
	t.layers = LAYER
	t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	t.material_override = mat
	t.name = "Sh_" + mi.name
	mi.get_parent().add_child(t)
	t.transform = mi.transform
	if not mi.skeleton.is_empty():
		t.skeleton = mi.skeleton
	return t
