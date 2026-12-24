class_name Ink
## Road paint: the type, colours and shapes that every screen is drawn with.  No pictures, only outlines.

const PAPER := Color(0.953, 0.933, 0.886)
const YEL := Color(0.969, 0.718, 0.114)
const RED := Color(0.839, 0.227, 0.133)
const TAR := Color(0.055, 0.059, 0.071)
const COP := Color(0.16, 0.42, 0.98)
const SK := 0.19            # everything leans as far as the italics do

static var fonts := {}

static func font(k: String, track := 0) -> Font:
	var key := "%s%d" % [k, track]
	if not fonts.has(key):
		var f: Font = load("res://fonts/CooperHewitt-%s.otf" % {"heavy": "Heavy", "heavyi": "HeavyItalic", "bold": "Bold", "boldi": "BoldItalic", "semi": "Semibold", "semii": "SemiboldItalic", "med": "Medium"}[k])
		if track != 0:
			var v := FontVariation.new()
			v.base_font = f
			v.spacing_glyph = track
			f = v
		fonts[key] = f
	return fonts[key]

static func width(s: String, size: int, f := "semi", track := 0) -> float:
	return font(f, track).get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x

## p is on the baseline.  al: 0 left, 0.5 centre, 1 right.  sh: strength of the dark edge behind it.
static func text(ci: CanvasItem, p: Vector2, s: String, size: int, col: Color, f := "semi", al := 0.0, sh := 0.0, track := 0) -> float:
	var fo := font(f, track)
	var w := fo.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	p.x -= w * al
	if sh > 0.0:
		var o := maxf(1.5, size * 0.035)
		ci.draw_string(fo, p + Vector2(o, o * 1.3), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0.02, 0.02, 0.03, sh * col.a))
	ci.draw_string(fo, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)
	return w

## Numbers whose digits never shuffle sideways as they change.  Right edge at p.x.
static func digits(ci: CanvasItem, p: Vector2, s: String, size: int, col: Color, f := "heavyi", sh := 0.0, cell := 0.0) -> float:
	var fo := font(f)
	if cell <= 0.0:
		cell = fo.get_string_size("0", HORIZONTAL_ALIGNMENT_LEFT, -1, size).x * 0.98
	var x := p.x - cell * s.length()
	var o := maxf(1.5, size * 0.03)
	for pass_ in (2 if sh > 0.0 else 1):
		var dark := sh > 0.0 and pass_ == 0
		for i in s.length():
			var c := s[i]
			var w := fo.get_string_size(c, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
			ci.draw_string(fo, Vector2(x + i * cell + (cell - w) * 0.5, p.y) + (Vector2(o, o * 1.3) if dark else Vector2.ZERO), c, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0.02, 0.02, 0.03, sh * col.a) if dark else col)
	return cell * s.length()

## A leaning bar.  x, y is the top left of its upright version.
static func bar(ci: CanvasItem, x: float, y: float, w: float, h: float, col: Color, sk := SK) -> void:
	if w <= 0.2:
		return
	var o := h * sk
	ci.draw_colored_polygon(PackedVector2Array([Vector2(x + o, y), Vector2(x + w + o, y), Vector2(x + w, y + h), Vector2(x, y + h)]), col)

static func bar2(ci: CanvasItem, x: float, y: float, w: float, h: float, a: Color, b: Color, sk := SK) -> void:
	if w <= 0.2:
		return
	var o := h * sk
	ci.draw_polygon(PackedVector2Array([Vector2(x + o, y), Vector2(x + w + o, y), Vector2(x + w, y + h), Vector2(x, y + h)]), PackedColorArray([a, b, b, a]))

## A lick of road paint with worn ends.
static func lick(ci: CanvasItem, x: float, y: float, w: float, h: float, col: Color, seed_ := 1) -> void:
	if w <= 1.0:
		return
	var o := h * SK
	var pts := PackedVector2Array()
	var n := 7
	for i in n + 1:
		var t := float(i) / n
		var j := (fmod(sin(seed_ * 12.9898 + i * 78.233) * 43758.5453, 1.0)) * h * 0.13
		pts.append(Vector2(x + w + o * (1.0 - t) + j, y + h * t))
	for i in n + 1:
		var t := 1.0 - float(i) / n
		var j := (fmod(sin(seed_ * 4.898 + i * 37.719) * 24634.6345, 1.0)) * h * 0.13
		pts.append(Vector2(x + o * (1.0 - t) + j, y + h * t))
	ci.draw_colored_polygon(pts, col)

## Four corners, four colours.
static func quad(ci: CanvasItem, r: Rect2, tl: Color, tr: Color, br: Color, bl: Color) -> void:
	ci.draw_polygon(PackedVector2Array([r.position, r.position + Vector2(r.size.x, 0), r.end, r.position + Vector2(0, r.size.y)]), PackedColorArray([tl, tr, br, bl]))

static func shade_v(ci: CanvasItem, r: Rect2, top: float, bot: float) -> void:
	quad(ci, r, Color(0.02, 0.02, 0.03, top), Color(0.02, 0.02, 0.03, top), Color(0.02, 0.02, 0.03, bot), Color(0.02, 0.02, 0.03, bot))

static func shade_h(ci: CanvasItem, r: Rect2, left: float, right: float) -> void:
	quad(ci, r, Color(0.02, 0.02, 0.03, left), Color(0.02, 0.02, 0.03, right), Color(0.02, 0.02, 0.03, right), Color(0.02, 0.02, 0.03, left))

## A key, or a pad button when that is what is being held.
static func key(ci: CanvasItem, p: Vector2, s: String, h := 34.0, down := false) -> float:
	var fs := int(h * 0.56)
	var tw := width(s, fs, "bold")
	var w := maxf(h, tw + h * 0.62)
	var y := p.y + (h * 0.07 if down else 0.0)
	var r := h * 0.20
	if not down:
		rrect(ci, Rect2(p.x, y + h * 0.10, w, h), r, Color(0.45, 0.42, 0.36))
	rrect(ci, Rect2(p.x, y, w, h), r, YEL if down else PAPER)
	text(ci, Vector2(p.x + w * 0.5, y + h * 0.70), s, fs, TAR, "bold", 0.5)
	return w

static func rrect(ci: CanvasItem, q: Rect2, r: float, col: Color) -> void:
	var pts := PackedVector2Array()
	var c := [q.position + Vector2(q.size.x - r, r), q.end - Vector2(r, r), q.position + Vector2(r, q.size.y - r), q.position + Vector2(r, r)]
	for k in 4:
		for i in 5:
			var a := -PI * 0.5 + (k + i / 4.0) * PI * 0.5
			pts.append(c[k] + Vector2(cos(a), sin(a)) * r)
	ci.draw_colored_polygon(pts, col)

## Outlines of the things people hit each other with, 100 units long, grip at the left.
const TOOLS := {
	"bat": [[Vector2(0, -3), Vector2(2, -5), Vector2(5, -3), Vector2(34, -3.4), Vector2(62, -7), Vector2(92, -8.6), Vector2(99, -6), Vector2(100, 0), Vector2(99, 6), Vector2(92, 8.6), Vector2(62, 7), Vector2(34, 3.4), Vector2(5, 3), Vector2(2, 5), Vector2(0, 3)]],
	"wrench": [[Vector2(0, -6), Vector2(8, -9), Vector2(16, -5), Vector2(72, -5), Vector2(80, -13), Vector2(94, -15), Vector2(100, -10), Vector2(86, -5), Vector2(86, 5), Vector2(100, 10), Vector2(94, 15), Vector2(80, 13), Vector2(72, 5), Vector2(16, 5), Vector2(8, 9), Vector2(0, 6)]],
	"baton": [[Vector2(0, -4.5), Vector2(28, -4.5), Vector2(28, -3), Vector2(98, -3), Vector2(100, 0), Vector2(98, 3), Vector2(28, 3), Vector2(28, 4.5), Vector2(0, 4.5)], [Vector2(24, 4), Vector2(31, 4), Vector2(31, 20), Vector2(24, 20)]],
	"sign": [[Vector2(0, -2.5), Vector2(66, -2.5), Vector2(66, 2.5), Vector2(0, 2.5)], [Vector2(62, -9), Vector2(71, -19), Vector2(86, -19), Vector2(98, -8), Vector2(98, 8), Vector2(86, 19), Vector2(71, 19), Vector2(62, 9)]],
}

static func tool(ci: CanvasItem, p: Vector2, kind: String, l: float, ang: float, col: Color) -> void:
	var tr := Transform2D(ang, p).scaled_local(Vector2(l, l) * 0.01)
	if kind == "chain":
		for i in 8:
			var c := Vector2(6 + i * 12.4, sin(i * 0.9) * 4.0)
			var wide := i % 2 == 0
			var pts := PackedVector2Array()
			for k in 15:
				var a := TAU * k / 14
				pts.append(tr * (c + Vector2(cos(a) * 8.0, sin(a) * (4.6 if wide else 1.4))))
			ci.draw_polyline(pts, col, maxf(1.5, l * 0.026), true)
		return
	for o in TOOLS.get(kind, []):
		var pts := PackedVector2Array()
		for v in o:
			pts.append(tr * v)
		ci.draw_colored_polygon(pts, col)
	if kind == "sign":
		text(ci, tr * Vector2(80, 0) + Vector2(0, l * 0.035), "NO", int(l * 0.13), TAR, "heavy", 0.5)

## The finish flag, as a strip of squares.
static func checks(ci: CanvasItem, x: float, y: float, w: float, h: float, a: Color, b: Color, rows := 2, sk := 0.0) -> void:
	var q := h / rows
	var n := int(ceil(w / q))
	for j in rows:
		for i in n:
			bar(ci, x + i * q + (rows - 1 - j) * q * sk, y + j * q, minf(q, w - i * q), q, a if (i + j) % 2 == 0 else b, sk)

static func back(t: float) -> float:       # overshoots a little, then settles
	t = clampf(t, 0.0, 1.0) - 1.0
	return t * t * (2.7 * t + 1.7) + 1.0

static func out(t: float) -> float:
	t = 1.0 - clampf(t, 0.0, 1.0)
	return 1.0 - t * t * t

static func clock(t: float) -> String:
	return "%d:%04.1f" % [int(t / 60.0), fmod(t, 60.0)]

static func nth(n: int) -> String:
	return ["TH", "ST", "ND", "RD"][n] if n < 4 else "TH"
