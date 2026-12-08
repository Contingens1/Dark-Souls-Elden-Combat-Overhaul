// Belly ragdoll capsule of the Stray Demon (c2230) and Demon Firesage (c2231), all builds.
//
// Vanilla Ragdoll_Pelvis01 does not match the mesh: c2230 hangs too high (the player walks under it), c2231 is a huge
// ball reaching behind the legs. The capsule is replaced in memory when the ragdoll is created; no game files change.
// The new values were fitted BY EYE in Blender (_strata/outputs/c2230/c2230_pelvis01_fix_report.md), not measured.
//
// Layouts (DSR_decrypted.exe, see codex/c2232-kolizja/HANDOFF.md):
//   0x1402B7A40 (rag): picks the root body during ragdoll creation; only caller 0x14037BEA0, after the PWV is attached
//   rag+0x38 -> ragdoll instance: rigid bodies +0x10, count +0x18; rag+0xD0 -> PWV, model name +0x08 (wchar_t*)
//   body: world +0x10, shape +0x20, name +0xB0 (hkStringPtr, bit 0 is a flag)
//   hkpCapsuleShape: radius +0x20, end A +0x30, end B +0x40 (w of both ends repeats the radius)
//
// [Debug] BellyCapsule=0 turns it off; BellyCapsuleModels selects the models.
#pragma once

namespace belly {

constexpr ULONG_PTR kRootBodyRva = 0x2B7A40;

struct Capsule {
    float radius, a[3], b[3];
};
struct Model {
    const wchar_t* name;
    Capsule vanilla;
    bool on;
};
// Local axes: +x up, +z forward. The front end B was then pulled back 7 + 4 cm (0.536 -> 0.426): the player saw a small
// gap in front of the belly.
static const Capsule kFitted = {1.70f, {-0.0316f, 0.f, 0.f}, {-0.3736f, 0.f, 0.426f}};
static Model g_models[] = {
    {L"c2230", {1.5670547f, {0.f, -0.2772001f, 0.f}, {0.f, 0.2772001f, 0.f}}, false},
    {L"c2231", {2.2048006f, {-0.6203334f, 0.0624881f, 0.f}, {-0.6203334f, 0.0724883f, 0.f}}, false},
};

using RootBodyFn = void*(__fastcall*)(BYTE*);
static RootBodyFn g_orig = nullptr;
static bool g_on = true;

static void LoadConfig(const char* iniPath) {
    g_on = GetPrivateProfileIntA("Debug", "BellyCapsule", 1, iniPath) != 0;
    char buf[64] = {};
    GetPrivateProfileStringA("Debug", "BellyCapsuleModels", "c2230,c2231", buf, sizeof(buf), iniPath);
    g_models[0].on = strstr(buf, "c2230") != nullptr;
    g_models[1].on = strstr(buf, "c2231") != nullptr;
    Log("config: [Debug] BellyCapsule=%d BellyCapsuleModels=%s", g_on ? 1 : 0, buf);
}

static BYTE* Ptr(const BYTE* p) { return *reinterpret_cast<BYTE* const*>(p); }

static bool Matches(const BYTE* shape, const Capsule& c) {
    const float* radius = reinterpret_cast<const float*>(shape + 0x20);
    const float* a = reinterpret_cast<const float*>(shape + 0x30);
    const float* b = reinterpret_cast<const float*>(shape + 0x40);
    auto near_ = [](float x, float y) { return fabsf(x - y) < 1e-3f; };
    for (int i = 0; i < 3; ++i)
        if (!near_(a[i], c.a[i]) || !near_(b[i], c.b[i])) return false;
    return near_(*radius, c.radius) && near_(a[3], c.radius) && near_(b[3], c.radius);
}

static void Write(BYTE* shape, const Capsule& c) {
    float* a = reinterpret_cast<float*>(shape + 0x30);
    float* b = reinterpret_cast<float*>(shape + 0x40);
    for (int i = 0; i < 3; ++i) {
        a[i] = c.a[i];
        b[i] = c.b[i];
    }
    a[3] = b[3] = c.radius;
    *reinterpret_cast<float*>(shape + 0x20) = c.radius;
}

// Returns true if this call changed the shape.
static bool Patch(const BYTE* rag) {
    const BYTE* pwv = Ptr(rag + 0xD0);
    const wchar_t* name = pwv ? reinterpret_cast<const wchar_t*>(Ptr(pwv + 8)) : nullptr;
    if (!name) return false;
    const Model* model = nullptr;
    for (const Model& m : g_models)
        if (m.on && wcsncmp(name, m.name, 8) == 0) model = &m;
    if (!model) return false;
    const BYTE* instance = Ptr(rag + 0x38);
    if (!instance) return false;
    BYTE* const* bodies = reinterpret_cast<BYTE* const*>(Ptr(instance + 0x10));
    const int count = *reinterpret_cast<const int*>(instance + 0x18);
    for (int i = 0; bodies && i < count && i < 128; ++i) {
        const BYTE* body = bodies[i];
        if (!body) continue;
        const char* bodyName = reinterpret_cast<const char*>(reinterpret_cast<ULONG_PTR>(Ptr(body + 0xB0)) & ~1ull);
        if (!bodyName || strcmp(bodyName, "Ragdoll_Pelvis01") != 0) continue;
        BYTE* shape = Ptr(body + 0x20);
        if (!shape) break;
        if (Matches(shape, kFitted)) {
            Log("belly: %ls capsule already replaced", model->name);
            return false;
        }
        if (!Matches(shape, model->vanilla)) {
            const float* v = reinterpret_cast<const float*>(shape + 0x20);
            Log("belly: %ls unexpected shape (r %.4f, A %.4f %.4f %.4f) - left alone", model->name, v[0], v[4], v[5], v[6]);
            return false;
        }
        Write(shape, kFitted);
        // A body that is not in a world yet gets its broadphase box from the new shape when it is added.
        Log("belly: %ls Pelvis01 capsule replaced (r %.3f, front z %.3f, body in world: %d)", model->name, kFitted.radius,
            kFitted.b[2], Ptr(body + 0x10) ? 1 : 0);
        return true;
    }
    Log("belly: %ls has no usable Ragdoll_Pelvis01", model->name);
    return false;
}

static void* __fastcall Detour(BYTE* rag) {
    void* result = g_orig(rag);
    __try {
        Patch(rag);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    return result;
}

static void Install() {
    if (!g_on || (!g_models[0].on && !g_models[1].on)) return;
    static const BYTE kProlog[] = {0x40, 0x57, 0x48, 0x83, 0xEC, 0x20, 0x48, 0x8B, 0x51, 0x38};
    BYTE* target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + kRootBodyRva;
    if (memcmp(target, kProlog, sizeof(kProlog)) != 0) {
        Log("belly: unexpected bytes @0x2B7A40 - off");
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&Detour), reinterpret_cast<void**>(&g_orig));
    if (st == MH_OK) st = MH_EnableHook(target);
    Log("belly: hook @0x2B7A40 %s", MH_StatusToString(st));
}

}  // namespace belly
