extends Node
## Workshop tools: ?sim runs whole races without a picture, ?bench=<seconds> times what each part of the picture costs.

## Whole races without a picture, as fast as they will go.
func simulate() -> void:
	if Game.query.has("tumble"):
		tumble()
		return
	var id: String = Game.query.get("race", "saltback")
	var tier := int(Game.query.get("tier", "0"))
	var app: Node = get_parent()
	var track := Track.new()
	add_child(track)
	track.open(id)
	track.mood = Mood.DEF[id]
	var race := Race.new()
	add_child(race)
	race.shadows_on = false
	race.auto = true
	race.setup(track, tier, app.cam, app.sun, Game.query.get("bike", "vandal"))
	race.phase = Race.Phase.COUNT
	race.count = 0.05
	race.ace = float(Game.query.get("ace", "0"))
	var trace := ""
	var next := 0.05
	var stat := {"down": {}, "notes": 0, "maxair": 0.0, "off": 0.0, "head_in_car": 0.0, "head_in_wall": 0.0}
	race.note.connect(func(a: String, b: String, c: String) -> void:
		stat.notes += 1
		if c in ["down", "ko", "cop", "finish", "bad"]: print("  %5.1f %s | %s" % [race.clock, a, b]))
	var t0 := Time.get_ticks_usec()
	var n := 0
	var peak := 0
	while not race.gone and n < 60 * 300 and not (n > 1800 and race.player.s < 200.0):
		var t1 := Time.get_ticks_usec()
		race.tick(1.0 / 60.0)
		peak = maxi(peak, Time.get_ticks_usec() - t1)
		n += 1
		for r in race.racers:
			if r.air: stat.maxair = maxf(stat.maxair, r.air_t)
			if absf(r.d) > 9.2 and r.st == Racer.St.RIDE: stat.off += 1.0 / 60.0
			if r.st == Racer.St.RIDE:
				var top: Vector3 = r.pivot.global_transform * Vector3(0.0, 1.45, 0.15) - r.global_position      # where the helmet is, over the road
				var hd := r.d + top.dot(r.global_basis.x)
				for c in race.traffic.cars:
					if absf(r.s - c.s) < c.dim.z * 0.5 - 0.2 and absf(hd - c.d) < c.dim.x * 0.5 - 0.02 and top.y < c.dim.y: stat.head_in_car += 1.0 / 60.0
				if track.kind_at(r.s, hd > 0.0) == 1 and absf(hd) > track.limit_at(r.s, hd > 0.0) + 0.05: stat.head_in_wall += 1.0 / 60.0
			if is_nan(r.s) or is_nan(r.d) or is_nan(r.v):
				print("NAN ", r.id, " ", r.s, " ", r.d, " ", r.v); get_tree().quit(1); return
		var q := (race.player.s - track.start_s) / (track.finish_s - track.start_s)
		if q >= next:
			var lead := 0.0
			var gaps := []
			for r in race.rivals:
				lead = maxf(lead, r.s - race.player.s)
				gaps.append(int(r.s - race.player.s))
			gaps.sort()
			if next < 0.11 or next > 0.45 and next < 0.55: print("GAPS at %d%%: %s" % [int(q * 100), gaps])
			trace += "%d(%+.0f) " % [race.player.place, lead]
			next += 0.05 if next < 0.21 else 0.1
		if n % 1200 == 0 and not Game.query.has("ace"):
			var l := ""
			for r in race.racers: l += "%s:%.0f/%.0f " % [r.id.left(4), r.s, r.v]
			print("t=%.0f cars=%d %s" % [race.clock, race.traffic.cars.size(), l])
	print("SIM ", id, " tier ", tier, " frames ", n, " mean us/frame ", (Time.get_ticks_usec() - t0) / n, " peak ", peak, " ", stat)
	print("TRACE %s tier %d %s ace %s: %s| finished %d in %.0f s, off %d times" % [id, tier, Game.query.get("bike", "vandal"), Game.query.get("ace", "-"), trace, race.player.place, race.player.finish_t, stat.notes])
	var s := race.summary()
	for o in s.order: print("   %-16s %.1f s  kos %d%s" % [o[0], o[1], o[3], "  <you" if o[2] else ""])
	print("   ", s.tally, " cash ", s.cash, " bike ", race.player.bike_hp)
	get_tree().quit()

## One frame, start to finish, with the graphics card made to catch up before the clock stops.
func _sync() -> float:
	await get_tree().process_frame
	var t := Time.get_ticks_usec()
	await RenderingServer.frame_post_draw
	if OS.has_feature("web"):
		JavaScriptBridge.eval("(()=>{const g=(window.__g=window.__g||document.querySelector('canvas').getContext('webgl2'));g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,(window.__p=window.__p||new Uint8Array(4)));})()", true)
	return (Time.get_ticks_usec() - t) / 1000.0

## Freeze one moment and switch things off one at a time to see what each costs.
func bench() -> void:
	var app: Node = get_parent()
	var vp := get_viewport()
	var race: Race = app.race
	var track: Track = app.track
	var tests := {
		"base": func(_o: bool) -> void: pass,
		"noshadow": func(o: bool) -> void: app.sun.enable(not o),
		"msaa0": func(o: bool) -> void: vp.msaa_3d = Viewport.MSAA_DISABLED if o else Viewport.MSAA_4X,
		"msaa2": func(o: bool) -> void: vp.msaa_3d = Viewport.MSAA_2X if o else Viewport.MSAA_4X,
		"noglow": func(o: bool) -> void: app.env.glow_enabled = not o,
		"scale.5": func(o: bool) -> void: vp.scaling_3d_scale = 0.5 if o else 1.0,
		"noracers": func(o: bool) -> void:
			for r in race.racers: r.visible = not o,
		"notraffic": func(o: bool) -> void: race.traffic.visible = not o,
		"nofx": func(o: bool) -> void: race.fx.visible = not o,
		"noland": func(o: bool) -> void: track.get_child(0).visible = not o,
		"noprops": func(o: bool) -> void:
			for c in track.get_children():
				if c is MultiMeshInstance3D and c != track.air: c.transparency = 0.0; c.layers = (0 if o else (SunShadow.LAYER if c.material_override else 1)),
		"noair": func(o: bool) -> void: track.air.visible = not o,
		"nosky": func(o: bool) -> void: track.get_child(1).visible = not o,
		"lod.3": func(o: bool) -> void:
			for r in race.racers:
				for m: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
					if not m.layers & SunShadow.LAYER: m.lod_bias = 0.3 if o else 1.0,
		"base2": func(_o: bool) -> void: pass,
		"nowater": func(o: bool) -> void:
			if track.water: track.water.visible = not o}
	var only: String = Game.query.get("only", "")
	for k in tests:
		if only != "" and not k in only.split(","):
			continue
		var all := [[], []]
		for rep in 3:
			for o in 2:
				tests[k].call(o == 1)
				for i in 4: await _sync()
				for i in 14: all[o].append(await _sync())
		tests[k].call(false)
		all[0].sort()
		all[1].sort()
		print("BENCH %-10s with %.2f  without %.2f  saves %.2f ms   best %.2f / %.2f" % [k, all[0][21], all[1][21], all[0][21] - all[1][21], all[0][4], all[1][4]])
	print("BENCH DONE")

## Throw the player off a few hundred times, everywhere, and ask each frame: can the camera see them?  ?sim&tumble=300&race=kiln
func tumble() -> void:
	var id: String = Game.query.get("race", "saltback")
	var app: Node = get_parent()
	var track := Track.new()
	add_child(track)
	track.open(id)
	track.mood = Mood.DEF[id]
	var race := Race.new()
	add_child(race)
	race.shadows_on = false
	race.setup(track, 1, app.cam, app.sun, "vandal")
	race.phase = Race.Phase.RUN
	race.count = 0.0
	for r in race.racers: r.st = Racer.St.RIDE
	race.cop_t = 1e9
	race.auto = true
	app.cam.mode = CamRig.Mode.CHASE
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var p := race.player
	var all := 0
	var lost := {}
	var n_lost := 0
	var worst := []
	var over := 0
	var through := 0
	var total := int(Game.query.get("tumble", "300"))
	for i in total:
		var kind := i % 4
		race.skip_to(rng.randf_range(80.0, track.length - 420.0) - p.s)
		p.bike_hp = 100.0
		p.hp = p.hp_max
		var side := 1.0 if rng.randf() < 0.5 else -1.0
		var lim := track.limit_at(p.s, side > 0.0)
		var d := side * minf(lim - 0.42, 12.0) if kind < 2 else rng.randf_range(-7.5, 7.5)
		if p.st == Racer.St.DOWN: p.remount(p.s, d, 50.0)
		p.put(p.s, d)
		p.v = rng.randf_range(32.0, 78.0)
		p.vd = 0.0
		p.st = Racer.St.RIDE
		app.cam.snap()
		for k in 4: race.tick(1.0 / 60.0)
		p.safe = 0.0
		p.hit_t = 0.0
		var at := p.s
		var wall := track.kind_at(p.s, p.d > 0.0)
		match kind:
			0: race.knock(p, null, "WALL", Vector3(-side if wall == 1 else side * 4.0, 5.0, -p.v * 0.15), 1.4)
			1: race.knock(p, null, "SCENERY", Vector3(side * 2.0, 4.5 + p.v * 0.03, -p.v * 0.25), 2.0)
			2: race.knock(p, null, "TRAFFIC", Vector3(rng.randf_range(-3.0, 3.0), 6.0, -p.v * 0.3), 2.0)
			3: race.knock(p, null, "ONCOMING", Vector3(rng.randf_range(-3.5, 3.5), 5.6 + (p.v + 26.0) * 0.05, -p.v * 0.35), 2.0)
		if p.st != Racer.St.DOWN: continue
		var bad := 0
		var frames := 0
		var note := ""
		while p.st == Racer.St.DOWN and frames < 170:
			race.tick(1.0 / 60.0)
			frames += 1
			if frames < 4 or p.st != Racer.St.DOWN: continue
			var c := p.rider.rag_centre()
			var e: Vector3 = app.cam.global_position
			var why := ""
			var on: Vector3 = app.cam.global_transform.affine_inverse() * c
			var half := tan(deg_to_rad(app.cam.fov * 0.5))
			if on.z > -0.3 or absf(on.y) > -on.z * half or absf(on.x) > -on.z * half * 1.6: why = "off screen"
			for k in 14:
				var q := e.lerp(c + Vector3.UP * 0.25, k / 14.0)
				var s := track.nearest_s(q, p.s, 24.0)
				var a := track.heading(s)
				var ct := track.centre(s)
				var qd := (q.x - ct.x) * cos(a) - (q.z - ct.z) * sin(a)
				if absf(qd) < 24.0 and q.y < track.height_at(s, qd) - 0.12: why = "behind ground" if k > 0 else "camera under ground"
				if (track.kind_at(s, qd > 0.0) == 1 or track.tunnel_at(s) > 0.2) and absf(qd) > track.limit_at(s, qd > 0.0) + 0.35: why = "behind a wall" if k > 0 else "camera behind a wall"
				if why != "": break
			if absf(p.d) > track.limit_at(p.s, p.d > 0.0) + 0.6:
				over += 1
				if track.kind_at(p.s, p.d > 0.0) == 1: through += 1
			all += 1
			if why != "":
				bad += 1
				lost[why] = int(lost.get(why, 0)) + 1
				note = why + " cam %.1f up, rider d %.1f up %.1f" % [e.y - track.height_at(p.s, 0.0), p.d, c.y - track.height_at(p.s, 0.0)]
		n_lost += 1 if bad > 15 else 0
		if bad > 15: worst.append([bad, "%s at %d m from d %.1f v %d: %d of %d frames, %s" % [race.why, at, d, int(p.v), bad, frames, note]])
	worst.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0])
	print("TUMBLE %s: %d falls, %d of %d frames cannot see the rider %s, %d falls lost for over a quarter second, %d frames over a rail, %d frames through a wall" % [id, total, lost.values().reduce(func(x: int, y: int) -> int: return x + y, 0) if not lost.is_empty() else 0, all, lost, n_lost, over, through])
	for w in worst.slice(0, 8): print("   ", w[1])
	get_tree().quit()

## Walk through every screen so script errors show up in a plain terminal: ?walk
func walk() -> void:
	var app: Node = get_parent()
	var ui: Ui = app.ui
	var w := func(n: int) -> void:
		for i in n: await get_tree().process_frame
	await w.call(20)
	for scr in [Ui.Scr.TITLE, Ui.Scr.MENU, Ui.Scr.OPTIONS, Ui.Scr.HOW]:
		ui.go(scr)
		await w.call(12)
	app.to_board()
	for i in 4:
		ui.pick = i
		ui.sel = i
		app.preview(Game.TRACKS[i])
		await w.call(70)
		print("board ", app.track.id)
	app.to_garage()
	await w.call(10)
	for i in 5:
		ui._side(1)
		await w.call(8)
	Game.save.cash = 999999
	ui.sel = 0
	ui._go()
	for i in 4:
		ui.sel = i + 1
		ui._go()
	await w.call(5)
	print("garage bought ", Game.save.bikes, " ", Game.save.upg, " ", Game.save.cash)
	app.start_race("kiln", 1)
	app.race.auto = true
	await w.call(600)
	app.pause()
	print("paused ", app.paused, " ", ui.scr)
	await w.call(10)
	app.resume()
	app.race.skip_to(app.track.finish_s - 700.0 - app.race.player.s)
	var n := 0
	while app.mode != 5 and n < 4000:
		await get_tree().process_frame
		n += 1
	print("result after ", n, " ", ui.scr, " ", ui.res.get("bill"), " ", ui.res.get("verdict"))
	await w.call(30)
	print("WALK DONE")
	get_tree().quit()
