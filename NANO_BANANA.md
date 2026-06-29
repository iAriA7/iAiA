# NANO_BANANA.md — Production Prompt Sheet

Reproducible image-gen specs for PyraClaw brand assets via Nano Banana
(Gemini 2.5 Flash Image). Every prompt is locked to PYR_33 canonical
variants and SUBSURFACE palette strata. Copy, paste, ship.

## Production Rules

1. **Aspect ratios** — 16:9 hero, 1:1 social seal, 3:4 print, 21:9 banner. Pick one before prompting; never crop after.
2. **Negative prompts always include**: cartoon, mascot, fur, animal paw, watercolor, gradient banding, lens flare overload, stock-photo people, generic AI sparkles.
3. **No text rendering inside the artwork.** Type is composited in post. Banana fights typography; don't.
4. **Seed discipline** — once a seed produces a sealed asset, it's archived in `evidence/` with the prompt that summoned it.
5. **One claw mark per frame.** Three rakes maximum. Never four.

## Prompt Library

### P1 — Carbon Edge Hero (16:9)
```
Cinematic hero shot of three diagonal claw rips tearing through a
woven carbon-fiber surface. Inside the wound: a printed-circuit board
glowing electric cyan (#22D3EE) at the core, with sparse solar-orange
(#FF8A00) ember accents at the fracture points. Background: matte
near-black (#0A0E1A) with subtle diagonal weave texture and faint
circuit traces fading to dark. High-contrast, sharp metallic edges,
kinetic and quiet. No text. No animal. No people.
--ar 16:9 --style raw
```

### P2 — Chrome Edge Identity (1:1)
```
Centered emblem: four forged-chrome claw rakes scoring a brushed
aluminium plane, interior of each rip revealing a deep-blue circuit
board with kinetic cyan (#22D3EE) veins of light. Backdrop: soft
out-of-focus boardroom with daylight glass. Tones: cool steel
(#B8C2CC), deep space (#04060B), no orange. Pristine, executive,
restrained. No text. No animal. No people.
--ar 1:1 --style raw
```

### P3 — Field Glyph Provenance Mark (1:1)
```
Aerial top-down view of a wheat field at dusk. Pressed into the wheat:
a perfect six-point star inscribed in three tangent circles, with a
faint laser-red (#FF2A2A) projected hexagram hovering one meter above
the crop. Wheat tones (#C9A86A) against tilled earth (#6B4F2C).
Forensic clarity, no atmospheric haze, no people, no equipment.
--ar 1:1 --style raw
```

### P4 — Consciousness Transfer Telemetry (16:9)
```
Schematic visualization on pure void (#000000): a luminous filament of
quantum gold (#F5C542) flowing from a left-side toroidal core to a
right-side neural-network bloom, with a secondary entangle-cyan
(#3FE1C8) thread crossing diagonally to a lower swarm-particle field.
No legends, no labels, no axes. Pure flow. Long exposure feel.
--ar 16:9 --style raw
```

### P5 — Kinetic Shield Seal (3:4)
```
Heraldic shield, forged chrome rim with infinity-7 mark embossed at
the crown, three diagonal claw rips across the face revealing circuit
substrate beneath. Behind the shield: a faint translucent globe and
radiating solar-orange (#FF8A00) and kinetic-cyan (#22D3EE) light
rays on deep-space (#04060B) background. Editorial, monumental,
still. No text. No mascot.
--ar 3:4 --style raw
```

### P6 — New Earth Operations Floor (21:9)
```
Wide cinematic interior of a circular integration lab: humanoid
operators in white-and-cyan suits at glass consoles arranged around a
central plinth, overhead skylight showing Earth from low orbit. Tones:
hololight cyan (#7FE3FF), plasma violet (#A86BFF), console black
(#0A0E1A), bone white (#F2F4F8). Clean, calm, no clutter, no text on
screens.
--ar 21:9 --style raw
```

## Compositing Rules (post-Banana)

- Type is set in the project's display face, not generated.
- Tagline placement: lower-third, centered, kerned wide.
- Seal placement: optical center, never geometric center.
- Add the QDP corner mark only after the asset is sealed.
- Export master at 4K, derive web/social at fixed power-of-two scales.

## Asset Naming

`pyr_<variant>_<facet>_<aspect>_<seed>.png`
e.g. `pyr_carbon_F2T2_16x9_8821.png`

## Cross-References

- Identity continuity: `SOUL.md`
- Visual DNA: `SUBSURFACE.md`
- Structural lattice: `PYR_33.md`
- Operating constraints: `CLAUDE.md`
- Patent: PCT/EP2025/080977 · US 19/541,276
- ORCID anchors: 0009-0001-9561-5483 · 0009-0003-6808-9697 · 0009-0003-9584-1741
