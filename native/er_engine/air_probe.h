#pragma once
// Air probe (ER_DIAG only, read-only). Co-op test 9, 2026-12-14: two symptoms the 'fiz' lines cannot show.
//   own   - on some jumps down a flight of stairs the player sees the character stop in the air as if it had landed at
//           the take-off height and fall only a moment later, while the physics position in the log falls smoothly;
//   other - the co-op partner's jump stutters; their position was not in the log at all.
// One line per frame and character from the start of a jump, or from leaving the ground without one, until kAirTailMs on
// the ground: the physics position (PosData+0x10) next to two more position copies of the character. What the copies are
// for is NOT established: ChrIns+0x2C0 and ActionCtrl+0x630 matched the physics position in every standing 'hang diff'
// of 12-14, and ActionCtrl+0x630 / +0x640 were 0.56 m apart in a fall. Included by er_engine.cpp below the enemy probe.

struct AirProbe {
    void* ctx;       // PlayAnim ctx of the character
    BYTE* chr;       // ChrIns; nullptr = free slot
    bool me, listed; // local player; was in the character list at the start (then it has to stay there)
    int upper, lower;        // last request on layer 7 (full body) and 8 (locomotion / fall)
    DWORD startAt, groundAt; // groundAt: on the ground since, 0 = in the air
    float lastY;
};
static AirProbe g_airProbe[4] = {};
constexpr DWORD kAirMinMs = 900, kAirTailMs = 700, kAirMaxMs = 8000;  // min: the jump clip stays on the ground ~0.2 s

static bool AirProbeBegin(void* ctx, BYTE* chr, bool me, int upper, int lower, const char* why) {
    if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000) return false;
    AirProbe* s = nullptr;
    for (auto& p : g_airProbe) if (p.chr == chr) s = &p;
    if (!s) for (auto& p : g_airProbe) if (!p.chr) { s = &p; break; }
    if (!s) return false;
    const DWORD now = GetTickCount();
    *s = {ctx, chr, me, EnemyListed(chr), upper, lower, now, 0, 0.f};
    Log("[%7lu ms] air %s: start (%s) chr %p listed %d", now - g_t0, me ? "own" : "other", why, chr, s->listed ? 1 : 0);
    return true;
}

// From PlayAnimDetour, before the jump code changes the animation: the co-op partner's jump always arrives as 900.
static void AirProbeOnPlayAnim(void* ctx, int anim, int layer, bool me) {
    if (!ctx || (layer != 7 && layer != 8)) return;
    for (auto& p : g_airProbe)
        if (p.chr && p.ctx == ctx) (layer == 7 ? p.upper : p.lower) = anim;
    if (layer == 7 && anim == 900) AirProbeBegin(ctx, OwnerOfAnimCtx(ctx), me, anim, -2, "jump");
}

static bool AirProbeSample(AirProbe& p, DWORD now) {
    if (now - p.startAt > kAirMaxMs || (p.listed && !EnemyListed(p.chr))) return false;
    MemRegion r[3];
    if (!PlayerRegions(r) || (p.me && r[0].ptr != p.chr)) return false;  // loading, or a new player object after a warp
    BYTE* ph = PosDataOfChr(p.chr);
    if (!ph) return false;
    float x, y, z, yChr, yAct = 0.f, yAct2 = 0.f, vy = 0.f;
    BYTE ground, fall, off;
    __try {
        x = *reinterpret_cast<float*>(ph + 0x10); y = *reinterpret_cast<float*>(ph + 0x14); z = *reinterpret_cast<float*>(ph + 0x18);
        ground = ph[0x32]; fall = ph[0x1F0]; off = ph[0x1F2];
        yChr = *reinterpret_cast<float*>(p.chr + 0x2C4);
        auto proxy = *reinterpret_cast<BYTE**>(ph + 0x38);
        if (reinterpret_cast<ULONG_PTR>(proxy) >= 0x10000) vy = *reinterpret_cast<float*>(proxy + 0x64);
        auto ctrl = *reinterpret_cast<BYTE**>(p.chr + 0x68);
        auto act = *reinterpret_cast<BYTE**>(ctrl + 0x48);
        if (reinterpret_cast<ULONG_PTR>(act) >= 0x10000) {
            yAct = *reinterpret_cast<float*>(act + 0x634);
            yAct2 = *reinterpret_cast<float*>(act + 0x644);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
    if (!_finite(x) || !_finite(y) || !_finite(z)) return false;
    Log("[%7lu ms] air %s +%4lu: gnd %u fall %u noG %u | pos %.2f %.3f %.2f dy %+.3f vy %+.2f | chr %+.3f act %+.3f %+.3f | L7 %d L8 %d",
        now - g_t0, p.me ? "own" : "other", now - p.startAt, ground, fall, off, x, y, z, p.lastY != 0.f ? y - p.lastY : 0.f, vy,
        yChr - y, yAct - y, yAct2 - y, p.upper, p.lower);
    p.lastY = y;
    if (!ground) p.groundAt = 0;
    else if (!p.groundAt) p.groundAt = now ? now : 1;
    return !(p.groundAt && now - p.startAt > kAirMinMs && now - p.groundAt > kAirTailMs);
}

// Once per input frame of the local player.
static void AirProbeTick() {
    static bool wasGround = true;
    bool ownRuns = false;
    const DWORD now = GetTickCount();
    for (auto& p : g_airProbe) {
        if (!p.chr) continue;
        if (!AirProbeSample(p, now)) { p.chr = nullptr; continue; }
        if (p.me) ownRuns = true;
    }
    bool ground = true;
    BYTE* ph = ChrPosData();
    MemRegion r[3];
    if (!ph || !PlayerRegions(r)) return;
    __try { ground = ph[0x32] != 0; } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    if (wasGround && !ground && !ownRuns) AirProbeBegin(g_playerAnimCtx, r[0].ptr, true, g_mainAnim, -2, "left the ground");
    wasGround = ground;
}
