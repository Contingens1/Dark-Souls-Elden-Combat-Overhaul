#pragma once
// Animation tempo per enemy (trial, developer build only): environment variable ER_ENEMY_TEMPO = "thinkId=tempo;thinkId=tempo",
// set by the launcher of a test pack, so the normal game never reads it. Moves, their hit windows and root motion run faster
// together (the same field as the panel's slow motion: ChrIns+0x68 -> +0x18 -> +0xA8); projectiles keep real time.
// Included inside er_engine.cpp after debug_panel.h.
namespace enemytempo {
struct Row { int think; float tempo; bool seen; };
static Row g_rows[24];
static int g_count = -1;  // -1 = not read yet

static void Load() {
    g_count = 0;
    char s[1024];
    DWORD n = GetEnvironmentVariableA("ER_ENEMY_TEMPO", s, sizeof(s));
    if (!n || n >= sizeof(s)) return;
    for (char* p = s; p && *p && g_count < 24;) {
        int id = 0;
        float t = 0.f;
        if (sscanf_s(p, "%d=%f", &id, &t) == 2 && id > 0 && t >= 0.5f && t <= 1.5f) g_rows[g_count++] = {id, t, false};
        p = strchr(p, ';');
        if (p) ++p;
    }
    Log("config: ER_ENEMY_TEMPO=%s (%d enemies)", s, g_count);
}

static int ThinkId(BYTE* chr) {
    BYTE* man = *reinterpret_cast<BYTE**>(chr + 0x570);
    if (reinterpret_cast<ULONG_PTR>(man) < 0x10000) return -1;
    BYTE* ai = *reinterpret_cast<BYTE**>(man + 0x230);
    return reinterpret_cast<ULONG_PTR>(ai) < 0x10000 ? -1 : *reinterpret_cast<int*>(ai + 0xB8);
}

// Every frame, after the panel: the freeze / slow motion of the panel still applies on top.
static void Tick() {
    if (g_count < 0) Load();
    if (!g_count) return;
    dbgpanel::ForEachEnemy([](BYTE* chr) {
        int id = ThinkId(chr);
        for (int i = 0; i < g_count; i++) {
            if (g_rows[i].think != id) continue;
            dbgpanel::WriteAnimSpeed(chr, g_rows[i].tempo * g_dbgTimeScale);
            if (!g_rows[i].seen) Log("[%7lu ms] enemy tempo: think %d chr %p x%.2f", GetTickCount() - g_t0, id, chr, g_rows[i].tempo);
            g_rows[i].seen = true;
        }
    });
}
}  // namespace enemytempo
