extends Node
## The game's ears: decides what everything should sound like this instant and tells the mixing desk (shell/sound.js).
## The desk lives in the web page, so outside the browser every call here quietly does nothing.

const FAR := 130.0

var js: JavaScriptObject
var race: Race
var vol := 0.0
var heat := 0.2
var fight := 0.0
var odd := false
var revs := {}

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if OS.has_feature("web"):
		var hs: JavaScriptObject = JavaScriptBridge.get_interface("HS")
		if hs:
			js = hs.snd
	mix.call_deferred()

func mix() -> void:
	if js:
		js.mix(float(Game.opt.music), float(Game.opt.sfx))

## A sound with no place in the world: menus, stings, things that happen to you.
func play(n: String, v := 1.0, p := 1.0) -> void:
	if js:
		js.play(n, v, p)

## A sound somewhere on the road.
func at(n: String, w: Node3D, v := 1.0, p := 1.0) -> void:
	if js == null or race == null or vol <= 0.0:
		return
	var e := _ear(w.global_position, Vector3.ZERO, 11.0)
	var g: float = e[0] * v * vol
	if g > 0.004:
		js.at(n, g, p, e[1], 1400.0 + 17000.0 * exp(-float(e[3]) / 45.0))

func music(n: String) -> void:
	if js:
		js.music(n)

## Get a song ready without starting it.
func cue(n: String) -> void:
	if js:
		js.cue(n)

func ride(r: Race, v: float) -> void:
	race = r
	vol = v
	fight = 0.0
	heat = 0.2
	revs.clear()
	if js and r == null:
		js.silence()

func hush(on: bool) -> void:
	if js:
		js.hush(on)

## [gain, pan, doppler, distance] of something as heard from the camera.
func _ear(pos: Vector3, v: Vector3, near: float) -> Array:
	var c := race.cam
	var to := pos - c.global_position
	var dist := maxf(to.length(), 0.6)
	if dist > FAR:
		return [0.0, 0.0, 1.0, dist]
	var side := to.dot(c.global_basis.x) / maxf(dist, 2.2)
	var away := (v - c.vel).dot(to) / dist
	return [(1.0 - dist / FAR) / (1.0 + pow(dist / near, 1.7)), clampf(side * 0.85, -1.0, 1.0), clampf(343.0 / (343.0 + away), 0.6, 1.7), dist]

func tick(dt: float) -> void:
	if js == null or race == null or not is_instance_valid(race) or race.player == null:
		return
	odd = not odd
	if odd:
		return
	dt *= 2.0
	var p := race.player
	var show: bool = race.cam.mode == CamRig.Mode.SHOW
	var down: bool = p.st == Racer.St.DOWN
	var riding: bool = p.st in [Racer.St.RIDE, Racer.St.GRID, Racer.St.FINISH]
	var grid: bool = p.st == Racer.St.GRID
	# how much is going on
	fight = maxf(0.0, fight - dt * 0.35)
	if p.hit_t > 0.0 or p.rider.busy():
		fight = minf(1.0, fight + dt * 2.4)
	var left := 1.0 - clampf((race.track.finish_s - p.s) / 1500.0, 0.0, 1.0)
	var want := 0.12 + 0.55 * fight + 0.35 * float(p.boost) + 0.45 * left + 0.30 * clampf(race.bust, 0.0, 1.0) + (0.12 if p.place <= 3 else 0.0)
	heat = lerpf(heat, clampf(want, 0.0, 1.0), 1.0 - exp(-dt * 0.9))
	var tun: float = race.track.tunnel_at(p.s)
	# the road under the tyres
	var ad := absf(p.d)
	var ribs := 0.0
	var gravel := 0.0
	var slide := 0.0
	if riding and not p.air and not show:
		ribs = clampf(1.0 - absf(ad - 7.25) / 0.55, 0.0, 1.0)
		if p.rough > 0.0 and ad > 7.6:
			gravel = p.rough
	if down and not show:
		slide = Vector2(p.bv.x, p.bv.z).length()
	# whoever is making the start and the finish so loud
	var s0 := race.track.start_s
	var s1 := race.track.finish_s
	var cr := maxf(1.0 / (1.0 + pow((p.s - s0) / 42.0, 2.0)), 1.0 / (1.0 + pow((p.s - s1) / 60.0, 2.0)))
	if cr < 0.012:
		cr = 0.0
	# the law
	var law := [0.0, 0.0, 1.0]
	for c in race.cops:
		if c.st == Racer.St.RIDE:
			var e := _ear(c.global_position, c.world_vel, 34.0)
			if e[0] > law[0]:
				law = [minf(float(e[0]) * 0.75, 0.42), e[1], e[2]]
	var idle := 0.0
	if grid:
		idle = 0.55 * maxf(0.0, sin(race.time * 2.6)) * float(race.phase == Race.Phase.COUNT) + Input.get_action_strength("gas") * 0.6
	var line := "%.2f,%.2f,%d,%.3f,%.2f,%.2f,%d,%.1f,%d,%.2f,%.2f,%.2f,%.2f,%.1f,%.2f,%.2f,%.3f,0,%.2f,%.3f,%.2f,%.3f,%d,%d" % [
		vol, race.slow, int(p.spec.tone) if riding and not show else -1, p.rpm + idle, maxf(p.gas, idle), clampf(p.shift * 8.0, 0.0, 1.0), int(p.boost), p.v if riding else race.cam.vel.length() * 0.6, int(p.air), p.skid, p.scrape, gravel, ribs, slide,
		tun, float(race.track.mood.wet), cr, heat, law[0], law[1], law[2], int(race.cam.mode == CamRig.Mode.HELMET), int(down)]
	# the three loudest bikes around us
	var best := []
	for r in race.racers:
		if (r == p and not show) or not r.st in [Racer.St.RIDE, Racer.St.GRID, Racer.St.FINISH]:
			continue
		if absf(r.s - p.s) > FAR + 20.0:
			continue
		var e := _ear(r.global_position, r.world_vel, 6.5)
		if e[0] > 0.004:
			best.append([e[0], r, e])
	best.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for i in 3:
		if i < best.size():
			var r: Racer = best[i][1]
			var e: Array = best[i][2]
			var q := r.rpm
			if r.st == Racer.St.GRID:
				q += 0.42 * maxf(0.0, sin(race.time * (2.2 + 0.37 * r.get_index()) + r.get_index() * 2.1))
			line += ",%d,%.3f,%.3f,%.2f,%.3f" % [int(r.spec.tone), q, e[0], e[1], e[2]]
		else:
			line += ",-1,0,0,0,1"
	# and the two loudest things that are not bikes
	best.clear()
	for c in race.traffic.cars:
		if c.v < 2.0 or absf(c.s - p.s) > 110.0:
			continue
		var e := _ear(c.node.global_position, -c.node.global_basis.z.normalized() * c.v, 5.5 if c.dim.z < 6.5 else 9.0)
		if e[0] > 0.006:
			best.append([e[0], c, e])
	best.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for i in 2:
		if i < best.size():
			var c: Traffic.Car = best[i][1]
			var e: Array = best[i][2]
			line += ",%d,%.3f,%.2f,%.3f" % [1 if c.dim.z > 6.5 else 0, float(e[0]) * clampf(0.35 + absf(c.v) / 45.0, 0.0, 1.1), e[1], e[2]]
		else:
			line += ",-1,0,0,1"
	js.frame(line)
