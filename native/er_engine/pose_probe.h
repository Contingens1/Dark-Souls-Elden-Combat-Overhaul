#pragma once
// Pose probe (ER_DIAG only, read-only), 2026-12-20. The player still sees a foot pop on some run-jump landings and a
// pose "teleport" on early jump attacks (Zweihander) after the 19.12 changes; log + video could not show it. This reads
// the player's blended skeleton pose every input frame and logs, from a jump until 2.5 s later, the per-frame rotation
// step of the leg bones (degrees between this frame's and the last frame's local rotation) - a pop is a one-frame spike.
// Layout from a read-only Ghidra pass (work/analizy/poza_kosci/reports/re_bones.md): ChrIns+0x60 = ChrModel (found by a live search; vtable RVA
// 0x12EAF30), ChrModel+0x128 = active MdlMtx (vtable RVA 0x12EACB8: +0x8 mode, +0xC count, +0x10 count * 0x30 B
// hkQsTransform), names: skel = *(*(ChrModel+0x18)+0x30), *(skel+0x28) entries of 0x10 B (name = *entry & ~1),
// count *(skel+0x30). Everything is checked on the first read and logged once ("pose probe: ...").
constexpr ULONG_PTR kChrModelVt = 0x12EAF30, kMdlMtxVt = 0x12EACB8;
static const char* const kPoseBones[] = {"L_Thigh", "L_Calf", "L_Foot", "R_Thigh", "R_Calf", "R_Foot", "Pelvis"};
constexpr int kPoseN = sizeof(kPoseBones) / sizeof(kPoseBones[0]);
struct PoseProbe {
    BYTE* model = nullptr;
    int idx[kPoseN] = {};
    bool ok = false, reported = false;
    float prev[kPoseN][12] = {};
    bool prevOk = false;
    DWORD winFrom = 0;
};
static PoseProbe g_pose;

static bool PoseModel(BYTE*& model, BYTE*& mtx) {
    const ULONG_PTR base = reinterpret_cast<ULONG_PTR>(GetModuleHandleA(nullptr));
    BYTE* pl = LocalPlayerIns();
    if (!pl) return false;
    __try {
        model = *reinterpret_cast<BYTE**>(pl + 0x60);  // found live 2026-12-20 (the static pass said ChrCtrl+0x18)
        if (reinterpret_cast<ULONG_PTR>(model) < 0x10000 || *reinterpret_cast<ULONG_PTR*>(model) != base + kChrModelVt) return false;
        mtx = *reinterpret_cast<BYTE**>(model + 0x128);
        if (reinterpret_cast<ULONG_PTR>(mtx) < 0x10000 || *reinterpret_cast<ULONG_PTR*>(mtx) != base + kMdlMtxVt) return false;
        return true;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
}

// A bone-name table candidate: +0x28 = array of 0x10-byte entries whose first qword (& ~1) points at "Master"-like text.
static bool PoseLooksLikeSkel(BYTE* s, char* first) {
    if (reinterpret_cast<ULONG_PTR>(s) < 0x10000 || (reinterpret_cast<ULONG_PTR>(s) & 7) || IsBadReadPtr(s, 0x38)) return false;
    BYTE* arr = *reinterpret_cast<BYTE**>(s + 0x28);
    int n = *reinterpret_cast<int*>(s + 0x30);
    if (reinterpret_cast<ULONG_PTR>(arr) < 0x10000 || n <= 4 || n > 512 || IsBadReadPtr(arr, 0x10)) return false;
    auto nm = reinterpret_cast<const char*>(*reinterpret_cast<ULONG_PTR*>(arr) & ~1ull);
    if (reinterpret_cast<ULONG_PTR>(nm) < 0x10000 || IsBadReadPtr(nm, 8)) return false;
    for (int i = 0; i < 6; i++) if (nm[i] < 0x20 || nm[i] > 0x7E) return false;
    memcpy(first, nm, 15); first[15] = 0;
    return true;
}

static BYTE* PoseFindSkel(BYTE* model) {
    char first[16];
    __try {
        for (int a = 0; a < 0x200; a += 8) {
            BYTE* p = *reinterpret_cast<BYTE**>(model + a);
            if (PoseLooksLikeSkel(p, first)) { Log("pose probe: skeleton at ChrModel+0x%X (first bone %s)", a, first); return p; }
            if (reinterpret_cast<ULONG_PTR>(p) < 0x10000 || (reinterpret_cast<ULONG_PTR>(p) & 7) || IsBadReadPtr(p, 0x100)) continue;
            for (int b = 0; b < 0x100; b += 8) {
                BYTE* q = *reinterpret_cast<BYTE**>(p + b);
                if (PoseLooksLikeSkel(q, first)) { Log("pose probe: skeleton at ChrModel+0x%X +0x%X (first bone %s)", a, b, first); return q; }
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    Log("pose probe: no skeleton name table found under ChrModel");
    return nullptr;
}

static bool PoseResolve(BYTE* model, int count) {
    __try {
        BYTE* skel = PoseFindSkel(model);
        if (reinterpret_cast<ULONG_PTR>(skel) < 0x10000) {
            // The live pose has the model's bones: c0000.flver (game c0000.chrbnd, work/analizy/poza_kosci/flver_bones.py)
            // has 80, Pelvis 2, L_Thigh 3, L_Calf 4, L_Foot 5, R_Thigh 8, R_Calf 9, R_Foot 10. Used only at exactly 80 bones.
            static const int kC0000[kPoseN] = {3, 4, 5, 8, 9, 10, 2};
            Log("pose probe: pose has %d bones%s", count, count == 80 ? " - using the c0000.flver bone order" : " - unknown order, off");
            if (count != 80) return false;
            memcpy(g_pose.idx, kC0000, sizeof(kC0000));
            return true;
        }
        BYTE* arr = *reinterpret_cast<BYTE**>(skel + 0x28);
        int n = *reinterpret_cast<int*>(skel + 0x30);
        if (reinterpret_cast<ULONG_PTR>(arr) < 0x10000 || n <= 0 || n > 512) return false;
        for (int k = 0; k < kPoseN; k++) g_pose.idx[k] = -1;
        for (int i = 0; i < n; i++) {
            auto name = reinterpret_cast<const char*>(*reinterpret_cast<ULONG_PTR*>(arr + i * 0x10) & ~1ull);
            if (reinterpret_cast<ULONG_PTR>(name) < 0x10000) continue;
            for (int k = 0; k < kPoseN; k++)
                if (strncmp(name, kPoseBones[k], 16) == 0 && name[strlen(kPoseBones[k])] == 0) g_pose.idx[k] = i;
        }
        Log("pose probe: skeleton %d bones, pose %d; L_Thigh %d L_Calf %d L_Foot %d R_Thigh %d R_Calf %d R_Foot %d Pelvis %d",
            n, count, g_pose.idx[0], g_pose.idx[1], g_pose.idx[2], g_pose.idx[3], g_pose.idx[4], g_pose.idx[5], g_pose.idx[6]);
        for (int k = 0; k < kPoseN; k++)
            if (g_pose.idx[k] < 0 || g_pose.idx[k] >= count) return false;
        return true;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
}

// Call once per input frame. window: a jump started (g_lastJumpInject) less than 2.5 s ago.
static void PoseProbeTick() {
    const DWORD now = GetTickCount();
    bool kWin = false;
#if ER_DIAG == 1
    // Dev only: hold K to log the pose without a jump (a baseline of the game's own locomotion, e.g. the sprint gait).
    static DWORD s_kHeld = 0;
    if (GetAsyncKeyState('K') & 0x8000) {
        if (!s_kHeld) Log("pose probe: K window");
        s_kHeld = now;
    }
    if (s_kHeld && now - s_kHeld >= 300) s_kHeld = 0;
    kWin = s_kHeld != 0;
#endif
    const bool inWin = kWin || (g_lastJumpInject && now - g_lastJumpInject < 2500);
    if (!inWin) { g_pose.prevOk = false; return; }
    BYTE *model = nullptr, *mtx = nullptr;
    if (!PoseModel(model, mtx)) { g_pose.prevOk = false; return; }
    int mode = 0, count = 0;
    BYTE* data = nullptr;
    __try {
        mode = *reinterpret_cast<int*>(mtx + 8);
        count = *reinterpret_cast<int*>(mtx + 0xC);
        data = *reinterpret_cast<BYTE**>(mtx + 0x10);
    } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    if (count <= 0 || count > 512 || reinterpret_cast<ULONG_PTR>(data) < 0x10000) return;
    if (model != g_pose.model) {
        g_pose.model = model;
        g_pose.ok = PoseResolve(model, count);
        g_pose.prevOk = false;
        g_pose.reported = false;
    }
    if (!g_pose.ok) return;
    // 0x30 B per bone = a 3x4 row-major matrix (rows r0 r1 r2, translation in the 4th column): found live, the first
    // 16 bytes of Pelvis read as a unit row (-0.04, 1.00, 0.05). Model space (MdlMtx mode 1).
    float m[kPoseN][12];
    __try {
        for (int k = 0; k < kPoseN; k++) memcpy(m[k], data + g_pose.idx[k] * 0x30, 48);
    } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    if (!g_pose.reported) {
        g_pose.reported = true;
        Log("pose probe: mode %d, Pelvis translation %.3f %.3f %.3f, L_Foot %.3f %.3f %.3f (model space, m)", mode,
            m[6][3], m[6][7], m[6][11], m[2][3], m[2][7], m[2][11]);
    }
    if (g_pose.prevOk) {
        float deg[kPoseN], cm[kPoseN];
        float worst = 0.f;
        int wk = 0;
        for (int k = 0; k < kPoseN; k++) {
            const float* a = m[k];
            const float* p = g_pose.prev[k];
            float tr = a[0] * p[0] + a[1] * p[1] + a[2] * p[2] + a[4] * p[4] + a[5] * p[5] + a[6] * p[6] + a[8] * p[8] + a[9] * p[9] + a[10] * p[10];
            float c = (tr - 1.f) * 0.5f;
            c = c > 1.f ? 1.f : c < -1.f ? -1.f : c;
            deg[k] = acosf(c) * 57.29578f;
            float dx = a[3] - p[3], dy = a[7] - p[7], dz = a[11] - p[11];
            cm[k] = sqrtf(dx * dx + dy * dy + dz * dz) * 100.f;
            if (deg[k] > worst) { worst = deg[k]; wk = k; }
        }
        // foot IK (RE work/analizy/poza_kosci/reports/re_foot_ik.md): PlayerCtrl+0x318 / +0x320 = R / L IK object, solver = *(obj+8),
        // weight = solver+0xA0, ramp gain = obj+0x150; ActionCtrl (PlayerCtrl+0x48) +0xA0 bit 17 = IK off
        float wR = -1.f, wL = -1.f, gR = -1.f, g4 = -1.f, g8 = -1.f, gC = -1.f, g10 = -1.f, svD0 = -1.f;
        int off17 = -1, f181 = -1;
        __try {
            BYTE* pc = *reinterpret_cast<BYTE**>(LocalPlayerIns() + 0x68);
            BYTE* oR = *reinterpret_cast<BYTE**>(pc + 0x318);
            BYTE* oL = *reinterpret_cast<BYTE**>(pc + 0x320);
            BYTE* act = *reinterpret_cast<BYTE**>(pc + 0x48);
            if (reinterpret_cast<ULONG_PTR>(oR) >= 0x10000) {
                BYTE* sv = *reinterpret_cast<BYTE**>(oR + 8); gR = *reinterpret_cast<float*>(oR + 0x150);
                g4 = *reinterpret_cast<float*>(oR + 0x154); g8 = *reinterpret_cast<float*>(oR + 0x158); gC = *reinterpret_cast<float*>(oR + 0x15C);
                g10 = *reinterpret_cast<float*>(oR + 0x160); f181 = oR[0x181];
                if (reinterpret_cast<ULONG_PTR>(sv) >= 0x10000) { wR = *reinterpret_cast<float*>(sv + 0xA0); svD0 = *reinterpret_cast<float*>(sv + 0xD0); }
            }
            if (reinterpret_cast<ULONG_PTR>(oL) >= 0x10000) { BYTE* sv = *reinterpret_cast<BYTE**>(oL + 8); if (reinterpret_cast<ULONG_PTR>(sv) >= 0x10000) wL = *reinterpret_cast<float*>(sv + 0xA0); }
            if (reinterpret_cast<ULONG_PTR>(act) >= 0x10000) off17 = (*reinterpret_cast<unsigned*>(act + 0xA0) >> 17) & 1;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
        Log("[%7lu ms] pose +%4lu: L %5.1f %5.1f %5.1f R %5.1f %5.1f %5.1f pelvis %5.1f deg %4.1f cm | foot cm L %4.1f R %4.1f | max %s | L7 %d | ik w L %.2f R %.2f gain %.2f off %d | R +154 %.2f +158 %.2f +15C %.2f +160 %.2f f181 %d sv+D0 %.3f",
            now - g_t0, now - g_lastJumpInject, deg[0], deg[1], deg[2], deg[3], deg[4], deg[5], deg[6], cm[6], cm[2], cm[5],
            kPoseBones[wk], g_mainAnim, wL, wR, gR, off17, g4, g8, gC, g10, f181, svD0);
    }
    memcpy(g_pose.prev, m, sizeof(m));
    g_pose.prevOk = true;
}
