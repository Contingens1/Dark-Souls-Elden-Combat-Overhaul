"""fxr.py - small author for FXR1 effects (Dark Souls Remastered): layers written in Python -> XML -> WitchyBND -> .ffx

    e = Effect(200000500, life=2.0)                      # life None = lives as long as its bullet / slot ("-1 tick")
    e.light(life, radius, (r, g, b), [(0, 1), (1, 0)])   # point light, curve in 0..1 of the life
    e.card(life, tex, size, colour, alpha, gain=, ...)   # one billboard (block 59)
    e.part(tex, (emit, count, interval), life, size, colour, alpha, emitter=, move=, ...)   # particles (block 71)
    e.multi(tex1, tex2, ...)                             # particles with two scrolling textures (block 70)
    e.mesh(model, ...)                                   # 3D particles (block 108)
    e.trail(...)                                         # ribbon behind a moving effect (block 40)
    e.build(OUT_DIR)
Curves are [(fraction of the life, value)]; ('r', lo, hi) = random per particle. Skeleton, slot counts, field order: from vanilla f0020168 (standing) and
f0020166 (flying). Blend: 0 additive, 2 alpha, 4 additive soft. Orientation: 1 faces the camera, 4 along the motion, 2 fixed (lay flat with rot=(90, 0, 0))."""
import copy, math, os, subprocess, xml.etree.ElementTree as ET
from pathlib import Path

XSI = "{http://www.w3.org/2001/XMLSchema-instance}type"
ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance"); ET.register_namespace("xsd", "http://www.w3.org/2001/XMLSchema")
ROOT = Path(__file__).resolve().parents[4]; D = ROOT / "gemini/pi/tmp_dsr/xml"
WITCHY = r"C:/DSMod/workspace/toolsy/WitchyBND-3.0.1.0-win-x64/WitchyBND.exe"
TICK = "-0.016666668"
SHEET = {20030: (8, 40), 20031: (8, 64), 20035: (8, 64), 20036: (8, 64), 61630: (8, 56), 81441: (8, 40), 20015: (8, 64), 20016: (8, 32), 20018: (8, 64), 20023: (4, 16),
         105: (4, 16), 20044: (8, 32), 50153: (8, 64), 20021: (8, 64), 20009: (4, 16), 20010: (4, 16), 20040: (8, 32), 20042: (8, 32)}
f = lambda v: "0" if abs(v) < 1e-7 else f"{v:.7g}"
_tpl = {}


def template(kind, donor):
    """A deep copy of a vanilla action data block (keeps the field order WitchyBND needs)."""
    if kind not in _tpl:
        for a in ET.parse(D / donor).getroot().iter("ActionData"):
            if a.get(XSI).endswith(f"Data{kind}"): _tpl[kind] = a; break
        else: raise KeyError(kind)
    return copy.deepcopy(_tpl[kind])


def node(t, **at):
    e = ET.Element("FXNode"); e.set(XSI, t); [e.set(k, str(v)) for k, v in at.items()]; return e
def tick(v): return node("TickNode", Tick=TICK if v is None else f(v))
def integer(v): return node("IntNode", Value=v)
def flt(v): return node("FloatNode", Value=f(v))
def e0():
    e = node("EffectCallNode"); ET.SubElement(e, "EffectID").text = "0"; ET.SubElement(e, "Unk").text = "0"; return e
def seq11(pairs, tag="FloatTick", t="FloatSequenceNode11"):
    e = node(t); k = ET.SubElement(e, "Ticks")
    for a in pairs: ET.SubElement(k, tag, a)
    return e
def container(e, flags, kids, modifier=None, data=None):
    c = ET.SubElement(e, "Container"); [c.set(f"UnkFlag{i + 1}", str(v)) for i, v in enumerate(flags)]
    n = ET.SubElement(c, "FXNodes"); [n.append(k) for k in kids]
    if modifier is not None:
        m = ET.SubElement(c, "Modifier"); m.set(XSI, modifier[0])
        for k, v in modifier[1]: ET.SubElement(m, k).text = v
    if data is not None: c.append(data)
    return e
def call(eid, flags, kids, modifier=None):
    e = node("EffectCallNode"); ET.SubElement(e, "EffectID").text = str(eid); container(e, flags, kids, modifier); ET.SubElement(e, "Unk").text = "0"; return e
def act(t, kids=(), modifier=None, data=None): return container(node("ActionCallNode", ActionType=t, Unk=0), (0, 0, 1), kids, modifier, data)


def transform(pos=(0, 0, 0), rot=(0, 0, 0)):
    """A35 with its serialized twin FXModifier1 (quaternion checked against vanilla by the Codex build)."""
    (x, y, z), r = pos, [math.radians(v) / 2 for v in (-rot[0], rot[1], rot[2])]
    def mul(a, b):
        ax, ay, az, aw = a; bx, by, bz, bw = b
        return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
    q = mul((0, 0, math.sin(r[2]), math.cos(r[2])), mul((0, math.sin(r[1]), 0, math.cos(r[1])), (math.sin(r[0]), 0, 0, math.cos(r[0]))))
    u = (1 if any(abs(v) > 1e-6 for v in pos) else 0) | (256 if any(abs(v) > 1e-6 for v in rot) else 0)
    vals = [str(u), "0", "0", f(-x), f(y), f(z), "0", *map(f, q)]
    names = ["Unk1", "Unk2", "Unk3", "OffsetX", "OffsetY", "Unk6", "Unk7", "Unk8", "Unk9", "Unk10", "Unk11"]
    return act(35, [flt(v) for v in (*pos, *rot)], ("FXModifier1_MoveEffect", list(zip(names, vals))))


def a1(): return act(1, [node("Float2Node", X=0, Y=0), zero(), node("Float2Node", X=1, Y=1), zero(), integer(0), integer(0), flt(0)])
def a106(): return act(106, [node("Float2Node", X=0, Y=0), zero(), node("Float2Node", X=1, Y=1), zero(), integer(0), flt(0), zero(), integer(5), seq11([{"Time": "0", "Value": "1"}])])
def zero(): return seq11([{"Time": "0", "Value": "0"}])
def group(life, delay, body, tail, flags=(0, 0, 1), one=1, move=None, tr=None):
    # Container flags are not decoration: 1st = the layer draws or sounds, 2nd = it has a movement action. The game sizes its memory by them; a movement action
    # without the 2nd flag overwrites the heap (crash). Rule holds in all vanilla effects (flagi_kont.py --rule).
    kind = lambda n: n is not None and n.get("ActionType") not in (None, "0")
    flags = (int(kind(body)), int(kind(move)), 1)
    return call(2101, flags, [tick(life), integer(one), act(0), tick(delay), body, tr if tr is not None else transform(), move if move is not None else act(0), integer(one), tail],
                ("FXModifier6_SetLifetimeB", [("Unk1", TICK if life is None else f(life)), ("Unk2", str(one))]))
def listing(t, kids):
    n = {14: 8, 87: 16}[t]; assert 0 < len(kids) <= n
    return act(t, list(kids) + [e0() for _ in range(n - len(kids))], ("FXModifier0_TrimParamList", [("Unk", str(len(kids) - 1))]))


def put(ad, field, v, life=1.0):
    """number -> constant, None -> empty, ('r', lo, hi) -> random, [(fraction, value)] -> curve over the life in seconds"""
    e = ad.find(field) if isinstance(field, str) else field
    assert e is not None, field
    e.clear()
    if v is None: e.set(XSI, "Empty")
    elif isinstance(v, (int, float)): e.set(XSI, "ConstFloat"); e.set("Value", f(v))
    elif isinstance(v, tuple): e.set(XSI, "FieldType25"); e.set("Base", "1"); e.set("Min", f(v[1])); e.set("Max", f(v[2] - v[1]))
    else:
        e.set(XSI, "FloatSequence"); k = ET.SubElement(e, "Ticks")
        for t, x in v: ET.SubElement(k, "FloatTick", {"Time": f(t * life), "Value": f(x)})
def word(ad, **kw):
    for k, v in kw.items(): e = ad.find(k); assert e is not None, k; e.text = str(v)
def colour(ad, prefix, rgb, alpha, gain, life, alpha_mod=1.0):
    """rgb: one colour or [(fraction, (r, g, b))]; gain = DS1R brightness multiplier (number or curve)"""
    keys = rgb if isinstance(rgb, list) else [(0, rgb), (1, rgb)]
    for i, ch in enumerate("RGB"): put(ad, prefix + ch, [(t, c[i]) for t, c in keys], life)
    put(ad, prefix + "A", alpha, life); d = ad.find("DS1RData")
    for ch in "RGB": put(d, "DS1R_ColorMod" + ch, 1)
    put(d, "DS1R_ColorModA", alpha_mod); put(d, "DS1R_ColorModMult", gain, life)
def frames(ad, tex, life, play):
    row, n = SHEET.get(tex, (1, 1)); word(ad, AnimFrameSliceCountPerRow=row, AnimFrameTotalCount=n)
    if n == 1: put(ad, "AnimFrameInitial", None); put(ad, "AnimFrameTimeline", None); return
    a, b, jitter = (*(play or (0, n - 5)), 3)
    put(ad, "AnimFrameInitial", ("r", 0, jitter) if jitter else 0); put(ad, "AnimFrameTimeline", [(0, a), (1, b)] if a != b else a, life)


# emitters: rot of the layer turns them; a cone with angle 0 shoots along local +Z (checked in the lab, see efekty_noc notes)
def _em(kind, donor, speed, angle, **kw):
    a = template(kind, donor)
    for k, v in kw.items(): put(a, k, v) if a.find(k).get(XSI) else word(a, **{k: v})
    put(a, "EmitterDegree", angle or None); put(a, "EmitterSpread", None); put(a, "EmitterSpeed", speed); return a
def cone(speed, angle=30, mode=1): return _em(28, "f0000095.ffx.xml", speed, angle, EmitterDirectionMode=mode)
def circle(radius, speed, angle=30, mode=1, rim=0): return _em(30, "f0000096.ffx.xml", speed, angle, EmitterRadius=radius, EmitterDirectionMode=mode, EmitterDistributionMode=rim)
def sphere(radius, speed, angle=45, mode=1): return _em(31, "f0000080.ffx.xml", speed, angle, EmitterRadius=radius, EmitterMovementMode=mode)
def box(x, y, z, speed, angle=20, dist=1, mode=1): return _em(32, "f0000091.ffx.xml", speed, angle, EmitterSizeX=x, EmitterSizeY=y, EmitterSizeZ=z, EmitterDistributionMode=dist, EmitterMovementMode=mode)
def accel(gravity=0, falloff=None, shift=0):
    a = template(55, "f0000080.ffx.xml"); put(a, "Gravity", gravity or None); put(a, "MovementFalloff", falloff); word(a, PhaseShift=f(shift)); return a
def wobble(gravity=0, turn=15, every=8, falloff=None):
    a = template(84, "f0000099.ffx.xml"); put(a, "Gravity", gravity or None); put(a, "MovementFalloff", falloff); word(a, PhaseShift="0"); put(a, "TurnAngle", turn); word(a, TurnInterval=every); return a
def follow(rate, gravity=0):
    a = template(105, "f0000103.ffx.xml"); put(a, "Gravity", gravity or None); put(a, "MovementFalloff", None); word(a, PhaseShift="0", TurnInterval=5); put(a, "TurnAngle", None); put(a, "FollowRate", rate); return a


class Effect:
    def __init__(self, eid, life, flying=False):
        self.id, self.life, self.flying, self.layers, self.tex = eid, life, flying, [], set()
        self._tr, self._delay = ((0, 0, 0), (0, 0, 0)), 0

    def _group(self, life, delay, body, pos, rot, kids=None):
        self.layers.append(group(life, delay, body, act(79, [e0()] if kids is None else kids), (1, 1, 1), 1, a1(), transform(pos, rot)))

    def light(self, life, radius, rgb, alpha, delay=0, pos=(0, 0, 0), dsr=(1, 1, 1, 10, 10, 10)):   # dsr = the six remaster fields, the same in all 245 vanilla lights
        L = life or 1.0; rows = [{"Time": f(t * L), **{c: f(v) for c, v in zip("RGBA", (*rgb, a))}} for t, a in alpha]
        s = "ColorSequenceNode19" if life else "ColorSequenceNode20"; one = lambda v: seq11([{"Time": "0", "Value": f(v)}])
        rad = seq11([{"Time": f(t * L), "Value": f(v)} for t, v in radius]) if isinstance(radius, list) else one(radius)
        self._group(life, delay, act(24, [seq11(rows, "ColorTick", s), seq11(rows, "ColorTick", s), rad, integer(1), flt(0), one(0), *map(one, dsr), integer(0)]), pos, (0, 0, 0))

    def card(self, life, tex, size, rgb, alpha, gain=1, blend=0, orient=1, spin=None, play=None, delay=0, pos=(0, 0, 0), rot=(0, 0, 0), tall=1.0, depth=0, amod=1.0):
        a = template(59, "f0020166.ffx.xml"); L = life or 1.0; self.tex.add(tex); word(a, TextureID=tex, OrientationMode=orient, BlendMode=blend, Unk1=depth)
        put(a, "ScaleX", size, L); put(a, "ScaleY", [(t, v * tall) for t, v in size] if isinstance(size, list) else size * tall, L)
        put(a, "RotX", None); put(a, "RotY", None); put(a, "RotZ", spin, L); put(a, "UVShiftX", None); put(a, "UVShiftY", None)
        frames(a, tex, L, play); colour(a, "Color", rgb, alpha, gain, L, amod); self._group(life, delay, act(59, data=a), pos, rot)

    def _cluster(self, ap, kind, emit, emitter, move, delay, pos, rot, cap):
        time, count, every = emit; mv = (a106 if self.flying and time is None else a1)()
        n = seq11([{"Time": f(t), "Value": str(int(c))} for t, c in (count if isinstance(count, list) else [(0, count)])], "IntTick", "IntSequenceNode5")
        self.layers.append(call(2023, (1, 1, 1), [tick(time), tick(self.life), integer(0), act(0), act(0), tick(delay), n, integer(-1), tick(every), integer(1), integer(cap),
            act(kind, data=ap), act(int(emitter.get(XSI)[-2:]), data=emitter), act(int(move.get(XSI).split("Data")[1]), data=move), transform(pos, rot), mv, integer(1), act(79, [e0()])]))

    def _common(self, a, life, size, tall, spin, rate, vary, attached, blend, orient, gain, rgb, alpha, depth, amod=1.0):
        word(a, Duration=f(life), DurationMult=1, LifetimeVariance=f(vary), AttachedBool=int(attached), RenderDepth=depth, OrientationMode=orient, BlendMode=blend)
        colour(a, "Color2", rgb, alpha, gain, life, amod); [put(a, "Color1" + c, 1) for c in "RGBA"]

    def part(self, tex, emit, life, size, rgb, alpha, gain=1, emitter=None, move=None, blend=0, orient=1, tall=1.0, scale=("r", .7, 1.3), spin=("r", 0, 6.283), rate=("r", -.6, .6),
             play=None, delay=0, pos=(0, 0, 0), rot=(0, 0, 0), attached=False, vary=0, cap=-1, depth=0, amod=1.0):
        a = template(71, "f0000080.ffx.xml"); self.tex.add(tex); word(a, TextureID=tex); self._common(a, life, size, tall, spin, rate, vary, attached, blend, orient, gain, rgb, alpha, depth, amod)
        put(a, "Scale1X", scale); put(a, "Scale1Y", None); size = size if isinstance(size, list) else [(0, size), (1, size)]
        put(a, "Scale2X", size, life); put(a, "Scale2Y", [(t, v * tall) for t, v in size], life)
        for x in "XY": put(a, "Rot" + x, None); put(a, "RotSpeed" + x, None)
        put(a, "RotZ", spin); put(a, "RotSpeedZ", rate); frames(a, tex, life, play)
        self._cluster(a, 71, emit, cone(0) if emitter is None else emitter, accel() if move is None else move, delay, pos, rot, cap)

    def multi(self, tex1, tex2, emit, life, size, rgb, alpha, gain=1, tex3=0, emitter=None, move=None, blend=4, orient=1, tall=1.0, scale=1, spin=("r", 0, 6.283), rate=None, scroll1=(0, 0),
              scroll2=(.1, .3), scroll3=(0, 0), delay=0, pos=(0, 0, 0), rot=(0, 0, 0), attached=False, vary=0, cap=-1, depth=0):
        a = template(70, "f0000099.ffx.xml"); self.tex |= {t for t in (tex1, tex2, tex3) if t}; word(a, TextureID1=tex1, TextureID2=tex2, TextureID3=tex3)
        self._common(a, life, size, tall, spin, rate, vary, attached, blend, orient, gain, rgb, alpha, depth); size = size if isinstance(size, list) else [(0, size), (1, size)]
        put(a, "Scale1X", scale); put(a, "Scale1Y", None); put(a, "Scale2X", size, life); put(a, "Scale2Y", [(t, v * tall) for t, v in size], life)
        for x in "XY": put(a, "Rot" + x, None); put(a, "RotSpeed" + x, None)
        put(a, "RotZ", spin); put(a, "RotSpeedZ", rate)
        for i, s in ((1, scroll1), (2, scroll2), (3, scroll3)):
            for x, v in zip("XY", s): put(a, f"Tex{i}UVScroll{x}", v or None); put(a, f"Tex{i}UVOffset{x}", ("r", 0, 1) if i > 1 else None)
        self._cluster(a, 70, emit, cone(0) if emitter is None else emitter, accel() if move is None else move, delay, pos, rot, cap)

    def mesh(self, model, emit, life, size, rgb, alpha, gain=1, emitter=None, move=None, blend=2, orient=0, scale=("r", .6, 1.4), spin=("r", 0, 6.283), rate=("r", -6, 6), delay=0, pos=(0, 0, 0), rot=(0, 0, 0), cap=-1):
        a = template(108, "f0000095.ffx.xml"); word(a, ModelID=model, Duration=f(life), DurationMult=1, LifetimeVariance=0, AttachedBool=0, OrientationMode=orient, BlendMode=blend)
        size = size if isinstance(size, list) else [(0, size), (1, size)]; put(a, "Scale1X", scale); put(a, "Scale1Y", None); put(a, "Scale1Z", None)
        for x in "XYZ": put(a, "Scale2" + x, size, life); put(a, "Rot" + x, spin); put(a, "RotSpeed" + x, rate)
        colour(a, "Color2", rgb, alpha, gain, life); [put(a, "Color1" + c, 1) for c in "RGBA"]
        self._cluster(a, 108, emit, emitter, accel() if move is None else move, delay, pos, rot, cap)

    def trail(self, life, tex, width, seconds, rgb, alpha, gain=1, grow=0.0, blend=0, pos=(0, 0, 0), orient=0, fade=(90, 10), delay=0, amod=1.0, sort=0, segs=36, **extra):   # sort: negative = drawn as if nearer to the camera; amod: alpha blending stays see-through at 1
        a = template(40, "f0000194.ffx.xml"); L = life or 1.0; self.tex.add(tex)
        word(a, Duration=f(seconds), TextureID=tex, OrientationMode=orient, BlendMode=blend, TrailThickness=1, TrailMaxTime=f(seconds), TrailLength=segs, DS1R_Unk0=sort, **extra)
        put(a, "TrailFadeIn", fade[0]); put(a, "TrailFadeOut", fade[1])   # constants: they were written as text and ignored until 12-25, the game used the 90 / 10 of the template
        put(a, "Scale1X", None); put(a, "Scale1Y", 1); put(a, "Scale2X", None); put(a, "Scale2Y", width); colour(a, "Color", rgb, alpha, gain, L, amod)
        self._group(life, delay, act(40, data=a), pos, (0, 0, 0))

    def xml(self):
        donor, slot = ("f0020166.ffx.xml", 4) if self.flying else ("f0020168.ffx.xml", 1)
        tree = ET.parse(D / donor); r = tree.getroot(); r.find("filename").text = f"f{self.id:08d}.ffx"; rn = r.find("RootFXNode"); rn.find("EffectID").text = str(self.id)
        # nested lists: up to 8 packs; at most 12 layers in one, vanilla never fills the last places of the 16-slot list
        packs = [group(self.life, 0, act(0), listing(87, self.layers[i:i + 12]), move=a1() if self.flying else None) for i in range(0, len(self.layers), 12)]
        top = group(self.life, 0, act(0), listing(14, packs), move=a1() if self.flying else None)
        main = next(c for c in rn.iter("FXNode") if c.findtext("EffectID") == "2121"); kids = main.find("Container/FXNodes"); assert kids[slot].findtext("EffectID") == "2101"
        for i in range(8):
            if i == slot: kids.remove(kids[i]); kids.insert(i, top)
            elif kids[i].findtext("EffectID") != "0": kids.remove(kids[i]); kids.insert(i, e0())
        end = kids[14]; assert end.get(XSI) == "TickNode", end.attrib      # life of the whole effect; the donors have -1
        if self.life is not None: end.set("Tick", f(self.life))
        # no vanilla sound: the whole action 75 goes (238 of 251 vanilla effects have action 0 here); without its first field alone the game reads a third argument that is not there and crashes
        box = main.find("Container"); box.set("UnkFlag1", "0"); box.set("UnkFlag2", str(int(kids[8].get("ActionType") != "0")))   # 1st flag of 2121 = has a sound
        kids.remove(kids[10]); kids.insert(10, act(0)); assert not [n for n in rn.iter("FXNode") if n.get(XSI) == "SoundIDNode68" or n.get("ActionType") == "75"]
        return tree

    def build(self, out): return build_all([self], out)[0]


def build_all(effects, out):
    """One WitchyBND run for all files (parallel runs disturb each other)."""
    out = Path(out); out.mkdir(parents=True, exist_ok=True); xs = [out / f"f{e.id:08d}.ffx.xml" for e in effects]; ys = [out / f"f{e.id:08d}.ffx" for e in effects]
    for e, x, y in zip(effects, xs, ys):
        for p in (x, y, Path(str(x) + ".bak"), Path(str(y) + ".bak")): p.unlink(missing_ok=True)
        e.xml().write(x, encoding="utf-8", xml_declaration=True)
    q = subprocess.run([WITCHY, "--passive", *map(str, xs)], capture_output=True, text=True, errors="replace")
    for y in ys: assert y.is_file() and y.read_bytes()[:4] == b"FXR\0", (y.name, q.stdout[-1500:] + q.stderr[-500:])
    return ys
