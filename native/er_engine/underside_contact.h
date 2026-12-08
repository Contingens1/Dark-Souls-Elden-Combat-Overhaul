// Enemy underside contacts (Asylum Demon c2232 belly and its relatives c2230 / c2231), all builds.
//
// The player's hkpCharacterProxy touches the belly ragdoll body with a normal that points down. The simplex solver
// then pushes the player down-and-out, but no floor plane is part of that solve (the game does the vertical part with
// its own ground cast), so most of the push is lost and the player walks into the model. Fix: for
// contacts with the listed ragdolls whose normal points down, make the constraint plane horizontal.
//
// Layouts (DSR_decrypted.exe, see codex/c2232-kolizja/HANDOFF.md):
//   processConstraintsCallback 0x14029E500: (listener, proxy, hkArray<hkpRootCdPoint>* manifold, simplex input)
//   manifold entry 0x40 B: position +0x00, normal +0x10, collidable A +0x20, collidable B +0x30
//   simplex input: constraints +0x48 (0x40 B each, plane normal +0x00), count +0x50; index i matches manifold i
//
// [Debug] UndersideContact=0 turns it off; UndersideModels is a comma separated list of ragdoll models.
// belly_capsule.h (the shapes of c2230 / c2231) is configured and installed through this header.
#pragma once

#include "belly_capsule.h"

namespace underside {

constexpr ULONG_PTR kCallbackRva = 0x29E500;
constexpr ULONG_PTR kManagerRva = 0x1C77E50;
constexpr ULONG_PTR kBodyVtRva = 0x145BA88;
constexpr ULONG_PTR kRagVtRva = 0x130C558;

using CallbackFn = void*(__fastcall*)(void*, BYTE*, BYTE*, BYTE*);
static CallbackFn g_orig = nullptr;
static BYTE* g_base = nullptr;
static bool g_on = true;
static wchar_t g_models[8][8] = {};
static int g_modelCount = 0;
static unsigned g_flattened = 0;
static float g_minNy = 0.f;
static DWORD g_logAt = 0;

static void LoadConfig(const char* iniPath) {
    belly::LoadConfig(iniPath);
    g_on = GetPrivateProfileIntA("Debug", "UndersideContact", 1, iniPath) != 0;
    char buf[128] = {};
    GetPrivateProfileStringA("Debug", "UndersideModels", "c2232,c2230,c2231", buf, sizeof(buf), iniPath);
    g_modelCount = 0;
    for (const char* p = buf; *p && g_modelCount < 8;) {
        while (*p == ',' || *p == ' ') ++p;
        int n = 0;
        while (*p && *p != ',' && *p != ' ') {
            if (n < 7) g_models[g_modelCount][n++] = static_cast<wchar_t>(*p);
            ++p;
        }
        if (n) g_models[g_modelCount++][n] = 0;
    }
    Log("config: [Debug] UndersideContact=%d UndersideModels=%s", g_on ? 1 : 0, buf);
}

static BYTE* Ptr(const BYTE* p) { return *reinterpret_cast<BYTE* const*>(p); }

static bool IsPlayerProxy(const BYTE* proxy) {
    BYTE* manager = Ptr(g_base + kManagerRva);
    BYTE* player = manager ? Ptr(manager + 0x68) : nullptr;
    BYTE* ctrl = player ? Ptr(player + 0x68) : nullptr;
    BYTE* posData = ctrl ? Ptr(ctrl + 0x28) : nullptr;
    return posData && Ptr(posData + 0x38) == proxy;
}

// The rigid body behind a collidable if it belongs to a ragdoll of a listed model, else nullptr.
static const BYTE* ListedRagdollBody(const BYTE* collidable) {
    if (!collidable || collidable[0x28] != 1) return nullptr;  // 1 = entity (phantoms are 2)
    const BYTE* body = collidable + *reinterpret_cast<const signed char*>(collidable + 0x20);
    if (Ptr(body) != g_base + kBodyVtRva) return nullptr;
    const BYTE* record = Ptr(body + 0x18);
    if (!record) return nullptr;
    const BYTE* rag = Ptr(record);
    if (!rag || Ptr(rag) != g_base + kRagVtRva) return nullptr;
    const BYTE* pwv = Ptr(rag + 0xD0);
    const wchar_t* name = pwv ? reinterpret_cast<const wchar_t*>(Ptr(pwv + 8)) : nullptr;
    if (!name) return nullptr;
    for (int i = 0; i < g_modelCount; ++i)
        if (wcsncmp(name, g_models[i], 8) == 0) return body;
    return nullptr;
}

// Returns the number of constraints changed.
static int Flatten(const BYTE* proxy, const BYTE* manifold, BYTE* input) {
    if (!IsPlayerProxy(proxy)) return 0;
    const BYTE* points = Ptr(manifold);
    const int count = *reinterpret_cast<const int*>(manifold + 8);
    BYTE* constraints = Ptr(input + 0x48);
    const int constraintCount = *reinterpret_cast<const int*>(input + 0x50);
    int changed = 0;
    for (int i = 0; i < count && i < constraintCount && i < 256; ++i) {
        const BYTE* point = points + i * 0x40;
        const float* contactN = reinterpret_cast<const float*>(point + 0x10);
        float* n = reinterpret_cast<float*>(constraints + i * 0x40);
        if (!(n[1] < -0.02f)) continue;                                                // game Y is up
        if (n[0] * contactN[0] + n[1] * contactN[1] + n[2] * contactN[2] < 0.99f) continue;  // layout guard
        const BYTE* body = ListedRagdollBody(Ptr(point + 0x30));
        if (!body) body = ListedRagdollBody(Ptr(point + 0x20));
        if (!body) continue;
        const float ny = n[1];
        float x = n[0], z = n[2], h = sqrtf(x * x + z * z);
        if (h < 0.1f) {  // straight from above: push away from the body's origin instead
            const float* centre = reinterpret_cast<const float*>(body + 0x1A0);
            const float* at = reinterpret_cast<const float*>(point);
            x = at[0] - centre[0];
            z = at[2] - centre[2];
            h = sqrtf(x * x + z * z);
            if (h < 1e-3f) { x = 1.f; z = 0.f; h = 1.f; }
        }
        n[0] = x / h;
        n[1] = 0.f;
        n[2] = z / h;
        if (ny < g_minNy) g_minNy = ny;
        ++changed;
    }
    return changed;
}

static void* __fastcall Detour(void* self, BYTE* proxy, BYTE* manifold, BYTE* input) {
    void* result = g_orig(self, proxy, manifold, input);
    __try {
        g_flattened += Flatten(proxy, manifold, input);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    const DWORD now = GetTickCount();
    if (g_flattened && now - g_logAt >= 1000) {
        Log("underside: %u constraints flattened in the last second (steepest normal.y %.2f)", g_flattened, g_minNy);
        g_flattened = 0;
        g_minNy = 0.f;
        g_logAt = now;
    }
    return result;
}

static void Install() {
    belly::Install();
    if (!g_on || !g_modelCount) return;
    g_base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    static const BYTE kJmp[] = {0xE9, 0xA8, 0x37, 0xF3, 0x01};  // the function is a jmp into the protected section
    BYTE* target = g_base + kCallbackRva;
    if (memcmp(target, kJmp, sizeof(kJmp)) != 0) {
        Log("underside: unexpected bytes @0x29E500 - off");
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&Detour), reinterpret_cast<void**>(&g_orig));
    if (st == MH_OK) st = MH_EnableHook(target);
    Log("underside: hook @0x29E500 %s", MH_StatusToString(st));
}

}  // namespace underside
