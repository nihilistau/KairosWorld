"""The things that can be asked into a place, by the names people use for them.

The app makes each one's shape (ui/src/play/objects.js and its three lists; a test holds the names
together). Here is only what the engine needs: what a thing is called, the words that mean it,
whether it stands on the floor, on a table top or (where there is any) on water, and which shelf of the Browse list it is on.
"""

from __future__ import annotations

import re
from typing import NamedTuple, Optional

GROUPS = {"furniture": "Furniture", "room": "Around the room", "own": "Personal things", "bathroom": "Bathroom", "kitchen": "Food and kitchen",
          "massage": "Massage and spa", "pool": "Pool and beach", "sport": "Exercise", "garden": "Garden and outdoors", "party": "Parties and games"}


class Thing(NamedTuple):
    name: str           # "bar of soap": how it reads after "a"; a plural one reads without
    words: str          # a regular expression of what people call it
    where: str          # floor, top or water
    group: str


OBJECTS: dict[str, Thing] = {k: Thing(*v) for k, v in {
    # -- furniture --
    "bed": ("bed", r"(?:double |king(?:-size)? |queen(?:-size)? )?beds?", "floor", "furniture"),
    "single-bed": ("single bed", r"(?:single|twin|spare) beds?", "floor", "furniture"),
    "sofa": ("sofa", r"sofas?|couch(?:es)?|settees?", "floor", "furniture"),
    "armchair": ("armchair", r"arm ?chairs?", "floor", "furniture"),
    "lounge-chair": ("lounge chair", r"lounge chairs?|recliners?", "floor", "furniture"),
    "chaise": ("chaise longue", r"chaises?(?: longues?| lounges?)?|day ?beds?", "floor", "furniture"),
    "chair": ("chair", r"(?:dining |kitchen )?chairs?|seats?", "floor", "furniture"),
    "office-chair": ("office chair", r"(?:office|desk|swivel|computer) chairs?", "floor", "furniture"),
    "stool": ("stool", r"(?:bar ?)?stools?", "floor", "furniture"),
    "bean-bag": ("bean bag", r"bean ?bags?(?: chairs?)?", "floor", "furniture"),
    "ottoman": ("ottoman", r"ottomans?|foot ?stools?|pouff?e?s?", "floor", "furniture"),
    "bench": ("bench", r"bench(?:es)?(?: seats?)?", "floor", "furniture"),
    "table": ("table", r"(?:coffee |low )?tables?", "floor", "furniture"),
    "side-table": ("side table", r"(?:side|end|occasional) tables?", "floor", "furniture"),
    "dining-table": ("dining table", r"(?:dining|dinner|kitchen|round) tables?", "floor", "furniture"),
    "desk": ("desk", r"(?:writing )?desks?", "floor", "furniture"),
    "dresser": ("dresser", r"dressers?|chests? of drawers|sideboards?", "floor", "furniture"),
    "nightstand": ("nightstand", r"night ?stands?|bed ?side tables?", "floor", "furniture"),
    "wardrobe": ("wardrobe", r"wardrobes?|closets?|armoires?", "floor", "furniture"),
    "bookshelf": ("bookshelf", r"book ?shel(?:f|ves)|bookcases?", "floor", "furniture"),
    "clothes-rack": ("clothes rack", r"(?:clothes|clothing|garment|dress) (?:racks?|rails?)", "floor", "furniture"),
    "coat-stand": ("coat stand", r"(?:coat|hat) ?(?:stands?|racks?)", "floor", "furniture"),
    # -- around the room --
    "lamp": ("lamp", r"(?:floor |standing |reading )?lamps?", "floor", "room"),
    "fairy-lights": ("bowl of fairy lights", r"(?:bowls? of )?(?:fairy|string|twinkle) lights", "top", "room"),
    "candles": ("candles", r"candles?", "top", "room"),
    "candle-lantern": ("lantern", r"(?:candle )?lanterns?", "floor", "room"),
    "rug": ("rug", r"rugs?|carpets?", "floor", "room"),
    "cushion": ("cushion", r"(?:throw |scatter )?cushions?", "top", "room"),
    "pillow": ("pillow", r"pillows?", "top", "room"),
    "blanket": ("blanket", r"(?:folded )?(?:blankets?|throws?|quilts?)", "top", "room"),
    "mirror": ("mirror", r"(?:standing |full[ -]length |floor )?mirrors?", "floor", "room"),
    "picture": ("framed picture", r"(?:framed )?(?:pictures?|paintings?|prints?|photos?)(?: frames?)?", "top", "room"),
    "plant": ("plant", r"(?:pot ?|house ?|potted )?plants?", "floor", "room"),
    "flowers": ("vase of flowers", r"(?:(?:vase|bunch|bouquet) of )?(?:flowers|roses|tulips|bouquet)|vase", "top", "room"),
    "television": ("television", r"(?:flat ?screen )?(?:tvs?|telly|televisions?)", "floor", "room"),
    "speaker": ("speaker", r"speakers?|stereo|record player", "top", "room"),
    "fan": ("fan", r"(?:standing |electric |floor )?fans?", "floor", "room"),
    "heater": ("heater", r"(?:electric |space )?heaters?", "floor", "room"),
    "alarm-clock": ("alarm clock", r"(?:alarm|bedside) clocks?|(?<=\ba )clock", "top", "room"),
    "laundry-basket": ("laundry basket", r"(?:laundry|washing|clothes) (?:baskets?|hampers?)", "floor", "room"),
    "folding-screen": ("folding screen", r"(?:folding |privacy |dressing )screens?|room dividers?", "floor", "room"),
    "guitar": ("guitar", r"(?:acoustic )?guitars?", "floor", "room"),
    "easel": ("easel", r"easels?", "floor", "room"),
    "box": ("cardboard box", r"(?:cardboard )?box(?:es)?", "floor", "room"),
    # -- personal things --
    "phone": ("phone", r"(?:mobile |cell ?|smart ?)?phones?|iphones?", "top", "own"),
    "laptop": ("laptop", r"lap ?tops?(?: computers?)?|computers?", "top", "own"),
    "hairbrush": ("hairbrush", r"(?:hair ?)?brush(?:es)?", "top", "own"),
    "comb": ("comb", r"(?:hair )?combs?", "top", "own"),
    "hairdryer": ("hairdryer", r"hair ?dr[iy]ers?|blow ?dr[iy]ers?", "top", "own"),
    "makeup": ("makeup kit", r"make-?up(?: kits?)?|lipsticks?|cosmetics", "top", "own"),
    "perfume": ("bottle of perfume", r"(?:bottles? of )?(?:perfumes?|cologne|aftershave)", "top", "own"),
    "handbag": ("handbag", r"hand ?bags?|purses?|(?<!sleeping )bags?", "top", "own"),
    "backpack": ("backpack", r"back ?packs?|rucksacks?|school ?bags?", "floor", "own"),
    "sunglasses": ("sunglasses", r"(?:pair of )?(?:sun ?glasses|sunnies)", "top", "own"),
    "headphones": ("headphones", r"(?:pair of )?headphones", "top", "own"),
    "camera": ("camera", r"cameras?", "top", "own"),
    "keys": ("keys", r"(?:bunch of |set of |house |car )?keys", "top", "own"),
    "umbrella": ("umbrella", r"umbrellas?|brolly", "floor", "own"),
    "book": ("book", r"books?|novels?", "top", "own"),
    "teddy": ("teddy bear", r"teddy(?: ?bear)?s?|(?:stuffed|toy) bear", "top", "own"),
    # -- bathroom --
    "towels": ("stack of towels", r"(?:(?:stack|pile) of |folded |bath |hand )*towels?", "top", "bathroom"),
    "toothbrushes": ("cup of toothbrushes", r"(?:cups? of )?(?:tooth ?brush(?:es)?|toothpaste)", "top", "bathroom"),
    "soap": ("bar of soap", r"(?:bars? of )?soap(?: dish)?", "top", "bathroom"),
    "soap-dispenser": ("soap dispenser", r"soap (?:dispensers?|pumps?|bottles?)|hand ?wash", "top", "bathroom"),
    "shampoo": ("set of shampoo bottles", r"(?:(?:set|bottles?) of )?(?:shampoo|conditioner|body ?wash|shower gel)(?: bottles?)?", "top", "bathroom"),
    "toilet-paper": ("toilet rolls", r"toilet (?:paper|rolls?)|loo rolls?", "top", "bathroom"),
    "bath-mat": ("bath mat", r"(?:bath|shower) ?mats?", "floor", "bathroom"),
    "scales": ("bathroom scales", r"(?:bathroom )?scales", "floor", "bathroom"),
    "rubber-duck": ("rubber duck", r"(?:rubber )?duck(?:y|ie)?s?", "top", "bathroom"),
    "tissues": ("box of tissues", r"(?:box(?:es)? of )?(?:tissues|kleenex)", "top", "bathroom"),
    # -- food and kitchen --
    "mug": ("mug", r"(?:mug|cup)s?(?: of (?:tea|coffee|cocoa|hot chocolate))?|coffee|tea", "top", "kitchen"),
    "teapot": ("teapot", r"tea ?pots?|tea ?sets?|pots? of tea", "top", "kitchen"),
    "kettle": ("kettle", r"kettles?", "top", "kitchen"),
    "toaster": ("toaster", r"toasters?", "top", "kitchen"),
    "cooking-pot": ("cooking pot", r"cooking pots?|sauce ?pans?|stock ?pots?|stew ?pots?", "top", "kitchen"),
    "plates": ("stack of plates", r"(?:(?:stack|pile) of )?(?:plates?|dishes|crockery)", "top", "kitchen"),
    "fruit-bowl": ("bowl of fruit", r"(?:bowls? of )?fruit(?: bowls?)?", "top", "kitchen"),
    "wine": ("bottle of wine", r"(?:(?:bottles?|glass(?:es)?) of )?(?:red |white )?wine", "top", "kitchen"),
    "drink": ("drink", r"(?:cold |iced |soft )?drinks?|cocktails?|lemonade|(?:glass of )?(?:orange |apple )?juice|iced tea", "top", "kitchen"),
    "pizza": ("pizza", r"pizzas?", "top", "kitchen"),
    "cake": ("cake", r"(?:birthday |chocolate )?cakes?", "top", "kitchen"),
    # -- massage and spa --
    "massage-table": ("massage table", r"massage (?:tables?|beds?)", "floor", "massage"),
    "massage-stool": ("massage stool", r"(?:massage|rolling|wheeled) stools?", "floor", "massage"),
    "massage-oil": ("set of massage oils", r"(?:(?:set|bottles?) of )?(?:massage |essential |body )?oils?", "top", "massage"),
    "hot-stones": ("hot stones", r"(?:hot |massage )stones?", "top", "massage"),
    "rolled-towels": ("rolled towels", r"rolled(?:[ -]up)? towels?|towel rolls?", "top", "massage"),
    "diffuser": ("diffuser", r"(?:oil |aroma |scent )?diffusers?", "top", "massage"),
    "incense": ("stick of incense", r"(?:sticks? of )?incense(?: sticks?| burner)?", "top", "massage"),
    "singing-bowl": ("singing bowl", r"(?:singing|tibetan|sound) bowls?", "top", "massage"),
    # -- pool and beach --
    "sun-lounger": ("sun lounger", r"(?:sun|pool) ?(?:loungers?|beds?|chairs?|lounges?(?: chairs?)?)|deck ?chairs?|loungers?", "floor", "pool"),
    "parasol": ("parasol", r"parasols?|(?:beach|pool|sun|patio|garden) umbrellas?", "floor", "pool"),
    "pool-ring": ("pool ring", r"(?:pool|swim|swimming|inflatable|rubber) rings?|(?:pool )?floats?|floaties?", "water", "pool"),
    "pool-flamingo": ("inflatable flamingo", r"(?:inflatable |pool |blow[ -]?up )?flamingos?", "water", "pool"),
    "air-mattress": ("air mattress", r"air ?(?:mattress(?:es)?|beds?)|li-?los?", "water", "pool"),
    "pool-noodle": ("pool noodles", r"(?:pool )?noodles?", "water", "pool"),
    "beach-towel": ("beach towel", r"(?:beach|pool) towels?", "floor", "pool"),
    "cooler": ("cooler box", r"cool(?:er)? ?box(?:es)?|esk(?:y|ys|ies)|ice ?box(?:es)?|(?<=\ba )cooler", "floor", "pool"),
    "flip-flops": ("flip-flops", r"(?:pair of )?flip[ -]?flops?", "floor", "pool"),
    "goggles": ("goggles", r"(?:swimming |swim |pool )?goggles", "top", "pool"),
    "surfboard": ("surfboard", r"surf ?boards?", "floor", "pool"),
    "ball": ("ball", r"(?:beach |foot ?)?balls?", "floor", "pool"),
    # -- exercise --
    "yoga-mat": ("yoga mat", r"(?:yoga|exercise|gym) ?mats?", "floor", "sport"),
    "exercise-ball": ("exercise ball", r"(?:exercise|yoga|gym|fit|swiss) ?balls?", "floor", "sport"),
    "foam-roller": ("foam roller", r"(?:foam )?rollers?", "floor", "sport"),
    "dumbbells": ("dumbbells", r"dumb ?bells?|(?:hand )?weights", "floor", "sport"),
    "bicycle": ("bicycle", r"bi(?:cycle|ke)s?|push ?bikes?", "floor", "sport"),
    "skateboard": ("skateboard", r"skate ?boards?", "floor", "sport"),
    # -- garden and outdoors --
    "tree": ("tree", r"trees?", "floor", "garden"),
    "hammock": ("hammock", r"hammocks?", "floor", "garden"),
    "barbecue": ("barbecue", r"barbecues?|bbqs?|barbies?|grills?", "floor", "garden"),
    "fire-pit": ("fire pit", r"(?:fire ?pits?|camp ?fires?|bonfires?|braziers?)", "floor", "garden"),
    "torch": ("garden torch", r"(?:tiki |garden |bamboo |flaming )?torch(?:es)?", "floor", "garden"),
    "tent": ("tent", r"tents?", "floor", "garden"),
    "picnic-blanket": ("picnic blanket", r"picnic (?:blankets?|rugs?)", "floor", "garden"),
    "picnic-basket": ("picnic basket", r"picnic (?:baskets?|hampers?)", "top", "garden"),
    "watering-can": ("watering can", r"watering cans?", "floor", "garden"),
    "garden-gnome": ("garden gnome", r"(?:garden )?gnomes?", "floor", "garden"),
    "snowman": ("snowman", r"snow ?m[ae]n", "floor", "garden"),
    # -- parties and games --
    "christmas-tree": ("Christmas tree", r"(?:christmas|xmas|holiday) trees?", "floor", "party"),
    "present": ("present", r"(?:christmas |birthday |wrapped )?(?:presents?|gifts?)", "floor", "party"),
    "balloons": ("bunch of balloons", r"(?:bunch(?:es)? of )?balloons?", "floor", "party"),
    "popcorn": ("tub of popcorn", r"(?:(?:tub|box|bucket|bowl)s? of )?popcorn", "top", "party"),
    "gamepad": ("game controller", r"game ?pads?|(?:games? |xbox |playstation )?controllers?", "top", "party"),
    "chess": ("chess set", r"chess(?: ?(?:sets?|boards?))?", "top", "party"),
    "cards": ("pack of cards", r"(?:(?:pack|deck)s? of )?(?:playing )?cards", "top", "party"),
}.items()}
_WORDS = {k: re.compile(rf"\b(?:{t.words})\b") for k, t in OBJECTS.items()}


def find(text: str) -> Optional[tuple[str, int, int]]:
    """The first thing named, and where in the words: "flowers on the table" are flowers, and a
    Christmas tree is no plain tree."""
    found = [(m.start(), -m.end(), k) for k, rx in _WORDS.items() if (m := rx.search(text)) and m[0]]
    if not found:
        return None
    start, end, k = min(found)
    return k, start, -end


def plural(name: str) -> bool:
    """"candles" and "toilet rolls" are many already; a "stack of towels" is one."""
    head = name.split(" of ")[0]
    return head.endswith("s") and not head.endswith("ss")


def a(name: str) -> str:
    """The name with its article, if it takes one."""
    return name if plural(name) else ("an " if name[:1].lower() in "aeiou" else "a ") + name


def many(name: str) -> str:
    """More than one of it."""
    head, of, rest = name.partition(" of ")
    if not plural(name):
        head = {"snowman": "snowmen", "bookshelf": "bookshelves", "chaise longue": "chaises longues"}.get(head) or head + ("es" if head.endswith(("s", "x", "sh", "ch")) else "s")
    return head + of + rest


def catalogue() -> list[dict[str, object]]:
    """For the Browse list: every thing on its shelf."""
    return [{"id": g, "name": title, "things": [{"id": k, "name": t.name, "ask": f"add {a(t.name)}"} for k, t in OBJECTS.items() if t.group == g]}
            for g, title in GROUPS.items()]
