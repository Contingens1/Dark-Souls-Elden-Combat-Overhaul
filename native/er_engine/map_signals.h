#pragma once
// Signals for map scripts: a player's animation started at a given place sets an event flag, and an event of that map's
// script may wait for it. The flags are of the kind the game clears when the map is loaded again. Compiled into every build;
// without a script that listens nothing happens. Included inside er_engine.cpp.
namespace mapsignals {
struct Signal { int anim; float x, y, z, radius; int flag; };
static const Signal kSignals[] = {
    {6801, -72.2f, -44.0f, -17.2f, 10.0f, 11015598},
};
constexpr ULONG_PTR kFlagMgrRva = 0x1C7C5F0;   // event flag manager
constexpr ULONG_PTR kSetFlagRva = 0x4F22B0;    // FUN_1404f22b0(mgr, int id, char on, char create)

// From PlayAnimDetour, local player only.
static void OnAnim(int anim) {
    for (const Signal& s : kSignals) {
        if (s.anim != anim) continue;
        __try {
            BYTE* pos = ChrPosData();
            if (!pos) return;
            const float dx = *reinterpret_cast<float*>(pos + 0x10) - s.x;
            const float dy = *reinterpret_cast<float*>(pos + 0x14) - s.y;
            const float dz = *reinterpret_cast<float*>(pos + 0x18) - s.z;
            if (dx * dx + dy * dy + dz * dz > s.radius * s.radius) continue;
            BYTE* base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
            BYTE* mgr = *reinterpret_cast<BYTE**>(base + kFlagMgrRva);
            if (reinterpret_cast<ULONG_PTR>(mgr) < 0x10000 || !*(mgr + 0x224)) return;  // the game's own functions test +0x224 first
            using SetFn = void(__fastcall*)(void*, int, char, char);
            reinterpret_cast<SetFn>(base + kSetFlagRva)(mgr, s.flag, 1, 0);
            Log("[%7lu ms] map signal %d", GetTickCount() - g_t0, s.flag);
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
}
}  // namespace mapsignals
