// Debug panel for player tests (included from er_engine.cpp in ER_DIAG=1 and ER_DIAG=2 builds, never in release;
// the tester build ER_DIAG=2 runs it only with [Debug] Panel=1 in er_engine.ini).
// Keyboard only, active while the game window has focus. Keys and sounds: er_panel.ini next to the DLL (written with the
// defaults below if missing, re-read while the game runs). Defaults: plain digits, End / Delete = noclip faster / slower:
//   1 noclip (gravity scale 0 + no map collision + height lock; PageUp / PageDown = up / down while on)
//   2 body hitboxes, H attack hitboxes (only with the debug menu mod in the game folder)
//   3 player cannot die (ChrDbg PlayerNoDead + NoDead flag + HP floor 1)        4 one-shot kills (ChrDbg PlayerExterminate)
//   5 freeze enemy AI (ChrDbg AllNoUpdateAI)         6 enemies do not attack (ChrDbg AllNoAttack)
//   7 save position                                   8 teleport to the saved position
//   9 arena reset: clear the boss-defeated event flags + warp to the last bonfire
//   0 write the panel state to the log
//   F10 freeze time, F11 one frame (hold = keep stepping), Insert slow motion x0.5 / x0.25 / x0.1 / off
//   On screen (debug_hud.h, top right): "name  WŁ. / WYŁ." after each key for 3 s; failures in red.
//   HOME = key menu: Up / Down choose a row, Enter = press the new key, Backspace = no key, Esc = cancel / close, HOME = close.
//   (Num8 / Num2 / Num5 / Num0 work too.)
//   Changes are written to er_panel.ini at once. Sounds=0 (default) turns the beeps off, Hud=0 the on-screen text.
//   F3 adds 1 000 000 souls, F4 adds 15 of every upgrade material.
//   F2 adds every weapon, shield and spell tool (a few per frame).
//   Num9 / Num5 = the right hand weapon +1 / -1 (same upgrade path, within its limit).
//   M = bonfire menu: Up / Down (Left / Right = a page) choose, Enter = warp there with a loading screen, M / Esc = close.
// Offsets are DSR-Gadget's for 1.03 (+0x10 on character fields), checked on this exe in
// docs\nieoficjalne\DZIENNIK_WNIOSKOW.md W-46; every toggle logs the raw flag words it wrote.
#pragma once
#include <tlhelp32.h>
#include "debug_hud.h"
#include "bonfire_table.h"
#include "weapon_table.h"
#include "upgrade_table.h"

namespace dbgpanel {

constexpr ULONG_PTR kChrDbgRva = 0x1C77E59;      // ChrDbg flag bytes (AOB 80 3D .. 00 48 8B 8F, instruction target)
constexpr ULONG_PTR kEventFlagsRva = 0x1C7C5F0;  // global: event flag manager (AOB 48 8B 0D .. 99 33 C2)
constexpr ULONG_PTR kSetEventFlagRva = 0x4F22B0; // FUN_1404f22b0(mgr, int id, char on, char create)
constexpr ULONG_PTR kFlagSlotRva = 0x4F39A0;     // FUN_1404f39a0(mgr, int id, char create) -> block holder (*holder = bit array)
constexpr ULONG_PTR kBonfireWarpRva = 0x4867E0;  // BonfireWarp(obj with *(obj+8) != 0, int action); action 1 = last bonfire
// ChrClassWarp of DSR-Gadget (global pointer, its AOB matched this exe here) and LastBonfire in it: 0xB24 + 0x10 on 1.03.
constexpr ULONG_PTR kChrClassWarpRva = 0x1C74E08;
constexpr int kLastBonfireOff = 0xB34;
// ChrClassBase of DSR-Gadget (its AOB found in this exe at 0x758CF0) -> +0x10 = ChrData2: SoulLevel +0x90, Souls +0x94.
constexpr ULONG_PTR kChrClassBaseRva = 0x1C8A530;
constexpr int kChrData2Off = 0x10, kSoulLevelOff = 0x90, kSoulsOff = 0x94;
constexpr int kSoulsGift = 1000000, kSoulsMax = 999999999;
// The game's ItemGet (DSR-Gadget's AOB, found in this exe at 0x7479E0): inventory = ChrData2 + 0x280.
constexpr ULONG_PTR kItemGetRva = 0x7479E0;
constexpr int kInventoryOff = 0x280, kItemGoods = 0x40000000, kMaterialCount = 15;
// Upgrade materials (DSR-Gadget UpgradeMaterials.txt): Titanite Shard 1000 ... Twinkling Titanite 1130. Embers are left
// out: one-of-a-kind key items.
constexpr int kMaterials[] = {1000, 1010, 1020, 1030, 1040, 1050, 1060, 1070, 1080, 1090, 1100, 1110, 1120, 1130};
// chr+0x294 is NOT ChrFlags1 on this exe (test 2026-12-06: a changing float), so noclip uses the gravity scale of the
// physics controller instead (PosData+0x1E4, see PLAN "Kontroler fizyki").
constexpr int kChrFlags2 = 0x524;                // DrawHit 0x4, NoDead 0x20 (NoDead already used on bosses)
constexpr DWORD kDrawHit = 0x4, kNoDead = 0x20;
constexpr int kPhysGravityScale = 0x1E4;         // float in PosData (ChrMapData+0x28)
constexpr int kChrHealth = 0x3E8;                // int
constexpr int kMapFlags = 0x104;                 // ChrMapData: DisableMapHit 0x10
constexpr DWORD kDisableMapHit = 0x10;
constexpr int kMapWarp = 0x108, kMapWarpX = 0x110, kMapWarpY = 0x114, kMapWarpZ = 0x118, kMapWarpAngle = 0x124;
// ChrDbg indices (DSR-Gadget enum ChrDbg)
constexpr int kDbgPlayerNoDead = 0x0, kDbgPlayerExterminate = 0x1, kDbgAllNoAttack = 0xB, kDbgAllNoUpdateAI = 0xD;
// Boss flags read from the game's m*_*_00_00.emevd: every event with "Handle Boss Defeat" (2003[12]), the flags it sets and
// its own event flag (list: work\analizy\debug_panel\boss_defeats.py). The own flag has to be cleared too, or the death
// event does not run again. 16 = Asylum Demon, 15 = Gwyn, 8 is the gap between 7 and 9, not seen.
constexpr int kBossFlags[] = {
    2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17,
    11000001, 11010001, 11100000, 11200001, 11300001, 11310001, 11400001, 11410001,  // death events of the map bosses
    11500001, 11510001, 11600001, 11700001, 11800001, 11810001,
    11010901, 11010902,                                          // Taurus, Capra (Undead Burg)
    11200900, 11210000, 11210001, 11210002, 11210004, 11210005,  // Moonlight Butterfly, DLC bosses
    11410410, 11410900, 11410901,                                // Demon Ruins / Izalith side bosses
    11510900, 11510902, 11510903,                                // Gwyndolin, Ornstein / Smough phase state
    11600900, 11810900,                                          // m16_00 side boss, Stray Demon
    11500880, 11510880, 11200880};                               // ports: Devonia (m15_00), Godfrey (m15_01), Ordovis (m12_00)
constexpr float kNoclipSpeed = 8.0f;  // m/s for PageUp / PageDown

static BYTE* Base() { return reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)); }

static bool Valid(const void* p) { return reinterpret_cast<ULONG_PTR>(p) > 0x10000; }

static BYTE* Player() {
    __try {
        BYTE* w = *reinterpret_cast<BYTE**>(Base() + 0x1C77E50);
        BYTE* p = Valid(w) ? *reinterpret_cast<BYTE**>(w + 0x68) : nullptr;
        return Valid(p) ? p : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

static BYTE* MapData(BYTE* chr) {
    __try {
        BYTE* m = *reinterpret_cast<BYTE**>(chr + 0x68);
        return Valid(m) ? m : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

static BYTE* PosData(BYTE* chr) {
    BYTE* m = MapData(chr);
    if (!m) return nullptr;
    __try {
        BYTE* p = *reinterpret_cast<BYTE**>(m + 0x28);
        return Valid(p) ? p : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

static DWORD* Dw(BYTE* base, int off) { return reinterpret_cast<DWORD*>(base + off); }

static void BeepAsync(DWORD freq, DWORD ms) {
    struct A { DWORD f, m; };
    CreateThread(nullptr, 0, [](LPVOID a) -> DWORD {
        A v = *static_cast<A*>(a);
        delete static_cast<A*>(a);
        Beep(v.f, v.m);
        return 0;
    }, new A{freq, ms}, 0, nullptr);
}

// ---- er_panel.ini: sounds and keys ---------------------------------------------------------------
enum Action {
    kActNoclip, kActHitbox, kActImmortal, kActOneShot, kActFreezeAI, kActNoAttack, kActPosSave, kActPosLoad, kActArena, kActState, kActAttackBox, kActFreeze, kActSlow, kActSouls, kActMaterials, kActWeapons, kActWeaponUp, kActWeaponDown,
    kActToggleCount,  // everything below is a noclip key
    kActUp = kActToggleCount, kActDown, kActFaster, kActSlower, kActStep, kActMenu, kActBonfire, kActCount
};
constexpr BYTE kModCtrl = 1, kModAlt = 2, kModShift = 4;
// old = the default before the key menu existed; an er_panel.ini from that time that still has it gets the new default.
struct Bind { const char* name; const char* def; const char* old; BYTE vk; BYTE mods; };
static Bind g_bind[kActCount] = {
    {"Noclip", "1", "Ctrl+Alt+1"},        {"Hitboxes", "2", "Ctrl+Alt+2"},       {"PlayerNoDeath", "3", "Ctrl+Alt+3"},
    {"OneShot", "4", "Ctrl+Alt+4"},       {"FreezeAI", "5", "Ctrl+Alt+5"},       {"NoAttack", "6", "Ctrl+Alt+6"},
    {"SavePosition", "7", "Ctrl+Alt+7"},  {"Teleport", "8", "Ctrl+Alt+8"},       {"ArenaReset", "9", "Ctrl+Alt+9"},
    {"LogState", "0", "Ctrl+Alt+0"},      {"AttackHitboxes", "H", "Ctrl+Alt+H"}, {"FreezeTime", "F10", "F10"},
    {"SlowMotion", "Insert", "Insert"},   {"AddSouls", "F3", "F3"},            {"AddMaterials", "F4", "F4"}, {"AddWeapons", "F2", "F2"},
    {"WeaponUp", "Num9", "Num9"},         {"WeaponDown", "Num5", "Num5"},  // not F5-F9: developer keys in er_engine.cpp
    {"NoclipUp", "PageUp", "PageUp"},      {"NoclipDown", "PageDown", "PageDown"},
    {"NoclipFaster", "End", "Home"},      {"NoclipSlower", "Delete", "End"},     {"FrameStep", "F11", "F11"},
    {"MenuKey", "Home", "Home"},          {"BonfireMenu", "M", "M"}};
// Labels of the actions, in the key menu and on the badges (the player reads Polish; the log stays English).
static const wchar_t* const kActLabel[kActCount] = {
    L"Latanie (noclip)", L"Hitboxy postaci",       L"Nieśmiertelność",     L"Jeden cios zabija",
    L"Wrogowie stoją",   L"Wrogowie nie atakują",  L"Zapisz pozycję",      L"Wróć na zapisaną pozycję",
    L"Reset areny",      L"Zapisz stan do logu",   L"Hitboxy ataków",      L"Zatrzymanie czasu",
    L"Zwolnienie czasu", L"Milion dusz",           L"Materiały do ulepszeń", L"Wszystkie bronie", L"Broń +1", L"Broń -1", L"Lot w górę",
    L"Lot w dół",        L"Lot szybciej",          L"Lot wolniej",         L"Klatka po klatce",
    L"Menu klawiszy",    L"Menu ognisk"};
static_assert(kActCount <= dbghud::kMaxRows, "the key menu has one row per action");
static bool g_sounds = false;   // beeps (er_panel.ini [Panel] Sounds); the on-screen text is the default feedback
static bool g_hudOn = true;     // on-screen text (er_panel.ini [Panel] Hud)
static wchar_t g_hudFont[64] = L"Segoe UI";  // [Panel] HudFont: any installed font

struct NamedKey { const char* n; BYTE vk; };
static const NamedKey kNamedKeys[] = {
    {"PageUp", VK_PRIOR}, {"PageDown", VK_NEXT}, {"Home", VK_HOME}, {"End", VK_END}, {"Insert", VK_INSERT},
    {"Delete", VK_DELETE}, {"Space", VK_SPACE}, {"Tab", VK_TAB}};

// "Ctrl+Alt+1", "F10", "Shift+Num5", "Off". False = not understood.
static bool ParseBind(const char* text, BYTE& vk, BYTE& mods) {
    char buf[64];
    strncpy_s(buf, text, _TRUNCATE);
    vk = 0;
    mods = 0;
    char* ctx = nullptr;
    for (char* t = strtok_s(buf, "+ \t", &ctx); t; t = strtok_s(nullptr, "+ \t", &ctx)) {
        if (!_stricmp(t, "Off")) return true;
        if (!_stricmp(t, "Ctrl")) { mods |= kModCtrl; continue; }
        if (!_stricmp(t, "Alt")) { mods |= kModAlt; continue; }
        if (!_stricmp(t, "Shift")) { mods |= kModShift; continue; }
        if (vk) return false;  // two keys
        const int len = static_cast<int>(strlen(t));
        if (len == 1 && isalnum(static_cast<unsigned char>(t[0]))) vk = static_cast<BYTE>(toupper(static_cast<unsigned char>(t[0])));
        else if ((t[0] == 'F' || t[0] == 'f') && atoi(t + 1) >= 1 && atoi(t + 1) <= 12) vk = static_cast<BYTE>(VK_F1 + atoi(t + 1) - 1);
        else if (len == 4 && !_strnicmp(t, "Num", 3) && isdigit(static_cast<unsigned char>(t[3]))) vk = static_cast<BYTE>(VK_NUMPAD0 + t[3] - '0');
        else {
            for (const NamedKey& k : kNamedKeys)
                if (!_stricmp(t, k.n)) vk = k.vk;
            if (!vk) return false;
        }
    }
    return vk != 0;
}

// exact = the modifiers held must be exactly the bound ones (toggles); otherwise extra modifiers are ignored (held keys).
static bool BindDown(int act, bool exact) {
    const Bind& b = g_bind[act];
    if (!b.vk || !(GetAsyncKeyState(b.vk) & 0x8000)) return false;
    BYTE held = 0;
    if (GetAsyncKeyState(VK_CONTROL) & 0x8000) held |= kModCtrl;
    if (GetAsyncKeyState(VK_MENU) & 0x8000) held |= kModAlt;
    if (GetAsyncKeyState(VK_SHIFT) & 0x8000) held |= kModShift;
    return exact ? held == b.mods : (held & b.mods) == b.mods;
}

static void ConfigWriteDefault(const char* path) {
    FILE* f = nullptr;
    if (fopen_s(&f, path, "w") != 0 || !f) return;
    fprintf(f, "; Debug panel. Saved changes apply within a second, also while the game runs.\n"
               "; Keys: Ctrl / Alt / Shift + one of 0-9, A-Z, F1-F12, Num0-Num9, PageUp, PageDown, Home, End, Insert,\n"
               "; Delete, Space, Tab. Off = no key. MenuKey (Home) opens the key menu in the game; there Up / Down choose a row,\n"
               "; Enter changes its key, Backspace sets Off, Home or Esc closes (Num8 / Num2 / Num5 / Num0 work too).\n"
               "[Panel]\n; 1 = beep on every action, 0 = silent (actions are logged in er_engine.log either way)\nSounds=0\n"
               "; 1 = ON / OFF text on screen, top right of the game window, 0 = off\nHud=1\n"
               "; font of the on-screen text (any font installed in Windows)\nHudFont=Segoe UI\n\n[Keys]\n");
    for (const Bind& b : g_bind) fprintf(f, "%s=%s\n", b.name, b.def);
    fclose(f);
}

// Called every tick; looks at the file once a second and reloads it when its write time changes.
static void ConfigTick() {
    static DWORD nextAt = 0;
    static bool loaded = false;
    static FILETIME seen = {};
    const DWORD now = GetTickCount();
    if (loaded && static_cast<int>(now - nextAt) < 0) return;
    nextAt = now + 1000;
    char path[MAX_PATH];
    sprintf_s(path, "%ser_panel.ini", g_dir);
    WIN32_FILE_ATTRIBUTE_DATA fa = {};
    if (!GetFileAttributesExA(path, GetFileExInfoStandard, &fa)) {
        ConfigWriteDefault(path);
        GetFileAttributesExA(path, GetFileExInfoStandard, &fa);
    }
    if (loaded && !CompareFileTime(&fa.ftLastWriteTime, &seen)) return;
    loaded = true;
    seen = fa.ftLastWriteTime;
    // An ini without MenuKey was written before the key menu: what still has the old default gets the new one, once.
    char menuText[64];
    const bool preMenuIni = !GetPrivateProfileStringA("Keys", "MenuKey", "", menuText, sizeof(menuText), path);
    if (preMenuIni) WritePrivateProfileStringA("Panel", "Sounds", "0", path);  // beeps were on only because there was no text on screen
    g_sounds = GetPrivateProfileIntA("Panel", "Sounds", 0, path) != 0;
    g_hudOn = GetPrivateProfileIntA("Panel", "Hud", 1, path) != 0;
    char font[64];
    GetPrivateProfileStringA("Panel", "HudFont", "Segoe UI", font, sizeof(font), path);
    MultiByteToWideChar(CP_ACP, 0, font, -1, g_hudFont, 64);
    for (Bind& b : g_bind) {
        char text[64];
        if (!GetPrivateProfileStringA("Keys", b.name, "", text, sizeof(text), path)) {  // key added by a newer build
            WritePrivateProfileStringA("Keys", b.name, b.def, path);
            strncpy_s(text, b.def, _TRUNCATE);
        }
        if (preMenuIni && !_stricmp(text, b.old) && strcmp(b.old, b.def) != 0) {
            strncpy_s(text, b.def, _TRUNCATE);
            WritePrivateProfileStringA("Keys", b.name, b.def, path);
        }
        if (!ParseBind(text, b.vk, b.mods)) {
            Log("[%7lu ms] PANEL: er_panel.ini: %s=%s not understood, using %s", GetTickCount() - g_t0, b.name, text, b.def);
            ParseBind(b.def, b.vk, b.mods);
        }
    }
    Log("[%7lu ms] PANEL: er_panel.ini loaded (sounds=%d)", GetTickCount() - g_t0, g_sounds ? 1 : 0);
    LogDump();
}

// Feedback of an action: always a log line; optionally a beep (high = on / done, low = off, very low and long = failed).
// The badge on screen comes from the caller (FlashState / Flash) or, for a failure, from Fail.
static void ReportText(const char* msg, DWORD freq, DWORD ms) {
    Log("[%7lu ms] PANEL: %s", GetTickCount() - g_t0, msg);
    LogDump();  // the ring buffer is only written on F8; panel events go straight to the file
    if (g_sounds) BeepAsync(freq, ms);
}

static void Report(bool on, const char* fmt, ...) {
    char msg[512];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(msg, sizeof(msg), fmt, ap);
    va_end(ap);
    ReportText(msg, on ? 1400 : 600, 90);
}

// onScreen: the red badge, in Polish; fmt: the log line.
static void Fail(const wchar_t* onScreen, const char* fmt, ...) {
    char msg[512];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(msg, sizeof(msg), fmt, ap);
    va_end(ap);
    dbghud::Flash(onScreen, L"", dbghud::kToneBad);
    ReportText(msg, 200, 300);
}

// Visit every EnemyIns of WorldChrMan (vtEnemy only; same walk as ScanEnemyAggro).
template <class F> static int ForEachEnemy(F fn) {
    int n = 0;
    __try {
        ULONG_PTR vtEnemy = reinterpret_cast<ULONG_PTR>(Base()) + kEnemyInsVtableRva;
        BYTE* w = *reinterpret_cast<BYTE**>(Base() + 0x1C77E50);
        if (!Valid(w)) return 0;
        int blocks = *reinterpret_cast<int*>(w + 0x28);
        BYTE* arr = *reinterpret_cast<BYTE**>(w + 0x30);
        if (blocks <= 0 || blocks > 64 || !Valid(arr)) return 0;
        for (int b = 0; b < blocks; b++) {
            BYTE* blk = arr + b * 0xE8;
            int cnt = *reinterpret_cast<int*>(blk + 0x48);
            BYTE* ent = *reinterpret_cast<BYTE**>(blk + 0x50);
            if (cnt <= 0 || cnt > 2048 || !Valid(ent)) continue;
            for (int i = 0; i < cnt; i++) {
                BYTE* chr = *reinterpret_cast<BYTE**>(ent + i * 0x38);
                if (!Valid(chr)) continue;
                __try {
                    if (*reinterpret_cast<ULONG_PTR*>(chr) != vtEnemy) continue;
                    fn(chr);
                    ++n;
                } __except (EXCEPTION_EXECUTE_HANDLER) {}
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    return n;
}

static void SetFlagBits(BYTE* chr, int off, DWORD bits, bool on) {
    __try {
        if (on) *Dw(chr, off) |= bits; else *Dw(chr, off) &= ~bits;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// ---- 1: noclip -----------------------------------------------------------------------------------
// The horizontal and vertical movement is set as the Havok proxy velocity in the game's own physics step (NoclipVelocity,
// called at the end of ChrVelDetour). Nothing is teleported: until 2026-12-08 a warp request every frame pinned X / Z /
// facing (no horizontal movement while PageUp was held: guest log, HANG probe 46.9-48.9 s) and the momentum the game keeps
// with gravity off could carry the character with no way to stop it.
static bool g_noclip = false;
static bool g_gravSaved = false;
static float g_gravOrig = 1.f;
static float g_holdY = 0.f;           // height to keep; PageUp / PageDown move it
static float g_noclipDt = 1.f / 60.f;
constexpr float kNoclipLevels[] = {1.f, 2.f, 4.f, 8.f, 16.f};
constexpr int kNoclipLevelCount = 5;
static int g_noclipLevel = 2;  // x4 by default
constexpr float kNoclipRun = 4.0f;    // m/s horizontal at x1

static BYTE* Proxy(BYTE* posData) {
    BYTE* p = *reinterpret_cast<BYTE**>(posData + 0x38);
    return Valid(p) ? p : nullptr;
}

static void NoclipApply(bool on) {
    BYTE* pl = Player();
    BYTE* map = pl ? MapData(pl) : nullptr;
    BYTE* pos = pl ? PosData(pl) : nullptr;
    if (!pl || !map || !pos) { Fail(L"Latanie: brak postaci", "noclip: no player"); g_noclip = false; return; }
    if (on && !g_chrVelHooked) { Fail(L"Latanie niedostępne (brak haka fizyki)", "noclip: physics hook not installed"); g_noclip = false; return; }
    __try {
        float* gs = reinterpret_cast<float*>(pos + kPhysGravityScale);
        float before = *gs;
        if (on) {
            if (!g_gravSaved) { g_gravOrig = *gs > 0.f ? *gs : 1.f; g_gravSaved = true; }
            *gs = 0.f;
            *Dw(map, kMapFlags) |= kDisableMapHit;
            g_holdY = *reinterpret_cast<float*>(pos + 0x14);
        } else {
            if (g_gravSaved) *gs = g_gravOrig;
            g_gravSaved = false;
            *Dw(map, kMapFlags) &= ~kDisableMapHit;
            if (BYTE* proxy = Proxy(pos))  // no leftover momentum
                for (int off : {0x60, 0x64, 0x68}) *reinterpret_cast<float*>(proxy + off) = 0.f;
        }
        Report(on, "noclip %s (gravity scale pos+0x%X %.3f -> %.3f, MapFlags map+0x%X = 0x%08X)", on ? "ON" : "OFF",
               kPhysGravityScale, before, *gs, kMapFlags, *Dw(map, kMapFlags));
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Fail(L"Latanie: błąd zapisu", "noclip: exception while writing");
    }
}

static void NoclipTick(float dt) {
    if (!g_noclip) return;
    BYTE* pl = Player();
    BYTE* map = pl ? MapData(pl) : nullptr;
    BYTE* pos = pl ? PosData(pl) : nullptr;
    if (!pl || !map || !pos) return;
    __try {
        // keep them up: the game writes both again (gravity scale was back at 1.0 in the guest log of 2026-12-07)
        *reinterpret_cast<float*>(pos + kPhysGravityScale) = 0.f;
        *Dw(map, kMapFlags) |= kDisableMapHit;
        float up = 0.f;
        if (BindDown(kActUp, false)) up += 1.f;
        if (BindDown(kActDown, false)) up -= 1.f;
        static bool fastPrev = false, slowPrev = false;
        bool fast = BindDown(kActFaster, false), slow = BindDown(kActSlower, false);
        if ((fast && !fastPrev && g_noclipLevel < kNoclipLevelCount - 1) || (slow && !slowPrev && g_noclipLevel > 0)) {
            g_noclipLevel += (fast && !fastPrev) ? 1 : -1;
            Report(fast, "noclip speed x%.0f", kNoclipLevels[g_noclipLevel]);
            wchar_t speed[24];
            swprintf_s(speed, L"x%.0f", kNoclipLevels[g_noclipLevel]);
            dbghud::Flash(L"Prędkość lotu", speed, dbghud::kToneNeutral);
        }
        fastPrev = fast;
        slowPrev = slow;
        g_noclipDt = dt > 0.005f && dt < 0.05f ? dt : 1.f / 60.f;
        const float y = *reinterpret_cast<float*>(pos + 0x14);
        if (fabsf(g_holdY - y) > 5.f) g_holdY = y;  // the game moved the player (warp, respawn)
        // vertical speed grows slower than the horizontal one (test 2026-12-06: linear made x8 / x16 far too fast):
        // 3 m/s at x1, 5 at x2, 8.5 at x4, 14 at x8, 24 at x16
        g_holdY += up * kNoclipSpeed * 0.375f * powf(kNoclipLevels[g_noclipLevel], 0.75f) * dt;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// End of ChrVelDetour, i.e. after the game (and the engine's own jump code) set this step's velocity and before Havok
// moves the proxy with it. Direction = the game's camera-relative move vector (input ctx +0x10 / +0x18), only while a
// direction is held: no input = no horizontal movement.
static void NoclipVelocity(BYTE* posData, float* out) {
    if (!g_noclip || !posData || posData != ChrPosData()) return;
    __try {
        BYTE* proxy = Proxy(posData);
        if (!proxy) return;
        *reinterpret_cast<float*>(posData + kPhysGravityScale) = 0.f;
        float dx = 0.f, dz = 0.f;
        if (g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1] > 0.04f) {
            float wx = g_inputCtx ? *reinterpret_cast<float*>(g_inputCtx + 0x10) : 0.f;
            float wz = g_inputCtx ? *reinterpret_cast<float*>(g_inputCtx + 0x18) : 0.f;
            const float len = sqrtf(wx * wx + wz * wz);
            if (len > 0.1f) {
                dx = wx / len;
                dz = wz / len;
            } else {  // the game may leave the vector empty in the air
                float yaw = 0.f;
                const char* how = "";
                if (!StickWorldYaw(&yaw, &how)) yaw = *reinterpret_cast<float*>(posData + 0x04);
                dx = -sinf(yaw);
                dz = -cosf(yaw);
            }
        }
        float* v = reinterpret_cast<float*>(proxy + 0x60);
        const float speed = kNoclipRun * kNoclipLevels[g_noclipLevel];
        float vy = (g_holdY - *reinterpret_cast<float*>(posData + 0x14)) / g_noclipDt;
        vy = fmaxf(-60.f, fminf(60.f, vy));
        v[0] = dx * speed;
        v[1] = vy;
        v[2] = dz * speed;
        if (out) { out[0] = v[0]; out[1] = v[1]; out[2] = v[2]; }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// ---- 2 / H: hitboxes -----------------------------------------------------------------------------
// Only with the debug menu mod (Nexus 266) in the game folder: it repairs the game's debug draw (without it nothing is
// drawn and writing the "All Draw Hit" byte crashed the game, DZIENNIK W-52). Body capsules = CHR DBG object byte +0x39.
// Attack volumes = DamageMan byte +0x30, read by FUN_1403cad20 which draws every active damage volume (+0x31 = its text;
// +0x32 / +0x33 are gameplay switches, left alone). The 2026-12-06 breakpoint diagnostics are in
// work\snapshots\HITBOXY_WSTRZYMANE_2026-12-06\.
constexpr ULONG_PTR kDbgObjRva = 0x1C77E88, kDamageManRva = 0x1C7A050;
constexpr ULONG_PTR kModPatchRva = 0x3CA864;  // one of the places the mod patches (its DamageMan menu init)

static bool DebugMenuModPresent() {
    static const BYTE kOriginal[] = {0x4C, 0x8D, 0x46, 0x30, 0x41, 0xB1, 0x01};
    __try {
        return memcmp(Base() + kModPatchRva, kOriginal, sizeof(kOriginal)) != 0;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
}

// Returns the new state (1 / 0), or -1 when nothing was toggled.
static int HitboxToggle(bool attack) {
    const char* what = attack ? "attack" : "body";
    if (!DebugMenuModPresent()) {
        Fail(L"Hitboxy działają tylko z debug.bat", "%s hitboxes: need the debug menu mod (game copy, GRACZ\\uruchom\\hitbox_2_z_naszym.bat)", what);
        return -1;
    }
    __try {
        BYTE* obj = *reinterpret_cast<BYTE**>(Base() + (attack ? kDamageManRva : kDbgObjRva));
        if (!Valid(obj)) { Fail(L"Hitboxy: gra jeszcze się ładuje", "%s hitboxes: game object not there yet", what); return -1; }
        BYTE* flag = obj + (attack ? 0x30 : 0x39);
        const BYTE before = *flag;
        *flag = before ? 0 : 1;
        Report(*flag != 0, "%s hitboxes %s (byte was %u)", what, *flag ? "ON" : "OFF", before);
        return *flag ? 1 : 0;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Fail(L"Hitboxy: błąd", "%s hitboxes: exception", what);
        return -1;
    }
}

// ---- time: slow motion, freeze, frame step -------------------------------------------------------
// Animation speed of the player and every enemy (ChrIns+0x68 -> +0x18 -> +0xA8), so moves, their hit windows and root
// motion slow down or stop together. Projectiles, particles, gravity and the engine's own timers keep real time.
constexpr float kSlowLevels[] = {1.f, 0.5f, 0.25f, 0.1f};
static int g_slowLevel = 0;
static bool g_frozen = false;
static int g_stepFrames = 0;
static bool g_timeDirty = false;  // some character still has a speed other than 1

static void WriteAnimSpeed(BYTE* chr, float s) {
    __try {
        BYTE* map = MapData(chr);
        BYTE* anim = map ? *reinterpret_cast<BYTE**>(map + 0x18) : nullptr;
        if (Valid(anim)) *reinterpret_cast<float*>(anim + 0xA8) = s;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

static void TimeSlower() {
    if (g_frozen) g_frozen = false;  // Insert always gets time moving again
    g_slowLevel = (g_slowLevel + 1) % 4;
    Report(g_slowLevel != 0, "time speed x%.2f", kSlowLevels[g_slowLevel]);
}

static void TimeFreeze() {
    g_frozen = !g_frozen;
    Report(g_frozen, "time %s", g_frozen ? "FROZEN" : "running");
}

// Only while frozen: a press advances one frame; held longer than 0.4 s it keeps stepping. (It used to freeze running
// time, so F11 pressed right after F10 froze the game again at once.)
static void TimeTick(bool stepDown) {
    static bool prev = false;
    static DWORD downAt = 0, lastAt = 0;
    const DWORD now = GetTickCount();
    if (!g_frozen) stepDown = false;
    if (stepDown && !prev) {
        g_stepFrames = 1;
        downAt = lastAt = now;
    } else if (stepDown && now - downAt > 400 && now - lastAt > 80) {
        g_stepFrames = 1;
        lastAt = now;
    }
    prev = stepDown;
    float scale = g_frozen ? 0.f : kSlowLevels[g_slowLevel];
    if (g_stepFrames > 0) { scale = 1.f; --g_stepFrames; }
    if (scale == 1.f && !g_timeDirty) return;  // normal speed: leave the game's and the engine's own speeds alone
    g_dbgTimeScale = scale;
    // direct write, also for the player: the engine's AnimSpeedPtr rejects a speed of 0, so SetAnimSpeed could not
    // undo a freeze (player stuck for the rest of the session, test 2026-12-08)
    if (BYTE* pl = Player()) WriteAnimSpeed(pl, scale);
    ForEachEnemy([scale](BYTE* chr) { WriteAnimSpeed(chr, scale); });
    g_timeDirty = scale != 1.f;
}

// ---- 3-6: ChrDbg flags ---------------------------------------------------------------------------
static bool g_immortal = false;

// Returns the new state (1 / 0), or -1 on an exception.
static int DbgToggle(int idx, const char* name) {
    __try {
        BYTE* f = Base() + kChrDbgRva + idx;
        *f = *f ? 0 : 1;
        Report(*f != 0, "ChrDbg.%s (+0x%X) = %u", name, idx, *f);
        if (idx == kDbgPlayerNoDead) {  // test 2026-12-06: ChrDbg alone left a rare death animation; add NoDead + HP floor
            g_immortal = *f != 0;
            if (BYTE* pl = Player()) SetFlagBits(pl, kChrFlags2, kNoDead, g_immortal);
        }
        return *f ? 1 : 0;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Fail(L"Nie udało się przełączyć", "ChrDbg.%s: exception", name);
        return -1;
    }
}

static void ImmortalTick() {
    if (!g_immortal) return;
    BYTE* pl = Player();
    if (!pl) return;
    __try {
        *Dw(pl, kChrFlags2) |= kNoDead;
        int* hp = reinterpret_cast<int*>(pl + kChrHealth);
        if (*hp < 1) *hp = 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// ---- 7-8: position -------------------------------------------------------------------------------
static bool g_saved = false;
static float g_savedPos[3], g_savedAngle;

// The saved position survives restarts of the game: er_panel_pos.txt next to the DLL ("x y z angle"). It is only meaningful in the
// map it was saved in (no map id is stored).
static bool PosFile(char* path, size_t n) {
    HMODULE hm = nullptr;
    if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                            reinterpret_cast<LPCSTR>(&PosFile), &hm))
        return false;
    DWORD len = GetModuleFileNameA(hm, path, static_cast<DWORD>(n));
    if (!len || len >= n) return false;
    char* slash = strrchr(path, '\\');
    if (!slash || static_cast<size_t>(slash - path) + 20 > n) return false;
    strcpy_s(slash + 1, n - (slash + 1 - path), "er_panel_pos.txt");
    return true;
}

static void PosFileWrite() {
    char path[MAX_PATH];
    if (!PosFile(path, sizeof(path))) return;
    FILE* f = nullptr;
    if (fopen_s(&f, path, "w") == 0 && f) {
        fprintf(f, "%.6f %.6f %.6f %.6f\n", g_savedPos[0], g_savedPos[1], g_savedPos[2], g_savedAngle);
        fclose(f);
    }
}

static void PosFileLoad() {
    char path[MAX_PATH];
    if (!PosFile(path, sizeof(path))) return;
    FILE* f = nullptr;
    if (fopen_s(&f, path, "r") != 0 || !f) return;
    float v[4];
    if (fscanf_s(f, "%f %f %f %f", &v[0], &v[1], &v[2], &v[3]) == 4) {
        g_savedPos[0] = v[0]; g_savedPos[1] = v[1]; g_savedPos[2] = v[2]; g_savedAngle = v[3];
        g_saved = true;
        Log("[%7lu ms] PANEL: saved position loaded from file: %.2f %.2f %.2f angle %.3f", GetTickCount() - g_t0, v[0], v[1], v[2], v[3]);
    }
    fclose(f);
}

static void PosSave() {
    BYTE* pl = Player();
    BYTE* pos = pl ? PosData(pl) : nullptr;
    if (!pos) { Fail(L"Zapis pozycji: brak postaci", "save position: no player"); return; }
    __try {
        g_savedPos[0] = *reinterpret_cast<float*>(pos + 0x10);
        g_savedPos[1] = *reinterpret_cast<float*>(pos + 0x14);
        g_savedPos[2] = *reinterpret_cast<float*>(pos + 0x18);
        g_savedAngle = *reinterpret_cast<float*>(pos + 0x04);
        g_saved = true;
        PosFileWrite();
        Report(true, "position saved: %.2f %.2f %.2f angle %.3f", g_savedPos[0], g_savedPos[1], g_savedPos[2], g_savedAngle);
        dbghud::Flash(L"Pozycja zapisana", L"", dbghud::kToneNeutral);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Fail(L"Zapis pozycji: błąd", "save position: exception");
    }
}

static void PosTeleport() {
    PosFileLoad();  // the file may have been edited since (scripted tests); SavePosition writes it too
    BYTE* pl = Player();
    BYTE* map = pl ? MapData(pl) : nullptr;
    if (!map) { Fail(L"Powrót: brak postaci", "teleport: no player"); return; }
    if (!g_saved) { Fail(L"Najpierw zapisz pozycję", "teleport: no saved position (SavePosition key first)"); return; }
    if (g_noclip) { g_noclip = false; NoclipApply(false); }  // the noclip height lock would fight the warp
    __try {
        *reinterpret_cast<float*>(map + kMapWarpX) = g_savedPos[0];
        *reinterpret_cast<float*>(map + kMapWarpY) = g_savedPos[1];
        *reinterpret_cast<float*>(map + kMapWarpZ) = g_savedPos[2];
        *reinterpret_cast<float*>(map + kMapWarpAngle) = g_savedAngle;
        *(map + kMapWarp) = 1;
        Report(true, "teleport requested to %.2f %.2f %.2f", g_savedPos[0], g_savedPos[1], g_savedPos[2]);
        dbghud::Flash(L"Powrót na zapisaną pozycję", L"", dbghud::kToneNeutral);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Fail(L"Powrót: błąd", "teleport: exception");
    }
}

// ---- F3: souls -----------------------------------------------------------------------------------
static void AddSouls() {
    __try {
        BYTE* base = *reinterpret_cast<BYTE**>(Base() + kChrClassBaseRva);
        BYTE* data = Valid(base) ? *reinterpret_cast<BYTE**>(base + kChrData2Off) : nullptr;
        if (!Valid(data) || !Player()) { Fail(L"Dusze: brak postaci", "souls: no player"); return; }
        const int level = *reinterpret_cast<int*>(data + kSoulLevelOff);
        int* souls = reinterpret_cast<int*>(data + kSoulsOff);
        const int before = *souls;
        // an impossible level or count means the address is wrong for this exe: write nothing
        if (level < 1 || level > 999 || before < 0 || before > kSoulsMax) {
            Fail(L"Dusze: zły adres, nic nie zmieniono", "souls: unexpected level %d souls %d", level, before);
            return;
        }
        *souls = before > kSoulsMax - kSoulsGift ? kSoulsMax : before + kSoulsGift;
        Report(true, "souls %d -> %d (level %d)", before, *souls, level);
        wchar_t value[24];
        swprintf_s(value, L"%d", *souls);
        dbghud::Flash(L"Dusze", value, dbghud::kToneOn);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Fail(L"Dusze: błąd", "souls: exception");
    }
}

// ---- F4: upgrade materials -----------------------------------------------------------------------
static void AddMaterials() {
    __try {
        BYTE* base = *reinterpret_cast<BYTE**>(Base() + kChrClassBaseRva);
        BYTE* data = Valid(base) ? *reinterpret_cast<BYTE**>(base + kChrData2Off) : nullptr;
        if (!Valid(data) || !Player()) { Fail(L"Materiały: brak postaci", "materials: no player"); return; }
        const int level = *reinterpret_cast<int*>(data + kSoulLevelOff);
        if (level < 1 || level > 999) {  // wrong address for this exe: call nothing
            Fail(L"Materiały: zły adres, nic nie dodano", "materials: unexpected level %d", level);
            return;
        }
        // The four flags are the ones the game's own calls pass (e.g. 0x3F8859). Returns the inventory slot, or -1 when the
        // stack reached its limit (the count is cut to it) or nothing could be added.
        using ItemGetFn = int(__fastcall*)(void*, int, int, int, char, char, char, char);
        ItemGetFn get = reinterpret_cast<ItemGetFn>(Base() + kItemGetRva);
        constexpr int kKinds = static_cast<int>(sizeof(kMaterials) / sizeof(kMaterials[0]));
        int full = 0;
        for (int id : kMaterials)
            if (get(data + kInventoryOff, kItemGoods, id, kMaterialCount, 1, 1, 0, 1) < 0) full++;
        Report(true, "materials: +%d of each of %d upgrade materials, %d at the limit", kMaterialCount, kKinds, full);
        wchar_t value[24];
        if (!full) swprintf_s(value, L"+%d", kMaterialCount);
        else if (full == kKinds) wcscpy_s(value, L"pełny stos");
        else swprintf_s(value, L"+%d (pełne: %d)", kMaterialCount, full);
        dbghud::Flash(L"Materiały do ulepszeń", value, full == kKinds ? dbghud::kToneNeutral : dbghud::kToneOn);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Fail(L"Materiały: błąd", "materials: exception");
    }
}

// ---- F2: every weapon ----------------------------------------------------------------------------
static int g_weaponNext = -1;  // index of the next weapon to give, -1 = not giving

// A few per tick, so one press does not stall the game with ~200 pickups in a single frame.
static void WeaponsTick() {
    if (g_weaponNext < 0) return;
    __try {
        BYTE* base = *reinterpret_cast<BYTE**>(Base() + kChrClassBaseRva);
        BYTE* data = Valid(base) ? *reinterpret_cast<BYTE**>(base + kChrData2Off) : nullptr;
        const int level = Valid(data) && Player() ? *reinterpret_cast<int*>(data + kSoulLevelOff) : 0;
        if (level < 1 || level > 999) {
            g_weaponNext = -1;
            Fail(L"Bronie: brak postaci", "weapons: no player, level %d", level);
            return;
        }
        using ItemGetFn = int(__fastcall*)(void*, int, int, int, char, char, char, char);
        ItemGetFn get = reinterpret_cast<ItemGetFn>(Base() + kItemGetRva);
        for (int n = 0; n < 4 && g_weaponNext < kWeaponCount; n++)
            get(data + kInventoryOff, 0, kWeapons[g_weaponNext++], 1, 1, 1, 0, 1);
        if (g_weaponNext >= kWeaponCount) {
            g_weaponNext = -1;
            Report(true, "weapons: gave %d", kWeaponCount);
            wchar_t value[16];
            swprintf_s(value, L"+%d", kWeaponCount);
            dbghud::Flash(L"Wszystkie bronie", value, dbghud::kToneOn);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        g_weaponNext = -1;
        Fail(L"Bronie: błąd", "weapons: exception");
    }
}

static void AddWeapons() {
    if (g_weaponNext < 0) g_weaponNext = 0;
}

// ---- Num9 / Num5: upgrade level of the right hand weapon -------------------------------------------
// EquipGameData starts where the inventory does (data + kInventoryOff). Layout from metal-crow's Dark-Souls-1-Overhaul
// (PlayerInsStruct.h): inventory index and item ID per equipment slot, and the inventory entries (category, ID, ...).
constexpr int kEquipIndexOff = 0x24, kChrAsmOff = 0x80, kChrAsmAltOff = 0x100, kChrAsmRightOff = 0x10, kChrAsmItemsOff = 0x24;
constexpr int kItemCountOff = 0x130, kItemListOff = 0x158, kItemStride = 0x1C;

static const Upgrade* FindUpgrade(int baseId) {
    int lo = 0, hi = kUpgradeCount - 1;
    while (lo <= hi) {
        const int mid = (lo + hi) / 2;
        if (kUpgrades[mid].id == baseId) return &kUpgrades[mid];
        if (kUpgrades[mid].id < baseId) lo = mid + 1; else hi = mid - 1;
    }
    return nullptr;
}

static void ChangeWeaponLevel(int step) {
    __try {
        BYTE* base = *reinterpret_cast<BYTE**>(Base() + kChrClassBaseRva);
        BYTE* data = Valid(base) ? *reinterpret_cast<BYTE**>(base + kChrData2Off) : nullptr;
        if (!Valid(data) || !Player()) { Fail(L"Broń: brak postaci", "weapon level: no player"); return; }
        const int level = *reinterpret_cast<int*>(data + kSoulLevelOff);
        BYTE* eq = data + kInventoryOff;
        BYTE* chrAsm = eq + kChrAsmOff;
        const DWORD hand = *Dw(chrAsm, kChrAsmRightOff);  // which of the two right hand weapons is out
        if (level < 1 || level > 999 || hand > 1) {
            Fail(L"Broń: zły adres, nic nie zmieniono", "weapon level: unexpected level %d hand %u", level, hand);
            return;
        }
        const int slot = static_cast<int>(hand) * 2 + 1;
        int* equipped = reinterpret_cast<int*>(chrAsm + kChrAsmItemsOff) + slot;
        const int id = *equipped;
        const int index = reinterpret_cast<int*>(eq + kEquipIndexOff)[slot];
        const int count = *reinterpret_cast<int*>(eq + kItemCountOff);
        BYTE* list = *reinterpret_cast<BYTE**>(eq + kItemListOff);
        int* item = Valid(list) && index >= 0 && index < count && count < 10000
                        ? reinterpret_cast<int*>(list + index * kItemStride) : nullptr;
        // Write only when the inventory entry is the equipped weapon (category 0, same upgrade path). The level may differ:
        // after quick presses the game put the previous ID back into the slot while the entry kept the new one (player
        // log 2026-12-15: slot 310004, entry +5), so the entry decides and both are written again.
        if (!item || item[0] != 0 || item[1] < 0 || item[1] / 100 != id / 100) {
            Fail(L"Broń: nie znalazłem w ekwipunku, nic nie zmieniono",
                 "weapon level: slot %d id %d index %d count %d does not match (entry %d / %d)", slot, id, index, count,
                 item ? item[0] : -1, item ? item[1] : -1);
            return;
        }
        const int held = item[1];
        const int now = held % 100;
        const Upgrade* u = FindUpgrade(held - now);
        if (!u) {
            Report(false, "weapon level: %d cannot be upgraded", held);
            dbghud::Flash(L"Broń", L"bez ulepszeń", dbghud::kToneNeutral);
            return;
        }
        const int next = now + step;
        wchar_t value[16];
        if (next < 0 || next > u->max) {
            swprintf_s(value, L"+%d (%s)", now, step > 0 ? L"max" : L"min");
            dbghud::Flash(u->name, value, dbghud::kToneNeutral);
            return;
        }
        item[1] = *equipped = held + step;
        BYTE* alt = *reinterpret_cast<BYTE**>(eq + kChrAsmAltOff);
        if (Valid(alt)) {
            int* other = reinterpret_cast<int*>(alt + kChrAsmItemsOff) + slot;
            if (*other / 100 == id / 100) *other = held + step;
        }
        Report(true, "weapon level: slot %d id %d -> %d (inventory %d, slot had %d)", slot, held, held + step, index, id);
        swprintf_s(value, L"+%d", next);
        dbghud::Flash(u->name, value, dbghud::kToneOn);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Fail(L"Broń: błąd", "weapon level: exception");
    }
}

// ---- 9: arena reset ------------------------------------------------------------------------------
static BYTE* EventMgr() {
    __try {
        BYTE* m = *reinterpret_cast<BYTE**>(Base() + kEventFlagsRva);
        return Valid(m) && *(m + 0x224) ? m : nullptr;  // the game's own functions test +0x224 first
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

// Read one event flag through the game's own slot lookup (same maths as FUN_1404f2440 / FUN_1404f22b0). -1 = unknown.
static int EventFlagGet(BYTE* mgr, int id) {
    using SlotFn = ULONG_PTR*(__fastcall*)(void*, int, char);
    __try {
        auto slot = reinterpret_cast<SlotFn>(Base() + kFlagSlotRva);
        ULONG_PTR* h = slot(mgr, id, 0);
        if (!Valid(h) || !Valid(reinterpret_cast<void*>(*h))) return -1;
        unsigned n = static_cast<unsigned>(id) % 1000u;
        DWORD w = *reinterpret_cast<DWORD*>(*h + (n >> 5) * 4);
        return (w >> (0x1F - (n & 0x1F))) & 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return -1; }
}

static void EventFlagSet(BYTE* mgr, int id, bool on) {
    using SetFn = void(__fastcall*)(void*, int, char, char);
    __try {
        reinterpret_cast<SetFn>(Base() + kSetEventFlagRva)(mgr, id, on ? 1 : 0, 0);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

static DWORD g_arenaCheckAt = 0;  // after a reset: which flags did the game set again (= a boss counted as dead at once)

// Log every boss flag that is not 0, a few per line.
static void LogBossFlags(BYTE* mgr, const char* label) {
    char line[160] = "";
    int l = 0, total = 0;
    for (int id : kBossFlags) {
        const int v = EventFlagGet(mgr, id);
        if (v == 0) continue;
        l += sprintf_s(line + l, sizeof(line) - l, "%d:%d ", id, v);
        total++;
        if (l > 120) {
            Log("[%7lu ms] PANEL: %s: %s", GetTickCount() - g_t0, label, line);
            l = 0;
            line[0] = 0;
        }
    }
    if (l || !total) Log("[%7lu ms] PANEL: %s: %s", GetTickCount() - g_t0, label, l ? line : "none");
}

static void ArenaCheckTick() {
    if (!g_arenaCheckAt || static_cast<int>(GetTickCount() - g_arenaCheckAt) < 0) return;
    BYTE* mgr = EventMgr();
    if (!mgr || !Player()) return;  // still loading
    g_arenaCheckAt = 0;
    LogBossFlags(mgr, "boss flags set again 15 s after the reset");
    LogDump();
}

static void ArenaReset() {
    BYTE* mgr = EventMgr();
    BYTE* pl = Player();
    BYTE* ctrl = pl;  // BonfireWarp only needs *(arg+8) != 0; PlayerIns+8 is the handle (PlayerIns+0x68+8 was 0, test 12-06)
    if (!mgr || !ctrl) { Fail(L"Reset areny: brak postaci", "arena reset: no event manager or player (mgr=%p player=%p)", mgr, pl); return; }
    LogBossFlags(mgr, "boss flags not 0 before clearing");
    for (int id : kBossFlags) EventFlagSet(mgr, id, false);
    LogBossFlags(mgr, "boss flags still not 0 after clearing");
    g_arenaCheckAt = GetTickCount() + 15000;
    bool ok = false;
    __try {
        if (*reinterpret_cast<ULONG_PTR*>(ctrl + 8)) {
            using WarpFn = int(__fastcall*)(void*, int);
            int r = reinterpret_cast<WarpFn>(Base() + kBonfireWarpRva)(ctrl, 1);
            ok = true;
            Report(true, "arena reset: boss flags cleared, BonfireWarp(action 1) returned %d", r);
            dbghud::Flash(L"Reset areny", L"", dbghud::kToneNeutral);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (!ok) Fail(L"Reset areny: przeniesienie do ogniska nie zadziałało", "arena reset: BonfireWarp not called or crashed (*(player+8) empty?)");
}

// ---- 0: state ------------------------------------------------------------------------------------
static void StateDump() {
    char dbg[96] = "";
    int l = 0;
    __try {
        for (int i = 0; i <= 0xD; i++) l += sprintf_s(dbg + l, sizeof(dbg) - l, "%u", *(Base() + kChrDbgRva + i));
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    BYTE* pl = Player();
    BYTE* pos = pl ? PosData(pl) : nullptr;
    float x = 0, y = 0, z = 0;
    DWORD f2 = 0;
    int hp = 0;
    float gs = -1.f;
    if (pos) __try { x = *reinterpret_cast<float*>(pos + 0x10); y = *reinterpret_cast<float*>(pos + 0x14); z = *reinterpret_cast<float*>(pos + 0x18); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (pl) __try { f2 = *Dw(pl, kChrFlags2); hp = *reinterpret_cast<int*>(pl + kChrHealth); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (pos) __try { gs = *reinterpret_cast<float*>(pos + kPhysGravityScale); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    Report(true,
           "state: noclip=%d debugMenuMod=%d immortal=%d saved=%d ChrDbg[0..D]=%s player pos %.2f %.2f %.2f hp=%d flags2=0x%08X gravScale=%.3f",
           g_noclip, DebugMenuModPresent(), g_immortal, g_saved, dbg, x, y, z, hp, f2, gs);
    // The 24 nearest enemies within 40 m: think id (ai+0xB8, as FindEnemyByThinkId), hp, position. Tells "not loaded" from
    // "dead / elsewhere". Nearest first: a full map has over 200, and the first 24 in memory left out the ones next to the player.
    struct Near { BYTE* chr; int think, hp, hpMax; float x, y, z, d; };
    static Near near_[24];
    int listed = 0, inRange = 0;
    const int total = ForEachEnemy([&](BYTE* chr) {
        BYTE* ep = PosData(chr);
        if (!ep) return;
        __try {
            Near e = {chr, -1, 0, 0, *reinterpret_cast<float*>(ep + 0x10), *reinterpret_cast<float*>(ep + 0x14), *reinterpret_cast<float*>(ep + 0x18), 0.f};
            e.d = sqrtf((e.x - x) * (e.x - x) + (e.y - y) * (e.y - y) + (e.z - z) * (e.z - z));
            if (e.d > 40.f) return;
            inRange++;
            if (listed == 24 && e.d >= near_[23].d) return;
            BYTE* man = *reinterpret_cast<BYTE**>(chr + 0x570);
            BYTE* ai = Valid(man) ? *reinterpret_cast<BYTE**>(man + 0x230) : nullptr;
            if (Valid(ai)) e.think = *reinterpret_cast<int*>(ai + 0xB8);
            e.hp = *reinterpret_cast<int*>(chr + 0x3E8);
            e.hpMax = *reinterpret_cast<int*>(chr + 0x3EC);
            int k = listed < 24 ? listed++ : 23;
            for (; k > 0 && near_[k - 1].d > e.d; k--) near_[k] = near_[k - 1];
            near_[k] = e;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    });
    for (int k = 0; k < listed; k++)
        Log("[%7lu ms] PANEL: enemy %p think %d hp %d/%d at %.2f %.2f %.2f (%.1f m)", GetTickCount() - g_t0, near_[k].chr, near_[k].think,
            near_[k].hp, near_[k].hpMax, near_[k].x, near_[k].y, near_[k].z, near_[k].d);
    Log("[%7lu ms] PANEL: %d nearest of %d enemies within 40 m (%d loaded)", GetTickCount() - g_t0, listed, inRange, total);
    if (BYTE* mgr = EventMgr()) LogBossFlags(mgr, "boss flags not 0");
    LogDump();
}

// ---- M: warp to any bonfire ----------------------------------------------------------------------
// As DSR-Gadget: write the target into LastBonfire and call the game's BonfireWarp (the call of the arena reset), so the
// game loads the map with its own loading screen. The target stays the last bonfire (death and homeward lead there).
static bool g_bonfireOpen = false;
static int g_bonfireSel = 0;
static bool g_bonfireKeyPrev = false;  // bonfire key held on the previous tick
static bool EdgeDown(int vk, bool& prev);  // below, with the key menu

// Up / Down in the menus: one step on the press, then steps while held, faster after 1.2 s. A key already held when the
// menu opens does nothing until it is let go.
struct Repeat { bool held, blocked; DWORD since, next; };
static bool RepeatDown(int vkA, int vkB, bool open, Repeat& r) {
    const bool down = ((GetAsyncKeyState(vkA) | GetAsyncKeyState(vkB)) & 0x8000) != 0;
    if (!down) { r.held = r.blocked = false; return false; }
    const DWORD now = GetTickCount();
    const bool first = !r.held;
    r.held = true;
    if (!open) { r.blocked = true; return false; }
    if (r.blocked) return false;
    if (first) { r.since = now; r.next = now + 300; return true; }
    if (static_cast<int>(now - r.next) < 0) return false;
    r.next = now + (now - r.since > 1200 ? 30 : 70);
    return true;
}

static int* LastBonfirePtr() {
    __try {
        BYTE* w = *reinterpret_cast<BYTE**>(Base() + kChrClassWarpRva);
        return Valid(w) ? reinterpret_cast<int*>(w + kLastBonfireOff) : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

static int LastBonfireId() {
    int* p = LastBonfirePtr();
    if (!p) return -1;
    __try { return *p; } __except (EXCEPTION_EXECUTE_HANDLER) { return -1; }
}

static void BonfireTravel(const Bonfire& target) {
    BYTE* pl = Player();
    int* last = LastBonfirePtr();
    if (!pl || !last) { Fail(L"Teleport: brak postaci", "bonfire warp: no player or warp class"); return; }
    if (g_noclip) { g_noclip = false; NoclipApply(false); }  // the noclip height lock would fight the warp
    bool ok = false;
    __try {
        const int before = *last;
        // anything that is not a bonfire ID means the address is wrong for this exe: write nothing
        if (before > 0 && (before < 1000000 || before > 1900000)) {
            Fail(L"Teleport: zły adres, nic nie zmieniono", "bonfire warp: unexpected LastBonfire %d", before);
            return;
        }
        if (*reinterpret_cast<ULONG_PTR*>(pl + 8)) {
            *last = target.id;
            using WarpFn = int(__fastcall*)(void*, int);
            const int r = reinterpret_cast<WarpFn>(Base() + kBonfireWarpRva)(pl, 1);
            ok = true;
            Report(true, "bonfire warp: LastBonfire %d -> %d, BonfireWarp returned %d", before, target.id, r);
            dbghud::Flash(target.name, L"", dbghud::kToneNeutral);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (!ok) Fail(L"Teleport nie zadziałał", "bonfire warp: not called or crashed (target %d)", target.id);
}

// Edges are tracked while the menu is closed too: a key held while it opens does nothing in it.
static void BonfireMenuTick() {
    static bool nav[6][2];
    static const int keys[6][2] = {{VK_UP, VK_NUMPAD8},     {VK_DOWN, VK_NUMPAD2}, {VK_LEFT, VK_NUMPAD4},
                                   {VK_RIGHT, VK_NUMPAD6},  {VK_RETURN, VK_NUMPAD5}, {VK_ESCAPE, VK_ESCAPE}};
    bool e[6];
    for (int k = 0; k < 6; k++) {
        const bool a = EdgeDown(keys[k][0], nav[k][0]);
        const bool b = EdgeDown(keys[k][1], nav[k][1]);
        e[k] = a || b;
    }
    static Repeat up, down;
    e[0] = RepeatDown(VK_UP, VK_NUMPAD8, g_bonfireOpen, up);
    e[1] = RepeatDown(VK_DOWN, VK_NUMPAD2, g_bonfireOpen, down);
    if (!g_bonfireOpen) return;
    constexpr int kPage = 10;
    if (e[0]) g_bonfireSel = (g_bonfireSel + kBonfireCount - 1) % kBonfireCount;
    if (e[1]) g_bonfireSel = (g_bonfireSel + 1) % kBonfireCount;
    if (e[2]) g_bonfireSel = g_bonfireSel > kPage ? g_bonfireSel - kPage : 0;
    if (e[3]) g_bonfireSel = g_bonfireSel + kPage < kBonfireCount ? g_bonfireSel + kPage : kBonfireCount - 1;
    if (e[5]) g_bonfireOpen = false;
    else if (e[4]) {
        g_bonfireOpen = false;
        BonfireTravel(kBonfires[g_bonfireSel]);
    }
}

// The visible part of the list, scrolled so that the cursor stays inside.
static void BonfireMenuPicture(dbghud::Pub& p) {
    constexpr int kShown = 18;
    static_assert(kShown <= dbghud::kMaxRows, "more rows than the overlay draws");
    int first = g_bonfireSel - kShown / 2;
    if (first > kBonfireCount - kShown) first = kBonfireCount - kShown;
    if (first < 0) first = 0;
    swprintf_s(p.header, L"Ogniska  %d / %d", g_bonfireSel + 1, kBonfireCount);
    p.nRows = kShown;
    p.sel = g_bonfireSel - first;
    const int last = LastBonfireId();
    for (int i = 0; i < kShown; i++) {
        const Bonfire& b = kBonfires[first + i];
        dbghud::CopyW(p.rows[i].label, b.name);
        if (b.id == last) {
            dbghud::CopyW(p.rows[i].key, L"ostatnie");
            p.rows[i].keyTone = dbghud::kToneOn;
        }
    }
    wcscpy_s(p.foot1, 96, L"Strzałki: wybór (boki: co 10)    Enter: teleport");
    wcscpy_s(p.foot2, 96, L"M / Esc: zamknij");
}

// ---- on-screen state and the key menu (HOME) -----------------------------------------------------
static void FlashState(int act, bool on) {
    dbghud::Flash(kActLabel[act], on ? L"WŁ." : L"WYŁ.", on ? dbghud::kToneOn : dbghud::kToneOff);
}

// Key text as er_panel.ini writes it ("Ctrl+Alt+H", "Num9", "Off"). KeyName returns nullptr for keys that cannot be bound.
static const char* KeyName(int vk, char* buf) {
    if ((vk >= '0' && vk <= '9') || (vk >= 'A' && vk <= 'Z')) { buf[0] = static_cast<char>(vk); buf[1] = 0; return buf; }
    if (vk >= VK_F1 && vk <= VK_F12) { sprintf_s(buf, 8, "F%d", vk - VK_F1 + 1); return buf; }
    if (vk >= VK_NUMPAD0 && vk <= VK_NUMPAD9) { sprintf_s(buf, 8, "Num%d", vk - VK_NUMPAD0); return buf; }
    for (const NamedKey& k : kNamedKeys)
        if (k.vk == vk) return k.n;
    return nullptr;
}

static void BindText(BYTE vk, BYTE mods, char* out, size_t n) {
    if (!vk) { strcpy_s(out, n, "Off"); return; }
    out[0] = 0;
    if (mods & kModCtrl) strcat_s(out, n, "Ctrl+");
    if (mods & kModAlt) strcat_s(out, n, "Alt+");
    if (mods & kModShift) strcat_s(out, n, "Shift+");
    char b[8];
    const char* k = KeyName(vk, b);
    strcat_s(out, n, k ? k : "?");
}

static bool g_menuOpen = false;
static int g_menuSel = 0;       // row under the cursor
static int g_capAct = -1;       // action whose key is being chosen, -1 = none
static bool g_menuKeyPrev = false;  // menu key held on the previous tick
static bool g_capPrev[256];     // keys already held when the choice started (they do not count)

static bool EdgeDown(int vk, bool& prev) {
    const bool d = (GetAsyncKeyState(vk) & 0x8000) != 0;
    const bool e = d && !prev;
    prev = d;
    return e;
}

static void CopyLabel(wchar_t (&dst)[64], const wchar_t* prefix, int act) {
    swprintf_s(dst, L"%ls%ls", prefix, kActLabel[act]);
}

static void SaveBind(int act, BYTE vk, BYTE mods) {
    g_bind[act].vk = vk;
    g_bind[act].mods = mods;
    char text[48];
    BindText(vk, mods, text, sizeof(text));
    char path[MAX_PATH];
    sprintf_s(path, "%ser_panel.ini", g_dir);
    WritePrivateProfileStringA("Keys", g_bind[act].name, text, path);
    Log("[%7lu ms] PANEL: key %s = %s (menu)", GetTickCount() - g_t0, g_bind[act].name, text);
    wchar_t label[64], value[24];
    CopyLabel(label, L"Zapisano: ", act);
    MultiByteToWideChar(CP_ACP, 0, text, -1, value, 24);
    dbghud::Flash(label, value, dbghud::kToneNeutral);
}

// Menu controls: Up / Down (or Num8 / Num2) choose a row, Enter (or Num5) starts changing its key, Backspace (or Num0)
// sets Off, Esc closes the menu (while a key is being chosen, Esc only cancels that). Home closes it too.
// Note: the arrow keys and Enter also reach the game while the menu is open.
static void MenuTick() {
    static bool nav[5][2];
    static const int keys[5][2] = {{VK_UP, VK_NUMPAD8}, {VK_DOWN, VK_NUMPAD2}, {VK_RETURN, VK_NUMPAD5},
                                   {VK_BACK, VK_NUMPAD0}, {VK_ESCAPE, VK_ESCAPE}};
    bool e[5];
    for (int k = 0; k < 5; k++) {
        const bool a = EdgeDown(keys[k][0], nav[k][0]);
        const bool b = EdgeDown(keys[k][1], nav[k][1]);
        e[k] = a || b;
    }
    static Repeat up, down;
    e[0] = RepeatDown(VK_UP, VK_NUMPAD8, g_menuOpen && g_capAct < 0, up);
    e[1] = RepeatDown(VK_DOWN, VK_NUMPAD2, g_menuOpen && g_capAct < 0, down);
    if (!g_menuOpen) return;  // the edges above are tracked all the time: a key held while the menu opens does nothing in it
    if (g_capAct < 0) {
        if (e[4]) { g_menuOpen = false; return; }
        if (e[0]) g_menuSel = (g_menuSel + kActCount - 1) % kActCount;
        if (e[1]) g_menuSel = (g_menuSel + 1) % kActCount;
        if (e[2]) {
            g_capAct = g_menuSel;
            for (int v = 0; v < 256; v++) g_capPrev[v] = (GetAsyncKeyState(v) & 0x8000) != 0;
        }
        if (e[3]) {
            if (g_menuSel == kActMenu) dbghud::Flash(L"Menu musi mieć klawisz", L"", dbghud::kToneBad);  // no way back in without the ini
            else SaveBind(g_menuSel, 0, 0);
        }
        return;
    }
    if (e[4]) { g_capAct = -1; return; }
    for (int v = 0x08; v < 0x100; v++) {
        const bool d = (GetAsyncKeyState(v) & 0x8000) != 0;
        const bool edge = d && !g_capPrev[v];
        g_capPrev[v] = d;
        char b[8];
        if (!edge || !KeyName(v, b)) continue;
        BYTE mods = 0;
        if (GetAsyncKeyState(VK_CONTROL) & 0x8000) mods |= kModCtrl;
        if (GetAsyncKeyState(VK_MENU) & 0x8000) mods |= kModAlt;
        if (GetAsyncKeyState(VK_SHIFT) & 0x8000) mods |= kModShift;
        for (int i = 0; i < kActCount; i++) {
            if (i != g_capAct && g_bind[i].vk == v && g_bind[i].mods == mods) {  // taken: keep choosing
                wchar_t msg[64];
                CopyLabel(msg, L"Zajęte przez: ", i);
                dbghud::Flash(msg, L"", dbghud::kToneBad);
                return;
            }
        }
        SaveBind(g_capAct, static_cast<BYTE>(v), mods);
        if (g_capAct == kActMenu) g_menuKeyPrev = true;  // the new menu key is still held: not a press that closes the menu
        if (g_capAct == kActBonfire) g_bonfireKeyPrev = true;
        g_capAct = -1;
        return;
    }
}

// Pushes the on-screen picture (flash lines and, while open, the key menu) to the overlay.
static void HudSubmit() {
    dbghud::Pub p = {};
    p.enabled = g_hudOn;
    dbghud::CopyW(p.font, g_hudFont);
    p.menu = g_menuOpen || g_bonfireOpen;
    if (g_bonfireOpen) BonfireMenuPicture(p);
    else if (g_menuOpen) {
        wcscpy_s(p.header, 64, L"Panel testowy: klawisze");
        p.nRows = kActCount;
        p.sel = g_menuSel;
        for (int i = 0; i < kActCount; i++) {
            dbghud::Row& r = p.rows[i];
            const bool sel = i == g_menuSel;
            dbghud::CopyW(r.label, kActLabel[i]);
            if (g_capAct == i) {
                wcscpy_s(r.key, 40, L"naciśnij klawisz…");
                r.keyTone = dbghud::kToneBad;
            } else {
                char text[48];
                BindText(g_bind[i].vk, g_bind[i].mods, text, sizeof(text));
                if (g_bind[i].vk) MultiByteToWideChar(CP_ACP, 0, text, -1, r.key, 40);
                else dbghud::CopyW(r.key, L"brak");
                r.keyTone = !g_bind[i].vk ? dbghud::kToneOff : (sel ? dbghud::kToneOn : dbghud::kToneNeutral);
            }
        }
        wcscpy_s(p.foot1, 96, g_capAct < 0 ? L"Strzałki: wybór    Enter: zmień klawisz" : L"Naciśnij nowy klawisz, także z Ctrl, Alt lub Shift");
        wcscpy_s(p.foot2, 96, g_capAct < 0 ? L"Backspace: bez klawisza    Esc: zamknij" : L"Esc: zostaw stary");
    }
    dbghud::Submit(p);
}

// One toggle / action of the panel, after its key was pressed (the menu is closed).
static void Fire(int i) {
    switch (i) {
        case kActNoclip: {
            const bool want = !g_noclip;
            g_noclip = want;
            NoclipApply(want);  // clears g_noclip when it failed (and shows why)
            if (g_noclip == want) FlashState(kActNoclip, want);
            break;
        }
        case kActHitbox: { const int r = HitboxToggle(false); if (r >= 0) FlashState(kActHitbox, r != 0); break; }
        case kActAttackBox: { const int r = HitboxToggle(true); if (r >= 0) FlashState(kActAttackBox, r != 0); break; }
        case kActFreeze: TimeFreeze(); FlashState(kActFreeze, g_frozen); break;
        case kActSlow: {
            TimeSlower();
            wchar_t v[24] = L"WYŁ.";
            if (g_slowLevel) swprintf_s(v, L"x%.2f", kSlowLevels[g_slowLevel]);
            dbghud::Flash(kActLabel[kActSlow], v, g_slowLevel ? dbghud::kToneOn : dbghud::kToneOff);
            break;
        }
        case kActImmortal: { const int r = DbgToggle(kDbgPlayerNoDead, "PlayerNoDead"); if (r >= 0) FlashState(kActImmortal, r != 0); break; }
        case kActOneShot: { const int r = DbgToggle(kDbgPlayerExterminate, "PlayerExterminate"); if (r >= 0) FlashState(kActOneShot, r != 0); break; }
        case kActFreezeAI: { const int r = DbgToggle(kDbgAllNoUpdateAI, "AllNoUpdateAI"); if (r >= 0) FlashState(kActFreezeAI, r != 0); break; }
        case kActNoAttack: { const int r = DbgToggle(kDbgAllNoAttack, "AllNoAttack"); if (r >= 0) FlashState(kActNoAttack, r != 0); break; }
        case kActSouls: AddSouls(); break;
        case kActMaterials: AddMaterials(); break;
        case kActWeapons: AddWeapons(); break;
        case kActWeaponUp: ChangeWeaponLevel(1); break;
        case kActWeaponDown: ChangeWeaponLevel(-1); break;
        case kActPosSave: PosSave(); break;   // these flash their own result
        case kActPosLoad: PosTeleport(); break;
        case kActArena: ArenaReset(); break;
        case kActState: StateDump(); dbghud::Flash(L"Stan zapisany w logu", L"", dbghud::kToneNeutral); break;
    }
}

static void Tick(float dt) {
    DWORD pid = 0;
    HWND fg = GetForegroundWindow();
    if (fg) GetWindowThreadProcessId(fg, &pid);
    if (pid != GetCurrentProcessId()) return;
    static bool posLoaded = false;
    if (!posLoaded) { posLoaded = true; PosFileLoad(); }
    ConfigTick();
    NoclipTick(dt);
    ImmortalTick();
    WeaponsTick();
    ArenaCheckTick();
    TimeTick(BindDown(kActStep, true));
    const bool menuKey = BindDown(kActMenu, true);
    if (menuKey && !g_menuKeyPrev && g_capAct < 0) {  // while a key is chosen, the press belongs to MenuTick
        g_menuOpen = !g_menuOpen;
        g_bonfireOpen = false;
    }
    g_menuKeyPrev = menuKey;
    const bool bonfireKey = BindDown(kActBonfire, true);
    if (bonfireKey && !g_bonfireKeyPrev && g_capAct < 0) {
        g_bonfireOpen = !g_bonfireOpen;
        g_menuOpen = false;
        const int last = LastBonfireId();  // the cursor starts on the last bonfire
        for (int i = 0; i < kBonfireCount; i++)
            if (kBonfires[i].id == last) g_bonfireSel = i;
    }
    g_bonfireKeyPrev = bonfireKey;
    MenuTick();
    BonfireMenuTick();
    // while the menu is open the keys are not fired (they are being chosen); the edges are still tracked
    static bool prev[kActToggleCount] = {};
    for (int i = 0; i < kActToggleCount; i++) {
        const bool down = BindDown(i, true);
        if (down && !prev[i] && !g_menuOpen && !g_bonfireOpen) Fire(i);
        prev[i] = down;
    }
    HudSubmit();
}

}  // namespace dbgpanel
