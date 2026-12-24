"""wspolna.py kolizje|buduj|sprawdz [PART ...] - the Demon Prince inside the combined test pack dist/mods/wszystko_proba.
kolizje  lists ID collisions with the bases, writes nothing
buduj    our own steps on top of the shared files of the other packs -> dist/mods/wszystko_proba/files (parts: param sfx mapa msg reszta)
sprawdz  every foreign row / entry / event / part of the bases is still there and byte-identical (same parts)
Bases: m14_01 files and msg/item = files_porty (Firesage lives in the same map); GameParam and CommonEffects = bossy_proba, the topmost pack that has them."""
import hashlib, json, ntpath, re, shutil, struct, sys; from pathlib import Path
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; sys.path[:0] = [str(H / "scripts"), str(H / "narz"), str(R / "tools")]
W = R / "dist/mods/wszystko_proba"; OUT = W / "files"; MY = H / "poc_mod/files"; SND = H / "poc_mod/sound"
PORTY = R / "dist/mods/bossy_nightreign/files_porty"; PROBA = R / "dist/mods/bossy_proba/files"; ENGINE = R / "dist/mods/c0000_er_engine/files"; GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
GP, FX = "param/GameParam/GameParam.parambnd.dcx", "sfx/FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"
MSB, EMEVD, LUA = "map/MapStudio/m14_01_00_00.msb", "event/m14_01_00_00.emevd.dcx", "script/m14_01_00_00.luabnd.dcx"
from sfbridge import load_soulsformats, read_binder, read_file  # noqa: E402
sf = load_soulsformats(); mode, want = sys.argv[1], sys.argv[2:] or ["param", "sfx", "mapa", "msg", "reszta"]
layers = [(n, (W / p).resolve()) for e, n, p in re.findall(r'enabled = (true|false), name = "([^"]+)", path = "([^"]+)"', (W / "config.toml").read_text(encoding="utf-8")) if e == "true" and n != "demon_prince"]


def binder(p):
    """entry ID -> (name, bytes)"""
    b = read_binder(sf.BND3, str(p)); r = {int(f.ID): (ntpath.basename(str(f.Name)).lower(), bytes(f.Bytes.ToArray())) for f in b.Files}; b.Dispose(); return r


def rows(raw):
    """DS1 PARAM (little endian): row ID -> (raw row data, name). Only for comparing, nothing is written with it."""
    strings, data, _, _, count = struct.unpack_from("<IHHHH", raw, 0); L = [struct.unpack_from("<III", raw, 0x30 + 12 * i) for i in range(count)]
    size = L[1][1] - L[0][1] if count > 1 else 0; name = lambda o: raw[o:raw.index(b"\0", o)].decode("shift_jis", "replace") if o else ""
    return {i: (raw[o:o + size] if size else raw[o:strings], name(n)) for i, o, n in L}


def params(p): return {n[:-6]: rows(d) for n, d in binder(p).values() if n.endswith(".param")}


def ints(ev):
    for i in ev.Instructions:
        d = bytes(i.ArgData)
        for o in range(0, len(d) - 3, 4): yield struct.unpack_from("<i", d, o)[0]


def kolizje():
    import step7_apply_c5020_msb as ms, step8b_apply_c5020_fmg as fm, step6_apply_c5020_luabnd as lu
    print("== GameParam: my rows", end=" "); eng, mine, base = params(ENGINE / GP), params(MY / GP), params(PROBA / GP); tot = 0
    for k in mine:
        add = {i for i in mine[k] if i not in eng[k]}; chg = [i for i in mine[k] if i in eng[k] and mine[k][i][0] != eng[k][i][0]]; gone = [i for i in eng[k] if i not in mine[k]]; assert not chg and not gone, (k, chg[:5], gone[:5])
        hit = sorted(add & set(base[k])); tot += len(add)
        if add: print(f"| {k} {len(add)} rows {min(add)}..{max(add)}, taken in the base: {hit or 'none'}", end=" ")
    print("| total", tot)
    for n, p in layers:
        if n != "bossy_proba" and (p / GP).exists():
            o = params(p / GP); miss = {k: [i for i in o[k] if i not in base[k]] for k in o}; dif = {k: [i for i in o[k] if i in base[k] and o[k][i][0] != base[k][i][0]] for k in o}
            print(f"   base against {n}: missing rows { {k: v[:6] for k, v in miss.items() if v} or 'none'}; other values { {k: (len(v), v[:6]) for k, v in dif.items() if v} or 'none'}")
    print("== CommonEffects"); van, my, base = binder(GAME / FX), binder(MY / FX), binder(PROBA / FX); own = {i: v for i, v in my.items() if van.get(i) != v}
    print("   mine:", len(own), "entries", sorted(own)[:3], "..", sorted(own)[-3:], sorted({ntpath.splitext(v[0])[1] for v in own.values()}), "| vanilla entries changed or gone:", [i for i in van if my.get(i) != van[i]] or "none")
    names = {v[0]: i for i, v in base.items()}; print("   taken entry IDs in the base:", [i for i in own if i in base] or "none", "| taken names:", [v[0] for v in own.values() if v[0] in names] or "none")
    po = binder(PORTY / FX); print("   base against files_porty: missing", [i for i in po if i not in base] or "none", "other content", [(i, po[i][0]) for i in po if i in base and base[i] != po[i]] or "none")
    print("== map m14_01"); a, b = read_file(sf.MSB1, str(PORTY / MSB)), read_file(sf.MSB1, str(MY / MSB)); v = read_file(sf.MSB1, str(GAME / MSB)); T = lambda m: [(str(x.Name), int(x.EntityID)) for g in (m.Parts, m.Regions, m.Events) for x in g.GetEntries()]
    vs, bs, ps = set(T(v)), set(T(b)), set(T(a)); add = bs - vs; ids = {e for _, e in add if e > 0}; print("   my entity IDs", sorted(ids), "| taken by files_porty:", sorted(ids & {e for _, e in ps}) or "none", "| my names taken:", sorted({n for n, _ in add} & {n for n, _ in ps}) or "none")
    print("   files_porty adds to vanilla:", sorted(ps - vs)[:12], "removes:", sorted(vs - ps) or "none")
    E = {n: {int(e.ID): e for e in read_file(sf.EMEVD, str(p)).Events} for n, p in (("van", GAME / EMEVD), ("porty", PORTY / EMEVD), ("my", MY / EMEVD))}; ev = set(E["my"]) - set(E["van"]); print("   my events", sorted(ev), "| taken by files_porty:", sorted(ev & set(E["porty"])) or "none", "| files_porty adds", sorted(set(E["porty"]) - set(E["van"])))
    used = sorted({x for e in ev for x in ints(E["my"][e]) if 11410000 <= x < 11420000 and x not in ev} | set(range(11410880, 11410897))); mineall = set(used) | ids; print("   flags I use", used)
    for n, p in layers + [("game", GAME)]:
        for f in sorted((p / "event").glob("*.emevd.dcx")) if (p / "event").exists() else []:
            h = sorted({(int(e.ID), x) for e in read_file(sf.EMEVD, str(f)).Events for x in (*ints(e), int(e.ID)) if x in mineall and x not in (11410800, 11410801)}); print(f"   {n}/{f.name}: uses my IDs {h}") if h else None
    print("== names"); bad = [(d.name, f, i, t) for d in sorted((PORTY / "msg").iterdir()) if d.is_dir() for f, L in fmgs(d / "item.msgbnd.dcx").items() if f in fm.NPC_NAME_FMG_IDS for i, t in L if i in (5020, 5021, 5022) and t]; print("   FMG 18/119 IDs 5020-5022 taken:", bad or "none")
    print("== AI"); from soulstruct.containers import Binder; from soulstruct.base.ai.luainfo import LuaInfo
    for n, p in layers:
        for f in sorted((p / "script").glob("*.luabnd.dcx")) if (p / "script").exists() else []:
            B = Binder.from_path(f); g = {x.goal_id: x.goal_name for x in B.find_entry_by_id(1000001).to_binary_file(LuaInfo).goals} if any(e.entry_id == 1000001 for e in B.entries) else {}; h = [(i, g[i]) for i in lu.GOALS if i in g]; new = sorted(e.name for e in B.entries if re.match(r"(391|316|581|472|580|405)000_battle", e.name)); print(f"   {n}/{f.name}: my goals taken {h or 'none'}, port scripts {new}") if h or "m14_01" in f.name else None


STAMP = H / "work/wspolna_bazy.json"   # hashes of the bases at build time: "sprawdz" says when a base changed later and the pack must be built again
def bases(): return {p.relative_to(R).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in [PROBA / GP, PROBA / FX, PORTY / MSB, PORTY / EMEVD, PORTY / LUA, *sorted((PORTY / "msg").glob("*/item.msgbnd.dcx"))]}


def fmgs(p):
    b = read_binder(sf.BND3, str(p)); r = {int(f.ID): [(int(e.ID), None if e.Text is None else str(e.Text)) for e in read_file(sf.FMG, f.Bytes).Entries] for f in b.Files}; b.Dispose(); return r


def buduj():
    import step5_apply_c5020_gameparam as gp, step6_apply_c5020_luabnd as lu, step7_apply_c5020_msb as ms, step8_apply_c5020_emevd as ev, step8b_apply_c5020_fmg as fm
    if "param" in want: gp.apply_gameparam(PROBA / GP, OUT / GP); print("param ok")
    if "sfx" in want: sfx(); print("sfx ok")
    if "mapa" in want: ms.apply_msb(PORTY / MSB, OUT / MSB); ev.apply_emevd(PORTY / EMEVD, OUT / EMEVD); lu.apply_luabnd(PORTY / LUA, OUT / LUA); print("mapa ok")
    if "msg" in want: print("msg", [fm.apply_fmg_single(d / "item.msgbnd.dcx", OUT / "msg" / d.name / "item.msgbnd.dcx")["labels"][5020] for d in sorted((PORTY / "msg").iterdir()) if d.is_dir()])
    if "reszta" in want:   # files nobody else has: the model, the arena collisions and floor, the sound pack (its anibnd, with the sounds, wins)
        L = [(MY, f) for f in (MY / "map/m14_01_00_00").iterdir()] + [(MY, MY / "chr/c5020.chrbnd.dcx")] + [(SND, f) for f in SND.rglob("*") if f.is_file()]
        for root, f in L:
            rel = f.relative_to(root); assert not any((p / rel).exists() for _, p in layers), rel; (OUT / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, OUT / rel)
        print("copied", len(L))
    STAMP.write_text(json.dumps(bases(), indent=1), encoding="utf-8")


def sfx():
    """our entries (everything in the pack's binder that the game does not have) added to the binder of bossy_proba; taken IDs or names stop it"""
    from sfbridge import net_bytes, to_memory
    van, my = binder(GAME / FX), read_binder(sf.BND3, str(MY / FX)); b = read_binder(sf.BND3, str(PROBA / FX)); ids = {int(f.ID) for f in b.Files}; names = {ntpath.basename(str(f.Name)).lower() for f in b.Files}
    for f in my.Files:
        raw = bytes(f.Bytes.ToArray()); n = ntpath.basename(str(f.Name)).lower()
        if van.get(int(f.ID)) == (n, raw): continue
        assert int(f.ID) not in van and int(f.ID) not in ids and n not in names, (int(f.ID), n); b.Files.Add(sf.BinderFile(f.Flags, f.ID, f.Name, to_memory(net_bytes(raw))))
    L = sorted(list(b.Files), key=lambda f: int(f.ID)); b.Files.Clear(); [b.Files.Add(f) for f in L]; dst = OUT / FX; dst.parent.mkdir(parents=True, exist_ok=True); b.Write(str(dst)); b.Dispose(); my.Dispose()


def sprawdz():
    old, now = json.loads(STAMP.read_text(encoding="utf-8")), bases(); print("bases changed since the build:", [k for k in now if old.get(k) != now[k]] or "none")
    if "param" in want:
        a, b = params(PROBA / GP), params(OUT / GP); same = sum(len(v) for v in a.values()); bad = [(k, i) for k in a for i in a[k] if b[k].get(i, (None,))[0] != a[k][i][0] or b[k][i][1] != a[k][i][1]]; add = [(k, i) for k in b for i in b[k] if i not in a[k]]
        m = params(MY / GP); print(f"GameParam: {len(a)} tables, {same} foreign rows, changed or missing: {bad or 'none'}; added {len(add)}; differ from my tested pack: {[x for x in add if b[x[0]][x[1]][0] != m[x[0]][x[1]][0]] or 'none'}"); assert not bad and set(a) == set(b)
        import step9b_encounter_checks as c; c.check_params(PROBA / GP, OUT / GP); print("  step9b check_params ok (without my rows every table is byte-identical to the base)")
    if "sfx" in want:
        a, b, m = binder(PROBA / FX), binder(OUT / FX), binder(MY / FX); add = [i for i in b if i not in a]; bad = [i for i in a if b.get(i) != a[i]]; print(f"CommonEffects: {len(a)} foreign entries, changed or missing: {bad or 'none'}; added {len(add)}, same as my tested pack: {all(b[i] == m[i] for i in add)}"); assert not bad
        tex = {n for n, _ in b.values()}; fx = {int(n[1:-4]) for n in tex if n.endswith(".ffx")}; mine = {i for i in m if i in add}; assert mine == set(add); print("  every entry sorted by ID:", list(b) == sorted(b), "| effects", len(fx), "| textures", sum(n.endswith(".tpf") for n in tex))
    if "mapa" in want:
        import step9b_encounter_checks as c; c.check_msb(PORTY / MSB, OUT / MSB, True); c.check_emevd(PORTY / EMEVD, OUT / EMEVD, True); c.check_lua(PORTY / LUA, OUT / LUA, True)
        N = lambda p: [(type(x).__name__, str(x.Name)) for g in (lambda m: (m.Models, m.Parts, m.Regions, m.Events))(read_file(sf.MSB1, str(p))) for x in g.GetEntries()]; a, b = N(PORTY / MSB), N(OUT / MSB); print(f"map: {len(a)} foreign models / parts / regions / events, taken out on purpose: {sorted(n for t, n in set(a) - set(b))}, added {len(set(b) - set(a))}; the rest byte-identical (step9b check_msb)")
        a, b = (len(list(read_file(sf.EMEVD, str(p)).Events)) for p in (PORTY / EMEVD, OUT / EMEVD)); print(f"events: {a} foreign, all kept (step9b check_emevd; only the calls of the seven removed Taurus Demons are gone), added {b - a}")
        from soulstruct.containers import Binder; from soulstruct.base.ai.lua import decompile_lua; A, B = Binder.from_path(PORTY / LUA), Binder.from_path(OUT / LUA); print(f"AI: {len(A.entries)} foreign entries, scripts byte-identical (step9b check_lua), now {len(B.entries)}")
        for g in (502001, 502002): t = decompile_lua(next(e.data for e in B.entries if e.name == f"{g}_battle.lua")); print("  ", g, "defines its goal constant:", bool(re.search(rf"^GOAL_DemonPrince{g}_Battle = {g}\b", t if isinstance(t, str) else t.decode("shift_jis_2004", "replace"), re.M)))
    if "msg" in want:
        import step9b_encounter_checks as c, step8b_apply_c5020_fmg as fm; tot = 0
        for d in sorted((PORTY / "msg").iterdir()):
            if not d.is_dir(): continue
            x, y = d / "item.msgbnd.dcx", OUT / "msg" / d.name / "item.msgbnd.dcx"; c.check_names(x, y); L = dict(fmgs(y)[18]); n = [L[i] for i in (5020, 5021, 5022)]; tot += sum(len(v) for v in fmgs(x).values()); assert (n[0] == "Demon Prince") == (d.name.upper() != "POLISH"), d; print("  ", d.name, n)
        print(f"names: {tot} foreign texts kept (step9b check_names)")
    if "reszta" in want:
        L = [f for f in OUT.rglob("*") if f.is_file()]; print("files in the pack:", len(L)); shared = [f.relative_to(OUT).as_posix() for f in L if any((p / f.relative_to(OUT)).exists() for _, p in layers)]; print("shared with other packs:", len(shared), sorted(x for x in shared if not x.startswith("msg")))
        for f in L:
            q = SND / f.relative_to(OUT); q = q if q.exists() else MY / f.relative_to(OUT)
            if f.relative_to(OUT).as_posix() not in shared: assert f.read_bytes() == q.read_bytes(), f
        print("own files identical to my tested pack")


{"kolizje": kolizje, "buduj": buduj, "sprawdz": sprawdz}[mode]()
