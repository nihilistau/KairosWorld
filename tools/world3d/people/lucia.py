"""Lucia: mid twenties, 1.66 m, long chestnut waves, freckles, gold hoops."""

HEIGHT = 1.66
HEAD = 0.224          # chin to crown
BODY = dict(gender="female", muscle=0.5, weight=0.48, height=0.5, proportions=0.75, race=(0.75, 0.1, 0.15), cup=0.55, firm=0.7)

SKIN = dict(bony=0.5, nail_long=1.1, nail_wide=0.9, skin="c9998a", light="d6a68c", warm="bd5b52", deep="74432f", lip="a94f52", lid="b57e66", white="c4b8b1",
            contour=0.60, far=0.12, cheek_light=0.8, cheek_shine=1.0, hollow=0.30, blush=0.55, blush_wide=1.15, blush_low=0.004, under=0.12, neck=0.45, fold=0.50, tuck=0.45,
            nose=0.30, wing_line=0.30, nostril=0.70, nostril_high=0.70, nostril_dark=0.82, nostril_tone="35170f", nostril_soft=0.25,
            lip_up=0.84, lip_low=1.0, wet=1.0, wet_wide=1.15, gloss=0.36, wet_up=0.4, lip_ends=0.4, slit=0.85, slit_along=(0.65, 0.80, 0.70, 0.30),
            lid_amount=0.25, lid_light=0.55, crease=0.55, crease_soft=1.0, inner_light=0.95, brow="241713", brow_edge=2.2, brow_shade=0.82,
            iris="35312a", iris_in="575140", eye_shade=0.7, eye_far=0.55, iris_size=0.42, ear=0.5, glint=(-0.03, 0.12), liner=1.5, liner_low=0.6, freckles=600, freckle="9a5845", lash_length=1.0, lash_width=1.9, lashes=22, lashes_low=15, lash_long=1.05)

MANNER = dict(stand="hold", weight=1, hand="R", wave="lively", laugh="soft", walk=dict(speed=1.22, cycle=1.02, wide=0.042, out=4, hip=1.15, swing=24, bob=0.018), talk="both", lean="hug", sit="side", lounge="ankles", tilt=4, nod=-1, belly=0.135, loose=0.004, ease=0.85)

FACE_TWEAK = {"nose-flaring-incr": -0.35, "nose-point-width-decr": 0.15, "*eyeBlink": 0.10, "*cheekSquint": 0.25, "nose-width3-decr": 0.10, "mouth-lowerlip-height-decr": 0.18}
SCULPT = [("mouth.L", (1, 0, 0), 8, (-0.4, 2.0, -0.6)), ("mouth.L", (14, 17, 0), 11, (0.3, 1.0, 1.4)), ("eye-out.L", (0, 0, 0), 8, (0.1, 0.8, 0))]      # a warmer smile: corners, cheeks, eyes
HAIRLINE = [(0, 72), (18, 72), (35, 65), (52, 42), (66, 15), (78, -12), (88, -8), (100, 6), (118, -22), (150, -62), (180, -72)]
HAIR = dict(scalp="1a1211", rough=0.70, feather=0.012, baby=900)
SIDES = {"R": [(0.12, 0.060), (0.10, 0.075), (0.075, 0.092), (0.027, 0.116), (-0.023, 0.134), (-0.074, 0.148), (-0.18, 0.146), (-0.25, 0.140), (-0.38, 0.125)],
         "L": [(0.12, 0.070), (0.10, 0.088), (0.075, 0.104), (0.043, 0.125), (-0.007, 0.142), (-0.058, 0.155), (-0.11, 0.165), (-0.17, 0.172), (-0.38, 0.150)], "ends": [(-0.36, -0.46), (-0.37, -0.48)]}


LOCKS = [   # over the portrait: points (its pixels), height above the skin along the lock, how many strips, how far they spread, strip width
    # her right: outline first, then inward
    ([(512, 204), (470, 184), (420, 184), (370, 200), (330, 235), (298, 282), (270, 328), (236, 368), (205, 402), (190, 440), (193, 490), (216, 535), (205, 578), (186, 618), (200, 660), (186, 705), (170, 752), (172, 795), (192, 815)], (.012, .022, .028, .030, .030, .030), 4, .0070, .0095),
    ([(510, 208), (460, 192), (400, 201), (350, 236), (314, 286), (288, 336), (258, 378), (228, 414), (208, 455), (213, 498), (236, 532), (240, 568), (215, 608), (205, 650), (220, 695), (216, 745), (204, 800), (200, 850), (214, 892), (228, 925)], (.012, .022, .028, .030, .030, .028), 5, .0080, .0105),
    ([(508, 210), (450, 200), (394, 216), (354, 256), (329, 306), (311, 356), (284, 400), (250, 432), (232, 472), (246, 516), (268, 556), (262, 602), (236, 648), (232, 696), (250, 746), (264, 800), (270, 850), (300, 892)], (.012, .022, .026, .026, .026, .024), 5, .0085, .0110),
    ([(500, 214), (430, 214), (362, 246), (328, 292), (315, 338), (296, 388), (278, 428), (262, 472), (264, 512), (290, 560), (293, 610), (270, 660), (264, 710), (275, 770), (252, 822), (262, 872)], (.012, .022, .024, .020, .022, .022), 5, .0085, .0110),
    ([(505, 212), (440, 208), (381, 224), (331, 264), (321, 310), (315, 350), (300, 392), (275, 424), (271, 460), (284, 503), (312, 542), (320, 590), (301, 645), (286, 700), (301, 750), (311, 800), (290, 850)], (.010, .018, .017, .016, .020, .024), 6, .0070, .0080),
    ([(500, 216), (430, 214), (364, 240), (326, 290), (312, 345), (296, 395), (294, 442), (319, 492), (346, 536), (366, 586), (361, 640), (346, 690), (351, 740), (346, 790), (322, 832)], (.010, .018, .015, .014, .020, .024), 7, .0080, .0085),
    # single hairs beside her right eye
    ([(470, 206), (402, 216), (360, 260), (347, 308), (342, 348), (333, 384), (314, 412)], (.010, .014, .010, .007, .007), 1, .001, .0022),
    ([(480, 208), (410, 214), (354, 250), (333, 300), (331, 345), (328, 376), (314, 404)], (.010, .014, .011, .008, .008), 2, .003, .0045),
    # flyaways at her right
    ([(420, 184), (350, 212), (310, 262), (268, 300), (222, 336), (206, 360), (208, 376)], (.024, .030, .032), 1, .001, .0030),
    ([(330, 235), (290, 330), (250, 368), (205, 384), (188, 402), (190, 420)], (.028, .032, .032), 1, .001, .0030),
    # her left
    ([(525, 207), (560, 222), (595, 256), (615, 302), (630, 350), (640, 400), (660, 440), (668, 488), (662, 532), (680, 580), (696, 626), (722, 660), (741, 692), (734, 722)], (.012, .020, .024, .026, .028), 4, .0065, .0095),
    ([(525, 211), (560, 232), (588, 276), (605, 330), (625, 386), (648, 430), (655, 476), (646, 522), (656, 566), (679, 606), (700, 646), (709, 692), (736, 745), (756, 762), (773, 754)], (.012, .020, .024, .026, .028), 4, .0075, .0100),
    ([(522, 214), (555, 245), (578, 296), (595, 350), (618, 400), (632, 450), (625, 500), (622, 545), (640, 590), (662, 625), (672, 670), (660, 715), (672, 755)], (.012, .018, .022, .026, .028), 5, .0085, .0110),
    ([(518, 216), (545, 250), (562, 306), (578, 360), (600, 406), (612, 456), (600, 506), (588, 550), (590, 600), (585, 650), (565, 700), (560, 750), (575, 800)], (.010, .016, .020, .024, .026, .022), 5, .0085, .0110),
    ([(515, 217), (538, 256), (555, 310), (570, 366), (592, 420), (598, 480), (580, 526), (550, 562), (538, 602), (550, 640), (538, 684), (518, 730), (495, 772), (490, 816), (476, 860), (452, 886)], (.010, .012, .014, .020, .024, .020), 5, .0080, .0105),
    ([(512, 218), (530, 256), (544, 310), (558, 364), (579, 410), (590, 460), (575, 502), (546, 532), (516, 566), (507, 602), (524, 640), (521, 682), (505, 726), (515, 776), (536, 816), (530, 860), (538, 892)], (.008, .010, .010, .012, .022, .020), 4, .0070, .0100),
    # the strands that rise from the parting and cover her left temple
    ([(507, 216), (526, 242), (541, 282), (553, 328), (563, 372), (578, 408), (590, 440)], (.006, .009, .010, .010, .012, .018), 5, .0070, .0090),
    ([(498, 221), (514, 245), (527, 282), (537, 322), (546, 362), (558, 398), (572, 430)], (.005, .007, .007, .007, .010, .015), 5, .0060, .0080),
    ([(488, 225), (504, 243), (517, 274), (526, 308), (533, 346), (543, 384)], (.004, .005, .005, .006, .008), 4, .0050, .0070),
    ([(478, 228), (495, 240), (508, 262), (517, 290), (524, 322)], (.003, .004, .004, .005), 3, .0040, .0050),
    ([(500, 224), (516, 256), (527, 306), (535, 355), (546, 394), (563, 420), (576, 452)], (.004, .005, .005, .005), 2, .0035, .0045),
    ([(555, 520), (510, 546), (477, 582), (456, 622), (455, 652), (470, 668)], (.022, .022, .018), 1, .002, .0030),
    ([(545, 528), (492, 566), (470, 612), (478, 652), (461, 702), (446, 750), (438, 800), (432, 832), (452, 856)], (.022, .020, .018), 2, .0050, .0050)]


def hair(head):
    """Chestnut waves past the chest, parted on her left, warm strands over dark ones."""
    import numpy as np
    from . import hair as H, tresses as T
    tones = (H.linear("201615"), H.linear("583b30"), H.linear("a5785c"), H.linear("b58c7e"), 0.40)
    K = T.long_hair(head, HAIRLINE, 0.024, SIDES, tones, seed=7, gap=0.034, back_end=(-0.36, -0.46), wave=(0.0125, 0.112), curl=0.0, tips=0.35, ears="L", below=(0.02, -0.08), count=4, width=0.0130, inner=0.75, spread=0.010, front_left=(97, 73), front_right=(62, 56), crown=0.019, strays=60, dim=(0.45, 0.72), step=0.0112, hollow=0.65, thread=0.0008, close=0.16, tip=0.22, open_=0.14, length=(0.88, 1.0), rim_wide=0.0034)
    T.drawn(K, LOCKS, (H.linear("2a1c19"), H.linear("6b4837"), H.linear("bb8a6a"), H.linear("c9a292"), 0.34), np.random.default_rng(5), long=0.095, step=0.0105, hollow=0.55, close=0.22, tip=0.25, loose=0.15, tips=0.3)
    return K.part()


def wear(b, stage, dresser):
    """Cream ribbed knit tucked into blue high-waisted jeans, white sneakers, gold hoops and a thin gold chain."""
    import numpy as np
    from .hair import linear
    from . import clothes as C, folds as F, wardrobe as W
    from .shoes import shaft, shoes
    m = C.Measures(b)
    sneakers, sole, leather = shoes(b, "sneaker", "d6d1ca", "cfcac2", "dcd8d1")
    D = dresser(sole)
    waist, hem = m.hip + 0.150, 0.100
    j = C.jeans(b, waist, hem, ease=(0.0055, 0.008, 0.013), smooth=12).fine(0.0085, C.leg_cut(0.032, waist=0.02)); y = j.rest[:, 1]
    jd = D.drape(j, "jeans", 0.05 * W.smooth(waist - 0.05, waist - 0.02, y) + 0.015 * W.smooth(hem + 0.05, hem + 0.01, y), thick=0.0055 + 0.004 * W.smooth(0.16, 0.10, y), bend=0.06, cling=1.5)
    jd = D.tuck(j, jd, above=waist - 0.075, off=0.0035, soft=0.06, amount=0.85)        # the waistband sits on her
    jp = D.finish(j, jd, 6800, W.leg_panels, lines=W.trouser(m, waist, hem))
    im, nm = W.denim(b, jp, "3f5877", waist, hem, fade=0.42, light="8ba0ba", stitch="b08a58")
    stage.add("jeans", jp, 0.85, rough=0.85, image=im, normal=nm)
    line = dict(drop=0.008, scoop=0.034)
    t = C.top(b, waist - 0.030, 1.97, ease=0.0095, sleeve_ease=(0.0060, 0.0055, 0.0065, 0.005), smooth=26, fall=0.30, **line)
    t.fine(0.0085, C.cloth_cut(sleeve=0.11, body=0.075, girth=0.035, cuff=0.10, hem=0.12, at=waist - 0.030))
    near = C.neck_line(m, t.rest, **line); torso = t.arm < 0.5; sl = m.sleeve(t.rest)
    hold = np.maximum(0.3 * np.clip(1 - near / 0.02, 0, 1), 0.4 * W.smooth(waist + 0.004, waist - 0.008, t.rest[:, 1])) * torso + 0.02 * W.smooth(1.80, 1.86, sl) * ~torso
    td = D.drape(t, "knit", hold, thick=0.0045 + 0.004 * W.smooth(waist + 0.03, waist + 0.01, t.rest[:, 1]) * torso, bend=0.03, self_=0.007, cling=1.5)
    td = D.tuck(t, td, where=W.smooth(0.034, 0.004, near) * torso, off=0.0010)            # and the neckline on her collarbones
    tp = D.finish(t, D.tuck(t, td, None, below=waist + 0.010, off=-0.008), 8500, W.top_panels, stiff=np.maximum(0.6 * torso * W.smooth(waist - 0.015, waist, t.rest[:, 1]) * W.smooth(waist + 0.05, waist + 0.02, t.rest[:, 1]), W.rounded(b, t.rest, t.arm)),
                  keep=lambda p, arm: (arm > 0.3) | (p[:, 1] > waist - 0.004 - 0.10 * p[:, 2]), lines=[W.neckline(m, **line), *W.cuffs(m, 1.97)])
    
    def folds(S):
        F.sleeves(S, 14, deep=0.0034, wide=0.012, cuff=1.78); F.torso(S, 3, m.waist + 0.045, m.shoulder[1] - 0.105, m.k, deep=0.0030, wide=0.014, drape=3, sides=0.0); F.gathers(S, 5, waist + 0.012, waist + 0.075, 0.13, deep=0.0032, n=13)
    im, nm = W.knit(b, tp, "ddd2c1", m=m, ribs=2, stitch=(0.0024, 0.0030), size=(1792, 1792), shade=0.26, neck=lambda p: C.neck_line(m, p, **line), tint="cdb9a4", draw=folds, relief=0.45)
    stage.add("knit", tp, 0.42, rough=0.95, image=im, normal=nm)
    stage.add("neckband", W.ribbed(W.neckband(D, tp, line, proud=0.0050), "d9cdba"), 0.7, rough=0.95)
    stage.add("sneakers", W.merge([sneakers, shaft(b, hem, 0.002, "e4e0da")]), 0.8, **leather)
    gold = [W.chain(b, 0.004, 0.020, r=0.0008), W.hoop(b, "L"), W.hoop(b, "R")]
    for c in gold:
        c["color"] = np.tile(linear("d9a94e"), (len(c["v"]), 1))
    gold.append(W.stud(jp, np.array([0.006, waist - 0.018, 0.2]), 0.0075, "a5753f"))
    stage.add("gold", W.merge(gold), 0.3, rough=0.28, metal=1.0)
    c = b.v[b.quads].mean(1); arm = m.arm(b.W)[b.quads].mean(1) > 0.5
    hidden = np.where(arm, m.sleeve(c) < 1.90, C.neck_line(m, b.v, **line)[b.quads].min(1) > 0.002) | (b.region == "feet")
    return hidden, sole, W.sink(m, C.neck_line(m, b.v, **line), 1.99)
