"""Find bayonet lug angles (placed frame, degrees) whose lugs, pockets and entries keep clear of the
openings. Placed frame: USB-C 270, microSD 90, grille 180. Lug half width 5.4 deg, turn 20 deg."""
HALF, TURN, MARGIN = 5.4, 20, 2.0


def gap(a, b):
    return abs((a - b + 180) % 360 - 180)


def clear(center, half, opening, ohalf):
    return gap(center, opening) >= half + ohalf + MARGIN


best = []
import itertools
CANDS = range(0, 360, 5)
for combo, TURN in ((c, t) for c in itertools.combinations(CANDS, 3) for t in (20, -20)):
    if min(gap(combo[0], combo[1]), gap(combo[1], combo[2]), gap(combo[0], combo[2])) < 95:
        continue
    a = combo
    lugs = list(combo)
    ok = True
    worst = 999
    for L in lugs:
        e = (L + TURN) % 360
        pocket_c, pocket_h = (L + TURN / 2) % 360, abs(TURN) / 2 + HALF
        # the lug itself on the puck (z 6.8-8.2): microSD mouth (+-19 deg) and grille recess (+-13) overlap in z
        checks = [(L, HALF, 90, 19), (L, HALF, 180, 13),
                  # the entry runs the frame's full height: every frame opening
                  (e, HALF, 270, 12), (e, HALF, 180, 13), (e, HALF, 90, 13),
                  # the pocket (z 6.65-8.35): the grille and microSD openings reach down into it
                  (pocket_c, pocket_h, 180, 13), (pocket_c, pocket_h, 90, 13)]
        for c, h, o, oh in checks:
            g = gap(c, o) - h - oh
            worst = min(worst, g)
            if g < MARGIN:
                ok = False
    if ok:
        best.append((worst, TURN, lugs))
best.sort(reverse=True)
for w, TURN, lugs in best[:5]:
    print(f"turn {TURN}: lugs (placed) {lugs}, entries {[(l + TURN) % 360 for l in lugs]}, worst clearance {w:.1f} deg,"
          f" model angles {[(l + 90) % 360 for l in lugs]}")
