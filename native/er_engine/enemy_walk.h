#pragma once
// Walking the loaded enemies and setting their animation speed. Shared by the test panel (debug_panel.h) and the boss tempo
// (enemy_tempo.h), so it is compiled into every build. Included inside er_engine.cpp.
namespace enemies {
static BYTE* Base() { return reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)); }

static bool Valid(const void* p) { return reinterpret_cast<ULONG_PTR>(p) > 0x10000; }

static BYTE* MapData(BYTE* chr) {
    __try {
        BYTE* m = *reinterpret_cast<BYTE**>(chr + 0x68);
        return Valid(m) ? m : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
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

// Animation speed of one character (ChrIns+0x68 -> +0x18 -> +0xA8): moves, their hit windows and root motion run faster or
// slower together. Projectiles, particles, gravity and the engine's own timers keep real time.
static void WriteAnimSpeed(BYTE* chr, float s) {
    __try {
        BYTE* map = MapData(chr);
        BYTE* anim = map ? *reinterpret_cast<BYTE**>(map + 0x18) : nullptr;
        if (Valid(anim)) *reinterpret_cast<float*>(anim + 0xA8) = s;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

}  // namespace enemies
