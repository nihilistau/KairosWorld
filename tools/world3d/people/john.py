"""John: mid twenties, 1.85 m, tousled dark-blond hair, stubble, easy half-smile."""

HEIGHT = 1.85
HEAD = 0.238          # chin to crown
BODY = dict(gender="male", muscle=0.72, weight=0.48, height=0.6, proportions=0.8, race=(1, 0, 0))

SKIN = dict(bony=1.0, nail_wide=1.12, skin="b48d78", light="cfae98", warm="b8624f", deep="6c4637", lip="a86e69", lid="a87560", lid_amount=0.0, lid_edge=0.0, lid_light=0.0, arch=0.3, inner_light=0.0, under=0.0, blush=0.35, cords=1.0, contour=0.62, neck=0.45, jaw_shadow=0.85, hollow=0.3, cheek_light=0.5, tones=0.0,
            # nose, mouth, brows and stubble are drawn (drawn_face): the plain ones stay out
            nose=0.0, ridge_light=0.2, wing_line=0.0, far=0.55, fold=0.0, tuck=0.0, lip_amount=0.0, slit=0.55, brow_shade=0.0, brow_hair=0.0, crease=0.0, shine=0.0, nostril_dark=0.0, nostril=0.7, beard_hairs=24000,
            liner=0.6, liner_low=0.25, wing=0.0, eye_turn=0.85, eye_corner=0.28, eye_shade=0.85, eye_far=0.45, white="a8988f", brow="2a1d16", iris="2f2d2d", iris_in="605a57", iris_size=0.385, ear=0.4, glint=(-0.01, 0.06), lash_length=0.6, lash_long=0.7, lashes=26, lash_width=0.8)

FIT = dict(turn=(0.027, -0.15), leave=("head-scale-horiz-incr", "head-angle-out", "head-round", "head-square", "l-ear-wing-incr"))


def BASE(v):
    from .men import narrow
    return narrow(v, 0.008)


SHOULDERS = [((0.115, -0.024, -0.020), 0.050, (0, -0.018, 0))]        # the neck stands clear of them
MANNER = dict(stand="easy", weight=1, talk="wide", lean="edges", hand="R", wave="big", laugh="big", walk=dict(speed=1.35, cycle=1.14, wide=0.060, out=8, hip=0.8, swing=20, bob=0.017), sit="forward", lounge="laced", tilt=4, belly=0.135, knees=0.09, lap=0.110, loose=0.022, ease=0.8)

FACE_TWEAK = {"*eyeBlink": -0.20, "nose-point-width-decr": 0.25, "nose-width2-decr": 0.35, "nose-width3-decr": 0.15, "nose-flaring-decr": 0.25, "mouth-scale-horiz-decr": 0.20}
SCULPT = []
BODY_TWEAK = {"l-ear-shape-round": 0.8}
HAIRLINE = [(0, 62), (20, 64), (35, 59), (50, 45), (62, 20), (71, -6), (78, -26), (88, -24), (95, 4), (110, 6), (122, -24), (150, -58), (180, -64)]
HAIR = dict(scalp="33241a", rough=0.6, feather=0.010, scalp_cover=0.9, bare_ears=1.0, strands=dict(contrast=1.45))


UP, FALL = (.010, .024, .030, .030, .028), (.020, .018, .012, .007, .005)
LOCKS = [   # over the portrait: points (its pixels), height above the skin along the lock, how many strips, how far they spread, strip width
    # from the whorl over the top to his right, the tips flicking out
    ([(505, 186), (500, 162), (478, 146), (448, 138), (418, 136), (392, 133)], UP, 4, .0065, .0038),
    ([(500, 186), (468, 160), (430, 147), (390, 147), (350, 157), (318, 168), (294, 184), (276, 202)], UP, 6, .0078, .0042),
    ([(490, 180), (450, 155), (400, 139), (360, 140), (331, 148), (314, 141)], UP, 6, .0065, .0042),
    ([(482, 172), (440, 160), (395, 156), (350, 163), (310, 160), (287, 148)], UP, 6, .0078, .0042),
    ([(472, 186), (430, 172), (385, 176), (340, 177), (304, 172), (272, 182)], UP, 6, .0078, .0042),
    ([(452, 200), (425, 182), (390, 180), (350, 194), (312, 200), (281, 189), (262, 194)], UP, 6, .0078, .0042),
    ([(442, 206), (410, 189), (370, 192), (335, 208), (300, 221), (268, 217), (238, 213)], UP, 6, .0078, .0042),
    ([(432, 212), (400, 195), (370, 201), (340, 220), (306, 233), (275, 226), (254, 212)], UP, 5, .0078, .0038),
    ([(426, 215), (395, 200), (368, 212), (345, 235), (310, 247), (275, 240), (258, 222)], UP, 5, .0078, .0038),
    ([(420, 218), (390, 204), (365, 221), (345, 245), (315, 262), (280, 262), (246, 253), (228, 242)], UP, 5, .0078, .0038),
    ([(410, 221), (381, 211), (362, 229), (345, 255), (320, 272), (288, 276), (256, 268)], (.014, .022, .020, .020, .022, .024), 7, .0105, .0034),
    ([(400, 224), (378, 216), (362, 236), (350, 262), (330, 283), (303, 292), (274, 292)], (.012, .018, .016, .014, .018, .022), 6, .0088, .0032),
    # let fall on the forehead
    ([(402, 207), (378, 219), (370, 245), (378, 268), (392, 280), (404, 281)], FALL, 3, .0026, .0028),
    ([(390, 210), (368, 225), (364, 250), (371, 275), (386, 295)], FALL, 3, .0026, .0026),
    ([(376, 222), (362, 245), (349, 275), (330, 298)], FALL, 3, .0039, .0028),
    ([(450, 158), (468, 178), (478, 205), (476, 232), (462, 253)], FALL, 3, .0029, .0030),
    ([(470, 192), (483, 215), (488, 240), (482, 264), (470, 282)], FALL, 3, .0023, .0026),
    # the curl in the middle and what breaks away to his left
    ([(418, 134), (430, 150), (440, 172), (438, 194), (427, 214), (421, 224)], (.030, .030, .026, .020, .012), 7, .0070, .0032),
    ([(424, 134), (446, 156), (456, 180), (456, 206), (450, 222)], (.030, .028, .024, .016, .010), 6, .0070, .0032),
    ([(438, 140), (466, 160), (482, 186), (486, 206)], (.028, .026, .020, .012), 6, .0088, .0032),
    ([(502, 194), (482, 206), (493, 228), (516, 243), (540, 250), (554, 264)], (.013, .023, .021, .019, .019), 7, .0088, .0032),
    ([(506, 194), (520, 214), (536, 235), (549, 256), (556, 278)], (.013, .023, .022, .021), 7, .0105, .0032),
    ([(510, 188), (540, 195), (561, 215), (572, 233), (594, 228)], (.013, .025, .027, .029), 6, .0088, .0032),
    ([(512, 185), (540, 181), (562, 197), (576, 217)], (.013, .027, .029, .031), 6, .0070, .0029),
    ([(514, 190), (544, 205), (562, 235), (572, 262), (579, 288), (587, 299)], (.013, .023, .023, .022, .023), 6, .0105, .0032),
    ([(500, 206), (511, 236), (525, 266), (541, 292), (550, 318)], (.011, .019, .017, .015), 6, .0088, .0029),
    # his right side, hanging over the temple
    ([(352, 232), (316, 256), (285, 260), (256, 266), (240, 282)], (.018, .020, .022, .024), 6, .0088, .0032),
    ([(330, 262), (300, 276), (272, 284), (244, 302)], (.012, .016, .018, .020), 6, .0088, .0032),
    ([(324, 276), (296, 292), (272, 310), (254, 328)], (.010, .014, .016, .018), 6, .0088, .0032),
    ([(320, 290), (299, 312), (283, 336), (268, 362)], (.008, .011, .013, .014), 6, .0088, .0029),
    ([(317, 302), (305, 330), (298, 356), (290, 382)], (.006, .009, .010, .011), 6, .0070, .0029),
    # single hairs against the light
    ([(420, 142), (426, 126), (414, 114)], .032, 1, .001, .0018), ([(374, 146), (362, 130), (346, 138)], .032, 1, .001, .0018),
    ([(508, 182), (511, 160), (500, 138)], .024, 2, .002, .0022), ([(512, 182), (530, 172), (550, 169)], .022, 2, .002, .0022), ([(310, 166), (282, 164), (272, 180)], .032, 1, .001, .0018)]


def hair(head):
    """Tousled dark blond: from a whorl on his left it is pushed over to his right and forward; short, darker sides."""
    import numpy as np
    from . import hair as H, tresses as T
    from .crop import crop, loose
    K = crop(head, HAIRLINE, ("6a5241", "5a4536", "987a5b", "ceae88"), whorl=(0.040, 0.030), lean=(-1.0, 0.0, 0.35), top=(0.058, 0.088), sides=(0.018, 0.032), back=0.9, volume=0.019,
             flank=0.005, front=0.008, kick=0.008, tousle=0.24, turn=0.6, forehead=0.0, lift=0.45, seed=5, gap=0.0125, width=0.0105, singles=110, rootdark=0.80, nape=0.060, cover=70)
    tufts = [(p, h, n if n < 3 else max(3, round(n * 0.85)), s, w if n < 3 else w * 1.75) for p, h, n, s, w in LOCKS if h is not FALL]          # broad strips: their strands show, not their edges
    T.drawn(K, tufts, (H.linear("473428"), H.linear("947656"), H.linear("cbaa84"), H.linear("ecd5b4"), 0.42), np.random.default_rng(4), long=0.062, step=0.0062, wave=0.0055, start=-0.06, hollow=0.62, tips=0.85, close=0.95, length=(0.78, 1.0), flick=0.013)
    loose(K, LOCKS, H.linear("b08e68"), H.linear("e2c69f"), np.random.default_rng(9), 3)
    hair = K.part(); hair["least"] = np.full(len(hair["v"]), 0.34)          # light finds its way in, also round the whorl
    return hair


BROWS = (([(419, 313), (425, 304.6), (434, 299.6), (444, 298), (456, 296.6), (468, 294.6), (478, 293), (488, 296), (498, 299.6), (510, 306.6)], [(421, 321.4), (430, 317.4), (440, 313.8), (450, 311.2), (460, 308.8), (471, 305.6), (481, 304), (491, 303.6), (500, 304.6), (511, 307.6)]),
         ([(385, 318), (378, 317.4), (368, 317.6), (358, 319.8), (347, 323), (336, 326.8), (327, 331.6), (320, 338), (314, 348)], [(384, 332), (376, 330.4), (368, 331.6), (359, 333.6), (349, 336), (339, 338.8), (330, 342), (322, 347), (314, 357)]))


def drawn_face(rng, tint=(1, 1, 1), lips=(1, 1, 1), shade=1.0, tash=1.0, tuft=1.0, lines=1.0, brows=None, brow=("231813", "2a1d17")):
    """His face as strokes over the portrait (its pixels), read off it by eye. His left is the viewer's right; the light comes from there.
    The player's is drawn with the same strokes on another face: tint, lips: what skin and lips are multiplied by; shade: how deep the
    side away from the light is; tash, tuft: how much of the moustache and of the hair under the lip; lines: how deep the folds
    under the eyes and beside the mouth; brows: (upper, lower line) of the near and the far one."""
    from .men import Drawing, seen
    import numpy as np
    D = Drawing(); near, far = brows or BROWS; lip = None
    C = lambda h: np.minimum(1, seen(h) * (lip or tint)); hair = lambda h: np.minimum(1, seen(h))
    # what the light does: the far side of the nose and the socket beside it in shadow, soft planes on the near side
    D.fill([(384, 334), (391, 336), (396, 343), (398, 352), (399, 362), (402, 371), (404, 379), (402, 387), (399, 395), (396, 401), (392, 398), (389, 388), (388, 376), (388, 364), (389, 354), (386, 346), (380, 340)], C("604439"), 2.6, 0.74 * shade)
    D.fill([(362, 338), (374, 335), (386, 333), (395, 340), (397, 350), (391, 350), (384, 344), (374, 341)], C("4c342c"), 2.6, 0.70 * shade)
    D.fill([(424, 336), (430, 323), (440, 318), (452, 315), (447, 321), (441, 329), (434, 337), (427, 343)], C("7a5143"), 3.5, 0.62)
    D.fill([(424, 346), (430, 356), (437, 370), (440, 380), (430, 384), (423, 376), (420, 360)], C("9a6852"), 5, 0.55)
    D.fill([(434, 384), (442, 388), (448, 395), (449, 404), (443, 402), (438, 394)], C("8d5d4b"), 3, 0.60)
    D.fill([(424, 397), (431, 399), (428, 403), (422, 408), (418, 404)], C("8e5e4d"), 2.2, 0.55)
    D.fill([(312, 344), (322, 352), (330, 368), (322, 384), (314, 372)], C("6a4a42"), 6, 0.45 * shade)
    D.line([(408, 328), (409, 336), (409, 344)], C("d0ad96"), 7, 2.5, 0.75)
    D.line([(411, 345), (413, 362), (415, 380)], C("b98670"), 9, 4, 0.55)
    D.fill([(408, 388), (417, 386), (425, 391), (423, 399), (413, 401), (406, 397)], C("c08d77"), 4, 0.55)
    D.fill([(468, 372), (486, 368), (500, 378), (496, 392), (478, 396), (464, 386)], C("c49480"), 8, 0.55)
    D.fill([(452, 380), (460, 390), (470, 400), (462, 404), (454, 396)], C("bd9179"), 4, 0.5)
    D.fill([(424, 268), (440, 262), (455, 268), (452, 284), (436, 291), (424, 284)], C("cba68f"), 7, 0.5)
    D.line([(372, 268), (400, 276), (440, 272), (480, 262)], C("8f6350"), 1.2, 1.2, 0.30 * lines)
    D.fill([(300, 270), (322, 262), (338, 280), (334, 312), (318, 334), (304, 320)], C("74503f"), 11, 0.55 * shade)
    D.fill([(312, 392), (328, 400), (346, 424), (358, 452), (348, 470), (330, 440), (316, 410)], C("7a5648"), 9, 0.45 * shade)
    D.fill([(498, 262), (520, 270), (536, 300), (540, 340), (520, 330), (506, 296)], C("8b5f4d"), 10, 0.45)
    D.fill([(522, 372), (540, 366), (552, 392), (546, 420), (528, 410)], C("8a6151"), 9, 0.40)
    # the near eye
    D.fill([(437, 339), (446, 327), (460, 321), (476, 320), (492, 324), (500, 328), (484, 328), (468, 325.5), (454, 329), (445, 335)], C("a67866"), 1.2, 0.80)
    D.fill([(463, 321.5), (470, 320.8), (476, 321.5), (475, 324.5), (466, 324.8)], C("cfae99"), 1.0, 0.6)
    D.line([(439, 333), (445, 326.5), (452, 322.8), (461, 320.4), (471, 319.7), (481, 320), (489, 322.2), (496, 325.8), (502, 329)], C("3d2018"), [0.4, 1.1, 1.4, 1.5, 1.4, 1.5, 1.8, 1.4, 0.3], 0.45, 0.92)
    D.line([(445, 345.5), (454, 349.3), (464, 350.6), (475, 350.2), (485, 347.6), (494, 342.5)], C("7b4b3d"), 2.6, 1.5, 0.75 * lines)
    D.fill([(444, 343), (456, 342), (470, 342), (484, 339), (492, 337), (488, 343), (474, 347.5), (458, 347.5)], C("a57160"), 1.6, 0.55)
    D.line([(437, 343.6), (446, 340.4), (458, 339.6), (470, 339.4), (482, 336.4), (493, 332)], C("c79f8d"), 1.5, 0.6, 0.75)
    D.fill([(431, 338), (434, 340), (436, 344), (434, 348), (431, 346), (429, 341)], C("d6b5a0"), 1.6, 0.75)
    D.line([(436, 343.5), (440, 340), (444, 336.5)], C("40201a"), [0.6, 1.6, 2.2], 0.5, 0.85)
    D.line([(440, 341.2), (447, 341.6)], C("6b342b"), 1.0, 0.6, 0.6)
    # the far eye, in half shadow
    D.fill([(334, 362), (342, 355), (352, 350), (364, 346.5), (375, 347.5), (384, 352), (372, 350.5), (358, 351), (346, 356), (337, 364)], C("9a6f60"), 1.2, 0.80)
    D.fill([(354, 349.6), (361, 347.8), (364, 349), (358, 351)], C("cfb09d"), 1.0, 0.65)
    D.line([(330, 368), (335, 360), (343, 353.4), (352, 349), (361, 345.6), (370, 345.2), (378, 347), (386, 352)], C("3c1f19"), [0.4, 1.2, 1.4, 1.5, 1.4, 1.2, 1.0, 0.3], 0.45, 0.92)
    D.line([(336, 374), (341, 379), (350, 380.4), (359, 378.4), (368, 374.2), (377, 367.4), (385, 361)], C("70443a"), 2.4, 1.5, 0.75 * lines)
    D.fill([(340, 372), (352, 370), (366, 366), (378, 361), (374, 367), (362, 374), (349, 377)], C("97675a"), 1.6, 0.5)
    D.line([(388, 356), (380, 360), (370, 364.4), (358, 367.4), (346, 370)], C("bb9484"), 1.4, 0.6, 0.6)
    # nose: wings, openings, the shadow it throws
    D.fill([(389, 418), (395, 421), (404, 423), (414, 421), (421, 419), (416, 426), (406, 430), (394, 430), (387, 427)], C("573a30"), 1.8, 0.85 * shade)
    D.fill([(390, 399), (396, 397), (403, 403), (411, 408), (420, 414), (422, 419), (412, 421), (400, 420), (393, 415), (390, 407)], C("664840"), 1.8, 0.75 * shade)
    D.fill([(413, 412), (420, 409), (425, 412), (424, 417), (417, 418)], C("7c5548"), 1.6, 0.7 * shade)
    D.line([(431, 382), (440, 385), (447, 391.5), (450.8, 399), (450.4, 406), (446, 410.6), (439, 413.4)], C("5b3a30"), [0.3, 1.2, 1.8, 2.2, 2.4, 2.0, 0.6], 0.7, 0.80)
    D.line([(452, 396), (454, 402), (453, 409), (448, 413.5)], C("a0715d"), 3.5, 2.0, 0.6)
    D.line([(391, 398), (389.4, 405), (390.6, 412.6), (396, 418.6), (404, 421.6)], C("3a2521"), 1.5, 0.6, 0.75)
    D.line([(429, 409.6), (437, 408.6), (444, 407.4)], C("bd8c7a"), 2.0, 1.0, 0.7)
    D.fill([(424.2, 411), (426, 407), (430, 403.6), (435, 402.2), (439.6, 402.8), (442.6, 405.6), (437, 406.9), (431, 407.2), (427.4, 409.6)], C("241210"), 0.8, 0.94)
    D.fill([(397.6, 415), (399.4, 411.6), (403, 410), (407, 411.2), (411.4, 415), (407, 416.4), (401.6, 416.6)], C("211110"), 0.8, 0.92)
    D.fill([(414.6, 393.4), (417.6, 392.4), (420, 394.4), (418.4, 397), (415.2, 396.6)], C("ead2c0"), 0.9, 0.75)
    D.line([(397.4, 386), (396.8, 394), (396, 401)], C("8c6c68"), 1.6, 1.2, 0.5)
    # the folds of his smile, deeper on the side it goes up
    D.fill([(504, 408), (516, 414), (522, 432), (518, 452), (511, 446), (510, 428)], C("93654f"), 4.5, 0.50)
    D.line([(468, 404), (480, 407.4), (490, 411), (498, 416.4), (503.4, 422.6), (505.6, 431), (505, 442)], C("66392b"), [0.2, 0.8, 1.6, 2.1, 1.9, 1.3, 0.2], 1.1, 0.62 * lines)
    D.line([(470, 407.5), (484, 411), (494, 416.6), (500, 423)], C("c39a83"), 3.2, 1.8, 0.6)
    D.line([(385, 420), (377, 430), (370, 440), (366, 450), (366, 462)], C("6c4539"), [0.2, 1.2, 1.6, 1.6, 0.3], 1.4, 0.45 * lines)
    # mouth
    D.fill([(396, 474), (412, 479), (434, 475), (452, 467), (456, 472), (436, 484), (412, 486), (398, 481)], C("8a614c"), 4.0, 0.45)
    D.line([(386, 459), (398, 449), (411, 440.6), (421, 441), (428, 441), (439, 434.6), (452, 433.4), (468, 434.6), (480, 435.4)], C("c69b85"), 2.6, 1.0, 0.65)
    D.line([(421, 420), (421, 430), (420, 438)], C("8f6552"), 4, 2.4, 0.4)
    lip = tuple(np.multiply(tint, lips))
    D.fill([(388, 462), (396, 455.6), (404, 449.6), (410, 445.4), (415, 443.4), (421, 443.8), (428, 443.2), (434, 440), (441, 437), (450, 436.4), (460, 437.2), (470, 438.2), (479, 438.6), (476, 443), (462, 446.4), (450, 448.4), (440, 451), (428, 454.6), (416, 457.4), (405, 461.4), (396, 464)], C("824d48"), 0.8, 0.94)
    D.fill([(388, 462), (396, 455.6), (404, 449.6), (412, 445), (418, 444), (418, 456), (406, 461), (396, 464)], C("5f3734"), 3.0, 0.55 * shade)
    D.fill([(432, 442), (441, 438.6), (452, 438), (464, 439), (458, 443), (446, 445), (434, 448)], C("94605a"), 2.0, 0.5)
    D.fill([(397, 464.6), (406, 461.4), (417, 457.8), (430, 454.8), (442, 451.4), (452, 449), (462, 447.4), (471, 445.4), (478, 443), (472, 449), (464, 454.4), (455, 459.6), (445, 464.4), (434, 468.4), (422, 470.8), (411, 470.6), (403, 468)], C("965a52"), 0.9, 0.94)
    D.fill([(402, 465.6), (411, 461), (422, 459), (424, 468), (414, 470), (406, 469)], C("7a413e"), 2.6, 0.55 * shade)
    D.fill([(430, 457), (444, 453), (458, 450), (464, 451), (452, 459), (438, 465), (430, 465)], C("a86d62"), 2.4, 0.55)
    D.fill([(439.6, 459.8), (444, 456.6), (449, 453.8), (452.4, 454.4), (450, 457.2), (445, 459.8)], C("d6a99e"), 0.9, 0.75)
    for a, b in (((431, 458.6), (433, 463)), ((435, 460.6), (436, 463.6)), ((455, 451.4), (457, 454)), ((459, 450.2), (460.6, 452.6))):
        D.line([a, b], C("c98f87"), 0.9, 0.5, 0.6)
    lip = None
    D.line([(404, 471.6), (414, 473), (426, 472.4), (438, 469.4), (450, 464.6)], C("b98a72"), 1.8, 1.0, 0.5)
    D.fill([(484, 438), (490, 432), (497, 429.6), (500, 433), (494, 438), (487, 441)], C("5d3c2f"), 2.2, 0.60 * lines)
    D.fill([(374, 462), (382, 459), (386, 463), (382, 467), (375, 466)], C("4a2e27"), 2.0, 0.60 * lines)
    D.line([(379, 462.6), (387, 464), (396, 464.2), (405, 461), (417, 457.2), (430, 453.9), (441, 450.4), (452, 447.6), (463, 445.6), (473, 443.2), (481, 440.4), (487, 437), (491.4, 433.6)], C("270f0e"), [0.4, 2.4, 3.0, 1.9, 1.5, 1.5, 1.6, 1.6, 1.6, 1.7, 2.3, 2.2, 0.4], 0.55, 0.95)
    # moustache and the tuft under the lip: hairs, on a hint of shadow
    D.fill([(430, 420), (446, 417), (466, 417), (486, 421), (497, 428), (490, 433), (470, 430), (450, 429), (434, 429)], C("86634c"), 3.2, 0.38 * tash)
    D.fill([(414, 424), (402, 430), (390, 436), (376, 446), (368, 456), (374, 462), (386, 454), (400, 444), (412, 436)], C("644a38"), 3.4, 0.34 * tash)
    dark, mid = hair("3a271c"), hair("57402f")
    D.band([(427, 418), (440, 416), (458, 415.4), (476, 416.6), (490, 420.6), (499, 429)], [(427, 429), (440, 430.6), (456, 431), (472, 432.4), (485, 433.4), (496, 436)], round(330 * tash), mid, lambda t, s: (0.35 + 0.65 * t, 0.85 - 0.5 * t), rng, (5, 10), 0.62, (0.35, 0.80), 0.05)
    D.band([(417, 423), (404, 428), (392, 434), (380, 441), (371, 448), (366, 455)], [(414, 436), (404, 441.6), (393, 448), (384, 454), (377, 460), (371, 465)], round(300 * tash), hair("46301f"), lambda t, s: (-0.55 - 0.35 * t + 0.4 * t * t, 0.75), rng, (5, 10), 0.60, (0.30, 0.72), 0.06)
    D.fill([(424, 474), (437, 471), (450, 473), (447, 484), (438, 491), (429, 486)], C("6b4c3a"), 4.5, 0.42 * tuft)
    D.band([(419, 475), (430, 472), (443, 471), (458, 470)], [(423, 490), (433, 494), (444, 493), (453, 484)], round(120 * tuft), dark, lambda t, s: (-0.35 + 0.9 * t, 1.0), rng, (5, 9), 0.65, (0.35, 0.8), 0.05)
    # brows: a soft shadow and hairs, standing at the start, lying down along the arch, hanging at the tail
    for (top, low), out in ((near, 1), (far, -1)):
        up, down = curve_(top, 40), curve_(low, 40); t = np.linspace(0, 1, 40)[:, None]; core = slice(6, 38)
        D.fill(np.concatenate([(up * 0.72 + down * 0.28)[core], (up * 0.30 + down * 0.70)[core][::-1]])[::3], hair(brow[1]), 2.6, 0.64)
        go = (lambda t, s: (0.35 + 0.9 * min(1, t * 2.2), -1.15 + 1.35 * min(1, t * 1.9) + 0.45 * t * s)) if out > 0 else (lambda t, s: (-0.25 - 0.9 * min(1, t * 2.2), -1.15 + 1.4 * min(1, t * 1.6) + 0.5 * t))
        D.band(top, low, 510, hair(brow[0]), go, rng, (6, 12), 0.62, (0.5, 0.95), 0.02, 0.10)
    # lower lashes
    line = curve_([(452, 340.6), (464, 340), (475, 338.6), (486, 335.4), (493, 332)], 30); D.hairs(line + rng.normal(0, 0.3, line.shape), line + np.stack([np.linspace(-0.4, 3.4, 30), np.linspace(2.6, 4.4, 30)], 1) * rng.uniform(0.6, 1.1, (30, 1)), C("2c1611"), 0.5, 0.65, -0.1)
    line = curve_([(334, 372), (344, 371), (356, 368.6), (368, 365)], 24); D.hairs(line + rng.normal(0, 0.3, line.shape), line + np.stack([np.linspace(-3.0, 0.4, 24), np.linspace(4.0, 2.6, 24)], 1) * rng.uniform(0.6, 1.1, (24, 1)), C("2c1611"), 0.5, 0.6, 0.1)
    return D


def curve_(pts, n):
    from .men import curve
    return curve(pts, n)


def beard(T, q, see, rng):
    """Where his stubble grows (0..1), drawn over the near side of the portrait and folded onto both; past its outline it fades down the neck."""
    from .men import Drawing
    import numpy as np
    from .paint import smooth
    from .skin import ear_shells
    B = Drawing(); one = (1, 1, 1)
    B.fill([(536, 384), (549, 380), (560, 384), (566, 440), (562, 480), (540, 510), (500, 545), (440, 565), (400, 550), (418, 520), (444, 500), (470, 495), (488, 482), (498, 462), (508, 448), (520, 440), (532, 418)], one, 7, 0.62)
    B.fill([(548, 420), (566, 440), (562, 482), (538, 514), (500, 545), (440, 565), (410, 552), (440, 536), (480, 524), (512, 500), (534, 474)], one, 8, 0.75)
    B.fill([(540, 322), (553, 318), (562, 350), (564, 392), (548, 398), (543, 360)], one, 4, 0.72)
    p = T.p; lip = T.lines["lip-low"][0]; shell = ear_shells(T); ahead = p[shell > 0.3][:, 2].max() - 0.008
    a = B.onto(q)[1] * smooth(-0.40, -0.10, see) * smooth(ahead - 0.004, ahead + 0.010, p[..., 2]) * smooth(lip[1] - 0.075, lip[1] - 0.045, p[..., 1])
    under = smooth(lip[1] - 0.082, lip[1] - 0.046, p[..., 1]) * smooth(-0.005, 0.03, p[..., 2]) * smooth(lip[1] - 0.020, lip[1] - 0.034, p[..., 1]) * (1 - smooth(-0.40, -0.10, see))
    return np.maximum(a, 0.85 * under) * T.c.on * (1 - shell)


def RETOUCH(T, body, like, im):
    """The plain face, and over it his own: stubble hair by hair, then the drawing (P.DRAWN: what drawn_face is told)."""
    import numpy as np
    from .men import places, seen
    from .paint import mix, noise, smooth
    from .skin import ear_shells
    rng = np.random.default_rng(11); q, see, q2, see2 = places(T, like); left = T.c.at[..., 0] >= 0
    ql, sl = np.where(left[..., None], q, q2), np.where(left, see, see2); b = beard(T, ql, sl, rng)
    look = body.P.SKIN; im = mix(im, seen("6f4f3d"), look.get("beard_base", 0.34) * b * (0.9 + 0.2 * noise(T.c.at, 0.008, 5, 2)))
    P0 = T.c.at; w = np.nonzero(b > 0.05); area = np.linalg.norm(np.cross(np.gradient(P0, axis=1)[w], np.gradient(P0, axis=0)[w]), axis=1).clip(0, 1e-7); n = body.P.SKIN["beard_hairs"]
    p = b[w] ** 1.2 * area; k = rng.choice(len(w[0]), n, p=p / p.sum()); a = P0[w][k]; x = np.abs(a[:, 0]); out = np.sign(a[:, 0]) * smooth(0.0, 0.03, x)
    go = np.stack([out * 0.55, np.full(n, -1.0), np.full(n, -0.25)], 1) + rng.normal(0, 0.16, (n, 3)); go /= np.linalg.norm(go, axis=1, keepdims=True); long = rng.uniform(0.0032, 0.0065, n)[:, None]
    hairs = T.strokes(a, a + go * long, rng.uniform(0.7, 1.5, n), rng.uniform(0.35, 1.0, n) * np.clip(b[w][k] * 1.3, 0.35, 1), by="at", bend=rng.uniform(-0.12, 0.12, n))
    im = mix(im, seen(look.get("beard", "2c1d14")), look.get("beard_dark", 0.92) * hairs)
    im = mix(im, seen(look.get("ear_tone", "bd8a73")), 0.60 * ear_shells(T))
    D = drawn_face(rng, **getattr(body.P, "DRAWN", {})); own = smooth(0.08, 0.28, see); front = T.p[..., 2] > 0.02
    for at, k in ((q2, (1 - own) * smooth(0.08, 0.28, see2) * front), (q, own * front)):
        c, a = D.onto(at, k); im = im * (1 - a[..., None]) + c * a[..., None]
    return im


def outfit(b, stage, dresser, shirt, tee, denim, light, stitch, shoe, shoe_colours, cuff=1.52, watch=False, scoop=0.022, seed=2, button="6e6452"):
    """A tee under an open shirt with a collar and turned-up sleeves, jeans, shoes. (The player dresses the same way.)"""
    import numpy as np
    from . import clothes as C, folds as F, wardrobe as W
    from .shoes import shaft, shoes
    m = C.Measures(b); hip = m.hip
    pair, sole, leather = shoes(b, shoe, *shoe_colours)
    D = dresser(sole)
    waist, hem, tee_hem, shirt_hem = hip + 0.075, 0.105 if shoe == "sneaker" else 0.095, hip - 0.030, hip - 0.075
    j = C.jeans(b, waist, hem, ease=(0.009, 0.013, 0.016), smooth=14).fine(0.0095, C.leg_cut(0.028)); y = j.rest[:, 1]
    jd = D.drape(j, "jeans", 0.05 * W.smooth(waist - 0.05, waist - 0.02, y) + 0.015 * W.smooth(hem + 0.05, hem + 0.01, y), thick=0.006 + 0.006 * W.smooth(0.17, 0.10, y), bend=0.07, cling=1.5)
    if shoe == "boot":                               # the hem falls clear of the shaft, however the ankle bends
        jd = D.outside(j, jd, pair)
    line = dict(drop=0.004, scoop=scoop)
    t = C.top(b, tee_hem, 0.35, ease=0.011, sleeve_ease=0.006, smooth=24, fall=0.8, **line).fine(0.0095, C.cloth_cut(body=0.03, girth=0.04))
    td = D.drape(t, "tee", 0.3 * np.clip(1 - C.neck_line(m, t.rest, **line) / 0.02, 0, 1) * (t.arm < 0.5) + 0.03 * (t.arm > 0.5), thick=0.006 + C.lap(t, j, 0.006), bend=0.03, cling=2.0)
    s = C.overshirt(b, shirt_hem, cuff, ease=0.019, sleeve_ease=0.017, smooth=26).fine(0.0095, C.cloth_cut(sleeve=0.20, body=0.05, girth=0.08))
    gap = np.abs(s.cut[:, 0]) - C.opening(m, s.cut); edge = (s.arm < 0.5) * (s.cut[:, 2] > m.neck[2]) * W.smooth(0.045, 0.030, gap)
    near = C.neck_line(m, s.rest, 0.004); sl = m.sleeve(s.rest)
    hold = 0.15 * np.clip(1 - near / 0.03, 0, 1) * (s.arm < 0.5) + 0.004 * W.smooth(cuff - 0.10, cuff - 0.03, sl) * (s.arm > 0.5)
    sd = D.drape(s, "shirt", hold, thick=0.0125 - 0.004 * W.smooth(0.4, 0.6, s.arm), bend=0.035 + 0.4 * edge, self_=0.008, cling=1.6)
    r = s.rest; sd = D.tuck(s, sd, where=0.90 * W.smooth(m.shoulder[1] - 0.34, m.shoulder[1] - 0.20, r[:, 1]) * W.smooth(0.50, 0.25, s.arm), off=None, poses=W.SEATS)     # sitting bowed, its chest does not fold over itself
    td = D.tuck(t, td, below=tee_hem + 0.10, off=0.010, soft=0.07, amount=0.75, poses=W.SEATS)          # sitting, its hem lies on the lap
    r = t.rest; high = W.smooth(m.shoulder[1] - 0.26, m.shoulder[1] - 0.18, r[:, 1])          # under the shirt's shoulders and chest it lies close, however the arms move
    td = D.tuck(t, td, where=0.9 * high * W.smooth(0.008, 0.040, np.abs(r[:, 0]) - C.opening(m, r)) * W.smooth(0.030, 0.060, C.neck_line(m, r, **line)), off=0.001)
    td = D.beneath(t, td, s, sd, gap=0.010); jd = D.beneath(j, jd, t, td); jp = D.finish(j, D.beneath(j, jd, s, sd), 6300, W.leg_panels, lines=W.trouser(m, waist, hem)[:2])
    im, nm = W.denim(b, jp, denim, waist, hem, fade=0.16, light=light, stitch=stitch, seed=seed)
    stage.add("jeans", jp, 0.85, rough=0.88, image=im, normal=nm)
    shown = lambda p, arm: (arm < 0.3) & (p[:, 2] > m.neck[2] - 0.02) & (np.abs(p[:, 0]) < C.opening(m, p) + 0.042 + 0.043 * W.smooth(m.shoulder[1] - 0.10, m.shoulder[1] - 0.20, p[:, 1])) | (C.neck_line(m, p, **line) < 0.030) | (C.neck_line(m, p, **line) < 0.05) & ((p[:, 2] < m.neck[2] - 0.01) | (np.abs(p[:, 0]) < C.opening(m, p) + 0.036)) | (p[:, 1] < shirt_hem + 0.05)
    tp = D.finish(t, td, 3500, W.top_panels, keep=shown, lines=[W.neckline(m, **line)], over=(s, sd))
    im, nm = W.tee(b, tp, tee, lambda p: C.neck_line(m, p, **line), draw=lambda S: F.torso(S, seed + 1, m.waist, m.shoulder[1] - 0.13, m.k, deep=0.0034, wide=0.014, drape=5))
    stage.add("tee", tp, 0.9, rough=0.95, image=im, normal=nm)
    stage.add("teeband", W.ribbed(W.neckband(D, tp, line, wide=0.017, proud=0.003), tee), 0.7, rough=0.95)
    turned = W.smooth(shirt_hem + 0.070, shirt_hem + 0.030, s.rest[:, 1]) * (s.arm < 0.5)       # sewn double, like the fronts
    sp = D.finish(s, sd, 8000, W.top_panels, even=6, stiff=np.maximum(edge, turned), thick=0.004, lines=W.shirt_edges(m, shirt_hem, cuff, lambda p: np.abs(p[:, 0]) - C.opening(m, p)))
    leaf = W.collar(D, sp); edge = D.seen(leaf, "stand")[0][6 * 60:7 * 60]
    im, nm = W.shirt_cloth(b, sp, shirt, shirt_hem, cuff, over=edge, draw=lambda S: (F.sleeves(S, seed + 5, deep=0.0058, wide=0.013, cuff=cuff, rings=3), F.shirt(S, seed + 7, m, m.k)))
    stage.add("shirt", sp, 0.85, rough=0.92, image=im, normal=nm)
    im, nm = W.swatch(shirt); turned = [0.5, 0.7, 0.85, 1, 1, 0.9, 0.6]
    stage.add("collar", W.merge([W.edged(leaf, 60, [0.4, 0.5, 0.6, 0.95, 1.10, 1.02, 1.16, 0.45, 0.4, 0.35]), *(W.edged(W.rolled(D, sp, k), 26, turned) for k in "LR")]), 0.8, rough=0.92, image=im, normal=nm, normal_scale=0.5)
    stage.add("buttons", W.buttons(D, sp, button), 0.6, rough=0.5)
    stage.add("shoes", W.merge([pair, shaft(b, hem, 0.002, "e4e0da" if shoe == "sneaker" else "8a8a8a")]), 0.8, **leather)
    if watch:
        stage.add("watch", W.watch(b), 0.5, rough=0.4)
    c = b.v[b.quads].mean(1); arm = m.arm(b.W)[b.quads].mean(1) > 0.5
    hidden = np.where(arm, m.sleeve(c) < cuff - 0.10, C.neck_line(m, b.v, **line)[b.quads].min(1) > 0.002) | (b.region == "feet")
    return hidden, sole, W.sink(m, C.neck_line(m, b.v, **line), cuff - 0.02)


def wear(b, stage, dresser):
    """Charcoal tee under an open olive overshirt, dark jeans, white sneakers, a leather-strap watch."""
    return outfit(b, stage, dresser, "4c4a3b", "3a3a42", "25262d", "4a4e5a", "3c3c44", "sneaker", ("d2cdc6", "c9c4bd", "dad6cf"), watch=True, scoop=0.036)
