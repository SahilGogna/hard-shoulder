# Hard Shoulder

Ten riders, four roads, no rules, oncoming traffic. A 3D motorbike combat racer that runs in the browser, modelled in Blender and built in Godot 4.4.

It is an original game in the tradition of the illegal road racers of the nineties. The riders, bikes, roads, signs, music and words are its own; nothing is taken from any other game.

## Play

**What you need**

- A desktop or laptop computer with a keyboard, and a current browser with WebGL 2. It has been played in Chrome and tested in Safari's engine, both on an Apple M1 Max. Firefox, Windows and slower computers have not been tried; **Options > Picture** has a lighter setting. There are no touch controls.
- [Python 3](https://www.python.org/downloads/) or [Node.js](https://nodejs.org/), only to pass the game's files to the browser.

You do not need Blender or Godot to play. The finished game is in the `web` folder.

**Get the files.** On GitHub, choose **Code > Download ZIP** and unpack it, or run:

```bash
git clone https://github.com/SahilGogna/hard-shoulder.git
```

**On a Mac**, double-click **`Play Hard Shoulder.command`**. It serves the `web` folder to your own computer only and opens the game in your browser. Close its window when you have finished. If macOS blocks the file because it was downloaded, go to **System Settings > Privacy & Security** and choose **Open Anyway**.

**On Windows or Linux**, open a terminal in the project folder and run:

```bash
cd web
python3 ../tools/serve.py
```

Then open <http://localhost:8420/> in your browser. Press Ctrl+C in the terminal when you have finished. On Windows, type `python` instead of `python3`. If you have Node and no Python, the second line is `node ../tools/serve.mjs`.

Opening `web/index.html` on its own does not work: a browser will not let a page opened as a file load the rest of the game.

**To put it online**, upload the contents of `web/` to any static host. It needs no special server headers. The whole game is about 64 MB. If the site shows the game in a frame with a button of its own in the bottom right corner, add `HS.corner = 76;` before `HS.ready` in its copy of `index.html` (the number is how many pixels in from the right the button reaches), and the speedometer and key hints stay clear of it.

### Controls

| | Keyboard | Gamepad |
|---|---|---|
| Gas, brake | Up, Down or W, S | RT, LT |
| Steer | Left, Right or A, D | Left stick |
| Punch, or swing what you are holding | J or Z | X |
| Kick | K or X | A |
| Spend nerve to go much faster | Space or Shift | B or RB |
| Look behind | L or B | LB |
| Camera | C | Y |
| Pause | Esc or P | Start |
| Full screen | F | |

- Near misses, slipstreams and the red shoulder fill your nerve.
- Punch someone while they swing and you take the weapon.
- A kick at the right moment puts a rival under a truck. You still get paid.
- If the patrol reaches you while you are down, the night is over.
- Finish in the top five on all four roads to open the next card. There are three.

Your progress is saved in the browser. **Options > Start a new life** wipes it.

## What is in it

- **Roads:** Saltback Highway (coast, evening), Kiln Canyon (desert), Port Mercy (city, night, rain), Widow's Pass (snow). Five to five and a half miles each.
- **Bikes:** five to own, each with four upgrades, plus the patrol bike.
- **People:** nine named rivals who remember who hit them, and the highway patrol.
- **Weapons:** bat, wrench, chain, baton, road sign.
- **Music and sound:** five songs and every engine, impact and shout, all synthesised by the scripts in `sound/`.

Everything you see is geometry. There are no image files in the project, no textures, sprites or billboards, and no image generation was used. Colour, roughness, metal, wear and baked shade are stored on the vertices. Asphalt grain, water, clouds, rain, snow and the rooms behind the windows are computed in the shaders. The only pictures the shaders read are ones the game has just drawn itself: the shadow map, and the frame that wet roads reflect. The menus and the loading page are drawn shapes and type.

## Rebuild

This is only for changing the game. You need Blender 4.5, Godot 4.4.1, Node 22 or later, Python 3, ffmpeg (for the sound) and Google Chrome (for one step, below). The build scripts have only been run on a Mac.

If Blender and Godot are not in `/Applications`, set `BLENDER` and `GODOT` to their programs. (`tools/env.sh` also tries the temporary folders they were in on the Mac that made this version.) Godot's export templates are not needed: the one it uses is `godot/web_template.zip`. Your own Blender and Godot settings are not touched.

```bash
tools/build.sh
```

That exports the game and packs it into `web/`. Other forms: `tools/build.sh models`, `roads`, `sound`, `shaders`, `game`, or `all` for everything from nothing, which takes about four minutes on an M1 Max.

The `shaders` step plays the game in Chrome without a window and lists every shader it uses, in `shell/shaders.bin`. The page has them all compiled at once while the game downloads, which cuts a first start from about 15 seconds to 7. It runs by itself when a shader has changed. Without Chrome the old list is kept, and only that first start is slower.

| Folder | What it holds |
|---|---|
| `web/` | The finished game. This is all a host needs. |
| `godot/` | The Godot project: scripts, shaders, exported models |
| `blender/` | Scripts that model the bikes, riders, traffic, scenery and roads. The `.blend` files are in `blender/out`. |
| `sound/` | Scripts that play and mix every sound |
| `shell/` | The page around the game: loading screen, sound mixer, unpacker |
| `tools/` | Build, packing, local server and the automatic test player |

`tools/squeeze.mjs` packs Godot's export from 178 MB down to about 43 MB before sound, and checks that every table it packed unpacks to the same bytes.

Sound runs in the page, not in Godot, so the game is silent if you run the project from the Godot editor.

## Licences

The typeface is Cooper Hewitt, under the SIL Open Font License. Godot Engine is under the MIT licence. The full notices are in `web/licences.txt` and `web/font/OFL.txt`; keep both with the game if you put it online.
