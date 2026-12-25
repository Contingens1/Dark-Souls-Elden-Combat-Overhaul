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
        "bonfire_flag": None,  # 11510992 never gets set. Found 2026-12-23: flag 203 = "rested at bonfire 1511960" (table in the exe,
        # RVA 0x1A325C0; set on resting, not on lighting; checked in game). Use 203 if Godfrey should wait for the bonfire.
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
        # Light wall during the fight in the 5 m gap of the north parapet, right above the bonfire (player, 2026-12-25: she jumps after
        # him when he drops to the bonfire, or can be lured over that edge). Parapet and gap: tools/porty/probe_teren.py; the wall is this
        # map's own boss fog (object o5150, collision 3 x 5 m, + effect 81500), twice, because the gap runs from x 71 to 76.
        "walls": [{"pos": (72.1, 67.0, 299.75), "rot_y": 0.0, "obj_entity": 1500262, "sfx_entity": 1500264},
                  {"pos": (74.9, 67.0, 299.75), "rot_y": 0.0, "obj_entity": 1500265, "sfx_entity": 1500266}],
        "wall_template_obj": "o5150_0000",
        "wall_template_sfx": 1501991,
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
        "reward_lot": 5920,               # MIRACLE["lot"]: Crucible Tremor, given once, by the event, when Devonia dies
        "reward_flag": 11500881,          # MIRACLE["flag"]
    },
    "c5810": {  # Ordovis, Darkroot Garden: a plain field enemy (no boss bar, no victory banner) that does not respawn
        "label": "Ordovis",
        "field_enemy": True,              # apply_portevent: no trigger region, AI on from the start, no bar / Handle Boss Defeat
        "map": "m12_00_00_00",            # event / script name of the block
        # The game reads Darkroot's MSB from m12_00_00_01.msb (the DLC version of the map; m12_00_00_00.msb is a leftover
        # and is never loaded: 11.12 Ordovis placed there did not appear, flag 11200880 stayed 0)
        "msb": "m12_00_00_01",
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
        "reward_lot": 5810,               # RING["lot"]: given once, by the event, when he dies
        "reward_flag": 11200881,          # RING["flag"]
    },
    "c3160": {  # Dragonslayer Armour (DS3 -> DSR), Undead Parish Hellkite bridge (coordinated with REMO scn100198)
        "label": "Dragonslayer Armour",
        "field_enemy": True,              # base event only; apply_c3160_bridge_cutscene.py replaces it (cutscene, bar, banner)
        "map": "m10_01_00_00",
        # player's saved spot (panel Ctrl+Alt+7, er_engine.log 2026-12-11: 20.15 9.43 -29.60 angle 0.555); y = floor under
        # the point: model h1113B1 at y 9.36 (probe_kolizja_pod.py). Matches scn100198 REMO v5 end pose within 5 mm.
        "pos": (20.15, 9.36, -29.60),
        "rot_y": 31.80,                   # panel angle 0.555 rad in degrees: faces down the bridge (same axis as bridge hollows ~30 deg)
        "collision": "h1113B1",           # bridge deck collision (shared with neighbouring bridge hollows c2550_0011..0015)
        "template_chr": "c2550",          # plain bridge hollow to clone (zero draw/disp groups)
        "entity": 1010880,                # free in vanilla m10_01_00_00 MSB
        "npc": 316000,
        "flag_defeated": 11010880,        # free event id and flag in vanilla m10_01_00_00 EMEVD
        "event_base": 11010880,
        # boss bar name, NPC_name FMG (apply_portnames.py)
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

# Ring of the Crucible: Ordovis's reward and the alternative to the Wolf Ring (applied by apply_ring.py).
# All ids are free in vanilla and in the ports' GameParam / EMEVD (work/analizy/ring_crucible).
RING = {
    "accessory": 151,                 # EquipParamAccessory (vanilla ends at 150)
    "wolf_accessory": 146, "wolf_speffect": 2090,   # template; never written
    "speffect": 2400,                 # poise + stamina regen of the ring, HUD icon "slower recovery"
    "speffect_cancel": 2401,          # applied only while both rings are worn
    "poise": 60,                      # player's spec
    "stamina_regen": -5,              # points per second, player's spec
    "wolf_poise": 40,                 # vanilla value of SpEffect 2090
    "combined_poise": 80,             # total with both rings (player's decision): speffect_cancel = 80 - 60 - 40
    "lot": 5810, "lot_template": 1160,
    "flag": 11200881,                 # "ring received", m12_00 group (reset in NG+ together with Ordovis)
    "common_event": 8750,             # watcher in common.emevd for "both rings worn"
    "icon": 4044,                     # EquIcon_4044 in menu.drb
    "icon_rect": (1872, 736, 160, 180),             # empty area of the Icon40 atlas (menu_0.tpf)
    "sort_id": 42,
    "hud_icon": 5025,                 # EquIcon_5025: status icon under the stamina bar
    "hud_rect": (1784, 736, 80, 80),  # also in the empty area of Icon40
    # FMG text: English everywhere, Polish only in the POLISH folder
    "name": ("Ring of the Crucible", "Pierścień Tygla"),
    "summary": ("Poise +60, stamina recovery -5/s", "Równowaga +60, odzyskiwanie energii -5/s"),
    "description": (
        "\nA ring of dim gold, coiled like a horn\nthat never ceased to grow.\n\n"
        "Ordovis, a knight from a land unknown to\nthe gods, kept the memory of the Crucible,\n"
        "where man, beast and dragon were not yet\nparted by the First Flame.\n\n"
        "Poise +60\nStamina recovery -5 per second\nWith the Wolf Ring: poise +80 in total",
        "\nPierścień z matowego złota, zwinięty jak\nróg, który nigdy nie przestał rosnąć.\n\n"
        "Ordovis, rycerz z krainy nieznanej bogom,\nstrzegł pamięci Tygla, w którym człowieka,\n"
        "bestii i smoka nie rozdzielił jeszcze\nPierwszy Płomień.\n\n"
        "Równowaga +60\nOdzyskiwanie energii -5 na sekundę\nZ Pierścieniem Wilka łącznie: równowaga +80",
    ),
}

# Crucible Tremor: Devonia's reward, a new miracle (applied by apply_cud.py). All ids are free in vanilla and in the ports'
# GameParam / EMEVD / SfxBnd (work/analizy/devonia_cud). Balance numbers are design choices (guesses, not Elden Ring
# data), set against Wrath of the Gods (faith 28, 3 uses, 280 magic, radius 4.0, poise damage 20).
MIRACLE = {
    "magic": 5920,                    # Magic and EquipParamGoods id (a spell scroll is a goods row with the same id)
    "magic_template": 5100,           # Gravelord Sword Dance: casting motion type 16; never written
    # The "Attune Magic" list is not built from the inventory: the exe (0x1406f9000) walks ShopLineupParam rows with
    # shopType 2 / equipType 4 and lists a spell when the player owns the goods named by the row's material set.
    "shop": 10067, "shop_template": 10053,          # free id inside the vanilla block; template = Gravelord Sword Dance's row
    "bullet": 12900, "bullet_template": 10100,      # Wrath of the Gods; Magic.refId is s16, so the bullet id must stay low
    "atk": 592000, "atk_template": 19010,           # Wrath of the Gods
    "lot": 5920, "lot_template": 1160,
    "flag": 11500881,                 # "miracle received", m15_00 group (reset in NG+ together with Devonia)
    "faith": 32, "uses": 4, "slots": 1,
    "damage_magic": 240, "damage_stamina": 140,
    "poise_damage": 55,               # the value of Devonia's own wave (AtkParam_Npc 580015)
    "radius_start": 1.4, "radius_end": 3.5, "spread_time": 0.28, "life": 0.30,   # Devonia's: 1.6 -> 4.0, 0.28, 0.30
    "wave_ffx": 200000201, "wave_binder_id": 1361, "wave_scale": 0.875,          # = 3.5 / 4.0
    "wave_sound": 8000,               # the sound of Wrath of the Gods (FFX 20176); Devonia's comes from her own bank
    # Cast glow (FFX 20000 + variation): Heal's light gathering at the hand (vanilla 20070), tinted from its gold to the
    # orange of Devonia's charge. Her own charge glow is shaped for a hammer (flames along its length, swing trails) and
    # looked like a missing weapon in game (player, 2026-12-11). Tint = (green, blue) factors; size 1.2 is a guess.
    "cast_sfx_variation": 96, "cast_ffx": 20096, "cast_binder_id": 1362, "cast_source": 20070,
    "cast_scale": 1.2, "cast_tint": (0.76, 0.38),
    # The casting effect dies with the start clip (6215 / 6315). TAE 114 type 201 is the engine's second casting channel
    # (FFX 20100 + variation): the release clips get it, so the light stays until the hand hits the ground. The clips are
    # shared with the Gravelord Dances, whose variations 45 / 46 have no 201xx effect, so they look as before.
    "release_ffx": 20196, "release_binder_id": 1363, "release_type": 201,
    "release_clips": {6415: 6215, 6515: 6315},      # release clip: start clip whose 114 event gives the hand dummy
    "release_end": 0.77,                            # the cast (TAE 64) fires at 0.73
    "icon": 3073,                     # EquIcon_3073 in menu.drb
    "icon_rect": (166, 1106, 160, 180),             # free cell of the Icon30 atlas (menu_0.tpf)
    "magic_sort_id": 3218, "goods_sort_id": 3057,
    # FMG text: (English, used everywhere; Polish, only in the POLISH folder)
    "text": {
        "name": ("Crucible Tremor", "Wstrząs Tygla"),
        "item_name": ("Miracle: Crucible Tremor", "Cud: Wstrząs Tygla"),
        "summary": ("Golden wave bursts from the struck earth", "Złota fala wyrywa się z uderzonej ziemi"),
        "item_summary": ("Spell scroll for attuning miracle", "Zwój dostrojenia do cudów"),
        "description": (
            "Miracle of the Knights of the Crucible.\nDrive faith into the earth to raise a\ngolden quake all around.\n\n"
            "Before the First Flame brought disparity,\nman, beast and dragon were one in the\nCrucible. Devonia's hammer remembered\n"
            "that age, and so does the ground.",
            "Cud rycerzy Tygla.\nWbij wiarę w ziemię, a wokół zerwie się\nzłoty wstrząs.\n\n"
            "Nim Pierwszy Płomień przyniósł różnicę,\nczłowiek, bestia i smok byli w Tyglu\njednością. Młot Devonii pamiętał\n"
            "tamtą epokę, a ziemia pamięta ją wciąż.",
        ),
    },
}
