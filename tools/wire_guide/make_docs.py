"""Writes each build's step by step guide, <design>/BUILD.md, from tools/wire_guide/out/<design>.json
(build.py) and the pictures in <design>/renders/build/ (guide3d/render.mjs).

    python3 tools/wire_guide/make_docs.py

Builds: triangle, triangle_tron, rectangle, rectangle_502040, circle_smooth_pod. Each guide has the same
parts: 1 prepare, 2 print (the files), 3 the bill of materials, 4 the numbered cut list, 5 the assembly;
the smooth pod adds 6, wearing it (into and out of the watch and pendant frames).
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
IMG = "renders/build"

NOT_TESTED = ("> **Not tested.** Nothing here has been printed or built yet. The guides, the wire paths and "
              "the lengths are checked in the model only (every wire clears the parts and the other wires, and "
              "none bends tighter than a 1 mm radius). Lay each wire in place and check it before you cut the next.")

TITLE = {"triangle": "Triangle v2 plus, arc reactor face", "triangle_tron": "Triangle v2 plus, Tron Ares face",
         "rectangle": "Rectangle, 502030 battery", "rectangle_502040": "Rectangle, 502040 battery",
         "circle_smooth_pod": "Smooth pod (watch and pendant)"}
SCENE = {"triangle_tron": "triangle"}       # the Tron triangle is the same build: its pictures are the triangle's

# speaker leads: estimated in the model from the speaker's inner end to the two pins, plus 5 mm spare
SPEAKER = {"triangle": (35, 39), "rectangle": (42.5, 41.5), "rectangle_502040": (52.5, 51.5), "circle_smooth_pod": (20.5, 24)}
SPEAKER["triangle_tron"] = SPEAKER["triangle"]


def table(rows, head):
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    return "\n".join(out + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def mm(x):
    return f"{x:g}"


def img(design, name, alt):
    """The step's picture; its file carries the step's number first (s07_g5_solder2.png)."""
    src = SCENE.get(design, design)
    rel = IMG if design not in SCENE else f"../{src}/{IMG}"
    files = os.listdir(os.path.join(ROOT, src, IMG))
    hit = [f for f in files if f == name + ".png" or re.fullmatch(rf"s\w+?_{re.escape(name)}\.png", f)]
    assert hit, f"{src}: no picture for {name}"
    return f"![{alt}]({rel}/{hit[0]})"


# --- 1 prepare ---------------------------------------------------------------------------------------
def prepare(design):
    tri = design.startswith("triangle")
    pod = design == "circle_smooth_pod"
    return ["## 1. Prepare", "",
            "**Tools:** a soldering iron with a fine conical or 1 mm chisel tip, thin solder (0.5 mm), flux, solder wick, "
            "a fine wire stripper with a 30 AWG (0.25 mm) slot, flush cutters, fine tweezers, a steel rule or calipers, "
            "a fine marker, UV glue with a UV torch, isopropyl alcohol and a small brush, kapton tape"
            + (", a craft knife" if pod else "") + ". A USB-C cable to test.", "",
            "**Work area:** a heat proof mat, good light, a third hand or a lump of Blu Tack to hold the boards. "
            "Work on one wire at a time and tick it off in the cut list (section 4).", "",
            "**Before you print:** read [`../PRINTING.md`](../PRINTING.md) and measure your speaker and battery against "
            "its section 9." + (" The triangle keeps Omi's own fit, so nothing to change there." if tri else ""), ""]


# --- 2 print -----------------------------------------------------------------------------------------
def printing(design):
    pod = design == "circle_smooth_pod"
    tri = design.startswith("triangle")
    rows = []
    if pod:
        rows = [("`base`", "1", "case colour", "as exported, back down", "none"),
                ("`lid_high_tolerance` or `lid_low_tolerance`", "1", "case colour", "as exported, top face down", "none"),
                ("or a faceplate lid: `lid_reactor_*` / `lid_tron_*` with its `_inlay`", "1", "lid and a dark inlay", "as exported, top face down", "none"),
                ("`speaker_back_cover`", "1", "case colour", "as exported", "none"),
                ("`frame_watch`", "1", "frame colour", "as exported, front edge down", "tree, build plate only"),
                ("`frame_pendant`", "1", "frame colour", "as exported, front edge down", "tree, build plate only"),
                ("`wire_guide_1`", "1", "any (light shows the wires)", "as exported, flat", "none"),
                ("`wire_guide_2`", "1", "any", "as exported, flat", "none"),
                ("`button_seat`", "1", "any", "turned over, its flat top on the plate", "none")]
    else:
        rows = [("`base`", "1", "case colour", "as exported", "none"),
                ("`lid_high_tolerance` (or `lid_low_tolerance`, see below)", "1", "case colour", "as exported (face down)", "none"),
                ("`lid_inlay`", "1", "dark second colour", "with the lid, as one object", "none"),
                ("`speaker_seal`" if tri else "`speaker_back_cover`", "1", "case colour", "as exported", "none")]
        if not tri:
            rows.append(("`sd_door`", "1", "case colour", "as exported, outside face down", "none"))
        rows.append(("`wire_guide`", "1", "any (light shows the wires)", "as exported, channels up", "none"))
        rows.append(("`button_seat`", "1", "any", "turned over, its flat top on the plate", "none"))
    out = ["## 2. Print the parts", "",
           "All the files are in `export/` (STL). Print everything in **PETG**" + (" (the frames' latch springs crack in PLA)" if pod else
           " (PLA is fine for a first fit test)") + ", on a textured PEI plate, with the preset from [`../print_settings`](../print_settings). "
           "Do not rotate the parts unless the table says so.", "",
           table(rows, ["File", "Qty", "Colour", "On the plate", "Supports"]), "",
           img(design, "k1_printed", "Every printed part, laid out"), "",
           "* **The lid:** print `lid_high_tolerance` (0.10 mm fit) first. If it will not close without real force, print `lid_low_tolerance` (0.25 mm).",
           "* **Two colour face:** load the lid and its inlay together as one object with two parts, one filament each (section 7 of `../PRINTING.md`), or print the lid alone and paint the recess.",
           "* **The wire guides and the seat:** 0.12 mm layers (Bambu Studio's **0.12 mm Fine**) so the channels and holes come out round. "
           "Check each channel before wiring: a wire should press in and sit just below the top face; if one is tight, run a wire end along it once.",
           ]
    if pod:
        out += ["* **The frames:** turn on supports, **Tree (auto)**, **On build plate only**. Snap the trees off the loops and openings afterwards.",
                "* **Wall loops 4, seam at the back** for the base and frames: the latch springs are then solid wall lines.",
                "* **Test the fit first:** print the base and the pendant frame and try the twist lock (section 6) before you print the rest."]
    out += ["* **After printing:** twist a 1.2 to 1.5 mm drill by hand through the mic, LED and reset holes in the lid, clear the speaker grille with a needle, "
            "and close and open the empty case about ten times.", ""]
    return out


# --- 3 bill of materials -------------------------------------------------------------------------------
def bom(design, data):
    cut = sum(w["cut"] for v in data.values() for w in v if w["kind"] not in ("battery", "speaker")) + 25     # every wire, the jumper
    need = int(-(-(cut * 1.2) // 50) * 5)                                                  # cm, with a fifth spare
    big = design == "rectangle_502040"
    pod = design == "circle_smooth_pod"
    rows = [("Seeed Studio XIAO nRF52840 Sense", "1", "the brain: Bluetooth, mic, battery charger"),
            ("Adafruit Audio BFF for QT Py and XIAO", "1", "speaker amplifier and microSD socket"),
            ("microSD card", "1", "goes in the BFF's socket"),
            ("LiPo cell " + ("502040 (5 x 20 x 40 mm, about 400 mAh)" if big else "502030 (5 x 20 x 30 mm, about 250 mAh)"), "1",
             "with its protection board and two short leads"),
            ("Micro speaker, 16 x 9 x 3 mm", "1", "with its two 60 mm leads"),
            ("Tactile button, 4 x 4 mm", "1", "SMD, about 1.5 mm tall"),
            ("Wire, 30 AWG solid core, 0.55 mm over the insulation (PTFE, silver plated)", f"{need} cm", f"every board to board wire, the button's leads and the jumper ({mm(cut)} mm cut, plus spare)"),
            ("Kapton tape", "a strip", "between the battery and the guide" + (" and the boards" if not pod else "s")),
            ("UV glue", "a drop at a time", "holds the wires in their channels and the button in its seat")]
    if pod:
        rows += [("Watch strap, 20 mm (a NATO strap threads through both loops)", "1", "for the watch frame"),
                 ("Cord, up to 3 mm thick", "1", "for the pendant frame")]
    return ["## 3. Bill of materials", "",
            "What you buy, the same parts as Omi's own DevKit 2:", "",
            table(rows, ["Part", "Qty", "What it is for"]), "",
            img(design, "k2_bought", "The bought parts"), ""]


# --- 4 the cut list ------------------------------------------------------------------------------------
HOW_TO_CUT = [
    "**How to cut a board to board wire** (the method of Omi's own Step 4; it makes every length exact):", "",
    "1. Cut a piece to the **Cut** length. The spare is what you hold while stripping; you trim it off after soldering.",
    "2. Mark the middle. From the middle, mark half the **Insulation** length each way.",
    "3. Strip both ends back to the marks. The insulation left on is now exactly the length in the table.",
    "4. Bend each bare end at a right angle where the insulation stops. It goes through its pad hole; the joint is made on the other side and trimmed flush.", ""]


def cut_list(design, data):
    ws = [w for k, v in data.items() for w in v]
    num = lambda w: int(w["no"][1:]) if w["no"].startswith("W") else 99
    holes = sorted([w for w in ws if w["kind"] == "holes"], key=num)
    btn = sorted([w for w in ws if w["kind"] == "button"], key=num)
    bat = [w for w in ws if w["kind"] == "battery"]
    pod = design == "circle_smooth_pod"
    rows = [(f"**{w['no']}**", w["from"], w["to"], mm(w["cut"]), mm(w["insulated"]), "both ends through holes") for w in holes]
    rows += [(f"**{w['no']}**", "button leg", w["to"] + (" hole" if pod else " bridge"), mm(w["cut"]), mm(w["insulated"]),
              f"{mm(w['strip'])} at the leg") for w in btn]
    rows += [("**J1**", "BFF 5V", "BFF 3V", "25", "5", "the jumper, on top of the BFF")]
    s1, s2 = [w["cut"] for w in data["speaker"]] if data.get("speaker") else SPEAKER[design]
    bat_rows = [(f"**{w['no']}**", "red" if w["no"] == "B+" else "black", "BAT+" if w["no"] == "B+" else "BAT-", mm(w["cut"]), mm(w["strip"])) for w in bat]
    return ["## 4. Cut the wires", "",
            "Every wire has a number. Cut them all first, lay them out in order on a strip of tape with their numbers, "
            "and take them one at a time as the assembly calls for them.", "",
            table(rows, ["No.", "From", "To", "Cut (mm)", "Insulation (mm)", "Ends"]), "",
            img(design, "k3_cut", "The numbered wires, cut and stripped"), "", *HOW_TO_CUT,
            "**Button leads:** strip the given length at one end for the leg; the other end is stripped like a board wire and trimmed after soldering.", "",
            "**Battery leads** are the battery's own wires. Shorten each to the **Cut** length **measured from where it leaves the battery's protection board** "
            "(under the tape), then strip the end:", "",
            table(bat_rows, ["No.", "Lead", "Pad", "Cut, from the battery (mm)", "Strip (mm)"]), "",
            "The leads leave the protection board at one corner. Turn the cell so that corner is " +
            {"circle_smooth_pod": "on the speaker's side", "triangle": "on the XIAO's side", "triangle_tron": "on the XIAO's side"}.get(design, "away from the XIAO") + ".", "",
            "**Speaker leads (S1, S2)** are the speaker's own 60 mm leads, shortened: "
            f"**S1** to the pin nearer the amplifier chip, {mm(s1)} mm; **S2** to the other pin, {mm(s2)} mm, both measured from the speaker; strip 1.5 mm. "
            "Hold the speaker where it sits in the case and check against it before you cut.", ""]


POLARITY = ("**Check the + and - marks beside the XIAO's two battery pads before you solder.** Red goes to **+**. "
            "A battery the wrong way round destroys the XIAO at once.")


# --- 5 assembly ----------------------------------------------------------------------------------------
def flat_assembly(design, data):
    i = lambda n, alt: "   " + img(design, n, alt)
    tri = design.startswith("triangle")
    rect = not tri
    long_ = [w for w in data["guide"] if w["kind"] == "holes"]
    nos = f"{long_[0]['no']} to {long_[-1]['no']}"
    seat = data["seat"]
    a, b = seat[0], seat[1]
    cover = "`speaker_seal`" if tri else "`speaker_back_cover`"
    socket = "microSD socket"
    s = ["## 5. Assembly", "",
         "1. **Prepare the BFF.** Cut the top off the PicoBlade connector with flush cutters, level with its pins; the lid only clears what is left.", "",
         i("s0_bff", "The BFF with the connector top cut off"), "",
         "2. **Join the boards.** Lay both boards face up, side by side, edges touching, and solder the six edge pairs into bridges: D0 to A0 ... D5 to SCL. "
         "Keep the bridges flat underneath; they sit over the groove down the middle of the guide.", "", i("s1_bridges", "The six bridges along the joint"), "",
         "3. **Tin the battery pads.** Turn the boards face down. Clean the two BAT pads, put flux on them and tin them.", "",
         i("s6_battery_pads", "The two BAT pads on the XIAO's back"), "",
         f"4. **Wires into the guide.** Lay the guide on the bench, channels up. Press {nos} into their channels, GND nearest the USB-C end; "
         "the bent ends stand up in the round pockets. Dot UV glue every 8 to 10 mm along each channel, clear of the pockets, and cure.", "",
         i("s2_wires", f"{nos} in the guide"), "",
         "5. **Battery leads through the guide.** Hold the guide over the boards' backs, channels toward the boards. Push **B+** and **B-** up through "
         "the guide's pocket and solder them flat onto the tinned BAT pads. " + POLARITY + " Then press each lead into its channel in the guide "
         "and glue it there, so the guide stays put when it goes on the boards. From here on the board is live: keep the iron and loose ends away "
         "from the BAT pads, and do not let the battery's bare tabs touch the boards.", "",
         i("s3_battery_leads", "B+ and B- through the guide's pocket, on the BAT pads"), "",
         "6. **Guide onto the boards.** Lower the guide onto the boards' backs so the ten bare ends go through their pad holes"
         + (": the short straight wall at each end, across the joint, drops over the boards' ends and squares it on them, no lining up by eye. " if tri else
            ": the short walls at its four outer corners drop round the boards' rounded corners and square it on them, no lining up by eye. ")
         + "Check that it lies flat "
         "all over (if a corner rises, a wire is out of its channel), then glue the guide to the boards at its corners and cure.", "",
         i("s4_boards", "The guide on the boards"), "",
         "7. **Solder from the top.** Turn the boards face up. Put flux on the ten pads, solder the ten joints (2 to 3 s each) and trim flush.", "",
         i("s5_solder", "The ten joints"), "", i("s7_section", "A section through one joint"), "",
         "8. **The jumper, J1.** Only now, with the ten joints done: solder **J1** on top of the BFF from its 5V hole to its 3V hole "
         "(it bridges over G, insulated). Flux the pads first.", "", i("s8_jumper", "J1 on the BFF"), "",
         f"9. **Button and its leads.** Off the board, solder **{a['no']}** to a leg on one side of the button and **{b['no']}** to a leg on the other "
         "(the switch joins its two sides). Feed both leads down through the seat's two holes, put a drop of UV glue in the recess, "
         "set the button in it actuator up, square, and cure.", "", i("t1_button", "The button glued in its seat, leads through the holes"), "",
         f"10. **Leads to D4 and D5.** Hold the seat just above its place and solder {a['no']} onto the **D4** bridge and {b['no']} onto the **D5** bridge, "
         "flux first, and trim.", "", i("t2_solder", "The two leads on the bridges"), "",
         f"11. **Seat down.** Lower the seat into place: its block drops between the {socket} and the XIAO's shield, and its plate hooks a lip over "
         "the shield's front edge and one over its back edge, so it sits in one place only, with the button right under the lid's button. "
         "Press it flush to the board and put a dot of UV glue at its corners. Cure.", "", i("t3_seat", "The seat located on the shield"), "",
         "12. **Speaker leads.** Solder **S1** to the cut connector's pin nearer the amplifier chip and **S2** to the other pin. "
         + ("Angle them toward the shield, glue them to the board with UV glue, run them down beside the button over the seat, "
            "and glue them again at the board's edge by the end of the shield, so they are tucked in neatly. "
            if tri else
            "Run them along the board toward the speaker's end, glue them down with UV glue over the microSD socket and again at the board's edge. ")
         + "Then clean all the flux off with isopropyl alcohol (gently near the mic hole).", "", i("c0_speaker_leads", "S1 and S2, glued down"), "",
         "13. **Test** over USB-C before you close anything: the board should start, the light show, the button respond and the speaker play.", "",
         "14. **Speaker into the base,** face down " + ("on its ledge" if tri else "in its pocket") + ". Run a thin bead of glue round the edge of its "
         + ("ledge" if tri else "pocket") + " first, and keep the leads toward the boards' end.", "", i("c1_speaker", "The speaker in the base"), "",
         f"15. **Close the speaker** with {cover}: seat it over the speaker, put UV glue on its corners and round its edge, seal the wire notch "
         "with a drop, and cure. The box must be airtight for good sound.", "", i("c1b_cover", "The speaker closed"), "",
         "16. **Into the base.** Put double sided tape on the battery's underside. Lower the battery, guide and boards in together, USB-C into its notch, "
         "and press the battery down onto the base.", "", i("c2_into_base", "Into the base"), "",
         "17. **Lid.** Line it up with the USB-C notch and press until it snaps in. For a permanent seal, run glue round its edge before you snap it shut "
         "and cure it with the UV torch once it is closed. Without glue, the pry notch on the side opens it.", "", i("c3_lid", "The lid going on"), ""]
    if rect:
        s += ["18. **microSD.** Push the card into the BFF's socket through the slot, then slide `sd_door` in from underneath, grip grooves out, until it clicks.", "",
              i("c3b_sd_door", "The microSD door, from below"), ""]
    s += [i("c4_done", "Finished").strip(), ""]
    return s


def pod_assembly(design, data):
    i = lambda n, alt: "   " + img(design, n, alt)
    A = data["guide_1"]
    B = [w for w in data["guide_2"] if w["kind"] == "holes"]
    seat = data["seat"]
    return ["## 5. Assembly", "",
            "The boards lie end to end, face down for most of the wiring. Every picture from below shows them that way: "
            "it is what you see on the bench with the boards turned over.", "",
            "1. **Prepare the BFF.** Cut the top off its speaker connector with flush cutters, level with the pins.", "", i("p1_bff", "The BFF"), "",
            "2. **Tin the battery pads.** Lay both boards face down, end to end (the XIAO's far end against the BFF). Clean the XIAO's two BAT pads, "
            "flux them and tin them.", "", i("g0_pads", "The two BAT pads"), "",
            "3. **Battery leads.** Solder **B+** and **B-** flat onto the tinned BAT pads, no guides on yet. " + POLARITY +
            " Bend each lead along the boards to the battery side edge, the way the picture shows, and tape both aside with kapton. "
            "From here on the board is live: keep the iron and loose ends away from the BAT pads.", "",
            i("g7_battery", "B+ and B- on the BAT pads, bent out to the battery edge"), "",
            "4. **First guide onto the boards.** Lay `wire_guide_1` on the boards' backs, its holes over the pad holes. Its short walls drop round the boards' four outer corners and along both sides at the joint, so the two boards sit square and end to end without lining them up by eye. Glue it at its corners: its pocket goes round the two battery joints and the leads stay under it. Cure.", "",
            i("g1_guide1", "wire_guide_1 glued on the boards"), "",
            f"5. **Wires {A[0]['no']} to {A[-1]['no']}.** Push one bent end of each through its hole, press the wire into its slot, and the other end through its hole: "
            "D0 to A0 ... D5 to SCL. Dot UV glue along each slot, clear of the holes, and cure.", "", i("g2_wires1", "W1 to W6 in wire_guide_1"), "",
            f"6. **Solder them.** Turn the boards over, flux the pads and solder the twelve joints of {A[0]['no']} to {A[-1]['no']} from the top. Trim flush.", "",
            i("g3_solder1", "The twelve joints"), "",
            f"7. **Second guide.** Turn them face down again. Untape the battery leads. Press `wire_guide_2` onto `wire_guide_1` so **B+** and **B-** drop into their slots (they are open slots, running out at the battery side edge), and glue it there. "
            f"Feed each of {B[0]['no']} to {B[-1]['no']} through its hole (they rise through `wire_guide_1`'s short slots), press it into its slot "
            "and the other end through its hole. Glue them and cure. Last, press **B+** and **B-** into their slots in `wire_guide_2` and glue them too.", "",
            i("g4_guide2", "W7 to W11, B+ and B- in wire_guide_2"), "",
            f"8. **Solder them.** Turn it over, flux the pads and solder the ten joints of {B[0]['no']} to {B[-1]['no']}. Trim flush.", "",
            i("g5_solder2", "The ten joints"), "",
            "   The two guides then fill the 1.3 mm between the boards and the battery:", "", i("g6_section", "A section across both guides"), "",
            "9. **The jumper, J1.** Only now: solder **J1** on top of the BFF from its 5V pad to its 3V pad (its 3V end shares W8's joint). Flux first.", "",
            i("g8_jumper", "J1 on the BFF"), "",
            "10. **Button seat.** Press the seat onto the XIAO's shield: its lips hook over the shield's front, left and right edges and its foot stands on the board.", "",
            i("b1_seat", "The seat on the shield"), "",
            f"11. **Button and its leads.** Off the board, solder **{seat[0]['no']}** to a leg on one side of the button and **{seat[1]['no']}** to a leg on the other "
            "(the switch joins its two sides). Lay the leads along the seat's two grooves and down into D4 and D5 (beside W5 and W6's ends), "
            "put a drop of UV glue in the recess, set the button in it actuator up, and cure.", "", i("b2_button", "The button and its leads in the seat"), "",
            f"12. **Leads to the board.** Solder {seat[0]['no']} into D4 and {seat[1]['no']} into D5, and trim.", "",
            i("b3_solder", "The two joints"), "",
            "13. **Speaker.** The leads run from the notch in the speaker box (under the lid) round the box's end, up beside the XIAO, "
            "and through the two grooves in the seat's wing over the BFF's left end: **S1** in the groove nearer the XIAO, **S2** in the other. "
            "From the wing they cross the cut connector and come down onto its pins from the far side: solder S1 to the pin nearer the amplifier chip "
            "and S2 to the other. Glue them in the grooves. The wing stays clear of the XIAO's microphone: keep glue off it. "
            "Clean the flux off with isopropyl alcohol.", "", i("c0_speaker_leads", "S1 and S2 on the connector's pins"), "",
            "14. **Test** over USB-C before you close anything.", "",
            "15. **Speaker into its box.** The box hangs under the lid: turn the lid over and put the speaker in, its face toward the lid "
            "and its leads out through the notch in the box's side. A duct in the box carries the sound sideways to the grille in the base's wall.", "",
            i("c1_speaker", "The speaker going into the box under the lid"), "",
            "16. **Close the speaker:** glue `speaker_back_cover` over the speaker, UV glue at its corners and round its edge, and seal the lead notch with a drop. "
            "Cure. The box must be airtight for good sound.", "",
            i("c1b_cover", "The speaker closed"), "",
            "17. **Into the base.** One layer of kapton on the battery, double sided tape under it, the battery under `wire_guide_2`, and lower the whole stack in, USB-C to its opening.", "",
            i("c2_into_base", "Into the base"), "",
            "18. **Lid.** Fold the lid over the base, speaker side down, and press it on until it clicks. Press its centre: the button should click then, and not before. "
            "For a permanent seal, glue the edge before you press it on and cure it with the UV torch.", "",
            i("c3_lid", "The lid going on"), "", i("c4_grille", "Done: the speaker grille in the side wall"), ""]


def wearing():
    i = lambda n, alt: "   " + img("circle_smooth_pod", n, alt)
    return ["## 6. Wearing it: the watch and pendant frames", "",
            "**First use:** each latch spring is printed with a tiny tie. Push the pod's latch tooth in firmly with a fingernail until the tie gives, "
            "and press the frame's release button firmly once with the pod out. Trim any stub with a craft knife.", "",
            "**Strap or cord:** thread a 20 mm strap through the watch frame's two loops, or a cord (up to 3 mm) through the pendant frame's loop.", "",
            "**Put the pod in:**", "",
            "1. Hold the pod face up over the frame and line its three lugs up with the frame's three notches (they are spaced unevenly, so it fits one way only).", "",
            i("m1_watch_drop", "Lugs over the notches"), "",
            "2. Drop it in and turn it **anticlockwise** (seen from the front) about 20 degrees until it clicks. You do not touch the button.", "",
            i("m2_watch_turn", "Turn it in"), "",
            i("m3_watch_locked", "Locked; the release button"), "",
            "**Take it out:**", "",
            "1. Take the watch off (or hold the pendant frame).",
            "2. **Press and hold the release button**, turn the pod **clockwise** about 20 degrees (you only need to hold it for the first millimetre or two), and lift it out the front.", "",
            i("m4_release", "Press, turn, lift"), "",
            "The pendant frame works the same way. The USB-C port, the speaker grille and the microSD slot stay open in both frames, so you can charge it and change the card without taking it out.", "",
            i("m5_pendant", "In the pendant frame"), ""]


def doc(design, data):
    pod = design == "circle_smooth_pod"
    out = [f"# Build guide: {TITLE[design]}", "", NOT_TESTED, ""]
    if design == "triangle_tron":
        out += ["The Tron Ares triangle is built exactly like the arc reactor triangle: the same base, boards, wire guide and seat; only the lid and its inlay differ. "
                "The pictures are the arc reactor triangle's.", ""]
    out += ["1. [Prepare](#1-prepare)", "2. [Print the parts](#2-print-the-parts)", "3. [Bill of materials](#3-bill-of-materials)",
            "4. [Cut the wires](#4-cut-the-wires)", "5. [Assembly](#5-assembly)"]
    if pod:
        out += ["6. [Wearing it](#6-wearing-it-the-watch-and-pendant-frames)"]
    out += [""]
    out += prepare(design) + printing(design) + bom(design, data) + cut_list(design, data)
    out += pod_assembly(design, data) + wearing() if pod else flat_assembly(design, data)
    out += ["## Made by", "", "The wire paths, lengths and guides come from `tools/wire_guide/build.py`, the pictures from "
            "`tools/wire_guide/guide3d/render.mjs <design>`, and this page from `tools/wire_guide/make_docs.py`. Change a path there and all three follow.", ""]
    return "\n".join(out)


if __name__ == "__main__":
    for d in TITLE:
        data = json.load(open(os.path.join(HERE, "out", d + ".json")))
        open(os.path.join(ROOT, d, "BUILD.md"), "w").write(doc(d, data))
        print("wrote", d + "/BUILD.md")
