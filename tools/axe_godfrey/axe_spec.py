"""Single source of truth for the Axe of Gwynfrey (Elden Ring's Axe of Godfrey) as a player weapon: values from ER EquipParamWeapon 23050000,
model = the axe the boss c4720 carries, both blades whole, at the size of the ER player weapon (wp_a_0755).

Where the numbers come from (ER = vanilla regulation, DSR = the game's own GameParam):
  attackBasePhysics 255 : DSR Greataxe +15 (140 x 2.5 = 350) x ER ratio Axe of Godfrey / Greataxe (165 / 151) = 382 at +5, divided by the 1.5 of the
                          twinkling path. So the axe stands to the common greataxe as it does in ER.
  properStrength 42, properAgility 14 : ER values as they are (they fall between Black Knight 36 / 18 and Demon's Greataxe 46 / 0, Dragon King 50 / 8)
  weight 20             : ER 18.0 against ER Greataxe 13.0 = 1.38 x DSR Greataxe 14 = 19.4, rounded
  correctStrength 68, correctAgility 11, attackBaseStamina 40, saWeaponDamage 50, guard values : DSR Greataxe
  reinforceTypeId 1200  : twinkling titanite to +5, like the Black Knight weapons and Stone Greataxe
  durability 400        : Dragon King Greataxe (ER has no durability): a design choice
  motion values, stamina cost and poise damage of the blows : DSR Greataxe (variation 3200), copied into rows of their own
"""
WEAPON, WEAPON_TEMPLATE = 754000, 753000       # template: Black Knight Greataxe (unique weapon, twinkling path, no infusions)
MODEL, ICON, VARIATION, VARIATION_TEMPLATE = 755, 205, 3205, 3200
FIELDS = {
    "behaviorVariationId": VARIATION, "sortId": 1132, "oldSortId": -1, "weight": 20.0, "correctStrength": 68.0, "correctAgility": 11.0,
    "antiDemonDamageRate": 1.0, "equipModelId": MODEL, "iconId": ICON, "durability": 400, "durabilityMax": 400,
    "attackBasePhysics": 255, "attackBaseStamina": 40, "properStrength": 42, "properAgility": 14, "spAtkcategory": 0,
    "trophySGradeId": -1, "trophySeqId": -1, "reinforceTypeId": 1200, "materialSetId": 1200,
    **{"originEquipWep" + (str(i) if i else ""): WEAPON for i in range(6)},
}
HEAD_RADIUS = .46                               # hit0 of every blow: capsule from model point 100 (middle of the head) to 130 (neck); 97 % of the two-bladed head lies inside, stock axes 81-100 %
LOT, LOT_TEMPLATE = 4720, 1160
FLAG = 11510881                                 # "axe received", m15_01 group: reset in NG+ together with Godfrey (11510880)
PORT, MAP = "c4720", "m15_01_00_00"
# quick test pack only (never for a release): the axe and titanite at once, on any map. The game awards the following lot ids too (4731 then 4732),
# so one award gives both and nothing may ever stand at LOT + 1.
LAB_EVENT, LAB_FLAG, LAB_LOTS = 8790, 11510882, (4731, 4732)
TWINKLING, TWINKLING_COUNT = 1130, 20
ICON_RECT = (1616, 736, 160, 180)               # free cell of the Icon40 atlas (menu_0.tpf), left of the ring's icon
ICON_TEXTURE, ICON_TEXTURE_INDEX, ICON_SPRITE_TEMPLATE = "Icon40", 1, "EquIcon_0146"
NAME_FMGS, SUMMARY_FMGS, DESC_FMGS = (11, 115), (21, 114), (25, 106)
# English everywhere, Polish only in the POLISH folder. The weapon type line and the "Weapon type / Attack type" header are copied from the
# Black Knight Greataxe in each language.
NAME = ("Axe of Gwynfrey", "Topór Gwynfreya")   # the boss is called Gwynfrey in the mod (player, 2026-12-26)
LORE = (
    "Greataxe of Gwynfrey, champion from an\nage that Lordran does not remember.\n\n"
    "Its blades were chipped in wars against\ngiants, and never mended. He needed\nno better edge than his own two arms.",
    "Wielki topór Gwynfreya, czempiona\nz epoki, której Lordran nie pamięta.\n\n"
    "Ostrza wyszczerbiły się w wojnach\nz gigantami i nikt ich nie naprawił.\nZa całą ostrość starczały jego ramiona.",
)
