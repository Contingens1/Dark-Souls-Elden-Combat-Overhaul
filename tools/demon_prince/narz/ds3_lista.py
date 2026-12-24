"""ds3_lista.py ID... - DS3 effects (decoded JSON): one line per emitting node: life, emission, shape, texture, size, colours, brightness. Colour curves shortened to first / middle / last key."""
import json, sys; from pathlib import Path
D = Path(__file__).resolve().parents[4] / "gemini/demon_prince_efekty/work/decoded_fxr3"
def v(x):
    if isinstance(x, dict):
        k = x.get("keyframes") or x.get("keys")
        if k: k = [k[0], k[len(k) // 2], k[-1]] if len(k) > 3 else k; return "~" + " ".join(f"{(q.get('position', q.get('time', 0)) if isinstance(q, dict) else q[0]):.2f}:{v(q.get('value') if isinstance(q, dict) else q[1])}" for q in k)
        if "value" in x: return v(x["value"]) + ("r" if x.get("modifiers") else "")
        return json.dumps(x)[:90]
    if isinstance(x, list): return "(" + ",".join(v(i) for i in x[:4]) + ")"
    return f"{x:.3g}" if isinstance(x, float) else str(x)
KEY = ("duration", "delay", "particleDuration", "interval", "perInterval", "totalIntervals", "maxConcurrent", "texture", "layer1", "layer2", "sizeX", "sizeY", "width", "length", "size", "scale", "blendMode", "color1", "color2", "color3", "colorMultiplier", "rgbMultiplier", "alphaMultiplier", "bloomColor", "radius", "speed", "acceleration", "gravity", "diffuseColor", "diffuseMultiplier")
def walk(n, d=0):
    for c in n.get("configs", []):
        out = []
        for part in ("nodeAttributes", "emitter", "emitterShape", "particleModifier", "particleAttributes", "appearance", "particleMovement"):
            p = c.get(part)
            if isinstance(p, dict): t = [f"{k}={v(p[k])}" for k in KEY if k in p and p[k] not in (None, 0, 1, -1)]; out += [f"[{part[:9]} {p.get('type')}] " + " ".join(t)] if t else []
        if isinstance(c.get("appearance"), dict): print(" " * d + " | ".join(out)[:900])
    for k in n.get("nodes", []): walk(k, d + 1)
for i in sys.argv[1:]: print("==", i); [walk(n) for n in json.loads((D / f"f{int(i):09d}.json").read_text(encoding="utf-8"))["root"]["nodes"]]
