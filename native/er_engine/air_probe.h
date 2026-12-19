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

// Other player characters (co-op partner, phantoms): they are not in the character list EnemyListed() scans, so their
// position is copied inside their own PlayAnim call (ctx live there) and only the copy is used later; the pointer is a key,
// never dereferenced outside that call. Test 9 (W-109): the hang = standing 2-3 m above a floor with no map surface; one
// hypothesis is another character's capsule. kNearM is a search radius picked for the log, not a game value.
struct RemoteChr { BYTE* key; float x, y, z; DWORD at; };
static RemoteChr g_remoteChr[4] = {};
constexpr float kNearM = 6.f;

static void RemoteChrOnPlayAnim(void* ctx) {
    BYTE* chr = OwnerOfAnimCtx(ctx);
    MemRegion r[3];
    if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000 || !PlayerRegions(r) || chr == r[0].ptr) return;
    float x, y, z;
    __try {
        if (*reinterpret_cast<ULONG_PTR*>(chr) != *reinterpret_cast<ULONG_PTR*>(r[0].ptr)) return;  // not a PlayerIns
        BYTE* ph = PosDataOfChr(chr);
        if (!ph) return;
        x = *reinterpret_cast<float*>(ph + 0x10); y = *reinterpret_cast<float*>(ph + 0x14); z = *reinterpret_cast<float*>(ph + 0x18);
    } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    RemoteChr* s = nullptr;
    for (auto& c : g_remoteChr) if (c.key == chr) s = &c;
    if (!s) { s = &g_remoteChr[0]; for (auto& c : g_remoteChr) if (c.at < s->at) s = &c; }  // free or oldest slot
    const DWORD now = GetTickCount();
    *s = {chr, x, y, z, now ? now : 1};
}

// One line when the local player's character touches the ground during a probe run: every listed character and every
// remote player copy within kNearM of (x, y, z), as offsets. Read-only; the list is scanned fresh here.
static void AirProbeLogNear(float x, float y, float z, DWORD now) {
    char buf[1024];
    int n = 0, found = 0;
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        BYTE* w = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        int blocks = w ? *reinterpret_cast<int*>(w + 0x28) : 0;
        BYTE* arr = w ? *reinterpret_cast<BYTE**>(w + 0x30) : nullptr;
        if (blocks > 0 && blocks <= 64 && reinterpret_cast<ULONG_PTR>(arr) >= 0x10000) {
            for (int b = 0; b < blocks; b++) {
                BYTE* blk = arr + b * 0xE8;
                int cnt = *reinterpret_cast<int*>(blk + 0x48);
                BYTE* ent = *reinterpret_cast<BYTE**>(blk + 0x50);
                if (cnt <= 0 || cnt > 2048 || reinterpret_cast<ULONG_PTR>(ent) < 0x10000) continue;
                for (int i = 0; i < cnt && n < 400; i++) {
                    BYTE* chr = *reinterpret_cast<BYTE**>(ent + i * 0x38);
                    BYTE* ph = PosDataOfChr(chr);
                    if (!ph) continue;
                    float dx = *reinterpret_cast<float*>(ph + 0x10) - x, dy = *reinterpret_cast<float*>(ph + 0x14) - y,
                          dz = *reinterpret_cast<float*>(ph + 0x18) - z;
                    if (dx * dx + dy * dy + dz * dz > kNearM * kNearM) continue;
                    found++;
                    n += sprintf_s(buf + n, sizeof(buf) - n, " list %p %+.2f %+.2f %+.2f;", chr, dx, dy, dz);
                }
            }
        }
        // Player list (RE 2026-12-19, FUN_140371770 counts its entries other than WorldChrMan+0x68): count +0x38, array
        // +0x40, stride 0x38, first qword = ChrIns. Not yet read in a game: the local player is expected among them.
        int pc = w ? *reinterpret_cast<int*>(w + 0x38) : 0;
        BYTE* pa = w ? *reinterpret_cast<BYTE**>(w + 0x40) : nullptr;
        if (pc > 0 && pc <= 16 && reinterpret_cast<ULONG_PTR>(pa) >= 0x10000) {
            n += sprintf_s(buf + n, sizeof(buf) - n, " players %d:", pc);
            for (int i = 0; i < pc && n < 400; i++) {
                BYTE* chr = *reinterpret_cast<BYTE**>(pa + i * 0x38);
                BYTE* ph = PosDataOfChr(chr);
                if (!ph) { n += sprintf_s(buf + n, sizeof(buf) - n, " %p -;", chr); continue; }
                n += sprintf_s(buf + n, sizeof(buf) - n, " %p %+.2f %+.2f %+.2f;", chr, *reinterpret_cast<float*>(ph + 0x10) - x,
                               *reinterpret_cast<float*>(ph + 0x14) - y, *reinterpret_cast<float*>(ph + 0x18) - z);
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    for (auto& c : g_remoteChr) {
        if (!c.key || n >= 400) continue;
        float dx = c.x - x, dy = c.y - y, dz = c.z - z;
        if (dx * dx + dy * dy + dz * dz > kNearM * kNearM) continue;
        found++;
        n += sprintf_s(buf + n, sizeof(buf) - n, " player %p %+.2f %+.2f %+.2f age %lu;", c.key, dx, dy, dz, now - c.at);
    }
    if (!n) buf[0] = 0;
    Log("[%7lu ms] air own near: %d within %.0f m at %.2f %.3f %.2f:%s", now - g_t0, found, kNearM, x, y, z, buf);
}

// From PlayAnimDetour, before the jump code changes the animation: the co-op partner's jump always arrives as 900.
static void AirProbeOnPlayAnim(void* ctx, int anim, int layer, bool me) {
    if (!ctx) return;
    if (!me) RemoteChrOnPlayAnim(ctx);
    if (layer != 7 && layer != 8) return;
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
    BYTE ground, fall, off, path;
    void* onBody;   // PosData+0x1E8: owner of the body stood on, written only for descriptor type 0 / 1 (object / map,
    DWORD onTag;    // FUN_1402bbda0); a character body (type 2) leaves 0. +0x1D8 = its tag (FUN_1402a9d60). +0x6D selects
                    // the ground test: 0 = ray cast (FUN_1402bcb00), else proxy manifold (FUN_1402bd040). Values only, the
                    // owner is never dereferenced (RE 2026-12-19, work\analizy\coop_2026-12-14\reports\re_contact_body.md).
    __try {
        x = *reinterpret_cast<float*>(ph + 0x10); y = *reinterpret_cast<float*>(ph + 0x14); z = *reinterpret_cast<float*>(ph + 0x18);
        ground = ph[0x32]; fall = ph[0x1F0]; off = ph[0x1F2]; path = ph[0x6D];
        onBody = *reinterpret_cast<void**>(ph + 0x1E8); onTag = *reinterpret_cast<DWORD*>(ph + 0x1D8);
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
    Log("[%7lu ms] air %s +%4lu: gnd %u fall %u noG %u | pos %.2f %.3f %.2f dy %+.3f vy %+.2f | chr %+.3f act %+.3f %+.3f | L7 %d L8 %d | on %p %08X p%u",
        now - g_t0, p.me ? "own" : "other", now - p.startAt, ground, fall, off, x, y, z, p.lastY != 0.f ? y - p.lastY : 0.f, vy,
        yChr - y, yAct - y, yAct2 - y, p.upper, p.lower, onBody, onTag, path);
    p.lastY = y;
    if (!ground) p.groundAt = 0;
    else if (!p.groundAt) {
        p.groundAt = now ? now : 1;
        if (p.me) AirProbeLogNear(x, y, z, now);
    }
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
