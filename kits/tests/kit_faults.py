# SPDX-License-Identifier: Apache-2.0
"""The planted faults of the three kits: name -> (the rules that must fire, how to draw it).

Exactly the named rules must fire, no others; an entry that names none is no fault.
Each fault is drawn at (x, y), a place left free by the example; the ones on a ball
use the ball of net n00.
A size is wrong by STEP, two steps of the grid, or by ROUND where the deck
allows for a round shape drawn with 64 points.
"""
import klayout.db as db

STEP, ROUND = 0.01, 0.05


def _metals_and_square_vias(kit, x, y):
    faults = {}
    for metal in kit.tech["routing_layers"]:
        n, width, space = metal["emitter_name"], metal["min_width_um"], metal["min_spacing_um"]
        second = y + width + space - STEP

        def narrow(d, n=n, width=width):
            d.box(n, x - 20, y, x + 20, y + width - STEP)

        def close(d, n=n, width=width, second=second):
            d.box(n, x - 20, y, x + 20, y + width)
            d.box(n, x - 20, second, x + 20, second + width)

        def notch(d, n=n, width=width, second=second, close=close):
            close(d)
            d.box(n, x + 20 - width, y, x + 20, second + width)
        faults[f"{n} too narrow"] = (f"{n}.a", narrow)
        faults[f"{n} space too small"] = (f"{n}.b", close)
        faults[f"a notch in {n}"] = (f"{n}.b", notch)

    for via in kit.tech["vias"]:
        n, size, space = via["emitter_name"], via["min_cut_width_um"], via["min_cut_spacing_um"]
        if n == "TGV":  # the hole of the glass kit is round and tapered and has faults of its own
            continue

        def close_vias(d, n=n, via=via, size=size, space=space):
            second = y + size + space - STEP
            d.via(n, x, y)
            d.via(n, x, second)
            for metal, enclosure in zip(via["connects"], ("enclosure_bottom_um", "enclosure_top_um")):
                half = size / 2 + via[enclosure]
                d.box(d.emitter[metal], x - half, y, x + half, second)

        def long_via(d, n=n, size=size):
            d.via(n, x, y, size=size + 1)
            d.take(n, (x, y))
            d.box(n, x - size / 2, y - size / 2 - 0.5, x + size / 2, y + size / 2 + 0.5)
        faults[f"{n} too large"] = (f"{n}.a", lambda d, n=n, size=size: d.via(n, x, y, size=size + STEP))
        faults[f"{n} not square"] = (f"{n}.a", long_via)
        faults[f"{n} space too small"] = (f"{n}.b", close_vias)
        faults[f"{n}, metal below too small"] = (f"{n}.c", lambda d, n=n: d.via(n, x, y, below=STEP))
        faults[f"{n}, metal above too small"] = (f"{n}.d", lambda d, n=n: d.via(n, x, y, above=STEP))
    return faults


def _bump_sites(kit, x, y):
    def two_sites(d):
        d.bump_site(x, y)
        d.bump_site(x, y + kit.pitch - 2 * STEP)

    def no_opening(d):
        d.bump_site(x, y)
        d.take("FrontOpen", (x, y))

    def site(form):
        def plant(d):
            d.square(kit.die_metal, x, y, kit.die_pad)
            getattr(d, form)("FrontOpen", x, y, kit.opening)
            getattr(d, form)("UBM", x, y, kit.ubm)
        return plant

    def beside(d):
        d.bump_site(x, y)
        d.move("UBM", (x, y), ROUND)

    def plus(layer, size):
        def plant(d):
            d.bump_site(x, y)
            d.take(layer, (x, y))
            d.plus(layer, x, y, size)
        return plant

    def island(d):
        d.bump_site(x, y)
        opening = d.take("FrontOpen", (x, y))
        rest = db.Region(db.DBox(x - 0.025, y + 5, x + 0.025, y + 5.05).to_itype(d.layout.dbu))
        # in two halves, cut at the corners of the circle: a file has no holes, and the cut to one could leave the grid
        for half in (db.DBox(x - 100, y - 100, x, y + 100), db.DBox(x, y - 100, x + 100, y + 100)):
            d.put("FrontOpen", (opening & db.Region(half.to_itype(d.layout.dbu))) - rest)
    more = 2 * ROUND
    return {
        "metal around the opening too small": ("PAD.a", lambda d: d.bump_site(x, y, pad=kit.die_pad - more)),
        "under-bump metal beside its opening": ("PAD.b", beside),
        "under-bump metal too small for its opening": ("PAD.b PAD.e", lambda d: d.bump_site(x, y, pad=kit.die_pad + more, opening=kit.opening + more)),
        "under-bump metal too large for its opening": ("PAD.b PAD.e", lambda d: d.bump_site(x, y, opening=kit.opening - more)),
        "under-bump metal without an opening": ("PAD.b", no_opening),
        "two bumps too close": ("PAD.c", two_sites),
        "a bump site too large": ("PAD.d PAD.e", lambda d: d.bump_site(x, y, pad=kit.die_pad + more, opening=kit.opening + more, ubm=kit.ubm + more)),
        "a square bump site": ("PAD.d PAD.e", site("square")),
        "an oval bump site": ("PAD.d PAD.e", site("oval")),
        "a bump site like a rounded triangle": ("PAD.d PAD.e", site("triangle")),
        "a bump site with 32 corners": ("PAD.d PAD.e", site("corners")),
        "a site drawn around the disc, no fault": ("", site("around")),
        "under-bump metal like a plus": ("PAD.b PAD.d", plus("UBM", kit.ubm)),
        "an opening like a plus": ("PAD.b PAD.e", plus("FrontOpen", kit.opening)),
        "a piece of the cover left in an opening": ("PAD.e", island),
    }


def _balls(kit, ball):
    def opening(change=0.0, form="round"):
        def plant(d):
            d.take("BackOpen", ball)
            getattr(d, form)("BackOpen", *ball, kit.back_open + change)
            if form not in ("round", "diamond") or change > 0:  # metal enough for it
                d.square(kit.ball_metal, *ball, kit.back_pad + max(change, 0))
        return plant
    return {
        "a ball opening beside its metal": ("BP.a", lambda d: d.move("BackOpen", ball, -ROUND)),
        "the opening of a ball too small": ("BP.b", opening(-ROUND)),
        # the balls stand at their least pitch, so a larger opening is also too near to the next one
        "the opening of a ball too large": ("BP.b BP.c", opening(ROUND)),
        "a square opening of a ball": ("BP.b", opening(form="square")),
        # its sharp corners also need more metal than the pad has
        "an opening of a ball like a diamond": ("BP.a BP.b", opening(form="diamond")),
        "an opening of a ball like a plus": ("BP.b", opening(form="plus")),
        "an oval opening of a ball": ("BP.b", opening(form="oval")),
        "an opening of a ball like a rounded triangle": ("BP.b", opening(form="triangle")),
        # so thin that the rules on space and enclosure name it too
        "the rim of an opening of a ball, not the opening": ("BP.a BP.b BP.c", opening(form="ring")),
        "an opening of a ball with 32 corners": ("BP.b", opening(form="corners")),
        "an opening of a ball drawn around the disc, no fault": ("", opening(form="around")),
    }


def _drawing_errors(size, x, y, body):
    def outline_off_grid(d):
        d.clear("Outline")
        d.box("Outline", 0, 0, size + 0.002, size)
    return {
        "a shape over the edge": ("OUT.a", lambda d: d.box(body, -5, y, 40, y + 10)),
        "two outlines": ("OUT.b", lambda d: d.box("Outline", size + 100, 0, size + 200, 100)),
        "a corner off the grid": ("GRID.a", lambda d: d.box("M1", x, y, x + 20.002, y + 10)),
        "an outline off the grid": ("GRID.a", outline_off_grid),
        "a layer the kit does not have": ("LAY.a", lambda d: d.box((999, 0), x, y, x + 20, y + 20)),
    }


def _metal_to_edge(kit, y):
    least = kit.extra["rules"]["metal_to_edge"]
    metals = [metal["emitter_name"] for metal in kit.tech["routing_layers"]]
    return {
        **{f"{n} too near the edge": ("EDGE.a", lambda d, n=n: d.box(n, least - STEP, y, least + 40, y + 20)) for n in metals},
        "metal at the least distance from the edge": ("", lambda d: [d.box(n, least, y, least + 40, y + 20) for n in metals]),
        "no outline": ("OUT.a OUT.b EDGE.a", lambda d: d.clear("Outline")),
    }


def through_vias(kit, example):
    x, y = 55.0, 1000.0
    ball = example["nets"]["n00"]["ball"]

    def with_via(*boxes):
        def plant(d):
            d.via("TSV", x, y)
            for box in boxes:
                d.box("M1", *box)
        return plant

    def another_via(d):
        with_via((x + 14, y - 10, x + 18, y + 100), (x, y + 98, x + 18, y + 102))(d)
        d.via("TSV", x, y + 100)

    def close_openings(d):
        for layer in ("BackOpen", "BM1"):
            d.move(layer, ball, 10)

    def no_landing(d):
        d.square("V1", x, y, 8)
        d.square("M2", x, y, 16)
    return {
        **_metals_and_square_vias(kit, x, y), **_bump_sites(kit, x, y), **_balls(kit, ball),
        **_drawing_errors(example["size"], x, y, "PillarBody"),
        "V1 without its landing": ("V1.c", no_landing),
        "M1 of no via in the keep-out": ("TSV.e", with_via((x - 20, y + 15 - STEP, x + 20, y + 20))),
        # diagonal to the landing, 4 um away in both directions: also nearer to it than the least space
        "M1 at the corner of the keep-out": ("TSV.e M1.b", with_via((x + 11.5, y + 11.5, x + 16.5, y + 16.5))),
        "M1 just outside the round corner": ("", with_via((x + 13, y + 13, x + 18, y + 18))),
        "M1 of another via in the keep-out": ("TSV.e", another_via),
        "no outline": ("OUT.a OUT.b", lambda d: d.clear("Outline")),
        "two ball openings too close": ("BP.c", close_openings),
        "a ball pad without its through via": ("BP.d", lambda d: d.take("TSV", ball)),
    }


def glass(kit, example):
    x, y = 500.0, 1000.0
    ball = example["nets"]["n00"]["ball"]
    rules, half = kit.extra["rules"], kit.landing / 2
    space = next(v["min_cut_spacing_um"] for v in kit.tech["vias"] if v["emitter_name"] == "TGV")

    def hole(d, at=(x, y), front=kit.hole, back=kit.hole_back, off_axis=0.0, form="round", below=0.0, above=0.0):
        getattr(d, form)("TGV", *at, front)
        if back:
            d.round("TGVBack", at[0] + off_axis, at[1], back)
        for metal, less in (("BM1", below), ("M1", above)):
            d.box(metal, at[0] - half + less, at[1] - half, at[0] + half, at[1] + half)

    def planted(**changes):
        return lambda d: hole(d, **changes)

    def square_back(d):
        hole(d, back=None)
        d.square("TGVBack", x, y, kit.hole_back)

    def both(form):
        def plant(d):
            hole(d, form=form, back=None)
            getattr(d, form)("TGVBack", x, y, kit.hole_back)
        return plant

    def close_holes(d):
        hole(d)
        hole(d, at=(x, y + kit.hole + space - 2 * STEP))

    def no_landing(d):
        hole(d)
        d.take("M1", (x, y))

    def close_openings(d):
        for layer in ("BackOpen", "BM2"):
            d.move(layer, ball, 5)

    def no_hole(d):
        for layer in ("TGV", "TGVBack"):
            d.take(layer, ball)
    edge = rules["hole_to_edge"] + kit.hole / 2
    return {
        **_metals_and_square_vias(kit, x, y), **_bump_sites(kit, x, y), **_balls(kit, ball),
        **_drawing_errors(example["size"], x, y, "BumpBody"), **_metal_to_edge(kit, y),
        "no outline": ("OUT.a OUT.b EDGE.a TGV.g", lambda d: d.clear("Outline")),
        # the landing is the least one, so a wider hole also breaks its enclosure and its taper
        "a hole too wide": ("TGV.a TGV.c TGV.d TGV.f", planted(front=kit.hole + 4 * ROUND)),
        # the corners of a square also stand farther from the back opening than the taper allows
        "a square hole": ("TGV.a TGV.f", planted(form="square")),
        # both openings drawn alike, since the taper compares one with the other
        "a hole drawn around the disc, no fault": ("", both("around")),
        "an oval hole": ("TGV.a TGV.e", both("oval")),
        "a hole like a rounded triangle": ("TGV.a TGV.e", both("triangle")),
        "a hole with 32 corners": ("TGV.a TGV.e", both("corners")),
        "two holes too close": ("TGV.b", close_holes),
        "the landing at the back too small": ("TGV.c", planted(below=ROUND)),
        "the landing at the front too small": ("TGV.d", planted(above=ROUND)),
        "a hole without its landing on M1": ("TGV.d", no_landing),
        # the step to the front opening is then too wide as well
        "a back opening too small": ("TGV.e TGV.f", planted(back=kit.hole_back - 1)),
        "a square back opening": ("TGV.e TGV.f", square_back),
        "a back opening off the axis": ("TGV.f", planted(off_axis=ROUND)),
        "a hole without a back opening": ("TGV.f", planted(back=None)),
        "a back opening without a hole": ("TGV.f", lambda d: d.round("TGVBack", x, y, kit.hole_back)),
        "a hole too near the glass edge": ("TGV.g", planted(at=(edge - STEP, y))),
        "a hole at the least distance from the edge": ("", planted(at=(edge, y))),
        "two ball openings too close": ("BP.c", close_openings),
        "a ball pad without its hole": ("BP.d", no_hole),
        "a ball pad without its small vias": ("BP.e", lambda d: d.take("BV1", ball, reach=12)),
    }


def organic_layers(kit, example):
    x, y = 200.0, 1000.0
    ball = example["nets"]["n00"]["ball"]

    def second_ball(metal):
        def plant(d):
            d.square(metal, 180, ball[1], kit.back_pad)
            d.round("BackOpen", 180, ball[1], kit.back_open)
        return plant
    return {
        **_metals_and_square_vias(kit, x, y), **_bump_sites(kit, x, y), **_balls(kit, ball),
        **_drawing_errors(example["size"], x, y, "PillarBody"), **_metal_to_edge(kit, y),
        # no free place is farther from the next ball than the least space, so BP.c is named too
        "a ball pad on M2 and not on the lowest metal": ("BP.a BP.c", second_ball("M2")),
        "two ball openings too close": ("BP.c", second_ball("M1")),
    }


FAULTS = {"synthetic_si_tsv": through_vias, "synthetic_glass": glass, "synthetic_rdl": organic_layers}
