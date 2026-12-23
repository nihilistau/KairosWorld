# Kairos-World - generate-assets prompts (shannon world)

Exact prompts used to generate the 71 media assets for `worlds/shannon`: 24 location backdrops, 3 items, 12 character portraits, 18 character scenes and 14 videos.

Prompts are reproduced verbatim, reconstructed from the generation code (template strings with the style suffix expanded). Each entry shows the prompt that produced the final installed file.

## 1. Style Anchor & Character Appearance Notes

**Shared style suffix** appended to every image prompt (`STYLE`):

```text
semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain
```

**Style cues from Shannon's existing portraits** (`worlds/shannon/characters/shannon/portraits/<mood>/<outfit>.png`, 832x1248): semi-realistic painterly digital illustration; rainy night city street backdrop with blurred monochrome neon signs and bokeh; desaturated silver-grey/charcoal palette; warm skin tones; faint cool violet rim light; shallow depth of field; fine silver chains. 

**Reference images:**
- `refs/shannon-portrait.png` (Shannon portrait): used for master-bedroom, John base, Lucia base.
- `locations/master-bedroom.jpg`: used as the style reference for the other 23 location backdrops and all 3 items.
- `characters/<id>/base.jpg`: identity reference for each character's outfits and scenes.
- `locations/<loc>.jpg`: setting reference for each character scene.

**Invented appearances**:
- Lucia: mid-twenties, olive skin, long warm chestnut-brown wavy hair, hazel-green eyes, light freckles, small gold hoop earrings, thin gold necklace.
- John: mid-twenties, tall lean athletic build, short tousled dark-blond hair, light stubble, blue-grey eyes.
- The player's character has no appearance description and was not generated.

## 3. Location Backdrops (24)

### locations/master-bedroom.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: refs/shannon-portrait.png (Shannon portrait)
- Prompt:
```text
Interior of a modern Sydney home master bedroom at night, no people. Large low bed with rumpled charcoal linen sheets and pillows, warm bedside lamp glow, tall window streaked with rain showing blurred grey city and street lights beyond, thin silver chain necklace on the bedside table, books on chaos theory stacked. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Background-plate composition, empty room, no text.
```

### locations/backyard.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the backyard lawn at dusk after rain: wet grass, frangipani tree, side path to the laundry door, pool fence glow. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/bbq-area.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the barbecue area by the pool: stainless steel barbecue, outdoor dining table, esky, string lights, dusk. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/campus-cafe.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: a busy campus cafe counter: espresso machine, chalkboard menu without readable text, pastries, rain-streaked glass front, students at tables. same painterly palette and rainy mood as the reference. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/ensuite.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the ensuite bathroom off the master bedroom: dark stone tiles, walk-in rain shower with glass screen fogged with steam, matte black fixtures, warm vanity light, rain on a frosted window. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/food-court.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: a shopping mall food court at lunchtime: food stalls with glowing signs without readable text, tables, crowds. same painterly palette and rainy mood as the reference. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/fourth-bedroom.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the undecided fourth bedroom: half-empty, a few moving boxes, an easel and an exercise mat, bare bulb and rainy window light, possibilities. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/garage.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the lockup garage: concrete floor, a car under a cover, tool wall, boxes, single fluorescent tube, rain heard on the roller door. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/guest-room.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the guest room: neat made bed with grey linen, a folded towel set, small reading chair, lamp, rain on the window. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/hallway.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the central hallway connecting all rooms: long timber floor runner, closed and half-open doors, framed moody photographs, warm pendant lights, rain light from a skylight. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/home.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the front of Shannon and Alex's house at night in rain: modern single-storey brick-and-timber Sydney home, warm windows, wet driveway, street light. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/john-lucia-home.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the front of a small terrace townhouse in an inner Sydney street at night, warmer amber light in the windows, bikes chained out front, rain. same painterly palette and rainy mood as the reference. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/john-lucia-lounge.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: John and Lucia's lounge room in their townhouse: colourful rug, mismatched couch with a crocheted throw, uni textbooks, fairy lights, guitar, warm amber light contrasting the grey rain outside. same painterly palette and rainy mood as the reference. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/kitchen.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the kitchen: dark timber and stone island bench with a coffee machine and two mugs, pendant lights, morning-grey rainy window over the sink, plants. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/laundry.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the laundry: front-loader washer and dryer, folded towels, clothes on a hanging rack, door open to a wet backyard. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/library.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: a university library reading room: long timber tables with green lamps, tall shelves, rain on tall windows, quiet. same painterly palette and rainy mood as the reference. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/lounge-room.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the lounge room: deep charcoal sofa with throws and cushions, low coffee table with candles and a wine glass, bookshelves, big glass sliding doors to a rain-slick patio. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/main-bathroom.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the main bathroom: freestanding bath, grey terrazzo tiles, brass towel rail, candle, steam, rain-streaked window. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/massage-room.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the massage and spare room upstairs: a padded massage table with folded white towels, oil bottles and candles on a side shelf, soft dim lamp light, large window looking down onto a backyard pool. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/patio.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the covered back patio at dusk in light rain: outdoor lounge, string lights, potted palms, wet timber decking, view to the pool. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/pool.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: the backyard pool at blue hour: glowing turquoise water, sun loungers with towels, light rain dimpling the surface, string lights reflected. modern Sydney suburban home, same interior design language as the reference bedroom (charcoal, warm grey, dark timber, soft warm lamp light), rainy evening. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/shannon-world.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: an elevated view over a rainy Sydney suburban neighbourhood at dusk: rooftops, street lights, distant city towers, storm clouds. same painterly palette and rainy mood as the reference. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/shopping-mall.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: a large modern shopping mall concourse: glass skylight with rain on it, boutique storefronts, shoppers, glossy floor reflections. same painterly palette and rainy mood as the reference. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

### locations/university.jpg
- Aspect: 16:9 | Size: 1280x720 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Background plate, no people: a sandstone university quadrangle with modern glass buildings, students with umbrellas, overcast drizzle, jacaranda trees. same painterly palette and rainy mood as the reference. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Empty scene, no text, no lettering.
```

## 4. Items (3)

### items/barbecue.jpg
- Aspect: 1:1 | Size: 1024x1024 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Still-life of a stainless-steel outdoor gas barbecue (the barbie) with sausages and onions sizzling, smoke, by a backyard pool at dusk with string lights. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No people, no text.
```

### items/massage-table.jpg
- Aspect: 1:1 | Size: 1024x1024 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Still-life of a padded black massage table with folded white towels, a bottle of massage oil and lit candles in a dim spare room, window behind. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No people, no text.
```

### items/storm-candles.jpg
- Aspect: 1:1 | Size: 1024x1024 | Reference: locations/master-bedroom.jpg
- Prompt:
```text
Still-life of a cluster of lit candles and a torch on a coffee table during a power outage, rain-streaked window, wine glasses. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No people, no text.
```

## 5. Character Portraits (12)

### characters/john/base.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: refs/shannon-portrait.png (Shannon portrait; style/backdrop only)
- Prompt:
```text
Waist-up portrait of John, a young man in his mid-twenties, tall lean athletic build, short tousled dark-blond hair, light stubble, blue-grey eyes, easy charming half-smile, wearing a plain charcoal t-shirt under an open olive overshirt, leather-strap watch. Match ONLY the reference's painting style, framing and background: rainy night city street with blurred monochrome neon signs and bokeh behind him. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No text.
```

### characters/john/outfit-business.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/john/base.jpg
- Prompt:
```text
Waist-up to three-quarter portrait of John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build), wearing a slim charcoal suit with a white shirt and no tie. Same face and identity as the reference, same painterly portrait framing and rainy night monochrome neon city street background with bokeh. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/john/outfit-casual.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/john/base.jpg
- Prompt:
```text
Waist-up to three-quarter portrait of John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build), wearing a grey hoodie, black jeans and white sneakers, backpack strap on one shoulder. Same face and identity as the reference, same painterly portrait framing and rainy night monochrome neon city street background with bokeh. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/john/outfit-evening.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/john/base.jpg
- Prompt:
```text
Waist-up to three-quarter portrait of John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build), wearing a black open-collar shirt with sleeves rolled, dark trousers, silver watch, confident smouldering look. Same face and identity as the reference, same painterly portrait framing and rainy night monochrome neon city street background with bokeh. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/john/outfit-swimwear.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/john/base.jpg
- Prompt:
```text
Waist-up to three-quarter portrait of John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build), wearing navy swim shorts, shirtless, beach towel over his shoulder, tanned. Same face and identity as the reference, same painterly portrait framing and rainy night monochrome neon city street background with bokeh. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/john/outfit-work.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/john/base.jpg
- Prompt:
```text
Waist-up to three-quarter portrait of John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build), wearing a black cafe barista apron over a white tee, holding a takeaway coffee cup. Same face and identity as the reference, same painterly portrait framing and rainy night monochrome neon city street background with bokeh. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/base.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: refs/shannon-portrait.png (Shannon portrait; style/backdrop only)
- Prompt:
```text
Waist-up portrait of Lucia, a DIFFERENT woman from the reference: mid-twenties, olive skin, long warm chestnut-brown hair in loose soft waves, hazel-green eyes, light freckles across her nose, small gold hoop earrings and a thin gold necklace, warm friendly knowing smile, wearing a simple fitted cream ribbed knit top and jeans. Match ONLY the reference's painting style, framing and background: rainy night city street with blurred monochrome neon signs and bokeh behind her. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No text.
```

### characters/lucia/outfit-business.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/lucia/base.jpg
- Prompt:
```text
Waist-up to three-quarter portrait of Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops), wearing a tailored camel blazer, silk blouse and black trousers, holding a laptop folder. Same face and identity as the reference, same painterly portrait framing and rainy night monochrome neon city street background with bokeh. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/outfit-casual.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/lucia/base.jpg
- Prompt:
```text
Waist-up to three-quarter portrait of Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops), wearing a cropped denim jacket over a white tee, high-waisted jeans, canvas tote. Same face and identity as the reference, same painterly portrait framing and rainy night monochrome neon city street background with bokeh. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/outfit-evening.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/lucia/base.jpg
- Prompt:
```text
Waist-up to three-quarter portrait of Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops), wearing an elegant emerald satin slip dress for a night out, gold jewellery, hair swept over one shoulder, confident alluring look. Same face and identity as the reference, same painterly portrait framing and rainy night monochrome neon city street background with bokeh. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/outfit-sleepwear.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/lucia/base.jpg
- Prompt:
```text
Waist-up to three-quarter portrait of Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops), wearing a soft oversized grey sleep tee and loose lounge pants, hair in a messy bun. Same face and identity as the reference, same painterly portrait framing and rainy night monochrome neon city street background with bokeh. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/outfit-swimwear.jpg
- Aspect: 3:4 | Size: 864x1152 | Reference: characters/lucia/base.jpg
- Note: Succeeded on the revised prompt after the original was blocked by the content filter (see Section 2).
- Prompt:
```text
Three-quarter portrait of Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) on a summer evening, wearing a modest terracotta one-piece swimsuit with a long linen beach shirt worn open over it and a sarong, sunglasses in her hair, relaxed smile. Same face as the reference, same painterly style and rainy neon city bokeh background. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Family-friendly, no text.
```

## 6. Home & Elsewhere Character Scenes (18)

### characters/john/elsewhere-campus-cafe.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/john/base.jpg + locations/campus-cafe.jpg
- Prompt:
```text
John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build) at the place in the second reference image (campus cafe), behind the cafe counter in a black barista apron making a latte, smiling at a customer. Keep the place's look from the second reference. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No text.
```

### characters/john/elsewhere-food-court.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/john/base.jpg + locations/food-court.jpg
- Prompt:
```text
John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build) at the place in the second reference image (food court), eating lunch at a food court table, scrolling his phone. Keep the place's look from the second reference. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No text.
```

### characters/john/elsewhere-university.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/john/base.jpg + locations/university.jpg
- Prompt:
```text
John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build) at the place in the second reference image (university), walking across the rainy quad with an umbrella and backpack. Keep the place's look from the second reference. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No text.
```

### characters/john/scene-bbq-area.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/john/base.jpg + locations/bbq-area.jpg
- Prompt:
```text
John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build) in the room shown in the second reference image (bbq area), manning the barbecue with tongs, flipping sausages, smoke, grinning, tee and shorts. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/john/scene-kitchen.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/john/base.jpg + locations/kitchen.jpg
- Prompt:
```text
John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build) in the room shown in the second reference image (kitchen), pouring two coffees at the island bench, grey hoodie. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/john/scene-lounge-room.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/john/base.jpg + locations/lounge-room.jpg
- Prompt:
```text
John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build) in the room shown in the second reference image (lounge room), sitting on the sofa arm holding a beer, grinning, charcoal tee and overshirt. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/john/scene-massage-room.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/john/base.jpg + locations/massage-room.jpg
- Prompt:
```text
John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build) in the room shown in the second reference image (massage room), standing beside the massage table warming oil in his hands, rolled sleeves, quiet focused expression. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/john/scene-patio.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/john/base.jpg + locations/patio.jpg
- Prompt:
```text
John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build) in the room shown in the second reference image (patio), leaning on a patio post with a beer, watching the rain, black shirt. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/john/scene-pool.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/john/base.jpg + locations/pool.jpg
- Prompt:
```text
John (the same young man as the reference: short tousled dark-blond hair, light stubble, blue-grey eyes, lean athletic build) in the room shown in the second reference image (pool), standing at the pool edge in navy swim shorts about to dive, towel nearby. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/elsewhere-john-lucia-lounge.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/lucia/base.jpg + locations/john-lucia-lounge.jpg + characters/john/base.jpg
- Prompt:
```text
Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) at the place in the second reference image (john lucia lounge), cuddled with John on their mismatched couch under fairy lights (John: dark-blond hair, stubble). Keep the place's look from the second reference. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No text.
```

### characters/lucia/elsewhere-library.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/lucia/base.jpg + locations/library.jpg
- Prompt:
```text
Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) at the place in the second reference image (library), studying at a long timber table with a green lamp, pen in mouth, books open. Keep the place's look from the second reference. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No text.
```

### characters/lucia/elsewhere-shopping-mall.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/lucia/base.jpg + locations/shopping-mall.jpg
- Prompt:
```text
Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) at the place in the second reference image (shopping mall), walking through the mall carrying shopping bags, sunglasses on her head, laughing. Keep the place's look from the second reference. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No text.
```

### characters/lucia/scene-bbq-area.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/lucia/base.jpg + locations/bbq-area.jpg
- Prompt:
```text
Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) in the room shown in the second reference image (bbq area), holding a drink near the barbecue, sundress, smiling over her shoulder. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/scene-kitchen.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/lucia/base.jpg + locations/kitchen.jpg
- Prompt:
```text
Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) in the room shown in the second reference image (kitchen), leaning on the island bench holding a coffee mug, chatting, casual denim jacket. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/scene-lounge-room.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/lucia/base.jpg + locations/lounge-room.jpg
- Prompt:
```text
Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) in the room shown in the second reference image (lounge room), curled up on the charcoal sofa with a glass of wine, laughing, wearing the cream knit top and jeans. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/scene-massage-room.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/lucia/base.jpg + locations/massage-room.jpg
- Prompt:
```text
Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) in the room shown in the second reference image (massage room), sitting on the edge of the massage table folding towels, casual clothes, looking toward the window. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/scene-patio.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/lucia/base.jpg + locations/patio.jpg
- Prompt:
```text
Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) in the room shown in the second reference image (patio), standing under the patio roof watching the rain, arms folded, thoughtful, in a light cardigan. Keep the room's design, lighting and palette from the second reference, and the person's identity from the first. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. Tasteful, non-explicit. No text.
```

### characters/lucia/scene-pool.jpg
- Aspect: 16:9 | Size: 1280x720 | References: characters/lucia/base.jpg + locations/pool.jpg
- Note: Succeeded on the second revision after the original and first revision were both blocked by the content filter (see Section 2).
- Prompt:
```text
Lucia (the same woman as the reference: olive skin, long chestnut-brown wavy hair, hazel-green eyes, freckles, gold hoops) relaxing on a sun lounger beside the glowing pool shown in the second reference image, wearing a flowing white summer sundress, holding a drink, smiling. Keep the pool, lighting and palette from the second reference. Medium-wide cinematic shot. semi-realistic digital painting, same painterly illustration style as the reference: soft brushwork, cinematic shallow depth of field, desaturated silver-grey and charcoal palette with warm skin tones and a faint cool violet rim light, rainy night mood, gentle film grain. No text.
```

## 7. Videos (14)

All clips: image-to-video from the listed first frame, duration 6 s, resolution 720p (output 1280x720). Every prompt is the motion description plus the suffix ", cinematic, painterly look preserved, subtle natural motion".

### videos/ambient-master-bedroom.mp4
- First frame: locations/master-bedroom.jpg
- Prompt:
```text
rain streams down the bedroom window, city lights blur and shimmer, lamp glow flickers softly, sheets settle, slow push-in toward the bed, cinematic, painterly look preserved, subtle natural motion
```

### videos/ambient-pool.mp4
- First frame: locations/pool.jpg
- Prompt:
```text
rain dimples the glowing pool surface, string lights sway, ripples shimmer, slow pan, cinematic, painterly look preserved, subtle natural motion
```

### videos/john-scene-bbq-area.mp4
- First frame: characters/john/scene-bbq-area.jpg
- Prompt:
```text
he flips sausages with tongs, smoke and sizzle, laughs at someone off camera, cinematic, painterly look preserved, subtle natural motion
```

### videos/john-scene-kitchen.mp4
- First frame: characters/john/scene-kitchen.jpg
- Prompt:
```text
he pours coffee into two mugs and looks up with a grin, steam rises, rain on window, cinematic, painterly look preserved, subtle natural motion
```

### videos/john-scene-lounge-room.mp4
- First frame: characters/john/scene-lounge-room.jpg
- Prompt:
```text
he raises his beer in a toast and grins, candlelight flickers, rain on the glass doors, cinematic, painterly look preserved, subtle natural motion
```

### videos/john-scene-massage-room.mp4
- First frame: characters/john/scene-massage-room.jpg
- Prompt:
```text
he rubs oil between his palms and glances up, candle flames flicker, slow push-in, cinematic, painterly look preserved, subtle natural motion
```

### videos/john-scene-patio.mp4
- First frame: characters/john/scene-patio.jpg
- Prompt:
```text
he takes a sip of beer watching the rain, drips fall from the roof edge, slow push-in, cinematic, painterly look preserved, subtle natural motion
```

### videos/john-scene-pool.mp4
- First frame: characters/john/scene-pool.jpg
- Prompt:
```text
he stretches his arms and dives into the glowing pool, splash, rain dimples the water, cinematic, painterly look preserved, subtle natural motion
```

### videos/lucia-scene-bbq-area.mp4
- First frame: characters/lucia/scene-bbq-area.jpg
- Prompt:
```text
she lifts her drink and smiles over her shoulder, barbecue smoke drifts, string lights twinkle, cinematic, painterly look preserved, subtle natural motion
```

### videos/lucia-scene-kitchen.mp4
- First frame: characters/lucia/scene-kitchen.jpg
- Prompt:
```text
she sips her coffee and laughs, rain runs down the window, steam curls from the mug, slow push-in, cinematic, painterly look preserved, subtle natural motion
```

### videos/lucia-scene-lounge-room.mp4
- First frame: characters/lucia/scene-lounge-room.jpg
- Prompt:
```text
she laughs and swirls her wine, candle flames flicker, rain streams down the glass doors, cinematic, painterly look preserved, subtle natural motion
```

### videos/lucia-scene-massage-room.mp4
- First frame: characters/lucia/scene-massage-room.jpg
- Prompt:
```text
she folds a towel and glances toward the window, candle flames flicker, gentle handheld, cinematic, painterly look preserved, subtle natural motion
```

### videos/lucia-scene-patio.mp4
- First frame: characters/lucia/scene-patio.jpg
- Prompt:
```text
rain falls off the patio roof, string lights sway, she tucks hair behind her ear and turns her head, slow dolly, cinematic, painterly look preserved, subtle natural motion
```

### videos/lucia-scene-pool.mp4
- First frame: characters/lucia/scene-pool.jpg
- Prompt:
```text
she sips her drink and kicks her feet, pool light ripples, string lights reflected, gentle breeze, cinematic, painterly look preserved, subtle natural motion
```
