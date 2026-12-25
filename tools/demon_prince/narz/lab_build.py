"""lab_build.py - lab overlay: the Prince stands in the arena without AI; an event flag set from outside (mem.py) makes him play a clip or spawns one effect.
  flag 11415900 + i  -> ANIMS[i] on the Prince (his TAE effects, sounds and bullets run as in the fight)
  flag 11415950 + i  -> effect FX[i] on the ground dummy 230 (dmy -1 showed nothing)
  lab_build.py walka : the same flags on top of the SHIPPED fight script (config_lab_walka.toml, folder lab_walka): the demon gets a real target in the fight, then the AI is frozen (panel key 5) and clips are played at will.
      Needed for everything that aims or homes: in the plain lab he never takes a target, not even with the AI on for 3 s in front of the player (12-25).
  flag 11415996 / 997 / 998 -> Prince faces the player / becomes the other demon skin.   Only for config_lab.toml, never shipped."""
import sys; from pathlib import Path
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "scripts"))
import step8_apply_c5020_emevd as ev
OUT = H / "lab/files/event/m14_01_00_00.emevd.dcx"
ANIMS = [3000, 3001, 3003, 3004, 3005, 3006, 3007, 3008, 3009, 3010, 3011, 3012, 3013, 3014, 3015, 3016, 3017, 3018, 3019, 3020, 3021, 3022, 3023, 3024, 3025, 3026, 3027, 3028, 3029,
         4000, 4001, 4002, 4003, 4004, 4005, 4006, 4007, 4008, 4012, 0]
FX = [*range(200000500, 200000520), *range(200000521, 200000540)]
P = 1410881
def source(fight=None):
    t = fight or f"""
from soulstruct.darksouls1r.events import *
from soulstruct.darksouls1r.events.instructions import *

@RestartOnRest(11410880)
def Event_11410880():
    DisableAI(1410880)
    DisableAI(1410881)
    DisableCharacter(1410880)
    DisableCharacter(1410881)
    MAIN.Await(FlagEnabled(11410801))
    WaitFrames(frames=3)
    EnableCharacter({P})
    EnableImmortality({P})
    {ev.mask_lines(P, ev.PRINCE_SKINS[P])}

@RestartOnRest(11410881)
def Event_11410881():
    DisableMapCollision(collision=1413188)
    DisableMapCollision(collision=1413189)
    MAIN.Await(FlagEnabled(11410801))
    WaitFrames(frames=2)
    EnableMapCollision(collision=1413188)
    EnableMapCollision(collision=1413189)
    DisableMapCollision(collision=1413101)
"""
    def one(e, flag, body): return f"""
@RestartOnRest({e})
def Event_{e}():
    WaitFrames(frames=1)
    MAIN.Await(FlagEnabled({flag}))
    DisableFlag({flag})
    {body}
    WaitFrames(frames=5)
    Restart()
"""
    for i, a in enumerate(ANIMS): t += one(11414900 + i, 11415900 + i, f"ForceAnimation({P}, {a}, loop={a == 0})")
    for i, a in enumerate(FX): t += one(11414950 + i, 11415950 + i, f"CreateTemporaryVFX({a}, anchor_entity={P}, anchor_type=CoordEntityType.Character, dummy_id=230)")
    t += one(11414994, 11415994, f"DisableAI({P})") + one(11414995, 11415995, f"EnableAI({P})")   # AI on for a moment = he has a target for aimed bullets; then freeze the AI with panel key 5
    t += one(11414996, 11415996, f"FaceEntity({P}, PLAYER)") + one(11414997, 11415997, f"{ev.mask_lines(P, ev.START_SKINS[P])}") + one(11414998, 11415998, f"{ev.mask_lines(P, ev.PRINCE_SKINS[P])}")
    return t
if __name__ == "__main__":
    if sys.argv[1:] == ["walka"]:
        shipped = ev.encounter_source; ev.encounter_source = lambda *a, **k: source(shipped(*a, **k)); OUT = H / "lab_walka/files/event/m14_01_00_00.emevd.dcx"; OUT.parent.mkdir(parents=True, exist_ok=True)
        try: ev.apply_emevd(ev.DEFAULT_IN, OUT)
        except AssertionError as e: print("self-check of the shipped script skipped:", e)
        c = (H / "config.toml").read_text(encoding="utf-8"); (H / "config_lab_walka.toml").write_text(c.replace('    { enabled = true, name = "c5020_sound"', '    { enabled = true, name = "lab_walka", path = "lab_walka/files" },\n    { enabled = true, name = "c5020_sound"'), encoding="utf-8"); print("built", OUT); sys.exit()
    ev.encounter_source = source
    try: ev.apply_emevd(ev.DEFAULT_IN, OUT)
    except AssertionError as e: print("self-check of the shipped script skipped:", e)
    c = (H / "config.toml").read_text(encoding="utf-8")
    (H / "config_lab.toml").write_text(c.replace('    { enabled = true, name = "c5020_sound"', '    { enabled = true, name = "lab", path = "lab/files" },\n    { enabled = true, name = "c5020_sound"'), encoding="utf-8")
    print(OUT, OUT.stat().st_size, "anims", len(ANIMS))
