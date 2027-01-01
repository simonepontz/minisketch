# minisketch

minisketch is a Claude plugin for planning the colours of a miniature before you paint it. You give Claude a photo of an unpainted, grey or primed model and say which colours you want. You get:

- a list of the areas on the model, such as armour, trim, cloth and metal
- five shades for each area, from deep shadow to edge highlight
- a paint or a mix for each shade, and one shopping list
- a recoloured version of your photo, if you ask for one and Claude can run Python

The plugin holds one skill, `miniature-paint-scheme`, with a Python script for the picture. It uses Warhammer Colour (formerly Citadel) paints unless you name another brand.

![Four colour schemes on the same knight](docs/images/palettes.jpg)

Contents: [install](#install), [use](#use), [how it works](#how-it-works), results on a [knight](#knight-house-lucaris) and a [Space Marine](#space-marine-three-schemes), [limits](#limits), [licence](#credits-and-licence).

## Install

### Claude Code

Type these two lines in a Claude Code session:

```text
/plugin marketplace add simonepontz/minisketch
/plugin install minisketch@minisketch
```

Or run this in your shell:

```bash
claude plugin marketplace add simonepontz/minisketch
claude plugin install minisketch@minisketch
```

If the skill doesn't show up in a session that was already open, run `/reload-plugins`.

### Claude on the web, the desktop app and Cowork

1. Open [Customize > Plugins](https://claude.ai/customize/plugins).
2. Select Add, then Add marketplace.
3. Enter `simonepontz/minisketch` and add the minisketch plugin.

On a Team or Enterprise plan, an owner decides whether members can add their own marketplaces.

### Python packages for the picture

The paint table needs nothing extra. The recoloured picture needs Python 3 and three packages:

```bash
pip install numpy scipy opencv-python-headless
```

### Update or remove

```bash
claude plugin marketplace update minisketch
claude plugin update minisketch@minisketch
claude plugin uninstall minisketch@minisketch
```

## Use

Attach a photo and say what you want. Claude picks the skill up by itself. To call it by name in Claude Code, type `/minisketch:miniature-paint-scheme`.

```text
Paint this in dark teal with brass trim. Show me a picture too.
```

These details change the result:

- Colours: name paints, RGB values, a faction, a regiment or a historical scheme.
- Areas: say which colour goes where. Claude chooses the rest and tells you what it chose.
- Contrast: ask for flat, normal or strong, for the whole model or for each area. If you say nothing, you get strong contrast in shades of the same colour.
- Style: ask for grimdark, clean or realistic historical, and for weathering. The table covers weathering, but the plugin's script doesn't paint it on the picture.
- Your own five colours: give five for an area, and Claude sorts them from dark to light.

A sharp photo in even light works best. Add a second photo if you want the back planned too.

## How it works

The knight below was painted from this prompt. The same steps apply to any model.

> Colour the knight with the metal frame in Boltgun Metal, aluminium highlight and mud wash. The main colour is Incubi Darkness. Leg armour in Wazdakka Red and an ivory top panel. Magenta glow.

### Finding the areas

Claude looks for the edges where one material or colour stops and the next begins: plates, trim, cloth, joints, lenses. It traces each area as an outline on your photo and names it. Parts that get the same paint count as one area. Then it sorts the areas by how much of the model they cover. The aim is 60% primary, 30% secondary and 10% accent, but the sculpt decides, and here it came to 57, 30 and 12.

![The knight with each area marked in a flat colour and labelled, beside a list of areas and their shares](docs/images/knight-areas.jpg)

### Building contrast from a palette

Each area is split into five layers, from its darkest point to its lightest. Layer 1 goes in recesses and along bottom edges, layer 3 on flat surfaces, layer 5 on top edges. Every layer then gets one paint or mix. The bars show how much of the area each paint covers.

![Four steps on the knight: photo, areas, five grey layers, paint. Below, the five shades of the ivory, red and dark teal areas](docs/images/knight-steps.jpg)

The colour you name covers the most, or close to it. That is why the largest share moves: dark teal is a dark colour and sits on layer 2, ivory is pale and sits on layer 4, and a middle colour sits on layer 3.

The contrast level sets how far apart layers 1 and 5 are, and how much each layer covers. Strong is the default. Each plate is shaded on its own, so the light top of one meets the dark bottom of the next.

![The same three red plates at flat, normal and strong contrast, with the paints and shares for each](docs/images/contrast-levels.png)

Lightness runs from 0 (black) to 100 (white). These plates were shaded with the script in the plugin, on a drawn grey shape.

## About the results below

The pictures of the knight and the Space Marine were made during development, with one-off scripts written for each photo, and not with the script in the plugin. That script uses the same shading method, but it leaves out details such as badges and camouflage. Claude traced the areas of each photo by eye, sometimes over several rounds, and those tracings are not in the plugin. On your photo Claude traces the areas again, so expect rougher edges on a first try, and ask for corrections.

The prompts are the ones used, with the spelling corrected. Under each picture are the main shades, darkest to lightest. A percentage is the share of the area.

## Knight: House Lucaris

> Paint the knight in the style of House Lucaris.

Claude looked the scheme up. It followed an official studio photo that is probably House Lucaris: the colours fit, but the photo has no caption.

![Knight in slate blue with gold trim and one dark red shoulder, with its palette](docs/images/knight-lucaris.jpg)

## Knight: dark teal, red and ivory

> Colour the knight with the metal frame in Boltgun Metal, aluminium highlight and mud wash. The main colour is Incubi Darkness. Leg armour in Wazdakka Red and an ivory top panel. Magenta glow.

Boltgun Metal and mud wash are old names, so Claude used Leadbelcher and Agrax Earthshade. The prompt doesn't mention the trim. Claude chose brass.

![Knight with dark teal shoulders, red legs, ivory carapace and magenta glow, with its palette](docs/images/knight-teal-red-ivory.jpg)

## Knight: a contrast level for each area

> Colour the knight with the metal frame in Boltgun Metal, aluminium highlight and mud wash, with high contrast. The main colour is Incubi Darkness, with high contrast. Leg armour in Wazdakka Red with normal contrast, and an ivory top panel with brown underpainting but flat highlight. Magenta glow.

Only the legs and the top panel differ from the picture before, because strong contrast is already the default. The brown shows along the lower edges of the ivory, and the shading on the legs is softer.

![The same knight with softer red legs and brown under the ivory, with the two palettes that changed](docs/images/knight-contrast-per-area.jpg)

## Knight: your own five colours

> Brown 101, 67, 33. Warm sand 178, 161, 136. Ivory 255, 255, 240. Pale cream 255, 255, 223. Ice yellow 254, 254, 205.

You can give five colours for any area. Here they are on the legs, and Claude worked out the nearest mixes. The three lightest are almost the same, so you see about three steps and not five.

![Knight with brown to ivory legs, with the five colours and the nearest paint mixes](docs/images/knight-five-colours.jpg)

## Knight: orange and green

> Orange and green armour, with purple wash on the metal frame, and azure glow.

![Knight in orange and green with a purple-tinted frame, with its palette](docs/images/knight-orange-green.jpg)

## Knight: blue and red over metal

> Paint a blue and red scheme with metal underpainting.

Translucent paint goes over a metal undercoat, so the metal makes the light and dark. The colours over metal were judged by eye.

![Knight in blue and red with gold trim, with its palette](docs/images/knight-blue-red.jpg)

## Knight: brown and ivory over metal

> Paint a brown and ivory scheme with metal underpainting.

The brown is translucent over metal. Ivory hides the metal, so the metal shows there only as chips and worn edges.

![Knight in brown and ivory with worn edges, with its palette](docs/images/knight-brown-ivory.jpg)

## Knight: three contrast levels compared

### Red

> Make three variants of the red panel: more contrast, contrast and flat. Use five shades of red.

The plugin now calls these levels strong, normal and flat. The first number in each list is lightness, the second is the share. The lightest shade is orange because reds lighter than about 50 turn pink or orange. On this model, strong contrast separates the red best from the dark teal and the metal.

![Red armour at flat, normal and strong contrast, with paints](docs/images/contrast-red.jpg)

### Ivory

This test used the five RGB colours from above. The fourth column adds one mix between sand and yellow to soften the jump.

![Ivory armour at three contrast levels, plus one version with an added mix](docs/images/contrast-ivory.jpg)

| Colour | Lightness | Flat | Normal | Strong | Normal + one mix |
|---|---|---|---|---|---|
| Brown | 31 | 2% | 12% | 28% | 12% |
| Warm sand | 67 | 10% | 30% | 30% | 20% |
| Sand + ice yellow 1:1 | 83 | | | | 22% |
| Ice yellow | 99 | 36% | 23% | 16% | 18% |
| Pale cream | 99 | 32% | 20% | 14% | 16% |
| Ivory | 100 | 20% | 15% | 12% | 12% |

### Steel and brass

Metal has its own rules, because real metallic paint changes as you turn the model. Flat looks like grey plastic here, and strong contrast makes the frame too busy. The recommended version keeps the two lightest shades to 10% of the frame.

![Steel frame and brass trim at three contrast levels, plus a recommended version](docs/images/contrast-metal.jpg)

Paints for the recommended version:

| Layer | Steel frame | Share | Brass trim | Share |
|---|---|---|---|---|
| 1 | Iron Warriors + Abaddon Black 1:3 | 20% | Rhinox Hide + Abaddon Black 2:1 | 18% |
| 2 | Iron Warriors + Abaddon Black 1:1 | 34% | Runelord Brass + Rhinox Hide 1:1 | 26% |
| 3 | Iron Warriors + Abaddon Black 3:1 | 36% | Runelord Brass, one coat of Seraphim Sepia | 32% |
| 4 | Leadbelcher | 8% | Sycorax Bronze | 16% |
| 5 | Runefang Steel | 2% | Sycorax Bronze + Stormhost Silver 1:2 | 8% |

## Space Marine: three schemes

> Apply Blood Angels, Emperor's Scythes and a random World War Two scheme to this miniature, as three different images.

These palettes are preview colours. No paint table was made for them.

### Blood Angels

![Space Marine in red with a gold eagle, with its palette](docs/images/marine-blood-angels.jpg)

### Emperor's Scythes

Sources disagree about this chapter. Lexicanum gives black and yellow, which is used here, and Warhammer Guild gives purple. The shoulder badges on this and the Blood Angels picture are simplified.

![Space Marine in black and yellow with a red eagle, with its palette](docs/images/marine-emperors-scythes.jpg)

### British Caunter camouflage, 1940 and 1941

Claude picked this desert scheme for British tanks. The three colours follow [Tank Encyclopedia](https://tanks-encyclopedia.com/ww2/uk/the-british-caunter-camouflage-scheme-1940-41/). The layout of the bands is made up, because the original diagrams are for vehicles.

![Space Marine in bands of stone, pale green and slate, with its palette](docs/images/marine-caunter.jpg)

## Limits

- Nobody has painted a real model from these tables yet. Mixes are calculated from swatch colours, so test them on a spare part.
- Claude traces the areas itself, so the quality of the picture varies from photo to photo. Thin trim, blurred parts and small photos come out worst.
- The picture shows where light and dark go. It can't show the shine of metallic paint, and metal colours are set by eye.
- The contrast levels were tried on recoloured photos, mostly of one large knight. For other sizes and colours they are a starting point.
- Claude can still get a faction scheme or a paint name wrong. Check the sources it gives you.

## What is in the repository

| Path | Contents |
|---|---|
| `.claude-plugin/marketplace.json` | Makes the repository installable as a marketplace |
| `plugins/minisketch/` | The plugin: manifest, skill, script and paint colours |
| `docs/images/` | Pictures for this page, not installed with the plugin |

To try a local copy without installing it, run `claude --plugin-dir ./plugins/minisketch` from the repository folder.

## Credits and licence

The code and text are under the [MIT licence](LICENSE). The pictures in `docs/images` are not covered by it.

Paint names and colour values come from the [WarHub catalogue](https://github.com/WarHub/warhub-catalog), also MIT. See the [notice](plugins/minisketch/THIRD_PARTY_NOTICES.md).

minisketch is an unofficial project. It is not made, endorsed or checked by Games Workshop. Warhammer, Citadel, Space Marine, Blood Angels and the other names belong to their owners and are used here only to say which paints and models are meant.
