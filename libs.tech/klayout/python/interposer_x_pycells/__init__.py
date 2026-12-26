# SPDX-License-Identifier: Apache-2.0
"""InterposerX, the parameterised cells of Interposer X (fictional process X).

Three cells, each drawn at the rule values of docs/technology.md, so each is
DRC clean on its own:

- ``bondpad``: a wire-bond pad, a TM pad with a PadOpen opening inside it;
- ``bumppad``: one site of the process X solder bump, TM, PadOpen and UBM;
- ``sealring``: a closed ring of every metal, joined by via rows, with the
  SealRing marker over it.

Importing the module registers the library with KLayout, in the application
(``pya``) or in the standalone ``klayout`` Python package.
"""

try:
    import pya as db
except ImportError:
    import klayout.db as db

LIBRARY = "InterposerX"

LAYERS = {"M1": (110, 0), "V1": (111, 0), "M2": (112, 0), "V2": (113, 0), "M3": (114, 0),
          "TV": (115, 0), "TM": (116, 0), "PadOpen": (120, 0), "UBM": (121, 0), "SealRing": (123, 0)}

TM_ENCLOSURE_OF_OPENING = 10.0
UBM_ENCLOSURE_OF_OPENING = 5.0
BUMP_OPENING = 75.0
GRID = 0.005
# TM is at most 100 um wide, so a wire-bond pad is at most 100 um; with an
# opening under 10 um it is no longer a pad.
TM_MAX_WIDTH = 100.0
MIN_BOND_OPENING = 10.0
BOND_PAD_SIZE = 90.0
# A seal ring is at least 8 um wide, room for a TV row with its enclosures,
# and at most the 30 um maximum width of M1 to M3.
RING_MIN, RING_MAX = 8.0, 30.0
# Seal ring cuts: (cut layer, size, space).
RING_CUTS = (("V1", 1.0, 1.0), ("V2", 1.0, 1.0), ("TV", 2.0, 2.0))


def _snap(value, steps=1):
    """`value` rounded to a multiple of `steps` grid points, so that a cell
    centred on the origin, or halved, stays on the grid."""
    unit = GRID * steps
    return round(round(value / unit) * unit, 6)


class _Cell(db.PCellDeclarationHelper):
    """Shared helpers: one layer parameter per drawn layer, boxes in um."""

    DRAWN = ()

    def __init__(self):
        super().__init__()
        for name in self.DRAWN:
            setattr(self, f"l_{name}", self.param(f"l_{name}", self.TypeLayer, f"{name} layer",
                                                  default=db.LayerInfo(*LAYERS[name]), hidden=True))

    def box(self, name, x0, y0, x1, y1):
        layer = getattr(self, f"l_{name}_layer")
        self.cell.shapes(layer).insert(db.DBox(x0, y0, x1, y1))

    def square(self, name, size):
        self.box(name, -size / 2, -size / 2, size / 2, size / 2)


class BondPad(_Cell):
    """Wire-bond pad centred on the origin. ``size`` is the side of the TM
    pad, the size a design asks for; the opening is TM's enclosure inside it."""

    DRAWN = ("TM", "PadOpen")

    def __init__(self):
        super().__init__()
        self.param("size", self.TypeDouble, "Pad size (um)", default=BOND_PAD_SIZE)

    def display_text_impl(self):
        return f"bondpad({self.size:g} um)"

    def coerce_parameters_impl(self):
        # Clamped, unlike the bump pad: a wire-bond pad has no method to hold
        # it to, and the range is the one docs/technology.md states.
        size = min(max(self.size, MIN_BOND_OPENING + 2 * TM_ENCLOSURE_OF_OPENING), TM_MAX_WIDTH)
        self.size = _snap(size, 2)

    def produce_impl(self):
        self.square("TM", self.size)
        self.square("PadOpen", self.size - 2 * TM_ENCLOSURE_OF_OPENING)


class BumpPad(_Cell):
    """One process X solder-bump site centred on the origin. Its size is the
    bump method's: a tool that draws the pads under the bumps passes the method's opening and both
    enclosures, and the defaults are those of x_sbump."""

    DRAWN = ("TM", "PadOpen", "UBM")

    def __init__(self):
        super().__init__()
        self.param("opening", self.TypeDouble, "Opening (um)", default=BUMP_OPENING)
        self.param("tm_enclosure", self.TypeDouble, "TM enclosure of the opening (um)",
                   default=TM_ENCLOSURE_OF_OPENING)
        self.param("ubm_enclosure", self.TypeDouble, "UBM enclosure of the opening (um)",
                   default=UBM_ENCLOSURE_OF_OPENING)

    def display_text_impl(self):
        return f"bumppad({self.opening:g} um)"

    def coerce_parameters_impl(self):
        # Snapped only, never clamped: the values are the method's, and the
        # deck, not the cell, judges a site that breaks a rule.
        self.opening = _snap(self.opening, 2)
        self.tm_enclosure = _snap(self.tm_enclosure)
        self.ubm_enclosure = _snap(self.ubm_enclosure)

    def produce_impl(self):
        self.square("PadOpen", self.opening)
        self.square("UBM", self.opening + 2 * self.ubm_enclosure)
        self.square("TM", self.opening + 2 * self.tm_enclosure)


class SealRing(_Cell):
    """Seal ring with its lower left corner at the origin."""

    DRAWN = ("M1", "V1", "M2", "V2", "M3", "TV", "TM", "SealRing")

    def __init__(self):
        super().__init__()
        self.param("width", self.TypeDouble, "Outer width (um)", default=1000.0)
        self.param("height", self.TypeDouble, "Outer height (um)", default=1000.0)
        self.param("ring", self.TypeDouble, "Ring width (um)", default=10.0)

    def display_text_impl(self):
        return f"sealring({self.width:g} x {self.height:g} um)"

    def coerce_parameters_impl(self):
        self.ring = _snap(min(max(self.ring, RING_MIN), RING_MAX), 2)
        # Room for the ring on both sides and an inside at least as wide.
        self.width = _snap(max(self.width, 4 * self.ring))
        self.height = _snap(max(self.height, 4 * self.ring))

    def ring_boxes(self, name):
        w, h, r = self.width, self.height, self.ring
        self.box(name, 0, 0, w, r)
        self.box(name, 0, h - r, w, h)
        self.box(name, 0, r, r, h - r)
        self.box(name, w - r, r, w, h - r)

    def cut_row(self, name, size, space, x0, y0, x1, y1):
        """Cuts of `size` at pitch size + space, centred along the segment."""
        horizontal = y0 == y1
        length = (x1 - x0) if horizontal else (y1 - y0)
        pitch = size + space
        count = int((length - size) // pitch) + 1
        start = _snap((length - (count - 1) * pitch - size) / 2)
        for i in range(count):
            offset = start + i * pitch
            if horizontal:
                self.box(name, x0 + offset, y0 - size / 2, x0 + offset + size, y0 + size / 2)
            else:
                self.box(name, x0 - size / 2, y0 + offset, x0 + size / 2, y0 + offset + size)

    def produce_impl(self):
        for metal in ("M1", "M2", "M3", "TM", "SealRing"):
            self.ring_boxes(metal)
        w, h, r = self.width, self.height, self.ring
        mid = r / 2
        for name, size, space in RING_CUTS:
            # The horizontal rows run the full width; the vertical rows stop
            # a clear space short of them.
            clear = r + space
            self.cut_row(name, size, space, r, mid, w - r, mid)
            self.cut_row(name, size, space, r, h - mid, w - r, h - mid)
            self.cut_row(name, size, space, mid, clear, mid, h - clear)
            self.cut_row(name, size, space, w - mid, clear, w - mid, h - clear)


class InterposerX(db.Library):

    def __init__(self):
        super().__init__()
        self.description = "Interposer X cells (fictional process X)"
        self.layout().register_pcell("bondpad", BondPad())
        self.layout().register_pcell("bumppad", BumpPad())
        self.layout().register_pcell("sealring", SealRing())
        self.register(LIBRARY)


InterposerX()
