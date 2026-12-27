# SPDX-License-Identifier: Apache-2.0
"""A copy of a kit's example layout to plant faults in. All sizes in um."""
import math

import klayout.db as db


class Drawing:
    def __init__(self, kit, gds):
        self.kit = kit
        self.layout = db.Layout()
        self.layout.read(str(gds))
        self.top = self.layout.top_cell()
        self.emitter = {metal["abstract_name"]: metal["emitter_name"] for metal in kit.tech["routing_layers"]}

    def write(self, path):
        self.layout.write(str(path))
        return path

    def _index(self, layer):
        """A layer by its name in the kit, or by its two numbers."""
        return self.layout.layer(*(self.kit.layers[layer] if isinstance(layer, str) else layer))

    def region(self, layer):
        return db.Region(self.top.begin_shapes_rec(self._index(layer)))

    def box(self, layer, x0, y0, x1, y1):
        self.top.shapes(self._index(layer)).insert(db.DBox(x0, y0, x1, y1))

    def square(self, layer, x, y, size):
        self.box(layer, x - size / 2, y - size / 2, x + size / 2, y + size / 2)

    def round(self, layer, x, y, size):
        self.top.shapes(self._index(layer)).insert(self.kit.polygon("round", size, x, y))

    def plus(self, layer, x, y, size):
        """A plus with the area and the width of a disc."""
        arm = size * (1 - (1 - math.pi / 4) ** 0.5)
        for wide, high in ((size, arm), (arm, size)):
            half = [round(side / 2 / 0.005) * 0.005 for side in (wide, high)]
            self.box(layer, x - half[0], y - half[1], x + half[0], y + half[1])

    def around(self, layer, x, y, size):
        """A circle of 64 corners whose sides, not corners, touch the disc."""
        grid = self.layout.dbu * 5
        turn = [(2 * i + 1) * math.pi / 64 for i in range(64)]
        reach = size / 2 / math.cos(math.pi / 64)
        self.put(layer, db.Region(db.DPolygon([db.DPoint(x + round(reach * math.cos(t) / grid) * grid, y + round(reach * math.sin(t) / grid) * grid) for t in turn]).to_itype(self.layout.dbu)))

    def diamond(self, layer, x, y, size):
        half = size / 2
        self.put(layer, db.Region(db.DPolygon([db.DPoint(x - half, y), db.DPoint(x, y + half), db.DPoint(x + half, y), db.DPoint(x, y - half)]).to_itype(self.layout.dbu)))

    def via(self, name, x, y, size=None, below=0, above=0):
        """A square cut with its two metals around it. `below` and `above` are taken off one side of a metal."""
        via = next(v for v in self.kit.tech["vias"] if v["emitter_name"] == name)
        size = size or via["min_cut_width_um"]
        self.square(name, x, y, size)
        for metal, enclosure, less in zip(via["connects"], ("enclosure_bottom_um", "enclosure_top_um"), (below, above)):
            half = size / 2 + via[enclosure]
            self.box(self.emitter[metal], x - half + less, y - half, x + half, y + half)

    def bump_site(self, x, y, pad=None, opening=None, ubm=None):
        kit = self.kit
        self.square(kit.die_metal, x, y, pad or kit.die_pad)
        self.round("FrontOpen", x, y, opening or kit.opening)
        self.round("UBM", x, y, ubm or kit.ubm)

    def put(self, layer, region):
        self.top.shapes(self._index(layer)).insert(region)

    def take(self, layer, at, reach=1.0):
        """Take the shapes of a layer near a point out of the layout and return them."""
        x, y = at
        near = db.Region(db.DBox(x - reach, y - reach, x + reach, y + reach).to_itype(self.layout.dbu))
        everything = self.region(layer)
        taken = everything.interacting(near)
        self._replace(layer, everything - taken)
        return taken

    def take_touching(self, layer, metal, at):
        """Take the shapes of a layer that stand on the piece of `metal` at a point."""
        x, y = at
        spot = db.Region(db.DBox(x - 1, y - 1, x + 1, y + 1).to_itype(self.layout.dbu))
        everything = self.region(layer)
        taken = everything.interacting(self.region(metal).merged().interacting(spot))
        assert not taken.is_empty()
        self._replace(layer, everything - taken)

    def clear(self, layer):
        self._replace(layer, db.Region())

    def move(self, layer, at, dx):
        shapes = self.take(layer, at)
        self.top.shapes(self._index(layer)).insert(shapes.moved(round(dx / self.layout.dbu), 0))

    def _replace(self, layer, region):
        index = self._index(layer)
        for cell in self.layout.each_cell():
            cell.shapes(index).clear()
        self.top.shapes(index).insert(region)
