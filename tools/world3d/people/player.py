"""The player: thirties, 1.80 m. Nobody has painted them, so this is a neutral, likeable person, easily changed."""

HEIGHT = 1.80
HEAD = 0.235          # chin to crown
BODY = dict(gender="male", muscle=0.6, weight=0.5, height=0.55, proportions=0.75, race=(0.9, 0.05, 0.05))
LIKE = "john"
FEATURES = "player"
FACE = None           # their own face, set by hand from the plain head

SKIN = dict(bony=0.9, nail_wide=1.1, skin="b98e74", light="d2a98e", warm="b5644d", deep="6b4434", lip="9c645e", lid="a87560", lid_amount=0.0, lid_edge=0.0, lid_light=0.0, arch=0.3, inner_light=0.0, under=0.0, blush=0.35, cords=0.9, contour=0.58, neck=0.45, jaw_shadow=0.8, hollow=0.28, cheek_light=0.5, tones=0.0,
            # nose, mouth, brows and stubble are drawn (john.RETOUCH, DRAWN below): the plain ones stay out
            nose=0.0, ridge_light=0.2, wing_line=0.0, far=0.35, fold=0.0, tuck=0.0, lip_amount=0.0, slit=0.55, brow_shade=0.0, brow_hair=0.0, crease=0.0, shine=0.0, nostril_dark=0.0, nostril=0.7,
            beard_hairs=15000, beard_base=0.26, beard="241a16", beard_dark=0.55, ear_tone="bb876d",
            liner=0.6, liner_low=0.25, wing=0.0, eye_turn=0.85, eye_corner=0.28, eye_shade=0.80, eye_far=0.42, white="b0a198", brow="251a16", iris="2f2018", iris_in="6e4a30", iris_size=0.37, ear=0.3, glint=(-0.01, 0.08), lash_length=0.6, lash_long=0.7, lashes=26, lash_width=0.8)
DRAWN = dict(tint=(1.0, 0.985, 0.95), lips=(1.0, 0.97, 0.94), shade=0.62, tash=0.25, tuft=0.30, lines=0.55, brow=("1d1512", "251a16"),
             brows=(([(421, 315.6), (428, 308.4), (438, 303.8), (450, 300.6), (462, 298), (474, 296), (485, 297), (496, 300.8), (508, 307.6)], [(422, 322.6), (431, 318.6), (442, 315), (453, 312), (464, 309), (475, 306), (486, 304.8), (497, 305.6), (509, 309)]),
                    ([(383, 321.4), (376, 320), (367, 320.8), (357, 323.2), (346, 326.4), (336, 330.4), (327, 335), (320, 341.4), (315, 350)], [(383, 333.4), (376, 332), (368, 333), (359, 335), (349, 337.4), (339, 340.4), (330, 343.8), (322, 348.6), (315, 357)])))


def RETOUCH(*a):
    from .john import RETOUCH
    return RETOUCH(*a)

def BASE(v):
    from .men import narrow
    return narrow(v, 0.0065, jaw=0.6)


SHOULDERS = [((0.115, -0.024, -0.020), 0.050, (0, -0.018, 0))]        # the neck stands clear of them
MANNER = dict(stand="clasp", weight=-1, talk="low", hand="R", wave="plain", laugh="easy", arm=-1, walk=dict(speed=1.30, cycle=1.10, wide=0.055, out=6, hip=0.7, swing=22, bob=0.015), lean="folded", sit="back", lounge="open", tilt=1, belly=0.14, knees=0.07, lap=0.110, loose=0.022, ease=0.7)

FACE_TWEAK = {"head-oval": 0.25, "nose-point-width-decr": 0.25, "nose-width2-decr": 0.30, "nose-width3-decr": 0.25, "nose-flaring-decr": 0.25, "nose-scale-vert-decr": 0.25, "nose-point-up": 0.20, "nose-hump-incr": 0.06,
              "l-eye-scale-incr": 0.8, "nose-scale-depth-decr": 0.25, "chin-prognathism-incr": 0.15, "l-eye-trans-in": 0.20, "*eyeBlink": -0.10, "*eyeSquint": 0.12, "*cheekSquint": 0.20, "mouth-scale-horiz-incr": 0.05, "mouth-trans-up": 0.45, "mouth-upperlip-height-incr": 0.20, "mouth-angles-up": 0.25, "mouth-lowerlip-height-incr": 0.10,
              "l-cheek-bones-incr": 0.15, "l-cheek-volume-decr": 0.10, "chin-prominent-incr": 0.45, "chin-bones-incr": 0.2, "chin-height-decr": 0.35, "chin-jaw-drop-incr": 0.2, "*mouthSmile": 0.42}
SCULPT = []
HAIRLINE = [(0, 48), (12, 50), (22, 55), (30, 60), (38, 57), (46, 45), (54, 28), (62, 14), (70, -4), (78, -18), (88, -18), (95, 4), (110, 6), (122, -22), (150, -52), (180, -58)]
HAIR = dict(scalp="1b1512", rough=0.6, feather=0.013, scalp_cover=0.94, bare_ears=1.0, strands=dict(contrast=1.35))


def hair(head):
    """Short, dark and neat: a little longer on top, brushed up off the forehead and to their left."""
    import numpy as np
    from .crop import crop
    K = crop(head, HAIRLINE, ("2e231c", "33261e", "5a4333", "86684f"), whorl=(-0.030, 0.035), lean=(0.9, 0.2, 0.25), top=(0.040, 0.058), sides=(0.010, 0.020), back=0.7, volume=0.011,
                flank=0.003, front=0.012, kick=0.004, tousle=0.20, turn=0.4, seed=9, singles=260, lift=0.95, width=0.0080, gap=0.0092, fringe=3, blend=(-0.030, 0.075), rootdark=0.72, cover=45)
    hair = K.part(); hair["least"] = np.full(len(hair["v"]), 0.30); return hair


def wear(b, stage, dresser):
    """Stone-coloured tee, open slate-blue shirt, dark jeans, brown boots."""
    from .john import outfit
    return outfit(b, stage, dresser, "46525e", "8b857d", "33415a", "7086a4", "8a7350", "boot", ("2c211b", "17120f"), cuff=1.60, seed=6, button="8d8a84")
