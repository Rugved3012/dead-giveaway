# Room plates

All 13 PNGs use the 1664 × 936 canvas of `art/concept/table.png`. The built-in image generator returned 1672 × 941. The exports use the largest exact 16:9 size within that output. The empty plate supplies the fixed background for every frame. The seated composites include the hands and their contact shadows. Each expression uses only the registered eyelids or mouth from the corresponding edit.

## Alignment

Run `python art/plates/check.py` from the project root with Pillow and NumPy. The checker measures integer translations, reports horizontal and vertical offsets, and fails for a displacement over 3 px. A dash marks the reference head. The room columns below give the largest shift across all three frames for each person.

| Person | Case and lid | Lamp | Exposed rail | Blink head | Talk head | Approx. clear span between hands |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Vera | 0 px | 0 px | 0 px | 0 px | 0 px | x 727–891 |
| Duke | 0 px | 0 px | 0 px | 0 px | 0 px | x 716–881 |
| Mina | 0 px | 0 px | 0 px | 0 px | 0 px | x 730–894 |
| Otto | 0 px | 0 px | 0 px | 0 px | 0 px | x 720–886 |

Against the original concept, the empty plate measured 1 px up at the lamp and 1 px left at the lower left case corner. The lid, whole case and exposed side rails measured 0 px. I also checked 50% overlays of all 12 frames against the empty room and inspected each set of faces side by side.

The hand spans estimate the open space between visible fingers on the felt at y 451–519, excluding shadows. Coordinates start at zero at the top left. The common span is x 730–881. The two rear cards in the concept overlap slightly.

## Built-in image generation prompts

### Empty room

Input 1 was `art/concept/table.png`.

> Precise object removal edit of image 1. Deliver the identical photorealistic camera frame as a bare background plate, widescreen 16:9 highest resolution 3840 x 2160. Freeze composition, scale and positions exactly. Erase the woman entirely including hands, revealing the same dim empty brown wall and continuous worn leather rail. Remove every playing card and all poker chips including all their shadows. Fill with uninterrupted clean dark bottle green baize with fine realistic texture. On the original suitcase remove all four horizontal metal recording pen arms and their shadows leaving only their four small round pivots on the metal. Remove all blue ink traces so the original ivory paper is entirely blank except for its faint fine square printed grid. Preserve paper shape, folds, shadow, roller, all knobs, gauge, case corners. Keep all other pixels as close as possible to original, including the narrow brass lamp cut off at top edge, background furniture, walnut and oxblood rail and original warm light, dark exposure and patina. No new items, no lettering, no logos, no person, no cards, no chips, no waveform or ink. No reframing or zoom.

### Seated portraits

Inputs in order were `empty.png`, the named concept portrait and the table concept. Each edit used the following prompt with one portrait description substituted.

> Photorealistic precise compositing edit. Image 1 is the wide target frame. Add ONLY the fictional person in portrait 2 seated in the vacant place across the table in image 1. Copy this exact portrait identity, age, hair, expression, clothes, lighting and details for {portrait}. Image 3 is only for precise person position and size. Match the seated figure scale exactly. Crown just below brass lamp with slight gap, eyes at 15 percent down from top, chin at 23 percent, elbows at 34 and 64 percent across. Look directly at viewer, neutral closed mouth, no smile. Both forearms resting on worn leather rail. Two natural relaxed hands palms down, fingers flat extending onto green cloth at 50 percent frame height, hands apart leaving an empty gap about two playing cards wide (10 percent of image width) between inner fingertips. Realistic contact shadows. Leave tabletop completely bare and paper blank. Absolutely NO cards, chips, recording arms or ink. Preserve exactly image 1 lamp, background, rail, table, suitcase and faint square paper grid, warm lighting, framing, exposure and camera position. Full wide 16:9 at maximum resolution. No text, logos or new props.

- Vera, swept dark hair with natural silver streak, gold chain, dark satin blouse
- Duke, large weathered middle aged man with slicked back hair, stubble, faded denim over cream tee, metal watch
- Mina, short copper curls, freckles, mustard knitted cardigan over cream shirt
- Otto, thin elderly man with round wire spectacles, silver hair and grey moustache, brown tweed waistcoat and rolled up ivory sleeves

### Expressions

Each edit used its own seated plate. Otto's two prompts also included “Keep the wire glasses and moustache unchanged.”

> Identity-preserving micro-edit of this exact wide 16:9 photographic game frame. Change only the seated person's eyelids. Both eyes are now completely gently closed in a natural blink. Show closed upper eyelids and fine lash lines, no visible irises. Keep lips closed and eyebrows exactly the same. Absolute head lock, identical position and orientation down to the pixel, same nose and chin. Everything else unchanged including skin, lighting, facial identity, hair, hands, clothing, suitcase, paper, table, empty background. No text, no cards, no chips. Output the entire original composition in full widescreen landscape at maximum resolution. Do not zoom, reframe, crop or tilt.

> Identity-preserving micro-edit of this exact wide 16:9 photographic game frame. Change only the seated person's lips. Part the lips to speak in the middle of a word, a small but distinct dark opening about one-third the height of the lips with a glimpse of upper teeth. Calm flat poker face, no smile. Eyes stay open exactly the same. Absolute head lock, identical position and orientation down to the pixel, same nose and chin. Everything else unchanged including skin, lighting, facial identity, hair, hands, clothing, suitcase, paper, table, empty background. No text, no cards, no chips. Output the entire original composition in full widescreen landscape at maximum resolution. Do not zoom, reframe, crop or tilt.

## Remaining limitations

- The empty plate redraws some leather grain and fine paper texture from the concept.
- The talk frames hold the jaw still. At high magnification, the lips and eyelids look a little softer than the surrounding face.
