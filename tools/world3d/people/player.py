"""The player: thirties, 1.80 m. Nobody has painted them, so this is a neutral, likeable person, easily changed."""

HEIGHT = 1.80
HEAD = 0.235          # chin to crown
BODY = dict(gender="male", muscle=0.6, weight=0.5, height=0.55, proportions=0.75, race=(0.9, 0.05, 0.05))
LIKE = "john"
FEATURES = "player"
FACE = None           # their own face, set by hand from the plain head

SKIN = dict(skin="c19780", light="ddbaa3", warm="b06853", deep="6e4838", lip="a4736a", lid="a87560", lid_amount=0.25, lid_light=0.5, blush=0.3, cords=1.0, contour=0.45, hollow=0.30, nose=0.55, fold=0.35, tuck=0.45, cheek_light=0.65,
            wet=0.3, liner=0.5, liner_low=0.3, eye_shade=0.7, eye_far=0.5, wing=0.0, crease=0.7, brow="2b1f1a", brow_edge=3.2, brow_shade=0.8, iris="35261d", iris_in="664b35", iris_size=0.36, glint=(-0.02, 0.12),
            stubble=0.7, beard_base=0.36, beard="2c211c", beard_shadow="7a5746", lash_length=0.6, lash_long=0.7, lashes=26, lash_width=0.8)

SHOULDERS = [((0.115, -0.024, -0.020), 0.050, (0, -0.018, 0))]        # the neck stands clear of them
MANNER = dict(stand="pocket", weight=-1, talk="low", lean="folded", sit="back", lounge="open", tilt=1, belly=0.14, knees=0.07, lap=0.110, loose=0.022, ease=0.7)

FACE_TWEAK = {"head-oval": 0.55, "head-scale-horiz-decr": 0.15, "nose-scale-vert-incr": 0.05, "nose-point-width-decr": 0.15, "nose-width2-decr": 0.15, "nose-width3-incr": 0.10,
              "nose-curve-concave": 0.08, "nose-hump-incr": 0.08, "l-eye-scale-incr": 1.0, "*eyeBlink": -0.12, "l-eye-corner2-down": 0.10, "mouth-scale-horiz-incr": 0.32, "mouth-upperlip-height-incr": 0.25, "mouth-angles-up": 0.40, "mouth-lowerlip-height-incr": 0.05,
              "l-cheek-bones-incr": 0.40, "l-cheek-volume-decr": 0.05, "chin-width-decr": 0.20, "chin-prominent-incr": 0.15, "chin-bones-incr": 0.3, "chin-height-decr": 0.15, "head-age-incr": 0.10, "*mouthSmile": 0.30}
SCULPT = [("lobe.L", (0, -10, 6), 24, (-6, 0, 0))]
HAIRLINE = [(0, 52), (12, 53), (24, 57), (34, 57), (44, 46), (52, 34), (60, 20), (70, -4), (78, -18), (88, -18), (95, 4), (110, 6), (122, -22), (150, -52), (180, -58)]
HAIR = dict(scalp="1f1815", rough=0.6, feather=0.010, scalp_cover=0.94)


def hair(head):
    """Short, dark and neat: a little longer on top, brushed up off the forehead and to their left."""
    from .crop import crop
    K = crop(head, HAIRLINE, ("241b16", "2c211a", "4c382b", "7d6049"), whorl=(-0.030, 0.035), lean=(0.9, 0.2, 0.25), top=(0.040, 0.058), sides=(0.007, 0.013), volume=0.011,
                flank=0.003, front=0.012, kick=0.003, tousle=0.16, turn=0.3, seed=9, singles=80, lift=1.1)
    return K.part()


def wear(b, stage, dresser):
    """Stone-coloured tee, open slate-blue shirt, dark jeans, brown boots."""
    from .john import outfit
    return outfit(b, stage, dresser, "46525e", "8b857d", "33415a", "7086a4", "8a7350", "boot", ("2c211b", "17120f"), cuff=1.60, seed=6, button="8d8a84")
