// foot_ik.h - the game's foot IK switched on / off without the ankle jump (included from er_engine.cpp).
//
// RE (work/analizy/poza_kosci/reports/re_foot_ik.md, DZIENNIK W-121 / W-122): the player's leg IK runs
// FUN_140382500 -> FUN_1402a0400 (per leg) -> solver FUN_140831280(solver, input, output, pose). The solver keeps
// its own ankle rotation (solver+0x110), eases it toward the IK target by gain * w each frame and writes it IN FULL
// into the ankle's local pose rotation whenever its weight w (solver+0xA0) is above zero. w ramps 0 <-> 1 by 0.18
// per frame (the game's value), but the ankle does not follow it:
//  - IK off (TAE Disable Foot IK, e.g. a jump): the stored rotation freezes as w decays, then in the frame w hits 0
//    the ankle jumps back to the animation (36-40 deg in one frame, measured with the pose probe);
//  - IK on again (touchdown): the rotation stored the last time IK ran is written at once (24-39 deg).
// The fix works in the solver's own terms: the ankle rotation it writes is blended with the animated one by w,
// and the stored rotation starts from the animated pose when the solver wakes up. At w = 1 (standing, walking) the
// output is exactly the game's. The solver already weights the thigh and calf by w (the two-joint IK setup
// FUN_14083f080 gets w as its three joint gains), so this puts the ankle in line with the rest of the leg; the katana
// and axe runs switch IK off every stride (JT 28 in their run TAE, w 0.23-0.97), so there the ankle differs from the
// unhooked game (W-123). Player only; [Original] Jump=1 leaves the solver alone. Dev builds: key L = A/B (the game's
// own ankle).
namespace footik {

using SolveFn = void(__fastcall*)(BYTE* sv, void* in, void* out, ULONG_PTR* pose);
static SolveFn g_orig = nullptr;
#if ER_DIAG == 1
static int g_stale = 0;  // calls skipped because the ankle's local pose was stale (diagnostics)
static bool g_abGame = false;  // dev A/B: key L toggles the game's own ankle (hook only logs)
static void AbKey() {
    static bool prev = false;
    const bool down = (GetAsyncKeyState('L') & 0x8000) != 0;
    if (down && !prev) {
        g_abGame = !g_abGame;
        Log("foot ik A/B: %s", g_abGame ? "the game's ankle (hook off)" : "hook on");
    }
    prev = down;
}
#endif

// 'R' / 'L' when sv is one of the local player's two leg solvers, 0 otherwise.
static char PlayerLeg(BYTE* sv) {
    BYTE* pl = LocalPlayerIns();
    if (!pl) return 0;
    BYTE* pc = *reinterpret_cast<BYTE**>(pl + 0x68);  // PlayerCtrl
    if (reinterpret_cast<ULONG_PTR>(pc) < 0x10000) return 0;
    for (int off : {0x318, 0x320}) {  // R / L leg IK object, solver at +8
        BYTE* obj = *reinterpret_cast<BYTE**>(pc + off);
        if (reinterpret_cast<ULONG_PTR>(obj) >= 0x10000 && *reinterpret_cast<BYTE**>(obj + 8) == sv) return off == 0x318 ? 'R' : 'L';
    }
    return 0;
}

// The ankle's local transform rotation (qsTransform: translation +0, rotation +0x10, scale +0x20), or nullptr when
// that local pose is stale. Pose layout from the accessor FUN_140830320 (the one the solver writes through):
// [0] skeleton (bone count +0x30, parents +0x18), [3] local transforms (0x30 B each, returned by the accessor),
// [5] per-bone flags (2 = local must be rebuilt first via FUN_140830d10; the accessor then sets 1 = model stale).
static float* AnkleRot(BYTE* sv, ULONG_PTR* pose) {
    const short b = *reinterpret_cast<short*>(sv + 0x1C);  // the bone the solver writes (FUN_140830320(pose, +0x1C, 1))
    BYTE* skel = reinterpret_cast<BYTE*>(pose[0]);
    if (b < 0 || reinterpret_cast<ULONG_PTR>(skel) < 0x10000 || b >= *reinterpret_cast<int*>(skel + 0x30)) return nullptr;
    if (*reinterpret_cast<unsigned*>(pose[5] + b * 4) & 2) {
#if ER_DIAG == 1
        g_stale++;
#endif
        return nullptr;
    }
    return reinterpret_cast<float*>(pose[3] + b * 0x30 + 0x10);
}

static void Nlerp(float* out, const float* a, const float* b, float t) {
    const float s = (a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]) < 0.f ? -1.f : 1.f;
    float r[4], n = 0.f;
    for (int i = 0; i < 4; i++) { r[i] = a[i] + (s * b[i] - a[i]) * t; n += r[i] * r[i]; }
    if (n < 1e-12f) return;
    n = 1.f / sqrtf(n);
    for (int i = 0; i < 4; i++) out[i] = r[i] * n;
}

#if ER_DIAG == 1
static float QuatDeg(const float* a, const float* b) {
    float d = fabsf(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]);
    return 2.f * acosf(d > 1.f ? 1.f : d) * 57.29578f;
}
#endif

static void __fastcall SolveDetour(BYTE* sv, void* in, void* out, ULONG_PTR* pose) {
    float* q = nullptr;
    float anim[4] = {};
    float w0 = 0.f;
    char leg = 0;
#if ER_DIAG == 1
    AbKey();
#endif
    __try {
        if ((leg = PlayerLeg(sv)) != 0 && (q = AnkleRot(sv, pose)) != nullptr) {
            memcpy(anim, q, sizeof(anim));
            const float n = anim[0] * anim[0] + anim[1] * anim[1] + anim[2] * anim[2] + anim[3] * anim[3];
            if (n < 0.98f || n > 1.02f) q = nullptr;  // not a rotation: leave this frame to the game
            w0 = *reinterpret_cast<float*>(sv + 0xA0);
#if ER_DIAG == 1
            if (!g_abGame)  // A/B: the game's own ankle, no reset
#endif
            if (q && w0 <= 0.f) memcpy(sv + 0x110, anim, sizeof(anim));  // asleep: the stored rotation follows the animation
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        q = nullptr;
    }
    g_orig(sv, in, out, pose);
    (void)leg;
    if (!q) return;
    __try {
        const float w = *reinterpret_cast<float*>(sv + 0xA0);
        float* stored = reinterpret_cast<float*>(sv + 0x110);
#if ER_DIAG == 1
        // the first frames of a jump (a one-frame ankle step at the take-off with the katana, 2026-12-20)
        if (g_lastJumpInject && GetTickCount() - g_lastJumpInject < 50)
            Log("[%7lu ms] foot ik %c jump: w %.2f -> %.2f, wrote %d, pose %.1f deg from the animation, stored %.1f",
                GetTickCount() - g_t0, leg, w0, w, memcmp(q, stored, 16) == 0, QuatDeg(anim, q), QuatDeg(anim, stored));
#endif
#if ER_DIAG == 1
        if (g_abGame) return;
#endif
        // only when the solver wrote its rotation into this ankle this frame (w > 0 and the pose holds the stored value)
        if (w > 0.f && w < 1.f && memcmp(q, stored, 16) == 0) {
            Nlerp(q, anim, stored, w);
#if ER_DIAG == 1
            if (w0 <= 0.f || w < 0.02f)  // the switch-on frame and the last frames before off
                Log("[%7lu ms] foot ik %c: w %.3f -> %.3f, game ankle %.1f deg from the animation, now %.1f (stale skips %d)",
                    GetTickCount() - g_t0, leg, w0, w, QuatDeg(anim, stored), QuatDeg(anim, q), g_stale);
#endif
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

static void Install() {
    static const BYTE kPrologue[] = {0x48, 0x8B, 0xC4, 0x48, 0x89, 0x70, 0x20, 0x55, 0x57, 0x41, 0x54, 0x41, 0x55, 0x41, 0x57};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x831280;
    if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("foot ik: unexpected prologue @0x831280 (%02X %02X) - game foot IK left as is", target[0], target[1]);
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&SolveDetour), reinterpret_cast<void**>(&g_orig));
    if (st == MH_OK) st = MH_EnableHook(target);
    Log("foot ik: ankle blend hook @0x831280: %s", MH_StatusToString(st));
}

}  // namespace footik
