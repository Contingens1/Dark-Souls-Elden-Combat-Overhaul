"""Single source of truth for placing Godfrey (c4720) and Devonia (c5800) as field bosses on m15 maps, and Ordovis (c5810)
as a non-respawning field enemy in Darkroot Garden (m12_00).

Everything here was measured read-only (docs/nieoficjalne/SPEC_ROZSTAWIENIE_GODFREY_DEVONIA.md):
- positions: player's saved spots (debug panel Ctrl+Alt+7, er_engine.log 2026-12-06), floor confirmed under the point
  by tools/porty/probe_kolizja_pod.py (vertical ray against the game's collision meshes, soulstruct-havok),
- ids: free in the vanilla MSB / EMEVD of each map (work/analizy/rozstawienie_bossow/check_ids.py).
"""
from __future__ import annotations

import math

# port -> placement. rot_y is the panel angle (radians) converted to MSB degrees (cosmetic: the boss turns to the player).
PORTS = {
    "c4720": {  # Godfrey, Anor Londo
        "label": "Godfrey",
        "map": "m15_01_00_00",
        "pos": (215.60, 179.00, 255.16),
        "rot_y": -90.0,                   # faces +x: the corridor, the wall and the lift (player angle convention: -pi/2 = +x)
        "collision": "h0003B1_0000",      # floor under the point: model h0003B1 at y 179.00 (probe_kolizja_pod.py)
        "template_chr": "c2870",          # a plain enemy of this map to clone (all vanilla enemies have zero draw/disp groups)
        "entity": 1510270,
        "region": 1510271,                # sphere that starts the fight
        "trigger_pos": (230.92, 179.00, 255.08),   # where the player stood when walking to the lift, 3 m behind (panel save 233.92 / 255.08)
        "region_radius": 4.0,             # corridor is 6.2 m wide here (probe_korytarz.py)
        # Anor Londo bonfire lit: event 0 2009[3] RegisterBonfire(flag 11510992, entity 1511960). NOT 11510000: that is set by event
        # 11515392 when Ornstein/Smough (1510800/1510810) are dead, so the boss never appeared on a story-skipping save.
        "bonfire_flag": None,  # TEMP isolating test 07.12: real value 11510992
        # DSR dims bonfire o0200_0000 (h0003B1_0000) if an enemy spawns within ~46 m in the MSB or shares its collision, even when
        # disabled (bisect C4/C7/C8/poc_fix, gemini/ognisko_anor_londo/HANDOFF.md). So the MSB entry is parked 280 m away on another
        # collision and warped to `pos` by event 11510880 (WarpCharacterAndCopyFloor, floor of the player).
        "msb_park_pos": (450.00, 140.00, 255.00),
        "msb_park_collision": "h0002B1_0000",
        "appear_delay": 1.0,              # seconds after trigger (light wall already up) before Godfrey warps in and appears (P-8)
        "ai_delay": 1.2,                  # seconds Godfrey stands visible before AI + boss bar activate (short to avoid stiff pose, AI walks in naturally)
        "spawn_region": 1510273,          # Point region at pos / rot_y, warp target
        "hidden_until_trigger": True,     # the boss is not there until the player walks to the lift after lighting the bonfire
        # light wall in the doorway before the lift (corridor narrows to ~3 m at x 238..239.5): collision o5860 (4 m wide, thin box)
        # + the game's own boss-fog light wall SFX 81510, both cloned from the map (o5860_0000 / SFX entity 1511991)
        "walls": [{"pos": (238.4, 179.0, 255.0), "rot_y": 90.0, "obj_entity": 1510272, "sfx_entity": 1510274}],
        "wall_template_obj": "o5860_0000",
        "wall_template_sfx": 1511991,
        "npc": 472000,
        "flag_defeated": 11510880,
        "event_base": 11510880,           # one event; events 11510880..11510883 are free
        "name_id": 4720,                  # NPC_name FMG id shown on the boss bar
        "name_text": "Gwynfrey, Champion of Another Age",
        "name_text_pl": "Gwynfrey, czempion innej epoki",
        "luabnd_src": r"gemini\goldfrey_port\poc_mod\files\script\m18_00_00_00.luabnd.dcx",
        "lua": "472000_battle.lua",
        "lua_src": r"gemini\porty-ai\scripts\472000_battle.lua",  # local AI source, compiled by apply_portai.py
        "goal_id": 472000,
        "goal_name": "Goldfrey472000Battle",
        "chr_sib": "c4720",
    },
    "c5800": {  # Devonia, Sen's Fortress roof
        "label": "Devonia",
        "map": "m15_00_00_00",
        "pos": (71.26, 67.00, 294.10),
        "rot_y": -83.6,                   # faces the stairs (panel angle convention)
        "collision": "h0020B0_0000",      # floor under the point: model h0020B0 at y 67.00
        "template_chr": "c2690",
        "entity": 1500260,
        "region": 1500261,
        # the pot-throwing giant c2860_0001 (entity 1500100; map events 11505110/11505111 fire its pots when the player enters the
        # pot regions 1502700..02): off until Devonia is defeated (found from er_engine.log: anim 3010/3011 every ~23 s at 31..37 m)
        "suppress_entities": [1500100],
        # Roof threshold marked by player (Ctrl+Alt+7: 78.33, 67.00, 291.66): Devonia waits on the roof instead of marching down the stairs.
        "trigger_pos": (78.50, 67.00, 292.50),
        "region_radius": 4.5,
        "npc": 580000,
        "flag_defeated": 11500880,
        "event_base": 11500880,
        "name_id": 5800,
        "name_text": "Devonia, Knight of the Crucible",
        "name_text_pl": "Devonia, rycerz Tygla",  # "Tygiel" is the Polish ER term
        "luabnd_src": r"gemini\c5800_port\poc_mod\files\script\m18_00_00_00.luabnd.dcx",
        "lua": "580000_battle.lua",
        "lua_src": r"gemini\porty-ai\scripts\580000_battle.lua",  # local AI source, compiled by apply_portai.py
        "goal_id": 580000,
        "goal_name": "Crucible580000Battle",
        "chr_sib": "c5800",
    },
    "c5810": {  # Ordovis, Darkroot Garden: a plain field enemy (no boss bar, no victory banner) that does not respawn
        "label": "Ordovis",
        "field_enemy": True,              # apply_portevent: no trigger region, AI on from the start, no bar / Handle Boss Defeat
        "map": "m12_00_00_00",
        # player's saved spot (panel Ctrl+Alt+7, er_engine.log 2026-12-11: 212.99 -10.21 -61.47 angle 3.139); y = floor under
        # the point: model h0041B0 at y -10.17 (probe_kolizja_pod.py)
        "pos": (212.99, -10.17, -61.47),
        "rot_y": 179.85,                  # panel angle 3.139 rad in degrees: faces the way the player looked when saving
        "collision": "h0041B0",           # the MSB collision part of that model (the neighbouring c2330 enemies use it too)
        "template_chr": "c2330",          # a plain enemy of this map to clone
        "entity": 1200880,                # free in the vanilla m12_00 MSB (work/analizy/ordovis_scalenie/check_ids_m12.py)
        "npc": 581000,
        "flag_defeated": 11200880,        # free event id and flag in the vanilla m12_00 EMEVD (same check)
        "event_base": 11200880,
        "lua": "581000_battle.lua",
        "lua_src": r"tools\porty\ordovis\581000_battle.lua",
        "goal_id": 581000,
        "goal_name": "Crucible581000Battle",
        "chr_sib": "c5810",
    },
    "c3160": {  # Dragonslayer Armour (DS3 -> DSR), Undead Parish Hellkite bridge (preliminary: Drake suppressed, boss bar prepared but off)
        "label": "Dragonslayer Armour",
        "field_enemy": True,              # preliminary: no trigger region / no boss bar yet (boss bar + cutscene come later)
        "map": "m10_01_00_00",
        # player's saved spot (panel Ctrl+Alt+7, er_engine.log 2026-12-11: 20.15 9.43 -29.60 angle 0.555); y = floor under
        # the point: model h1113B1 at y 9.36 (probe_kolizja_pod.py)
        "pos": (20.15, 9.36, -29.60),
        "rot_y": 31.80,                   # panel angle 0.555 rad in degrees: faces down the bridge (same axis as bridge hollows ~30 deg)
        "collision": "h1113B1",           # bridge deck collision (shared with neighbouring bridge hollows c2550_0013..0015)
        "template_chr": "c2550",          # plain bridge hollow to clone (zero draw/disp groups)
        "entity": 1010880,                # free in vanilla m10_01_00_00 MSB
        # Spawn trigger before / at the Hellkite bridge cutscene region (1012305, event 11010791):
        # 1010881 is a sphere at the bridge gate (-21.25, 9.47, -101.15; h1116B1), 3 m before 1012305 so c3160 is already
        # enabled before PlayCutscene fires; 1012305 (which also contains player's F7 spot -14.40, 9.54, -89.39) is OR'd in.
        "region": 1010881,                # free in vanilla m10_01_00_00 MSB
        "trigger_pos": (-21.25, 9.47, -101.15),
        "region_radius": 6.0,
        "extra_trigger_regions": [1012305],
        "hidden_until_trigger": True,
        "npc": 316000,
        "flag_defeated": 11010880,        # free event id and flag in vanilla m10_01_00_00 EMEVD
        "event_base": 11010880,
        # Suppress Hellkite Drake (c3430 / c3431) until the future intro cutscene is built:
        # flag 11010900 skips all 26 Drake flyby/firebreath events in Constructor, and 1010300..1010302 disable all 3 Drake parts.
        "enable_flags": [11010900],
        "disable_entities": [1010300, 1010301, 1010302],
        # Prepared NPC_name FMG entries for future boss bar activation (written by apply_portnames.py)
        "name_id": 3160,
        "name_text": "Dragonslayer Armour",
        "name_text_pl": "Zbroja Pogromcy Smoków",
        "lua": "316000_battle.lua",
        "lua_src": r"tools\porty\c3160\316000_battle.lua",
        "goal_id": 316000,
        "goal_name": "Dragonslayer316000Battle",
        "chr_sib": "c3160",
    },
}
