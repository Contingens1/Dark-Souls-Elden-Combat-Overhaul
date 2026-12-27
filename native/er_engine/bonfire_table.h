// Bonfires of the bonfire menu (debug_panel.h): warp ID and English name. IDs from DSR-Gadget (JKAnderson),
// Resources/Bonfires.txt, cut to the ones the game's map scripts register as a bonfire (instruction 2009[3], object ID =
// warp ID - 1000). The map is in the ID (1012962 = m10_01). Those of a boss arena (Nito, Seath ...)
// work before the boss is dead too; the boss then appears as soon as the player enters its trigger area.
#pragma once

namespace dbgpanel {

struct Bonfire { int id; const wchar_t* name; };

static const Bonfire kBonfires[] = {
    {1022960, L"Firelink Shrine"},
    {1812960, L"Undead Asylum: Bonfire 1"},
    {1812961, L"Undead Asylum: Bonfire 2"},
    {1012962, L"Undead Burg"},
    {1012964, L"Undead Parish"},
    {1012961, L"Undead Parish: Sunlight Altar"},
    {1002960, L"Depths"},
    {1402961, L"Blighttown: Swamp"},
    {1402962, L"Blighttown: Bridge"},
    {1402960, L"Quelaag's Domain"},
    {1202961, L"Darkroot Garden"},
    {1602961, L"Darkroot Basin"},
    {1602950, L"The Abyss"},
    {1502961, L"Sen's Fortress"},
    {1512961, L"Anor Londo: Interior"},
    {1512960, L"Anor Londo: Lady of the Darkling"},
    {1512950, L"Anor Londo: Gwynevere"},
    {1512962, L"Anor Londo: Gwyndolin"},
    {1102960, L"Painted World of Ariamis"},
    {1702961, L"Duke's Archives: Cell"},
    {1702960, L"Duke's Archives: Balcony"},
    {1702962, L"Duke's Archives: Elevator"},
    {1702950, L"Crystal Cave: Seath"},
    {1322962, L"Great Hollow"},
    {1322961, L"Ash Lake: Bonfire 1"},
    {1322960, L"Ash Lake: Bonfire 2"},
    {1412961, L"Demon Ruins: Bonfire 1"},
    {1412962, L"Demon Ruins: Bonfire 2"},
    {1412963, L"Demon Ruins: Bonfire 3"},
    {1412964, L"Lost Izalith: Bonfire 1"},
    {1412960, L"Lost Izalith: Bonfire 2"},
    {1412965, L"Lost Izalith: Bonfire 3 (ours, before the Bed of Chaos)"},  // tools/porty/add_bonfire.py; only in packs that have it
    {1412950, L"Lost Izalith: Bed of Chaos"},
    {1302960, L"The Catacombs: Bonfire 1"},
    {1302961, L"The Catacombs: Bonfire 2"},
    {1302962, L"The Catacombs: Entrance"},
    {1312960, L"Tomb of the Giants: Bonfire 1"},
    {1312961, L"Tomb of the Giants: Bonfire 2"},
    {1312950, L"Tomb of the Giants: Nito"},
    {1212961, L"Oolacile Sanctuary"},
    {1212963, L"Sanctuary Garden"},
    {1212962, L"Oolacile Township"},
    {1212964, L"Oolacile Township Dungeon"},
    {1212950, L"Chasm of the Abyss: Manus"},
    {1802960, L"Firelink Altar"},
};
constexpr int kBonfireCount = static_cast<int>(sizeof(kBonfires) / sizeof(kBonfires[0]));

}  // namespace dbgpanel
