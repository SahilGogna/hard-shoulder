extends Node
## What the whole game knows: riders, bikes, places, money, settings, the save file.

const BIKES := {
	"stray": {name = "STRAY 400", maker = "HAND-ME-DOWN", top = 60.0, acc = 9.6, grip = 1.00, mass = 0.95, armour = 1.00, price = 0, wheel = 0.33, tone = 0,
		cols = ["#1F6F6A", "#1A1C1E", "#E9DFC8"], text = "Three owners, two of them living. It starts most mornings and it has never once told on you."},
	"vandal": {name = "VANDAL 750", maker = "KROLL MOTORWERKS", top = 67.0, acc = 11.0, grip = 1.06, mass = 1.00, armour = 1.05, price = 6500, wheel = 0.32, tone = 1,
		cols = ["#C4231A", "#16181B", "#EDE7DA"], text = "Short, loud and wide at the elbows. Built for streets, sold to people who don't stay on them."},
	"ironmonger": {name = "IRONMONGER", maker = "BLACK LUNG CYCLES", top = 65.0, acc = 10.2, grip = 0.92, mass = 1.45, armour = 1.55, price = 11000, wheel = 0.35, tone = 2,
		cols = ["#5B0F12", "#121315", "#D9B36A"], text = "Three hundred kilos of opinion. Bends slowly. Other people bend around it."},
	"kestrel": {name = "KESTREL RR", maker = "ASHIKAGA", top = 77.0, acc = 12.6, grip = 1.20, mass = 0.86, armour = 0.85, price = 24000, wheel = 0.31, tone = 3,
		cols = ["#1D3FA8", "#0F1114", "#F0EEE8"], text = "A race bike with number plates. Goes round corners as if it had been told what was behind them."},
	"wraith": {name = "WRAITH X", maker = "NO PLATE", top = 86.0, acc = 14.2, grip = 1.14, mass = 0.98, armour = 1.05, price = 46000, wheel = 0.32, tone = 4,
		cols = ["#19C8C0", "#101215", "#DDE6E8"], text = "Nobody admits to building it. Pulls hard enough to move your watch strap."},
	"warden": {name = "WARDEN", maker = "HIGHWAY PATROL", top = 78.0, acc = 12.0, grip = 1.05, mass = 1.25, armour = 1.40, price = -1, wheel = 0.33, tone = 2,
		cols = ["#ECEAE2", "#14161A", "#D9B36A"], text = "Property of the county."},
}

## Suits: a = main, b = second, c = lettering.  Helmets: a = shell, b = stripe, c = trim.
const CAST := {
	"nobody": {name = "NOBODY", body = "race", head = "full", suit = ["#1B1D21", "#B3241A", "#EDE7DA"], helm = ["#EDE7DA", "#B3241A", "#16181B"], bike = "stray"},
	"missrule": {name = "MISS RULE", body = "race_f", head = "spike", suit = ["#7A1F5C", "#121215", "#F2C9DE"], helm = ["#16161A", "#E0338C", "#F2C9DE"], bike = "vandal", cols = ["#8C2168", "#141416", "#F2C9DE"], skill = 0.95, aggro = 0.75, weapon = "chain", line = "Rules are for people who brake."},
	"dozer": {name = "DOZER", body = "brute", head = "open", suit = ["#C98A1E", "#1A1A1C", "#16130C"], helm = ["#D9981F", "#1A1A1C", "#E9E2D0"], bike = "ironmonger", cols = ["#C98A1E", "#17181A", "#E9E2D0"], skill = 0.86, aggro = 0.95, weapon = "wrench", line = "I don't overtake. I go through."},
	"preacher": {name = "PREACHER", body = "biker", head = "bowl", suit = ["#17171A", "#3A2A20", "#D8CFB8"], helm = ["#121215", "#D8CFB8", "#8E8468"], bike = "ironmonger", cols = ["#17171A", "#0E0F11", "#CFC6AE"], skill = 0.90, aggro = 0.70, weapon = "bat", line = "Kneel, or be knelt."},
	"volt": {name = "VOLT", body = "race", head = "moto", suit = ["#C8E01A", "#15171A", "#15171A"], helm = ["#C8E01A", "#15171A", "#F2F2EC"], bike = "kestrel", cols = ["#C8E01A", "#15171A", "#F2F2EC"], skill = 1.02, aggro = 0.40, weapon = "", line = "You'll only ever see my tail light."},
	"magpie": {name = "MAGPIE", body = "race_f", head = "pony", suit = ["#EDEDE8", "#15161A", "#15161A"], helm = ["#15161A", "#EDEDE8", "#3F8FC4"], bike = "stray", cols = ["#EDEDE8", "#15161A", "#3F8FC4"], skill = 0.92, aggro = 0.65, weapon = "", line = "Nice bat. Nice bat I've got."},
	"taxman": {name = "TAX MAN", body = "race", head = "full", suit = ["#3B424C", "#1B1E23", "#D8C58A"], helm = ["#23282F", "#D8C58A", "#8E949C"], bike = "vandal", cols = ["#3B424C", "#15171A", "#D8C58A"], skill = 0.94, aggro = 0.60, weapon = "baton", line = "I take thirty per cent. Of your teeth."},
	"salty": {name = "SALTY PETE", body = "biker", head = "open", suit = ["#2C5C74", "#24201C", "#E6DFCB"], helm = ["#E6DFCB", "#2C5C74", "#B3241A"], bike = "stray", cols = ["#2C5C74", "#1A1C1E", "#E6DFCB"], skill = 0.84, aggro = 0.80, weapon = "wrench", line = "Thirty years at sea. Never learned to indicate."},
	"hex": {name = "HEX", body = "race", head = "spike", suit = ["#38215E", "#101014", "#8CF29A"], helm = ["#1B1326", "#8CF29A", "#5B3A94"], bike = "wraith", cols = ["#4B2C82", "#0F1013", "#8CF29A"], skill = 1.05, aggro = 0.85, weapon = "chain", line = "I've already seen how this ends for you."},
	"torque": {name = "GRANDMA TORQUE", body = "race_f", head = "bowl", suit = ["#B9525F", "#2A2024", "#F4EBDD"], helm = ["#F4EBDD", "#B9525F", "#6A8F6B"], bike = "ironmonger", cols = ["#B9525F", "#1D1A1C", "#F4EBDD"], skill = 0.98, aggro = 0.90, weapon = "sign", line = "Mind the road, dear. I'll mind you."},
	"warden": {name = "PATROL", body = "cop", head = "cop", suit = ["#C2B28A", "#3A3226", "#1C1A16"], helm = ["#ECEAE2", "#14161A", "#D9B36A"], bike = "warden", skill = 1.0, aggro = 1.0, weapon = "baton", line = "Pull over."},
}
const RIVALS := ["missrule", "dozer", "preacher", "volt", "magpie", "taxman", "salty", "hex", "torque"]

const TRACKS := ["saltback", "kiln", "mercy", "widow"]
const TRACK_INFO := {
	"saltback": {title = "SALTBACK HIGHWAY", sub = "Coast road. Golden hour. Long drop.", miles = "5.5 MI", traffic = 1.0, cops = 1, cars = ["sedan", "hatch", "pickup", "van", "camper", "muscle", "boxtruck"]},
	"kiln": {title = "KILN CANYON", sub = "Forty-four in the shade. There is no shade.", miles = "5.3 MI", traffic = 0.85, cops = 1, cars = ["pickup", "semi", "sedan", "camper", "muscle", "boxtruck"]},
	"mercy": {title = "PORT MERCY", sub = "Rain, neon and a night bus that never stops.", miles = "5.0 MI", traffic = 1.25, cops = 2, cars = ["sedan", "hatch", "bus", "van", "boxtruck", "muscle", "sedan"]},
	"widow": {title = "WIDOW'S PASS", sub = "Snow line. The barrier is mostly decorative.", miles = "5.2 MI", traffic = 0.9, cops = 1, cars = ["pickup", "semi", "van", "sedan", "bus", "boxtruck"]},
}
const TIERS := ["BACK ROADS", "OPEN WARRANT", "MOST WANTED"]
const PRIZE := [[1500, 1000, 700, 350, 200], [4200, 2800, 1900, 900, 500], [11000, 7000, 4800, 2200, 1200]]
const UPG := {"engine": {name = "ENGINE", text = "More top speed, harder pull", cost = [900, 2400, 5200]}, "tyres": {name = "TYRES", text = "Grip in bends and rain", cost = [600, 1700, 3900]},
	"plate": {name = "PLATE", text = "You and the bike take more", cost = [700, 1900, 4300]}, "knuckles": {name = "KNUCKLES", text = "Hit harder, reach further", cost = [800, 2100, 4600]}}

const SAVE := "user://hardshoulder.json"
var save := {}
var opt := {"quality": -1, "music": 0.7, "sfx": 0.9, "assist": true, "shake": true, "cam": 0, "units": "mph"}
var query := {}
var debug := false

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var qs := ""
	if OS.has_feature("web"):
		var here: JavaScriptObject = JavaScriptBridge.get_interface("location")      # never eval: some sites forbid it
		if here:
			qs = str(here.search)
	else:
		for a in OS.get_cmdline_user_args():
			if a.begins_with("?"):
				qs = a
	for kv in qs.trim_prefix("?").split("&", false):
		query[kv.get_slice("=", 0)] = kv.get_slice("=", 1) if "=" in kv else "1"
	debug = query.has("dbg")
	corner = float(query.get("corner", "0"))
	if OS.has_feature("web") and page() and page().corner != null:
		corner = float(page().corner)
	_binds()
	load_save()

func _input(e: InputEvent) -> void:      # in the browser the page itself listens for F
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_F and not OS.has_feature("web"):
		full_screen()

var _page: JavaScriptObject
func page() -> JavaScriptObject:
	if _page == null:
		_page = JavaScriptBridge.get_interface("HS")
	return _page

## A site that shows the game may keep the bottom right corner for a button of its own.  HS.corner in the page
## says how many pixels in from the right it reaches, and whatever is drawn down there ends before it.
var corner := 0.0
func right(W: float) -> float:
	if corner <= 0.0:
		return W - 58.0
	return W - maxf(58.0, corner * DisplayServer.screen_get_scale() * W / maxf(get_window().size.x, 1.0))

func is_full() -> bool:
	if OS.has_feature("web"):
		return page() != null and bool(page().isFull())
	return DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN

func full_screen() -> void:
	if OS.has_feature("web"):
		if page():
			page().full()
	else:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if is_full() else DisplayServer.WINDOW_MODE_FULLSCREEN)

func fresh() -> Dictionary:
	return {"cash": 0, "tier": 0, "done": {}, "bikes": ["stray"], "bike": "stray", "upg": {}, "races": 0, "kos": 0, "wins": 0, "busts": 0, "best": {}, "seen": false}

func load_save() -> void:
	save = fresh()
	if query.has("fresh") or not FileAccess.file_exists(SAVE):
		return
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(SAVE))
	if j is Dictionary:
		for k in j.get("save", {}):
			if save.has(k):
				save[k] = j.save[k]
		for k in j.get("opt", {}):
			if opt.has(k):
				opt[k] = j.opt[k]
	save.cash = int(save.cash)
	save.tier = clampi(int(save.tier), 0, 2)
	if not BIKES.has(save.bike):
		save.bike = "stray"

func write_save() -> void:
	if query.has("fresh"):
		return
	var f := FileAccess.open(SAVE, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify({"save": save, "opt": opt}))

func upg(kind: String, bike := "") -> int:
	var u: Dictionary = save.upg.get(bike if bike != "" else save.bike, {})
	return int(u.get(kind, 0))

## A bike's numbers with this rider's upgrades on it.
func spec_for(bike: String, mine := false) -> Dictionary:
	var b: Dictionary = BIKES[bike].duplicate()
	b.id = bike
	if mine:
		b.top *= 1.0 + 0.045 * upg("engine", bike)
		b.acc *= 1.0 + 0.07 * upg("engine", bike)
		b.grip *= 1.0 + 0.06 * upg("tyres", bike)
		b.armour *= 1.0 + 0.16 * upg("plate", bike)
		b.punch = 1.0 + 0.16 * upg("knuckles", bike)
	else:
		b.punch = 1.0
	return b

func done_key(tier: int, tr: String) -> String:
	return "%d_%s" % [tier, tr]

func tier_done(tier: int) -> int:
	var c := 0
	for t in TRACKS:
		if save.done.has(done_key(tier, t)):
			c += 1
	return c

static func money(v: int) -> String:
	var s := str(absi(v))
	var o := ""
	while s.length() > 3:
		o = "," + s.right(3) + o
		s = s.left(s.length() - 3)
	return ("-$" if v < 0 else "$") + s + o

# ------------------------------------------------------------------ controls
func _binds() -> void:
	var m := {
		"left": [KEY_LEFT, KEY_A, "b13", "a0-"], "right": [KEY_RIGHT, KEY_D, "b14", "a0+"], "gas": [KEY_UP, KEY_W, "a5+"], "brake": [KEY_DOWN, KEY_S, "a4+"],
		"punch": [KEY_J, KEY_Z, "b2"], "kick": [KEY_K, KEY_X, "b0"], "boost": [KEY_SPACE, KEY_SHIFT, "b1", "b10"], "cam": [KEY_C, "b3"], "pause": [KEY_ESCAPE, KEY_P, "b6"],
		"back": [KEY_L, KEY_B, "b9"],
		"ui_go": [KEY_ENTER, KEY_SPACE, KEY_KP_ENTER, "b0"], "ui_no": [KEY_ESCAPE, KEY_BACKSPACE, "b1"], "m_up": [KEY_UP, KEY_W, "b11", "a1-"], "m_down": [KEY_DOWN, KEY_S, "b12", "a1+"], "m_left": [KEY_LEFT, KEY_A, "b13", "a0-"], "m_right": [KEY_RIGHT, KEY_D, "b14", "a0+"]}
	for a in m:
		InputMap.add_action(a, 0.25 if a in ["left", "right", "gas", "brake"] else 0.5)
		for k in m[a]:
			var e: InputEvent
			if k is int:
				e = InputEventKey.new()
				e.physical_keycode = k
			elif k.begins_with("b"):
				e = InputEventJoypadButton.new()
				e.button_index = int(k.substr(1))
				e.device = -1
			else:
				e = InputEventJoypadMotion.new()
				e.axis = int(k.substr(1, k.length() - 2))
				e.axis_value = -1.0 if k.ends_with("-") else 1.0
				e.device = -1
			InputMap.action_add_event(a, e)
