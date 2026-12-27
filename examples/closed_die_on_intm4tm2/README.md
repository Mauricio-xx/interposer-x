# A closed die beside an open one, on IntM4TM2

A small test of the public tools. Two dies (bare chips) stand side by side on an interposer, a piece of silicon
with metal wiring that joins them. One die is closed: its owner gives a name, a size and a list of pads, and
nothing else (`closed_die.json`). The other is open: the layout `Metal_Test`, an example of ADK-Tools. The
interposer is drawn with [IntM4TM2](https://github.com/IHP-GmbH/OpenIntM4TM2), the open design kit of the
aluminium interposer of IHP. Each pad of the two dies stands on the interposer on one copper pillar. The closed
die and all its numbers are invented, the thickness of 300 um that the test gives it included. The one wire
between the dies has no function. Do not fabricate anything drawn here.

## What it shows

The test uses six public repositories of the IHP Open ADK (Assembly Design Kit): gds2kicad, OpenIntM4TM2,
IHP-Interconnect-IntM4TM2, IHP-Open-ADK, ADK-Tools and Chiplets-KiCad-Plugin. The first five are at release
v2026.12.1. The KiCad plugin is at a newer commit, because the plugin of that release does not run in KiCad
10.0.9. `get_tools.sh` names the commit of each. With these tools:

- the pad list becomes a layout that holds the pads, their names and an outline (layers 205/0, 205/25 and
  206/0), and a KiCad footprint;
- a KiCad board with both dies is exported to a layout of the whole assembly, and the assembly checks (the
  design rules for dies on an interposer) find nothing in it;
- two planted faults are found, each by the rules made for it. The pitch is the distance from centre to centre,
  and each pillar stands on an opening 35 um wide:

| Case | What is planted | What the assembly checks report |
| --- | --- | --- |
| `good` | nothing | nothing |
| `dies_too_near` | the outlines of the dies stand 150 um apart | ASM.b: two dies stand less than 200 um apart |
| `pads_too_near` | two pads of the closed die have a pitch of 45 um | IXN.b.cupillar_opt1: two openings have less than 40 um of space between them; IXN.e.cupillar_opt1: their pitch is below 75 um |
| `pads_moved_by_the_export` | the same two pads have a pitch of 70 um | nothing, see below |

## What it does not show

1. **Not every pitch below 75 um is reported.** To keep the pitch, the export moves a pillar by up to 10 um from
   the centre of its pad. Two pads with a pitch of 70 um get pillars with a pitch of 75 um, and the checks then
   find nothing. The export says so in `out/<case>/export.log`, where a pillar is called a bump ("U1: auto-resolved
   2 bump(s)", U1 is the closed die), and marks the pillars in
   `out/<case>/export/layout/two_dies_complete.pillars.json` (`moved_by_auto_resolve`). Look there. Two pillars of
   the open die, U2, are moved in every case, by 5 um.
2. **The connections and the inside of the dies are not checked.** The export stops with "No geometry found" on a
   board without a wire, so the test draws one. Nothing here says whether it joins the right pads.
3. **That the closed die can take these pillars is an assumption.** The attachment used, `cupillar_opt1`, is
   written for dies in the IHP processes SG13G2 and SG13CMOS5L. The export does not compare that with the die.
   For a real closed die, ask its owner.

## Files

| File | What it holds |
| --- | --- |
| `closed_die.json` | The closed die: name, size and pads, each at its distance in um from the centre of the die |
| `get_tools.sh` | Fetches the six repositories into `tools/` |
| `Dockerfile` | The KiCad project's own image of KiCad 10.0.9, with KLayout and the Python packages the tools need |
| `board.py` | Places the two dies and draws the wire, with KiCad's Python module |
| `run.py` | Plants the faults, runs the cases and compares what comes out with what is expected |

## Running

You need an x86-64 machine with git and Docker, and a connection to the internet for the first two commands. In
this folder:

```
./get_tools.sh
docker build -t closed-die-test .
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/test" closed-die-test
```

Each case takes 10 to 30 seconds and leaves its files in `out/<case>/`: the board, the exported layouts in
`export/layout/` and the report of the checks in `export/reports/`. The last command prints one line per case
and ends with exit code 0 when every case came out as `run.py` expects.
