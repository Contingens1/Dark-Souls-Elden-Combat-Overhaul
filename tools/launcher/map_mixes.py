"""Map files shared by several options: one file per mix, made from the game's file plus the changes of the options that are on.

The complete file (every option on) is compared with the game's file entry by entry; every difference must belong to exactly
one option (rules in modules.json, "shared_maps"). A mix = the game's file + the differences of its options, so a mix of all
options is the complete file again and a mix of none is the game's file; both are checked at build time.

Rules per file type:
  .luabnd   list of the game's scripts the option changes; "+pattern" = scripts it adds (they are in every mix: a script
            nobody uses does no harm)
  .msb      list of name patterns (fnmatch) of the models, events, regions and parts the option adds, changes or removes
  .emevd    {"events": [event IDs it adds, changes or removes], "init": [numbers found in the lines it adds to or removes from
            the start events 0 and 50]}
"""
from __future__ import annotations

import difflib
import fnmatch
import ntpath
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sfbridge import net_bytes, read_binder, read_file, to_memory  # noqa: E402

SCRIPT_TABLES = (".luagnl", ".luainfo")   # lists of goal names: more names than scripts in use do no harm
START_EVENTS = (0, 50)
MSB_SECTIONS = ("Models", "Events", "Regions", "Parts")


class MixError(Exception):
    pass


# --- scripts -----------------------------------------------------------------------------------------
def binder_entries(sf, path: Path) -> dict[str, bytes]:
    if path.suffix.lower() == ".hkxbhd":   # collision archive: names here, data in the .hkxbdt next to it
        b = sf.BXF3.Read(to_memory(net_bytes(path.read_bytes())), to_memory(net_bytes(path.with_suffix(".hkxbdt").read_bytes())))
    else:
        b = read_binder(sf.BND3, str(path))
    files = list(b.Files)
    out = {ntpath.basename(str(f.Name)).lower(): bytes(f.Bytes.ToArray()) for f in files}
    if len(out) != len(files):
        raise MixError(f"{path}: two entries with the same name")
    b.Dispose()
    return out


class Scripts:
    def __init__(self, sf, full: Path, game: Path, rules: dict):
        self.sf, self.full = sf, full
        self.ours, self.game = binder_entries(sf, full), binder_entries(sf, game)
        changed = {k for k in self.game if self.ours.get(k) != self.game[k] and not k.endswith(SCRIPT_TABLES)}
        self.owned = {o: {s for s in r if s[0] != "+"} for o, r in rules.items()}
        added = {k for k in self.ours if k not in self.game and not k.endswith(SCRIPT_TABLES)}
        adds = {o: {k for k in added for s in r if s[0] == "+" and fnmatch.fnmatchcase(k, s[1:])} for o, r in rules.items()}
        left = added - set().union(*adds.values())
        if left:
            raise MixError(f"added scripts that modules.json does not name: {sorted(left)}")
        named = [s for r in self.owned.values() for s in r]
        if changed - set(named) or len(named) != len(set(named)):
            raise MixError(f"changed scripts {sorted(changed)}, but modules.json names {sorted(named)}")
        self.active = [o for o in rules if self.owned[o] & changed]
        self.passive = [o for o in rules if adds[o] and o not in self.active]   # any mix serves them

    def write(self, on: set[str], out: Path) -> None:
        back = {s for o in self.active if o not in on for s in self.owned[o]}
        if not back:
            out.write_bytes(self.full.read_bytes())
        else:
            b = read_binder(self.sf.BND3, str(self.full))
            for f in b.Files:
                k = ntpath.basename(str(f.Name)).lower()
                if k in back:
                    f.Bytes = to_memory(net_bytes(self.game[k]))
            b.Write(str(out))
            b.Dispose()
        if binder_entries(self.sf, out) != {k: (self.game[k] if k in back else v) for k, v in self.ours.items()}:
            raise MixError(f"{out}: does not hold the expected scripts")


# --- msb ---------------------------------------------------------------------------------------------
def plain(v, depth: int = 0):
    """A .NET value as plain Python data (indices left out: they only follow the order of the entries)."""
    if v is None or isinstance(v, (int, float, str, bool)):
        return v
    t = v.GetType()
    if t.IsEnum or t.IsPrimitive or t.FullName.startswith("System.Numerics"):
        return str(v)
    if t.IsArray:
        return tuple(plain(x, depth + 1) for x in v)
    if depth < 3:
        return tuple((p.Name, plain(p.GetValue(v), depth + 1)) for p in t.GetProperties()
                     if not p.GetIndexParameters() and not p.Name.endswith(("Index", "Indices")))
    return str(v)


def msb_entries(msb) -> dict[tuple, object]:
    out: dict[tuple, object] = {}
    for sec in MSB_SECTIONS:
        for e in getattr(msb, sec).GetEntries():
            n = 0
            while (sec, e.GetType().Name, str(e.Name), n) in out:
                n += 1
            out[sec, e.GetType().Name, str(e.Name), n] = e
    return out


def msb_plain(sf, path: Path) -> dict[tuple, object]:
    return {k: plain(e) for k, e in msb_entries(read_file(sf.MSB1, str(path))).items()}


class Msb:
    passive: list[str] = []

    def __init__(self, sf, full: Path, game: Path, rules: dict):
        self.sf, self.full, self.game = sf, full, game
        self.ours, self.vanilla = msb_plain(sf, full), msb_plain(sf, game)
        self.owner: dict[tuple, str] = {}
        left = []
        for k in self.ours.keys() | self.vanilla.keys():
            if self.ours.get(k) == self.vanilla.get(k):
                continue
            who = [o for o, pats in rules.items() if any(fnmatch.fnmatchcase(k[2], p) for p in pats)]
            if len(who) == 1:
                self.owner[k] = who[0]
            else:
                left.append(f"{k}: {who or 'nobody'}")
        if left:
            raise MixError("msb entries without exactly one owner:\n  " + "\n  ".join(sorted(left)[:20]))
        self.active = [o for o in rules if o in self.owner.values()]

    def write(self, on: set[str], out: Path, rebuild: bool = False) -> None:
        if on >= set(self.active) and not rebuild:
            out.write_bytes(self.full.read_bytes())
            return
        msb = read_file(self.sf.MSB1, str(self.game))
        here, theirs = msb_entries(msb), msb_entries(read_file(self.sf.MSB1, str(self.full)))
        want = dict(self.vanilla)
        for k, o in self.owner.items():
            if o not in on:
                continue
            lst = self._list(msb, k)
            if k in here:
                at = lst.IndexOf(here[k])
                lst.RemoveAt(at)
                want.pop(k)
            else:
                at = lst.Count
            if k in theirs:
                lst.Insert(at, theirs[k])
                want[k] = self.ours[k]
        msb.Write(str(out))
        if msb_plain(self.sf, out) != want:
            raise MixError(f"{out}: the written map is not the game's plus the changes of {sorted(on)}")

    @staticmethod
    def _list(msb, key):
        """The typed list (e.g. msb.Parts.Enemies) that holds entries of this type."""
        param = getattr(msb, key[0])
        for p in param.GetType().GetProperties():
            t = p.PropertyType
            if t.IsGenericType and t.Name.startswith("List") and t.GetGenericArguments()[0].Name == key[1]:
                return p.GetValue(param)
        raise MixError(f"no list for {key}")


# --- emevd -------------------------------------------------------------------------------------------
def event_plain(ev) -> tuple:
    return (str(ev.RestBehavior), tuple((int(i.Bank), int(i.ID), bytes(i.ArgData).hex(), str(i.Layer)) for i in ev.Instructions),
            tuple((int(p.InstructionIndex), int(p.TargetStartByte), int(p.SourceStartByte), int(p.ByteCount), int(p.UnkID)) for p in ev.Parameters))


def emevd_plain(sf, path: Path) -> dict[int, tuple]:
    return {int(e.ID): event_plain(e) for e in read_file(sf.EMEVD, str(path)).Events}


def numbers(line: tuple) -> set[int]:
    b = bytes.fromhex(line[2])
    return set(struct.unpack(f"<{len(b) // 4}i", b[:len(b) // 4 * 4]))


class Emevd:
    passive: list[str] = []

    def __init__(self, sf, full: Path, game: Path, rules: dict):
        self.sf, self.full, self.game, self.rules = sf, full, game, rules
        self.ours, self.vanilla = emevd_plain(sf, full), emevd_plain(sf, game)
        self.owner: dict[int, str] = {}
        self.start: dict[int, list] = {}   # start event -> [(owner, game line index, how many lines go, lines that come)]
        left = []
        for k in sorted(self.ours.keys() | self.vanilla.keys()):
            a, b = self.vanilla.get(k), self.ours.get(k)
            if a == b:
                continue
            if k in START_EVENTS and a and b:
                if a[0] != b[0] or a[2] != b[2]:
                    raise MixError(f"start event {k}: more than its lines changed")
                self.start[k] = []
                for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a[1], b[1], autojunk=False).get_opcodes():
                    if op == "equal":
                        continue
                    lines = [(i, 1, []) for i in range(i1, i2)] + [(i2, 0, [j]) for j in range(j1, j2)]
                    for at, gone, new in lines:
                        nums = numbers(a[1][at] if gone else b[1][new[0]])
                        who = [o for o, r in rules.items() if nums & set(r.get("init", []))]
                        if len(who) == 1:
                            self.start[k].append((who[0], at, gone, new))
                        else:
                            left.append(f"start event {k}, line with {sorted(nums)}: {who or 'nobody'}")
                continue
            who = [o for o, r in rules.items() if k in r.get("events", [])]
            if len(who) == 1:
                self.owner[k] = who[0]
            else:
                left.append(f"event {k}: {who or 'nobody'}")
        if left:
            raise MixError("event changes without exactly one owner:\n  " + "\n  ".join(left[:20]))
        used = set(self.owner.values()) | {x[0] for l in self.start.values() for x in l}
        self.active = [o for o in rules if o in used]

    def write(self, on: set[str], out: Path, rebuild: bool = False) -> None:
        if on >= set(self.active) and not rebuild:
            out.write_bytes(self.full.read_bytes())
            return
        em, full = read_file(self.sf.EMEVD, str(self.game)), read_file(self.sf.EMEVD, str(self.full))
        theirs = {int(e.ID): e for e in full.Events}
        want = dict(self.vanilla)
        ids = [int(e.ID) for e in em.Events]
        for k, o in self.owner.items():
            if o not in on:
                continue
            at = ids.index(k) if k in ids else None
            if at is not None:
                em.Events.RemoveAt(at)
                ids.pop(at)
                want.pop(k)
            if k in theirs:
                at = len(ids) if at is None else at
                em.Events.Insert(at, theirs[k])
                ids.insert(at, k)
                want[k] = self.ours[k]
        for k, changes in self.start.items():
            mine = [c for c in changes if c[0] in on]
            ev, src = em.Events[ids.index(k)], theirs[k]
            lines = list(self.vanilla[k][1])
            for _, at, gone, new in sorted(mine, key=lambda c: (c[1], c[3] or [-1]), reverse=True):
                for _ in range(gone):
                    ev.Instructions.RemoveAt(at)
                    lines.pop(at)
                for j in new:
                    ev.Instructions.Insert(at, src.Instructions[j])
                    lines.insert(at, self.ours[k][1][j])
            want[k] = (want[k][0], tuple(lines), want[k][2])
        em.Write(str(out))
        if emevd_plain(self.sf, out) != want:
            raise MixError(f"{out}: the written events are not the game's plus the changes of {sorted(on)}")


def open_shared(sf, full: Path, game: Path, rules: dict):
    kind = full.name.lower()
    cls = Scripts if ".luabnd" in kind else Msb if kind.endswith((".msb", ".msb.dcx")) else Emevd if ".emevd" in kind else None
    if cls is None:
        raise MixError(f"{full.name}: this file type cannot be mixed")
    return cls(sf, full, game, rules)


def check_ends(shared, full: Path, tmp: Path) -> None:
    """All options on = the complete file, none = the game's file (for msb and emevd; scripts check themselves)."""
    if isinstance(shared, Scripts):
        return
    read = msb_plain if isinstance(shared, Msb) else emevd_plain
    shared.write(set(shared.active), tmp, rebuild=True)
    if read(shared.sf, tmp) != shared.ours:
        raise MixError(f"{full.name}: all options together do not give the complete file")
    shared.write(set(), tmp)
    if read(shared.sf, tmp) != shared.vanilla:
        raise MixError(f"{full.name}: no option does not give the game's file")
    tmp.unlink()
