# SPDX-License-Identifier: Apache-2.0
"""Draw a routed example as a GDS layout, and compare two layouts."""
import klayout.db as db

import lefdef

SAVE = db.SaveLayoutOptions()
SAVE.gds2_write_timestamps = False  # so that two drawings of the same example are the same file


def draw(kit, example, routed_def, gds, work):
    """The wires and vias of `routed_def`, the kit's own pad cells and the outline, written to `gds`."""
    lefs = {"tech.lef": lefdef.tech_lef(kit), "pads.lef": lefdef.pads_lef(kit)}
    for file, text in lefs.items():
        (work / file).write_text(text)
    options = db.LoadLayoutOptions()
    config = options.lefdef_config
    config.read_lef_with_def = False
    config.lef_files = [str(work / file) for file in lefs]
    config.macro_resolution_mode = 2  # leave the pad cells empty, they are filled below
    config.dbu = 0.001
    for what in ("cell_outlines", "placement_blockages", "obstructions", "labels", "lef_labels", "lef_pins", "pins", "regions", "blockages"):
        setattr(config, f"produce_{what}", False)
    config.routing_suffix, config.special_routing_suffix, config.via_geometry_suffix = ".NET", ".SPNET", ".VIA"
    layers = db.LayerMap()
    for entry in kit.front["routing_layers"] + kit.front["vias"]:
        name = entry["emitter_name"]
        number, datatype = kit.layers[name]
        for purpose in ("NET", "VIA", "SPNET"):
            layers.map(f"{name}.{purpose} : {number}/{datatype}")
    config.layer_map = layers
    config.create_other_layers = False

    layout = db.Layout()
    layout.read(str(routed_def), options)
    top = layout.top_cell() if len(layout.top_cells()) == 1 else layout.cell("example")
    for name in ("front_pad", "back_pad"):
        cell, half = layout.cell(name), kit.lef(name)[1] / 2
        cell.clear_shapes()
        kit.fill(layout, cell, name, half, half)
    size = round(example["size"] * 1000)
    top.shapes(layout.layer(*kit.layers["Outline"])).insert(db.Box(0, 0, size, size))
    for index in list(layout.layer_indexes()):
        if all(cell.shapes(index).is_empty() for cell in layout.each_cell()):
            layout.delete_layer(index)
    layout.write(str(gds), SAVE)


def differing_layers(one, other):
    """The layers on which two GDS files do not cover the same area."""
    layouts = []
    for path in (one, other):
        layout = db.Layout()
        layout.read(str(path))
        layouts.append(layout)
    layers = {(info.layer, info.datatype) for layout in layouts for info in layout.layer_infos()}

    def area(layout, layer):
        return db.Region(layout.top_cell().begin_shapes_rec(layout.layer(*layer)))
    return sorted(layer for layer in layers if not (area(layouts[0], layer) ^ area(layouts[1], layer)).is_empty())
