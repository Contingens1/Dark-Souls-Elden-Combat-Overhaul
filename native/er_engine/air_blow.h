// air_blow.h - a jump attack's blow goes on over the touchdown, as in ER (included from er_engine.cpp, W-131 / W-132).
//
// ER's landing clip carries the same blow at the same time as the swing, so the landing always keeps its hit. In DSR a new
// animation ends the running blow and starts another one with an empty list of targets, which hits the same enemy again
// (Black Knight Greataxe 566 instead of 283). The DLL carries the list over: what the swing has hit is on the landing's list
// from the start, everybody else can still be hit, and so can everybody by the second part of a two-part blow.
//
// RE (Ghidra, work/analizy/trafienia): one blow = a damage instance of 0x230 bytes:
//   FUN_1403C5620(instance, params, shape, ChrIns, i, parent) sets it up; the game itself copies the list of a parent instance;
//   FUN_1403C7BC0(instance, target) puts a target on the list (+0x1D8) once the hit was processed; FUN_1403C7520 skips
//   targets on it. +0x40 = owner handle (ChrIns+8), +0x7C = BehaviorParam_PC row: weapon blows are 100000000 + variation *
//   1000 + judge id; the jump itself has a volume without damage (row 504) that touches the enemy 0.55 s before the blow.
// Two parts of a blow have their own rows, except in group 28 (same judge id twice): jump_hit_parts.h tells those apart by time.
#pragma once

namespace airblow {

struct Hit { int row, part; unsigned target; };
static Hit g_hits[32];
static int g_count = 0;
static unsigned g_secondMs = 0;  // start of the second part with the same row, 0 = none
static bool g_hooked = false;

using InitFn = ULONG_PTR(__fastcall*)(BYTE*, void*, void*, BYTE*, int, int);
using AddFn = void(__fastcall*)(BYTE*, unsigned);
static InitFn g_origInit = nullptr;
static AddFn g_origAdd = nullptr;

static void SwingStart(int landAnim) {
    g_count = 0;
    g_secondMs = 0;
    for (const JumpHitPart& p : kJumpHitParts) if (p.landAnim == landAnim) g_secondMs = p.secondMs;
}

static int Part() {
    const float ms = g_airAtkState == kAtkLand ? AirAttackLandMs() : static_cast<float>(GetTickCount() - g_airAtkAt);
    return g_secondMs && ms + 30.f >= g_secondMs ? 1 : 0;  // 30 ms: tick and clip clocks; the parts are 270 ms or more apart
}

// Behaviour row of the player's weapon blow, 0 = another character's or not a weapon.
static int PlayerRow(const BYTE* inst) {
    const BYTE* player = LocalPlayerIns();
    if (!inst || !player) return 0;
    __try {
        if (*reinterpret_cast<const unsigned*>(inst + 0x40) != *reinterpret_cast<const unsigned*>(player + 8)) return 0;
        const int row = *reinterpret_cast<const int*>(inst + 0x7C);
        return row >= 100000000 ? row : 0;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return 0; }
}

static void __fastcall AddDetour(BYTE* inst, unsigned target) {
    g_origAdd(inst, target);
    if (g_airAtkState == kAtkNone) return;
    const int row = PlayerRow(inst);
    if (!row) return;
    const int part = Part();
    for (int i = 0; i < g_count; ++i)
        if (g_hits[i].row == row && g_hits[i].part == part && g_hits[i].target == target) return;
    if (g_count < static_cast<int>(sizeof(g_hits) / sizeof(g_hits[0]))) g_hits[g_count++] = {row, part, target};
    Log("[%7lu ms] jump attack: %s hit %08X (row %d, part %d)", GetTickCount() - g_t0,
        g_airAtkState == kAtkLand ? "landing" : "swing", target, row, part + 1);
}

static ULONG_PTR __fastcall InitDetour(BYTE* inst, void* params, void* shape, BYTE* chr, int index, int parent) {
    const ULONG_PTR ok = g_origInit(inst, params, shape, chr, index, parent);
    if (!(ok & 0xFF) || g_airAtkState != kAtkLand) return ok;
    const int row = PlayerRow(inst);
    if (!row) return ok;
    const int part = Part(), n = g_count;
    int carried = 0;
    for (int i = 0; i < n; ++i)
        if (g_hits[i].row == row && g_hits[i].part == part) { g_origAdd(inst, g_hits[i].target); ++carried; }
    Log("[%7lu ms] jump attack: landing blow at %.0f ms (row %d, part %d), targets already hit %d", GetTickCount() - g_t0,
        AirAttackLandMs(), row, part + 1, carried);
    return ok;
}

static void Install() {
    static const BYTE kInit[] = {0x40, 0x53, 0x48, 0x83, 0xEC, 0x20, 0x48, 0x8B, 0xD9, 0x4D, 0x85, 0xC9};
    static const BYTE kAdd[] = {0x48, 0x89, 0x5C, 0x24, 0x08, 0x57, 0x48, 0x83, 0xEC, 0x20, 0x48, 0x83, 0xB9, 0xD8, 0x01};
    BYTE* base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    BYTE *init = base + 0x3C5620, *add = base + 0x3C7BC0;
    if (memcmp(init, kInit, sizeof(kInit)) != 0 || memcmp(add, kAdd, sizeof(kAdd)) != 0) {
        Log("air blow: unexpected prologue @0x3C5620 / 0x3C7BC0 - the blow ends at the touchdown");
        return;
    }
    MH_STATUS a = MH_CreateHook(init, reinterpret_cast<void*>(&InitDetour), reinterpret_cast<void**>(&g_origInit));
    MH_STATUS b = MH_CreateHook(add, reinterpret_cast<void*>(&AddDetour), reinterpret_cast<void**>(&g_origAdd));
    if (a == MH_OK && b == MH_OK) {
        a = MH_EnableHook(init);
        b = MH_EnableHook(add);
    }
    g_hooked = a == MH_OK && b == MH_OK;
    Log("air blow: hooks @0x3C5620 / 0x3C7BC0: %s / %s", MH_StatusToString(a), MH_StatusToString(b));
}

}  // namespace airblow
