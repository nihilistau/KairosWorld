# The areas outside the house: what to build

Eight places, each a full size 3D model that takes the place of its painting. From the painting's viewpoint it must match the
painting; from everywhere else it must hold up, because people walk through it. Units are metres. The painting's camera looks
along north (+y) unless said otherwise. Characters and passers-by are not part of a model.

## Marks for walking and using things

glTF node extras, `kw`, agreed with the playable view:

- exit: an empty at floor level in the doorway, its -Z facing into the area: `{"exit": "<place id>", "part": "<door>"}`
- moving part: its own node with the origin on the hinge or track: `{"part": "door-cafe", "motion": "hinge|slide|lift", "axis": "y", "amount": 1.6, "open": 0}`
- usable thing: `{"use": "sit|lamp|tap|coffee|tv|play|read|...", "part": "<part>"}`
- walls on every side, a floor under every spot that can be reached, no way to see out past the backdrop

## How the places join

    shannon-world (street) -- home, john-lucia-home, shopping-mall, university
    shopping-mall -- food-court        university -- campus-cafe, library        john-lucia-home -- john-lucia-lounge

## The places

| Place | Painting | Walkable size | Behind the painter |
|---|---|---|---|
| shannon-world | From a roof, over a wet street running away to the left, cream two-storey houses with tiled hip roofs on the right, the city and its tower on the skyline | street 90 x 9, footpaths, front gardens to the fences | the street goes on and bends; closed by houses and trees |
| shopping-mall | A wide walk between lit clothes shops, violet strips, a faceted glass roof with rain, a glass bridge and doors at the far end | 14 x 46 | the glass entrance doors to the street, a planter and benches |
| food-court | Dark timber tables on grey tiles, two stalls with a pink and an amber sign on the left, four tall rainy windows ahead right | 16 x 14 | the opening to the mall, bins, a third stall with its shutter down |
| university | A wet stone quad, sandstone wings with a carved porch, the glass library on the right, three jacarandas, benches, lamps | 46 x 36 | the street gates and hedge, the cafe's glass front |
| campus-cafe | A long timber counter with the espresso machine and pastry case, chalkboard, pendant lamp, rainy glass on the right | 9 x 7 | the door to the quad, a bookshelf and a bench seat |
| library | Dark panelled wall of books with brass wall lights, long tables with green banker's lamps, tall windows on the right | 14 x 11 | more shelves, the desk, double doors to the quad |
| john-lucia-home | The terrace's lace verandah and lit windows behind a brick wall, two bicycles, a wet cobbled lane running away to the right | lane 70 x 6, footpath, front garden, verandah | the far side of the lane: a wall, trees, more terraces |
| john-lucia-lounge | A teal sofa with a mustard cushion and knitted throw, guitar, bulbs on a string, floor lamp, kilim rug, low table with books | 6 x 5 | the hall door, a record shelf and a small desk |

## Moving parts and usable things

| Place | Moving parts | Usable |
|---|---|---|
| shannon-world | garden gates | street benches |
| shopping-mall | entrance doors (slide), shop doors (slide) | benches, clothes rails (look) |
| food-court | - | chairs (sit), counters (order) |
| university | cafe and library doors, porch door | benches (sit) |
| campus-cafe | street door, pastry case door | espresso machine (coffee), tap, chairs (sit) |
| library | double doors | lamps (each on its chain), chairs (sit), shelves (read) |
| john-lucia-home | gate, front door | bicycles, wall lantern |
| john-lucia-lounge | hall door, curtain | sofa (sit, lie), guitar (play), floor lamp, bulbs, books (read) |
