"""Insert and verify the singleplayer Firesage intro in m14_01_00_00.emevd.dcx."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from soulstruct.darksouls1r.events import EMEVD

EVENT = 11415342
FLAG = 11410099
CUTSCENE = 140199
INSERT_AT = 13
MAP_STEM = "m14_01_00_00"
VANILLA = [
    (1003, 1, (8, 0, 0, 11410410)),
    (1003, 5, (4, 1)),
    (2005, 3, (1411410, 0)),
    (2006, 1, (1411411, 0)),
    (2005, 3, (1411412, 0)),
    (2006, 1, (1411413, 0)),
    (2004, 5, (1410400, 0)),
    (2004, 29, (1410400, 1)),
    (1000, 4, (0,)),
    (2004, 1, (1410400, 0)),
    (3, 0, (1, 1, 0, 11415343)),
    (3, 2, (1, 1, 10000, 1412416)),
    (0, 0, (0, 1, 1)),
    (2004, 1, (1410400, 1)),
    (2003, 11, (1, 1410400, 0, 2230)),
]
EVS = f"""
from soulstruct.darksouls1r.events import *

@RestartOnRest({EVENT})
def Event_{EVENT}():
    SkipLinesIfFlagEnabled(5, {FLAG})
    SkipLinesIfMultiplayer(4)
    SkipLinesIfClient(3)
    PlayCutscene({CUTSCENE}, cutscene_flags=0, player_id=10000)
    WaitFrames(1)
    EnableFlag({FLAG})
"""

def instruction_key(ins):
    return ins.category, ins.index, tuple(ins.args_list)

def event_keys(emevd):
    return {
        eid: (
            event.on_rest_behavior,
            [(instruction_key(ins), tuple(map(repr, ins.event_arg_replacements)))
             for ins in event.instructions],
        )
        for eid, event in emevd.events.items()
    }

def patch(source: Path, target: Path):
    if source.resolve() == target.resolve():
        raise ValueError("Use a separate --out file. The input is read-only.")
    if source.name != MAP_STEM + ".emevd.dcx" or target.name != source.name:
        raise ValueError(f"--in and --out must both be named {MAP_STEM}.emevd.dcx.")
    original = EMEVD.from_path(source)
    intro = EMEVD.from_evs_string(EVS, map_name=MAP_STEM).events[EVENT].instructions
    intro_keys = [instruction_key(ins) for ins in intro]
    if len(intro) != 6 or intro_keys[3] != (2002, 3, (CUTSCENE, 0, 10000)):
        raise ValueError(f"Unexpected compiled intro: {intro_keys!r}")
    expected_keys = VANILLA[:INSERT_AT] + intro_keys + VANILLA[INSERT_AT:]
    event = original.events[EVENT]
    current_keys = [instruction_key(ins) for ins in event.instructions]
    all_sites = [
        (eid, index, instruction_key(ins))
        for eid, map_event in original.events.items()
        for index, ins in enumerate(map_event.instructions)
        if FLAG in ins.args_list or ins.category == 2002 and CUTSCENE in ins.args_list
    ]
    if current_keys == expected_keys:
        allowed = [(EVENT, INSERT_AT + idx, key) for idx, key in enumerate(intro_keys)
                   if FLAG in key[2] or key[0] == 2002 and CUTSCENE in key[2]]
        if all_sites != allowed:
            raise ValueError(f"Intro identifiers also used outside their intended instructions: {all_sites!r}")
    else:
        if current_keys != VANILLA:
            raise ValueError(f"Event {EVENT} differs from the verified vanilla control flow.")
        if FLAG in original.events or all_sites:
            raise ValueError(f"Cutscene or flag identifier collision: {all_sites!r}")
        if any(ins.event_arg_replacements for ins in event.instructions):
            raise ValueError(f"Event {EVENT} has unexpected parameter replacements.")
        event.instructions[INSERT_AT:INSERT_AT] = intro

    wanted = event_keys(original)
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="firesage-emevd-", dir=target.parent) as temp:
        temp_path = Path(temp) / target.name
        original.write(temp_path)
        verified = EMEVD.from_path(temp_path)
        if event_keys(verified) != wanted:
            raise RuntimeError("The written EMEVD differs from the patched instruction table.")
        if verified.dcx_type != original.dcx_type:
            raise RuntimeError("The output DCX type differs from the input.")
        if target.exists():
            if target.read_bytes() != temp_path.read_bytes():
                raise FileExistsError(f"Refusing to overwrite a different file: {target}")
        else:
            temp_path.rename(target)
    print(f"{target.name}: event {EVENT}, intro inserted at {INSERT_AT}, flag {FLAG}.")
    for key in intro_keys:
        print(f"  {key}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="source", type=Path, required=True)
    parser.add_argument("--out", dest="target", type=Path, required=True)
    args = parser.parse_args()
    patch(args.source, args.target)

if __name__ == "__main__":
    main()

