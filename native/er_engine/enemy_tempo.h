#pragma once
// Tempo of some base-game bosses ([Bosses] BossTempo, on with the boss module: the player's decision of 2026-12-25): their animations run faster,
// so moves, hit windows and root motion speed up together (enemies::WriteAnimSpeed); projectiles keep real time.
// Developer builds also read the environment variable ER_ENEMY_TEMPO = "thinkId=tempo;thinkId=tempo", set by the launcher of a
// test pack; it replaces the table below. Included inside er_engine.cpp after enemy_walk.h.
namespace enemytempo {
struct Row { int think; float tempo; bool seen; };
// NpcThinkParam id of the boss, tempo. GUESSED values (2026-12-24, DZIENNIK W-140), not measured in any other game.
static Row g_rows[24] = {
    {236001, 1.15f}, {527100, 1.15f},  // Smough and the big Ornstein, second phase
    {236000, 1.05f}, {527000, 1.05f},  // the two together
    {528000, 1.15f},                   // Quelaag
    {232000, 1.10f}, {225000, 1.10f},  // Iron Golem, Taurus Demon
    {522000, 1.10f}, {323000, 1.10f},  // Nito, Moonlight Butterfly
    {520000, 1.10f},                   // Centipede Demon
    {332000, 1.35f}, {332001, 1.35f},  // Pinwheel and his copies (GUESS of 2026-12-25, accepted by the player to try 2026-12-26)
};
constexpr int kTableRows = 12;
static int g_count = 0;  // 0 = off, nothing is written

static void Configure(bool on) {
    g_count = on ? kTableRows : 0;
#if ER_DIAG == 1
    char s[1024];
    DWORD n = GetEnvironmentVariableA("ER_ENEMY_TEMPO", s, sizeof(s));
    if (!n || n >= sizeof(s)) return;
    g_count = 0;
    for (char* p = s; p && *p && g_count < 24;) {
        int id = 0;
        float t = 0.f;
        if (sscanf_s(p, "%d=%f", &id, &t) == 2 && id > 0 && t >= 0.5f && t <= 1.5f) g_rows[g_count++] = {id, t, false};
        p = strchr(p, ';');
        if (p) ++p;
    }
    Log("config: ER_ENEMY_TEMPO=%s (%d enemies)", s, g_count);
#endif
}

static int ThinkId(BYTE* chr) {
    BYTE* man = *reinterpret_cast<BYTE**>(chr + 0x570);
    if (!enemies::Valid(man)) return -1;
    BYTE* ai = *reinterpret_cast<BYTE**>(man + 0x230);
    return enemies::Valid(ai) ? *reinterpret_cast<int*>(ai + 0xB8) : -1;
}

// Every frame, after the panel: the freeze / slow motion of the panel still applies on top.
static void Tick() {
    if (!g_count) return;
    enemies::ForEachEnemy([](BYTE* chr) {
        int id = ThinkId(chr);
        for (int i = 0; i < g_count; i++) {
            if (g_rows[i].think != id) continue;
            float t = g_rows[i].tempo;
#if ER_DIAG != 0
            t *= g_dbgTimeScale;
#endif
            enemies::WriteAnimSpeed(chr, t);
            if (!g_rows[i].seen) Log("[%7lu ms] enemy tempo: think %d chr %p x%.2f", GetTickCount() - g_t0, id, chr, g_rows[i].tempo);
            g_rows[i].seen = true;
        }
    });
}
}  // namespace enemytempo
