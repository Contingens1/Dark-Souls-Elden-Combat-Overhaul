// er_engine - loader modu "ER engine" dla Dark Souls Remastered (proxy dinput8.dll).
// Etap 0: przekazuje DirectInput8Create do systemowego dinput8.dll i loguje stan procesu.
// Hooki mechanik (skok z miejsca, estus w ruchu, roll-strafe) dochodza w etapie 2.
#include <windows.h>
#include <cstdio>
#include <cstdarg>
#include <share.h>
#include <string>
#include <cmath>
#include <cfloat>
#include <vector>
#include <xinput.h>
#include <intrin.h>
#include "MinHook.h"

static HMODULE g_real = nullptr;
// ER_DIAG=1 (domyslnie): sondy, zrzut .text, logi testowe. Wydanie: /DER_DIAG=0 (build.bat release).
// ER_DIAG=2 = tester build shipped next to the release DLL (bin\er_engine_diag.dll, since 0.5.5): the same log,
// probes and F8 as ER_DIAG=1, but no .text dump, no developer keys (F5-F7, F9), no submit probes, and the log starts
// fresh every run (the previous one is kept as er_engine.prev.log).
#ifndef ER_DIAG
#define ER_DIAG 1
#endif
constexpr bool kDiag = ER_DIAG != 0;
constexpr bool kDevDiag = ER_DIAG == 1;

static FILE* g_log = nullptr;
static char g_dir[MAX_PATH];  // katalog z DLL (log, zrzuty)

// Log: start gry idzie od razu do pliku. Od pierwszej klatki gry wpisy trafiaja do bufora w pamieci
// (ostatnie kLogRingLines linii) i NIE sa zapisywane - plik nie rosnie. F8 zrzuca bufor do pliku
// (historia sprzed znacznika) i przez kLogAfterMs pisze dalej wprost (to, co dzieje sie tuz po nim).
constexpr int kLogRingLines = 6000, kLogLineLen = 240;
constexpr DWORD kLogAfterMs = 3000;
static char g_logRing[kLogRingLines][kLogLineLen];
static int g_logRingNext = 0, g_logRingCount = 0;
static bool g_logToRing = false;
static DWORD g_logDirectUntil = 0;
static CRITICAL_SECTION g_logLock;
static bool g_logLockReady = false;

static void Log(const char* fmt, ...) {
    if (!g_log || !g_logLockReady) return;
    char line[kLogLineLen];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf_s(line, sizeof(line), _TRUNCATE, fmt, ap);
    va_end(ap);
    EnterCriticalSection(&g_logLock);
    if (g_logToRing && GetTickCount() >= g_logDirectUntil) {
        strcpy_s(g_logRing[g_logRingNext], line);
        g_logRingNext = (g_logRingNext + 1) % kLogRingLines;
        if (g_logRingCount < kLogRingLines) ++g_logRingCount;
    } else {
        fputs(line, g_log);
        fputc('\n', g_log);
        fflush(g_log);
    }
    LeaveCriticalSection(&g_logLock);
}

// F8: historia z bufora do pliku + okno zapisu wprost.
static void LogDump() {
    if (!g_log || !g_logLockReady) return;
    EnterCriticalSection(&g_logLock);
    fprintf(g_log, "----- zrzut bufora: %d linii sprzed znacznika -----\n", g_logRingCount);
    int start = (g_logRingNext - g_logRingCount + kLogRingLines) % kLogRingLines;
    for (int i = 0; i < g_logRingCount; ++i) {
        fputs(g_logRing[(start + i) % kLogRingLines], g_log);
        fputc('\n', g_log);
    }
    g_logRingCount = 0;
    g_logDirectUntil = GetTickCount() + kLogAfterMs;
    fflush(g_log);
    LeaveCriticalSection(&g_logLock);
}

// Automatic F8 for events the player does not notice (hang repairs, silent move-flag drops) and on exit, so a test
// without F8 still leaves the history in the file (ER_DIAG only; at most one dump per kAutoDumpGapMs, exit always).
constexpr DWORD kAutoDumpGapMs = 5000;
static void LogAutoDump(const char* why, bool force = false) {
    if (!kDiag) return;
    static DWORD last = 0;
    DWORD now = GetTickCount();
    if (!force && last && now - last < kAutoDumpGapMs) return;
    last = now ? now : 1;
    LogDump();
    Log("===== AUTO-ZAPIS (%s) =====", why);
}

static void OpenLog(HMODULE self) {
    char path[MAX_PATH];
    GetModuleFileNameA(self, path, MAX_PATH);
    char* slash = strrchr(path, '\\');
    if (slash) {
        slash[1] = 0;
        strcpy_s(g_dir, path);
        strcpy_s(slash + 1, path + MAX_PATH - (slash + 1), "er_engine.log");
    }
    // Dopisywanie (kolejne sesje w jednym pliku, np. testy A/B); czytelny w trakcie gry.
    // Tester build: one run per file, the previous run kept as er_engine.prev.log (the file the tester sends stays small).
    if (ER_DIAG == 2 && slash) {
        char prev[MAX_PATH];
        strcpy_s(prev, path);
        if (char* dot = strrchr(prev, '.')) *dot = 0;
        strcat_s(prev, ".prev.log");
        MoveFileExA(path, prev, MOVEFILE_REPLACE_EXISTING);
    }
    InitializeCriticalSection(&g_logLock);
    g_logLockReady = true;
    g_log = _fsopen(path, "a", _SH_DENYNO);
    if (g_log) {
        char cmd[512] = {};
        strncpy_s(cmd, GetCommandLineA(), _TRUNCATE);
        fprintf(g_log, "\n########## NOWA SESJA (tick %lu) ##########\n", GetTickCount());
    }
}

static bool LoadReal() {
    if (g_real) return true;
    char sys[MAX_PATH];
    GetSystemDirectoryA(sys, MAX_PATH);
    strcat_s(sys, "\\dinput8.dll");
    g_real = LoadLibraryA(sys);
    Log("system dinput8: %s -> %p", sys, g_real);
    return g_real != nullptr;
}

static void DescribeProcess() {
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    auto dos = reinterpret_cast<IMAGE_DOS_HEADER*>(base);
    auto nt = reinterpret_cast<IMAGE_NT_HEADERS64*>(base + dos->e_lfanew);
    Log("exe base %p, timestamp %u, image size %#x", base, nt->FileHeader.TimeDateStamp,
        nt->OptionalHeader.SizeOfImage);
    auto sec = IMAGE_FIRST_SECTION(nt);
    for (int i = 0; i < nt->FileHeader.NumberOfSections; ++i, ++sec)
        Log("  section %-8.8s rva %#010x size %#010x", sec->Name, sec->VirtualAddress, sec->Misc.VirtualSize);
}

// Szuka wzorca bajtow w pierwszej sekcji .text exe ("48 8B ?? 05", ?? = dowolny bajt).
// Uzywane przez hooki etapu 2 - sygnatury zamiast sztywnych adresow.
BYTE* FindPattern(const char* pattern) {
    BYTE pat[256];
    bool any[256];
    int n = 0;
    for (const char* p = pattern; *p && n < 256;) {
        if (*p == ' ') { ++p; continue; }
        if (p[0] == '?') { any[n] = true; pat[n++] = 0; p += (p[1] == '?') ? 2 : 1; continue; }
        any[n] = false;
        pat[n++] = static_cast<BYTE>(strtoul(std::string(p, 2).c_str(), nullptr, 16));
        p += 2;
    }
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    auto nt = reinterpret_cast<IMAGE_NT_HEADERS64*>(base + reinterpret_cast<IMAGE_DOS_HEADER*>(base)->e_lfanew);
    auto sec = IMAGE_FIRST_SECTION(nt);
    BYTE* start = base + sec->VirtualAddress;
    BYTE* end = start + sec->Misc.VirtualSize - n;
    for (BYTE* cur = start; cur < end; ++cur) {
        int i = 0;
        while (i < n && (any[i] || cur[i] == pat[i])) ++i;
        if (i == n) return cur;
    }
    return nullptr;
}


// Arxan trzyma czesc .text zaszyfrowana na dysku i odszyfrowuje ja w pamieci. Czekamy, az
// zapis kierunku przewrotu (RVA 0x398E4F, build A45AAA36...) bedzie czytelny, i zrzucamy
// pierwsza sekcje .text do pliku - do analizy w Ghidrze (tools/splice_text_dump.py).
static void DumpDecryptedText() {
    static const BYTE kRollWrite[] = {0xC6, 0x87, 0x93, 0x00, 0x00, 0x00, 0x01, 0x80, 0x8F, 0xC4, 0x01, 0x00, 0x00, 0x01};
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    auto nt = reinterpret_cast<IMAGE_NT_HEADERS64*>(base + reinterpret_cast<IMAGE_DOS_HEADER*>(base)->e_lfanew);
    auto text = IMAGE_FIRST_SECTION(nt);
    char path[MAX_PATH];
    sprintf_s(path, "%stext_dump_%08x.bin", g_dir, nt->FileHeader.TimeDateStamp);
    if (GetFileAttributesA(path) != INVALID_FILE_ATTRIBUTES) {
        Log("zrzut .text juz istnieje (%s) - pomijam", path);
        return;
    }
    for (int i = 0; i < 240; ++i) {  // do 120 s
        if (memcmp(base + 0x398E4F, kRollWrite, sizeof(kRollWrite)) == 0) {
            Sleep(3000);  // pozostale strony moga odszyfrowywac sie chwile pozniej
            if (FILE* f = _fsopen(path, "wb", _SH_DENYNO)) {
                fwrite(base + text->VirtualAddress, 1, text->Misc.VirtualSize, f);
                fclose(f);
                Log("Arxan odszyfrowany po %d ms; zrzut .text (%#x B) -> %s", i * 500, text->Misc.VirtualSize, path);
            }
            return;
        }
        Sleep(500);
    }
    Log("UWAGA: kod przewrotu nieczytelny po 120 s - inny build exe? zrzut pominiety");
}

// --- Sonda flag zadan akcji (tylko odczyt) -------------------------------------------------
// RVA 0x396860: handler wejscia gracza (ten sam punkt hookuje DSROmniRoll). ctx+0x84..0xBC to
// bajtowe flagi "gracz chce akcji X" (przewrot 0x93-0x96, ...), ctx+0x1C4 bit "jest zadanie".
// Logujemy zmiany flag, zeby przypisac je do przyciskow (skok, estus, sprint).
using InputHandlerFn = void(__fastcall*)(void* ctx, float dt, void* p3);
static InputHandlerFn g_origInput = nullptr;
static BYTE g_prevFlags[0x1C8 - 0x84];
static DWORD g_t0 = 0;

// Zadanie skoku (ustalone sonda + dekompilacja 0x398920): flaga +0xAE, jej licznik czasu
// (float) w +0xF0 + 4*(flaga-0x84), bit "jest zadanie" +0x1C4. Vanilla ustawia +0xAE tylko w
// sprincie (stan ruchu == 3) z wychylona galka - tu wstawiamy je sami z osobnego przycisku.
constexpr int kJumpFlag = 0xAE;
constexpr int kAnyRequest = 0x1C4;

// Jump key on the keyboard = the row "Jump" of the game's own control settings (player 2026-12-26; before: always J). The game
// uses that key only to jump out of a sprint. Its key tables: [exe+0x1CB5420] -> +8 .. +0x10 = two slots of 0x148 bytes (first
// and second key of every action) -> +0x30, 8 bytes per action (key code, modifier; 0x12C = none); 0x13 = sprint / roll, 0x14 = jump. The game itself compares the two entries
// (0x398D5B, 0x398E8B: a jump key of its own or the shared one) and asks for the key with vtable +0x18 (0xC96120). By
// default both are Space: one press would roll and jump, so the jump stays on J until the player gives them two keys.
static bool GameJumpKey(bool* down) {
    constexpr int kActRoll = 0x13, kActJump = 0x14;
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        BYTE* mgr = *reinterpret_cast<BYTE**>(base + 0x1CB5420);
        if (!mgr || *reinterpret_cast<BYTE**>(mgr) != base + 0x12D2FD0) return false;
        BYTE* const first = *reinterpret_cast<BYTE**>(mgr + 8);
        BYTE* const end = *reinterpret_cast<BYTE**>(mgr + 0x10);
        auto entry = [](BYTE* slot, int act) { return (*reinterpret_cast<const unsigned long long* const*>(slot + 0x30))[act]; };
        bool any = false;
        for (BYTE* j = first; j < end; j += 0x148) {
            const unsigned long long key = entry(j, kActJump);
            if ((key & 0xFFFFFFFF) == 0x12C) continue;
            any = true;
            for (BYTE* r = first; r < end; r += 0x148)
                if (entry(r, kActRoll) == key) return false;  // one press would do both
        }
        if (!any) return false;
        using KeyFn = unsigned long long(__fastcall*)(void*, int);
        *down = ((*reinterpret_cast<KeyFn**>(mgr))[0x18 / 8](mgr, kActJump) & 0xFF) != 0;
        return true;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
}

static bool JumpButtonDown() {
    if (GetForegroundWindow() == nullptr) return false;
    DWORD pid = 0;
    GetWindowThreadProcessId(GetForegroundWindow(), &pid);
    if (pid != GetCurrentProcessId()) return false;  // tylko gdy gra ma fokus
    bool down = false;
    static int own = -1;
    const bool ownKey = GameJumpKey(&down);
    if (own != (ownKey ? 1 : 0)) {
        own = ownKey ? 1 : 0;
        Log("[%7lu ms] jump key: %s", GetTickCount() - g_t0,
            own ? "the one of the game's settings" : "J (the game has jump and roll on the same key, or no jump key)");
    }
    if (ownKey ? down : (GetAsyncKeyState('J') & 0x8000) != 0) return true;
    // Pad czytamy przez xinput1_3 zaladowany juz przez gre - bez drugiej wersji XInput w procesie
    // (z dolinkowanym xinput1_4 pad przestawal dzialac w grze).
    using GetStateFn = DWORD(WINAPI*)(DWORD, XINPUT_STATE*);
    static GetStateFn getState = [] {
        HMODULE m = GetModuleHandleA("xinput1_3.dll");
        return m ? reinterpret_cast<GetStateFn>(GetProcAddress(m, "XInputGetState")) : nullptr;
    }();
    XINPUT_STATE xs{};
    return getState && getState(0, &xs) == ERROR_SUCCESS && (xs.Gamepad.wButtons & XINPUT_GAMEPAD_LEFT_THUMB);
}

// Czy gracz wychyla galke/WSAD (ponad martwa strefe) - wybor wariantu skoku.
static bool MovementHeld() {
    for (int k : {'W', 'A', 'S', 'D'})
        if (GetAsyncKeyState(k) & 0x8000) return true;
    using GetStateFn = DWORD(WINAPI*)(DWORD, XINPUT_STATE*);
    static GetStateFn getState = [] {
        HMODULE m = GetModuleHandleA("xinput1_3.dll");
        return m ? reinterpret_cast<GetStateFn>(GetProcAddress(m, "XInputGetState")) : nullptr;
    }();
    XINPUT_STATE xs{};
    if (!getState || getState(0, &xs) != ERROR_SUCCESS) return false;
    float x = xs.Gamepad.sThumbLX, y = xs.Gamepad.sThumbLY;
    return x * x + y * y > 8000.0f * 8000.0f;  // ok. 25% wychylenia
}

// Warianty skoku (animacje dodane przez tools/add_jump_anims.py): 901 z postoju, 902 w ruchu.
// Skok ze sprintu (vanilla) zostaje 900.
constexpr int kJumpAnimVanilla = 900;
constexpr int kFallAnimGame = 1550, kFallAnimAfterJump = 1551;  // W-111: game's fall loop / ER flight loop
// A long flight after the jump (off a ledge) goes back from the ER loop to the game's 1550 before the game's own landing:
// the ER loop's tucked left leg is 40-57 cm from every landing start (DSR 1750 / 2020 and ER 1755 / 1760 alike), DSR
// 1550 is 17-28 cm (work/analizy/przeskok_nog/pose_gap_high.py), and a ledge drop with DSR 1550 lands clean (frame-
// stepped 19.12). On flat ground the game asks for 1550 47-141 ms before the touchdown (W-111 log, 92 jumps), so the
// switch waits kFallLoopBackMs; the blend length is a guess (no ER source), long enough to hide the leg change in the air.
// 300 ms (was 200, 19.12): a flat run jump keeps 1551 for 156-187 ms before the touchdown (live recording 19.12), 200 ms
// was too close and could switch to 1550 a frame before the ground.
constexpr DWORD kFallLoopBackMs = 300;
constexpr float kFallLoopBackBlendSec = 0.4f;
static void* g_fallLoopCtx = nullptr;
static int g_fallLoopA6 = 0;
static DWORD g_fallLoopAt = 0;  // 1551 started on layer 8 (0 = not playing)
static bool g_fallLoopBack = false;  // this flight already went back to 1550 (no second swap); reset by AirMomentumStart
constexpr int kJumpAnimStanding = 901;
constexpr int kJumpAnimMoving = 902;
// Run jumps while locked on, numbered by ER's JumpDirection (c0000.hks ExecJump): 1 back, 2 left, 3 right
// (906-908, tools/add_jump_dirs.py); 0 = front = 902.
constexpr int kJumpAnimDirBase = 905;
static int JumpDirOf(int anim) { return anim > kJumpAnimDirBase && anim <= kJumpAnimDirBase + 3 ? anim - kJumpAnimDirBase : 0; }
static bool IsJumpAnim(int anim) { return (anim >= 900 && anim <= 902) || JumpDirOf(anim) != 0; }
static int g_jumpVariant = kJumpAnimVanilla;

static DWORD g_lastJumpInject = 0;  // GetTickCount() ostatniego wstrzyknietego skoku

// Stan ruchu postaci - getter, ktorego gra uzywa przy skoku ze sprintu (0x398920):
// 0 stoi, 1/2 marsz/bieg, 3 sprint. Argument = p3 handlera wejscia.
using MoveStateFn = char(__fastcall*)(void* p3);

static float g_jumpHScale = 1.f;              // horizontal scale of the jump (sprint jump soon after a sprint landing)
static bool LandDashJumpScale(float* scale);  // below, land-to-run section

static int PickJumpVariant(void* p3) {
    g_jumpHScale = 1.f;
    float scale;
    if (LandDashJumpScale(&scale)) { g_jumpHScale = scale; return kJumpAnimVanilla; }
    if (p3) {
        static auto moveState = reinterpret_cast<MoveStateFn>(reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x37BB60);
        char st = moveState(p3);
        if (st == 3) return kJumpAnimVanilla;  // sprint: pelny skok DSR
        return st == 0 ? kJumpAnimStanding : kJumpAnimMoving;
    }
    return MovementHeld() ? kJumpAnimMoving : kJumpAnimStanding;
}

static void InjectStandingJump(BYTE* ctx, float dt, void* p3) {
    static bool wasDown = false;
    bool down = JumpButtonDown();
    if (down && !wasDown) {
        g_lastJumpInject = GetTickCount();
        g_jumpVariant = PickJumpVariant(p3);
        ctx[kJumpFlag] = 1;
        *reinterpret_cast<float*>(ctx + 0xF0 + 4 * (kJumpFlag - 0x84)) = dt;
        ctx[kAnyRequest] |= 1;
        Log("[%7lu ms] wstrzykniete zadanie skoku (+0xAE)", GetTickCount() - g_t0);
    }
    wasDown = down;
}

static void CancelLandingRollIfIdle();  // nizej, przy sondzie PlayAnim
static void AttackSpeedTick(float dt);  // nizej, czasy atakow z ER
static void AirControlTick(float dt);   // nizej, sterowanie w locie
static void AirControlOnPlayAnim(int anim, int layer);
static void PhysProbeTick();            // nizej, sonda fizyki skoku (tylko odczyt)
static void EnemyProbeTick();           // below: enemy attack probe (read-only, ER_DIAG)
static void AirProbeOnPlayAnim(void* ctx, int anim, int layer, bool me);  // air_probe.h (read-only, ER_DIAG)
static void PoseProbeTick();  // pose_probe.h (read-only, ER_DIAG)
static void AirProbeTick();
#if ER_DIAG == 1
static void FallProbeTick();            // below: fall damage probe (read-only, dev builds)
#endif
namespace enemytempo { static void Configure(bool on); static void Tick(); }  // enemy_tempo.h: [Bosses] BossTempo
#if ER_DIAG != 0
// debug_panel.h: test panel (keys: er_panel.ini). Dev builds: always on; tester build (ER_DIAG=2): only with [Debug] Panel=1
// (cheats and the arena reset change the save). Never in the release DLL.
namespace dbgpanel { static void Tick(float dt); static void NoclipVelocity(BYTE* posData, float* out); }
static bool g_debugPanelOn = ER_DIAG == 1;
static float g_dbgTimeScale = 1.f;  // panel slow motion / freeze: every SetAnimSpeed is multiplied by it
#endif
static void HangProbeTick(const BYTE* ctx, void* p3);  // below: frozen-player probe (read-only, ER_DIAG)
static void AirMomentumTick(float dt);  // nizej, rozped w spadaniu po skoku
static void AirMomentumStart(int anim);
static bool InDllJumpFlight();  // below AirMomentumStart: a jump this DLL started is still in the air
static void AirMomentumOnOtherAnim();
static void LandRunOnTouchdown(const char* how);              // below: ER landing into a run ([Jump] LandToRun)
static bool LandRunOnPlayAnim(void* ctx, int anim, int layer);  // below: the game's requests while it plays
static void LandStandOnTouchdown(const char* how);              // below: ER standing landing 909 (W-111)
static bool LandStandOnPlayAnim(void* ctx, int anim, int layer);
static void LandRunTick(void* p3);
#if ER_DIAG == 1
static void LocoProbeTick(void* p3);                            // below: locomotion controller around a touchdown
#endif
static void* g_momCtx = nullptr;        // ctx i a6 zlecenia skoku - do zakonczenia animacji
static DWORD g_sprintSeenAt = 0;        // last input frame with the sprint flag (+0x1E4) on (SprintHeavySubstitute)
static int g_momA6 = 0;
static float PhysF(const BYTE* ph, int off);
static DWORD g_physProbeAt = 0;        // start sondy fizyki (GetTickCount() zlecenia skoku)
static bool g_momEnabled = true;        // F7 (diag) przelacza - test A/B
static void* g_rollCtx = nullptr;       // ctx i a6 ostatniego uniku gracza (diagnoza zawieszenia po uniku)
static int g_rollA6 = 0;
static bool g_momActive = false;        // rozped przejety (faza spadania po skoku)
static int AirAttackSubstitute(void* ctx, int anim, int layer, int a6);  // nizej: atak w locie -> atak z wyskoku ER
static void AirAttackTick(float dt);  // nizej: ladowanie w ataku z wyskoku
static void AirAttackBuffer(BYTE* ctx);  // nizej: klik ataku przed otwarciem okna w skoku
static void GroundSpeedSample();  // below: ground speed before a jump ([Jump] FallSpeedFromGround)
static void PickupTick(void* p3);  // below: ends the upper-body pick-up copy ([Items] PickupWhileMoving)
static BYTE* AnimLayerRecord(void* ctx, int layer);  // below (jump attack section): per-layer animation record
static bool AirAttackKeepLanding(int anim, int layer);
static void AirAttackAfterPlayAnim(int anim, int layer);  // nizej: ladowanie po tym, jak gra konczy atak
static bool g_airAtkMoveLock = false;   // recovery po ladowaniu ataku z wyskoku: osie ruchu = 0
static bool g_inInputHandler = false;   // the game's input handler runs (InputDetour)
// [Jump] LandInputQueue (W-128, 2026-12-23): a roll or attack pressed while a jump attack lands waits and comes out when
// ER's window opens (LandInputQueueTick). Before, the DLL only cleared the requests up to its own times (the roll's was a
// guess, 1.42 s against ER's 1.20 s for the great axe) and the handler saw no stick direction: an early press was lost.
static bool g_landInputQueue = true;
static bool g_airAtkPressR2 = false;     // the newest attack press was R2 (input flag +0x89), not R1 (+0x84 / +0x8B)
static bool g_landRollRaised = false;    // this frame's roll request comes from the queue, not from a key
static void LandInputQueueTick(BYTE* ctx, float dt);
static float g_axis[2] = {};           // ostatnie osie ruchu (hook 0x1A3700/0x1A3750)

// Sonda uzycia przedmiotu: flaga +0x92 (zadanie uzycia przedmiotu, sonda 2026-11-11).
constexpr int kItemFlag = 0x92;
static DWORD g_lastItemReq = 0;

// --- Bufor uniku (jak w ER) ---------------------------------------------------------------------
// Log 2026-11-12: gra zglasza unik (+0x93) tylko wtedy, gdy w chwili wcisniecia klawisza uniku jest juz
// kierunek. Klawisz uniku wcisniety 15-30 ms PRZED klawiszem kierunku = brak reakcji (ani unik, ani odskok).
// Tu: jesli klawisz uniku poszedl w dol bez kierunku i bez zadania, przez kRollBufferMs czekamy na kierunek
// i wtedy sami wstawiamy zadanie uniku (tak samo jak skok: flaga, licznik czasu, bit "jest zadanie").
// Klawisza uniku nie znamy z konfiguracji gry - uczymy sie go z udanych unikow (ktory klawisz/przycisk
// zmienil stan w klatce, w ktorej gra zglosila unik) i zapisujemy obok DLL.
constexpr int kRollFlag = 0x93;
constexpr DWORD kRollBufferMs = 250;
constexpr DWORD kRollAxisHoldMs = 20;    // kierunek musi trwac tyle, zanim podamy grze wcisniecie uniku
// Bufor v4: zamiast wstawiac flage +0x93 po fakcie (omijalo to DSROmniRoll - unik szedl na wprost), podajemy grze
// jednorazowo "klawisz uniku wlasnie wcisniety" (hook FUN_1401a46b0, akcja 0x5C) w klatce, w ktorej jest juz kierunek.
// Gra sama przechodzi wtedy swoja sciezke uniku przy wcisnieciu (FUN_140398920), razem z hookami DSROmniRoll.
static bool g_fakeRollPress = false;
using RollPressFn = unsigned long long(__fastcall*)(void*);
static RollPressFn g_origRollPress = nullptr;
static unsigned long long __fastcall RollPressDetour(void* p) {
    unsigned long long r = g_origRollPress(p);
    return g_fakeRollPress ? ((r & ~0xFFull) | 1) : r;
}
constexpr DWORD kRollDupMs = 400;        // gra potrafi zglosic unik drugi raz przy puszczeniu klawisza - kasujemy
static DWORD g_rollAxisSince = 0;        // od kiedy kierunek jest wychylony (0 = nie jest)
static DWORD g_rollInjectedAt = 0;
constexpr int kKeyCodes = 256 + 16;      // klawisze/mysz (VK) + 16 przyciskow pada (256 + nr bitu)
static bool g_keyDown[kKeyCodes];
static bool g_keyEdgeDown[kKeyCodes], g_keyEdgeUp[kKeyCodes];
static DWORD g_keyDownAt[kKeyCodes];
static int g_rollKey = -1;
// Learned roll / sprint key per device: [0] keyboard / mouse (VK), [1] pad (256 + XInput bit; default B = bit 13, the
// game's default pad roll). g_rollKey is the one pressed last (PollKeys). Player test 17.11: the file held the mouse
// button 0x006 from a keyboard session, so on the pad the B presses were not the roll key until three rolls taught it
// again (157 s): locked-on rolls went out on the press and the lock-on sprint did not start.
static int g_rollKeyDev[2] = {-1, 256 + 13};
static int g_rollVotes[kKeyCodes];
static DWORD g_rollPendingUntil = 0;
static char g_rollKeyPath[MAX_PATH];
static bool g_rollBufferOn = true;       // F6 (diag) toggles live - A/B test
static bool g_omniRollOn = true;         // F5 (diag) / er_engine.ini [Roll] OmniRoll=1

static BYTE* ChrPosData();               // defined below in AirControl section
static BYTE* g_inputCtx = nullptr;       // local player's input ctx (0x396860)
static void* g_playerAnimCtx = nullptr;  // local player's PlayAnim ctx (g_inputCtx + 0x3A0)
static bool g_attackFaceOn = true;     // [Roll] AttackFaceTarget (test): attack after a locked-on roll faces the target
static void AttackFaceOnRollStart();   // below ScanEnemyAggro
static float g_omniLastStickYaw = 0.0f;
static DWORD g_omniLastStickAt = 0;
static bool g_omniArmed = false;
static float g_omniArmedYaw = 0.0f;
static DWORD g_omniArmedAt = 0;
static bool g_omniActive = false;
static float g_omniActiveYaw = 0.0f;
static float g_omniHoldElapsed = 0.0f;
constexpr DWORD kOmniQueuedMaxMs = 4500; // a queued roll may wait this long (longest knockdown: roll from 3.0 s)
constexpr float kOmniHoldSec = 0.50f;   // covers 0..0.07s pre-JT7 gap + roll travel, ends before ~0.56s cancel window
// [Roll] DirectionalRolls (W-137, 2026-12-23): Elden Ring's locked-on roll. The clip is picked by the stick's angle from
// the line to the target (behaviour variables RollingAngleThreshold*: front within 65 deg, back over 115, else left /
// right) and the body is turned to the target plus the rest of the angle (c0000.hks: act 2019 TurnToLockonTargetImmediately),
// so it travels exactly along the stick and the back / side clips themselves bring the character round to the target. The
// overweight roll has the 45 / 135 deg quadrants and no rest angle there. The facing is free again at ER's end of JT7;
// the rest (65 deg at most) goes back at 360 deg/s when the roll went over 90 deg off the target (SetRollingTurnCondition),
// else at 240 (TAE 224 of the heavy rolls 27120-27127, 0.67-1.20 s; the light and medium ones have no such event and the
// player's default rate is not known here). 0 = the front clip turned to the stick for every direction, as up to 0.5.9.
static bool g_omniDirOn = true;
static int g_omniClipFrom = -1, g_omniClipTo = -1;  // the game's roll clip -> the played one (layers 7 and 23)
static float g_omniHoldSec = 0.50f;      // yaw hold of the running roll
static float g_omniDirRate = 0.f;        // deg/s of the turn after a directional roll, 0 = not one
constexpr float kRollFrontDeg = 65.f, kRollBackDeg = 115.f;            // ER, light / medium / heavy
constexpr float kRollOverFrontDeg = 45.f, kRollOverBackDeg = 135.f;    // ER, overweight
constexpr float kRollJt7End = 0.70f, kRollJt7EndHeavy = 0.67f, kRollJt7EndOver = 3.23f;  // s, ER TAE of 27100-27117 / 27120-27127 / 27130-27137
constexpr float kRollTurnFar = 360.f, kRollTurnNear = 240.f;           // deg/s, see above
// With DirectionalRolls=0: after the yaw hold of a locked-on omni roll the character turns back to the lock-on target
// (W-70). The constant speed is a GUESS, not ER data (player 6d: right for short turns, unnatural after a backward roll).
// Left
// facing away, the game's own turn-in-place (FUN_14039fcc0, ~0.35 s after the roll) starts, and its end clears the
// move flag ActionCtrl+0x1DC 0x100000 for good (the boss-fight hang, test 6: 9/9; with [Original] LockOnRoll=1: 0).
static float g_omniFaceDps = 720.0f;     // [Roll] LockOnRollFaceTarget deg/s, 0 = off
static bool g_omniFaceTurn = false;      // the turn is running (ChrPhysStepDetour)
static float g_omniFaceElapsed = 0.0f;
static float g_omniFaceRate = 720.0f;    // deg/s of the running turn: g_omniFaceDps, or kJumpDirLandDps after a jump
static void* g_omniP3 = nullptr;         // the player's ChrCtrl, from OmniRollPostInput
constexpr float kOmniFaceMaxSec = 0.6f;  // give up after this long (target lost behind a wall, etc.)

static bool IsForwardRollAnim(int a) {
    return a == 700 || a == 710 || a == 720 || a == 730 || a == 735;
}

static bool IsLockedOnRollable(const BYTE* ctx, void* p3) {
    if (!ctx || !p3 || ctx[0x350] != 0) return false;  // +0x350 = precision/bow aim mode
    __try {
        auto b = static_cast<const BYTE*>(p3);
        if (b[0x21D] != 0) return false;               // 1 = unlocked free movement, 0 = lock-on strafe
        auto chr = *reinterpret_cast<BYTE* const*>(b + 0x10);
        if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000) return false;
        return chr[0x1A0] != 0;                        // ChrIns+0x1A0 = active lock-on target
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
}

// --- Stick -> world direction without the game's move vector ([Jump] AirTurnSpeed) ----------------------------------
// In the air the game may not fill the input ctx move vector (+0x10/+0x18; first air-turn test 2026-11-15: not one
// turn logged). The camera term of the mapping is kept from ground frames, where both the stick (g_axis) and the
// world vector are known: rotation (world yaw = c + atan2(ax, ay)) or mirror (world yaw = c - atan2(ax, ay)); the roll
// log fits the mirror better (median 43 vs 91 deg over pairs up to 3 s apart), so each frame with the stick turning
// and the camera still decides which candidate stays constant.
static float g_stickCamRot = 0.f, g_stickCamMir = 0.f, g_stickPrevAng = 0.f;
static float g_stickErrRot = 0.f, g_stickErrMir = 0.f;
static bool g_stickCamOk = false;
static DWORD g_stickCamAt = 0;
static float WrapPi(float a) {
    while (a > 3.14159265f) a -= 6.2831853f;
    while (a < -3.14159265f) a += 6.2831853f;
    return a;
}
static void StickCameraSample(float wx, float wz) {
    BYTE* ph = ChrPosData();
    float am2 = g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1];
    if (!ph || wx * wx + wz * wz < 0.25f || am2 < 0.25f) return;
    __try { if (!ph[0x32]) return; } __except (EXCEPTION_EXECUTE_HANDLER) { return; }  // ground frames only
    float s = atan2f(g_axis[0], g_axis[1]), w = atan2f(-wx, -wz);
    float rot = WrapPi(w - s), mir = WrapPi(w + s);
    DWORD now = GetTickCount();
    if (g_stickCamOk && now - g_stickCamAt < 100 && fabsf(WrapPi(s - g_stickPrevAng)) > 0.05f) {
        g_stickErrRot = g_stickErrRot * 0.98f + fabsf(WrapPi(rot - g_stickCamRot));
        g_stickErrMir = g_stickErrMir * 0.98f + fabsf(WrapPi(mir - g_stickCamMir));
    }
    g_stickCamRot = rot;
    g_stickCamMir = mir;
    g_stickPrevAng = s;
    g_stickCamAt = now;
    g_stickCamOk = true;
}
static bool StickWorldYaw(float* yaw, const char** how) {
    if (!g_stickCamOk) return false;
    float s = atan2f(g_axis[0], g_axis[1]);
    bool mirror = g_stickErrMir <= g_stickErrRot;
    *yaw = mirror ? WrapPi(g_stickCamMir - s) : WrapPi(g_stickCamRot + s);
    *how = mirror ? "stick + camera (mirror)" : "stick + camera (rotation)";
    return true;
}

static void OmniApplyYawNow(float yaw) {
    if (BYTE* pos = ChrPosData()) {
        __try {
            *reinterpret_cast<float*>(pos + 0x04) = yaw;
            *reinterpret_cast<float*>(pos + 0x144) = 0.0f;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
}

// --- Sprint while locked on (ER-inspired) -------------------------------------------------------
// Vanilla (FUN_140398920, branch LAB_140398fa8): with a lock-on target the game raises a side/back roll
// (+0x94..0x96) the moment the roll/sprint key goes down, so holding the key can never become a sprint in
// those directions; only "forward" waits for the key release. Here the roll raised while the key is held is
// dropped and remembered; on release it is raised by the DLL as +0x93 (OmniRollPostInput then gives it the
// stick direction) if the key was held shorter than the game's sprint threshold. A longer hold lets the
// game's own sprint (+0x1E4, driven by the hold timer +0x260) take over.
static bool g_lockSprintOn = true;       // er_engine.ini [Roll] LockOnSprint=1
static bool g_lockRollDeferred = false;

static DWORD SprintHoldThresholdMs() {
    float s = 0.0f;
    __try {
        s = *reinterpret_cast<const float*>(reinterpret_cast<const BYTE*>(GetModuleHandleA(nullptr)) + 0x1A2C0A0);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    return (s > 0.05f && s < 2.0f) ? static_cast<DWORD>(s * 1000.0f) : 500;
}

static void LockOnSprintPostInput(BYTE* ctx, float dt, void* p3) {
    if (!g_lockSprintOn || g_rollKey <= 0) { g_lockRollDeferred = false; return; }
    DWORD now = GetTickCount();
    if (g_keyDown[g_rollKey] && IsLockedOnRollable(ctx, p3)) {
        for (int f = 0x94; f <= 0x96; ++f) {
            if (!ctx[f] || g_prevFlags[f - 0x84]) continue;
            ctx[f] = 0;
            *reinterpret_cast<float*>(ctx + 0xF0 + 4 * (f - 0x84)) = 0.0f;
            if (!g_lockRollDeferred)
                Log("[%7lu ms] lock-on sprint: roll +0x%02X deferred to key release (key held %lu ms)", now - g_t0, f,
                    now - g_keyDownAt[g_rollKey]);
            g_lockRollDeferred = true;
        }
    }
    // Forward-ish press: the game raises nothing at key down and waits for the release, where it rolls only
    // if the stick still reads "forward". A stick that crosses the diagonal during the tap falls between
    // the two vanilla paths and the roll is lost (log 2026-11-13: axes 0.65 -0.59 at key down, 0.67 -0.74
    // at release, twice in a row, full stamina). Any press with a direction held is therefore tracked here
    // and rolled on release if the game does not do it itself.
    if (!g_lockRollDeferred && g_keyEdgeDown[g_rollKey] && IsLockedOnRollable(ctx, p3) &&
        sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]) >= 0.3f) {
        g_lockRollDeferred = true;
        Log("[%7lu ms] lock-on sprint: key down with a direction, no roll raised - roll on release", now - g_t0);
    }
    if (!g_lockRollDeferred) return;
    DWORD held = now - g_keyDownAt[g_rollKey];
    DWORD limit = SprintHoldThresholdMs();
    if (g_keyDown[g_rollKey]) {
        if (held >= limit) {
            g_lockRollDeferred = false;
            Log("[%7lu ms] lock-on sprint: key held %lu ms (limit %lu) - roll dropped, sprint", now - g_t0, held, limit);
        }
        return;
    }
    g_lockRollDeferred = false;
    int stamina = 0;
    __try {
        auto chr = *reinterpret_cast<BYTE* const*>(static_cast<const BYTE*>(p3) + 0x10);
        if (reinterpret_cast<ULONG_PTR>(chr) >= 0x10000) stamina = *reinterpret_cast<const int*>(chr + 0x3F8);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    bool roll = held < limit && stamina > 9;
    if (roll && !ctx[kRollFlag]) {
        ctx[kRollFlag] = 1;
        *reinterpret_cast<float*>(ctx + 0xF0 + 4 * (kRollFlag - 0x84)) = dt;
        ctx[kAnyRequest] |= 1;
    }
    ctx[0x329] = 0;  // the game must not raise its own roll-on-release on top of ours
    Log("[%7lu ms] lock-on sprint: key released after %lu ms (limit %lu, stamina %d) - %s", now - g_t0, held, limit,
        stamina, roll ? "roll" : "no roll");
}

// --- Sprint in any direction while locked on (ER-inspired; turn/floor values tuned by tests 16-17.11, not measured in ER) ---
// Ghidra (notes: docs/nieoficjalne/PLAN_SPRINT_NAMIERZENIE.md): the locomotion controller (ChrCtrl+0x1A8, update
// FUN_1403a5030) plays the sprint clip only when the move direction against the facing is "forward" (+0x13C == 0), the
// run speed is reached, the sprint flag (copied from input ctx+0x1E4 by FUN_140378d00) is on and its ramp timer (+0x1B8)
// is past the threshold. With a lock-on target the character faces the target, so a side / back run never sprints. The
// input handler raises +0x1E4 after the 0.4 s hold in every direction. The first tries (16.11) switched the game into
// free movement (ChrCtrl+0x21D) and got DSR turn clips 100640 / 100610 (a fixed turn to the right, slow) and two hangs.
// v3 keeps the game in lock-on mode and only turns the character, through the physics-step yaw hold:
//   turn in  - while the facing is more than LockOnSprintAlign off the move direction the DLL keeps the sprint flag off
//              (the character runs sideways, then diagonally) and turns it by the shortest angle at LockOnSprintTurnIn;
//   sprint   - facing within the limit: the flag goes through and the game sprints forward; the DLL keeps the facing on
//              the stick at the same rate (the lock-on turn controller would turn it back to the target);
//   turn out - sprint over (key up, stick released): the DLL turns the character back to the target at
//              LockOnSprintTurnOut and hands it to the game within 5 deg.
// A main animation (roll, attack, hit, jump), an item, losing the target or leaving the ground ends it at once.
static bool g_lockSprintFreeOn = true;   // er_engine.ini [Roll] LockOnSprintFree
static float g_lockSprintTurnIn = 540.f;   // [Roll] LockOnSprintTurnIn (deg/s)
static float g_lockSprintTurnOut = 720.f;  // [Roll] LockOnSprintTurnOut (deg/s)
static float g_lockSprintAlign = 30.f;     // [Roll] LockOnSprintAlign (deg): sprint allowed within this angle
// v3.1 (player test 16.11: "works better, no pointless turning, but still a bit wooden, you feel the jumps"; log: the
// turn ran at a constant 540 deg/s from the first frame and stopped dead, the run clip switched back -> side -> front
// on the way, and the sprint started from 2.3-2.7 m/s after a separate turn phase): the turn speeds up and slows down
// (acceleration LockOnSprintTurnAccel, slowing within ~1/10 s of the goal; 0 = constant speed as in v3) and starts
// while the key is still held (LockOnSprintTurnStart ms of the hold; 400 = v3), so the character is about facing the
// stick when the game raises the sprint.
static float g_lockSprintTurnAccel = 4000.f;  // [Roll] LockOnSprintTurnAccel (deg/s^2, 0 = constant speed)
static DWORD g_lockSprintTurnStartMs = 200;   // [Roll] LockOnSprintTurnStart (ms of the key hold)
// v3.2 (player test 16.11 evening: braking and turning very good, the start still a bit wooden and slowing; "in ER the
// character first runs sideways for about the run-up, then goes into the sprint and only then turns"; log: every
// switch of the run clip back -> side -> front during the turn drops the speed from ~4 to 2.3-3 m/s, and the sprint
// then needs ~0.3 s to reach 6 m/s):
// - with the stick to the side or at a diagonal (angle to the facing <= LockOnSprintBackAngle) the turn waits for the
//   game's sprint (0.4 s of the hold) and the character keeps strafing until then; further back it starts early
//   (LockOnSprintTurnStart). 0 = always early (v3.1), 180 = always with the sprint (v3).
// - speed floor (LockOnSprintSpeedHold): from the start of the turn until kLsFloorSprintMs into the sprint the DLL lifts
//   the horizontal velocity the game computed (FUN_1402bbe40, hook ChrVelDetour) to at least the speed at the turn
//   start (at most kLsFloorRunCap), rising to kLsFloorSprint after the sprint starts. It only lifts, never slows, and
//   points along the stick.
static float g_lockSprintBackAngle = 120.f;   // [Roll] LockOnSprintBackAngle (deg)
static bool g_lockSprintSpeedHold = true;     // [Roll] LockOnSprintSpeedHold
constexpr float kLsFloorRunCap = 4.2f, kLsFloorSprint = 5.5f, kLsFloorRamp = 6.f;  // m/s, m/s, m/s^2
constexpr DWORD kLsFloorSprintMs = 450;
static float g_lsFloor = 0.f;                 // m/s, 0 = off (read by ChrVelDetour in the physics step)
static float g_lsFloorDir[2] = {0.f, 0.f};    // unit stick direction in the world (x, z)
static DWORD g_lsFloorSprintAt = 0;           // tick the sprint state began while the floor was on
static int g_lsFloorHits = 0;                 // diag: physics steps lifted since the last probe line
static float g_lsFloorGameMin = -1.f;         // diag: lowest speed the game wanted in those steps
// v3.3 (player test 16.11 night: "locking on during a sprint that is not toward the target slows the character down;
// the sprint must go on as if nothing happened"). Log: on a lock change the game zeroes the sprint ramp (the setter
// FUN_14037ac00 clears (p3+0x1A8)+0x1B8; the controller sprints only above 0.3, DAT_1412e9aac) and, with the turn to
// the target over 90 deg (DAT_141615c70; 150 = the large clip), plays the turn clip x0610 on layers 8/24 through
// PlayAnim (120610 with a sword, 0.67 s, the locomotion controller off meanwhile: 4.4 -> 0.07 m/s). The same clip
// plays on lock-off.
// v3.3 test (player 16.11 night: the character hung until the sprint key was released): skipping the clip in PlayAnim
// does not work - the caller asked for it again in every frame (120610, then 120640 and -1, for the whole 800 ms
// guard) until it played. Keeping the ramp worked (forward lock-on without a dip). The clip code is gone.
// v3.4 (LockOnSprintLockGuard): the turn clip comes with the switch of the movement mode (p3+0x21D 1 -> 0 on lock-on)
// when the turn to the target is over 90 deg (in v1 the clips came only with switches, in v3 never without one). So
// while the player sprints, the DLL keeps the free mode at the setter FUN_14037ac00 (LockModeSetDetour, as the v1 hook)
// and lets the switch through once the facing is within kLsSwitchAngle of the target: a forward lock-on in the next
// frame, otherwise in the turn back to the target after the sprint. Every switch the setter makes during a sprint
// keeps the ramp it clears.
static bool g_lockSprintLockGuard = true;     // [Roll] LockOnSprintLockGuard
// v3.4 test (16.11 night): sprint on lock-on OK; the switch let through at 71 deg still got the turn clip (a roll
// pressed then waited 469 ms in the queue), and a forward lock-on flip-flopped (let through, held again next frame,
// ~0.3 s). v3.5: let through only near the target, one deferral per lock-on, turn back after an action.
constexpr float kLsSwitchAngle = 0.34906585f; // 20 deg
static bool g_lsDeferLock = false;            // the setter turns the game's 0 into 1 (free mode kept)
static bool g_lsDeferDone = false;            // let through for this lock-on: no new deferral until mode 0 / lock lost
// v3.6 (reverted 16.11 night; its snapshot was removed 2026-12-02): the turn clips on a mode switch with
// the stick held come from the player ESD (c0000.esd state 0 -> 37 plays 610, -> 38 plays 640 on slot 2 = layers 8/24,
// conditions f211 / f253). v3.6 cleared ChrCtrl+0x1B0 to stop them: that byte is NOT a turn-clip switch but the
// movement-enabled flag (the ESD turn states clear it on entry and set it on exit, Cmd(1,101)); with it at 0 the
// locomotion controller stops (move dir -1, speed 0) - player test: a slide (the speed floor) and then a hang on every
// sprint. Never write ChrCtrl+0x1B0. Ideas for the clips: docs\nieoficjalne\PLAN_SPRINT_NAMIERZENIE.md.
static BYTE* g_playerChrCtrl = nullptr;       // the player's ChrCtrl, refreshed every input frame
static BYTE* g_lsP3 = nullptr;                // the player's ChrCtrl (for the setter hook)
static int g_lsDeferCalls = 0;                // diag: setter calls held at 1 in this deferral
static bool g_lsPrevSprinting = false;        // the player was sprinting in the last tick (key, stick, game flag)
enum { kLsIdle = 0, kLsTurnIn, kLsSprint, kLsTurnOut };
static int g_lsState = kLsIdle;
static bool g_lsHold = false;      // physics-step yaw hold on (ChrPhysStepDetour)
static float g_lsOmega = 0.f;      // turn speed (rad/s, signed) carried between frames
static float g_lsYaw = 0.f;        // yaw held this frame
static DWORD g_lsSince = 0;        // tick the current state began
static DWORD g_lsIdleAt = 0;       // tick of the last return to idle (diag: locomotion clips after it)
// v3.7 (LockOnTurnClipOff, test 2026-11-17): the turn clip on a lock-on / lock-off while moving (ESD states 37/38 play
// 610/640 on layers 8/24, ~0.7 s with the movement controller off) is asked for by the turn routine (dispatcher
// FUN_14039f5c0 -> lock-on FUN_14039fcc0 / free movement FUN_1403a0440). With a turn over 90 deg it requests the clip
// whose ID sits in its object T (T+0x10 = ChrCtrl): T+0x18 / +0x20 left small / large, +0x1C / +0x24 right small /
// large, +0x28 free movement. An ID < 0 means no clip: the routine then turns the character through its turn speed.
// In the window the DLL hooks the dispatcher (TurnDispatchDetour) and sets those IDs to -1 for that one call, then
// puts the game's values back. Nothing is skipped (v3.3 hung) and ChrCtrl+0x1B0 is never written (v3.6 hung).
// Window: the stick held and either within LockOnTurnClipWindow ms of a movement mode switch (ChrCtrl+0x21D, lock-on /
// lock-off) made with the stick held, or while the DLL holds the lock switch back (v3.5) or runs its sprint turn.
static bool g_lockTurnClipOff = true;         // [Roll] LockOnTurnClipOff
static DWORD g_lockTurnClipWindowMs = 800;    // [Roll] LockOnTurnClipWindow
static bool g_lockTargetGuard = true;         // [Roll] LockOnTargetGuard (v3.8d, see TgtScoreDetour)
static float g_lockRange = 20.f;              // [Roll] LockOnRange (m, v3.8c; 0 = the game's 15 m)
static unsigned long long g_camIgnoreLayers = 0;  // [Camera] IgnoreLayers (bit per collision layer, see CamCastDetour)
static bool g_camProbe = false;               // [Camera] CollisionProbe (dev builds: log the layer the camera hits)
static bool g_camPushOut = false;             // [Camera] PushOut (0 = no push-out spheres, see PatchCamPushOut)
static int g_fallDamagePct = 75;              // [Fall] DamagePercent (player fall damage, % of the game's, see SetFallDamage)
static int g_fallDeathHeight = 26;            // [Fall] DeathHeight (m, the game's 20; player and enemies)
static void TargetGuardTick();                // below, with the lock target guard hooks
static BYTE g_tcLastMode = 0xFF;              // movement mode seen in the last call for the player
static DWORD g_tcSwitchAt = 0;                // tick of the last mode switch made with the stick held (0 = none)
static int g_tcCalls = 0;                     // diag: calls with the clips off since the last log line
// v3.7b (player test 17.11: sideways OK, still a turn-around on lock-off in a backward sprint). The x0602-x0605 / x0620
// IDs in T are not the turn-around: T holds 602-605 (lock-on) and 620 (free). The turn-around clips 610 / 640 are ESD
// f211 / f253 = ActionCtrl+0x1DC bits 0 / 1 (env query FUN_14038b540, vtable of EzStateActionEnv), set in the ChrCtrl
// movement update FUN_140381fe0 when FUN_14039f980(T, 105 deg, &turn) finds that the wanted facing (ring T+0x90 over
// the last T+0x184 frames, written by the dispatcher) changed by more than 105 deg (610 at any speed, 640 with the
// sprint ramp up). On a lock mode switch the wanted facing jumps between the target and the stick although the
// character may already face where it goes (log 17.11, lock-off in a DLL sprint: away from the target 134-179 deg ->
// a clip every time, sideways 98-104 deg -> none; lock-on let through after the turn back, 9-11 deg off the target ->
// 610). In the lock window the DLL keeps the game's "large turn" only when the character really has more than the
// game's limit left to turn: to the stick in the free mode, to the target in the lock-on mode (BigTurnDetour).
// v3.7c (player test v3.7b 17.11: the turn-around still on lock-off in a backward / diagonal sprint, "very jerky").
// Log: in the lock-off frame the game's move vector is zero (TURN CLIP: sprinting 0, move dir -1), so v3.7b saw no
// stick and kept the game's "large turn" (one success in the session, when the stick was seen). v3.7c: the large turn
// is turned off while the DLL drives the facing (its sprint states, the lock switch held back), and in the window
// after a mode switch that came during them (the character faces the stick by design); otherwise in the window the
// v3.7b check, with the last stick direction seen in the last kTcStickKeepMs.
static float g_lsMoveYaw = 0.f;               // world yaw of the stick (LockSprintTick), last seen at g_lsMoveAt
static bool g_lsMoving = false;               // the stick moved the character in this frame
static DWORD g_lsMoveAt = 0;                  // tick g_lsMoveYaw was last set
static DWORD g_lsDllActiveAt = 0;             // tick the DLL's sprint states (g_lsState != idle) last ran
static bool g_tcFromDll = false;              // the last mode switch came during the DLL's sprint states
constexpr DWORD kTcStickKeepMs = 150, kTcDllRecentMs = 200;
static int g_tcUturnsOff = 0;                 // diag: large-turn answers turned off since the last log line
static float g_landBlendSec = 0.f;       // [Jump] LandBlend (ms): swing -> landing pose blend, 0 = the clip's own (ER, W-125)
static bool g_fallSpeedFromGround = true;   // [Jump] FallSpeedFromGround: fall momentum <= speed before the jump
static float g_landEndBlendSec = 0.20f;  // [Jump] LandEndBlend (ms): blend when the landing ends (-1 = the game's)
// [Jump] LandToRun (test 2026-11-15): after a run / sprint jump the DLL plays the ER landing into a run / sprint
// (904 / 905, tools/add_land_anims.py) instead of letting the game restart the locomotion from a standstill.
static bool g_landRunOn = true;
static float g_landRunStartSec = 0.f, g_landDashStartSec = 0.f;      // clip time to start from (run / sprint speed)
static int g_landStandAnim = 909;  // [Jump] LandStandAnim: standing landing clip (W-111; 0 = none)
static DWORD g_landRunHoldMs = 450, g_landDashHoldMs = 500;          // hand-over to the game's locomotion
static float g_landRunBlendInSec = 0.35f, g_landRunBlendOutSec = -1.f;
static bool g_landKeepMoving = true;  // [Jump] LandKeepMoving (LandRunPlay)
static DWORD g_landRunRootHoldMs = 0;    // [Jump] LandRunRootHold: velocity set by the DLL while the landing blends in
static bool g_landDropBridge = false;    // [Jump] LandDropBridge: speed bridge after the hand-over (see g_lrBridge)
static float g_landSmoothStep = 0.f;     // [Jump] LandSmoothRate (cm/s per physics step, 0 = off): see g_lrBridge
static bool g_landKeepOnGameEnd = true;  // [Jump] LandKeepOnGameEnd: see LandRunOnPlayAnim
// [Jump] JumpClipToEnd (test 2026-11-15, needs JT27 ending before the clip's braking frames: 900 0.64 s, 901 0.76 s,
// 902 0.72 s since 2026-11-30 (was 0.64, cut the clip's fast descent); tools/set_jump_gravity.py --jt27-end): the ER
// jump clip plays to its end instead of being cut at 0.65 s; its last pose is the first pose of the ER flight loop.
static bool g_jumpClipToEnd = true;
// [Jump] AirTurnSpeed (deg/s, 0 = off; player report 2026-11-15: on a long jump down the stick stops working ~0.8 s in):
// the fall momentum follows the facing, and DSR turns the character only while the jump clip plays (its fall loops
// 1500 / 1550 have no turning). ER turns in the air all the time: SetTurnSpeed (TAE 224) 60 deg/s over the whole
// Jump_Loop 202040 and FallLoop 004000. With the switch on, after the jump clip the DLL turns the character toward the
// stick (world direction from the input ctx, as OmniRoll) at this rate.
static float g_airTurnSpeed = 60.f;

static BYTE* LockTargetChr(void* p3) {
    if (!p3) return nullptr;
    __try {
        auto chr = *reinterpret_cast<BYTE* const*>(static_cast<const BYTE*>(p3) + 0x10);
        if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000) return nullptr;
        return chr[0x1A0] != 0 ? chr : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return nullptr;
    }
}

// Yaw from the player to the lock-on point (PlayerIns+0x1B0 / +0x1B8, the point FUN_1403985e0 steers the lock-on stick
// frame by). Same convention as the facing: forward = (-sin yaw, -cos yaw).
static bool LockTargetYaw(void* p3, float* yaw) {
    BYTE* chr = LockTargetChr(p3);
    BYTE* pos = ChrPosData();
    if (!chr || !pos) return false;
    __try {
        float dx = *reinterpret_cast<float*>(chr + 0x1B0) - *reinterpret_cast<float*>(pos + 0x10);
        float dz = *reinterpret_cast<float*>(chr + 0x1B8) - *reinterpret_cast<float*>(pos + 0x18);
        if (dx * dx + dz * dz < 0.04f) return false;
        *yaw = atan2f(-dx, -dz);
        return true;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
}

// --- Jump direction while locked on ([Jump] LockOnDirections, 2026-12-13, W-93) ------------------------------------
// The mod had only the front clip of the run jump (902), and a locked-on character faces the target, so a jump with the
// stick left / right / back went toward the target (no version ever handled it). As Elden Ring (c0000.hks ExecJump,
// run jump with a lock-on): the clip is picked by the stick's angle from the facing (front within 45 deg, back over
// 100 deg, else left / right) and the character is turned by the rest of the angle (act 2019), so the jump goes exactly
// along the stick while the character keeps facing the target. In the air ER's TAE locks the turning in the back / left
// / right clips (JT7) and lets the front one turn to the target slowly (event 224, see JumpDirTurnRate); DSR has no such
// event and turns at its own rate, so ChrPhysStepDetour holds the facing while the clip plays. After the landing the
// character turns back to the target at 240 deg/s (ER's rate, event 224 of 202116-202118).
// Diagonals (player test 2026-12-13): the landing clips only know four directions, so the facing keeps the rest of the
// stick's angle until the landing clip is over (g_lrSteer); turning to the target at the touchdown bent the run to the
// nearest of the four directions for 0.45 s (log: run and flight on the stick within 1 deg, the landing up to 100 deg off).
// Sprint jumps (900) have one clip, straight ahead along the sprint, as ER's W_Jump_D. There ER cancels the lock-on facing
// on every frame until a jump attack (Jump_D_onUpdate, act 2018 LockonFixedAngleCancel) and the character turns slowly
// after the stick (event 224 of 202030). Without the hold the DLL's lock-on sprint let the facing go at the jump and the
// game turned the character to the target in 0.25 s, so the jump went there (log 2026-12-13: run -157, flight -48, target -48).
static bool g_jumpDirOn = true;          // [Jump] LockOnDirections
static bool g_jumpDirHold = false;       // the facing is held (a locked-on run jump's clip plays)
static bool g_jumpDirHeld = false;       // it was in this jump (JumpDirLanded)
constexpr int kJumpDirSprint = 4;
static int g_jumpDir = 0;                // its direction (0 front, 1 back, 2 left, 3 right; kJumpDirSprint = sprint jump)
static float g_jumpDirYaw = 0.f;         // the held facing
static float g_jumpDirClk = 0.f;         // s since the jump start (physics steps)
static float g_jumpTravelOff = 0.f;      // travel direction of the current jump minus the facing (rad)
constexpr float kJumpDirLandDps = 240.f; // ER TAE 224 of the directional landings
constexpr DWORD kJumpDirStickMs = 400;   // how old the last stick direction may be (as the omni roll)

static float JumpDirAngle(int dir) { return dir == 1 ? 3.14159265f : dir == 2 ? -1.57079633f : dir == 3 ? 1.57079633f : 0.f; }

// ER's quadrants for the stick's angle from the facing (rad, + = right); the run jump goes back over 100 deg, the
// standing jump's drift over 135 (Jump_N_onUpdate).
static int JumpDirection(float rel, float backDeg) {
    float a = WrapPi(rel) * 57.29578f;
    if (a > -45.f && a < 45.f) return 0;
    if (a >= 0.f && a <= backDeg) return 3;
    if (a <= 0.f && a >= -backDeg) return 2;
    return 1;
}

// ER's turn rates in the air (TAE 224, deg/s): front run jump toward the target (202020), sprint jump toward the stick
// (202030); back / left / right do not turn (JT7).
static float JumpDirTurnRate(int dir, float s) {
    if (dir == kJumpDirSprint) return s < 0.07f ? 0.f : s < 0.23f ? 120.f : 60.f;
    return dir != 0 || s < 0.27f ? 0.f : s < 0.50f ? 75.f : s < 0.67f ? 100.f : 60.f;
}

// World yaw of the stick while locked on, also in the air, where the input ctx vector is frozen: the line to the target
// plus the stick's angle plus the game's own offset from that line, which is kept from the ground frames (its frame is
// the camera's, 2-21 deg off the line in the tests). g_axis: [0] forward / back, [1] right / left (log: jumps at 125593,
// 1004750 and 125375 ms, move direction against the facing).
static float g_stickFrameOff = 0.f;
static bool LockedStickYawRaw(float* yaw) {
    float t = 0.f;
    if (g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1] < 0.04f || !LockTargetYaw(g_omniP3, &t)) return false;
    *yaw = WrapPi(t + atan2f(g_axis[1], g_axis[0]));
    return true;
}
static bool LockedStickYaw(float* yaw) {
    if (!LockedStickYawRaw(yaw)) return false;
    *yaw = WrapPi(*yaw + g_stickFrameOff);
    return true;
}
static bool PlayerBodyAnimOn();  // below: the game plays an action on layer 7 (jump, roll, attack)
static void StickFrameSample(float wx, float wz) {  // every input frame (OmniRollPostInput)
    float raw = 0.f;
    if (!LockTargetChr(g_omniP3)) { g_stickFrameOff = 0.f; return; }
    BYTE* pos = ChrPosData();
    if (!pos || wx * wx + wz * wz < 0.25f || PlayerBodyAnimOn() || !LockedStickYawRaw(&raw)) return;
    __try { if (!pos[0x32]) return; } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    float off = WrapPi(atan2f(-wx, -wz) - raw);
    if (fabsf(off) < 0.79f) g_stickFrameOff = off;  // over 45 deg = next to the target, where the line swings round
}

// At a sprint jump's start while locked on: the facing (the sprint's direction) is held.
static void JumpDirStartSprint() {
    if (!g_jumpDirOn || !g_inputCtx || !LockTargetChr(g_omniP3)) return;
    BYTE* pos = ChrPosData();
    if (!pos) return;
    __try { g_jumpDirYaw = *reinterpret_cast<const float*>(pos + 0x04); } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    g_jumpDir = kJumpDirSprint;
    g_jumpDirClk = 0.f;
    g_jumpDirHold = true;
    if (kDiag) {
        float t = 0.f;
        bool ok = LockTargetYaw(g_omniP3, &t);
        Log("[%7lu ms] lock-on jump: sprint, facing %.0f, stick %.0f, target %.0f%s", GetTickCount() - g_t0,
            g_jumpDirYaw * 57.29578f, g_omniLastStickYaw * 57.29578f, t * 57.29578f, ok ? "" : " (none)");
    }
}

// At the run jump's start (PlayAnimDetour, layer 7): the clip to play; arms the facing hold.
static int JumpDirStart() {
    if (!g_jumpDirOn || !g_inputCtx || !IsLockedOnRollable(g_inputCtx, g_omniP3)) return kJumpAnimMoving;
    BYTE* pos = ChrPosData();
    if (!pos || !g_omniLastStickAt || GetTickCount() - g_omniLastStickAt > kJumpDirStickMs) return kJumpAnimMoving;
    float facing = 0.f;
    __try { facing = *reinterpret_cast<const float*>(pos + 0x04); } __except (EXCEPTION_EXECUTE_HANDLER) { return kJumpAnimMoving; }
    // The back clip only for a stick that is itself pushed back past ER's 100 deg. The game's stick frame is the camera's,
    // which trails the line to the target by 11-31 deg in a sideways run (W-152), so a pure left / right stick came out at
    // 100-119 deg and every such jump took the back clip with the body turned 61-80 deg away from the target.
    float push = 0.f;
    g_jumpDir = JumpDirection(g_omniLastStickYaw - facing, 100.f);
    if (g_jumpDir == 1) {
        // released just before the jump: the last direction minus the camera's lag, sampled while it was still held
        if (!LockedStickYawRaw(&push)) push = WrapPi(g_omniLastStickYaw - g_stickFrameOff);
        g_jumpDir = JumpDirection(push - facing, 100.f);
    }
    g_jumpDirYaw = WrapPi(g_omniLastStickYaw - JumpDirAngle(g_jumpDir));
    g_jumpDirClk = 0.f;
    g_jumpDirHold = true;
    OmniApplyYawNow(g_jumpDirYaw);
    if (kDiag) {
        float check = 0.f;
        bool ok = LockedStickYawRaw(&check);
        Log("[%7lu ms] lock-on jump: direction %d, stick %.0f deg from the facing, turned by %.0f deg; stick frame check %.0f deg%s",
            GetTickCount() - g_t0, g_jumpDir, WrapPi(g_omniLastStickYaw - facing) * 57.29578f,
            WrapPi(g_jumpDirYaw - facing) * 57.29578f, ok ? WrapPi(check - g_omniLastStickYaw) * 57.29578f : 0.f, ok ? "" : " (none)");
    }
    return g_jumpDir ? kJumpAnimDirBase + g_jumpDir : kJumpAnimMoving;
}

// Converts 4-way lock-on roll requests (+0x94 back, +0x95 left, +0x96 right, and queued +0x224)
// into forward roll (+0x93) and arms the exact 360-degree camera-relative world yaw from ctx+0x10/0x18.
static void OmniRollPostInput(BYTE* ctx, float dt, void* p3) {
    g_inputCtx = ctx;
    g_playerAnimCtx = ctx + 0x3A0;
    g_omniP3 = p3;
    DWORD now = GetTickCount();
    float wx = *reinterpret_cast<const float*>(ctx + 0x10);
    float wz = *reinterpret_cast<const float*>(ctx + 0x18);
    float wlen2 = wx * wx + wz * wz;
    StickCameraSample(wx, wz);
    StickFrameSample(wx, wz);
    if (wlen2 > 0.01f) {
        g_omniLastStickYaw = atan2f(-wx, -wz);
        g_omniLastStickAt = now ? now : 1;
    }
    if (!g_omniRollOn) {
        g_omniArmed = false;
        g_omniActive = false;
        return;
    }
    // Without a lock-on target a pending direction must not reach a later roll (queued rolls keep it for
    // up to kOmniQueuedMaxMs).
    if (!IsLockedOnRollable(ctx, p3)) { g_omniArmed = false; return; }

    // Also convert DSR's built-in action queue slot (ctx+0x224: index relative to 0x84) for recovery-queued rolls
    int& queued = *reinterpret_cast<int*>(ctx + 0x224);
    if (queued >= (0x94 - 0x84) && queued <= (0x96 - 0x84)) {
        queued = kRollFlag - 0x84;
    }

    bool converted = false;
    for (int f = 0x94; f <= 0x96; ++f) {
        if (ctx[f]) {
            converted = true;
            ctx[f] = 0;
            *reinterpret_cast<float*>(ctx + 0xF0 + 4 * (f - 0x84)) = 0.0f;
        }
    }
    if (converted) {
        ctx[kRollFlag] = 1;
        *reinterpret_cast<float*>(ctx + 0xF0 + 4 * (kRollFlag - 0x84)) = dt;
        ctx[kAnyRequest] |= 1;
    }

    if (ctx[kRollFlag] && !g_prevFlags[kRollFlag - 0x84]) {
        float yaw = 0.0f;
        if (wlen2 > 0.01f) {
            yaw = atan2f(-wx, -wz);
        } else if (g_omniLastStickAt && now - g_omniLastStickAt < 400) {
            yaw = g_omniLastStickYaw;
        } else if (BYTE* pos = ChrPosData()) {
            __try { yaw = *reinterpret_cast<const float*>(pos + 0x04); } __except (EXCEPTION_EXECUTE_HANDLER) {}
        }
        g_omniArmed = true;
        g_omniArmedYaw = yaw;
        g_omniArmedAt = now;
        if (kDiag)
            Log("[%7lu ms] omniroll: armed yaw=%.3f rad (vec %.2f %.2f, conv=%d)",
                now - g_t0, yaw, wx, wz, converted ? 1 : 0);
    }
}

// At a locked-on roll's start: ER's clip for the stick's direction and the facing it is played with. False = no
// directional clip (Dark Wood Grain Ring 735) or no line to the target.
static bool RollDirection(int anim, float stick, int* clip, float* facing) {
    float target = 0.f;
    if (!g_omniDirOn || anim == 735 || !LockTargetYaw(g_omniP3, &target)) return false;
    const bool over = anim == 730;
    const float rel = WrapPi(stick - target) * 57.29578f, a = fabsf(rel);
    int dir = 0;
    if (a > (over ? kRollOverBackDeg : kRollBackDeg)) dir = 1;
    else if (a > (over ? kRollOverFrontDeg : kRollFrontDeg)) dir = rel > 0.f ? 3 : 2;
    *clip = anim + dir;
    *facing = over ? target : WrapPi(stick - JumpDirAngle(dir));
    g_omniHoldSec = over ? kRollJt7EndOver : anim == 720 ? kRollJt7EndHeavy : kRollJt7End;
    g_omniDirRate = a > 90.f ? kRollTurnFar : kRollTurnNear;
    if (kDiag)
        Log("[%7lu ms] omniroll: direction %d, stick %.0f deg from the target, facing %.0f deg off it", GetTickCount() - g_t0,
            dir, rel, WrapPi(*facing - target) * 57.29578f);
    return true;
}

static void OmniFaceStart() {
    g_omniActive = false;
    const float rate = g_omniDirRate > 0.f ? g_omniDirRate : g_omniFaceDps;
    if (rate <= 0.f || !LockTargetChr(g_omniP3)) return;
    g_omniFaceTurn = true;
    g_omniFaceRate = rate;
    g_omniFaceElapsed = 0.0f;
    if (kDiag) Log("[%7lu ms] omniroll: yaw hold over, turning to the lock-on target", GetTickCount() - g_t0);
}

// Returns the clip to play (see RollDirection).
static int OmniRollOnPlayAnim(void* ctx, int anim, int layer, int a6) {
    bool isPlayer = (g_playerAnimCtx && ctx == g_playerAnimCtx) || (!g_playerAnimCtx && ctx == g_rollCtx);
    if (layer == 23 && isPlayer && anim >= 0 && anim == g_omniClipFrom) return g_omniClipTo;
    if (layer != 7) return anim;
    if (IsForwardRollAnim(anim) && (!g_playerAnimCtx || ctx == g_playerAnimCtx)) {
        g_rollCtx = ctx;
        g_rollA6 = a6;
        isPlayer = true;
    }
    if (!isPlayer) return anim;
    if (anim >= 0) { g_omniFaceTurn = false; g_omniClipFrom = -1; }  // a new roll or another action ends the turn to the target; -1 (roll end) not
    if (IsForwardRollAnim(anim)) {
        DWORD now = GetTickCount();
        DWORD age = now - g_omniArmedAt;
        if (g_omniRollOn && g_omniArmed && age <= kOmniQueuedMaxMs) {
            // A roll pressed during a hit reaction or another animation is queued by the game and starts
            // when that animation lets it. With the old 400 ms limit such a roll got no direction at all
            // and went straight ahead (logs 2026-11-13: rolls starting 450-810 ms after the request).
            // A queued roll takes the direction held when it starts, else the one held at the press.
            bool queued = age > 400;
            float yaw = g_omniArmedYaw;
            if (queued && g_omniLastStickAt && now - g_omniLastStickAt < 150) yaw = g_omniLastStickYaw;
            g_omniArmed = false;
            g_omniActive = true;
            g_omniActiveYaw = yaw;
            g_omniHoldElapsed = 0.0f;
            g_omniHoldSec = kOmniHoldSec;
            g_omniDirRate = 0.f;
            AttackFaceOnRollStart();  // reads the pre-roll yaw, so before the roll yaw is applied
            int clip = anim;
            if (RollDirection(anim, yaw, &clip, &g_omniActiveYaw)) { g_omniClipFrom = anim; g_omniClipTo = clip; }
            OmniApplyYawNow(g_omniActiveYaw);
            if (kDiag)
                Log("[%7lu ms] omniroll: commit anim=%d yaw=%.3f rad%s", now - g_t0, anim, g_omniActiveYaw,
                    queued ? " (queued roll)" : "");
            if (kDiag && queued) Log("[%7lu ms] omniroll: queued roll started %lu ms after the request", now - g_t0, age);
            return clip;
        } else {
            g_omniActive = false;
        }
    } else if (anim == -1 && g_omniActive && g_omniDirRate > 0.f) {
        OmniFaceStart();  // movement ends the clip close to JT7's end: the rest of the angle still goes back
    } else {
        // Note: on chained roll (710 -> -1 -> 710), -1 clears g_omniActive while preserving g_omniArmed for the next call
        g_omniActive = false;
    }
    return anim;
}

static bool g_freeStaminaOn = true;  // [Stamina] FreeOutOfCombat (see FreeStaminaTick)
static bool g_lockTurnLoopFix = true;  // [Fixes] LockTurnLoop (see LockTurnLoopOff)
static bool g_itemHitCancelOn = true;  // [Items] HitCancelsItem (see ItemUpperOnPlayAnim)
static bool g_pickupMoveOn = true;     // [Items] PickupWhileMoving (see PickupOnPlayAnim)
static int g_drinkStageBlendMs = 0;    // [Items] DrinkStageBlend (see DrinkStageAfterPlayAnim), -1 = the game's
// [Original] (since 0.5.8, launcher "przywróć oryginał" switches): 1 = the whole feature as in the game. The DLL part
// is switched off here; the game files of Estus and the jump come from files\player\<variant> chosen by Setup.ps1.
static bool g_origEstus = false;        // [Original] Estus: drinking standing, full body (no upper-body logic)
static bool g_origJump = false;         // [Original] Jump: no jump from standstill / walk, no ER flight, landing, jump attacks
// [Debug] JumpOffMask (dev builds only, leg-pop bisect W-62): with Jump=0, switches off parts of what [Original] Jump=1
// switches off. 1 = the per-frame jump / landing ticks, 2 = the jump / landing branches of the PlayAnim hook,
// 4 = the physics hooks (ChrVel and the air mode are not installed at all).
static int g_jumpOffMask = 0;
static bool JumpCodeOn(int part) { return !g_origJump && !(g_jumpOffMask & part); }
static bool g_origAtkSpeed = false;     // [Original] AttackSpeed: no attack animation speed-up (AttackSpeedOnPlayAnim)
static bool g_jumpWallClip = false;     // [Jump] WallClip: map collision off in the take-off crouch (walls / doors / fog can be passed)
static bool g_jumpAirModeOn = true;     // [Jump] AirMode: Havok air movement during the ER jump (see PhysPrepDetour)
// [Jump] FallGravity: the gravity (m/s^2) of a free fall in the air: the jump's tail past its profile (see
// JumpProfileVy) and the jump attacks (AirGravity); with FallCurve=0 also the parabola from the jump's apex.
// 0 = off (FallCurve=0: clip + engine; attacks kAirAtkGravity). Test 30.11 01:12 with 12: the sprint jump landed
// too late. User decision (30.11): one consistent gravity rather than one per jump; 16 = the jump attacks' tested
// value (kAirAtkGravity).
static float g_jumpFallG = 16.f;
// [Jump] FallCurve (2026-12-06, plan PLAN_KRZYWA_OPADANIA): 1 = the jump's height follows the ER clip from the
// take-off to the end of its fall (a short hang at the apex, then 6-7 m/s down, as in Elden Ring: W-59), 0 = the
// clip only up to the apex, then the FallGravity parabola (the behaviour of 0.5.8 before this).
static bool g_jumpFallCurve = true;
static int g_jumpReleaseMs = 0;         // [Jump] ReleaseBrake: ms down to ReleaseKeep; W-22: ER does not brake, off by default
static float g_jumpReleaseKeep = 0.4f;  // [Jump] ReleaseKeep: share of a run / sprint jump's speed kept with the stick released
// [Jump] TakeoffDip (2026-12-05, W-29): the ER clips 900-902 first drop the root ~0.3 m (crouch) and lift off when it
// is back at 0 (~0.233 s; ER 0.21 s, peak 1.13 m). In DSR the ground blocks the drop, so the clip's rise started from
// the ground at ~0.12 s and peaked at ~1.38 m. On: the vertical speed stays 0 while the summed clip root y is below
// 0, at the crossing only the surplus goes through (see JumpClipFallBrake).
static bool g_jumpTakeoffDip = true;
static bool g_jumpGroundFollow = true;  // [Jump] GroundFollow (JumpGroundFollow)
static char g_iniFile[MAX_PATH] = {};   // dev build: [Jump] GroundFollow is read again at every jump (A/B in one session)

// [Bosses] two-phase bosses (see BossPhasesTick): phase 1 ends at HP 0, the DLL keeps the boss alive until the
// transition animations of its package have played.
struct BossPhase {
    const char* name;      // log tag
    const char* iniKey;    // [Bosses] key: 1 on, 0 off, 2 auto (default, see ResolveBossPhase)
    const char* relFile;   // auto: this file next to the DLL = release layout with the boss (nullptr: not released)
    const char* folder;    // auto: a Mod Engine 2 mods entry with this folder (a prefix: files_c4100_v2 = _v2_test too)
    int thinkId;           // NpcThinkParam ID of the boss
    int anims[2];          // transition animations (0 = unused); the first other animation after them ends it
    bool on;
    BYTE* chr;
    int phase;             // 0 phase 1, 1 transition playing, 2 phase 2 (NoDead off)
    DWORD lowSince, scanAt, notFoundLogAt, hpLogAt;
    int lastTrans;         // last transition animation started (phase 1)
    DWORD transSince;      // phase 1 started at (fail-safe kBossTransitionMaxMs)
};
static BossPhase g_bosses[] = {
    // docs/PLAN_PROJEKTU.md §6a: transition 3016 (tools/artorias_phase2.py, tools/make_artorias_ai.py)
    {"artorias", "ArtoriasPhase2", "..\\files\\bosses\\chr\\c4100.anibnd.dcx", "files_c4100_v2", 410000, {3016, 0}},
    // docs/PLAN_PROJEKTU.md §6c: kneel 3028 -> sword into the ground 3029 (tools/gwyn_phase2.py, make_gwyn_ai.py --p2)
    // Release since 0.5.5 (in testing), since 0.5.8 files\bosses\chr\c5370.anibnd.dcx of the package = the phase-2 anibnd of files_c5370_p2.
    {"gwyn", "GwynPhase2", "..\\files\\bosses\\chr\\c5370.anibnd.dcx", "files_c5370_p2", 537000, {3028, 3029}},
};

// 1 on, 0 off, 2 auto = on only when this run loads the boss package: the release layout (bin\er_engine.dll next to
// files\bosses\<relFile>, the boss module of the package since 0.5.8, and the Mod Engine 2 config of this run loads
// files/bosses = the launcher preset "Normal"; preset "Easy" leaves the folder on disk but out of the config) or a
// dev Mod Engine 2 config with a mods entry for the dev package folder. The config is the one in env MODENGINE_CONFIG
// (set by modengine2_launcher). The plain mod must never touch a vanilla boss: without the package's AI he would
// stay at 0 HP with no transition (the 20 s fail-safe in BossPhasesTick would end it). Config lines: comments (#)
// and entries with enabled = false do not count (the first version matched the folder name anywhere, comments
// included).
static bool ConfigLoadsFolder(const char* needle, char* why, size_t whyLen) {
    char path[MAX_PATH] = {};
    DWORD n = GetEnvironmentVariableA("MODENGINE_CONFIG", path, MAX_PATH);
    if (!n || n >= MAX_PATH) { sprintf_s(why, whyLen, "auto: MODENGINE_CONFIG not set"); return false; }
    FILE* f = nullptr;
    if (fopen_s(&f, path, "rb") || !f) { sprintf_s(why, whyLen, "auto: cannot read %s", path); return false; }
    static char buf[65536];
    size_t got = fread(buf, 1, sizeof(buf) - 1, f);
    fclose(f);
    buf[got] = 0;
    bool on = false;
    for (char* line = buf; line && *line && !on;) {
        char* nl = strchr(line, '\n');
        if (nl) *nl = 0;
        const char* p = line;
        while (*p == ' ' || *p == '\t') p++;
        on = *p != '#' && strstr(p, needle) && !strstr(p, "enabled = false") && !strstr(p, "enabled=false");
        if (nl) *nl = '\n';
        line = nl ? nl + 1 : nullptr;
    }
    _snprintf_s(why, whyLen, _TRUNCATE, "auto: %s %s %s", path, on ? "loads" : "does not load", needle);
    return on;
}
static bool ResolveBossPhase(const BossPhase& b, int cfg, char* why, size_t whyLen) {
    if (cfg == 0 || cfg == 1) { sprintf_s(why, whyLen, "ini %d", cfg); return cfg == 1; }
    if (b.relFile) {
        char rel[MAX_PATH + 64];
        _snprintf_s(rel, _TRUNCATE, "%s%s", g_dir, b.relFile);
        if (GetFileAttributesA(rel) != INVALID_FILE_ATTRIBUTES) return ConfigLoadsFolder("\"files/bosses\"", why, whyLen);
    }
    return ConfigLoadsFolder(b.folder, why, whyLen);
}
static DWORD g_itemBrokenAt = 0;       // item use broken by another animation (see DrinkActive)
static bool IsItemWalkAnim(int a);     // defined below in the DrinkSlowWalk section

#include "underside_contact.h"

static void LoadConfigIni() {
    char iniPath[MAX_PATH];
    sprintf_s(iniPath, "%ser_engine.ini", g_dir);
    g_omniRollOn = GetPrivateProfileIntA("Roll", "OmniRoll", 1, iniPath) != 0;
    g_omniFaceDps = static_cast<float>(GetPrivateProfileIntA("Roll", "LockOnRollFaceTarget", 720, iniPath));
    if (g_omniFaceDps < 0.0f) g_omniFaceDps = 0.0f;
    g_omniDirOn = GetPrivateProfileIntA("Roll", "DirectionalRolls", 1, iniPath) != 0;
    g_rollBufferOn = GetPrivateProfileIntA("Roll", "RollBuffer", 1, iniPath) != 0;
    g_lockSprintOn = GetPrivateProfileIntA("Roll", "LockOnSprint", 1, iniPath) != 0;
    g_freeStaminaOn = GetPrivateProfileIntA("Stamina", "FreeOutOfCombat", 1, iniPath) != 0;
    g_itemHitCancelOn = GetPrivateProfileIntA("Items", "HitCancelsItem", 1, iniPath) != 0;
    g_pickupMoveOn = GetPrivateProfileIntA("Items", "PickupWhileMoving", 1, iniPath) != 0;
    g_drinkStageBlendMs = GetPrivateProfileIntA("Items", "DrinkStageBlend", 0, iniPath);
    Log("config: PickupWhileMoving=%d DrinkStageBlend=%d ms", g_pickupMoveOn ? 1 : 0, g_drinkStageBlendMs);
#if ER_DIAG != 0
    g_debugPanelOn = GetPrivateProfileIntA("Debug", "Panel", ER_DIAG == 1 ? 1 : 0, iniPath) != 0;
    Log("config: [Debug] Panel=%d (test panel)", g_debugPanelOn ? 1 : 0);
#endif
    g_lockTurnLoopFix = GetPrivateProfileIntA("Fixes", "LockTurnLoop", 1, iniPath) != 0;
    g_attackFaceOn = GetPrivateProfileIntA("Roll", "AttackFaceTarget", 1, iniPath) != 0;
    g_lockSprintFreeOn = GetPrivateProfileIntA("Roll", "LockOnSprintFree", 1, iniPath) != 0;
    g_lockSprintTurnIn = static_cast<float>(GetPrivateProfileIntA("Roll", "LockOnSprintTurnIn", 540, iniPath));
    g_lockSprintTurnOut = static_cast<float>(GetPrivateProfileIntA("Roll", "LockOnSprintTurnOut", 720, iniPath));
    g_lockSprintAlign = static_cast<float>(GetPrivateProfileIntA("Roll", "LockOnSprintAlign", 30, iniPath));
    g_lockSprintTurnAccel = static_cast<float>(GetPrivateProfileIntA("Roll", "LockOnSprintTurnAccel", 4000, iniPath));
    g_lockSprintTurnStartMs = GetPrivateProfileIntA("Roll", "LockOnSprintTurnStart", 200, iniPath);
    g_lockSprintBackAngle = static_cast<float>(GetPrivateProfileIntA("Roll", "LockOnSprintBackAngle", 120, iniPath));
    g_lockSprintSpeedHold = GetPrivateProfileIntA("Roll", "LockOnSprintSpeedHold", 1, iniPath) != 0;
    g_lockSprintLockGuard = GetPrivateProfileIntA("Roll", "LockOnSprintLockGuard", 1, iniPath) != 0;
    g_lockTurnClipOff = GetPrivateProfileIntA("Roll", "LockOnTurnClipOff", 1, iniPath) != 0;
    g_lockTurnClipWindowMs = GetPrivateProfileIntA("Roll", "LockOnTurnClipWindow", 800, iniPath);
    g_lockTargetGuard = GetPrivateProfileIntA("Roll", "LockOnTargetGuard", 1, iniPath) != 0;
    g_lockRange = static_cast<float>(GetPrivateProfileIntA("Roll", "LockOnRange", 20, iniPath));
    Log("config: LockOnTargetGuard=%d LockOnRange=%.0f m", g_lockTargetGuard ? 1 : 0, g_lockRange);
    {
        underside::LoadConfig(iniPath);
        // [Camera] IgnoreLayers = comma / space separated collision layers (0-62) the camera passes through
        char buf[256] = {};
        GetPrivateProfileStringA("Camera", "IgnoreLayers", "", buf, sizeof(buf), iniPath);
        for (char* p = buf; *p;) {
            if (*p >= '0' && *p <= '9') {
                int v = static_cast<int>(strtol(p, &p, 10));
                if (v >= 0 && v < 63) g_camIgnoreLayers |= 1ull << v;
            } else {
                ++p;
            }
        }
        g_camProbe = kDevDiag && GetPrivateProfileIntA("Camera", "CollisionProbe", 0, iniPath) != 0;
        g_camPushOut = GetPrivateProfileIntA("Camera", "PushOut", 0, iniPath) != 0;
        Log("config: [Camera] IgnoreLayers=%s (mask %016llX) CollisionProbe=%d PushOut=%d", buf, g_camIgnoreLayers,
            g_camProbe ? 1 : 0, g_camPushOut ? 1 : 0);
    }
    // Since 0.5.8 the mod's fall damage is the default (75% from 26 m, the player ESD of the package kills from 26 m)
    // and the release ini only has [Fall] OriginalDamage (launcher switch): 1 = the game's 100% from 20 m.
    // DamagePercent / DeathHeight stay for testing; 0.5.7 installs lose their DamagePercent=60 on update because
    // the updater drops keys the new ini does not have.
    const bool fallOriginal = GetPrivateProfileIntA("Original", "FallDamage", 0, iniPath) != 0;
    g_fallDamagePct = GetPrivateProfileIntA("Fall", "DamagePercent", 75, iniPath);
    if (g_fallDamagePct < 1 || g_fallDamagePct > 100) g_fallDamagePct = 75;
    g_fallDeathHeight = GetPrivateProfileIntA("Fall", "DeathHeight", 26, iniPath);
    if (g_fallDeathHeight < 20 || g_fallDeathHeight > 60) g_fallDeathHeight = 26;
    if (fallOriginal) { g_fallDamagePct = 100; g_fallDeathHeight = 20; }
    Log("config: [Original] FallDamage=%d -> DamagePercent=%d DeathHeight=%d m", fallOriginal ? 1 : 0, g_fallDamagePct,
        g_fallDeathHeight);
    Log("config: LockOnSprintTurnIn=%.0f TurnOut=%.0f deg/s Align=%.0f deg Accel=%.0f deg/s2 TurnStart=%lu ms "
        "BackAngle=%.0f deg SpeedHold=%d LockGuard=%d TurnClipOff=%d (window %lu ms)",
        g_lockSprintTurnIn, g_lockSprintTurnOut, g_lockSprintAlign, g_lockSprintTurnAccel, g_lockSprintTurnStartMs,
        g_lockSprintBackAngle, g_lockSprintSpeedHold ? 1 : 0, g_lockSprintLockGuard ? 1 : 0, g_lockTurnClipOff ? 1 : 0,
        g_lockTurnClipWindowMs);
    g_landBlendSec = GetPrivateProfileIntA("Jump", "LandBlend", 0, iniPath) / 1000.f;
    g_fallSpeedFromGround = GetPrivateProfileIntA("Jump", "FallSpeedFromGround", 1, iniPath) != 0;
    Log("config: FallSpeedFromGround=%d", g_fallSpeedFromGround ? 1 : 0);
    {
        int ms = GetPrivateProfileIntA("Jump", "LandEndBlend", 200, iniPath);
        g_landEndBlendSec = ms < 0 ? -1.f : ms / 1000.f;
        Log("config: LandEndBlend=%d ms", ms);
    }
    Log("config: LandBlend=%.0f ms", g_landBlendSec * 1000.f);
    g_landRunOn = GetPrivateProfileIntA("Jump", "LandToRun", 1, iniPath) != 0;
    g_landRunStartSec = GetPrivateProfileIntA("Jump", "LandRunStart", 0, iniPath) / 1000.f;
    g_landStandAnim = static_cast<int>(GetPrivateProfileIntA("Jump", "LandStandAnim", 909, iniPath));
    g_landDashStartSec = GetPrivateProfileIntA("Jump", "LandDashStart", 0, iniPath) / 1000.f;
    g_landRunHoldMs = static_cast<DWORD>(GetPrivateProfileIntA("Jump", "LandRunHold", 450, iniPath));
    g_landDashHoldMs = static_cast<DWORD>(GetPrivateProfileIntA("Jump", "LandDashHold", 500, iniPath));
    g_landRunBlendInSec = GetPrivateProfileIntA("Jump", "LandRunBlendIn", 350, iniPath) / 1000.f;
    // signed: -1000 = -1.0, the value the game itself passes when it ends layers 7/23 (GetPrivateProfileInt is UINT)
    g_landRunBlendOutSec = static_cast<int>(GetPrivateProfileIntA("Jump", "LandRunBlendOut", -1000, iniPath)) / 1000.f;
    g_landKeepMoving = GetPrivateProfileIntA("Jump", "LandKeepMoving", 1, iniPath) != 0;
    Log("config: LandKeepMoving=%d", g_landKeepMoving ? 1 : 0);
    g_landRunRootHoldMs = static_cast<DWORD>(GetPrivateProfileIntA("Jump", "LandRunRootHold", 0, iniPath));
    g_landDropBridge = GetPrivateProfileIntA("Jump", "LandDropBridge", 0, iniPath) != 0;
    g_landSmoothStep = GetPrivateProfileIntA("Jump", "LandSmoothRate", 0, iniPath) / 100.f;
    g_landKeepOnGameEnd = GetPrivateProfileIntA("Jump", "LandKeepOnGameEnd", 1, iniPath) != 0;
    g_jumpClipToEnd = GetPrivateProfileIntA("Jump", "JumpClipToEnd", 1, iniPath) != 0;
    Log("config: LandRunRootHold=%lu ms LandDropBridge=%d LandSmoothRate=%.2f m/s per step LandKeepOnGameEnd=%d "
        "JumpClipToEnd=%d",
        g_landRunRootHoldMs, g_landDropBridge ? 1 : 0, g_landSmoothStep, g_landKeepOnGameEnd ? 1 : 0,
        g_jumpClipToEnd ? 1 : 0);
    g_airTurnSpeed = static_cast<float>(GetPrivateProfileIntA("Jump", "AirTurnSpeed", 60, iniPath));
    g_jumpDirOn = GetPrivateProfileIntA("Jump", "LockOnDirections", 1, iniPath) != 0;
    Log("config: AirTurnSpeed=%.0f deg/s", g_airTurnSpeed);
    Log("config: LandToRun=%d start %.2f/%.2f s, hold %lu/%lu ms, blend in %.2f out %.2f s", g_landRunOn ? 1 : 0,
        g_landRunStartSec, g_landDashStartSec, g_landRunHoldMs, g_landDashHoldMs, g_landRunBlendInSec, g_landRunBlendOutSec);
    Log("config: AttackFaceTarget=%d LockOnSprintFree=%d", g_attackFaceOn ? 1 : 0, g_lockSprintFreeOn ? 1 : 0);
    Log("config: LockTurnLoop=%d", g_lockTurnLoopFix ? 1 : 0);
    Log("config: OmniRoll=%d DirectionalRolls=%d RollBuffer=%d LockOnSprint=%d FreeOutOfCombat=%d HitCancelsItem=%d (%s)", g_omniRollOn ? 1 : 0, g_omniDirOn ? 1 : 0,
        g_rollBufferOn ? 1 : 0, g_lockSprintOn ? 1 : 0, g_freeStaminaOn ? 1 : 0, g_itemHitCancelOn ? 1 : 0, iniPath);
    g_jumpWallClip = GetPrivateProfileIntA("Jump", "WallClip", 0, iniPath) != 0;
    g_jumpAirModeOn = GetPrivateProfileIntA("Jump", "AirMode", 1, iniPath) != 0;
    g_jumpFallG = static_cast<float>(GetPrivateProfileIntA("Jump", "FallGravity", 16, iniPath));
    if (g_jumpFallG < 0.f || g_jumpFallG > 40.f) g_jumpFallG = 16.f;
    g_jumpReleaseMs = GetPrivateProfileIntA("Jump", "ReleaseBrake", 0, iniPath);
    if (g_jumpReleaseMs < 0 || g_jumpReleaseMs > 5000) g_jumpReleaseMs = 0;
    {
        int keep = GetPrivateProfileIntA("Jump", "ReleaseKeep", 40, iniPath);
        g_jumpReleaseKeep = (keep < 0 || keep > 100 ? 40 : keep) / 100.f;
    }
    g_jumpTakeoffDip = GetPrivateProfileIntA("Jump", "TakeoffDip", 1, iniPath) != 0;
    g_jumpGroundFollow = GetPrivateProfileIntA("Jump", "GroundFollow", 1, iniPath) != 0;
    g_landInputQueue = GetPrivateProfileIntA("Jump", "LandInputQueue", 1, iniPath) != 0;
    if (kDiag) strcpy_s(g_iniFile, iniPath);
    Log("config: [Jump] GroundFollow=%d LandInputQueue=%d", g_jumpGroundFollow ? 1 : 0, g_landInputQueue ? 1 : 0);
    g_jumpFallCurve = GetPrivateProfileIntA("Jump", "FallCurve", 1, iniPath) != 0;
    Log("config: [Jump] AirMode=%d FallGravity=%.0f m/s2 FallCurve=%d ReleaseBrake=%d ms ReleaseKeep=%.0f%% TakeoffDip=%d LockOnDirections=%d%s",
        g_jumpAirModeOn ? 1 : 0, g_jumpFallG, g_jumpFallCurve ? 1 : 0, g_jumpReleaseMs, g_jumpReleaseKeep * 100.f,
        g_jumpTakeoffDip ? 1 : 0, g_jumpDirOn ? 1 : 0, g_jumpTakeoffDip ? "" : " (no jump profile: TakeoffDip aligns it)");
    {   // [Original]: whole features back to the game (launcher switches); they override the detailed keys above.
        auto orig = [&](const char* key) { return GetPrivateProfileIntA("Original", key, 0, iniPath) != 0; };
        const bool cam = orig("Camera"), roll = orig("LockOnRoll"), lock = orig("LockOn"), stam = orig("Stamina"),
                   pick = orig("Pickup");
        g_origEstus = orig("Estus");
        g_origJump = orig("Jump");
        g_origAtkSpeed = orig("AttackSpeed");
        if (cam) { g_camPushOut = true; g_camIgnoreLayers = 0; }  // the lock-on camera params: GameParam variant
        if (roll) { g_omniRollOn = g_rollBufferOn = g_lockSprintOn = g_lockSprintFreeOn = g_attackFaceOn = false; }
        if (lock) { g_lockTargetGuard = false; g_lockRange = 0.f; }
        if (stam) g_freeStaminaOn = false;
        if (pick) g_pickupMoveOn = false;
        if (g_origEstus) { g_itemHitCancelOn = false; g_drinkStageBlendMs = -1; }
        if (g_origJump) {
            g_fallSpeedFromGround = g_landRunOn = g_landDropBridge = g_landKeepOnGameEnd = false;
            g_jumpClipToEnd = false;
            g_landBlendSec = g_landSmoothStep = g_airTurnSpeed = 0.f;
            g_landEndBlendSec = -1.f;
            g_jumpWallClip = false;
            g_jumpFallG = 0.f;
            g_jumpReleaseMs = 0;
        }
        Log("config: [Original] Camera=%d Estus=%d LockOnRoll=%d LockOn=%d Stamina=%d Pickup=%d Jump=%d AttackSpeed=%d; "
            "[Jump] WallClip=%d", cam ? 1 : 0, g_origEstus ? 1 : 0, roll ? 1 : 0, lock ? 1 : 0, stam ? 1 : 0, pick ? 1 : 0,
            g_origJump ? 1 : 0, g_origAtkSpeed ? 1 : 0, g_jumpWallClip ? 1 : 0);
#if ER_DIAG == 1
        g_jumpOffMask = GetPrivateProfileIntA("Debug", "JumpOffMask", 0, iniPath);
        if (g_jumpOffMask)
            Log("config: [Debug] JumpOffMask=%d (off:%s%s%s)", g_jumpOffMask, (g_jumpOffMask & 1) ? " ticks" : "",
                (g_jumpOffMask & 2) ? " PlayAnim" : "", (g_jumpOffMask & 4) ? " physics hooks" : "");
#endif
    }
    for (auto& b : g_bosses) {
        char why[MAX_PATH + 96];
        b.on = ResolveBossPhase(b, GetPrivateProfileIntA("Bosses", b.iniKey, 2, iniPath), why, sizeof(why));
        Log("config: %s=%d (%s)", b.iniKey, b.on ? 1 : 0, why);
    }
    {
        // 0 off, 1 on, 2 = on together with the boss module, like the second phases above.
        const BossPhase tempo = {"tempo", "BossTempo", "..\\files\\bosses\\chr\\c4100.anibnd.dcx", "files_c4100_v2"};
        char why[MAX_PATH + 96];
        const bool on = ResolveBossPhase(tempo, GetPrivateProfileIntA("Bosses", tempo.iniKey, 2, iniPath), why, sizeof(why));
        Log("config: %s=%d (%s)", tempo.iniKey, on ? 1 : 0, why);
        enemytempo::Configure(on);
    }
}

static bool IsMoveKey(int c) { return c == 'W' || c == 'A' || c == 'S' || c == 'D'; }

static void PollKeys() {
    memset(g_keyEdgeDown, 0, sizeof(g_keyEdgeDown));
    memset(g_keyEdgeUp, 0, sizeof(g_keyEdgeUp));
    DWORD pid = 0;
    HWND fg = GetForegroundWindow();
    if (fg) GetWindowThreadProcessId(fg, &pid);
    if (pid != GetCurrentProcessId()) return;
    using GetStateFn = DWORD(WINAPI*)(DWORD, XINPUT_STATE*);
    static GetStateFn getState = [] {
        HMODULE m = GetModuleHandleA("xinput1_3.dll");
        return m ? reinterpret_cast<GetStateFn>(GetProcAddress(m, "XInputGetState")) : nullptr;
    }();
    XINPUT_STATE xs{};
    WORD pad = (getState && getState(0, &xs) == ERROR_SUCCESS) ? xs.Gamepad.wButtons : 0;
    DWORD now = GetTickCount();
    for (int c = 1; c < kKeyCodes; ++c) {
        if (c == VK_SHIFT || c == VK_CONTROL || c == VK_MENU || c == 255) continue;  // sa tez jako lewy/prawy
        bool down = c < 256 ? (GetAsyncKeyState(c) & 0x8000) != 0 : (pad >> (c - 256)) & 1;
        if (down == g_keyDown[c]) continue;
        g_keyDown[c] = down;
        if (down) {
            g_keyEdgeDown[c] = true;
            g_keyDownAt[c] = now;
            if (kDiag) Log("[%7lu ms] klawisz 0x%03X w dol | osie %.2f %.2f", now - g_t0, c, g_axis[0], g_axis[1]);
        } else {
            g_keyEdgeUp[c] = true;
            if (kDiag) Log("[%7lu ms] klawisz 0x%03X w gore po %lu ms | osie %.2f %.2f", now - g_t0, c, now - g_keyDownAt[c], g_axis[0], g_axis[1]);
        }
    }
    // The roll key follows the device: a press of the other device's learned key makes it the roll key in the same
    // frame, before the input handler (LockOnSprintPostInput defers the locked-on roll on that very press).
    for (int d = 0; d < 2; ++d) {
        int k = g_rollKeyDev[d];
        if (k > 0 && k < kKeyCodes && g_keyEdgeDown[k] && g_rollKey != k) {
            if (kDiag) Log("[%7lu ms] roll key: 0x%03X -> 0x%03X (%s)", now - g_t0, g_rollKey > 0 ? g_rollKey : 0, k,
                           d ? "pad" : "keyboard / mouse");
            g_rollKey = k;
        }
    }
}

static void RollKeyLoad(HMODULE self) {
    GetModuleFileNameA(self, g_rollKeyPath, MAX_PATH);
    char* slash = strrchr(g_rollKeyPath, 92);  // 92 = backslash
    if (!slash) { g_rollKeyPath[0] = 0; return; }
    strcpy_s(slash + 1, MAX_PATH - (slash + 1 - g_rollKeyPath), "er_engine_rollkey.txt");
    FILE* f = nullptr;
    if (fopen_s(&f, g_rollKeyPath, "r") == 0 && f) {
        // "<last used> [<keyboard / mouse> <pad>]" (older files: the last used key only)
        int k[3] = {-1, -1, -1};
        int n = fscanf_s(f, "%d %d %d", &k[0], &k[1], &k[2]);
        for (int i = 0; i < n && i < 3; ++i) {
            if (k[i] <= 0 || k[i] >= kKeyCodes) continue;
            g_rollKeyDev[k[i] >= 256 ? 1 : 0] = k[i];
            g_rollVotes[k[i]] = 3;
        }
        if (n >= 1 && k[0] > 0 && k[0] < kKeyCodes) g_rollKey = k[0];
        fclose(f);
    }
    Log("bufor uniku: klawisz uniku %s (0x%03X), keyboard / mouse 0x%03X, pad 0x%03X",
        g_rollKey > 0 ? "wczytany" : "nieznany - nauczy sie z 3 udanych unikow", g_rollKey > 0 ? g_rollKey : 0,
        g_rollKeyDev[0] > 0 ? g_rollKeyDev[0] : 0, g_rollKeyDev[1]);
}

// Diagnostyka: stan gry w chwili wcisniecia klawisza uniku i kazdego zadania uniku. Pola z dekompilacji
// FUN_140398920: p3+0x10 -> +0x3F8 (int, prog "> 9" przy uniku - wyglada na wytrzymalosc), p3+0x21D namierzenie,
// ctx+0x260 czas trzymania klawisza, +0x324/+0x328 odskok, +0x329 "unik takze przy puszczeniu".
static void RollStateLog(const char* what, const BYTE* ctx, void* p3) {
    if (!kDiag) return;
    int sp = -1, lock = -1;
    __try {
        auto b = static_cast<const BYTE*>(p3);
        auto chr = b ? *reinterpret_cast<BYTE* const*>(b + 0x10) : nullptr;
        if (reinterpret_cast<ULONG_PTR>(chr) >= 0x10000) sp = *reinterpret_cast<const int*>(chr + 0x3F8);
        if (b) lock = b[0x21D];
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    Log("[%7lu ms] unik-stan (%s): +3F8=%d namierzenie=%d trzymanie=%.3f odskok=%.3f/%u przy-puszczeniu=%u osie %.2f %.2f", GetTickCount() - g_t0,
        what, sp, lock, *reinterpret_cast<const float*>(ctx + 0x260), *reinterpret_cast<const float*>(ctx + 0x324), ctx[0x328], ctx[0x329], g_axis[0], g_axis[1]);
}

// Wolane PRZED handlerem gry: czy w tej klatce podac grze wcisniecie klawisza uniku.
static bool RollBufferPre(const BYTE* ctx, void* p3) {
    if (!g_rollPendingUntil || !g_rollBufferOn || !g_origRollPress) return false;
    DWORD now = GetTickCount();
    if (now > g_rollPendingUntil) { g_rollPendingUntil = 0; return false; }
    if (!g_rollAxisSince || now - g_rollAxisSince < kRollAxisHoldMs) return false;
    g_rollPendingUntil = 0;
    g_rollInjectedAt = now;
    RollStateLog("bufor: podaje wcisniecie", ctx, p3);
    Log("[%7lu ms] bufor uniku: podane wcisniecie uniku %lu ms po klawiszu (osie %.2f %.2f)", now - g_t0,
        now - g_keyDownAt[g_rollKey], g_axis[0], g_axis[1]);
    return true;
}

static bool DrinkActive();  // defined below in DrinkSlowWalk section

// While drinking the DLL caps the movement axes to 0.45 (slow walk). The game then treats the roll/sprint
// key as pressed "without direction" (+0x328 = 1 at key down) and raises a backstep request (+0x8E) after
// 0.1 s of holding, or right after a tap; the request is queued and fires in the first cancel window of
// the drink animation (log 2026-11-12: key held with axes 1.00 -> +0x8E -> animation 680 when 7588 ended).
// The player holds a direction, so they mean sprint/roll, never a backstep: drop the request. The grace
// period covers a key pressed while the cap was still on.
constexpr DWORD kDrinkBackstepGraceMs = 250;
static void SuppressSprintWhileDrinking(BYTE* ctx) {
    static DWORD lastDrink = 0;
    if (!ctx) return;
    DWORD now = GetTickCount();
    bool drinking = DrinkActive();
    if (drinking) {
        lastDrink = now ? now : 1;
        ctx[0x1E4] = 0;  // block sprint flag (+0x1E4) so holding sprint button drops to walk during Estus
    }
    if ((drinking || (lastDrink && now - lastDrink < kDrinkBackstepGraceMs)) && ctx[0x8E] &&
        sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]) >= 0.5f) {
        ctx[0x8E] = 0;
        Log("[%7lu ms] drink: backstep request dropped (direction held, axes %.2f %.2f)", now - g_t0, g_axis[0], g_axis[1]);
    }
}

static void RollBufferTick(BYTE* ctx, float dt, void* p3) {
    bool rise = false;
    for (int f = 0x93; f <= 0x96; ++f) {
        if (ctx[f] && !g_prevFlags[f - 0x84]) { rise = true; break; }
    }
    DWORD now = GetTickCount();
    if (g_rollKey > 0 && g_keyEdgeDown[g_rollKey]) RollStateLog("klawisz w dol", ctx, p3);
    if (g_rollKey > 0 && g_keyEdgeUp[g_rollKey]) RollStateLog("klawisz w gore", ctx, p3);
    if (rise) RollStateLog("zadanie gry", ctx, p3);
    float mag = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
    if (rise) {
        g_rollPendingUntil = 0;
        // FUN_140398920: przy wcisnieciu gra ustawia +0x329 ("unik takze przy puszczeniu") i przy puszczeniu
        // zglasza unik DRUGI raz. Gra go ignoruje, ale DSROmniRoll uzbraja sie ponownie i porzuca kierunek
        // trwajacego uniku (log: ROLL-TRAJECTORY reason=superseded, potem unik bez kierunku = "na wprost").
        if (g_rollKey > 0 && g_keyDown[g_rollKey] && ctx[0x329]) {
            ctx[0x329] = 0;
            if (kDiag) Log("[%7lu ms] unik: zgaszone +0x329 (bez dubla przy puszczeniu klawisza)", now - g_t0);
        }
        // nauka: ktory klawisz (poza ruchem) zmienil stan w klatce zgloszenia uniku
        for (int c = 1; c < kKeyCodes && !g_landRollRaised; ++c) {
            if (IsMoveKey(c) || !(g_keyEdgeDown[c] || g_keyEdgeUp[c])) continue;
            int& slot = g_rollKeyDev[c >= 256 ? 1 : 0];  // learned per device (see g_rollKeyDev)
            if (++g_rollVotes[c] >= 3 && (slot <= 0 || g_rollVotes[c] > g_rollVotes[slot] + 2) && c != slot) {
                slot = c;
                g_rollKey = c;
                Log("[%7lu ms] bufor uniku: klawisz uniku = 0x%03X", now - g_t0, c);
                FILE* f = nullptr;
                if (g_rollKeyPath[0] && fopen_s(&f, g_rollKeyPath, "w") == 0 && f) {
                    fprintf(f, "%d %d %d\n", c, g_rollKeyDev[0], g_rollKeyDev[1]);
                    fclose(f);
                }
            }
        }
        return;
    }
    if (g_rollKey < 0 || !g_rollBufferOn) return;
    if (g_keyEdgeDown[g_rollKey] && mag < 0.3f) {
        g_rollPendingUntil = now + kRollBufferMs;
        return;
    }
}

static void ForceEndPlayerAnim();  // nizej, przy CancelLandingRollIfIdle

// --- Free stamina out of combat (as in Elden Ring) ----------------------------------------------
// The game has a per-character "no stamina consumption" flag: ChrFlags2 bit 0x400 (DSR-Gadget
// ChrData1+0x514; +0x10 in this exe = chr+0x524 - the input handler tests NoMove 0x200 / NoAttack 0x100
// at chr+0x525). The DLL sets it on the player while out of combat and only while sprinting; any
// full-body animation (roll, jump, attack, cast, item) clears it, so those still cost stamina.
// "In combat": an enemy AI within 40 m in battle state (ScanEnemyAggro), lock-on target, HP lost recently,
// or attacked recently.
constexpr DWORD kCombatAfterHitMs = 8000;
constexpr DWORD kCombatAfterAttackMs = 5000;
static int g_mainAnim = -1;              // player's current layer-7 animation (-1 = none)
static bool PlayerBodyAnimOn() { return g_mainAnim >= 0; }
static DWORD g_lastAttackAnimAt = 0;
static BYTE* g_freeStamChr = nullptr;    // character whose flag this DLL set

// Current local PlayerIns ([WorldChrMan]+0x68), read fresh; nullptr while loading.
static BYTE* LocalPlayerIns() {
    __try {
        auto worldChr = *reinterpret_cast<BYTE**>(reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x1C77E50);
        auto player = worldChr ? *reinterpret_cast<BYTE**>(worldChr + 0x68) : nullptr;
        return reinterpret_cast<ULONG_PTR>(player) < 0x10000 ? nullptr : player;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return nullptr;
    }
}

// 2026-11-13 (player's decision after the first test): only sprinting is free. Rolls, backstep, jumps and
// attacks always cost stamina, so the flag is up only while no full-body animation plays.
static bool IsFreeStaminaAnim(int a) { return a == -1; }

static void AttackFaceOnMainAnim(int prev, int anim);  // below ScanEnemyAggro ([Roll] AttackFaceTarget)

// Called from PlayAnimDetour for the player's layer 7.
static void TrackPlayerMainAnim(int animId, int layer) {
    if (layer != 7) return;
    AttackFaceOnMainAnim(g_mainAnim, animId);
    g_mainAnim = animId;
    if (!IsFreeStaminaAnim(animId)) {
        // Drop the flag right away: the cost of this action may be charged before the next input tick.
        // Only through the current player object: after a load the remembered one may be freed (audit 2026-12-19).
        if (g_freeStamChr && LocalPlayerIns() != g_freeStamChr) g_freeStamChr = nullptr;
        if (g_freeStamChr) __try {
            *reinterpret_cast<DWORD*>(g_freeStamChr + 0x524) &= ~0x400u;
            g_freeStamChr = nullptr;
        } __except (EXCEPTION_EXECUTE_HANDLER) {
        }
        int id = animId % 10000;
        if (animId >= 200000 && id >= 3000 && id < 6000) {  // weapon attack (groups 20-49 and special 12x-14x)
            DWORD now = GetTickCount();
            g_lastAttackAnimAt = now ? now : 1;
        }
    }
}

// --- Enemy aggro (AI battle state) -------------------------------------------------------------
// From the Lua AI bindings (Ghidra, 2026-11-13): IsBattleState / IsFindState / IsCautionState read
// *(int*)(*(ai + 0x30) + 0xE0) == 3 / 2 / 1 (0 = normal). The AI object of a character: EnemyIns vtable
// slot 0xF8 returns *(chr + 0x570) (the AI manipulator), whose +0x230 is the AI (FUN_1405cb8c0).
// Character list: WorldChrMan [base+0x1C77E50]: +0x28 int block count, +0x30 blocks (stride 0xE8);
// block +0x48 int count, +0x50 entries (stride 0x38), entry +0x00 = ChrIns* (FUN_140371360, FUN_14033ec10).
// Only EnemyIns (vtable RVA 0x1322E68) is read; HP at chr+0x3E8, position chr+0x68 -> +0x28 (+0x10/+0x18).
constexpr ULONG_PTR kEnemyInsVtableRva = 0x1322E68;
constexpr float kAggroMaxDist = 40.f;    // enemies in battle state farther than this are ignored
constexpr int kAiBattleState = 3;

struct AggroScan { int battle; float nearest; int find; int scanned; };

static int AiStateOfEnemy(BYTE* chr, ULONG_PTR vtEnemy) {
    if (*reinterpret_cast<ULONG_PTR*>(chr) != vtEnemy) return -1;
    if (*reinterpret_cast<int*>(chr + 0x3E8) <= 0) return -1;   // dead
    BYTE* man = *reinterpret_cast<BYTE**>(chr + 0x570);
    if (reinterpret_cast<ULONG_PTR>(man) < 0x10000) return -1;
    BYTE* ai = *reinterpret_cast<BYTE**>(man + 0x230);
    if (reinterpret_cast<ULONG_PTR>(ai) < 0x10000) return -1;
    BYTE* st = *reinterpret_cast<BYTE**>(ai + 0x30);
    if (reinterpret_cast<ULONG_PTR>(st) < 0x10000) return -1;
    int s = *reinterpret_cast<int*>(st + 0xE0);
    return s >= 0 && s <= 3 ? s : -1;
}

static bool ScanEnemyAggro(AggroScan& out) {
    out = {0, 1e9f, 0, 0};
    BYTE* pl = ChrPosData();
    if (!pl) return false;
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        ULONG_PTR vtEnemy = reinterpret_cast<ULONG_PTR>(base) + kEnemyInsVtableRva;
        BYTE* w = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        if (!w) return false;
        float px = *reinterpret_cast<float*>(pl + 0x10), pz = *reinterpret_cast<float*>(pl + 0x18);
        int blocks = *reinterpret_cast<int*>(w + 0x28);
        BYTE* arr = *reinterpret_cast<BYTE**>(w + 0x30);
        if (blocks <= 0 || blocks > 64 || reinterpret_cast<ULONG_PTR>(arr) < 0x10000) return false;
        for (int b = 0; b < blocks; b++) {
            BYTE* blk = arr + b * 0xE8;
            int n = *reinterpret_cast<int*>(blk + 0x48);
            BYTE* ent = *reinterpret_cast<BYTE**>(blk + 0x50);
            if (n <= 0 || n > 2048 || reinterpret_cast<ULONG_PTR>(ent) < 0x10000) continue;
            for (int i = 0; i < n; i++) {
                BYTE* chr = *reinterpret_cast<BYTE**>(ent + i * 0x38);
                if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000) continue;
                __try {
                    int s = AiStateOfEnemy(chr, vtEnemy);
                    if (s < 0) continue;
                    out.scanned++;
                    if (s < 2) continue;
                    BYTE* pos = *reinterpret_cast<BYTE**>(*reinterpret_cast<BYTE**>(chr + 0x68) + 0x28);
                    float dx = *reinterpret_cast<float*>(pos + 0x10) - px, dz = *reinterpret_cast<float*>(pos + 0x18) - pz;
                    float d = sqrtf(dx * dx + dz * dz);
                    if (!(d <= kAggroMaxDist)) continue;
                    if (s == kAiBattleState) {
                        out.battle++;
                        if (d < out.nearest) out.nearest = d;
                    } else {
                        out.find++;
                    }
                } __except (EXCEPTION_EXECUTE_HANDLER) {
                }
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
    return true;
}

// --- Attack right after a locked-on roll faces the target ([Roll] AttackFaceTarget) ---------------
// Player report 2026-11-14: OmniRoll plays the forward roll turned to the roll direction and holds that yaw, so
// after a side roll next to a boss the character looks past it, and an attack started at once goes out ~45 deg
// off (DS1 attacks turn only at a limited rate at their start; ER turns a locked-on attack to the target).
// The lock-on target field is not known: at the roll start (the character still faces the target, as every
// locked-on character does) the enemy closest to that facing is remembered; an attack that starts out of the
// roll or within kFaceWindowMs after it is turned to that enemy's current position (yaw held kFaceHoldFrames
// physics steps, the OmniRoll hold ends).
constexpr DWORD kFaceWindowMs = 400;
constexpr float kFacePickMaxDeg = 40.f, kFaceMaxDist = 15.f;
constexpr int kFaceHoldFrames = 3;
static BYTE* g_faceTarget = nullptr;
static DWORD g_faceRollEndAt = 0;
static float g_faceYaw = 0.f;
static int g_faceHold = 0;

static bool EnemyPos(BYTE* chr, float& x, float& z, int& hp) {
    __try {
        BYTE* pos = *reinterpret_cast<BYTE**>(*reinterpret_cast<BYTE**>(chr + 0x68) + 0x28);
        x = *reinterpret_cast<float*>(pos + 0x10);
        z = *reinterpret_cast<float*>(pos + 0x18);
        hp = *reinterpret_cast<int*>(chr + 0x3E8);
        return true;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
}

// True while chr is still in the character list. A remembered pointer outlives its enemy when the map reloads (death);
// reading it is caught by SEH here, but the crash handler of the hitbox build ends the game on it (2026-12-14).
static bool EnemyListed(const BYTE* chr) {
    __try {
        BYTE* w = *reinterpret_cast<BYTE**>(reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x1C77E50);
        if (!w) return false;
        int blocks = *reinterpret_cast<int*>(w + 0x28);
        BYTE* arr = *reinterpret_cast<BYTE**>(w + 0x30);
        if (blocks <= 0 || blocks > 64 || reinterpret_cast<ULONG_PTR>(arr) < 0x10000) return false;
        for (int b = 0; b < blocks; b++) {
            BYTE* blk = arr + b * 0xE8;
            int n = *reinterpret_cast<int*>(blk + 0x48);
            BYTE* ent = *reinterpret_cast<BYTE**>(blk + 0x50);
            if (n <= 0 || n > 2048 || reinterpret_cast<ULONG_PTR>(ent) < 0x10000) continue;
            for (int i = 0; i < n; i++)
                if (*reinterpret_cast<BYTE**>(ent + i * 0x38) == chr) return true;
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return false;
}

// Enemy (any character with an AI) closest to the facing yaw from (px, pz), within kFacePickMaxDeg / kFaceMaxDist.
static BYTE* PickEnemyAhead(float px, float pz, float yaw, float& outDeg, float& outDist) {
    BYTE* best = nullptr;
    outDeg = 1e9f; outDist = 0.f;
    float fx = -sinf(yaw), fz = -cosf(yaw);
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        ULONG_PTR vtEnemy = reinterpret_cast<ULONG_PTR>(base) + kEnemyInsVtableRva;
        BYTE* w = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        if (!w) return nullptr;
        int blocks = *reinterpret_cast<int*>(w + 0x28);
        BYTE* arr = *reinterpret_cast<BYTE**>(w + 0x30);
        if (blocks <= 0 || blocks > 64 || reinterpret_cast<ULONG_PTR>(arr) < 0x10000) return nullptr;
        for (int b = 0; b < blocks; b++) {
            BYTE* blk = arr + b * 0xE8;
            int n = *reinterpret_cast<int*>(blk + 0x48);
            BYTE* ent = *reinterpret_cast<BYTE**>(blk + 0x50);
            if (n <= 0 || n > 2048 || reinterpret_cast<ULONG_PTR>(ent) < 0x10000) continue;
            for (int i = 0; i < n; i++) {
                BYTE* chr = *reinterpret_cast<BYTE**>(ent + i * 0x38);
                if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000 || AiStateOfEnemy(chr, vtEnemy) < 0) continue;
                float x, z; int hp;
                if (!EnemyPos(chr, x, z, hp) || hp <= 0) continue;
                float dx = x - px, dz = z - pz, d = sqrtf(dx * dx + dz * dz);
                if (!(d > 0.1f && d <= kFaceMaxDist)) continue;
                float c = (dx * fx + dz * fz) / d;
                float deg = acosf(c < -1.f ? -1.f : (c > 1.f ? 1.f : c)) * 57.29578f;
                if (deg <= kFacePickMaxDeg && deg < outDeg) { best = chr; outDeg = deg; outDist = d; }
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return nullptr;
    }
    return best;
}

// From OmniRollOnPlayAnim, before the roll yaw is applied (locked-on omni roll only).
static void AttackFaceOnRollStart() {
    g_faceTarget = nullptr;
    if (!g_attackFaceOn) return;
    BYTE* pos = ChrPosData();
    if (!pos) return;
    float px, pz, yaw;
    __try {
        yaw = *reinterpret_cast<float*>(pos + 0x04);
        px = *reinterpret_cast<float*>(pos + 0x10);
        pz = *reinterpret_cast<float*>(pos + 0x18);
    } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    float deg, dist;
    g_faceTarget = PickEnemyAhead(px, pz, yaw, deg, dist);
    if (kDiag)
        Log("[%7lu ms] attack face: roll start, %s", GetTickCount() - g_t0,
            g_faceTarget ? "target picked" : "no enemy ahead");
    if (kDiag && g_faceTarget) Log("  target %p %.1f m, %.0f deg off the facing", g_faceTarget, dist, deg);
}

static void AttackFaceOnMainAnim(int prev, int anim) {
    DWORD now = GetTickCount();
    bool prevRoll = prev >= 700 && prev < 800;
    if (prevRoll && anim == -1) { g_faceRollEndAt = now ? now : 1; return; }
    int id = anim % 10000;
    bool attack = anim >= 200000 && id >= 3000 && id < 6000;
    if (!attack) {
        if (anim >= 0 && !(anim >= 700 && anim < 800)) g_faceTarget = nullptr;  // another action: forget the target
        return;
    }
    BYTE* target = g_faceTarget;
    g_faceTarget = nullptr;
    if (!g_attackFaceOn || !target) return;
    bool afterRoll = prevRoll || (g_faceRollEndAt && now - g_faceRollEndAt <= kFaceWindowMs);
    if (!afterRoll) return;
    BYTE* pos = ChrPosData();
    float tx, tz; int hp;
    if (!pos || !EnemyListed(target) || !EnemyPos(target, tx, tz, hp) || hp <= 0) return;
    float px, pz, yaw;
    __try {
        yaw = *reinterpret_cast<float*>(pos + 0x04);
        px = *reinterpret_cast<float*>(pos + 0x10);
        pz = *reinterpret_cast<float*>(pos + 0x18);
    } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    float dx = tx - px, dz = tz - pz;
    if (dx * dx + dz * dz < 0.01f) return;
    float want = atan2f(-dx, -dz);
    float delta = want - yaw;
    while (delta > 3.14159265f) delta -= 6.2831853f;
    while (delta < -3.14159265f) delta += 6.2831853f;
    g_omniActive = false;  // the roll's yaw hold must not undo the turn
    g_faceYaw = want;
    g_faceHold = kFaceHoldFrames;
    OmniApplyYawNow(want);
    if (kDiag)
        Log("[%7lu ms] attack face: anim %d %s, turned %+.0f deg to the target (%.1f m)", now - g_t0, anim,
            prevRoll ? "out of the roll" : "after the roll", delta * 57.29578f, sqrtf(dx * dx + dz * dz));
}

// --- Lock-on sprint v3: the turn (see g_lockSprintFreeOn) ----------------------------------------------------------
static const char* LsName(int s) {
    static const char* const kNames[] = {"idle", "turn in", "sprint", "turn out"};
    return kNames[s & 3];
}

static float LandRunSpeed();  // horizontal proxy speed (land-to-run section below)

static void LsSet(int s, const char* why) {
    if (s == g_lsState) return;
    DWORD now = GetTickCount();
    // v3.2 speed floor: armed at the turn start with the speed the character has then, off outside the start
    if (s == kLsTurnIn && g_lockSprintSpeedHold) {
        float v = LandRunSpeed();
        g_lsFloor = v > kLsFloorRunCap ? kLsFloorRunCap : (v > 0.f ? v : 0.f);
        g_lsFloorSprintAt = 0;
    } else if (s != kLsSprint) {
        g_lsFloor = 0.f;
        g_lsFloorSprintAt = 0;
    }
    Log("[%7lu ms] lock-on sprint: %s -> %s (%s)%s", now - g_t0, LsName(g_lsState), LsName(s), why,
        s == kLsTurnIn && g_lsFloor > 0.f ? ", speed floor armed" : "");
    g_lsState = s;
    g_lsSince = now ? now : 1;
    if (s == kLsIdle) {
        g_lsHold = false;
        g_lsOmega = 0.f;
        g_lsIdleAt = g_lsSince;
    }
}

// Turns the facing toward goal (at most rateDeg deg/s) and holds it through the physics step. With an acceleration set,
// the turn speed ramps up from the current one and eases off near the goal (wanted speed = 10/s * angle left).
static float LsTurn(float yaw, float goal, float rateDeg, float dt) {
    float diff = WrapPi(goal - yaw);
    float maxRate = rateDeg * 0.017453293f;
    float step;
    if (g_lockSprintTurnAccel > 0.f) {
        float want = diff * 10.f;
        if (want > maxRate) want = maxRate;
        if (want < -maxRate) want = -maxRate;
        float dv = want - g_lsOmega, maxDv = g_lockSprintTurnAccel * 0.017453293f * dt;
        g_lsOmega += dv > maxDv ? maxDv : (dv < -maxDv ? -maxDv : dv);
        step = g_lsOmega * dt;
        if ((step > 0.f && step > diff && diff > 0.f) || (step < 0.f && step < diff && diff < 0.f)) {
            step = diff;  // no overshoot
            g_lsOmega = dt > 0.f ? diff / dt : 0.f;
        }
    } else {
        float s = maxRate * dt;
        step = diff > s ? s : (diff < -s ? -s : diff);
    }
    float next = WrapPi(yaw + step);
    g_lsYaw = next;
    g_lsHold = true;
    OmniApplyYawNow(next);  // the locomotion controller runs after the input handler and reads the new facing
    return diff;
}

// After the input handler: the game has decided its sprint flag (+0x1E4) for this frame; the locomotion controller
// copies it later in the same frame, so clearing it here keeps the run (as SuppressSprintWhileDrinking does).
static void LockSprintTick(BYTE* ctx, float dt, void* p3) {
    if (!g_lockSprintFreeOn) return;
    g_lsMoving = false;  // set again below once the stick direction is known
    if (!ctx || !p3) { LsSet(kLsIdle, "no input"); return; }
    BYTE* pos = ChrPosData();
    if (!pos) { LsSet(kLsIdle, "no position"); return; }
    DWORD now = GetTickCount();
    if (!(dt > 0.f)) dt = 0.f;
    if (dt > 0.1f) dt = 0.1f;
    bool locked = LockTargetChr(p3) != nullptr;
    float yaw = 0.f, wx = 0.f, wz = 0.f;
    bool ground = false;
    BYTE sprint = 0;
    __try {
        yaw = *reinterpret_cast<float*>(pos + 0x04);
        ground = pos[0x32] != 0;
        wx = *reinterpret_cast<float*>(ctx + 0x10);
        wz = *reinterpret_cast<float*>(ctx + 0x18);
        sprint = ctx[0x1E4];
    } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    float mag = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
    bool moving = mag >= 0.3f && wx * wx + wz * wz > 0.01f;
    float moveYaw = moving ? atan2f(-wx, -wz) : yaw;
    g_lsMoving = moving;
    if (moving) {
        g_lsMoveYaw = moveYaw;
        g_lsMoveAt = now ? now : 1;
    }
    bool busy = g_mainAnim >= 0 || DrinkActive() || g_omniActive || g_faceHold > 0;
    float align = g_lockSprintAlign * 0.017453293f;
    float diff = 0.f, goal = moveYaw;
    bool suppressed = false;

    bool held = g_rollKey > 0 && g_keyDown[g_rollKey];
    DWORD heldMs = held ? now - g_keyDownAt[g_rollKey] : 0;
    // The turn starts with the game's sprint (0.4 s of the hold); with the stick further back than LockOnSprintBackAngle
    // already at LockOnSprintTurnStart ms of the hold (a shorter press is a roll, released before that).
    float offAngle = fabsf(WrapPi(moveYaw - yaw));
    bool early = offAngle > g_lockSprintBackAngle * 0.017453293f && heldMs >= g_lockSprintTurnStartMs;
    bool wantTurn = held && moving && (sprint || early);
    bool alignedNow = offAngle <= align;

    // v3.4: the lock mode switch held back by the setter hook goes through once the facing is near the target, or when
    // there is nothing left to hold it for (see g_lockSprintLockGuard). v3.5: only near the target (kLsSwitchAngle);
    // after an action the character is turned back first (below); one deferral per lock-on (g_lsDeferDone).
    g_lsP3 = static_cast<BYTE*>(p3);
    g_lsPrevSprinting = held && moving && sprint;
    BYTE modeNow = 0xFF;
    __try { modeNow = static_cast<BYTE*>(p3)[0x21D]; } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (g_lsDeferDone && (!locked || modeNow == 0)) g_lsDeferDone = false;
    if (g_lsDeferLock) {
        float tgtYaw = 0.f;
        bool haveTgt = locked && LockTargetYaw(p3, &tgtYaw);
        float toTarget = haveTgt ? fabsf(WrapPi(tgtYaw - yaw)) : 0.f;
        const char* why = !g_lockSprintLockGuard ? "switched off"
                        : !locked                ? "target lost"
                        : !ground                ? "left the ground"
                        : !haveTgt               ? "no lock-on point"
                        : toTarget < kLsSwitchAngle ? "facing the target"
                                                    : nullptr;
        if (why) {
            g_lsDeferLock = false;
            g_lsDeferDone = locked;
            Log("[%7lu ms] lock-on sprint: lock mode switch let through (%s, %.0f deg to the target, %d setter calls held)",
                now - g_t0, why, toTarget * 57.29578f, g_lsDeferCalls);
        }
    }

    if (g_lsState != kLsIdle && (!locked || !ground || busy))
        LsSet(kLsIdle, !locked ? "target lost" : !ground ? "left the ground" : "action");
    // v3.7c fix (player 17.11: "running left, pressed back, the character kept running left"; log: lock-on during a
    // sprint at 107141 ms, then for 2.3 s the move vector stayed at 156 deg while A / S / D changed). While the switch
    // is held back the game is in the free mode, where a sprint runs along the facing (the input ctx vector follows
    // it) and the game's turn routine steers the facing to the stick. The DLL's sprint states held the facing on that
    // vector every physics step, so nothing could turn the character. In the free mode the game steers the sprint;
    // the DLL only turns back to the target after it (turn out below).
    if (g_lsDeferLock && wantTurn && g_lsState != kLsIdle) LsSet(kLsIdle, "lock switch held: the game steers the sprint");
    // v3.5: the switch is still held (the sprint ended, or an action such as a roll ran in the free mode): turn back to
    // the target first, so the switch comes with a small angle and the game has no turn clip to play.
    if (g_lsDeferLock && g_lsState == kLsIdle && locked && ground && !busy && !wantTurn) LsSet(kLsTurnOut, "lock switch pending");
    switch (g_lsState) {
    case kLsIdle:
    case kLsTurnOut:
        if (locked && ground && !busy && wantTurn && !g_lsDeferLock) {
            if (sprint && alignedNow) LsSet(kLsSprint, "sprint toward the stick");
            else if (!alignedNow || g_lsState == kLsTurnOut) LsSet(kLsTurnIn, sprint ? "sprint away from the target"
                                                                                       : "key held, turning early");
        }
        break;
    case kLsTurnIn:
        if (!held || !moving) LsSet(kLsTurnOut, !held ? "key released" : "stick released");
        break;
    case kLsSprint:
        if (!held || !sprint || !moving)
            LsSet(kLsTurnOut, !held ? "sprint key released" : !sprint ? "sprint ended" : "stick released");
        else if (!alignedNow && fabsf(WrapPi(moveYaw - yaw)) > 1.75f) LsSet(kLsTurnIn, "stick turned back");
        break;
    }
    if (g_lsState == kLsTurnIn || g_lsState == kLsSprint) {
        diff = LsTurn(yaw, moveYaw, g_lockSprintTurnIn, dt);
        if (g_lsState == kLsTurnIn && sprint) {
            if (fabsf(diff) <= align) LsSet(kLsSprint, "facing the stick");
            else { ctx[0x1E4] = 0; suppressed = true; }
        }
    } else if (g_lsState == kLsTurnOut) {
        if (!LockTargetYaw(p3, &goal)) LsSet(kLsIdle, "no lock-on point");
        else {
            diff = LsTurn(yaw, goal, g_lockSprintTurnOut, dt);
            if (fabsf(diff) < 0.087f) LsSet(kLsIdle, "facing the target");
            else if (now - g_lsSince > 1000) LsSet(kLsIdle, "turn out timeout");
        }
    }
    if (g_lsState != kLsIdle) g_lsDllActiveAt = now ? now : 1;  // v3.7c (see g_tcFromDll)
    // v3.2 speed floor: run speed through the turn, then up to kLsFloorSprint in the first kLsFloorSprintMs of the sprint
    if (g_lsFloor > 0.f) {
        if (!moving || (g_lsState != kLsTurnIn && g_lsState != kLsSprint)) {
            g_lsFloor = 0.f;
        } else {
            float wl = sqrtf(wx * wx + wz * wz);
            g_lsFloorDir[0] = wx / wl;
            g_lsFloorDir[1] = wz / wl;
            if (g_lsState == kLsSprint) {
                if (!g_lsFloorSprintAt) g_lsFloorSprintAt = now ? now : 1;
                if (now - g_lsFloorSprintAt >= kLsFloorSprintMs) g_lsFloor = 0.f;
                else if (g_lsFloor < kLsFloorSprint) g_lsFloor = fminf(g_lsFloor + kLsFloorRamp * dt, kLsFloorSprint);
            }
        }
    }

    if (!kDiag) return;
    static DWORD lastLog = 0, lastAt = 0;
    static float lastX = 0.f, lastZ = 0.f;
    if (g_lsState == kLsIdle && !(locked && held)) return;
    if (now - lastLog < (g_lsState == kLsIdle ? 250u : 100u)) return;
    float x = 0.f, z = 0.f, speed = -1.f, tgt = 0.f;
    int dir = -9, dash = -1, ramp100 = -1, mode = -1;
    __try {
        x = *reinterpret_cast<float*>(pos + 0x10);
        z = *reinterpret_cast<float*>(pos + 0x18);
        mode = static_cast<BYTE*>(p3)[0x21D];
        if (BYTE* mc = *reinterpret_cast<BYTE**>(static_cast<BYTE*>(p3) + 0x1A8)) {
            dir = *reinterpret_cast<int*>(mc + 0x13C);
            dash = mc[0x1B0];
            ramp100 = static_cast<int>(*reinterpret_cast<float*>(mc + 0x1B8) * 100.f);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    bool haveTgt = LockTargetYaw(p3, &tgt);
    if (lastAt && now > lastAt) speed = sqrtf((x - lastX) * (x - lastX) + (z - lastZ) * (z - lastZ)) * 1000.f / (now - lastAt);
    Log("[%7lu ms] lock-on sprint probe: %s, held %lu ms, yaw %.0f, stick %.0f, target %s%.0f, diff %.0f deg, turn %.0f deg/s, "
        "sprint flag %u%s, move dir %d, move sprint %d, ramp %.2f, speed %.2f m/s, floor %.2f (lifted %d steps, game min %.2f), "
        "mode %d%s, axes %.2f %.2f", now - g_t0,
        LsName(g_lsState), heldMs, yaw * 57.29578f, moveYaw * 57.29578f, haveTgt ? "" : "?", tgt * 57.29578f,
        diff * 57.29578f, g_lsOmega * 57.29578f, sprint, suppressed ? " (held off)" : "", dir, dash, ramp100 / 100.f, speed,
        g_lsFloor, g_lsFloorHits, g_lsFloorGameMin, mode, g_lsDeferLock ? " (lock switch held)" : "", g_axis[0], g_axis[1]);
    g_lsFloorHits = 0;
    g_lsFloorGameMin = -1.f;
    lastLog = lastAt = now;
    lastX = x;
    lastZ = z;
}

// Diag (v3.5): every turn clip (x0600-x0649 on layer 8) of the player with the facing, the stick, the target and the
// movement mode, to find out when the game turns with a clip on lock-off (player 16.11: "a turn to the front on
// lock-off that makes no sense"; v3.2 log: on lock-off during a sprint 3 of 6 times, not explained by the angle).
static void LsLogTurnClip(void* ctx, int a3, int a4) {
    if (!kDiag || a4 != 8 || a3 < 10000 || a3 % 10000 < 600 || a3 % 10000 >= 650) return;
    if (ctx != g_playerAnimCtx || !g_lsP3) return;
    float yaw = 0.f, tgt = 0.f;
    int mode = -1, dir = -9, locked = -1, moveOn = -1;
    __try {
        if (BYTE* pos = ChrPosData()) yaw = *reinterpret_cast<float*>(pos + 0x04);
        mode = g_lsP3[0x21D];
        moveOn = g_lsP3[0x1B0];  // movement-enabled flag (read only, see the v3.6 note)
        locked = LockTargetChr(g_lsP3) != nullptr;
        if (BYTE* mc = *reinterpret_cast<BYTE**>(g_lsP3 + 0x1A8)) dir = *reinterpret_cast<int*>(mc + 0x13C);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    bool haveTgt = LockTargetYaw(g_lsP3, &tgt);
    Log("[%7lu ms] TURN CLIP %d: yaw %.0f, target %s%.0f (%.0f deg off), locked %d, mode %d, move dir %d, state %s, "
        "sprinting %d, movement on %d, axes %.2f %.2f", GetTickCount() - g_t0, a3, yaw * 57.29578f,
        haveTgt ? "" : "?", tgt * 57.29578f, haveTgt ? fabsf(WrapPi(tgt - yaw)) * 57.29578f : -1.f, locked, mode, dir,
        LsName(g_lsState), g_lsPrevSprinting ? 1 : 0, moveOn, g_axis[0], g_axis[1]);
}

// --- Two-phase bosses (boss test packages, docs/PLAN_PROJEKTU.md §6a Artorias, §6c Gwyn) -----------------
// Phase 1 ends at HP 0: the DLL keeps the boss alive with ChrFlags2 NoDead (DSR-Gadget ChrData1+0x514 bit 0x20;
// +0x10 in this exe = chr+0x524, the word of the stamina bit) until his transition animations (g_bosses) have
// played. The rest is data: the AI starts the transition at HP <= 1 %, the transition makes him take no damage and
// refills his HP, and gives the phase-2 SpEffect the AI reads (Artorias 3016 -> 5513, Gwyn 3028 + 3029 -> 53701).
// A boss = the enemy with his NpcThinkParam ID. Lua binding GetNpcThinkParamID (FUN_1405b66b0) returns
// *(int*)(ai + 0xB8) of the object it wraps; both AI objects of AiStateOfEnemy are tried (log says which).
constexpr DWORD kBossStuckMs = 20000;      // fail-safe: at <= 1 % HP this long without the transition -> NoDead off
constexpr DWORD kBossTransitionMaxMs = 30000;  // fail-safe: transition (phase 1) this long -> NoDead off (Gwyn ~12 s)
constexpr DWORD kChrNoDead = 0x20;

struct ThinkIdScan { int scanned; int sample[4][2]; int samples; };

// Enemy whose NpcThinkParam ID (ai+0xB8 or *(ai+0x30)+0xB8) is `id`; which = 1 / 2 tells the matching offset.
static BYTE* FindEnemyByThinkId(int id, int* which, ThinkIdScan* sc) {
    *which = 0;
    *sc = {};
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        ULONG_PTR vtEnemy = reinterpret_cast<ULONG_PTR>(base) + kEnemyInsVtableRva;
        BYTE* w = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        if (!w) return nullptr;
        int blocks = *reinterpret_cast<int*>(w + 0x28);
        BYTE* arr = *reinterpret_cast<BYTE**>(w + 0x30);
        if (blocks <= 0 || blocks > 64 || reinterpret_cast<ULONG_PTR>(arr) < 0x10000) return nullptr;
        for (int b = 0; b < blocks; b++) {
            BYTE* blk = arr + b * 0xE8;
            int n = *reinterpret_cast<int*>(blk + 0x48);
            BYTE* ent = *reinterpret_cast<BYTE**>(blk + 0x50);
            if (n <= 0 || n > 2048 || reinterpret_cast<ULONG_PTR>(ent) < 0x10000) continue;
            for (int i = 0; i < n; i++) {
                BYTE* chr = *reinterpret_cast<BYTE**>(ent + i * 0x38);
                if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000) continue;
                __try {
                    if (*reinterpret_cast<ULONG_PTR*>(chr) != vtEnemy) continue;
                    BYTE* man = *reinterpret_cast<BYTE**>(chr + 0x570);
                    if (reinterpret_cast<ULONG_PTR>(man) < 0x10000) continue;
                    BYTE* ai = *reinterpret_cast<BYTE**>(man + 0x230);
                    if (reinterpret_cast<ULONG_PTR>(ai) < 0x10000) continue;
                    int id1 = *reinterpret_cast<int*>(ai + 0xB8), id2 = -1;
                    BYTE* st = *reinterpret_cast<BYTE**>(ai + 0x30);
                    if (reinterpret_cast<ULONG_PTR>(st) >= 0x10000) id2 = *reinterpret_cast<int*>(st + 0xB8);
                    if (sc->samples < 4) { sc->sample[sc->samples][0] = id1; sc->sample[sc->samples][1] = id2; sc->samples++; }
                    sc->scanned++;
                    if (id1 == id || id2 == id) { *which = id1 == id ? 1 : 2; return chr; }
                } __except (EXCEPTION_EXECUTE_HANDLER) {
                }
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return nullptr;
}

static void BossReset(BossPhase& b, const char* why) {
    if (b.chr || b.phase) Log("[%7lu ms] %s: reset (%s), phase %d -> 0", GetTickCount() - g_t0, b.name, why, b.phase);
    b.chr = nullptr;
    b.phase = 0;
    b.lowSince = 0;
    b.lastTrans = 0;
    b.transSince = 0;
}

static bool IsTransitionAnim(const BossPhase& b, int anim) {
    return anim == b.anims[0] || (b.anims[1] && anim == b.anims[1]);
}

static void BossPhaseTick(BossPhase& b, DWORD now) {
    // Writes to the boss (NoDead on / off) only in a frame whose scan has just found him in the enemy list: between
    // scans the game may free the character (crash 2026-11-14 after the player left the arena past the fog wall
    // without fighting; the cause is not proven, but a write through a stale pointer is the one risk here).
    bool fresh = false;
    if (now - b.scanAt >= 250) {
        b.scanAt = now;
        int which = 0;
        ThinkIdScan sc;
        BYTE* chr = FindEnemyByThinkId(b.thinkId, &which, &sc);
        fresh = chr != nullptr;
        if (chr != b.chr) {
            if (b.chr) BossReset(b, chr ? "other character" : "boss gone");
            b.chr = chr;
            if (chr) {
                __try {
                    Log("[%7lu ms] %s: found chr %p via %s, hp %d/%d, flags2 %08X (%d enemies scanned)",
                        now - g_t0, b.name, chr, which == 1 ? "ai+0xB8" : "*(ai+0x30)+0xB8",
                        *reinterpret_cast<int*>(chr + 0x3E8), *reinterpret_cast<int*>(chr + 0x3EC),
                        *reinterpret_cast<DWORD*>(chr + 0x524), sc.scanned);
                } __except (EXCEPTION_EXECUTE_HANDLER) {
                }
            }
        }
        if (!chr && kDiag && sc.scanned && now - b.notFoundLogAt > 15000) {
            b.notFoundLogAt = now;
            Log("[%7lu ms] %s: not among %d enemies (think ids ai+0xB8 / *(ai+0x30)+0xB8: %d/%d %d/%d %d/%d %d/%d)",
                now - g_t0, b.name, sc.scanned, sc.sample[0][0], sc.sample[0][1], sc.sample[1][0], sc.sample[1][1],
                sc.sample[2][0], sc.sample[2][1], sc.sample[3][0], sc.sample[3][1]);
        }
    }
    // Between scans the boss is read only while the character list still holds him (W-107: a warp frees the map;
    // the hitbox build's crash handler ends the game on a read through a stale pointer even inside __try).
    if (!b.chr || b.phase >= 2 || !(fresh || EnemyListed(b.chr))) return;
    __try {
        DWORD* flags = reinterpret_cast<DWORD*>(b.chr + 0x524);
        int hp = *reinterpret_cast<int*>(b.chr + 0x3E8), maxHp = *reinterpret_cast<int*>(b.chr + 0x3EC);
        if (fresh && !(*flags & kChrNoDead)) {
            *flags |= kChrNoDead;
            Log("[%7lu ms] %s: NoDead on (phase %d, hp %d/%d)", now - g_t0, b.name, b.phase, hp, maxHp);
        }
        bool low = maxHp > 0 && hp * 100 <= maxHp;
        if (b.phase == 0 && low) {
            if (!b.lowSince) {
                b.lowSince = now ? now : 1;
                Log("[%7lu ms] %s: hp %d/%d - end of phase 1, waiting for %d", now - g_t0, b.name, hp, maxHp, b.anims[0]);
            } else if (fresh && now - b.lowSince > kBossStuckMs) {
                *flags &= ~kChrNoDead;
                b.phase = 2;
                Log("[%7lu ms] %s: fail-safe - no transition in %lu s, NoDead off", now - g_t0, b.name, kBossStuckMs / 1000);
            }
        } else if (!low && b.lowSince) {
            // Gwyn's transition is forced by the map script (m18_00 event 11805800), which does not go through
            // layer 7 PlayAnim, so BossOnPlayAnim never sees it (test 5, 2026-12-06: phase 2 stayed "phase 0"
            // with NoDead on, and at 0 HP he waited 20 s for the fail-safe). The transition refills the HP: back
            // above half after the end of phase 1 = the transition ran -> phase 2. The rest of the transition is
            // protected by its own data (no-damage SpEffect). Between 1 % and 1/2 keep waiting (refill in progress).
            // Also in phase 1 while its last part has not been seen on layer 7 (AI fallback 3028, then the map
            // script's or a later 3029); not after it, so a one-part transition (Artorias) ends as before.
            int lastPart = b.anims[1] ? b.anims[1] : b.anims[0];
            bool waiting = b.phase == 0 || (b.phase == 1 && b.lastTrans != lastPart);
            if (waiting && hp * 2 > maxHp) {
                if (fresh) {
                    *flags &= ~kChrNoDead;
                    Log("[%7lu ms] %s: hp refilled to %d/%d without a layer-7 transition end (map script) -> phase 2, "
                        "NoDead off (was phase %d)", now - g_t0, b.name, hp, maxHp, b.phase);
                    b.phase = 2;
                    b.lowSince = 0;
                }
            } else if (!waiting) {
                b.lowSince = 0;
            }
        }
        if (b.phase == 1 && fresh && now - b.transSince > kBossTransitionMaxMs) {
            *flags &= ~kChrNoDead;
            b.phase = 2;
            Log("[%7lu ms] %s: fail-safe - transition not over in %lu s (last %d), NoDead off", now - g_t0, b.name,
                kBossTransitionMaxMs / 1000, b.lastTrans);
        }
        if (b.phase == 1 && kDiag && now - b.hpLogAt >= 500) {  // the HP refill of the transition
            b.hpLogAt = now;
            Log("[%7lu ms] %s: transition hp %d/%d", now - g_t0, b.name, hp, maxHp);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        BossReset(b, "read failed");
    }
}

// Called every frame after the input handler (p3 + 0x10 = player character).
static void BossPhasesTick(void* p3) {
    bool any = false;
    for (auto& b : g_bosses) any |= b.on;
    if (!any) return;
    DWORD now = GetTickCount();
    static DWORD lastTick = 0;
    bool gap = lastTick && now - lastTick > 2000;
    lastTick = now;
    bool playerDead = false;
    __try {
        BYTE* pl = *reinterpret_cast<BYTE**>(static_cast<BYTE*>(p3) + 0x10);
        playerDead = reinterpret_cast<ULONG_PTR>(pl) >= 0x10000 && *reinterpret_cast<int*>(pl + 0x3E8) <= 0;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    for (auto& b : g_bosses) {
        if (!b.on) continue;
        if (gap) BossReset(b, "no frames for 2 s (loading / menu)");
        if (playerDead && b.phase) BossReset(b, "player dead");
        BossPhaseTick(b, now);
    }
}

// Layer 7 of the boss = start / end of the transition (Gwyn: 3028 then 3029; it is over with the first other
// animation after the last one). Between two parts the game requests -1 (log 2026-11-15: every attack ends with
// "L7 anim=-1" before the next one starts); that does not end a transition whose last part has not started yet.
static void BossOnPlayAnim(BossPhase& b, void* ctx, int anim) {
    __try {
        if (*reinterpret_cast<BYTE**>(static_cast<BYTE*>(ctx) + 0x10) != b.chr) return;
        int hp = *reinterpret_cast<int*>(b.chr + 0x3E8), maxHp = *reinterpret_cast<int*>(b.chr + 0x3EC);
        int last = b.anims[1] ? b.anims[1] : b.anims[0];
        if (b.phase == 0 && IsTransitionAnim(b, anim)) {
            b.phase = 1;
            b.lastTrans = anim;
            DWORD t = GetTickCount();
            b.transSince = t ? t : 1;
            Log("[%7lu ms] %s: transition %d started (hp %d/%d)", GetTickCount() - g_t0, b.name, anim, hp, maxHp);
        } else if (b.phase == 1 && IsTransitionAnim(b, anim)) {
            b.lastTrans = anim;
            Log("[%7lu ms] %s: transition %d (hp %d/%d)", GetTickCount() - g_t0, b.name, anim, hp, maxHp);
        } else if (b.phase == 1 && anim < 0 && b.lastTrans != last) {
            Log("[%7lu ms] %s: transition %d done, waiting for %d (hp %d/%d)", GetTickCount() - g_t0, b.name,
                b.lastTrans, last, hp, maxHp);
        } else if (b.phase == 1 && b.lastTrans != last && hp * 100 <= maxHp) {
            // Test 6 (2026-12-06): after the AI's fallback 3028 Gwyn played 3015, not 3029; ending the transition
            // here dropped NoDead at 1 HP and the next hit killed him with no phase 2. Before the last part has
            // started another animation does not end it: the AI asks again, the HP refill (BossPhaseTick) or the
            // kBossTransitionMaxMs fail-safe ends it.
            Log("[%7lu ms] %s: anim %d before transition %d started (hp %d/%d) - still waiting, NoDead stays",
                GetTickCount() - g_t0, b.name, anim, last, hp, maxHp);
        } else if (b.phase == 1) {
            *reinterpret_cast<DWORD*>(b.chr + 0x524) &= ~kChrNoDead;
            b.phase = 2;
            Log("[%7lu ms] %s: transition over (next anim %d, hp %d/%d) -> phase 2, NoDead off",
                GetTickCount() - g_t0, b.name, anim, hp, maxHp);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

// Called from PlayAnimDetour.
static void BossPhasesOnPlayAnim(void* ctx, int anim, int layer) {
    if (layer != 7) return;
    for (auto& b : g_bosses)
        if (b.on && b.chr && b.phase < 2) BossOnPlayAnim(b, ctx, anim);
}

// Runs after the input handler: the flag is set only in frames where the sprint flag (+0x1E4) is on and
// the handler raised no roll / backstep / jump request (+0x93..0x96, +0x8E, +0xAE) - those requests are
// served later in the frame and must find the flag down.
static void FreeStaminaTick(const BYTE* ctx, void* p3) {
    BYTE*& ours = g_freeStamChr;
    static int lastHp = -1;
    static DWORD lastHpDropAt = 0;
    static int lastState = -1;
    BYTE* chr = nullptr;
    __try {
        chr = *reinterpret_cast<BYTE**>(static_cast<BYTE*>(p3) + 0x10);
        if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000) return;
        if (ours && ours != chr) ours = nullptr;  // another player object (load): never written through again
        DWORD now = GetTickCount();
        int hp = *reinterpret_cast<int*>(chr + 0x3E8);
        if (lastHp >= 0 && hp < lastHp) lastHpDropAt = now ? now : 1;
        lastHp = hp;
        bool locked = chr[0x1A0] != 0;
        bool hit = lastHpDropAt && now - lastHpDropAt < kCombatAfterHitMs;
        bool attacked = g_lastAttackAnimAt && now - g_lastAttackAnimAt < kCombatAfterAttackMs;
        // Enemy AI in battle state near the player (scanned every 250 ms).
        static DWORD scanAt = 0;
        static AggroScan aggro = {0, 0.f, 0, 0};
        static int lastBattle = -1, lastFind = -1;
        if (g_freeStaminaOn && now - scanAt >= 250) {
            scanAt = now;
            if (!ScanEnemyAggro(aggro)) aggro = {0, 0.f, 0, 0};
            if (aggro.battle != lastBattle || aggro.find != lastFind) {
                Log("[%7lu ms] stamina: enemies in battle state %d (nearest %.1f m), searching %d, enemies scanned %d",
                    now - g_t0, aggro.battle, aggro.battle ? aggro.nearest : 0.f, aggro.find, aggro.scanned);
                lastBattle = aggro.battle;
                lastFind = aggro.find;
            }
        }
        bool aggroed = aggro.battle > 0;
        bool combat = locked || hit || attacked || aggroed;
        bool sprinting = ctx[0x1E4] == 1;
        bool request = ctx[0x8E] || ctx[0x93] || ctx[0x94] || ctx[0x95] || ctx[0x96] || ctx[0xAE];
        bool want = g_freeStaminaOn && !combat && sprinting && !request && IsFreeStaminaAnim(g_mainAnim);
        DWORD* flags = reinterpret_cast<DWORD*>(chr + 0x524);
        if (want) {
            if (!(*flags & 0x400)) { *flags |= 0x400; ours = chr; }
        } else if (ours == chr && (*flags & 0x400)) {
            *flags &= ~0x400u;
            ours = nullptr;
        }
        int state = !g_freeStaminaOn ? 0 : combat ? (locked ? 1 : hit ? 2 : attacked ? 3 : 5) : 4;
        if (state != lastState) {
            static const char* kNames[] = {"off", "combat (lock-on)", "combat (HP lost)", "combat (attacked)",
                                           "out of combat - sprint free", "combat (enemy aggro)"};
            Log("[%7lu ms] stamina: %s (hp %d, stamina %d)", now - g_t0, kNames[state], hp,
                *reinterpret_cast<int*>(chr + 0x3F8));
            lastState = state;
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

#if ER_DIAG == 1
// --- Camera probe (developer builds only, 2026-11-17) ------------------------------------------------------------
// Player 17.11: a slight, quick camera jump when lock-on is released during a sprint (none in a run; hardly felt on
// a boss with one enemy; the player thinks the camera snaps back to its default framing). Records the follow camera
// ChrFollowCam ([[[exe+0x1C7A488]+0x60]+0x60], DSR-Gadget chain; fields from the DSR cheat table: position +0x40,
// FOV +0x50, rotation +0xE0 / +0xE4, pivot +0x100..+0x108, pitch +0x140 / wanted pitch +0x150) and the rendered
// camera (CamMan [exe+0x1C6E188] +0x10: matrix rows +0x10..+0x40, FOV +0x50) from kCamPre frames before to kCamPost
// frames after each lock-on change (target set / cleared, or the mode byte ChrCtrl+0x21D). One line per frame goes
// to cam_probe.log next to the log (the log ring holds only 6000 lines); one summary line per change goes to the
// log, with the largest per-frame changes after the change and before it (the camera's own motion in that run).
static float GroundSpeedRecent();
struct CamSample {
    float dtMs, yaw, pitch, dist, fov, pivY, rotA, rotB, camRot, wantRot, curYaw, curPitch, curFov, chrYaw, spd;
    float tgtX, tgtZ, tgtDist, rsx, rsy;  // lock-on point (PlayerIns +0x1B0 / +0x1B8), its distance, right stick
    BYTE mode, locked, sprint;
};
// 17.11 (player, pad, several enemies): the camera swung ~40 deg in 5 frames and then the game dropped the lock by
// itself during the DLL sprint. A lock-on point that moves more than kCamTgtJump in one frame = another target; logged
// always (not only in the probe window) with the distances and the right stick.
constexpr float kCamTgtJump = 1.0f;
static float g_camTgtX = 0.f, g_camTgtZ = 0.f, g_camTgtDist = 0.f;
static bool g_camTgtHave = false;
constexpr int kCamPre = 15, kCamPost = 60, kCamVals = 6;
static CamSample g_camRing[kCamPre];
static int g_camRingN = 0, g_camRingI = 0, g_camPost = 0, g_camEvent = 0;
static BYTE g_camMode = 0xFF, g_camLocked = 0xFF;
static CamSample g_camLast, g_camStart;
static float g_camMaxPost[kCamVals], g_camMaxPre[kCamVals];
static int g_camMaxAt[kCamVals];
static FILE* g_camFile = nullptr;

static BYTE* CamChain(ULONG_PTR rva, int off1, int off2) {
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        BYTE* p = *reinterpret_cast<BYTE**>(base + rva);
        if (reinterpret_cast<ULONG_PTR>(p) < 0x10000) return nullptr;
        p = *reinterpret_cast<BYTE**>(p + off1);
        if (off2 >= 0 && reinterpret_cast<ULONG_PTR>(p) >= 0x10000) p = *reinterpret_cast<BYTE**>(p + off2);
        return reinterpret_cast<ULONG_PTR>(p) < 0x10000 ? nullptr : p;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return nullptr;
    }
}

static void CamRightStick(float* rx, float* ry) {
    using GetStateFn = DWORD(WINAPI*)(DWORD, XINPUT_STATE*);
    static GetStateFn getState = [] {
        HMODULE m = GetModuleHandleA("xinput1_3.dll");
        return m ? reinterpret_cast<GetStateFn>(GetProcAddress(m, "XInputGetState")) : nullptr;
    }();
    XINPUT_STATE xs{};
    if (getState && getState(0, &xs) == ERROR_SUCCESS) {
        *rx = xs.Gamepad.sThumbRX / 32767.f;
        *ry = xs.Gamepad.sThumbRY / 32767.f;
    }
}

static bool CamSampleNow(CamSample* s, float dt, BYTE* ctx, void* p3) {
    memset(s, 0, sizeof(*s));
    BYTE* fol = CamChain(0x1C7A488, 0x60, 0x60);
    BYTE* cur = CamChain(0x1C6E188, 0x10, -1);
    BYTE* pos = ChrPosData();
    if (!fol || !pos) return false;
    auto F = [](BYTE* p, int o) { return *reinterpret_cast<float*>(p + o); };
    __try {
        float dx = F(fol, 0x100) - F(fol, 0x40), dy = F(fol, 0x104) - F(fol, 0x44), dz = F(fol, 0x108) - F(fol, 0x48);
        float h = sqrtf(dx * dx + dz * dz);
        s->yaw = atan2f(-dx, -dz);  // camera -> pivot, same convention as the facing
        s->pitch = atan2f(dy, h);
        s->dist = sqrtf(h * h + dy * dy);
        s->fov = F(fol, 0x50);
        s->pivY = F(fol, 0x104);
        s->rotA = F(fol, 0xE0);
        s->rotB = F(fol, 0xE4);
        s->camRot = F(fol, 0x140);
        s->wantRot = F(fol, 0x150);
        if (cur) {
            float fx = F(cur, 0x30), fy = F(cur, 0x34), fz = F(cur, 0x38);
            s->curYaw = atan2f(-fx, -fz);
            s->curPitch = asinf(fy > 1.f ? 1.f : (fy < -1.f ? -1.f : fy));
            s->curFov = F(cur, 0x50);
        }
        s->chrYaw = F(pos, 0x04);
        s->sprint = ctx ? ctx[0x1E4] : 0;
        s->mode = static_cast<BYTE*>(p3)[0x21D];
        if (BYTE* chr = LockTargetChr(p3)) {
            s->locked = 1;
            s->tgtX = F(chr, 0x1B0);
            s->tgtZ = F(chr, 0x1B8);
            float dx = s->tgtX - F(pos, 0x10), dz = s->tgtZ - F(pos, 0x18);
            s->tgtDist = sqrtf(dx * dx + dz * dz);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
    CamRightStick(&s->rsx, &s->rsy);
    s->dtMs = dt * 1000.f;
    s->spd = GroundSpeedRecent();
    return true;
}

// |change| per frame: camera yaw, pitch (deg), distance (m), FOV (deg if the game keeps radians), pivot height (m),
// rendered camera yaw (deg).
static void CamDeltas(const CamSample& a, const CamSample& b, float* d) {
    d[0] = fabsf(WrapPi(b.yaw - a.yaw)) * 57.29578f;
    d[1] = fabsf(b.pitch - a.pitch) * 57.29578f;
    d[2] = fabsf(b.dist - a.dist);
    d[3] = fabsf(b.fov - a.fov) * 57.29578f;
    d[4] = fabsf(b.pivY - a.pivY);
    d[5] = fabsf(WrapPi(b.curYaw - a.curYaw)) * 57.29578f;
}

static void CamWrite(int k, const CamSample& s) {
    if (!g_camFile) return;
    fprintf(g_camFile,
            "%d %+3d dt %4.1f m%u L%u s%u spd %5.2f chr %6.1f | yaw %6.1f pit %5.1f dist %5.2f fov %6.3f pivY %7.2f "
            "rot %7.3f %7.3f cr %7.3f wr %7.3f | cur %6.1f %5.1f fov %6.3f | tgt %7.2f %7.2f d %5.2f rs %5.2f %5.2f\n",
            g_camEvent, k, s.dtMs, s.mode, s.locked, s.sprint, s.spd, s.chrYaw * 57.29578f, s.yaw * 57.29578f,
            s.pitch * 57.29578f, s.dist, s.fov, s.pivY, s.rotA, s.rotB, s.camRot, s.wantRot, s.curYaw * 57.29578f,
            s.curPitch * 57.29578f, s.curFov, s.tgtX, s.tgtZ, s.tgtDist, s.rsx, s.rsy);
}

// 17.11 (player): running backward away from several Taurus Demons (no lock-on) the camera ends up inside their
// model; it seemed to try to pull away and still stay inside. The camera's Havok casts never hit a character (probe
// above), so this looks for any other reaction: while a live enemy is within kCamEnemyNear m (horizontal, from its
// root axis) of the rendered camera, one line per frame goes to cam_probe.log with the camera position, its actual
// distance to the player's pivot, ChrFollowCam CamDist (+0x184) / CamDistTarget (+0x188) and the enemy distance /
// height; the log gets one line on entering and leaving with the min / max of CamDist in between.
constexpr float kCamEnemyNear = 2.5f;
static bool g_camEnemyIn = false;
static DWORD g_camEnemyFrom = 0;
static int g_camEnemyFrames = 0;
static float g_camEnemyDistMin = 0.f, g_camEnemyDistMax = 0.f, g_camEnemyNearMin = 0.f;

static bool CamNearestEnemy(float cx, float cy, float cz, float* dh, float* dy, int* nNear, BYTE** who) {
    *dh = 1e9f, *dy = 0.f, *nNear = 0, *who = nullptr;
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        ULONG_PTR vtEnemy = reinterpret_cast<ULONG_PTR>(base) + kEnemyInsVtableRva;
        BYTE* w = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        if (!w) return false;
        int blocks = *reinterpret_cast<int*>(w + 0x28);
        BYTE* arr = *reinterpret_cast<BYTE**>(w + 0x30);
        if (blocks <= 0 || blocks > 64 || reinterpret_cast<ULONG_PTR>(arr) < 0x10000) return false;
        for (int b = 0; b < blocks; b++) {
            BYTE* blk = arr + b * 0xE8;
            int n = *reinterpret_cast<int*>(blk + 0x48);
            BYTE* ent = *reinterpret_cast<BYTE**>(blk + 0x50);
            if (n <= 0 || n > 2048 || reinterpret_cast<ULONG_PTR>(ent) < 0x10000) continue;
            for (int i = 0; i < n; i++) {
                BYTE* chr = *reinterpret_cast<BYTE**>(ent + i * 0x38);
                if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000) continue;
                __try {
                    if (*reinterpret_cast<ULONG_PTR*>(chr) != vtEnemy || *reinterpret_cast<int*>(chr + 0x3E8) <= 0) continue;
                    BYTE* pos = *reinterpret_cast<BYTE**>(*reinterpret_cast<BYTE**>(chr + 0x68) + 0x28);
                    float ex = *reinterpret_cast<float*>(pos + 0x10) - cx, ez = *reinterpret_cast<float*>(pos + 0x18) - cz;
                    float d = sqrtf(ex * ex + ez * ez);
                    if (d < kCamEnemyNear) ++*nNear;
                    if (d < *dh) *dh = d, *dy = cy - *reinterpret_cast<float*>(pos + 0x14), *who = chr;
                } __except (EXCEPTION_EXECUTE_HANDLER) {
                }
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
    return true;
}

static void CamEnemyTick(const CamSample& s) {
    BYTE* fol = CamChain(0x1C7A488, 0x60, 0x60);
    BYTE* cur = CamChain(0x1C6E188, 0x10, -1);
    if (!fol || !cur) return;
    float cx, cy, cz, camDist, camDistT, px, py, pz;
    __try {
        cx = *reinterpret_cast<float*>(cur + 0x40), cy = *reinterpret_cast<float*>(cur + 0x44);
        cz = *reinterpret_cast<float*>(cur + 0x48);
        camDist = *reinterpret_cast<float*>(fol + 0x184), camDistT = *reinterpret_cast<float*>(fol + 0x188);
        px = *reinterpret_cast<float*>(fol + 0x100), py = *reinterpret_cast<float*>(fol + 0x104);
        pz = *reinterpret_cast<float*>(fol + 0x108);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return;
    }
    float dh, dy;
    int nNear;
    BYTE* who;
    if (!CamNearestEnemy(cx, cy, cz, &dh, &dy, &nNear, &who)) return;
    float real = sqrtf((cx - px) * (cx - px) + (cy - py) * (cy - py) + (cz - pz) * (cz - pz));
    // 17.11 test 3: near the Taurus Demons the rendered camera (CamMan) was 1.7-3.2 m away from ChrFollowCam's own
    // position (+0x100; 0 everywhere else) with CamDist fixed at 3.80 and no cast hit. Logged also without an enemy
    // nearby whenever that offset is over 0.3 m, with the player's root so the direction (closer / farther / higher)
    // shows: horizontal distance player -> rendered camera and player -> follow camera, and both heights.
    float plx = 0.f, ply = 0.f, plz = 0.f;
    if (BYTE* pl = ChrPosData()) {
        __try {
            plx = *reinterpret_cast<float*>(pl + 0x10), ply = *reinterpret_cast<float*>(pl + 0x14);
            plz = *reinterpret_cast<float*>(pl + 0x18);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
        }
    }
    float hRen = sqrtf((cx - plx) * (cx - plx) + (cz - plz) * (cz - plz));
    float hFol = sqrtf((px - plx) * (px - plx) + (pz - plz) * (pz - plz));
    DWORD now = GetTickCount();
    bool in = dh < kCamEnemyNear || real > 0.3f;
    if (in && !g_camEnemyIn) {
        g_camEnemyIn = true, g_camEnemyFrom = now, g_camEnemyFrames = 0;
        g_camEnemyDistMin = g_camEnemyDistMax = camDist, g_camEnemyNearMin = dh;
        Log("[%7lu ms] camera near enemy: %.2f m from %p (camera %.2f m above its feet), CamDist %.2f target %.2f, "
            "camera offset from the follow cam %.2f m (rendered %.2f m from the player, follow cam %.2f m), lock %u, speed %.1f", now - g_t0, dh, who, dy, camDist, camDistT, real, hRen, hFol, s.locked, s.spd);
        if (!g_camFile) {
            char path[MAX_PATH];
            sprintf_s(path, "%scam_probe.log", g_dir);
            if (fopen_s(&g_camFile, path, "a") != 0) g_camFile = nullptr;
        }
        if (g_camFile) fprintf(g_camFile, "near enemy at %lu ms (%p)\n", now - g_t0, who);
    }
    if (in || g_camEnemyIn) {
        if (camDist < g_camEnemyDistMin) g_camEnemyDistMin = camDist;
        if (camDist > g_camEnemyDistMax) g_camEnemyDistMax = camDist;
        if (dh < g_camEnemyNearMin) g_camEnemyNearMin = dh;
        ++g_camEnemyFrames;
        if (g_camFile)
            fprintf(g_camFile, "  ne %+6lu dt %4.1f | cam %8.2f %7.2f %8.2f | CamDist %5.2f tgt %5.2f off %5.2f | "
                    "ren h %5.2f y %+5.2f fol h %5.2f y %+5.2f | enemy %5.2f dy %+5.2f n%d | yaw %6.1f pit %5.1f | L%u "
                    "spd %4.1f rs %5.2f %5.2f\n", now - g_camEnemyFrom, s.dtMs, cx, cy, cz, camDist, camDistT, real,
                    hRen, cy - ply, hFol, py - ply, dh, dy, nNear, s.curYaw * 57.29578f, s.curPitch * 57.29578f,
                    s.locked, s.spd, s.rsx, s.rsy);
    }
    if (!in && g_camEnemyIn) {
        g_camEnemyIn = false;
        Log("[%7lu ms] camera near enemy: left after %lu ms (%d frames), nearest %.2f m, CamDist %.2f..%.2f (now %.2f, "
            "target %.2f)", now - g_t0, now - g_camEnemyFrom, g_camEnemyFrames, g_camEnemyNearMin, g_camEnemyDistMin,
            g_camEnemyDistMax, camDist, camDistT);
        if (g_camFile) fflush(g_camFile);
    }
}

static void CamProbeTick(BYTE* ctx, float dt, void* p3) {
    if (!p3) return;
    CamSample s;
    if (!CamSampleNow(&s, dt, ctx, p3)) {
        g_camRingN = 0;
        g_camMode = g_camLocked = 0xFF;
        return;
    }
    CamEnemyTick(s);
    DWORD now = GetTickCount();
    if (s.locked) {
        float jump = g_camTgtHave ? sqrtf((s.tgtX - g_camTgtX) * (s.tgtX - g_camTgtX) + (s.tgtZ - g_camTgtZ) * (s.tgtZ - g_camTgtZ)) : 0.f;
        if (jump > kCamTgtJump)
            Log("[%7lu ms] lock target: point moved %.1f m in one frame (another target?), distance %.1f -> %.1f m, "
                "mode %u, sprint %u, speed %.1f, DLL state %d, right stick %.2f %.2f, cam yaw %.0f",
                now - g_t0, jump, g_camTgtDist, s.tgtDist, s.mode, s.sprint, s.spd, static_cast<int>(g_lsState), s.rsx,
                s.rsy, s.curYaw * 57.29578f);
        g_camTgtX = s.tgtX, g_camTgtZ = s.tgtZ, g_camTgtDist = s.tgtDist, g_camTgtHave = true;
    } else if (g_camTgtHave) {
        Log("[%7lu ms] lock target: lost at %.1f m (mode %u, sprint %u, speed %.1f, DLL state %d, right stick %.2f %.2f)",
            now - g_t0, g_camTgtDist, s.mode, s.sprint, s.spd, static_cast<int>(g_lsState), s.rsx, s.rsy);
        g_camTgtHave = false;
    }
    bool change = g_camMode != 0xFF && (s.mode != g_camMode || s.locked != g_camLocked);
    if (change && g_camPost == 0) {
        if (!g_camFile) {
            char path[MAX_PATH];
            sprintf_s(path, "%scam_probe.log", g_dir);
            if (fopen_s(&g_camFile, path, "a") != 0) g_camFile = nullptr;
            if (g_camFile) fprintf(g_camFile, "=== session (tick %lu) ===\n", now);
        }
        ++g_camEvent;
        if (g_camFile)
            fprintf(g_camFile, "event %d at %lu ms: lock %u->%u mode %u->%u\n", g_camEvent, now - g_t0, g_camLocked,
                    s.locked, g_camMode, s.mode);
        for (int v = 0; v < kCamVals; ++v) g_camMaxPre[v] = g_camMaxPost[v] = 0.f, g_camMaxAt[v] = 0;
        int first = (g_camRingI - g_camRingN + kCamPre) % kCamPre;
        float d[kCamVals];
        for (int i = 0; i < g_camRingN; ++i) {
            const CamSample& r = g_camRing[(first + i) % kCamPre];
            if (i > 0) {
                CamDeltas(g_camRing[(first + i - 1) % kCamPre], r, d);
                for (int v = 0; v < kCamVals; ++v) if (d[v] > g_camMaxPre[v]) g_camMaxPre[v] = d[v];
            }
            CamWrite(i - g_camRingN, r);
        }
        g_camStart = s;
        g_camPost = kCamPost + 1;
    } else if (change && g_camFile) {
        fprintf(g_camFile, "  another change: lock %u->%u mode %u->%u\n", g_camLocked, s.locked, g_camMode, s.mode);
    }
    if (g_camPost > 0) {
        int k = kCamPost + 1 - g_camPost;
        if (g_camRingN > 0) {
            float d[kCamVals];
            CamDeltas(g_camLast, s, d);
            for (int v = 0; v < kCamVals; ++v)
                if (d[v] > g_camMaxPost[v]) g_camMaxPost[v] = d[v], g_camMaxAt[v] = k;
        }
        CamWrite(k, s);
        if (--g_camPost == 0) {
            const CamSample& a = g_camStart;
            Log("[%7lu ms] cam probe #%d: mode %u sprint %u spd %.1f chr-cam %.0f | max/frame after (before): yaw %.1f@%d (%.1f) "
                "pit %.1f@%d (%.1f) dist %.2f@%d (%.2f) fov %.1f (%.1f) pivY %.2f (%.2f) | 1 s: yaw %.0f pit %.1f dist %.2f",
                now - g_t0, g_camEvent, a.mode, a.sprint, a.spd, WrapPi(a.chrYaw - a.yaw) * 57.29578f,
                g_camMaxPost[0], g_camMaxAt[0], g_camMaxPre[0], g_camMaxPost[1], g_camMaxAt[1], g_camMaxPre[1],
                g_camMaxPost[2], g_camMaxAt[2], g_camMaxPre[2], g_camMaxPost[3], g_camMaxPre[3], g_camMaxPost[4],
                g_camMaxPre[4], WrapPi(s.yaw - a.yaw) * 57.29578f, (s.pitch - a.pitch) * 57.29578f, s.dist - a.dist);
            if (g_camFile) fflush(g_camFile);
        }
    }
    g_camRing[g_camRingI] = s;
    g_camRingI = (g_camRingI + 1) % kCamPre;
    if (g_camRingN < kCamPre) ++g_camRingN;
    g_camLast = s;
    g_camMode = s.mode;
    g_camLocked = s.locked;
}
#endif

// Crash dump (diag builds): the log lives in a memory ring until F8, so a crash lost the history (pick-up test
// 2026-11-14: access violation at exe+0x21073B, FUN_1402106d0 = model bounds from the bone matrices). Installed at
// the first game frame (after the game's own setup), chained to the previous filter.
static LPTOP_LEVEL_EXCEPTION_FILTER g_prevCrashFilter = nullptr;
static LONG WINAPI CrashFilter(EXCEPTION_POINTERS* ep) {
    auto base = reinterpret_cast<ULONG_PTR>(GetModuleHandleA(nullptr));
    auto addr = reinterpret_cast<ULONG_PTR>(ep->ExceptionRecord->ExceptionAddress);
    Log("[%7lu ms] ===== CRASH: code %08lX at %p (exe+0x%llX) =====", GetTickCount() - g_t0,
        ep->ExceptionRecord->ExceptionCode, ep->ExceptionRecord->ExceptionAddress,
        static_cast<unsigned long long>(addr - base));
    LogAutoDump("crash", true);
    return g_prevCrashFilter ? g_prevCrashFilter(ep) : EXCEPTION_CONTINUE_SEARCH;
}

static void __fastcall InputDetour(void* ctx, float dt, void* p3) {
    if (!g_logToRing) {
        Log("pierwsza klatka gry: dalsze wpisy ida do bufora w pamieci, F8 zrzuca go do pliku");
        g_logToRing = true;
        if (kDiag) g_prevCrashFilter = SetUnhandledExceptionFilter(CrashFilter);
    }
    PollKeys();
    {   // os ruchu sprzed handlera (hooki osi aktualizuja g_axis w trakcie handlera - tu wartosc z poprzedniej klatki)
        float mag = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
        DWORD now = GetTickCount();
        if (mag < 0.5f) g_rollAxisSince = 0; else if (!g_rollAxisSince) g_rollAxisSince = now ? now : 1;
    }
    g_fakeRollPress = RollBufferPre(static_cast<BYTE*>(ctx), p3);
    g_inInputHandler = true;
    g_origInput(ctx, dt, p3);
    g_inInputHandler = false;
    g_fakeRollPress = false;
    __try {
        if (static_cast<BYTE*>(ctx)[0x1E4] == 1) { DWORD t = GetTickCount(); g_sprintSeenAt = t ? t : 1; }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (JumpCodeOn(1)) GroundSpeedSample();
    if (!g_origEstus) SuppressSprintWhileDrinking(static_cast<BYTE*>(ctx));
    LockSprintTick(static_cast<BYTE*>(ctx), dt, p3);
    TargetGuardTick();
#if ER_DIAG == 1
    CamProbeTick(static_cast<BYTE*>(ctx), dt, p3);
#endif
    g_playerChrCtrl = static_cast<BYTE*>(p3);
    LockOnSprintPostInput(static_cast<BYTE*>(ctx), dt, p3);
    LandInputQueueTick(static_cast<BYTE*>(ctx), dt);  // before OmniRoll: a released roll takes the stick of this frame
    OmniRollPostInput(static_cast<BYTE*>(ctx), dt, p3);
    RollBufferTick(static_cast<BYTE*>(ctx), dt, p3);
    if (!g_origJump) {
        InjectStandingJump(static_cast<BYTE*>(ctx), dt, p3);
        AirAttackBuffer(static_cast<BYTE*>(ctx));
    }
    FreeStaminaTick(static_cast<const BYTE*>(ctx), p3);
    BossPhasesTick(p3);
#if ER_DIAG == 1
    LocoProbeTick(p3);
#endif
    AttackSpeedTick(dt);
    PickupTick(p3);
    if (JumpCodeOn(1)) {
        AirControlTick(dt);
        AirMomentumTick(dt);
        LandRunTick(p3);
    }
    if (kDiag) { PhysProbeTick(); EnemyProbeTick(); AirProbeTick(); PoseProbeTick(); HangProbeTick(static_cast<const BYTE*>(ctx), p3); }
#if ER_DIAG == 1
    FallProbeTick();
#endif
#if ER_DIAG != 0
    if (g_debugPanelOn) dbgpanel::Tick(dt);
#endif
    enemytempo::Tick();
    if (JumpCodeOn(1)) AirAttackTick(dt);
    if (kDiag) {  // F8 = znacznik w logu (podzial testu na kroki)
        static bool f8 = false;
        static int marker = 0;
        bool down = (GetAsyncKeyState(VK_F8) & 0x8000) != 0;
        if (down && !f8) {
            LogDump();
            Log("[%7lu ms] ===== ZNACZNIK %d =====", GetTickCount() - g_t0, ++marker);
            g_physProbeAt = GetTickCount();  // 2.5 s zrzutu fizyki od znacznika (diagnoza zawieszenia postaci)
        }
        f8 = down;
    }
    if (kDevDiag) {  // developer A/B keys (not in the tester build)
        static bool f7 = false;  // F7 = rozped w spadaniu wl./wyl. (test A/B)
        bool down7 = (GetAsyncKeyState(VK_F7) & 0x8000) != 0;
        if (down7 && !f7) {
            g_momEnabled = !g_momEnabled;
            Log("[%7lu ms] ===== ROZPED W SPADANIU: %s =====", GetTickCount() - g_t0, g_momEnabled ? "WLACZONY" : "WYLACZONY");
        }
        f7 = down7;
        static bool f9 = false;  // F9 = EKSPERYMENT: wymuszony koniec animacji gracza na warstwach 7 i 23 (zawieszenie po uniku)
        bool down9 = (GetAsyncKeyState(VK_F9) & 0x8000) != 0;
        if (down9 && !f9) { ForceEndPlayerAnim(); g_physProbeAt = GetTickCount(); }
        f9 = down9;
        static bool f6 = false;  // F6 = bufor uniku wl./wyl. (test A/B)
        bool down6 = (GetAsyncKeyState(VK_F6) & 0x8000) != 0;
        if (down6 && !f6) {
            g_rollBufferOn = !g_rollBufferOn;
            Log("[%7lu ms] ===== BUFOR UNIKU: %s =====", GetTickCount() - g_t0, g_rollBufferOn ? "WLACZONY" : "WYLACZONY");
        }
        f6 = down6;
        static bool f5 = false;  // F5 = OmniRoll on/off (live A/B test)
        bool down5 = (GetAsyncKeyState(VK_F5) & 0x8000) != 0;
        if (down5 && !f5) {
            g_omniRollOn = !g_omniRollOn;
            if (!g_omniRollOn) { g_omniArmed = false; g_omniActive = false; }
            Log("[%7lu ms] ===== OMNIROLL: %s =====", GetTickCount() - g_t0, g_omniRollOn ? "WLACZONY" : "WYLACZONY");
        }
        f5 = down5;
    }
    if (JumpCodeOn(1)) CancelLandingRollIfIdle();
    auto flags = static_cast<BYTE*>(ctx) + 0x84;
    bool itemNow = flags[kItemFlag - 0x84] && !g_prevFlags[kItemFlag - 0x84];
    if (itemNow) {
        g_lastItemReq = GetTickCount();
        Log("[%7lu ms] zadanie uzycia przedmiotu (+0x92)", g_lastItemReq - g_t0);
    }
    char line[512];
    int len = 0;
    for (int i = 0; i < static_cast<int>(sizeof(g_prevFlags)); ++i) {
        if (flags[i] != g_prevFlags[i] && len < 440)
            len += sprintf_s(line + len, sizeof(line) - len, " +%03X:%u>%u", 0x84 + i, g_prevFlags[i], flags[i]);
    }
    if (kDiag && len) Log("[%7lu ms] ctx=%p%s", GetTickCount() - g_t0, ctx, line);
    memcpy(g_prevFlags, flags, sizeof(g_prevFlags));
}

// --- Sonda odtwarzania animacji (tylko odczyt) -------------------------------------------
// RVA 0x37A040 (punkt "animation-submit" z DSROmniRoll): (ctx, out, animId?, ...). Logujemy
// wywolania z ID 800-999 oraz wszystkie przez 400 ms po wstrzyknietym skoku - zeby potwierdzic,
// ktory argument to ID animacji i ze skok to 900, zanim zaczniemy go podmieniac.
using PlayAnimFn = void*(__fastcall*)(void* ctx, void* out, int a3, int a4, char a5, int a6, int a7);
static PlayAnimFn g_origPlayAnim = nullptr;

// Ladowanie bez inputu: gra przerywa animacje akcji wywolaniem PlayAnim(ctx, out, -1, warstwa, 0,
// a6, 0) dla warstw 7 i 23 (podpatrzone w logu przy przerwaniu ladowania kierunkiem). Dla skokow
// 901/902 robimy to samo, jesli gra sama nie przerwala animacji do kLandingCancelMs.
constexpr DWORD kLandingCancelMs = 950;  // skok z ER: wybicie ~0.85 s (JT27 Ignore Gravity), potem ladowanie
static void* g_jumpAnimCtx = nullptr;   // ctx PlayAnim z momentu podmiany skoku
static int g_jumpAnimArg6 = 0;          // a6 z wywolania skoku (bity float -1.0)
static bool g_jumpEnded = true;         // gra (lub my) zakonczyla animacje skoku
static int g_layerLogLeft = 800;        // limit logu wywolan na warstwach innych niz 7/23

static void TrackItemBreak(int animId, int layer);  // below, DrinkSlowWalk section
static void TrackPlayerMainAnim(int animId, int layer);  // above InputDetour, free stamina

// Diagnostyka: kazda para (animacja, warstwa) logowana przy pierwszym uzyciu - do mapowania animacji
// ruchu (chod/bieg/sprint), ktore w DSR nie maja root motion i nie da sie ich rozpoznac z danych.
static void LogFirstUse(int anim, int layer) {
    static std::vector<long long> seen;
    long long key = (static_cast<long long>(anim) << 8) | (layer & 0xFF);
    for (long long k : seen) if (k == key) return;
    if (seen.size() > 2000) return;
    seen.push_back(key);
    Log("[%7lu ms] NOWA animacja %d warstwa %d", GetTickCount() - g_t0, anim, layer);
}

// --- Czasy atakow z ER (predkosc odtwarzania) ------------------------------------------------
// Animacja i TAE zostaja z DSR; odcinkami przyspieszamy odtwarzanie (ChrAnimData+0xA8, sciezka
// z DSR-Gadget: PlayerIns+0x48 -> +0x18 -> +0xA8), zeby trafienie i okno kolejnego ataku wypadly
// w czasach ER. Tabela: tools/gen_attack_speed_table.py. Czas animacji liczymy sami (dt * predkosc).
#include "attack_speed_table.h"
// TEST widocznosci: >0 = stala predkosc dla wszystkich atakow z tabeli (0 = predkosci z tabeli).
constexpr float kAttackSpeedTest = 0.0f;
static const AttackSpeedRow* g_atk = nullptr;
static float g_atkTime = 0.f;
static bool g_atkSpeedSet = false;

// Offset PlayerIns -> ChrMapData: DSR-Gadget podaje 0x48 (w tej wersji exe daje smieci), OmniRoll
// uzywa 0x68. Sprawdzamy kandydatow i bierzemy pierwszego z wiarygodna predkoscia (0.05..5).
static float* AnimSpeedPtrVia(int mapOff, bool checkValue = true) {
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        auto worldChr = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        auto player = worldChr ? *reinterpret_cast<BYTE**>(worldChr + 0x68) : nullptr;
        auto map = player ? *reinterpret_cast<BYTE**>(player + mapOff) : nullptr;
        if (reinterpret_cast<ULONG_PTR>(map) < 0x10000) return nullptr;
        auto anim = *reinterpret_cast<BYTE**>(map + 0x18);
        if (reinterpret_cast<ULONG_PTR>(anim) < 0x10000) return nullptr;
        float v = *reinterpret_cast<float*>(anim + 0xA8);
        if (checkValue && !(v > 0.05f && v < 5.f)) return nullptr;
        return reinterpret_cast<float*>(anim + 0xA8);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return nullptr;
    }
}

static int g_animSpeedOff = 0;  // PlayerIns offset AnimSpeedPtr settled on
static float* AnimSpeedPtr() {
    int& chosen = g_animSpeedOff;
    if (chosen) return AnimSpeedPtrVia(chosen);
    for (int off : {0x68, 0x48, 0x28, 0x30, 0x38, 0x40, 0x50, 0x58, 0x60, 0x70}) {
        if (float* p = AnimSpeedPtrVia(off)) {
            chosen = off;
            Log("predkosc animacji: PlayerIns+0x%X -> +0x18 -> +0xA8 = %p (%.3f)", off, p, *p);
            return p;
        }
    }
    return nullptr;
}

static void SetAnimSpeed(float s) {
#if ER_DIAG != 0
    s *= g_dbgTimeScale;
#endif
    float* p = AnimSpeedPtr();
    if (!p) return;
    __try { *p = s; } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

static void AttackSpeedOnPlayAnim(int anim, int layer) {
    if (layer != 7) return;
    const AttackSpeedRow* row = nullptr;
    for (auto& r : kAttackSpeed) if (r.anim == anim) { row = &r; break; }
    if (!row && !g_atk) return;
    g_atk = row;
    g_atkTime = 0.f;
    if (!row && g_atkSpeedSet) { SetAnimSpeed(1.f); g_atkSpeedSet = false; }
}

static void AttackSpeedTick(float dt) {
    if (!g_atk) return;
    int seg = 0;
    while (seg < 3 && g_atkTime >= g_atk->knot[seg + 1]) ++seg;
    if (seg >= 3) {
        g_atk = nullptr;
        SetAnimSpeed(1.f);
        g_atkSpeedSet = false;
        return;
    }
    float s = kAttackSpeedTest > 0.f ? kAttackSpeedTest : g_atk->speed[seg];
    if (kDiag) {  // czy gra nadpisuje nasza wartosc miedzy klatkami
        static int lastSeg = -1;
        static const AttackSpeedRow* lastRow = nullptr;
        float* p = AnimSpeedPtr();
        float cur = -99.f;
        if (p) __try { cur = *p; } __except (EXCEPTION_EXECUTE_HANDLER) {}
        bool changed = seg != lastSeg || g_atk != lastRow || g_atkTime == 0.f;
        lastSeg = seg;
        lastRow = g_atk;
        if (changed)
            Log("[%7lu ms] predkosc: anim %d t=%.3f seg=%d ptr=%p przed=%.3f -> %.3f dt=%.4f", GetTickCount() - g_t0,
                g_atk->anim, g_atkTime, seg, p, cur, s, dt);
    }
    SetAnimSpeed(s);
    g_atkSpeedSet = true;
    g_atkTime += dt * s;
}

// --- Enemy attack probe (ER_DIAG only, read-only) ---------------------------------------------
// Boss tuning: distance and bearing between an enemy and the player while the enemy plays an attack
// (3000-3099, second set 13000-13099 on layer 7; the same forced by an event script on layer 10), sampled every
// kEnemyProbeStepMs until the attack ends. Owner of a PlayAnim ctx
// = *(ctx+0x10) (FUN_14037A040 makes its virtual calls through it); position data as for the player:
// owner+0x68 -> +0x28 (+0x04 yaw, +0x10/+0x14/+0x18 X/Y/Z). Not verified for enemies before this probe:
// the player's own ctx is compared with ChrPosData() once and the result is logged.
// Bearing = angle from the enemy's facing to the player (0 = straight ahead); which side is positive is
// not established yet.
// The tracked enemy is gone after a map change (bonfire warp, death), its ctx with it: the probe reads a remembered enemy only
// while EnemyListed() still finds it (crash 2026-12-15 on a warp in the middle of an enemy attack).
struct EnemyProbe { void* ctx; BYTE* chr; int anim; DWORD startAt, lastAt; float x0, z0; int layer; };
static EnemyProbe g_enemyProbe[4] = {};
constexpr DWORD kEnemyProbeStepMs = 100, kEnemyProbeMaxMs = 6000;

static BYTE* OwnerOfAnimCtx(void* ctx) {  // ctx must be live (inside its own PlayAnim call)
    __try {
        return *reinterpret_cast<BYTE**>(static_cast<BYTE*>(ctx) + 0x10);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return nullptr;
    }
}

static BYTE* PosDataOfChr(BYTE* chr) {
    __try {
        if (reinterpret_cast<ULONG_PTR>(chr) < 0x10000) return nullptr;
        auto map = *reinterpret_cast<BYTE**>(chr + 0x68);
        if (reinterpret_cast<ULONG_PTR>(map) < 0x10000) return nullptr;
        auto pos = *reinterpret_cast<BYTE**>(map + 0x28);
        return reinterpret_cast<ULONG_PTR>(pos) < 0x10000 ? nullptr : pos;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return nullptr;
    }
}

static int PlayerHpForProbe() {
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        auto worldChr = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        auto player = worldChr ? *reinterpret_cast<BYTE**>(worldChr + 0x68) : nullptr;
        return player ? *reinterpret_cast<int*>(player + 0x3E8) : -1;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return -1;
    }
}

// Returns false when the positions cannot be read (slot is then dropped by the caller).
static bool EnemyProbeLog(EnemyProbe& p, DWORD now, const char* tag) {
    BYTE* e = EnemyListed(p.chr) ? PosDataOfChr(p.chr) : nullptr;
    BYTE* pl = ChrPosData();
    if (!e || !pl || e == pl) return false;
    float ex, ey, ez, yaw, px, py, pz;
    __try {
        yaw = *reinterpret_cast<float*>(e + 0x04);
        ex = *reinterpret_cast<float*>(e + 0x10); ey = *reinterpret_cast<float*>(e + 0x14); ez = *reinterpret_cast<float*>(e + 0x18);
        px = *reinterpret_cast<float*>(pl + 0x10); py = *reinterpret_cast<float*>(pl + 0x14); pz = *reinterpret_cast<float*>(pl + 0x18);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
    if (!_finite(yaw) || !_finite(ex) || !_finite(ey) || !_finite(ez) || fabsf(ex) > 1e5f || fabsf(ez) > 1e5f || fabsf(yaw) > 100.f)
        return false;
    if (p.lastAt == 0) { p.x0 = ex; p.z0 = ez; }
    float dx = px - ex, dz = pz - ez;
    float fx = -sinf(yaw), fz = -cosf(yaw);  // forward, same convention as the player (PLAN section 3)
    float bearing = atan2f(fx * dz - fz * dx, fx * dx + fz * dz) * 57.29578f;
    float moved = sqrtf((ex - p.x0) * (ex - p.x0) + (ez - p.z0) * (ez - p.z0));
    Log("[%7lu ms] enemy %p anim %d +%4lu ms%s: dist %.2f m, bearing %+.0f deg, moved %.2f m, dy %+.2f, yaw %.2f, player hp %d",
        now - g_t0, p.ctx, p.anim, now - p.startAt, tag, sqrtf(dx * dx + dz * dz), bearing, moved, py - ey, yaw,
        PlayerHpForProbe());
    p.lastAt = now ? now : 1;
    return true;
}

static void EnemyProbeOnPlayAnim(void* ctx, int anim, int layer) {
    if ((layer != 7 && layer != 10) || !ctx) return;
    if (ctx == g_playerAnimCtx || ctx == g_rollCtx) {
        if (layer != 7) return;
        static bool checked = false;
        if (!checked && ctx == g_playerAnimCtx && ChrPosData()) {
            checked = true;
            Log("[%7lu ms] enemy probe: player ctx+0x10 path %s ChrPosData()", GetTickCount() - g_t0,
                PosDataOfChr(OwnerOfAnimCtx(ctx)) == ChrPosData() ? "matches" : "DOES NOT match");
        }
        return;
    }
    DWORD now = GetTickCount();
    EnemyProbe* slot = nullptr;
    for (auto& p : g_enemyProbe) if (p.ctx == ctx) slot = &p;
    if (slot && slot->layer != layer && anim < 0) return;
    if (slot) {  // any new request on its layer (also -1) ends the tracked attack
        EnemyProbeLog(*slot, now, " END");
        slot->ctx = nullptr;
    }
    if (anim < 3000 || anim > 13099 || anim % 10000 < 3000 || anim % 10000 > 3099) return;
    if (!slot) for (auto& p : g_enemyProbe) if (!p.ctx) { slot = &p; break; }
    if (!slot) return;
    *slot = {ctx, OwnerOfAnimCtx(ctx), anim, now, 0, 0.f, 0.f, layer};
    if (!EnemyProbeLog(*slot, now, " START")) slot->ctx = nullptr;
}

static void EnemyProbeTick() {
    DWORD now = GetTickCount();
    for (auto& p : g_enemyProbe) {
        if (!p.ctx) continue;
        if (now - p.startAt > kEnemyProbeMaxMs) { p.ctx = nullptr; continue; }
        if (now - p.lastAt >= kEnemyProbeStepMs && !EnemyProbeLog(p, now, "")) p.ctx = nullptr;
    }
}

// A hit while drinking: the patched ESD plays the item animation on the upper body (layers 6 / 18) and the
// game's damage reaction (2000-2099 on layers 11 / 26) does not end it - a knockdown then ran for 3 s with
// the torso still held by the drink pose (log 2026-11-13: 2026 at 175.06 s, layer 6 released at 178.02 s).
// Vanilla drinks on the full body, where the reaction replaces it. Here the item animation is ended by
// hand as soon as the reaction starts.
static int g_itemUpperAnim = -1;  // item animation the player currently has on layer 6
static int g_playerDmgAnim = -1;  // player's current layer-11 animation (hit reaction), for the hang probe
// Layer 11 also holds 6xxx animations (6000 / 6100 / 6151 / 6174 ..., a held weapon stance) that get no -1 request
// when they stop mattering: log 2026-12-04 kept 6174 from 405 s to the end of the session, and about 30% of all
// move-flag changes in the main log came with a 6xxx there. Counted as a hit they switched off the hang repair (V1
// and V2) and the pick-up flag restore for the rest of the session (F8 hang 04.12: silent drop not seen).
static bool PlayerHitReacting() { return g_playerDmgAnim != -1 && (g_playerDmgAnim < 6000 || g_playerDmgAnim > 6999); }
static void ItemUpperOnPlayAnim(void* ctx, void* out, int anim, int layer, char a5, int a6) {
    if (!g_playerAnimCtx || ctx != g_playerAnimCtx) return;
    if (layer == 6) { g_itemUpperAnim = IsItemWalkAnim(anim) ? anim : -1; return; }
    if (layer == 11) g_playerDmgAnim = anim;
    if (layer != 11 || anim < 2000 || anim > 2099 || g_itemUpperAnim < 0 || !g_itemHitCancelOn) return;
    Log("[%7lu ms] item: hit reaction %d during item anim %d - ending the upper-body animation",
        GetTickCount() - g_t0, anim, g_itemUpperAnim);
    g_itemUpperAnim = -1;
    DWORD now = GetTickCount();
    g_itemBrokenAt = now ? now : 1;  // slow walk off (DrinkActive)
    g_origPlayAnim(ctx, out, -1, 6, a5, a6, 1);
    g_origPlayAnim(ctx, out, -1, 18, a5, a6, 0);
}

// --- Pick-up while moving ([Items] PickupWhileMoving, test, default 0) ------------------------------
// The ground pick-up 7520 (and its variants 7521 / 7522) runs on layers 10/25 (event layer, the whole body,
// movement locked until its cancel windows at 1.27 s; log 2026-11-13: key E -> 7520, move flag down, -1 after
// 1.27 s). As in Elden Ring the player keeps walking: the request is played as the walkable copy ID+5
// (tools/apply_fast_pickup.py --walk-clone 5: JT37 movement possible, no turning lock / i-frames / ignore gravity)
// on the upper-body layers 5/17, like the walking Estus. Nothing then plays on 10/25. The copy is ended when the
// game ends the pick-up (but not before kPickupMinMs), when the player attacks / rolls (layer 7) or is hit
// (layer 11), at the latest after kPickupMaxMs (an upper-body layer otherwise keeps its last pose).
// CORRECTION 2026-11-14: the first version redirected 7410-7412, which are the fog wall (7411 / 7412 turn the
// player to face it, 7410 walks through it with 2.19 m of root motion): with the switch on, fog walls were walked
// "through" on the upper body only (player test: glitched through the Artorias fog, crash later in that session).
constexpr int kPickupFirst = 7520, kPickupLast = 7522, kPickupWalkOffset = 5;
constexpr DWORD kPickupMinMs = 900, kPickupMaxMs = 2300;
static bool g_pickupOnUpper = false;
static DWORD g_pickupAt = 0, g_pickupEndAt = 0;
static void* g_pickupCtx = nullptr;
static void* g_pickupOut = nullptr;
static char g_pickupA5 = 0;
static int g_pickupA6 = 0;

static void PickupEndUpper(const char* why) {
    if (!g_pickupOnUpper || !g_origPlayAnim) return;
    g_pickupOnUpper = false;
    g_pickupEndAt = 0;
    unsigned long long out[2] = {};
    g_origPlayAnim(g_pickupCtx, out, -1, 5, g_pickupA5, g_pickupA6, 2);
    g_origPlayAnim(g_pickupCtx, out, -1, 17, g_pickupA5, g_pickupA6, 0);
    Log("[%7lu ms] pickup: upper-body copy ended after %lu ms (%s)", GetTickCount() - g_t0, GetTickCount() - g_pickupAt, why);
}

// The only pick-up test with the switch on ended in a crash, so its log was lost: every pick-up writes the log
// to the file 3 s later by itself (ER_DIAG builds), no F8 needed.
static DWORD g_pickupDumpAt = 0;

// FIX 2026-11-14 (player report: loot picked up while sprinting could not be picked up at all, log 17:0x):
// after a redirected pick-up the action controller's flag word ActionCtrl+0x1DC stays 0 - the pick-up state
// never sees its layer 10 animation end, so the free-movement bit 0x100000 does not come back (18 s in the log,
// until an Estus, a roll, a hit or the hang repair). The player can still walk, but every later pick-up is ended
// by the game in the same frame without entering the pick-up state, so the item stays on the ground; once the bit
// was back (hang repair / another animation), the next pick-up worked again. Same log, other session: the stuck
// word also froze the player after a pick-up (hang repair at 63 ms). When the game has ended the pick-up and the
// upper-body copy is over, the bit is set back as the hang repair does - only if the word is exactly 0 (stuck
// pick-up state) and nothing else owns the body (no layer 7 / hit / item animation, no other layer 10 request
// such as the fog wall since the pick-up began).
// FIX 2026-11-15 (player test: one loot pick-up failed, log ZNACZNIK 1): the bit came back only when the upper-body
// copy ended, 0.9 s after the press. Presses inside that window found the word still 0 and were ended by the game in
// the same frame without picking anything up; each of them also restarted the copy, so pressing again and again kept
// the item on the ground (three presses in 0.5 s, loot of an enemy that had just fallen). The bit is now given back
// kPickupFlagDelayMs after the game ended the pick-up; the upper-body copy keeps playing.
static bool g_pickupGameEnded = false;  // the game ended the current redirected pick-up (layer 10 -1)
static DWORD g_pickupGameEndedAt = 0;
constexpr DWORD kPickupFlagDelayMs = 100;
static bool g_pickupForeign = false;    // another layer 10/25 request since the pick-up began: leave the flag alone

static void PickupRestoreMoveFlag(void* p3) {
    bool ended = g_pickupGameEnded;
    g_pickupGameEnded = false;  // one attempt per pick-up
    if (!ended || g_pickupForeign || g_mainAnim != -1 || PlayerHitReacting() || g_itemUpperAnim != -1 || !p3) return;
    __try {
        BYTE* action = *reinterpret_cast<BYTE**>(static_cast<BYTE*>(p3) + 0x48);
        if (reinterpret_cast<ULONG_PTR>(action) < 0x10000) return;
        DWORD* word = reinterpret_cast<DWORD*>(action + 0x1DC);
        if (*word != 0) return;
        *word = 0x100000;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return;
    }
    Log("[%7lu ms] pickup: move flag ActionCtrl+0x1DC 00000000 -> 00100000 (pick-up state left, %lu ms after the game ended it)",
        GetTickCount() - g_t0, GetTickCount() - g_pickupGameEndedAt);
}

static void PickupTick(void* p3) {
    if (g_pickupDumpAt && GetTickCount() >= g_pickupDumpAt) {
        g_pickupDumpAt = 0;
        LogAutoDump("pickup", true);
    }
    DWORD now = GetTickCount();
    if (g_pickupGameEnded && now - g_pickupGameEndedAt >= kPickupFlagDelayMs) PickupRestoreMoveFlag(p3);
    if (!g_pickupOnUpper) return;
    if (g_pickupEndAt && now >= g_pickupEndAt) {
        PickupEndUpper("game ended the pick-up");
        PickupRestoreMoveFlag(p3);
    } else if (now - g_pickupAt >= kPickupMaxMs) {
        PickupEndUpper("time limit");
        PickupRestoreMoveFlag(p3);
    }
}

// Returns true when the request was replaced (the caller returns without playing the original).
static bool PickupOnPlayAnim(void* ctx, void* out, int a3, int a4, char a5, int a6, void** ret) {
    bool player = ctx == g_playerAnimCtx || ctx == g_rollCtx;
    bool pickup = a3 >= kPickupFirst && a3 <= kPickupLast && (a4 == 10 || a4 == 25);
    if (pickup && a4 == 10) {
        Log("[%7lu ms] pickup: anim %d layer %d (ctx %p, player %d, switch %d)", GetTickCount() - g_t0, a3, a4, ctx,
            player ? 1 : 0, g_pickupMoveOn ? 1 : 0);
        if (kDiag) { DWORD t = GetTickCount() + 3000; g_pickupDumpAt = t ? t : 1; }
    }
    if (!g_pickupMoveOn || !player) return false;
    DWORD now = GetTickCount();
    if (pickup) {
        int upper = a4 == 10 ? 5 : 17;
        if (a4 == 10) {
            g_pickupOnUpper = true;
            g_pickupAt = now ? now : 1;
            g_pickupEndAt = 0;
            g_pickupGameEnded = false;
            g_pickupForeign = false;
            g_pickupCtx = ctx;
            g_pickupOut = out;
            g_pickupA5 = a5;
            g_pickupA6 = a6;
        }
        *ret = g_origPlayAnim(ctx, out, a3 + kPickupWalkOffset, upper, a5, a6, upper == 5 ? 2 : 0);
        if (a4 == 10)
            Log("[%7lu ms] pickup: %d on layers 10/25 -> %d on the upper body 5/17", now - g_t0, a3, a3 + kPickupWalkOffset);
        return true;
    }
    if (!g_pickupOnUpper) return false;
    if (a3 >= 0 && (a4 == 10 || a4 == 25)) g_pickupForeign = true;  // fog wall / event animation took the body
    if (a3 == -1 && a4 == 10) {  // the game ends the pick-up: keep the copy at least kPickupMinMs
        DWORD due = g_pickupAt + kPickupMinMs;
        g_pickupEndAt = now >= due ? now : due;
        g_pickupGameEnded = true;
        g_pickupGameEndedAt = now;
        Log("[%7lu ms] pickup: game ended the pick-up after %lu ms", now - g_t0, now - g_pickupAt);
    } else if (a3 >= 0 && (a4 == 7 || a4 == 11)) {
        PickupEndUpper(a4 == 7 ? "new action" : "hit");
    } else if (a3 >= 0 && a4 == 5) {
        g_pickupOnUpper = false;  // something else took the upper body (item, guard)
    }
    return false;
}

// Estus stages on the upper body (layers 6/18): the patched ESD ends a stage with -1 and starts the next one in
// the same frame (7585 -> 7586 -> 7587, 7585 -> 7588). The new stage then blends in from the layer below for the
// TAE blend time, and with the drink clips that hide the weapon (R_Weapon scale 0, tools/er_player_port.py
// --hide-weapon) the weapon of the walking pose shows through for that time (player test 2026-11-14: "miga w
// polowie"). The ER clips are continuous between stages, so the blend of the following stages is shortened here
// through the layer record (+0x28, see the jump attack section).
static void DrinkStageAfterPlayAnim(void* ctx, int anim, int layer) {
    if (g_drinkStageBlendMs < 0 || (layer != 6 && layer != 18) || (anim != 7586 && anim != 7587 && anim != 7588)) return;
    if (ctx != g_playerAnimCtx) return;
    if (BYTE* rec = AnimLayerRecord(ctx, layer)) __try {
        float* blend = reinterpret_cast<float*>(rec + 0x28);
        if (layer == 6)
            Log("[%7lu ms] drink: stage %d blend %.3f -> %.3f s", GetTickCount() - g_t0, anim, *blend, g_drinkStageBlendMs / 1000.f);
        *blend = g_drinkStageBlendMs / 1000.f;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

#include "map_signals.h"

static void* __fastcall PlayAnimDetour(void* ctx, void* out, int a3, int a4, char a5, int a6, int a7) {
    {
        void* ret = nullptr;
        if (PickupOnPlayAnim(ctx, out, a3, a4, a5, a6, &ret)) return ret;
    }
    // PlayAnim runs for every character (enemies, bosses, co-op phantoms). The player's jump, jump attack and attack
    // speed state below must only react to the local player's requests: an enemy's layer-7 animation used to end the
    // player's jump air mode and the attack speed-up (Gemini code review #1, 10.12: 18 of 37 air mode ends, 553 of
    // 1286 attack speed-ups in the dev logs).
    const bool isPlayer = ctx && (ctx == g_playerAnimCtx || ctx == g_rollCtx);
    if (isPlayer) mapsignals::OnAnim(a3);
    bool keepLanding = JumpCodeOn(2) && isPlayer && (LandRunOnPlayAnim(ctx, a3, a4) | LandStandOnPlayAnim(ctx, a3, a4));
    if (kDiag && a3 >= 0) LogFirstUse(a3, a4);
    if (kDiag) { EnemyProbeOnPlayAnim(ctx, a3, a4); AirProbeOnPlayAnim(ctx, a3, a4, isPlayer); }
    BossPhasesOnPlayAnim(ctx, a3, a4);
    if (!g_origEstus) ItemUpperOnPlayAnim(ctx, out, a3, a4, a5, a6);
    // Diagnostyka: kazde zlecenie na warstwie glownej (takze koniec animacji, a3 = -1), z ctx - gracz ma ten sam ctx co skok.
    if (kDiag && (a4 == 7 || a4 == 23))
        Log("[%7lu ms] L%d ctx=%p anim=%d a5=%d a6=%d a7=%d%s", GetTickCount() - g_t0, a4, ctx, a3, a5, a6, a7,
            isPlayer ? " (gracz)" : "");
    if (JumpCodeOn(2) && isPlayer) {
        if (AirAttackKeepLanding(a3, a4)) keepLanding = true;
        else a3 = AirAttackSubstitute(ctx, a3, a4, a6);
    }
    a3 = OmniRollOnPlayAnim(ctx, a3, a4, a6);
    if (!g_origAtkSpeed && isPlayer) AttackSpeedOnPlayAnim(a3, a4);
    if (kDiag && g_lockSprintFreeOn && a4 == 8 && (g_lsState != kLsIdle || (g_lsIdleAt && GetTickCount() - g_lsIdleAt < 1500)))
        Log("[%7lu ms] lock-on sprint: locomotion clip %d (%s)", GetTickCount() - g_t0, a3, LsName(g_lsState));
    LsLogTurnClip(ctx, a3, a4);
    // W-111 (2026-12-19): the game's fall loop 1550 (layers 8 / 24) is DSR's own clip again, because it matches the
    // landings after a ledge drop; after this DLL's jump the ER flight loop under 1551 (tools/split_fall_loop.py) plays
    // instead, because only it matches the end of the ER jump clips. The game asks for 1550 ~50-140 ms before every
    // touchdown of a jump and when a long flight outlasts the jump clip.
    if (JumpCodeOn(2) && isPlayer && a3 == kFallAnimGame && (a4 == 8 || a4 == 24) && InDllJumpFlight() && !g_fallLoopBack) {
        if (kDiag && a4 == 8) Log("[%7lu ms] fall: %d -> %d after the jump", GetTickCount() - g_t0, a3, kFallAnimAfterJump);
        a3 = kFallAnimAfterJump;
        if (a4 == 8) { g_fallLoopCtx = ctx; g_fallLoopA6 = a6; DWORD t = GetTickCount(); g_fallLoopAt = t ? t : 1; }
    } else if (isPlayer && a4 == 8) {
        g_fallLoopAt = 0;  // the game moved layer 8 on (touchdown -1, its landing, locomotion)
    }
    // Pomiar spadania/ladowania: skok 900-999 i podejrzane spadanie/ladowanie DSR 1500-1699, kazda warstwa.
    if (kDiag && ((a3 >= 900 && a3 < 1000) || (a3 >= 1500 && a3 < 1700)))
        Log("[%7lu ms] SPADEK anim %d warstwa %d", GetTickCount() - g_t0, a3, a4);
    // Pomiar atakow: kazde zlecenie animacji ataku (grupa broni 20-49, ID 3000-5999) na warstwie glownej.
    if (kDiag && a4 == 7 && a3 >= 200000 && a3 < 500000 && a3 % 10000 >= 3000 && a3 % 10000 < 6000)
        Log("[%7lu ms] ATAK %d", GetTickCount() - g_t0, a3);
    if (isPlayer) {
        if (!g_origEstus) TrackItemBreak(a3, a4);
        TrackPlayerMainAnim(a3, a4);
    }
    DWORD sinceJump = g_lastJumpInject ? GetTickCount() - g_lastJumpInject : ~0ul;
    bool afterJump = sinceJump < 400;
    if (a3 == -1 && ctx == g_jumpAnimCtx) g_jumpEnded = true;
    if (isPlayer && a4 == 7 && a3 >= 0) g_jumpDirHold = false;  // a new body animation ends the last jump's facing hold
    if (JumpCodeOn(2) && isPlayer && afterJump && a3 == kJumpAnimVanilla && g_jumpVariant != kJumpAnimVanilla) {
        if (a4 == 7 && g_jumpVariant != kJumpAnimStanding) g_jumpVariant = JumpDirStart();  // layer 23 follows with the same clip
        g_jumpAnimCtx = ctx;
        g_jumpAnimArg6 = a6;
        g_jumpEnded = false;
        Log("[%7lu ms] skok: animacja %d -> %d (warstwa %d)", GetTickCount() - g_t0, a3, g_jumpVariant, a4);
        a3 = g_jumpVariant;
    } else if (kDiag && a4 != 7 && a4 != 23 && g_layerLogLeft-- > 0) {
        // Warstwy inne niz glowne 7/23 - szukamy, jak gra odtwarza animacje gornej czesci ciala
        // (tarcza w marszu). Limit 800 wpisow.
        Log("[%7lu ms] PlayAnim warstwa %d: a3=%d a5=%d a6=%d a7=%d", GetTickCount() - g_t0, a4, a3, a5, a6, a7);
    } else if (kDiag && g_lastItemReq && GetTickCount() - g_lastItemReq < 3000) {
        Log("[%7lu ms] PlayAnim item +%4lums ctx=%p a3=%d a4=%d a5=%d a6=%d a7=%d", GetTickCount() - g_t0,
            GetTickCount() - g_lastItemReq, ctx, a3, a4, a5, a6, a7);
    } else if (kDiag && (sinceJump < 1500 || (a3 >= 800 && a3 < 1000))) {
        // 1.5 s po skoku: wszystkie wywolania - zeby zobaczyc, czym gra przerywa ladowanie.
        Log("[%7lu ms] PlayAnim +%4lums ctx=%p a3=%d a4=%d a5=%d a6=%d a7=%d", GetTickCount() - g_t0,
            sinceJump, ctx, a3, a4, a5, a6, a7);
    }
    if (JumpCodeOn(2) && isPlayer) {
        if (a4 == 7 && IsJumpAnim(a3)) { g_momCtx = ctx; g_momA6 = a6; }
        if (a4 == 7 && a3 == kJumpAnimVanilla) JumpDirStartSprint();
        AirControlOnPlayAnim(a3, a4);
    }
    if (keepLanding && a3 == -1 && out) {
        // The game's end of layer 7/23 right at the landing is not passed on (LandRunOnPlayAnim, AirAttackKeepLanding). The caller gets the
        // handle the game would return for it: FUN_14037a040 -> FUN_140439c90 write {anim, layer} and return `out`
        // (the ESD keeps it at ActionCtrl+0x80), the same as after the game's own end of the jump clip in the air.
        __try {
            auto h = static_cast<int*>(out);
            h[0] = a3;
            h[1] = a4;
            return out;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
    void* ret = g_origPlayAnim(ctx, out, a3, a4, a5, a6, a7);
    if (JumpCodeOn(2) && isPlayer) AirAttackAfterPlayAnim(a3, a4);
    if (!g_origEstus) DrinkStageAfterPlayAnim(ctx, a3, a4);
    return ret;
}

// --- Sterowanie w locie (ER-inspired; drift speeds tuned by test, not measured in ER) -------
// Skok DSR to animacja z ruchem w srodku - bez sterowania. W TAE skokow zdjeta blokada obrotu
// (postac obraca sie do galki), a tu dosuwamy pozycje w kierunku patrzenia proporcjonalnie do
// wychylenia galki, od oderwania (~0.33 s) do konca skoku. Pozycja: PlayerIns+0x68 -> +0x28 (ChrPosData,
// DSR-Gadget): +0x4 kat, +0x10/+0x18 X/Z.
constexpr DWORD kAirFromMs = 330, kAirToMs = 950;
constexpr float kAirDriftStand = 2.0f;  // m/s, standing jump (tuned by test; ER recording a002_202010 median 1.62 m/s, n=12)
constexpr float kAirDriftMoving = 0.8f; // m/s, moving jumps (tuned by test, not measured in ER)
static DWORD g_airJumpAt = 0;
static float g_airY0 = 0.f;            // wysokosc w chwili skoku
static bool g_jumpLanded = false;       // wykryte ladowanie (konczy skok bez czekania na kLandingCancelMs)
constexpr DWORD kLandCheckFromMs = 500;
static float g_airDrift = 0.f;
static BYTE* ChrPosData() {
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        auto worldChr = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        auto player = worldChr ? *reinterpret_cast<BYTE**>(worldChr + 0x68) : nullptr;
        auto map = player ? *reinterpret_cast<BYTE**>(player + 0x68) : nullptr;
        auto pos = map ? *reinterpret_cast<BYTE**>(map + 0x28) : nullptr;
        return reinterpret_cast<ULONG_PTR>(pos) < 0x10000 ? nullptr : pos;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return nullptr;
    }
}

// Przysiad przy wybiciu: w ER root schodzi ~0.3 m w dol; w DSR ziemia blokuje i model wisi nad
// podlozem. Na czas przysiadu wylaczamy kolizje z mapa (ChrMapData+0x104, bit 0x10 DisableMapHit,
// DSR-Gadget); grawitacja jest wtedy wylaczona przez JT27 w TAE skoku.
constexpr DWORD kDipEndMs = 350;
static bool g_mapHitOff = false;

// --- Air mode for the ER jump ([Jump] AirMode, default 1, since 0.5.8) ----------------------------------------------
// The ER jump is a ground animation with gravity off (JT27): FUN_1402bb150 then forces "on ground" (+0x32 = 1) every
// step and, with +0x6D = 0, FUN_1402bc4d0 moves the character with the ground walker FUN_1402bc650: step up, move,
// then FUN_1402bcb00 looks for the floor below and snaps the character onto it. When a wall or a ledge stopped the
// rise 0.5-0.9 m up, the floor was in reach and the character was pulled down within 30-80 ms although the clip still
// moved it up (player test 2026-11-23 with WallClip=0, log: y -79.56 -> -80.11 at vy +7.8). +0x6D is written every
// step by FUN_1402bb020 (RVA 0x2BB020) from its 4th argument; 1 selects the air integration FUN_1402bc9b0 (plain
// Havok contacts, no snapping), so a wall just stops the character and a ledge within the jump height is cleared.
// The hook passes 1 for the player from the jump start until the gravity-off window of the clip ends (+0x1F2 = 0).
constexpr DWORD kJumpAirMinMs = 120;   // +0x1F2 is set a frame or two after the jump start
constexpr DWORD kJumpAirMaxMs = 1500;  // fail-safe
static bool g_jumpAirHooked = false;
static bool g_jumpAir = false;         // window open (from AirControlOnPlayAnim)
static DWORD g_jumpAirAt = 0;
static float g_jumpAirDt = 0.f;        // player's physics step dt (PhysPrepDetour), read by JumpWallDescent

// Wall descent in air mode (player test 2026-11-23, log 127.1 s): during the clip the velocity is the root motion. A
// forward jump into a wall kept pushing ~4.5 m/s into it after the peak, the contact propped the character up and the
// clip's small descent (-0.1 .. -3.5 m/s) was solved away: vy = 0.00 from 0.50 to 0.67 s, then the fall started from
// rest with plain gravity (landing at 1.22 s instead of 0.92 s; the same jump in place landed at 0.94 s).
// v1 (2026-11-23) replaced the horizontal motion by the measured slide and sent the full root motion every 4th step to
// see whether the wall was still there; each such step propped the character again (test 2026-11-29: vy -1.5 instead
// of -3.5 at the hand-over when it fell just before it, more often at an angle and in corners).
// v2: from kJumpWallFromMs on, a step that lost at least kJumpWallLoss of the horizontal speed it was given, along the
// push, gives the wall's direction n = (given - moved) / |given - moved|; from then on until the window ends only the
// part of the root motion going into the wall is removed (the slide along it and the way back stay). A second wall
// (the projected motion is blocked as well) = corner: no horizontal motion. The air-control drift is cut the same way.
constexpr DWORD kJumpWallFromMs = 400;      // the crouch also moves down (vy -4 m/s at +31 ms) and the root motion is
                                            // ahead of the position for the first steps (false "blocked" at +31 ms)
constexpr float kJumpWallLoss = 0.3f;       // share of the given horizontal speed lost against the wall
constexpr float kJumpWallMinLoss = 1.2f;    // m/s; the air drift (0.8 m/s) never reaches it
constexpr float kJumpWallMinSpeed = 1.0f;   // m/s of horizontal root motion before "blocked" is judged
struct JumpWallState {
    DWORD jumpAt = 0;
    bool have = false;
    int mode = 0;          // 0 free, 1 along a wall (n), 2 corner
    float pos[3] = {};     // position before the previous step
    float sent[2] = {};    // horizontal velocity sent for the previous step
    float sentVy = 0.f;    // vertical velocity sent with it
    float dt = 0.f;        // previous step's dt
    float n[2] = {};       // horizontal direction into the wall
};
static JumpWallState g_jw;

static void SetMapHit(bool enabled) {
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        auto worldChr = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        auto player = worldChr ? *reinterpret_cast<BYTE**>(worldChr + 0x68) : nullptr;
        auto map = player ? *reinterpret_cast<BYTE**>(player + 0x68) : nullptr;
        if (reinterpret_cast<ULONG_PTR>(map) < 0x10000) return;
        auto flags = reinterpret_cast<DWORD*>(map + 0x104);
        if (enabled) *flags &= ~0x10u; else *flags |= 0x10u;
        g_mapHitOff = !enabled;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

// --- Ground speed before a jump ([Jump] FallSpeedFromGround, test 2026-11-15) ----------------------------
// Player test 2026-11-14: after a sprint jump the model slides briefly without stepping, after a run jump it slows
// down. Log (tools/jump_landing_stats.py): the fall momentum taken over from the last flight frame plus the stick
// drift was 8.2 m/s for RUN jumps too (the ER jump clip carries ~7 m/s forward whatever the speed before), so the
// character landed at twice the running speed, slid ~0.3 s and was then braked by the game to ~1.5 m/s before
// running again. The horizontal speed on the ground is sampled every frame (position change over ~150 ms); with
// the switch on the fall momentum is capped to that speed (x kFallSpeedMargin, at least the standing-jump drift).
constexpr float kFallSpeedMargin = 1.10f;
static float g_jumpGroundSpeed = -1.f;      // ground speed when the jump was requested (-1 = unknown)
static DWORD g_gsT[16] = {};
static float g_gsX[16] = {}, g_gsZ[16] = {};
static int g_gsI = 0;

static void GroundSpeedSample() {
    BYTE* p = ChrPosData();
    if (!p) return;
    __try {
        if (!p[0x32]) return;  // only on the ground
        DWORD t = GetTickCount();
        g_gsI = (g_gsI + 1) % 16;
        g_gsT[g_gsI] = t ? t : 1;
        g_gsX[g_gsI] = *reinterpret_cast<float*>(p + 0x10);
        g_gsZ[g_gsI] = *reinterpret_cast<float*>(p + 0x18);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

static float GroundSpeedRecent() {
    DWORD now = g_gsT[g_gsI];
    if (!now || GetTickCount() - now > 100) return -1.f;  // no fresh ground sample (already airborne, menu)
    for (int k = 1; k < 16; ++k) {
        int j = (g_gsI - k + 16) % 16;
        if (!g_gsT[j]) break;
        DWORD dt = now - g_gsT[j];
        if (dt >= 150) {
            if (dt > 400) break;
            return sqrtf((g_gsX[g_gsI] - g_gsX[j]) * (g_gsX[g_gsI] - g_gsX[j]) +
                         (g_gsZ[g_gsI] - g_gsZ[j]) * (g_gsZ[g_gsI] - g_gsZ[j])) / (dt / 1000.f);
        }
    }
    return -1.f;
}

static void AirControlOnPlayAnim(int anim, int layer) {
    if (layer != 7) return;
    if (IsJumpAnim(anim)) {
        g_jumpTravelOff = JumpDirAngle(JumpDirOf(anim));
        g_jumpDirHeld = g_jumpDirHold;
        // W-116: the 150-400 ms average lags while the run spins up (jump 0.3 s after starting to run: 1.85 m/s while the
        // proxy already moved at 4.15), so the landing counted as a walking jump and the 909 standing landing stopped
        // the character to 0.3 m/s with the stick held. ER picks the run landing by the current move level
        // (c0000.hks: MoveSpeedLevel > 0.6 -> W_Jump_Land_To_Run), so the current speed counts too.
        g_jumpGroundSpeed = (std::max)(GroundSpeedRecent(), LandRunSpeed());
        g_airJumpAt = GetTickCount();
        g_physProbeAt = g_airJumpAt;
        g_airDrift = anim == 901 ? kAirDriftStand : kAirDriftMoving;
        g_jumpLanded = false;
        AirMomentumStart(anim);
        if (BYTE* p = ChrPosData()) __try { g_airY0 = *reinterpret_cast<float*>(p + 0x14); } __except (EXCEPTION_EXECUTE_HANDLER) {}
        // [Jump] WallClip=1: map collision off for the crouch (the ER root dips ~0.3 m, the DSR ground would hold the
        // model above it), which lets a jump started at a wall pass walls, closed doors and boss fog (player skips).
        // 0 (default since 0.5.8): collision stays on.
        if (g_jumpWallClip) SetMapHit(false);
        if (g_jumpAirHooked) {
            g_jumpAir = true;
            g_jumpAirAt = GetTickCount();
            if (kDiag) {
                g_jumpGroundFollow = GetPrivateProfileIntA("Jump", "GroundFollow", 1, g_iniFile) != 0;
                Log("[%7lu ms] jump air mode: on (anim %d, y %.2f)", g_jumpAirAt - g_t0, anim, g_airY0);
                g_landInputQueue = GetPrivateProfileIntA("Jump", "LandInputQueue", 1, g_iniFile) != 0;
                Log("[%7lu ms] jump ground follow: %d, land input queue: %d", g_jumpAirAt - g_t0, g_jumpGroundFollow ? 1 : 0,
                    g_landInputQueue ? 1 : 0);
            }
        }
    } else {
        AirMomentumOnOtherAnim();  // koniec animacji skoku albo inna akcja (atak z wyskoku)
        if (anim >= 0) {
            g_airJumpAt = 0;
            if (g_mapHitOff) SetMapHit(true);
            if (g_jumpAir) {
                g_jumpAir = false;
                if (kDiag) Log("[%7lu ms] jump air mode: off (anim %d after %lu ms)", GetTickCount() - g_t0, anim,
                               GetTickCount() - g_jumpAirAt);
            }
        }
    }
}

// --- Ataki z wyskoku (ER) ----------------------------------------------------------------------
// W skokach 900-902 okno ataku prawa reka jest otwarte od 0.25 s, a klawisz przyjmowany od poczatku
// skoku (tools/open_air_attack.py), wiec gra sama wybiera atak broni. W locie podmieniamy go na zamach
// z ER (tools/add_jump_attacks.py): R1 / atak z biegu -> GG3700 (1H) / GG4700 (2H), R2 -> GG3710 /
// GG4710. Warstwa 23 dostaje to samo co warstwa 7 (to samo zlecenie, chwile pozniej).
// v2 (2026-11-12), jak w ER:
//   - zamach nie ma wlasnego ruchu: od chwili ataku postac leci balistycznie (AirMomentumTick) z
//     wektorem z ostatniej klatki skoku; pion ograniczony tak, zeby szczyt wypadl jak w zwyklym skoku;
//   - w chwili ladowania zamach przechodzi w animacje ladowania z ER (ten sam ruch na ziemi +
//     wstawanie, okna przerwan w czasach ER) i jest przewijany do czasu, w ktorym byl zamach:
//     ladowanie przed trafieniem -> wersja z trafieniem, po trafieniu -> wersja bez trafienia;
//   - zamach skonczony w powietrzu (dlugi upadek) -> koniec animacji, dalej zwykle spadanie gry.
constexpr DWORD kAirAttackFromMs = 230, kAirAttackToMs = 1100;
constexpr float kJumpApex = 1.16f;        // szczyt skoku nad poziomem startu [m] (root motion 900/902)
constexpr float kAirAtkGravity = 16.0f;   // m/s^2 w ataku z wyskoku (wartosc dobrana testem 30.11, niezmierzona w ER)
// one gravity for jumps and jump attacks: [Jump] FallGravity when on, else the attacks' own value
static float AirGravity() { return g_jumpFallG > 0.f ? g_jumpFallG : kAirAtkGravity; }
// Landing sync: the landing plays from the swing time (AirAttackSetLandTime sets its local time, W-120).
constexpr bool kLandSync = true;          // false = ladowanie zawsze od poczatku animacji
// Wczesny atak (postac < ~0.5 m nad ziemia): silnik po wlaczeniu grawitacji uznaje ja za stojaca, gasi
// +0x1F3 i zeruje predkosc (log 2026-11-12: atak w 250 ms, wysokosc 0.31 m -> 'ladowanie' po 15 ms).
// Przez ten czas od przejecia lotu trzymamy +0x1F3 = 1, dopoki postac nie oderwie sie od ziemi.
constexpr DWORD kAirAtkLiftMs = 250;
// Rozped poziomy po ataku: czesc predkosci skoku i bez dodatku za galke (wartosc dobrana testem 12.11,
// niezmierzona w ER; test: 'postac jest pchana do przodu' - 7.6-7.8 m/s trzymane do ladowania).
constexpr float kAirAtkHoriz = 0.85f;
static int g_airSubFrom = -1, g_airSubTo = -1;
static DWORD g_airSubAt = 0;
#include "jump_attack_table.h"  // tools/add_jump_attacks.py
#include "jump_hit_parts.h"     // tools/jump_hit_parts.py
enum { kAtkNone, kAtkAir, kAtkLand };
static int g_airAtkState = kAtkNone;
static const JumpAttackRow* g_airAtkRow = nullptr;
static DWORD g_airAtkAt = 0;              // start zamachu
static DWORD g_airAtkLandAt = 0;          // start ladowania
static float g_airAtkLandT0 = 0.f;        // czas animacji ladowania, do ktorego przewijamy [s]
static bool g_airAtkSeenAir = false;
static void* g_airAtkCtx = nullptr;
static int g_airAtkA6 = 0;
static float g_jumpV[3] = {};             // predkosc proxy z ostatniej klatki animacji skoku (AirMomentumTick)
static bool g_jumpVOk = false;
static float g_airAtkV[3] = {};           // wektor przejmowany przez AirMomentumTick po ataku
static bool g_airAtkVOk = false;
static DWORD g_airAtkVAt = 0;

// Ladowanie (v2.3). Test 2026-11-12: gra sama konczy atak w skoku w chwili ladowania (-1 na warstwach 7
// i 23, w tej samej klatce co nasze zlecenie albo klatke pozniej) - nasze ladowanie bylo od razu kasowane
// i postac mogla biec natychmiast. Dlatego: (1) ladowanie zlecamy ponownie zaraz po tym -1 gry,
// (2) ESD jest wtedy juz w stanie spoczynku i okna przerwan z TAE nic nie znacza, wiec recovery pilnuje
// DLL: osie ruchu = 0 do landMoveMs, flagi atakow do landAtkMs, unik do polowy miedzy nimi (czasy ER).
static int g_airAtkLandAnim = 0;
static bool g_airAtkReplay = false;
static int g_airAtkReplays = 0;           // how many times the landing animation was (re)started
static DWORD g_airAtkTouchAt = 0;         // touchdown time (does not move on replays)
static DWORD g_airAtkReplayAt = 0;
static int g_airAtkTimeTicks = 0;  // ticks left to set the landing's local time (AirAttackSetLandTime)
static int g_lastBaseGroup = 0;           // ostatnia zwykla grupa broni gracza (20-49) widziana na warstwie 7



static void AirAttackReset() {
    g_airAtkState = kAtkNone;
    g_airAtkTimeTicks = 0;
    g_airAtkMoveLock = false;
    g_airAtkReplay = false;
}

// blendSec > 0: blend into the new animation in seconds (PlayAnim a6), else the a6 the game used for the swing
static void AirAttackPlay(int anim, float blendSec = -1.f) {  // jak gra: najpierw koniec na 7/23, potem nowa animacja
    unsigned long long out[2] = {};
    for (int layer : {7, 23}) g_origPlayAnim(g_airAtkCtx, out, -1, layer, 0, g_airAtkA6, 0);
    int a6 = g_airAtkA6;
    if (blendSec > 0.f) memcpy(&a6, &blendSec, sizeof(a6));
    else if (blendSec == 0.f) a6 = 0xBF800000;  // -1.0: the Blend of the clip's TAE (tools/jump_foot_ik.py, ER values)
    if (anim > 0)
        for (int layer : {7, 23}) g_origPlayAnim(g_airAtkCtx, out, anim, layer, 0, a6, 0);
}

// End of the landing (move input or no input): -1 on layers 7/23 with the blend given in the ini instead of the
// game's default, so the legs do not snap from the ER landing pose to idle / running (test 2026-11-14).
static void AirAttackEndLanding() {
    if (g_landEndBlendSec < 0.f) { AirAttackPlay(-1); return; }
    float b = g_landEndBlendSec;
    int a6 = *reinterpret_cast<int*>(&b);
    unsigned long long out[2] = {};
    for (int layer : {7, 23}) g_origPlayAnim(g_airAtkCtx, out, -1, layer, 0, a6, 0);
}

static float AirAttackLandMs() { return g_airAtkLandT0 * 1000.f + static_cast<float>(GetTickCount() - g_airAtkLandAt); }

#include "air_blow.h"  // the blow goes on over the touchdown (W-132)

// The game's state machine is idle while the DLL plays the landing (see v2.3 above), so it runs a request raised after the
// touchdown at once (measured: a roll at 0.86 s of the clip, ER's window opens at 1.20 s). A request raised still in the
// air sits in the game's own queue and comes out at JT26 by itself. For the presses after the touchdown the DLL does what
// ER does: accepted from landInputMs (JT87 "Input - Common"), the newest one wins, out when its window opens (JT26 roll,
// JT4 attack; times from ER's landing clip).
static void LandInputQueueTick(BYTE* ctx, float dt) {
    enum { kNone, kRoll, kBackstep, kR1, kR2, kKinds };
    static const struct { const char* name; int flags[4]; } kReq[kKinds] = {
        {"", {}}, {"roll", {0x93, 0x94, 0x95, 0x96}}, {"backstep", {0x8E}}, {"R1", {0x84, 0x8B}}, {"R2", {0x89}}};
    static bool held[kKinds] = {};
    static int want = kNone;
    g_landRollRaised = false;
    if (!ctx) return;
    const bool on = g_landInputQueue && g_airAtkState == kAtkLand && g_airAtkRow;
    const float ms = on ? AirAttackLandMs() : 0.f;
    float yaw = 0.f;  // log only
    if (!on) want = kNone;
    else if (kDiag) {
        if (BYTE* p = ChrPosData()) __try { yaw = *reinterpret_cast<float*>(p + 0x4) * 57.29578f; } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
    for (int k = kRoll; k < kKinds; ++k) {
        bool now = false;
        for (int f : kReq[k].flags) now |= f && ctx[f];
        const bool press = now && !held[k];
        held[k] = now;
        if (!on || !now || ms >= (k <= kBackstep ? g_airAtkRow->landRollMs : g_airAtkRow->landAtkMs)) continue;
        if (press && ms >= g_airAtkRow->landInputMs) {
            want = k;
            if (kDiag) Log("[%7lu ms] jump attack landing: %s pressed at %.0f ms of the clip, waits (facing %.1f)", GetTickCount() - g_t0, kReq[k].name, ms, yaw);
        }
        for (int f : kReq[k].flags) if (f) {
            ctx[f] = 0;
            *reinterpret_cast<float*>(ctx + 0xF0 + 4 * (f - 0x84)) = 0.f;
        }
    }
    if (!want || ms < (want <= kBackstep ? g_airAtkRow->landRollMs : g_airAtkRow->landAtkMs)) return;
    for (int f : kReq[want].flags) if (f && (want != kRoll || f == kRollFlag)) {
        ctx[f] = 1;
        *reinterpret_cast<float*>(ctx + 0xF0 + 4 * (f - 0x84)) = dt;
    }
    ctx[kAnyRequest] |= 1;
    g_landRollRaised = want == kRoll;
    if (kDiag) Log("[%7lu ms] jump attack landing: %s comes out at %.0f ms of the clip (facing %.1f)", GetTickCount() - g_t0, kReq[want].name, ms, yaw);
    want = kNone;
}

static bool AirAttackOnGround() {
    BYTE* ph = ChrPosData();
    if (!ph) return false;
    __try { return ph[0x32] && !ph[0x1F2] && !ph[0x1F4]; } __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
}

// t = czas zamachu [ms]. playNow = zlecamy od razu (ladowanie wykryl nasz tick); false = czekamy, az gra
// skonczy swoje -1 na warstwie 23 (AirAttackAfterPlayAnim).
static void AirAttackReplayNow(bool fromGame = false);

// The landing keeps its hit (xx1): the blow goes on over the touchdown, air_blow.h carries over who was hit. Until 2026-12-23
// it lost the hit from 20 ms before the hit start, so strong attacks touching down early in their hit window dealt no damage;
// that rule stays only as the fallback without the hooks.
static void AirAttackBeginLand(DWORD t, bool playNow) {
    DWORD now = GetTickCount();
    const JumpAttackRow* r = g_airAtkRow;
    int land = t >= r->swingEndMs ? 0 : airblow::g_hooked || t + 20 < r->hitMs ? r->landHit : r->landFollow;
    Log("[%7lu ms] jump attack: touchdown after %lu ms of swing (hit from %u ms, seen by %s, targets hit %d) -> %d, attack from %u ms, move from %u ms",
        now - g_t0, t, r->hitMs, playNow ? "DLL tick" : "game -1", airblow::g_count, land,
        r->landAtkMs, r->landMoveMs);
    if (!land) {
        if (playNow) AirAttackPlay(-1);
        AirAttackReset();
        return;
    }
    g_airAtkState = kAtkLand;
    g_airAtkLandAnim = land;
    g_airAtkLandAt = now;
    g_airAtkLandT0 = kLandSync ? t / 1000.f : 0.f;
    g_airAtkMoveLock = true;
    g_airAtkReplays = 0;
    g_airAtkTouchAt = now;
    g_airAtkReplay = !playNow;  // game -1 already seen on layer 7: start after its -1 on layer 23
    g_airAtkReplayAt = now;
    if (playNow) AirAttackReplayNow();  // the game answers with -1 on 7/23, then the landing restarts once
}


static BYTE* AnimLayerRecord(void* ctx, int layer) {
    if (!ctx || layer < 0 || layer >= 0x1F) return nullptr;
    __try {
        BYTE* obj = *reinterpret_cast<BYTE**>(static_cast<BYTE*>(ctx) + 0x20);
        if (reinterpret_cast<ULONG_PTR>(obj) < 0x10000) return nullptr;
        return obj + layer * 0xA8;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return nullptr;
    }
}

// W-120 (2026-12-20): the animation channels of the player (RE work/analizy/poza_kosci/reports/re_blend.md, layout
// confirmed live): ctx2 = *(ctx+0x20) (layer records, 0xA8 each), mgr = *(ctx2+0x1458), 16 channels of 0x78 bytes at
// *(mgr+8): +0x02 generation (0 = free), +0x4C state (2 fade-in, 3 fade-out), +0x5C fade length, +0x60 fade left,
// +0x08 control (ctrl+0x10 local time s, +0x14 weight). A channel appears in the game's flush after PlayAnim, so the
// landing started in a tick is the one channel fading in with a near-zero local time in the next tick.
// +0x20 = the clip's resource entry, whose first dword is the animation id (group * 10000 + id).
static BYTE* AnimChannels(void* ctx) {  // call inside __try
    if (!ctx) return nullptr;
    BYTE* ctx2 = *reinterpret_cast<BYTE**>(static_cast<BYTE*>(ctx) + 0x20);
    BYTE* mgr = reinterpret_cast<ULONG_PTR>(ctx2) >= 0x10000 ? *reinterpret_cast<BYTE**>(ctx2 + 0x1458) : nullptr;
    BYTE* chans = reinterpret_cast<ULONG_PTR>(mgr) >= 0x10000 ? *reinterpret_cast<BYTE**>(mgr + 8) : nullptr;
    return reinterpret_cast<ULONG_PTR>(chans) >= 0x10000 ? chans : nullptr;
}

static int ChannelAnim(const BYTE* ch) {  // call inside __try; -1 = none
    const int* res = *reinterpret_cast<int* const*>(ch + 0x20);
    return reinterpret_cast<ULONG_PTR>(res) >= 0x10000 ? *res : -1;
}

static int AirAttackSetNewChannelTime(float t, char* info, size_t infoLen) {
    int n = 0, w = 0;
    info[0] = 0;
    __try {
        BYTE* chans = AnimChannels(g_airAtkCtx);
        if (!chans) { strcpy_s(info, infoLen, "no channels"); return 0; }
        for (int i = 0; i < 16; i++) {
            BYTE* ch = chans + i * 0x78;
            if (*reinterpret_cast<unsigned short*>(ch + 2) == 0 || *reinterpret_cast<int*>(ch + 0x4C) != 2) continue;
            BYTE* ctrl = *reinterpret_cast<BYTE**>(ch + 8);
            if (reinterpret_cast<ULONG_PTR>(ctrl) < 0x10000) continue;
            float lt = *reinterpret_cast<float*>(ctrl + 0x10), len = *reinterpret_cast<float*>(ch + 0x5C), left = *reinterpret_cast<float*>(ch + 0x60);
            if (lt > 0.1f || left < len - 0.1f) continue;  // not the one just started
            *reinterpret_cast<float*>(ctrl + 0x10) = t;
            n++;
            if (w < static_cast<int>(infoLen) - 40) w += sprintf_s(info + w, infoLen - w, " ch%d %.3f->%.3f fade %.2f/%.2f", i, lt, t, left, len);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        strcpy_s(info, infoLen, "read failed");
    }
    return n;
}

#if ER_DIAG == 1
// Dev: every live animation channel of the player for 0.7 s from the landing start (which of them got the swing time).
static void ChanDump(void* ctx, const char* tag, DWORD rel, DWORD now) {
    if (!ctx) return;
    __try {
        BYTE* chans = AnimChannels(ctx);
        if (!chans) return;
        char buf[900];
        int w = 0;
        for (int i = 0; i < 16; i++) {
            BYTE* ch = chans + i * 0x78;
            const unsigned short gen = *reinterpret_cast<unsigned short*>(ch + 2);
            if (!gen) continue;
            BYTE* ctrl = *reinterpret_cast<BYTE**>(ch + 8);
            float lt = -1.f, wt = -1.f;
            if (reinterpret_cast<ULONG_PTR>(ctrl) >= 0x10000) { lt = *reinterpret_cast<float*>(ctrl + 0x10); wt = *reinterpret_cast<float*>(ctrl + 0x14); }
            int* res = *reinterpret_cast<int**>(ch + 0x20);
            const bool rok = reinterpret_cast<ULONG_PTR>(res) >= 0x10000;
            if (w < 780) w += sprintf_s(buf + w, sizeof(buf) - w, " | ch%d a%d,%d g%u s%d t%.3f w%.2f f%.2f/%.2f k%d", i, rok ? res[0] : -1, rok ? res[1] : -1, gen,
                                        *reinterpret_cast<int*>(ch + 0x4C), lt, wt, *reinterpret_cast<float*>(ch + 0x60),
                                        *reinterpret_cast<float*>(ch + 0x5C), ch[0x48]);
        }
        Log("[%7lu ms] %s chans +%lu:%s", now - g_t0, tag, rel, buf);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}
static void AirAttackChanDump(DWORD now) { ChanDump(g_airAtkCtx, "jump attack", now - g_airAtkTouchAt, now); }
#endif

// Whips carry clips of their own under the attack's id (tools/whip_jump_clips.py). Every frame the game (FUN_140357b93) reads
// the clip and its time from the animation handle kept by the player's action control and passes both to the weapon models:
// FUN_140207090(ChrAsmModel, anim, time). The landing is started by this DLL, so that handle is dead, the game passes -1 and the
// whip coiled at the touchdown, before the strong attack hit (touchdown 0.64 s, hit 0.77 s: 17 damage from 1.2 m, 0 from 1.7 m).
// While the landing plays the models get its clip and time. DZIENNIK, "Bicze w ataku z wyskoku" (2026-12-24).
using WeaponClipFn = void(__fastcall*)(BYTE* models, int anim, float time);
static WeaponClipFn g_origWeaponClip = nullptr;
static void __fastcall WeaponClipDetour(BYTE* models, int anim, float time) {
    if (g_airAtkState == kAtkLand && g_airAtkCtx && anim != g_airAtkLandAnim) {
        __try {
            BYTE* pl = *reinterpret_cast<BYTE**>(static_cast<BYTE*>(g_airAtkCtx) + 0x10);  // PlayerIns
            if (reinterpret_cast<ULONG_PTR>(pl) >= 0x10000 && *reinterpret_cast<BYTE**>(pl + 0x850) == models) {
                static DWORD logged = 0;
                const float t = g_airAtkLandT0 + (GetTickCount() - g_airAtkLandAt) / 1000.f;
                if (logged != g_airAtkLandAt) Log("[%7lu ms] jump attack: weapon model gets landing %d at %.3f s (the game passed %d)", GetTickCount() - g_t0, g_airAtkLandAnim, t, anim);
                logged = g_airAtkLandAt;
                anim = g_airAtkLandAnim;
                time = t;
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
    g_origWeaponClip(models, anim, time);
}

static void InstallWeaponClipHook() {
    static const BYTE kPrologue[] = {0x48, 0x89, 0x5C, 0x24, 0x18, 0x56, 0x57, 0x41, 0x54, 0x41, 0x55, 0x41, 0x56, 0x48, 0x83, 0xEC, 0x40};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x207090;
    if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("jump attack: unexpected prologue @0x207090 (%02X %02X) - weapon models keep the game's clip", target[0], target[1]);
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&WeaponClipDetour), reinterpret_cast<void**>(&g_origWeaponClip));
    if (st == MH_OK) st = MH_EnableHook(target);
    Log("jump attack: weapon model clip hook @0x207090: %s", MH_StatusToString(st));
}

// W-120: puts the running landing at the swing time without touching the fade counters (see AirAttackReplayNow).
static void AirAttackSetLandTime() {
    if (g_airAtkTimeTicks <= 0) return;
    --g_airAtkTimeTicks;
    const DWORD now = GetTickCount();
    const float t = g_airAtkLandT0 + (now - g_airAtkLandAt) / 1000.f;
    char info[200];
    // Every new channel of the window gets the swing time, not only the first one: a start from the DLL tick is
    // answered by the game's -1 on 7/23 in the same frame and the landing is started again (AirAttackReplayNow #2),
    // and that second channel shows up one or two ticks later. Until 2026-12-20 the setter stopped at the first
    // channel - the killed one - and the surviving landing ran from 0: its arms struck a second time (player test,
    // "double animation"; channel dump: time written to ch1 at +16 ms, ch2 from 0 took over at +47 ms).
    if (AirAttackSetNewChannelTime(t, info, sizeof(info)) > 0)
        Log("[%7lu ms] jump attack: landing %d at the swing time:%s", now - g_t0, g_airAtkLandAnim, info);
}


static void AirAttackReplayNow(bool fromGame) {  // gra skasowala nasze ladowanie swoim -1 - zlecamy je jeszcze raz
    DWORD now = GetTickCount();
    g_airAtkReplay = false;
    ++g_airAtkReplays;
    // the blend from the swing pose goes in with the PlayAnim (both start paths); without it the game's 0.03 s
    // snaps the legs and arms to the landing pose in two frames (19.12 recording, katana, speed-spike start)
    AirAttackPlay(g_airAtkLandAnim, g_landBlendSec);
    if (kLandSync) g_airAtkLandT0 += (now - g_airAtkLandAt) / 1000.f;
    g_airAtkLandAt = now;
    // W-120 (2026-12-20): the landing starts at local time 0 with its blend, and its local time is set to the swing time
    // in the next tick (AirAttackSetLandTime), when the game has created its animation channel. Both older starts
    // advanced the time through the animation manager's step (the record +0x5C is an extra dt added to that step, the
    // speed spike multiplies it), which runs the fade counters of every channel too: the blend from the swing pose was
    // over in one frame (pose probe: feet 29 + 39 cm, pelvis 7 + 18 cm in two frames, Zweihander R1). RE:
    // work/analizy/poza_kosci/reports/re_blend.md.
    g_airAtkTimeTicks = g_airAtkLandT0 > 0.01f ? 8 : 0;  // 8 DLL ticks (1-2 per frame): the restart's channel came at +47 ms
    Log("[%7lu ms] jump attack: landing %d started (#%d, %lu ms after touchdown, animation time %.2f s)", now - g_t0, g_airAtkLandAnim,
        g_airAtkReplays, now - g_airAtkTouchAt, g_airAtkLandT0);
}

// The landing starts in the DLL tick of the touchdown; in the same frame the game ends its own attack with -1 on 7/23,
// meant for the swing this landing has already replaced. Passed on, it took the landing down and the DLL started it
// again: two channels, the 0.1 s blend from the swing pose began twice, so the body hung for two frames and was then
// pulled down (player test 2026-12-22, 6 of 6 landings, W-125). Same treatment as LandKeepOnGameEnd for 904 / 905.
// A new action of the game (attack, roll, hit: anim >= 0) still ends the landing in AirAttackSubstitute.
static bool AirAttackKeepLanding(int anim, int layer) {
    if (anim != -1 || (layer != 7 && layer != 23) || g_airAtkState != kAtkLand || g_airAtkReplay || !g_airAtkReplays) return false;
    const DWORD now = GetTickCount();
    if (now - g_airAtkTouchAt >= 250) return false;
    if (layer == 7)
        Log("[%7lu ms] jump attack: the game's end of layers 7/23 %lu ms after the touchdown skipped (landing %d stays)",
            now - g_t0, now - g_airAtkTouchAt, g_airAtkLandAnim);
    return true;
}

static void AirAttackAfterPlayAnim(int anim, int layer) {
    if (g_airAtkReplay && layer == 23 && anim == -1 && g_airAtkState == kAtkLand && g_origPlayAnim) AirAttackReplayNow(true);
}

static void AirAttackTick(float dt) {
    if (g_airAtkState == kAtkNone || !g_origPlayAnim || !g_airAtkRow) return;
    DWORD now = GetTickCount();
    if (g_airAtkState == kAtkLand) {
        if (g_airAtkReplay && now - g_airAtkReplayAt > 60) AirAttackReplayNow();  // -1 na warstwie 23 nie przyszlo
        // The landing speed cap and the one-frame step guard (11-12 / 11-14) are gone (2026-12-19, W-115): the velocity
        // growth they covered came from starting the landing through the layer record +0x5C (W-114); with the
        // speed-up start neither fired in 13 landings (sword, katana, great club, sprint jump attacks).
        if (g_airAtkReplay) return;  // landing animation not started yet (waiting for the game's own -1)
#if ER_DIAG == 1
        if (now - g_airAtkTouchAt < 700) AirAttackChanDump(now);
#endif
        AirAttackSetLandTime();
        float ms = AirAttackLandMs();
        g_airAtkMoveLock = ms < g_airAtkRow->landMoveMs;
        float mag = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
        if (!g_airAtkMoveLock && mag > 0.3f) {  // okno ruchu otwarte i gracz chce isc - konczymy ladowanie
            AirAttackEndLanding();
            Log("[%7lu ms] atak z wyskoku: ladowanie przerwane ruchem po %.2f s animacji", now - g_t0, ms / 1000.f);
            AirAttackReset();
            return;
        }
        // Bez inputu: koniec, gdy w ER animacja przechodzi juz w postawe (dalej tylko dociaganie pozy).
        if (ms >= g_airAtkRow->landEndMs) {
            AirAttackEndLanding();
            Log("[%7lu ms] atak z wyskoku: koniec ladowania bez inputu (%.2f s animacji)", now - g_t0, ms / 1000.f);
            AirAttackReset();
        }
        return;
    }
    DWORD t = now - g_airAtkAt;
    if (t > 6000) { AirAttackReset(); return; }
    BYTE* ph = ChrPosData();
    if (!ph) return;
    bool ground = false, f3 = false, gravOff = true;
    __try { ground = ph[0x32] != 0; f3 = ph[0x1F3] != 0; gravOff = ph[0x1F2] || ph[0x1F4]; } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    if (!ground) g_airAtkSeenAir = true;
    bool landed = ground && !f3 && !gravOff && t >= 50 && (g_airAtkSeenAir || t > kAirAtkLiftMs + 100);
    if (!landed) {
        if (t >= g_airAtkRow->swingEndMs) {  // zamach skonczony w powietrzu - dalej zwykle spadanie
            AirAttackPlay(-1);
            Log("[%7lu ms] atak z wyskoku: zamach skonczony w powietrzu po %lu ms", now - g_t0, t);
            AirAttackReset();
        }
        return;
    }
    AirAttackBeginLand(t, true);  // start the landing in this tick (v2.4-v2.7 passed false: 60 ms of waiting)
}

// --- Sprint heavy attack (ER dash heavy, R2 while sprinting; player test 2026-11-14) -----------------------
// DS1 has no sprint R2: the player stops and plays the plain R2 (GG3300 / GG4300). Elden Ring has a dash heavy
// (hammers: a spinning swing). tools/add_sprint_heavy.py adds it as GG3320 / GG4320 (ER clip, DSR R2 events shifted
// to ER's hit time) and lists them in sprint_heavy_table.h. The game's sprint flag (input ctx +0x1E4, see
// FreeStaminaTick) is already down in the frame the R2 request arrives, so a sprint seen within kSprintHeavyMs
// counts. Only on the ground, never during a jump (those R2 requests belong to the jump attacks).
#include "sprint_heavy_table.h"  // tools/add_sprint_heavy.py
#include "sp_atk_group_table.h"   // tools/sp_atk_table.py
constexpr DWORD kSprintHeavyMs = 200;

// Weapons with unique attacks (EquipParamWeapon.spAtkcategory, groups 50-199) request them from their own TAE
// (Great Club R2 = 693300 / 694300, Smough's Hammer 70xxxx; player test 2026-11-15: no jump / sprint R2 for them).
// The ER attacks exist per weapon group: the group the category belongs to, if that kind of attack keeps its damage
// rows for every weapon of the category (kind = kSpJumpR1 / kSpJumpR2 / kSpSprintR2). -1 = category not in the table.
static int SpAtkBaseGroup(int group, unsigned char kind) {
    for (const auto& r : kSpAtkGroups) {
        if (!r.sp) break;
        if (r.sp == group) return (r.flags & kind) ? r.gg : 0;
    }
    return -1;
}
static int g_sprintSubFrom = 0, g_sprintSubTo = 0;
static DWORD g_sprintSubAt = 0;

static int SprintHeavySubstitute(void* ctx, int anim, int layer) {
    DWORD now = GetTickCount();
    if (layer == 23) return anim == g_sprintSubFrom && now - g_sprintSubAt < 100 ? g_sprintSubTo : anim;
    if (layer != 7 || ctx != g_playerAnimCtx || g_airJumpAt || !g_sprintSeenAt || now - g_sprintSeenAt > kSprintHeavyMs)
        return anim;
    int id = anim % 10000, base = anim / 10000;
    if (id != 3300 && id != 4300) return anim;
    if (base >= 50) {
        base = SpAtkBaseGroup(base, kSpSprintR2);
        if (base <= 0) return anim;
    }
    int to = base * 10000 + id + 20;
    bool found = false;
    for (int r : kSprintHeavy) if (r == to) { found = true; break; }
    if (!found) return anim;
    if (BYTE* p = ChrPosData()) {
        bool ground = false;
        __try { ground = p[0x32] != 0; } __except (EXCEPTION_EXECUTE_HANDLER) {}
        if (!ground) return anim;
    }
    Log("[%7lu ms] sprint heavy: %d -> %d (sprint seen %lu ms before)", now - g_t0, anim, to, now - g_sprintSeenAt);
    g_sprintSubFrom = anim;
    g_sprintSubTo = to;
    g_sprintSubAt = now ? now : 1;
    g_sprintSeenAt = 0;
    return to;
}

static int AirAttackSubstitute(void* ctx, int anim, int layer, int a6) {
    // Kazde zlecenie gry na warstwie 7 (inna akcja, trafienie, koniec animacji) konczy nasz stan;
    // nasze wlasne zlecenia ida przez g_origPlayAnim i tu nie trafiaja.
    if (layer == 7 && g_airAtkState != kAtkNone) {
        DWORD now = GetTickCount();
        // Gra konczy atak w skoku w chwili ladowania (-1 na 7, potem na 23) - wtedy wchodzi nasze ladowanie.
        if (anim == -1 && g_airAtkState == kAtkAir && g_airAtkSeenAir && now - g_airAtkAt >= 100 && AirAttackOnGround()) {
            AirAttackBeginLand(now - g_airAtkAt, false);
            return anim;
        }
        if (anim == -1 && g_airAtkState == kAtkLand && g_airAtkReplays < 3 && now - g_airAtkTouchAt < 250) {
            g_airAtkReplay = true;
            g_airAtkReplayAt = now;
            return anim;
        }
        AirAttackReset();
    }
    // Grupy broni 20-49 oraz grupy specjalne 50-199 (katana: R2 oburacz w locie = 904300, test 2026-11-14; R2 topora
    // gargulca = 1254300; Great Club 694300, test 2026-11-15 - do 2026-11-15 tylko 90-99 i 120-149).
    bool weapon = anim >= 200000 && anim < 2000000;
    if (!weapon || (layer != 7 && layer != 23)) return anim;
    if (layer == 7 && anim < 500000 && ctx == g_momCtx) g_lastBaseGroup = anim / 10000;  // zwykla grupa broni gracza
    if (layer == 23 && anim == g_airSubFrom && GetTickCount() - g_airSubAt < 100) return g_airSubTo;
    {
        int s = SprintHeavySubstitute(ctx, anim, layer);
        if (s != anim) return s;
    }
    if (layer != 7 || !g_airJumpAt) return anim;
    DWORD t = GetTickCount() - g_airJumpAt;
    if (t < kAirAttackFromMs || t > kAirAttackToMs) return anim;
    int group = anim / 10000, id = anim % 10000, to = 0;
    switch (id) {
        // 3900 / 4900: wlasny atak DSR w skoku (R1) - to jego gra zleca najczesciej (log 2026-11-12).
        case 3000: case 3001: case 3002: case 3500: case 3900: to = 3700; break;
        case 4000: case 4001: case 4002: case 4500: case 4900: to = 4700; break;
        case 3300: case 3310: to = 3710; break;
        case 4300: case 4310: to = 4710; break;
        // Weapon requirements not met: DSR asks for GG3030 (one hand) / GG4030 for R1 and R2 alike. Its hit comes at 0.9-1.5 s,
        // but the game ends the attack at the touchdown (0.61-0.72 s), so it never hit (2026-12-23). ER has no attack of its
        // own for this case (c0000 HKS: IsAbilityInsufficient is used for weapon skills only).
        case 3030: to = g_airAtkPressR2 ? 3710 : 3700; break;
        case 4030: to = g_airAtkPressR2 ? 4710 : 4700; break;
        default: return anim;
    }
    // Wiersz tabeli: wlasna grupa; dla grupy specjalnej - grupa broni z sp_atk_group_table.h (0 = ten atak nie mialby
    // obrazen: zwykly atak DSR); kategoria spoza tabeli - jak dawniej ostatnia zwykla grupa gracza.
    const JumpAttackRow* row = nullptr;
    int base = 0;
    if (group >= 50) {
        base = SpAtkBaseGroup(group, (to == 3710 || to == 4710) ? kSpJumpR2 : kSpJumpR1);
        if (base == 0) return anim;
        if (base < 0) base = g_lastBaseGroup;
    }
    for (int g : {group, base}) {
        if (!g) continue;
        for (auto& r : kJumpAttacks) if (r.anim == g * 10000 + to) { row = &r; break; }
        if (row) break;
    }
    if (!row) return anim;  // brak animacji ER dla tej broni - zwykly atak DSR
    g_airSubFrom = anim;
    g_airSubTo = row->anim;
    g_airSubAt = GetTickCount();
    g_airAtkCtx = ctx;
    g_airAtkA6 = a6;
    g_airAtkRow = row;
    g_airAtkAt = g_airSubAt;
    g_airAtkSeenAir = false;
    airblow::SwingStart(row->landHit);
    g_airAtkState = kAtkAir;
    // Wektor lotu z ostatniej klatki skoku; pion najwyzej taki, zeby dolecial do szczytu zwyklego skoku.
    g_airAtkVOk = false;
    float h = 0.f;
    if (g_jumpVOk) {
        if (BYTE* p = ChrPosData()) __try { h = *reinterpret_cast<float*>(p + 0x14) - g_airY0; } __except (EXCEPTION_EXECUTE_HANDLER) {}
        float room = kJumpApex - h;
        float cap = sqrtf(2.f * AirGravity() * (room > 0.02f ? room : 0.02f));
        g_airAtkV[0] = g_jumpV[0];
        g_airAtkV[1] = g_jumpV[1] < cap ? g_jumpV[1] : cap;
        g_airAtkV[2] = g_jumpV[2];
        g_airAtkVAt = g_airSubAt;
        g_airAtkVOk = true;
    }
    Log("[%7lu ms] atak z wyskoku: %d -> %d po %lu ms skoku, wysokosc %.2f, predkosc skoku %.2f %.2f %.2f -> pion %.2f%s",
        GetTickCount() - g_t0, anim, g_airSubTo, t, h, g_jumpV[0], g_jumpV[1], g_jumpV[2], g_airAtkV[1], g_airAtkVOk ? "" : " (brak probki)");
    return g_airSubTo;
}

// Bufor klikniecia ataku w skoku. Gra reaguje tylko na wcisniecie, ktore wypadnie w oknie przerwania
// atakiem (od 0.25 s skoku) - klik zaraz po skoku przepadal i trzeba bylo spamowac (test 2026-11-12).
// Flagi handlera wejscia (z logu zmian ctx przy klikach): +0x84 i +0x8B = R1 trzymany (lewy przycisk
// myszy, daje atak 3900), +0x89 = R2 trzymany (daje 3300/4300), +0x1C4 bit 0 = jest jakas akcja. Klik sprzed okna odtwarzamy po otwarciu okna: flaga na
// 1 przez kilka klatek; gdy przycisk jest nadal trzymany, jedna klatka z 0 robi nowe wcisniecie.
constexpr DWORD kAtkBufOpenMs = 255, kAtkBufCloseMs = 310;
constexpr bool kAtkBuffer = true;
static void AirAttackBuffer(BYTE* ctx) {
    static BYTE prev1 = 0, prev2 = 0;
    static DWORD jumpAt = 0;
    static int want = 0;       // 1 = flaga +0x89 (R2), 2 = flagi +0x84/+0x8B (R1)
    static bool pulsed = false;
    if (!ctx) return;
    BYTE r1 = ctx[0x89], r2 = ctx[0x8B];
    bool e1 = r1 && !prev1, e2 = r2 && !prev2;
    prev1 = r1; prev2 = r2;
    if (e1) g_airAtkPressR2 = true; else if (e2) g_airAtkPressR2 = false;
    if (!g_landInputQueue && g_airAtkState == kAtkLand && g_airAtkRow) {  // old guard: attacks at ER times, roll = a guessed mean
        float ms = AirAttackLandMs();
        if (ms < g_airAtkRow->landAtkMs) { ctx[0x84] = 0; ctx[0x8B] = 0; ctx[0x89] = 0; }
        if (ms < (g_airAtkRow->landAtkMs + g_airAtkRow->landMoveMs) / 2.f) { for (int o = 0x93; o <= 0x96; ++o) ctx[o] = 0; ctx[0x8E] = 0; }
    }
    if (!kAtkBuffer || !g_airJumpAt) { jumpAt = 0; return; }
    if (jumpAt != g_airJumpAt) { jumpAt = g_airJumpAt; want = 0; pulsed = false; }
    DWORD t = GetTickCount() - g_airJumpAt;
    if (t < kAtkBufOpenMs) {
        if (e1) want = 1; else if (e2) want = 2;
        return;
    }
    if (!want || t >= kAtkBufCloseMs || g_airAtkState != kAtkNone) { want = 0; return; }
    BYTE held = want == 1 ? r1 : r2;
    if (!pulsed) {
        pulsed = true;
        Log("[%7lu ms] atak z wyskoku: klik %s sprzed okna odtworzony w %lu ms skoku (przycisk %s)", GetTickCount() - g_t0,
            want == 1 ? "R2 (+0x89)" : "R1 (+0x84/+0x8B)", t,
            held ? "trzymany" : "puszczony");
        if (held) {  // jedna klatka bez flagi = nowe wcisniecie w nastepnej klatce
            if (want == 1) ctx[0x89] = 0; else { ctx[0x84] = 0; ctx[0x8B] = 0; }
            want = 0;
            return;
        }
    }
    if (want == 1) ctx[0x89] = 1; else { ctx[0x84] = 1; ctx[0x8B] = 1; }
    ctx[0x1C4] |= 1;
}

static bool JumpAirCtlByVelocity();  // below (JumpFallState)

// The jump's touchdown inside the air window: ends the air drift, and CancelLandingRollIfIdle ends the clip on the next
// input frame. Called by AirControlTick (back at the take-off height and still) and by JumpProfileVy (a commanded fall
// the character does not follow: standing on something).
static void JumpLandedInAir(DWORD t, float y, const char* how) {
    g_jumpLanded = true;
    g_airJumpAt = 0;
    if (kDiag)
        Log("[%7lu ms] ladowanie wykryte po %lu ms (y %.2f, start %.2f, %s)", GetTickCount() - g_t0, t, y, g_airY0, how);
}

static void AirControlTick(float dt) {
    if (!g_airJumpAt) { if (g_mapHitOff) SetMapHit(true); return; }
    DWORD t = GetTickCount() - g_airJumpAt;
    if (g_mapHitOff && t >= kDipEndMs) SetMapHit(true);
    if (t > kAirToMs) { g_airJumpAt = 0; return; }
    if (t < kAirFromMs) return;
    if (g_momActive) return;  // spadanie: ruch poziomy idzie predkoscia (AirMomentumTick), nie zapisem pozycji
    float mag = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
    if (mag > 1.f) mag = 1.f;
    BYTE* pos = ChrPosData();
    if (!pos) return;
    __try {
        float ang = *reinterpret_cast<float*>(pos + 0x4) + g_jumpTravelOff;
        float* x = reinterpret_cast<float*>(pos + 0x10);
        float* z = reinterpret_cast<float*>(pos + 0x18);
        float y = *reinterpret_cast<float*>(pos + 0x14);
        static float lastY = 0.f;
        bool still = fabsf(y - lastY) < 0.005f;
        lastY = y;
        if (t >= kLandCheckFromMs && still && y <= g_airY0 + 0.05f) {
            JumpLandedInAir(t, y, "height");
            return;
        }
        if (kDiag) {
            static DWORD lastLog = 0;
            if (GetTickCount() - lastLog > 100) {
                lastLog = GetTickCount();
                Log("[%7lu ms] lot +%lums: galka %.2f kat %.2f poz %.2f %.2f %.2f", GetTickCount() - g_t0, t, mag, ang,
                    *x, *reinterpret_cast<float*>(pos + 0x14), *z);
            }
        }
        if (mag < 0.2f) return;
        if (JumpAirCtlByVelocity()) return;  // air mode: the drift is a velocity (JumpClipFallBrake), Havok overwrote this
        float step = g_airDrift * mag * dt;
        // Przod postaci = (-sin, -cos) kata (zmierzone w logu skoku 902: kat ~2.6, ruch x-, z+).
        float dx = -sinf(ang) * step, dz = -cosf(ang) * step;
        if (g_jw.mode && g_jw.jumpAt == g_jumpAirAt) {  // against a wall (JumpWallDescent): no drift into it
            if (g_jw.mode == 2) return;
            float into = dx * g_jw.n[0] + dz * g_jw.n[1];
            if (into > 0.f) { dx -= into * g_jw.n[0]; dz -= into * g_jw.n[1]; }
        }
        *x += dx;
        *z += dz;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

// --- Rozped w spadaniu po skoku ---------------------------------------------------------------
// Sonda 2026-11-11 + dekompilacja FUN_1402bbe40: w trakcie animacji skoku (+0x1F2 = 1, grawitacja
// wylaczona przez JT27) predkosc = root motion. Gra konczy animacje po ~0.7-0.85 s; 2 klatki pozniej
// wlacza grawitacje i wtedy:
//   +0x1F3 = 1 (do ladowania): predkosc = +0xD0 (poprzednia klatka),
//   +0x1F0 = 1 (swobodne spadanie): predkosc = biezaca predkosc proxy, XZ obciete do +-6 m/s na os
//   (0x1A2AE54) i mnozone co klatke przez +0xF0 (0.98).
// Handler wejscia dziala po kroku Havoka, wiec zapis proxy+0x60 i +0xD0 jest baza nastepnej klatki.
// v0.7 (po tescie v0.6: "jak trafienie w teksture, potem pchniecie"): ostatnie klatki animacji to
// autorskie ladowanie - root motion hamuje (sprint: 7.3 -> 1.3 m/s w poziomie, -6.8 -> -2 m/s w
// pionie), a po wlaczeniu grawitacji pion startuje od ~0. Dlatego:
//   1. animacje skoku konczymy sami tuz PRZED hamowaniem (MomCutMs),
//   2. przejmujemy pelny wektor ostatniej dobrej klatki lotu: X/Z do ladowania, Y do chwili, gdy
//      silnik wejdzie w swobodne spadanie (dalej sam dodaje grawitacje do tego, co dostal).
constexpr DWORD kMomSampleFromMs = 400;
constexpr DWORD kMomArmMs = 400;        // wczesniej grawitacja bywa wlaczona przez 1-2 klatki wybicia
constexpr DWORD kMomMaxMs = 8000;       // bezpiecznik (bardzo dlugi upadek, smierc, ekran ladowania)
constexpr float kMomAirAccel = 4.0f;    // m/s^2: jak szybko galka zmienia rozped w spadaniu (dobrane testem, niezmierzone w ER)
constexpr float kMomGravity = 9.8f;     // m/s^2 (z sondy: 0.163 m/s na klatke)
constexpr float kFallClampVanilla = 6.0f, kFallClampRaised = 12.0f;  // limit XZ na os w spadaniu
// Koniec animacji skoku [ms od zlecenia]. Z sondy: hamowanie root motion widac od klatki ~700 ms
// (900, 902) i ~830 ms (901); po naszym -1 gra odtwarza jeszcze najwyzej 1 klatke.
static DWORD MomCutMs(int anim) {
    // JumpClipToEnd: one frame before the clip ends (900 = ER 202030 0.77 s, 902 = 202020 0.83 s, 901 = 202000
    // 0.87 s; tools/er_jump_pose: the last pose equals the first pose of Jump_Loop = the night package's 1550).
    if (g_jumpClipToEnd) return anim == kJumpAnimStanding ? 840 : anim == kJumpAnimVanilla ? 740 : 800;
    return anim == kJumpAnimStanding ? 770 : 650;
}

static DWORD g_momJumpAt = 0, g_momFallAt = 0, g_momGoodAt = 0;
static int g_momAnim = 0;
static bool g_momAnimOn = false;        // na warstwie 7 nadal gra animacja skoku (nie atak z wyskoku)
static bool g_momCut = false, g_momYCarry = false, g_momHasGood = false;
static float g_momSumH = 0.f, g_momMinVy = 0.f;
static int g_momN = 0;
static float g_momGood[3] = {};         // predkosc (x, y, z) ostatniej dobrej klatki lotu
static float g_mom[2] = {}, g_momVy = 0.f, g_momVmax = 0.f;
static bool g_momClampRaised = false;
static bool g_momAtk = false;           // rozped przejety przez atak z wyskoku (wlasna grawitacja do ladowania)
static bool g_momAtkAir = false;        // po przejeciu postac byla juz w powietrzu (+0x32 = 0)
static float g_momG = kMomGravity;

// Jump physics (tests of 30.11 and 06.12):
// - Vertical profile ([Jump] FallCurve, 06.12, W-59): in Elden Ring the jump's height over time is the clip's root
//   motion (the ER movement recording matches it: a short hang at the apex, then 6-7 m/s down, back at the take-off
//   height ~0.30 s after the apex). The DLL drives the vertical speed by one profile from the lift-off to the landing:
//   the clip's table (jump_clip_table.h, tools/gen_jump_clip_table.py) on a monotone cubic, so the speed changes
//   smoothly per physics step (the clip's own 30 Hz speed steps looked jerky in the test of 30.11), then a ballistic
//   tail with FallGravity. Both places that write the vertical speed use it on one clock (g_jf.clk): JumpClipFallBrake
//   while the game's gravity is off (JT27), AirMomentumTick after it. FallCurve=0 ends the table at the apex, so the
//   tail is the FallGravity parabola of 0.5.8. The profile needs TakeoffDip (it aligns the clip with the lift-off).
// - Air control by velocity: in air mode (+0x6D = 1) Havok integrates the proxy velocity and overwrites the position
//   AirControlTick nudged (test 30.11: standing jump with W held from +172 ms, x / z unchanged until 0.73 s, then the
//   momentum got the whole 2 m/s drift at once = "nothing, then a jump at the end"). Now u, an extra horizontal
//   velocity, follows the stick (facing * g_airDrift * stick) at kAirCtlAccel and dies out at kAirCtlRelease with the
//   stick released; it is added to the clip's root motion and carried into the momentum.
// - ReleaseBrake / ReleaseKeep: the root motion of 900 / 902 kept the full distance with the stick released. h = the
//   kept share of the root motion goes from 1 to g_jumpReleaseKeep over g_jumpReleaseMs (the first version went to 0
//   in 300 ms: the character froze in the air) and back at half that rate when the stick is held again.
constexpr float kJumpReleaseStick = 0.2f;
constexpr float kAirCtlAccel = 6.0f;    // m/s^2 toward the stick's drift velocity (tuned by test 30.11, not measured in ER)
constexpr float kAirCtlRelease = 3.0f;  // m/s^2 back to 0 with the stick released (tuned by test 30.11, not measured in ER)
struct JumpFallState {
    DWORD jumpAt;     // g_momJumpAt this state belongs to
    int anim;
    bool released;    // stick released at least once (log)
    bool rawOk;       // raw holds this jump's root motion (ChrVelDetour ran)
    float h;          // kept share of the root motion's horizontal speed (ReleaseBrake)
    float raw[3];     // the clip's root-motion velocity of the last step, before h, u and the profile
    float u[2];       // air-control velocity (x, z)
    float dipY;       // TakeoffDip: summed clip root y (m) since the jump start
    bool dirSet;      // standing jump while locked on: drift direction picked (JumpAirCtlStep)
    bool dipDone;     // TakeoffDip: crossed 0 (or timed out); the profile takes the vertical over
    float clk;        // s since the jump start, summed physics / tick steps (GetTickCount is too coarse)
    float y0;         // character y at the first step (ground height of the take-off)
    bool y0Ok;
    // vertical profile (JumpProfileVy)
    bool prof;        // the profile drives the vertical speed now
    bool profUsed;    // it did in this jump (summary at the end)
    bool tail;        // past the table (or blocked): ballistic with FallGravity
    bool blocked;     // left the table early: the character fell behind it by kJumpProfBlockedM (ceiling, ledge)
    bool landed;      // a commanded fall was not followed: the character stands on something (touchdown)
    int steps;        // profile steps written
    int stuck;        // consecutive steps that did not follow the commanded vertical speed
    float vy;         // last vertical speed written
    float yLast, dtLast;  // height and step of the last profile step (commanded vs actual)
    float tLand;      // clock at the touchdown (log)
    float maxDv;      // largest change of vy between two steps, the lift-off step excluded (log)
    float yMax;       // highest point above the take-off (log)
    float tLift, tApex, tTail;  // clock at the lift-off, the highest point and the tail's start (log; tTail < 0: none)
};
constexpr DWORD kTakeoffDipMaxMs = 450;    // TakeoffDip gives up after this (clips cross 0 at ~200 ms)
constexpr float kJumpProfCorr = 3.0f;      // m/s: the position correction around the table's own speed
constexpr float kJumpProfBlockedM = 0.35f; // m behind the table = blocked (the rise rule of 06.12)
constexpr float kJumpProfMaxFall = 40.f;   // m/s
// commanded vs actual (JumpProfileVy): a step whose vertical motion is under kJumpProfStuckShare of the commanded speed
// (above kJumpProfStuckVy), kJumpProfStuckSteps in a row, is held: a ceiling in the rise, a touchdown in the fall
constexpr float kJumpProfStuckVy = 1.0f;
constexpr float kJumpProfStuckShare = 0.2f;
constexpr int kJumpProfStuckSteps = 2;

#include "jump_clip_table.h"  // tools/gen_jump_clip_table.py

// table of a jump clip: 900 / 901 / 902, then one for the directional run jumps 906-908; -1 = not a jump
static int JumpProfIndex(int anim) { return JumpDirOf(anim) ? 3 : IsJumpAnim(anim) ? anim - 900 : -1; }

// last table frame the profile follows: the end of the clip's fall (FallCurve=1) or its apex (FallCurve=0)
static int JumpProfLast(int k) { return g_jumpFallCurve ? kJumpProfFrames[k] - 1 : kJumpProfApexFrame[k]; }

// clip root y (m above the take-off) at s seconds since the jump start, monotone cubic between frames; false at or
// past frame `last` (the caller's end of the table)
static bool JumpProfAt(int k, float s, int last, float* out) {
    if (k < 0 || k >= kJumpProfCount || s < 0.f) return false;
    float f = s * 30.f;
    int i = static_cast<int>(f);
    if (i >= last) return false;
    float u = f - i, u2 = u * u, u3 = u2 * u;
    const float* y = kJumpProfY[k];
    const float* m = kJumpProfM[k];
    *out = (2.f * u3 - 3.f * u2 + 1.f) * y[i] + (u3 - 2.f * u2 + u) * m[i] + (-2.f * u3 + 3.f * u2) * y[i + 1] +
           (u3 - u2) * m[i + 1];
    return true;
}
static JumpFallState g_jf = {};

static bool JumpFallCurrent() { return g_momJumpAt && g_jf.jumpAt == g_momJumpAt; }
static bool JumpAirCtlByVelocity() { return JumpFallCurrent() && g_jf.rawOk; }

static void JumpFallBegin() {
    g_jf = {};
    g_jf.jumpAt = g_momJumpAt;
    g_jf.anim = g_momAnim;
    g_jf.h = 1.f;
    g_jf.tTail = g_jf.tLand = -1.f;
}

// at the lift-off (TakeoffDip crossed the clip's 0): the profile takes the vertical over
static void JumpProfileStart() {
    if (!g_jumpTakeoffDip || !g_jf.y0Ok || JumpProfIndex(g_jf.anim) < 0) return;
    if (!g_jumpFallCurve && g_jumpFallG <= 0.f) return;  // 0.5.8 with FallGravity=0: the clip and the engine only
    g_jf.prof = g_jf.profUsed = true;
    g_jf.tLift = g_jf.clk;
}

// One step of the jump's vertical profile: yRel = the character's height above the take-off now, dt = the step.
// The clock g_jf.clk is the step's start; the caller advances it after. Writes *vy and returns true while the profile
// drives; returns false (and ends it) at a touchdown or when the tail has no gravity (FallGravity=0): the game takes
// the vertical over. Commanded vs actual: the last step's speed against the character's motion over it. Held in the rise = a ceiling
// (the tail starts at once); held in the fall = a touchdown on whatever is below (test 1y: under a low ceiling the
// air mode kept the character ~5 cm over the ground, which the height check in AirControlTick misses).
static bool JumpProfileVy(float yRel, float dt, float* vy) {
    const int k = JumpProfIndex(g_jf.anim);
    if (g_jf.steps >= 2 && g_jf.dtLast > 0.f && fabsf(g_jf.vy) > kJumpProfStuckVy) {
        float moved = (yRel - g_jf.yLast) / g_jf.dtLast * (g_jf.vy > 0.f ? 1.f : -1.f);
        g_jf.stuck = moved < kJumpProfStuckShare * fabsf(g_jf.vy) ? g_jf.stuck + 1 : 0;
    } else {
        g_jf.stuck = 0;
    }
    g_jf.yLast = yRel;
    g_jf.dtLast = dt;
    const bool held = g_jf.stuck >= kJumpProfStuckSteps;
    if (held && g_jf.vy < 0.f) {
        // the profile ends here; the clip ends on the next input frame, then the game's landing (or, if a wall held
        // the character, the fall with gravity in AirMomentumTick) goes on as after any jump
        g_jf.landed = true;
        g_jf.tLand = g_jf.clk;
        g_jf.prof = false;
        JumpLandedInAir(GetTickCount() - g_momJumpAt, yRel + g_jf.y0, "jump profile: fall held");
        return false;
    }
    float v = g_jf.vy;
    if (!g_jf.tail) {
        const int last = JumpProfLast(k);
        float y1 = 0.f, yc = 0.f;
        bool in = JumpProfAt(k, g_jf.clk + dt, last, &y1);
        if (in && !JumpProfAt(k, g_jf.clk, last, &yc)) yc = y1;
        float target = fmaxf(y1, 0.f);  // the ground: a lift-off before the clip's crossing waits for it
        const bool ceiling = held && g_jf.vy > 0.f;
        if (in && !ceiling && yRel >= target - kJumpProfBlockedM) {
            float vt = (y1 - yc) / dt;  // the table's own speed over this step
            v = fminf(fmaxf((target - yRel) / dt, vt - kJumpProfCorr), vt + kJumpProfCorr);
        } else {
            g_jf.tail = true;
            g_jf.blocked = in || ceiling;
            g_jf.tTail = g_jf.clk;
            // continuous from the last step; blocked in the rise (ceiling): from 0; FallCurve=0: the parabola from 0
            v = g_jf.blocked ? fminf(g_jf.vy, 0.f) : (g_jumpFallCurve ? g_jf.vy : 0.f);
            if (kDiag)
                Log("[%7lu ms] jump profile: %s at +%.0f ms (height %.2f m, vy %.2f), tail g %.1f m/s2",
                    GetTickCount() - g_t0,
                    ceiling ? "ceiling (rise held)" : g_jf.blocked ? "blocked" : (g_jumpFallCurve ? "clip fall ends" : "apex"),
                    g_jf.clk * 1000.f, yRel, v, g_jumpFallG);
        }
    }
    if (g_jf.tail) {
        if (g_jumpFallG <= 0.f) { g_jf.prof = false; return false; }
        v = fmaxf(v - g_jumpFallG * dt, -kJumpProfMaxFall);
    }
    if (g_jf.steps > 1 && fabsf(v - g_jf.vy) > g_jf.maxDv) g_jf.maxDv = fabsf(v - g_jf.vy);
    ++g_jf.steps;
    g_jf.vy = v;
    if (yRel > g_jf.yMax) { g_jf.yMax = yRel; g_jf.tApex = g_jf.clk; }
    *vy = v;
    return true;
}

// one line per jump at its end (AirMomentumEnd), to compare with ER (er_jump_fall.py: back at the take-off height
// ~0.30 s after the apex, 6-7 m/s)
static void JumpProfileSummary(const char* why) {
    if (!kDiag || !JumpFallCurrent() || !g_jf.profUsed) return;
    char td[48] = "touchdown by the game";
    if (g_jf.landed) sprintf_s(td, "touchdown held at +%.0f ms", g_jf.tLand * 1000.f);
    Log("[%7lu ms] jump profile: anim %d %s, lift-off +%.0f ms, apex +%.0f ms (%.2f m), %s, %s, end +%.0f ms (%s), "
        "apex to end %.0f ms, vy %.2f m/s, max dvy/step %.2f",
        GetTickCount() - g_t0, g_jf.anim, g_jumpFallCurve ? "curve" : "parabola", g_jf.tLift * 1000.f,
        g_jf.tApex * 1000.f, g_jf.yMax, g_jf.tTail < 0.f ? "no tail" : (g_jf.blocked ? "blocked" : "tail"), td,
        g_jf.clk * 1000.f, why, (g_jf.clk - g_jf.tApex) * 1000.f, g_jf.vy, g_jf.maxDv);
}

static float StickNow() {
    float m = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
    return m > 1.f ? 1.f : m;
}

// One step of the release brake; returns the new kept share.
static float JumpReleaseStep(float dt) {
    if (g_jumpReleaseMs <= 0 || g_jf.anim == kJumpAnimStanding) return g_jf.h;
    float keep = g_jumpReleaseKeep;
    float rate = (1.f - keep) * dt * 1000.f / float(g_jumpReleaseMs);
    if (StickNow() >= kJumpReleaseStick) {
        g_jf.h = fminf(1.f, g_jf.h + 0.5f * rate);
    } else {
        if (!g_jf.released && kDiag)
            Log("[%7lu ms] jump release brake: stick released at +%lu ms (anim %d, kept %.0f%%)", GetTickCount() - g_t0,
                GetTickCount() - g_momJumpAt, g_jf.anim, g_jf.h * 100.f);
        g_jf.released = true;
        g_jf.h = fmaxf(keep, g_jf.h - rate);
    }
    return g_jf.h;
}

// One step of the air-control velocity u toward the stick (facing = ang, forward = (-sin, -cos)). Standing jump while
// locked on: the drift's direction is picked once, at the first stick input in the air (as ER's Jump_N_onUpdate).
static void JumpAirCtlStep(float ang, float dt) {
    float m = StickNow();
    if (g_jumpDirOn && g_jf.anim == kJumpAnimStanding && !g_jf.dirSet && m >= kJumpReleaseStick) {
        float sy = 0.f;
        g_jf.dirSet = true;
        if (LockedStickYaw(&sy)) {
            int dir = JumpDirection(sy - ang, 135.f);
            g_jumpTravelOff = JumpDirAngle(dir);
            if (kDiag) Log("[%7lu ms] lock-on jump: standing jump drifts in direction %d", GetTickCount() - g_t0, dir);
        }
    }
    ang += g_jumpTravelOff;
    float tx = 0.f, tz = 0.f, a = kAirCtlRelease;
    if (m >= kJumpReleaseStick) {
        tx = -sinf(ang) * g_airDrift * m;
        tz = -cosf(ang) * g_airDrift * m;
        a = kAirCtlAccel;
    }
    float dx = tx - g_jf.u[0], dz = tz - g_jf.u[1];
    float dl = sqrtf(dx * dx + dz * dz), step = a * dt;
    if (dl <= step || dl < 1e-4f) { g_jf.u[0] = tx; g_jf.u[1] = tz; }
    else { g_jf.u[0] += dx / dl * step; g_jf.u[1] += dz / dl * step; }
}

constexpr float kFallUpVanilla = 1.0f, kFallUpRaised = 20.0f;  // 0x1A2AE58

static void SetFallClamp(bool raised) {
    __try {
        auto p = reinterpret_cast<float*>(reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x1A2AE54);
        if (*p == kFallClampVanilla || *p == kFallClampRaised) {
            *p = raised ? kFallClampRaised : kFallClampVanilla;
            g_momClampRaised = raised;
            // Upward speed limit in free fall (+0x1F0). Log 2026-11-12: after an early jump attack the
            // proxy velocity said 4 m/s up but the character climbed 0.013 m per frame (= 1 m/s limit).
            float* up = p + 1;
            if (*up == kFallUpVanilla || *up == kFallUpRaised) *up = raised ? kFallUpRaised : kFallUpVanilla;
        } else if (kDiag) {
            Log("rozped: limit spadania ma nieoczekiwana wartosc %.3f - nie ruszam", *p);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        if (kDiag) Log("rozped: nie mozna zapisac limitu spadania (strona tylko do odczytu?)");
    }
}

// Turn back to the lock-on target (the rest of the stick's angle is still in the facing).
static void JumpDirFaceTarget() {
    if (!g_inputCtx || !IsLockedOnRollable(g_inputCtx, g_omniP3)) return;
    g_omniFaceTurn = true;
    // after a sprint jump the target can be right behind: the rate of the turn after a roll (as the sprint's own turn out)
    g_omniFaceRate = g_jumpDir == kJumpDirSprint && g_omniFaceDps > 0.f ? g_omniFaceDps : kJumpDirLandDps;
    g_omniFaceElapsed = 0.f;
}

static bool LandRunSteers();  // below: a landing clip keeps the stick's direction and turns to the target at its end
static bool LandRunDashes();  // below: the sprint landing plays; the lock-on sprint drives the facing from here

static void JumpDirLanded() {
    if (!g_jumpDirHeld) return;
    g_jumpDirHeld = false;
    if (!LandRunSteers() && !LandRunDashes()) JumpDirFaceTarget();
}

static void AirMomentumEnd(const char* why) {
    JumpProfileSummary(why);
    if (g_momActive)
        Log("[%7lu ms] rozped: koniec (%s) po %lu ms spadania", GetTickCount() - g_t0, why, GetTickCount() - g_momFallAt);
    bool landed = !g_momAtk && (strcmp(why, "ladowanie") == 0 || strcmp(why, "ladowanie bez spadania") == 0);
    if (landed && g_momAnimOn && !g_momCut && g_momCtx && g_origPlayAnim) {
        // Touchdown while the jump clip still plays (JumpClipToEnd, a jump onto higher ground): end it like the cut,
        // otherwise its landing frames would push the character on the ground.
        unsigned long long out[2] = {};
        for (int layer : {7, 23}) g_origPlayAnim(g_momCtx, out, -1, layer, 0, g_momA6, 0);
        g_momCut = true;
        g_momAnimOn = false;
        g_jumpEnded = true;
        Log("[%7lu ms] rozped: koniec animacji skoku %d przy ladowaniu po %lu ms", GetTickCount() - g_t0, g_momAnim,
            GetTickCount() - g_momJumpAt);
    }
    if (landed) { LandRunOnTouchdown(why); LandStandOnTouchdown(why); JumpDirLanded(); }
    if (g_momClampRaised) SetFallClamp(false);
    g_momActive = false;
    g_momJumpAt = 0;
}

static void AirMomentumStart(int anim) {
    if (g_momJumpAt) AirMomentumEnd("nowy skok");
    g_momJumpAt = GetTickCount();
    g_fallLoopBack = false;
    g_fallLoopAt = 0;
    g_momAnim = anim;
    JumpFallBegin();
    g_momAnimOn = true;
    g_momCut = g_momYCarry = g_momHasGood = false;
    g_momAtk = false;
    g_jumpVOk = g_airAtkVOk = false;
    g_momSumH = 0.f;
    g_momMinVy = 1e9f;
    g_momN = 0;
}

static void AirMomentumOnOtherAnim() { g_momAnimOn = false; }

static bool InDllJumpFlight() { return g_momJumpAt != 0; }

// [Jump] AirTurnSpeed: one step of the in-air turn toward the stick (yaw at ChrPosData +0x4, written as OmniApplyYawNow
// does; forward = (-sin, -cos), so the stick's world vector (wx, wz) at input ctx +0x10 / +0x18 is yaw atan2(-wx, -wz)).
// The target is the input ctx vector when the game fills it, else the stick mapped with the camera term kept from the
// ground (StickWorldYaw). The diag build logs every 250 ms of the turn both sources, so the next test shows which one
// works in the air and whether the game keeps the written yaw.
static DWORD g_airTurnLogAt = 0;
static void AirTurnToStick(BYTE* ph, float dt) {
    if (dt <= 0.f || dt > 0.1f) return;
    __try {
        float wx = 0.f, wz = 0.f;
        if (BYTE* in = g_inputCtx) {
            wx = *reinterpret_cast<const float*>(in + 0x10);
            wz = *reinterpret_cast<const float*>(in + 0x18);
        }
        float mapped = 0.f;
        const char* mapHow = "none";
        bool mapOk = StickWorldYaw(&mapped, &mapHow);
        // Test 2026-11-15 night (v2): in the air the input ctx vector stays frozen at the take-off direction (0.42 0.91
        // for 0.6 s while the stick went 0.12 -0.99 -> 0.90 0.44), so it always equals the facing and nothing turned.
        // The stick mapped with the ground camera term is used first; the frozen vector only without a mapping.
        float want;
        const char* how;
        float locked = 0.f;
        if (g_jumpDirOn && LockedStickYaw(&locked)) { want = locked; how = "stick + lock-on target"; }
        else if (mapOk) { want = mapped; how = mapHow; }
        else if (wx * wx + wz * wz >= 0.01f) { want = atan2f(-wx, -wz); how = "input ctx (frozen in the air)"; }
        else want = 0.f, how = nullptr;
        DWORD now = GetTickCount();
        bool logNow = kDiag && now - g_airTurnLogAt > 250;
        if (logNow) g_airTurnLogAt = now;
        float cur = *reinterpret_cast<const float*>(ph + 0x4);
        if (!how) {
            if (logNow)
                Log("[%7lu ms] rozped: obrot w powietrzu - brak kierunku (wektor gry %.2f %.2f, osie %.2f %.2f, kamera nieznana)",
                    now - g_t0, wx, wz, g_axis[0], g_axis[1]);
            return;
        }
        float d = WrapPi(want - g_jumpTravelOff - cur);
        float step = g_airTurnSpeed * (3.14159265f / 180.f) * dt;
        float turn = d > step ? step : d < -step ? -step : d;
        float y = WrapPi(cur + turn);
        *reinterpret_cast<float*>(ph + 0x4) = y;
        if (logNow)
            Log("[%7lu ms] rozped: obrot w powietrzu %.2f -> %.2f rad, cel %.2f (%s; wektor gry %.2f %.2f, mapa %.2f %s, osie %.2f %.2f, "
                "blad lustro %.1f / obrot %.1f, kamera sprzed %lu ms), zostalo %.0f deg, ped %.2f %.2f", now - g_t0, cur, y, want, how,
                wx, wz, mapped, mapOk ? "" : "(brak)", g_axis[0], g_axis[1], g_stickErrMir, g_stickErrRot, now - g_stickCamAt,
                fabsf(WrapPi(d - turn)) * 57.29578f, g_mom[0], g_mom[1]);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

static void AirMomentumTick(float dt) {
    if (!g_momJumpAt) return;
    DWORD now = GetTickCount();
    DWORD t = now - g_momJumpAt;
    if (!g_momEnabled) { AirMomentumEnd("wylaczony F7"); return; }
    if (t > kMomMaxMs) { AirMomentumEnd("limit czasu"); return; }
    BYTE* ph = ChrPosData();
    if (!ph) return;
    const char* end = nullptr;
    bool doCut = false;
    __try {
        auto proxy = *reinterpret_cast<BYTE**>(ph + 0x38);
        if (reinterpret_cast<ULONG_PTR>(proxy) < 0x10000) return;
        auto v = reinterpret_cast<float*>(proxy + 0x60);
        bool gravOff = ph[0x1F2] || ph[0x1F4];
        if (!g_momActive && gravOff) {  // lot napedzany animacja - zbieramy rozped
            if (g_momAnimOn) { g_jumpV[0] = v[0]; g_jumpV[1] = v[1]; g_jumpV[2] = v[2]; g_jumpVOk = true; }
            if (t >= kMomSampleFromMs) {
                // with the clip part of FallGravity / ReleaseBrake / air control the proxy holds our velocity:
                // the samples are the clip's own root motion (g_jf.raw), h and u are applied at the hand-over
                const float* sv = JumpAirCtlByVelocity() ? g_jf.raw : v;
                float h = sqrtf(sv[0] * sv[0] + sv[2] * sv[2]);
                bool good = (g_momN < 3 || h >= 0.8f * (g_momSumH / g_momN)) && sv[1] <= g_momMinVy + 1.5f;
                if (good) {
                    g_momGood[0] = sv[0]; g_momGood[1] = sv[1]; g_momGood[2] = sv[2];
                    g_momGoodAt = now;
                    g_momHasGood = true;
                    g_momSumH += h;
                    ++g_momN;
                    if (sv[1] < g_momMinVy) g_momMinVy = sv[1];
                }
            }
            if (!g_momCut && g_momAnimOn && t >= MomCutMs(g_momAnim)) { g_momCut = true; doCut = true; }
        } else if (!g_momActive && (t >= kMomArmMs || g_airAtkVOk)) {
            if (!(ph[0x1F3] || ph[0x1F0] || !ph[0x32])) {
                end = "ladowanie bez spadania";
            } else {
                float vy0 = v[1];
                g_momAtk = g_airAtkVOk;
                g_momAtkAir = false;
                g_momG = g_momAtk ? AirGravity() : kMomGravity;
                if (g_momAtk) {  // atak z wyskoku: wektor z chwili ataku (pion ograniczony do szczytu skoku)
                    g_mom[0] = g_airAtkV[0] * kAirAtkHoriz; g_mom[1] = g_airAtkV[2] * kAirAtkHoriz;
                    vy0 = g_airAtkV[1] - g_momG * (now - g_airAtkVAt) / 1000.f;
                    g_airAtkVOk = false;
                } else if (g_momHasGood) {
                    g_mom[0] = g_momGood[0]; g_mom[1] = g_momGood[2];
                    float ballistic = g_momGood[1] - kMomGravity * (now - g_momGoodAt) / 1000.f;
                    if (ballistic < vy0) vy0 = ballistic;
                } else {
                    g_mom[0] = v[0]; g_mom[1] = v[2];
                }
                const bool jfNow = !g_momAtk && JumpFallCurrent();
                const bool velCtl = jfNow && g_jf.rawOk;
                if (velCtl) {  // the clip's root motion at the kept share plus the air-control velocity, as in the clip
                    if (g_momHasGood) { g_mom[0] = g_momGood[0] * g_jf.h; g_mom[1] = g_momGood[2] * g_jf.h; }
                    else { g_mom[0] = g_jf.raw[0] * g_jf.h; g_mom[1] = g_jf.raw[2] * g_jf.h; }
                    float base = g_momHasGood ? sqrtf(g_momGood[0] * g_momGood[0] + g_momGood[2] * g_momGood[2])
                                              : sqrtf(g_jf.raw[0] * g_jf.raw[0] + g_jf.raw[2] * g_jf.raw[2]);
                    g_mom[0] += g_jf.u[0];
                    g_mom[1] += g_jf.u[1];
                    if (g_jf.anim != kJumpAnimStanding) {  // same cap as in the clip (JumpClipFallBrake)
                        float l = sqrtf(g_mom[0] * g_mom[0] + g_mom[1] * g_mom[1]);
                        float cap = fmaxf(base, sqrtf(g_jf.u[0] * g_jf.u[0] + g_jf.u[1] * g_jf.u[1]));
                        if (l > cap && l > 1e-4f) { g_mom[0] *= cap / l; g_mom[1] *= cap / l; }
                    }
                }
                if (jfNow && g_jf.prof) vy0 = g_jf.vy;  // the jump profile goes on below, on the same clock
                float mag = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
                if (mag > 1.f) mag = 1.f;
                if (!g_momAtk && !velCtl && mag >= 0.2f) {  // ciaglosc z dosuwaniem pozycji w locie (AirControlTick)
                    float ang = PhysF(ph, 0x4) + g_jumpTravelOff;
                    g_mom[0] -= sinf(ang) * g_airDrift * mag;
                    g_mom[1] -= cosf(ang) * g_airDrift * mag;
                }
                float len = sqrtf(g_mom[0] * g_mom[0] + g_mom[1] * g_mom[1]);
                if (g_fallSpeedFromGround && !g_momAtk && g_jumpGroundSpeed >= 0.f) {
                    float cap = g_jumpGroundSpeed * kFallSpeedMargin;
                    if (cap < kAirDriftStand) cap = kAirDriftStand;
                    if (len > cap && len > 1e-3f) {
                        Log("[%7lu ms] rozped: poziom %.2f -> %.2f m/s (predkosc przed skokiem %.2f)", now - g_t0, len, cap,
                            g_jumpGroundSpeed);
                        g_mom[0] *= cap / len;
                        g_mom[1] *= cap / len;
                        len = cap;
                    }
                }
                g_momVmax = len > kAirDriftStand ? len : kAirDriftStand;
                g_momVy = vy0 + g_momG * dt;  // nizej odejmujemy przed zapisem
                g_momYCarry = true;
                g_momActive = true;
                g_momFallAt = now;
                SetFallClamp(true);
                Log("[%7lu ms] rozped: spadanie od +%lu ms, poziom %.2f %.2f (%.2f m/s), pion %.2f (silnik %.2f), probek %d, ciecie %d, atak %d; "
                    "g %.1f, kept %.0f%%", now - g_t0, t, g_mom[0], g_mom[1], len, vy0, v[1], g_momN, g_momCut ? 1 : 0,
                    g_momAtk ? 1 : 0, g_momG, jfNow ? g_jf.h * 100.f : 100.f);
            }
        }
        if (g_momActive) {
            if (g_momAtk && !ph[0x32]) g_momAtkAir = true;
            if (g_momAtk && !g_momAtkAir && now - g_momFallAt < kAirAtkLiftMs) ph[0x1F3] = 1;  // wzlot po wczesnym ataku
            if (ph[0x32] && !ph[0x1F3]) {
                end = "ladowanie";
            } else if (!gravOff) {
                if (!g_momAtk && JumpFallCurrent()) {  // release brake in the fall: only the slowing is applied here
                    float h0 = g_jf.h, h1 = JumpReleaseStep(dt);
                    if (h1 < h0 && h0 > 1e-3f) { g_mom[0] *= h1 / h0; g_mom[1] *= h1 / h0; }
                    if (g_jf.anim == kJumpAnimStanding && g_jf.rawOk && StickNow() < kJumpReleaseStick) {
                        // standing jump: the drift dies out as in the clip (kAirCtlRelease)
                        float l = sqrtf(g_mom[0] * g_mom[0] + g_mom[1] * g_mom[1]), nl = l - kAirCtlRelease * dt;
                        float k = l > 1e-4f && nl > 0.f ? nl / l : 0.f;
                        g_mom[0] *= k;
                        g_mom[1] *= k;
                    }
                }
                float mag = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
                if (mag >= 0.2f) {  // galka: rozped dociaga do kierunku patrzenia (przod = -sin/-cos kata)
                    // after the jump clip the game no longer turns the character: the DLL does (AirTurnSpeed, as in ER)
                    if (g_airTurnSpeed > 0.f && !g_momAtk && (!g_momAnimOn || g_momCut)) AirTurnToStick(ph, dt);
                    float ang = PhysF(ph, 0x4) + g_jumpTravelOff;
                    float dx = -sinf(ang) * g_momVmax - g_mom[0], dz = -cosf(ang) * g_momVmax - g_mom[1];
                    float dl = sqrtf(dx * dx + dz * dz), step = kMomAirAccel * dt;
                    if (dl <= step || dl < 1e-4f) { g_mom[0] += dx; g_mom[1] += dz; }
                    else { g_mom[0] += dx / dl * step; g_mom[1] += dz / dl * step; }
                }
                float damp = PhysF(ph, 0xF0);  // silnik pomnozy przez to predkosc proxy w swobodnym spadaniu
                if (!(damp > 0.5f && damp <= 1.0f)) damp = 1.0f;
                v[0] = g_mom[0] / damp;
                v[2] = g_mom[1] / damp;
                *reinterpret_cast<float*>(ph + 0xD0) = g_mom[0];
                *reinterpret_cast<float*>(ph + 0xD8) = g_mom[1];
                if (g_momYCarry) {  // pion: ciag dalszy luku z animacji, dopoki silnik sam nie spada
                    float pv = 0.f;
                    if (!g_momAtk && JumpFallCurrent() && g_jf.prof &&
                        JumpProfileVy(PhysF(ph, 0x14) - g_jf.y0, dt, &pv)) {
                        g_momVy = pv;  // the jump's vertical profile (JumpProfileVy), as in the air mode before
                        g_jf.clk += dt;
                    } else {
                        g_momVy -= g_momG * dt;
                    }
                    if (g_momVy < -40.f) g_momVy = -40.f;
                    v[1] = g_momVy;
                    *reinterpret_cast<float*>(ph + 0xD4) = g_momVy;
                    // atak z wyskoku i profil skoku: pion nasz do ladowania
                    if (ph[0x1F0] && !g_momAtk && !(JumpFallCurrent() && g_jf.prof)) g_momYCarry = false;
                }
            }
        }
        // JumpClipToEnd: gravity (JT27) ends before the clip's braking frames, the momentum above already drives the
        // character, and the clip only shows the pose - it is ended near its last frame, airborne or not.
        if (g_jumpClipToEnd && !g_momCut && g_momAnimOn && !g_momAtk && !end && t >= MomCutMs(g_momAnim)) {
            g_momCut = true;
            doCut = true;
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        end = "wyjatek";
    }
    if (doCut && g_momCtx && g_origPlayAnim) {
        unsigned long long out[2] = {};
        for (int layer : {7, 23}) g_origPlayAnim(g_momCtx, out, -1, layer, 0, g_momA6, 0);
        g_jumpEnded = true;  // CancelLandingRollIfIdle nie konczy drugi raz
        g_momAnimOn = false;
        if (kDiag) Log("[%7lu ms] rozped: koniec animacji skoku %d po %lu ms (przed hamowaniem)", now - g_t0, g_momAnim, t);
    }
    if (end) AirMomentumEnd(end);
}

// --- Landing into a run / sprint ([Jump] LandToRun, test 2026-11-15) -----------------------------------------
// Player test 2026-11-15 ("still brakes after a run jump, builds up speed again after a sprint jump") and the log:
// in the air the speed is right (run 4.4 m/s, sprint 6.4), but on touchdown the game restarts the locomotion from a
// standstill: run 4.4 -> 1.2 m/s and back to 4.15 after ~0.4 s, sprint (B held) 6.4 -> 2.9 and sprinting again after
// ~0.45 s. After a short fall the game requests nothing on layer 7 (it only ends the fall pose on layers 8/24), so
// the base locomotion shows. Elden Ring plays Jump_Land_To_Run / Jump_Land_To_Dash there: clips that already carry
// the run / sprint speed. tools/add_land_anims.py adds them as 904 / 905; the DLL plays them on layers 7/23 from the
// clip time where they reach that speed (record +0x5C, see the jump attack section) and after g_landRunHoldMs hands
// over to the game with a blend - by then the locomotion under layer 7 has spun up (the game's state machine is in
// the move state and only layer 7 shows our clip). A longer fall where the game plays its own landing (1600-1799 on
// layer 8, e.g. 1750 = ER LandDefault) stays as it is: the player wants a short landing without running at once
// there (player preference, not measured from ER recordings). Standing and walking jumps keep the game's landing too.
constexpr int kLandRunAnim = 904, kLandDashAnim = 905;
// Run landings back / left / right while locked on (916-918, ER Jump_Land_To_Run_*): ER picks the landing by the move
// direction at the touchdown (JumpLandMoveDirection), not by the jump's.
constexpr int kLandRunDirBase = 915;
constexpr float kLandRunMinGroundSpeed = 2.8f;  // m/s before the jump (DSR walk < 2, run 4.15, sprint ~6)
constexpr float kLandRunMinStick = 0.5f;
constexpr DWORD kLandRunGameLandMs = 150;       // the game's landing animation this close to touchdown: keep it
constexpr DWORD kLandRunReplayMs = 200;         // the game's -1 on layer 7 this early: start ours once more
constexpr DWORD kLandRunReportMs = 800;         // diag: speed after the hand-over (covers the sprint floor window)
static int g_lrAnim = 0;                         // 904 / 905 while our landing plays
static DWORD g_lrAt = 0, g_lrHoldMs = 0;
static float g_lrStartT = 0.f;
static void* g_lrCtx = nullptr;
#if ER_DIAG == 1
static DWORD g_lrDumpUntil = 0;  // dev: animation channels from the landing into a run until 1.3 s later
#endif
static int g_lrA6 = 0;
static bool g_lrReplay = false;
static int g_lrReplays = 0, g_lrLowTicks = 0;
static DWORD g_lrGameLandAt = 0;                 // the game's own landing animation on layer 8
static int g_lrGameLandAnim = 0;
static DWORD g_lrHandAt = 0;                     // diag: hand-over time (0 = no report pending)
static float g_lrHandV = 0.f, g_lrMinV = 0.f, g_lrV100 = -1.f, g_lrV300 = -1.f;
static DWORD g_lrMinAt = 0;
// Root hold while the landing blends in (player test 2026-11-15: "a very strong slide when landing after a jump onto
// higher ground"). Log: in the first ~80 ms after the landing starts the root motion of the blend adds up the clip's
// skipped start (and the fading jump clip) - 905 went 2.5 -> 9.9 -> 13.6 -> 21 -> 51 m/s, ~1 m of slide; 904 up to
// 15 m/s. As in the jump attack time jump (AirAttackRootHold): +0x1F3 = 1 makes the controller take the velocity from
// +0xD0, which the DLL sets to the facing direction at the landing speed until the blend is over.
static float g_lrSpeed = 0.f;
static float g_lrTravelOff = 0.f;                // travel direction of the landing clip minus the facing (916-918)
// Landing while locked on: the facing is held at the stick's direction minus g_lrTravelOff (ChrPhysStepDetour), so the
// clip travels along the stick, diagonals too. The stick turned further than kLandSteerMaxDeg from the clip's direction
// ends the clip (ER allows the movement cancel there, JT11 from 0.13-0.17 s); the limit is a guess, not ER data.
static bool g_lrSteer = false;
static float g_lrYaw = 0.f;
constexpr float kLandSteerMaxDeg = 60.f;
static bool LandRunSteers() { return g_lrAnim != 0 && g_lrSteer; }
static bool LandRunDashes() { return g_lrAnim == kLandDashAnim; }
static DWORD g_lrHoldFrom = 0;
static bool g_lrHolding = false;

static int FloatBits(float f) { int i; memcpy(&i, &f, sizeof(i)); return i; }

static float LandRunSpeed() {  // horizontal proxy speed, -1 = unknown
    BYTE* ph = ChrPosData();
    if (!ph) return -1.f;
    __try {
        auto proxy = *reinterpret_cast<BYTE**>(ph + 0x38);
        if (reinterpret_cast<ULONG_PTR>(proxy) < 0x10000) return -1.f;
        auto v = reinterpret_cast<float*>(proxy + 0x60);
        return sqrtf(v[0] * v[0] + v[2] * v[2]);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return -1.f;
    }
}

static float StickMag() {
    float m = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
    return m > 1.f ? 1.f : m;
}

// Sprint key for the landing (player test 2026-11-16, keyboard after the pad stopped working: every sprint jump landed
// into a run and the sprint built up again). The learned roll key (g_rollKey) stays on the last device until three
// rolls teach it again - in the log it was the pad button 0x10D for 340 s while the player sprinted on 0x06. The game's
// own state works for any device: the hold timer of the roll / sprint key (input ctx +0x260, s, 0 = up) and the sprint
// flag (+0x1E4). Any of the three counts.
struct SprintKeyState { bool learned, flag; float hold; bool Any() const { return learned || flag || hold > 0.f; } };

static SprintKeyState SprintKeyNow() {
    SprintKeyState s{g_rollKey > 0 && g_keyDown[g_rollKey], false, 0.f};
    if (BYTE* in = g_inputCtx) {
        __try {
            s.hold = *reinterpret_cast<const float*>(in + 0x260);
            s.flag = in[0x1E4] == 1;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
    return s;
}

// Sprint ramp of the locomotion controller ((ChrCtrl+0x1A8)+0x1B8, s; the game sprints only above 0.3, full 0.4). It is
// 0 at every touchdown; while the sprint landing plays with the key held the DLL keeps it full, so the game's own
// locomotion under the landing clip is already sprinting at the hand-over (log 16.11 ~23:00: 0.00 -> 0.40, still 0.40
// at the hand-over). Only the ramp: ChrCtrl+0x1B0 is the movement switch and is never written (v3.6, 16.11).
constexpr float kSprintRampFull = 0.4f;
static BYTE* g_lrP3 = nullptr;  // ChrCtrl from the input handler (LandRunTick)

// Speed bridge after the hand-over ([Jump] LandDropBridge; player tests 16.11 ~23:00 / ~23:15 and their logs). The
// landing clip keeps driving the character after the DLL hands over (the -1 request with a blend does not stop it) and,
// where it ends, the speed drops for 2 physics steps: sprint 5.5 -> 2.42 m/s ~1.05 s after the touchdown, run
// 4.15 -> 1.20 (same frame-by-frame curve on every landing). The first fix (a fixed 5.5 m/s floor for sprint landings)
// removed it, but lifted the game's restart from a standstill after the character had left the ground again (1.07 ->
// 5.5 m/s for 11 steps = a slide). The bridge only covers a sudden drop: in the physics-step hook (ChrVelDetour), a
// horizontal speed under kLandBridgeDrop of the previous step's, with the character on the ground for at least
// kLandBridgeGroundSteps steps, is scaled back to the previous speed in the game's own direction, for at most
// kLandBridgeMaxSteps steps in a row. A standstill restart right after a touchdown, a stop at a wall (< 0.5 m/s) and
// everything in the air stay the game's. Open for kLandBridgeMs after the hand-over (904 and 905) while the stick is
// held; any game animation on layer 7 or 8 (jump, roll, attack, fall) closes it.
// Smoothing ([Jump] LandSmoothRate, player test 16.11 ~23:30: "a minimal jerk on almost every jump"; log of 45
// landings): when the 130 ms root hold ends, the landing clip's own speed takes over at once - run 4.60 -> 3.90 ->
// 4.25 -> 4.54 -> 4.77 m/s within 200 ms on almost every run landing, sprint 5.2-6.0 -> 6.37 in one step when the
// flight was slower; with the sprint released just before the touchdown the hold itself cut 6.95 -> 4.60. With the
// rate on, the window opens at the touchdown, the hold starts from the speed in the air, and on the ground (same
// conditions as the bridge) the horizontal speed changes by at most g_landSmoothStep per physics step, in the game's
// own direction; the bridge still covers the sudden drops first.
constexpr DWORD kLandBridgeMs = 900;
constexpr float kLandBridgeDrop = 0.6f, kLandBridgeMinPrev = 3.f, kLandBridgeMinSpeed = 0.5f;
constexpr int kLandBridgeGroundSteps = 6, kLandBridgeMaxSteps = 3;
static const char* const kLandHandOver = "hand-over to the game's locomotion";
static bool g_chrVelHooked = false;    // ChrVelDetour installed (InstallChrVelHook)
static bool g_lrBridge = false;        // window open (read by ChrVelDetour)
static DWORD g_lrBridgeAt = 0;         // hand-over time (0 = the landing still plays: no time limit yet)
static DWORD g_lrBridgeOpenAt = 0;
static float g_lrBridgePrev = 0.f;     // ChrVelDetour state: previous step's horizontal speed (after the bridge)
static int g_lrBridgeGround = 0, g_lrBridgeRun = 0;
static int g_lrBridgeHits = 0;         // diag: physics steps bridged in this window
static float g_lrBridgeGameMin = -1.f; // diag: lowest speed the game wanted in those steps
static int g_lrSmoothHits = 0;         // diag: physics steps limited by the smoothing
static float g_lrSmoothMaxCut = 0.f;   // diag: largest difference between the game's speed and the smoothed one

// Root hold through the same hook (see LandRunRootHold): horizontal velocity only, the vertical stays the game's.
static bool g_lrHoldDetour = false;
static float g_lrHoldV[2] = {0.f, 0.f};

static void LandBridgeOpen(DWORD now, bool handOver) {
    g_lrBridgeAt = handOver ? (now ? now : 1) : 0;
    if (g_lrBridge) return;  // already open since the touchdown: only the time limit starts
    g_lrBridgeOpenAt = now;
    g_lrBridgeHits = g_lrBridgeRun = g_lrSmoothHits = 0;
    g_lrBridgeGameMin = -1.f;
    g_lrSmoothMaxCut = 0.f;
    g_lrBridge = true;  // g_lrBridgePrev / g_lrBridgeGround run on in ChrVelDetour (also before the window)
}

static void LandBridgeEnd(const char* why) {
    if (!g_lrBridge) return;
    g_lrBridge = false;
    Log("[%7lu ms] land-to-run: speed bridge off after %lu ms (%s): bridged %d physics steps, game's lowest %.2f m/s; "
        "smoothed %d steps, largest cut %.2f m/s",
        GetTickCount() - g_t0, GetTickCount() - g_lrBridgeOpenAt, why, g_lrBridgeHits, g_lrBridgeGameMin, g_lrSmoothHits,
        g_lrSmoothMaxCut);
}

static float LandRunSprintRamp(bool fill) {  // returns the ramp before the write, -1 = unknown
    float r = -1.f;
    if (BYTE* p3 = g_lrP3) {
        __try {
            if (BYTE* mc = *reinterpret_cast<BYTE**>(p3 + 0x1A8)) {
                auto ramp = reinterpret_cast<float*>(mc + 0x1B8);
                r = *ramp;
                if (fill && r < kSprintRampFull) *ramp = kSprintRampFull;
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
    return r;
}

#if ER_DIAG == 1
// Locomotion probe (W-89, test 1zk; dev builds only, read only). The locomotion controller mc = ChrCtrl+0x1A8 (update
// FUN_1403a5030, Ghidra report work/analizy/ladowanie/reports/ghidra_lokomocja.md): +0x160 on (byte, 0 = only the
// reset block runs), +0x28C stick scale ramp (float 0..1, += dt / DAT_141c7966c, decides walk vs run with |stick|),
// +0x140 speed class (0 walk, 1 run, -1 none), +0x13C direction (0 forward), +0x1B8 sprint ramp (sprint above 0.3).
// FUN_1403a4fa0 and the +0x160 == 0 block zero both ramps. Hypothesis: the controller is off in the air and the
// touchdown turns it on with the ramp at 0, so the character walks ~0.4 s before running. A line on every change of
// +0x160 / +0x140 and on a ramp reset; every frame for 1.2 s after the controller turns on or a ramp reset.
static void LocoProbeTick(void* p3) {
    static int lastOn = -1, lastCls = -2;
    static float lastRamp = -1.f, lastRate = -12345.f;
    static DWORD winFrom = 0, winUntil = 0;
    if (!p3) return;
    int on = -1, cls = -2, dir = -2;
    float ramp = -1.f, sprint = -1.f, rate = -1.f;
    __try {
        BYTE* mc = *reinterpret_cast<BYTE**>(static_cast<BYTE*>(p3) + 0x1A8);
        if (reinterpret_cast<ULONG_PTR>(mc) < 0x10000) return;
        on = mc[0x160];
        cls = *reinterpret_cast<int*>(mc + 0x140);
        dir = *reinterpret_cast<int*>(mc + 0x13C);
        ramp = *reinterpret_cast<float*>(mc + 0x28C);
        sprint = *reinterpret_cast<float*>(mc + 0x1B8);
        rate = *reinterpret_cast<float*>(reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x1C7966C);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return;
    }
    DWORD now = GetTickCount();
    if (rate != lastRate) {
        Log("[%7lu ms] loco probe: stick scale ramp time DAT_141c7966c = %.3f s", now - g_t0, rate);
        lastRate = rate;
    }
    bool reset = lastRamp > 0.05f && ramp < lastRamp - 0.05f;
    if ((on && on != lastOn && lastOn >= 0) || reset) {
        winFrom = now ? now : 1;
        winUntil = now + 1200;
    }
    bool change = on != lastOn || cls != lastCls || reset;
    if (change || (winUntil && now < winUntil))
        Log("[%7lu ms] loco: on %d class %d dir %d stick scale %.3f sprint ramp %.3f | stick %.2f speed %.2f m/s%s "
            "(+%lu ms)", now - g_t0, on, cls, dir, ramp, sprint, StickMag(), LandRunSpeed(), reset ? " RESET" : "",
            winFrom ? now - winFrom : 0);
    lastOn = on;
    lastCls = cls;
    lastRamp = ramp;
}
#endif

// W-143 (2026-12-24; player: "after a sprint jump he slows down for a moment, then the animation starts from zero").
// The game stops a clip while it fades out (FUN_14043f270 takes each frame's step back) unless its channel has the byte
// +0x48. The channel gets it at the clip's start from ctx2+0x1485 (FUN_14043a900), which the game's movement states set
// in the frame they start a walk / run / guard-walk clip, so a run goes on under the next clip; the flush clears it. Our
// landing got it only when such a clip happened to start in the same frame: 905 -> sprint 17 of 21 times without, so for
// the 0.5 s blend the legs were a still pose mixed into the sprint. The landing clips are strides, so they ask for it as
// the game's own movement clips do.
constexpr int kAnimCtxKeepMoving = 0x1485;
static void LandRunPlay(float t) {
    unsigned long long out[2] = {};
    for (int layer : {7, 23}) g_origPlayAnim(g_lrCtx, out, g_lrAnim, layer, 0, FloatBits(g_landRunBlendInSec), 0);
#if ER_DIAG == 1
    g_landKeepMoving = GetPrivateProfileIntA("Jump", "LandKeepMoving", 1, g_iniFile) != 0;  // A/B in one session
#endif
    if (BYTE* ctx2 = AnimLayerRecord(g_lrCtx, 0)) __try {
        const BYTE was = ctx2[kAnimCtxKeepMoving];
        if (g_landKeepMoving) ctx2[kAnimCtxKeepMoving] = 1;
        Log("[%7lu ms] land-to-run: keep moving while fading out %d (the game's own flag %d)", GetTickCount() - g_t0,
            ctx2[kAnimCtxKeepMoving], was);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    for (int layer : {7, 23})
        if (BYTE* rec = AnimLayerRecord(g_lrCtx, layer)) __try {
            *reinterpret_cast<float*>(rec + 0x5C) = t;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// Player test 16.11 ~23:15 ("a slight slide after a jump down a bit, sprint and run; a strange pull after a run jump")
// and its log: the old hold (+0x1F3 with +0xD0, vertical -0.16 m/s) kept the character level for 130 ms, so on a
// downward slope or stairs it floated off the ground at once; the game went into its fall (1550) for 0.2-0.5 s and,
// after it, restarted the locomotion from a standstill (4.0 -> 1.0 m/s, back to 4.15 after 0.4 s). With the physics-step
// hook the hold sets only the horizontal velocity after the game computed the step (ChrVelDetour), so the vertical
// (ground following, gravity) stays the game's. Without the hook: the old way.
static void LandRunRootHold(bool on) {
    BYTE* ph = ChrPosData();
    if (!ph) return;
    __try {
        if (!on) {
            if (g_lrHolding && !g_lrHoldDetour) ph[0x1F3] = 0;
            g_lrHolding = false;
            g_lrHoldDetour = false;
            return;
        }
        float ang = PhysF(ph, 0x4) + g_lrTravelOff;  // facing: forward = (-sin, -cos)
        float vx = -sinf(ang) * g_lrSpeed, vz = -cosf(ang) * g_lrSpeed;
        if (g_chrVelHooked) {
            g_lrHoldV[0] = vx;
            g_lrHoldV[1] = vz;
            g_lrHoldDetour = true;
            g_lrHolding = true;
            return;
        }
        ph[0x1F3] = 1;
        auto d0 = reinterpret_cast<float*>(ph + 0xD0);
        d0[0] = vx; d0[1] = -0.16f; d0[2] = vz;  // -0.16 = the controller's own vertical speed on the ground
        auto proxy = *reinterpret_cast<BYTE**>(ph + 0x38);
        if (reinterpret_cast<ULONG_PTR>(proxy) >= 0x10000) {
            auto v = reinterpret_cast<float*>(proxy + 0x60);
            v[0] = vx; v[1] = -0.16f; v[2] = vz;
        }
        g_lrHolding = true;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// Stride phase at the hand-over (W-124; player test 2026-12-20 and 12-22: "stamps too fast for a moment after a run
// jump"). Cause (channel dump + foot heights): the game starts its run / sprint clips at local time 0 while the landing
// clip is in the middle of a stride, so one or two steps came 141-250 ms apart instead of ~350. The new locomotion
// channels get the local time at which their legs stand as in the landing clip. The game's own clip sync
// (FUN_14043d2e0, queue entry +0x14 == 1 -> FUN_14043f0a0) writes the same field, control +0x10.
// All times are measured from the clips (work/analizy/poza_kosci/loco_phase.py): the moment the feet pass each other
// along the travel axis, 'plus' = the left foot minus the right turns positive, 'minus' = negative. Every weapon stance
// (a00-a16) has the same times within 0.01 s, so one table serves them all.
struct StridePhase { int anim; float minus, plus, len; };
constexpr StridePhase kLocoStride[] = {
    {500, 0.332f, 0.716f, 0.733f}, {501, 0.697f, 0.362f, 0.733f}, {502, 0.705f, 0.298f, 0.733f}, {503, 0.404f, 0.007f, 0.733f},
    {510, 0.281f, 0.000f, 0.567f}, {515, 0.263f, 0.007f, 0.533f}, {517, 0.263f, 0.007f, 0.533f}, {519, 0.263f, 0.007f, 0.533f},
    {520, 0.343f, 0.727f, 0.733f}, {522, 0.343f, 0.727f, 0.733f}, {524, 0.343f, 0.727f, 0.733f},
    // the game has three sets of run / sprint clips, chosen by the weapon and the grip: 500-503 / 510 above, 550-553 / 760
    // and 560-563 / 770 (missing until W-143: the sprint after a landing then started at its frame 0)
    {550, 0.332f, 0.717f, 0.733f}, {551, 0.696f, 0.361f, 0.733f}, {552, 0.706f, 0.297f, 0.733f}, {553, 0.404f, 0.007f, 0.733f},
    {560, 0.382f, 0.797f, 0.800f}, {561, 0.760f, 0.383f, 0.800f}, {562, 0.783f, 0.365f, 0.800f}, {563, 0.456f, 0.785f, 0.800f},
    {760, 0.281f, 0.000f, 0.567f}, {770, 0.335f, 0.048f, 0.633f}};
// Landing clips: one foot crossing and the half stride after it (904: the clip ends before the next crossing, half stride
// of 500, the run it was cut to lead into; 918 likewise 503).
struct LandStride { int anim; bool plus; float at, half; };
constexpr LandStride kLandStride[] = {
    {904, false, 0.275f, 0.384f}, {905, true, 0.373f, 0.311f}, {916, true, 0.279f, 0.343f}, {917, true, 0.207f, 0.453f}, {918, false, 0.351f, 0.336f}};

static bool LocoTimeForLanding(int landAnim, float landT, int locoAnim, float* out) {
    for (const LandStride& l : kLandStride) {
        if (l.anim != landAnim) continue;
        for (const StridePhase& g : kLocoStride) {
            if (g.anim != locoAnim) continue;
            const float from = l.plus ? g.plus : g.minus, to = l.plus ? g.minus : g.plus;
            const float half = to > from ? to - from : to - from + g.len;
            const float u = (landT - l.at) / l.half;  // half strides since the crossing
            float t = fmodf(from + (u <= 1.f ? u * half : half + (u - 1.f) * (g.len - half)), g.len);
            *out = t < 0.f ? t + g.len : t;
            return true;
        }
    }
    return false;
}

constexpr int kStrideSyncTicks = 8;  // the game's locomotion channels show up 1-2 ticks after our -1
static int g_lrSyncTicks = 0, g_lrSyncAnim = 0;
static unsigned g_lrSyncDone[16] = {};  // generation of the channel already set

static void LandRunStrideSync() {
    if (g_lrSyncTicks <= 0) return;
    --g_lrSyncTicks;
    __try {
        BYTE* chans = AnimChannels(g_lrCtx);
        if (!chans) return;
        float landT = -1.f;
        bool moving = false;  // the fading landing clip goes on (LandKeepMoving); without the flag it stands still
        for (int i = 0; i < 16; i++) {
            BYTE* ch = chans + i * 0x78;
            BYTE* ctrl = *reinterpret_cast<BYTE**>(ch + 8);
            if (*reinterpret_cast<int*>(ch + 0x4C) == 3 && ChannelAnim(ch) % 10000 == g_lrSyncAnim && reinterpret_cast<ULONG_PTR>(ctrl) >= 0x10000) {
                landT = *reinterpret_cast<float*>(ctrl + 0x10);
                moving = ch[0x48] != 0;
            }
        }
        if (landT < 0.f) return;
        for (int i = 0; i < 16; i++) {
            BYTE* ch = chans + i * 0x78;
            const unsigned gen = *reinterpret_cast<unsigned short*>(ch + 2);
            BYTE* ctrl = *reinterpret_cast<BYTE**>(ch + 8);
            if (!gen || *reinterpret_cast<int*>(ch + 0x4C) != 2 || g_lrSyncDone[i] == gen || reinterpret_cast<ULONG_PTR>(ctrl) < 0x10000) continue;
            const int anim = ChannelAnim(ch);
            float* lt = reinterpret_cast<float*>(ctrl + 0x10);
            float t = 0.f;
            if (*lt > 0.1f || !LocoTimeForLanding(g_lrSyncAnim, moving ? landT : landT + *lt, anim % 10000, &t)) continue;
            g_lrSyncDone[i] = gen;
            Log("[%7lu ms] land-to-run: stride of %d at %.3f s -> locomotion %d on channel %d %.3f -> %.3f s", GetTickCount() - g_t0,
                g_lrSyncAnim, landT, anim, i, *lt, t);
            *lt = t;
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        g_lrSyncTicks = 0;
    }
}

static void LandRunEnd(const char* why, bool endAnim, float blend) {
    DWORD now = GetTickCount();
    LandRunRootHold(false);
    float v = LandRunSpeed();
    if (endAnim && g_lrCtx && g_origPlayAnim) {
        unsigned long long out[2] = {};
        for (int layer : {7, 23}) g_origPlayAnim(g_lrCtx, out, -1, layer, 0, FloatBits(blend), 0);
    }
    Log("[%7lu ms] land-to-run: %d ended after %lu ms (%s), speed %.2f m/s, sprint ramp %.2f", now - g_t0, g_lrAnim,
        now - g_lrAt, why, v, LandRunSprintRamp(false));
    if (endAnim) {
        g_lrSyncAnim = g_lrAnim;
        g_lrSyncTicks = kStrideSyncTicks;
        memset(g_lrSyncDone, 0, sizeof(g_lrSyncDone));
    }
    if (why != kLandHandOver) LandBridgeEnd(why);  // the hand-over keeps the window (time limit from now on)
    g_lrAnim = 0;
    g_lrReplay = false;
    if (kDiag && g_lrSteer) {  // check of LockedStickYaw against the game's own move vector (live again on the ground?)
        float s = 0.f;
        bool ok = LockedStickYaw(&s);
        Log("[%7lu ms] lock-on landing: travel %.0f, stick by the target %.0f%s, stick by the game %.0f", now - g_t0,
            WrapPi(g_lrYaw + g_lrTravelOff) * 57.29578f, s * 57.29578f, ok ? "" : " (none)", g_omniLastStickYaw * 57.29578f);
    }
    if (g_lrSteer && endAnim) JumpDirFaceTarget();
    g_lrSteer = false;
    if (kDiag && endAnim) {
        g_lrHandAt = now ? now : 1;
        g_lrHandV = v;
        g_lrMinV = 1e9f;
        g_lrV100 = g_lrV300 = -1.f;
    }
}

// Sprint jump soon after a sprint landing (player test 2026-11-29): while our 905 plays the game's move state is not
// sprint, so a jump pressed 0.2-0.5 s after the touchdown was the run jump 902 (4.8 m/s) and one after the hand-over
// the full 900 (7.1 m/s): a window with a 1/3 shorter jump that ended in a step. ER-inspired (player impression 29.11:
// right after a landing the next jump cannot go as far, without braking; linear ramp tuned by test, not measured from
// ER recordings): the sprint jump is used and its horizontal speed (root motion in ChrVelDetour, then the momentum
// sampled from it) rises smoothly from the run jump's share at the touchdown to full at the hand-over (g_lrHoldMs).
constexpr float kLandDashJumpMin = 0.67f;  // 902 / 900 horizontal clip speed ratio (4.77 / 7.10 m/s)
static bool LandDashJumpScale(float* scale) {
    if (g_origJump || g_lrAnim != kLandDashAnim || !g_chrVelHooked) return false;
    if (!SprintKeyNow().Any() || StickMag() < kLandRunMinStick) return false;
    DWORD t = GetTickCount() - g_lrAt;
    float k = g_lrHoldMs ? float(t) / float(g_lrHoldMs) : 1.f;
    if (k > 1.f) k = 1.f;
    *scale = kLandDashJumpMin + (1.f - kLandDashJumpMin) * k;
    Log("[%7lu ms] jump after a sprint landing: +%lu ms into 905 -> sprint jump 900 at %.0f%% horizontal speed",
        GetTickCount() - g_t0, t, *scale * 100.f);
    return true;
}

static void LandRunOnTouchdown(const char* how) {
    if (!g_landRunOn || !g_origPlayAnim || !g_momCtx || g_momAtk || g_airAtkState != kAtkNone) return;
    if (g_momAnim == kJumpAnimStanding || !IsJumpAnim(g_momAnim)) return;  // standing jump: the game's landing
    DWORD now = GetTickCount();
    float mag = StickMag();
    const bool locked = g_jumpDirOn && g_inputCtx && IsLockedOnRollable(g_inputCtx, g_omniP3);
    const char* skip = nullptr;
    if (JumpDirOf(g_momAnim) && !locked) skip = "lock-on released during a jump to the side";
    else if (g_lrGameLandAt && now - g_lrGameLandAt < kLandRunGameLandMs) skip = "the game's own landing after a longer fall";
    else if (mag < kLandRunMinStick) skip = "stick not held";
    else if (g_jumpGroundSpeed < kLandRunMinGroundSpeed) skip = "walking jump";
    if (skip) {
        Log("[%7lu ms] land-to-run: skipped (%s; jump %d, stick %.2f, speed before %.2f, game landing %d)", now - g_t0, skip,
            g_momAnim, mag, g_jumpGroundSpeed, g_lrGameLandAt && now - g_lrGameLandAt < kLandRunGameLandMs ? g_lrGameLandAnim : 0);
        return;
    }
    LandBridgeEnd("next landing");
    SprintKeyState key = SprintKeyNow();
    bool sprintKey = key.Any();
    bool dash = g_momAnim == kJumpAnimVanilla && sprintKey;
    int dir = 0;
    float stickYaw = 0.f;
    g_lrSteer = false;
    if (locked && !dash && LockedStickYaw(&stickYaw)) {
        if (BYTE* ph = ChrPosData()) __try {
            g_lrYaw = PhysF(ph, 0x4);
            dir = JumpDirection(stickYaw - g_lrYaw, 135.f);
            g_lrSteer = true;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
    g_lrTravelOff = JumpDirAngle(dir);
    g_lrAnim = dash ? kLandDashAnim : dir ? kLandRunDirBase + dir : kLandRunAnim;
    g_lrStartT = dash ? g_landDashStartSec : g_landRunStartSec;
    g_lrHoldMs = dash ? g_landDashHoldMs : g_landRunHoldMs;
    g_lrCtx = g_momCtx;
    g_lrA6 = g_momA6;
    g_lrAt = now;
#if ER_DIAG == 1
    g_lrDumpUntil = now + 1300;
#endif
    g_lrReplays = g_lrLowTicks = 0;
    g_lrReplay = false;
    g_lrSyncTicks = 0;
    g_lrHandAt = 0;
    g_jumpEnded = true;  // CancelLandingRollIfIdle must not end it
    g_airJumpAt = 0;     // air control off (it would still nudge the position until 950 ms)
    float v = LandRunSpeed();
    float lo = dash ? 5.2f : 3.6f, hi = dash ? 6.5f : 4.6f;  // clip speed right after the start time (ER 202125 / 202115)
    g_lrSpeed = v < lo ? lo : v > hi ? hi : v;
    LandRunPlay(g_lrStartT);
    g_lrHoldFrom = now;
    if (g_landSmoothStep > 0.f && g_chrVelHooked) LandBridgeOpen(now, false);  // smoothing from the touchdown
    if (g_landRunRootHoldMs) LandRunRootHold(true);
    float ramp = dash ? LandRunSprintRamp(true) : LandRunSprintRamp(false);
    Log("[%7lu ms] land-to-run: %d from %.2f s (%s; jump %d, stick %.2f, speed before the jump %.2f, now %.2f, held %.2f for %lu ms, "
        "sprint key %d: learned %d, game hold %.2f s, game flag %d; sprint ramp %.2f%s)",
        now - g_t0, g_lrAnim, g_lrStartT, how, g_momAnim, mag, g_jumpGroundSpeed, v, g_lrSpeed, g_landRunRootHoldMs,
        sprintKey ? 1 : 0, key.learned ? 1 : 0, key.hold, key.flag ? 1 : 0, ramp, dash ? " -> full" : "");
}

// Game requests (PlayAnimDetour, before the call). Our own requests go straight to g_origPlayAnim and do not come here.
// Returns true when the request must not reach the game's PlayAnim (the landing clip stays on layers 7/23).
//
// [Jump] LandKeepOnGameEnd (player test 16.11 ~23:55: "a clear arm jump on a jump up a ledge"; log: all 7 jumps up,
// +0.4 to +1.3 m, touched down at 688-704 ms while the jump clip still played, and in the same frame the game ended
// layers 7/23 (-1, the jump clip), taking our landing clip down with it; the replay one frame later blended in from the
// game's run pose shown in that frame, not from the jump pose). Within kLandRunReplayMs of the landing start the
// game's -1 on 7/23 is skipped: the game keeps the same state as after a landing from the flight loop, where it ends
// the jump clip in the air and the landing clip on 7/23 is never touched. 0 = the replay as before.
static bool LandRunOnPlayAnim(void* ctx, int anim, int layer) {
    if (!g_landRunOn || !ctx || ctx != g_momCtx) return false;
    DWORD now = GetTickCount();
    if (g_lrBridge && (layer == 7 || layer == 8) && anim >= 0) {
        char why[48];
        sprintf_s(why, "the game started %d on layer %d", anim, layer);
        LandBridgeEnd(why);
    }
    if (layer == 8 && anim >= 0 && anim % 10000 >= 1600 && anim % 10000 < 1800) {  // the game's own landing
        g_lrGameLandAt = now ? now : 1;
        g_lrGameLandAnim = anim;
        if (g_lrAnim && now - g_lrAt < kLandRunGameLandMs) LandRunEnd("the game started its own landing", true, 0.1f);
        return false;
    }
    if (!g_lrAnim || (layer != 7 && layer != 23)) return false;
    if (anim == -1 && now - g_lrAt < kLandRunReplayMs) {
        if (g_landKeepOnGameEnd) {
            if (layer == 7)
                Log("[%7lu ms] land-to-run: the game's end of layers 7/23 %lu ms after the start of %d skipped (the landing "
                    "stays)", now - g_t0, now - g_lrAt, g_lrAnim);
            return true;
        }
        if (layer == 7 && g_lrReplays < 1) {
            g_lrReplay = true;  // restarted in the next tick, from where it would be now
            return false;
        }
    }
    if (layer != 7) return false;
    char why[48];
    sprintf_s(why, "the game took layer 7: %d", anim);
    LandRunEnd(why, false, 0.f);
    return false;
}

// --- Standing landing after a jump (W-111, 2026-12-19) ------------------------------------------------------------
// A jump that does not hand over to a run landing (standing jump 901, or a run jump whose stick was let go / a walking
// jump) touched down with no landing clip at all: the ER jump clip ends in the air (901 at ~0.84 s), the game plays no
// landing under its 3.5 m light-landing height, so the legs went from the flight pose to the idle stance in two frames
// (frame-stepped in game, 19.12). ER plays Jump_Land_N_NormalHeight (a000_202100) there = our 909
// (tools/add_land_anims.py). Its ER windows: movement from 0.167 s, so the stick ends it from then on (the game's
// locomotion takes over with the default blend), the game's own request on layer 7 (attack, roll, item) ends it, and
// standing still it plays to its end (0.80 s; the TAE runs to 1.733 s).
// [Jump] LandStandAnim (g_landStandAnim, default 909)
// After a run jump (902) ER plays Jump_Land_F (a000_202110 = our 910) when the stick asks for less than a run: the
// clip's root motion runs out (2.0 -> 0.5 m/s) and movement is allowed from 0.233 s. Until 2026-12-22 the run jump got
// 909 as well (no root motion), and only a stick beyond 0.3 ended it - walking (keyboard Alt) gives 0.22, so the
// character stood still to the end of the clip (player test, W-125). Now the game's own locomotion decides: speed
// class 0 / 1 (ER: MoveSpeedLevel > 0).
constexpr int kLandFromRunAnim = 910;
constexpr DWORD kLandStandMoveMs = 167, kLandFromRunMoveMs = 233, kLandStandClipMs = 800;  // ER TAE 202100 / 202110; both clips 0.80 s
static int g_lstdAnim = 0;  // 909 / 910 while it plays
static void* g_lstdCtx = nullptr;
static int g_lstdA6 = 0;
static DWORD g_lstdAt = 0;  // 0 = not playing

static bool LocoWantsMove() {  // speed class of the game's locomotion controller: 0 walk, 1 run, -1 no movement
    if (!g_lrP3) return false;
    __try {
        BYTE* mc = *reinterpret_cast<BYTE**>(g_lrP3 + 0x1A8);
        return reinterpret_cast<ULONG_PTR>(mc) >= 0x10000 && mc[0x160] && *reinterpret_cast<int*>(mc + 0x140) >= 0;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
}

static void LandStandEnd(const char* why, bool endAnim, float blend) {
    if (!g_lstdAt) return;
    if (endAnim && g_lstdCtx && g_origPlayAnim) {
        unsigned long long out[2] = {};
        for (int layer : {7, 23}) g_origPlayAnim(g_lstdCtx, out, -1, layer, 0, FloatBits(blend), 0);
    }
    Log("[%7lu ms] standing landing: %d ended after %lu ms (%s)", GetTickCount() - g_t0, g_lstdAnim,
        GetTickCount() - g_lstdAt, why);
    g_lstdAt = 0;
}

static void LandStandOnTouchdown(const char* how) {
    if (!g_landRunOn || g_landStandAnim <= 0 || !g_origPlayAnim || !g_momCtx || g_momAtk || g_airAtkState != kAtkNone || g_lrAnim) return;
    if (!IsJumpAnim(g_momAnim)) return;
    DWORD now = GetTickCount();
    if (g_lrGameLandAt && now - g_lrGameLandAt < kLandRunGameLandMs) {
        Log("[%7lu ms] standing landing: skipped (the game's own landing %d)", now - g_t0, g_lrGameLandAnim);
        return;
    }
    g_lstdCtx = g_momCtx;
    g_lstdA6 = g_momA6;
    g_lstdAnim = g_landStandAnim == 909 && g_momAnim == kJumpAnimMoving ? kLandFromRunAnim : g_landStandAnim;
    unsigned long long out[2] = {};
    for (int layer : {7, 23}) g_origPlayAnim(g_lstdCtx, out, g_lstdAnim, layer, 0, FloatBits(g_landRunBlendInSec), 0);
    g_lstdAt = now ? now : 1;
    g_jumpEnded = true;  // CancelLandingRollIfIdle must not end it
    g_airJumpAt = 0;     // air control off
    Log("[%7lu ms] standing landing: %d (%s; jump %d, stick %.2f)", now - g_t0, g_lstdAnim, how, g_momAnim, StickMag());
}

// Game requests (PlayAnimDetour, before the call); true = keep it from the game's PlayAnim.
static bool LandStandOnPlayAnim(void* ctx, int anim, int layer) {
    if (!g_lstdAt || !ctx || ctx != g_lstdCtx) return false;
    DWORD now = GetTickCount();
    if (layer == 8 && anim >= 0 && anim % 10000 >= 1600 && anim % 10000 < 1800 && now - g_lstdAt < kLandRunGameLandMs) {
        LandStandEnd("the game started its own landing", true, 0.1f);
        return false;
    }
    if (layer != 7 && layer != 23) return false;
    // the game ends the jump clip on 7/23 in the touchdown frame when it lands while that clip still plays (a jump
    // onto higher ground); as with 904 ([Jump] LandKeepOnGameEnd) that end must not take the landing down
    if (anim == -1 && now - g_lstdAt < kLandRunReplayMs) return true;
    if (layer == 7) {
        char why[48];
        sprintf_s(why, "the game took layer 7: %d", anim);
        LandStandEnd(why, false, 0.f);
    }
    return false;
}

static void LandStandTick() {
    if (!g_lstdAt) return;
    DWORD t = GetTickCount() - g_lstdAt;
    if (t >= (g_lstdAnim == kLandFromRunAnim ? kLandFromRunMoveMs : kLandStandMoveMs) && LocoWantsMove()) LandStandEnd("stick", true, g_landRunBlendOutSec);
    else if (t >= kLandStandClipMs) LandStandEnd("clip over", true, g_landRunBlendOutSec);
}

// See kFallLoopBackMs: the ER loop 1551 still playing this long after the game asked for its fall loop = a real fall.
static void FallLoopBackTick() {
    if (!g_fallLoopAt || !g_origPlayAnim || !g_fallLoopCtx) return;
    DWORD now = GetTickCount();
    if (now - g_fallLoopAt < kFallLoopBackMs) return;
    g_fallLoopAt = 0;
    BYTE* ph = ChrPosData();
    bool ground = false;
    if (ph) __try { ground = ph[0x32] != 0; } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (ground || g_fallLoopCtx != g_playerAnimCtx) return;
    unsigned long long out[2] = {};
    g_fallLoopBack = true;
    for (int layer : {8, 24}) g_origPlayAnim(g_fallLoopCtx, out, kFallAnimGame, layer, 0, FloatBits(kFallLoopBackBlendSec), 0);
    Log("[%7lu ms] fall: long flight - %d -> %d (blend %.2f s)", now - g_t0, kFallAnimAfterJump, kFallAnimGame,
        kFallLoopBackBlendSec);
}

static void LandRunTick(void* p3) {
    LandStandTick();
    FallLoopBackTick();
    DWORD now = GetTickCount();
#if ER_DIAG == 1
    if (g_lrDumpUntil && now < g_lrDumpUntil) ChanDump(g_lrCtx, "land-to-run", now - g_lrAt, now);
#endif
    LandRunStrideSync();
    g_lrP3 = static_cast<BYTE*>(p3);
    if (g_lrBridge) {
        if (g_lrBridgeAt && now - g_lrBridgeAt >= kLandBridgeMs) LandBridgeEnd("window over");
        else if (StickMag() < 0.5f) LandBridgeEnd("stick released");
    }
    if (g_lrAnim) {
        if (g_lrAnim == kLandDashAnim && SprintKeyNow().Any()) LandRunSprintRamp(true);
        if (g_lrReplay) {
            g_lrReplay = false;
            ++g_lrReplays;
            float t = g_lrStartT + (now - g_lrAt) / 1000.f;
            LandRunPlay(t);
            g_lrHoldFrom = now;
            Log("[%7lu ms] land-to-run: the game ended %d after %lu ms - started again from %.2f s", now - g_t0, g_lrAnim,
                now - g_lrAt, t);
        }
        if (g_landRunRootHoldMs && now - g_lrHoldFrom < g_landRunRootHoldMs) LandRunRootHold(true);
        else if (g_lrHolding) LandRunRootHold(false);
        if (StickMag() < 0.2f) {
            if (++g_lrLowTicks >= 2) { LandRunEnd("stick released", true, g_landRunBlendOutSec); return; }
        } else {
            g_lrLowTicks = 0;
        }
        float stickYaw = 0.f;
        if (g_lrSteer && g_lrTravelOff != 0.f && !LockTargetChr(p3)) {  // the side clips only fit a locked-on run
            LandRunEnd("lock-on released", true, g_landRunBlendOutSec);
            return;
        }
        if (g_lrSteer && LockedStickYaw(&stickYaw) &&
            fabsf(WrapPi(stickYaw - g_lrTravelOff - g_lrYaw)) > kLandSteerMaxDeg * 0.017453293f) {
            LandRunEnd("stick turned away", true, g_landRunBlendOutSec);
            return;
        }
        if (now - g_lrAt >= g_lrHoldMs) {
            LandRunEnd(kLandHandOver, true, g_landRunBlendOutSec);
            if (g_chrVelHooked && (g_landDropBridge || g_landSmoothStep > 0.f)) LandBridgeOpen(now, true);
        }
        return;
    }
    if (!kDiag || !g_lrHandAt) return;
    DWORD t = now - g_lrHandAt;
    float v = LandRunSpeed();
    if (v >= 0.f && v < g_lrMinV) { g_lrMinV = v; g_lrMinAt = t; }
    if (t >= 100 && g_lrV100 < 0.f) g_lrV100 = v;
    if (t >= 300 && g_lrV300 < 0.f) g_lrV300 = v;
    if (t >= kLandRunReportMs) {
        Log("[%7lu ms] land-to-run: speed after the hand-over: at it %.2f, +100 ms %.2f, +300 ms %.2f, +%lu ms %.2f, lowest %.2f at +%lu ms",
            now - g_t0, g_lrHandV, g_lrV100, g_lrV300, t, v, g_lrMinV, g_lrMinAt);
        g_lrHandAt = 0;
    }
}

// --- Sonda fizyki skoku (tylko odczyt) --------------------------------------------------------
// Cel: ustalic, w ktorej klatce i w ktorym trybie ginie rozped przy skoku na nizsza polke.
// ChrPosData to kontroler fizyki postaci (analiza FUN_1402bbe40 / FUN_140379880, niezweryfikowana
// w grze): +0x32 na ziemi, +0x33 zbocze, +0x6D zachowaj predkosc w powietrzu, +0x1F0 swobodne
// spadanie, +0x1F2/+0x1F4 grawitacja wylaczona, +0x1F3, +0x1E4 skala grawitacji, +0x1B0/+0x1B4 czas
// w powietrzu, +0xF0 mnoznik XZ, +0xD0 predkosc z poprzedniej klatki, +0x38 hkpCharacterProxy
// (predkosc liniowa w proxy+0x60). Logujemy co klatke od zlecenia skoku przez kPhysProbeMs.
constexpr DWORD kPhysProbeMs = 2500;  // skok ~0.95 s + 1.5 s spadania/ladowania

static float PhysF(const BYTE* ph, int off) { return *reinterpret_cast<const float*>(ph + off); }

static void PhysProbeTick() {
    if (!g_physProbeAt) return;
    DWORD t = GetTickCount() - g_physProbeAt;
    if (t > kPhysProbeMs) { g_physProbeAt = 0; return; }
    BYTE* ph = ChrPosData();
    if (!ph) return;
    __try {
        auto proxy = *reinterpret_cast<BYTE**>(ph + 0x38);
        float vx = 0.f, vy = 0.f, vz = 0.f;
        bool hasProxy = reinterpret_cast<ULONG_PTR>(proxy) >= 0x10000;
        if (hasProxy) {
            auto v = reinterpret_cast<float*>(proxy + 0x60);
            vx = v[0]; vy = v[1]; vz = v[2];
        }
        Log("[%7lu ms] fiz +%4lums: ziemia %u zbocze %u | 6D %u 1F0 %u 1F2 %u 1F3 %u 1F4 %u | graw %.2f xz* %.2f | "
            "t_pow %.2f/%.2f | poz %.2f %.2f %.2f | v_proxy %s%.2f %.2f %.2f (xz %.2f) | v_poprz %.2f %.2f %.2f",
            GetTickCount() - g_t0, t, ph[0x32], ph[0x33], ph[0x6D], ph[0x1F0], ph[0x1F2], ph[0x1F3], ph[0x1F4],
            PhysF(ph, 0x1E4), PhysF(ph, 0xF0), PhysF(ph, 0x1B0), PhysF(ph, 0x1B4), PhysF(ph, 0x10), PhysF(ph, 0x14), PhysF(ph, 0x18),
            hasProxy ? "" : "(brak proxy) ", vx, vy, vz, sqrtf(vx * vx + vz * vz), PhysF(ph, 0xD0), PhysF(ph, 0xD4), PhysF(ph, 0xD8));
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        g_physProbeAt = 0;  // zly wskaznik - nie probujemy co klatke
    }
}

// --- Sonda dwoch pozostalych funkcji zlecania animacji (0x37A120, 0x37A170) ------------------
// Hipoteza: animacje tylko gornej czesci ciala (np. tarcza w marszu) ida jedna z nich. Logujemy
// argumenty (max 400 wpisow), zeby porownac z 0x37A040. Sygnatura nieznana - 8 argumentow.
using SubmitFn = void*(__fastcall*)(void*, void*, long long, long long, long long, long long, long long, long long);
static SubmitFn g_origSubmitB = nullptr, g_origSubmitC = nullptr;
static int g_submitLogLeft = 400;

static void LogSubmit(const char* tag, long long a3, long long a4, long long a5, long long a6) {
    if (g_submitLogLeft-- > 0)
        Log("[%7lu ms] %s a3=%lld a4=%lld a5=%lld a6=%lld", GetTickCount() - g_t0, tag, a3, a4, a5, a6);
}
static void* __fastcall SubmitBDetour(void* c, void* o, long long a3, long long a4, long long a5, long long a6, long long a7, long long a8) {
    LogSubmit("Submit120", a3, a4, a5, a6);
    return g_origSubmitB(c, o, a3, a4, a5, a6, a7, a8);
}
static void* __fastcall SubmitCDetour(void* c, void* o, long long a3, long long a4, long long a5, long long a6, long long a7, long long a8) {
    LogSubmit("Submit170", a3, a4, a5, a6);
    return g_origSubmitC(c, o, a3, a4, a5, a6, a7, a8);
}

static void InstallSubmitProbes() {
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    static const BYTE kB[] = {0x40, 0x53, 0x48, 0x83, 0xEC, 0x30, 0x48, 0x8B, 0x49, 0x20};
    static const BYTE kC[] = {0x40, 0x53, 0x48, 0x83, 0xEC, 0x50, 0x48, 0x8B, 0x49, 0x20};
    struct { BYTE* at; const BYTE* pro; void* det; void** orig; const char* name; } hooks[] = {
        {base + 0x37A120, kB, reinterpret_cast<void*>(&SubmitBDetour), reinterpret_cast<void**>(&g_origSubmitB), "0x37A120"},
        {base + 0x37A170, kC, reinterpret_cast<void*>(&SubmitCDetour), reinterpret_cast<void**>(&g_origSubmitC), "0x37A170"},
    };
    for (auto& h : hooks) {
        if (memcmp(h.at, h.pro, sizeof(kB)) != 0) { Log("sonda %s: nieoczekiwane bajty - pomijam", h.name); continue; }
        MH_STATUS st = MH_CreateHook(h.at, h.det, h.orig);
        if (st == MH_OK) st = MH_EnableHook(h.at);
        Log("sonda zlecania animacji %s: %s", h.name, MH_StatusToString(st));
    }
}

// --- Player memory regions (DrinkActive, HangProbeTick) ---------------------------------------
// Chain: [WorldChrMan @0x1C77E50]+0x68 -> PlayerIns; +0x68 PlayerCtrl; PlayerCtrl+0x48 ActionCtrl.
struct MemRegion { const char* name; BYTE* ptr; size_t size; };
constexpr size_t kSnapSize = 0x800;

static bool PlayerRegions(MemRegion out[3]) {
    __try {
        auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
        auto worldChr = *reinterpret_cast<BYTE**>(base + 0x1C77E50);
        if (!worldChr) return false;
        auto player = *reinterpret_cast<BYTE**>(worldChr + 0x68);
        if (!player) return false;
        auto ctrl = *reinterpret_cast<BYTE**>(player + 0x68);
        auto action = ctrl ? *reinterpret_cast<BYTE**>(ctrl + 0x48) : nullptr;
        out[0] = {"PlayerIns", player, kSnapSize};
        out[1] = {"PlayerCtrl", ctrl, kSnapSize};
        out[2] = {"ActionCtrl", action, kSnapSize};
        return ctrl && action;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
}

#include "air_probe.h"
#include "pose_probe.h"
#include "foot_ik.h"  // ankle blend for the game's foot IK on / off (W-122)

// --- Hang probe (ER_DIAG only, read-only) -------------------------------------------------------
// The "hang": the player stands frozen with no full-body animation while a direction is held, until a hit
// ends it (log 2026-11-13: 4.7 s after a roll ended; position and velocity constant, on the ground). The
// cause is unknown. This probe keeps a snapshot of the three player regions from the last frame the
// player was really walking, and when the frozen state lasts kHangAfterMs it logs every dword that
// differs, plus the input and DLL state. Compare several reports: fields that differ every time are the
// candidates (the drink probe found the action permissions the same way: ActionCtrl+0x1A0..0x1B7).
constexpr DWORD kHangAfterMs = 1200;  // 600 gave false alarms (standing up, short game-side holds)
static BYTE g_walkSnap[3][kSnapSize];
static bool g_walkSnapOk = false;

static void HangProbeTick(const BYTE* ctx, void* p3) {
    static float lastX = 0.f, lastZ = 0.f;
    static DWORD frozenSince = 0;
    static bool reported = false;
    BYTE* pos = ChrPosData();
    MemRegion r[3];
    if (!pos || !PlayerRegions(r)) return;
    float x = 0.f, z = 0.f;
    __try {
        x = *reinterpret_cast<float*>(pos + 0x10);
        z = *reinterpret_cast<float*>(pos + 0x18);
    } __except (EXCEPTION_EXECUTE_HANDLER) { return; }
    float step = sqrtf((x - lastX) * (x - lastX) + (z - lastZ) * (z - lastZ));
    lastX = x; lastZ = z;
    float mag = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
    DWORD now = GetTickCount();
    bool wantsMove = mag > 0.5f && g_mainAnim == -1 && !g_airAtkMoveLock;
    if (!wantsMove || step > 0.004f) {
        if (reported && frozenSince)
            Log("[%7lu ms] HANG probe: over after %lu ms (main anim %d, step %.3f m, axes %.2f %.2f)", now - g_t0,
                now - frozenSince, g_mainAnim, step, g_axis[0], g_axis[1]);
        frozenSince = 0;
        reported = false;
        if (wantsMove && step > 0.01f && step < 1.0f && !PlayerHitReacting() && g_itemUpperAnim == -1) {
            __try {
                for (int i = 0; i < 3; ++i) memcpy(g_walkSnap[i], r[i].ptr, kSnapSize);
                g_walkSnapOk = true;
            } __except (EXCEPTION_EXECUTE_HANDLER) {}
        }
        return;
    }
    if (!frozenSince) frozenSince = now ? now : 1;
    if (reported || now - frozenSince < kHangAfterMs) return;
    reported = true;
    int lockFree = -1, stamina = -1;
    DWORD chrFlags = 0;
    __try {
        auto b = static_cast<const BYTE*>(p3);
        lockFree = b[0x21D];
        auto chr = *reinterpret_cast<BYTE* const*>(b + 0x10);
        if (reinterpret_cast<ULONG_PTR>(chr) >= 0x10000) {
            stamina = *reinterpret_cast<const int*>(chr + 0x3F8);
            chrFlags = *reinterpret_cast<const DWORD*>(chr + 0x524);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    Log("[%7lu ms] HANG probe: frozen %lu ms with a direction held (axes %.2f %.2f) | hit anim L11 %d, item anim L6 %d, "
        "drink %d, omni active %d armed %d | free-move %d stamina %d chr+0x524 %08lX", now - g_t0, now - frozenSince,
        g_axis[0], g_axis[1], g_playerDmgAnim, g_itemUpperAnim, DrinkActive() ? 1 : 0, g_omniActive ? 1 : 0,
        g_omniArmed ? 1 : 0, lockFree, stamina, chrFlags);
    __try {
        for (int from = 0x84; from < 0xD0; from += 0x26) {  // two lines: the log keeps 240 characters per line
            char line[3 * 0x26 + 8];
            int n = 0;
            for (int o = from; o < from + 0x26 && o < 0xD0; ++o) n += sprintf_s(line + n, sizeof(line) - n, "%02X ", ctx[o]);
            Log("  input ctx from +0x%02X: %s", from, line);
        }
        Log("  input ctx +0x1C4 %02X  +0x1E4 %02X  +0x224 %d  +0x260 %.3f  +0x324 %.3f  +0x328 %02X  +0x329 %02X  +0x350 %02X",
            ctx[0x1C4], ctx[0x1E4], *reinterpret_cast<const int*>(ctx + 0x224), *reinterpret_cast<const float*>(ctx + 0x260),
            *reinterpret_cast<const float*>(ctx + 0x324), ctx[0x328], ctx[0x329], ctx[0x350]);
        Log("  physics: ground %d slope %d +6D %d +1F0 %d +1F2 %d +1F3 %d +1F4 %d gravity scale %.2f", pos[0x32], pos[0x33],
            pos[0x6D], pos[0x1F0], pos[0x1F2], pos[0x1F3], pos[0x1F4], *reinterpret_cast<float*>(pos + 0x1E4));
        if (!g_walkSnapOk) { Log("  no walking snapshot yet - nothing to compare"); return; }
        for (int i = 0; i < 3; ++i) {
            int shown = 0;
            for (size_t o = 0; o + 4 <= kSnapSize && shown < 60; o += 4) {
                DWORD a = *reinterpret_cast<DWORD*>(&g_walkSnap[i][o]);
                DWORD b = *reinterpret_cast<DWORD*>(r[i].ptr + o);
                if (a != b) { Log("  hang diff %s+0x%03zX: walk=%08lX hang=%08lX", r[i].name, o, a, b); ++shown; }
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// --- Wolny chod w trakcie picia (ER-inspired) ------------------------------------------------
// Osie ruchu (klawiatura/pad) gra pobiera funkcjami 0x1A3700 i 0x1A3750 (zrodlo: DSROmniRoll;
// zwracaja float w xmm0). W trakcie picia ograniczamy dlugosc wektora ruchu do kDrinkMoveCap -
// gra sama wybiera wtedy wolny chod (wartosc dobrana testem; W-22: ER 1.85 m/s vs mod 2.35 m/s).
constexpr float kDrinkMoveCap = 0.45f;
using AxisFn = float(__fastcall*)(void*);
static AxisFn g_origAxisA = nullptr, g_origAxisB = nullptr;
// g_axis zadeklarowane wyzej (uzywa tez sterowanie w locie)

// Picie aktywne wg pamieci gry: ID biezacej animacji akcji w ActionCtrl (+0x78; w innej sesji
// sonda pokazala +0x80 - sprawdzamy oba) w zakresie animacji picia 7585-7588. Z ESD Simple Estus
// Walking picie idzie ChangeUpperBodyAnim, ktore omija obserwowany PlayAnim (0x37A040).
// 7587 (odlozenie flaszki) trwa w TAE 2.63 s, ale od ~0.53 s mozna ja przerwac ruchem (JT11) -
// po tym czasie zdejmujemy ograniczenie, zeby powrot do biegu/sprintu nie byl opozniony.
// 2026-11-12: cancel windows of 7587 moved to ER TAE times (ER 50111 / 50112, movement JT11 from 0.30 s,
// tools\apply_estus_walk.py); walk limit lifted at the same 0.30 s mark.
constexpr DWORD kDrinkEndReleaseMs = 300;
constexpr DWORD kDrinkPartMaxMs = 3000;
// 7586 (the sip) repeats with the same ID when the player chains drinks, so the value in ActionCtrl does not
// change and the 3 s failsafe used to lift the cap after 5-6 sips. A chain gets a long limit instead; a drink
// broken by another full-body animation is detected directly (g_itemBrokenAt, set in PlayAnimDetour).
constexpr DWORD kDrinkChainMaxMs = 22000;

// Item animations the patched ESD plays on the upper body: Estus 7585-7589, crushed items 7500 (souls)
// and 7501 (humanity).
static bool IsItemWalkAnim(int a) { return (a >= 7585 && a <= 7589) || a == 7500 || a == 7501; }
static DWORD ItemPartMaxMs(int a) {
    switch (a) {
        case 7586: return kDrinkChainMaxMs;
        case 7500: return 2600;  // TAE length 2.10 s
        case 7501: return 4700;  // TAE length 4.13 s
        default: return kDrinkPartMaxMs;
    }
}

// Called from PlayAnimDetour: a full-body animation of the player started while an item animation was in
// ActionCtrl - the item use is over, whatever stale value the game leaves behind.
static void TrackItemBreak(int animId, int layer) {
    if (layer != 7 || animId < 0 || IsItemWalkAnim(animId)) return;
    DWORD now = GetTickCount();
    g_itemBrokenAt = now ? now : 1;
}

static bool DrinkActive() {
    static int lastAnim = -1;
    static DWORD lastAnimSince = 0;
    if (g_origEstus) return false;  // [Original] Estus: the game drinks standing, no slow-walk cap
    MemRegion r[3];
    if (!PlayerRegions(r)) return false;
    int anim = -1;
    __try {
        for (int off : {0x78, 0x80}) {
            int a = *reinterpret_cast<int*>(r[2].ptr + off);
            if (IsItemWalkAnim(a)) { anim = a; break; }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    if (anim != lastAnim) {
        // Diagnostic: how long each drink stage really lasted (shows whether the TAE cancel windows of
        // 7587 end the state early or the state waits for the end of the animation, 1.33 s).
        Log("[%7lu ms] drink stage: %d -> %d after %lu ms", GetTickCount() - g_t0, lastAnim, anim,
            GetTickCount() - lastAnimSince);
        lastAnim = anim;
        lastAnimSince = GetTickCount();
    }
    DWORD held = GetTickCount() - lastAnimSince;
    if (anim == 7587 && held > kDrinkEndReleaseMs) return false;
    // Broken by another full-body animation after this stage started (hit, roll, attack).
    if (anim != -1 && g_itemBrokenAt && static_cast<LONG>(g_itemBrokenAt - lastAnimSince) > 0) return false;
    // Bezpiecznik: po przerwanym piciu (trafienie) gra zostawia w ActionCtrl stara wartosc -
    // zadna czesc picia nie trwa > ~2.5 s, wiec dluzej = picie juz sie nie toczy.
    if (anim != -1 && held > ItemPartMaxMs(anim)) {
        static int warnedFor = -1;
        if (warnedFor != anim) {
            Log("[%7lu ms] picie: wartosc %d w ActionCtrl od %lu ms - uznaje za zakonczone (bezpiecznik)",
                GetTickCount() - g_t0, anim, held);
            warnedFor = anim;
        }
        return false;
    }
    return anim != -1;
}

static float CapAxis(int idx, float v) {
    g_axis[idx] = v;
    if (g_airAtkMoveLock && !(g_inInputHandler && g_landInputQueue))
        return 0.f;  // recovery po ladowaniu ataku z wyskoku (g_axis trzyma surowa wartosc)
    static bool wasActive = false;
    bool active = DrinkActive();
    if (active != wasActive) {
        Log("[%7lu ms] picie (ActionCtrl): %s", GetTickCount() - g_t0, active ? "start - wolny chod" : "koniec");
        wasActive = active;
    }
    if (!active) return v;
    float mag = sqrtf(g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1]);
    return mag > kDrinkMoveCap ? v * (kDrinkMoveCap / mag) : v;
}
static float __fastcall AxisADetour(void* p) { return CapAxis(0, g_origAxisA(p)); }
static float __fastcall AxisBDetour(void* p) { return CapAxis(1, g_origAxisB(p)); }

static void InstallDrinkSlowWalk() {
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    static const BYTE kPro[] = {0x48, 0x83, 0xEC, 0x38, 0x48, 0x8B, 0x05};
    struct { BYTE* at; void* det; void** orig; const char* name; } hooks[] = {
        {base + 0x1A3700, reinterpret_cast<void*>(&AxisADetour), reinterpret_cast<void**>(&g_origAxisA), "0x1A3700"},
        {base + 0x1A3750, reinterpret_cast<void*>(&AxisBDetour), reinterpret_cast<void**>(&g_origAxisB), "0x1A3750"},
    };
    for (auto& h : hooks) {
        if (memcmp(h.at, kPro, sizeof(kPro)) != 0) { Log("os ruchu %s: nieoczekiwane bajty - pomijam", h.name); continue; }
        MH_STATUS st = MH_CreateHook(h.at, h.det, h.orig);
        if (st == MH_OK) st = MH_EnableHook(h.at);
        Log("os ruchu %s (wolny chod przy piciu): %s", h.name, MH_StatusToString(st));
    }
}

// Wolane co klatke z handlera wejscia (watek gry).
static void CancelLandingRollIfIdle() {
    if (g_jumpEnded || !g_jumpAnimCtx || !g_origPlayAnim) return;
    DWORD since = GetTickCount() - g_lastJumpInject;
    if (since < kLandingCancelMs && !g_jumpLanded) return;
    g_jumpEnded = true;
    if (since > kLandingCancelMs + 500) return;  // za pozno (np. pauza) - nie ruszamy
    unsigned long long out[2] = {};
    for (int layer : {7, 23})
        g_origPlayAnim(g_jumpAnimCtx, out, -1, layer, 0, g_jumpAnimArg6, 0);
    Log("[%7lu ms] ladowanie bez inputu: wymuszone zakonczenie skoku po %lu ms", GetTickCount() - g_t0, since);
}

static void ForceEndPlayerAnim() {
    if (!g_rollCtx || !g_origPlayAnim) return;
    unsigned long long out[2] = {};
    for (int layer : {7, 23}) g_origPlayAnim(g_rollCtx, out, -1, layer, 0, g_rollA6, 0);
    Log("[%7lu ms] ===== F9: wymuszony koniec animacji gracza (7 i 23) =====", GetTickCount() - g_t0);
}

static void InstallRollPressHook() {
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x1A46B0;
    if (target[0] == 0xE9 || (target[0] == 0xFF && target[1] == 0x25)) {
        Log("bufor uniku: FUN_1401a46b0 juz zahookowana przez inny modul - bufor wylaczony");
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&RollPressDetour), reinterpret_cast<void**>(&g_origRollPress));
    if (st == MH_OK) st = MH_EnableHook(target);
    if (st != MH_OK) g_origRollPress = nullptr;
    Log("bufor uniku: hook wcisniecia uniku @0x1A46B0: %s", MH_StatusToString(st));
}

static void InstallPlayAnimProbe() {
    static const BYTE kPrologue[] = {0x48, 0x89, 0x5C, 0x24, 0x08, 0x48, 0x89, 0x6C, 0x24, 0x10, 0x48, 0x89, 0x74, 0x24, 0x18, 0x57};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x37A040;
    if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("sonda PlayAnim: nieoczekiwane bajty @0x37A040 - pomijam");
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&PlayAnimDetour), reinterpret_cast<void**>(&g_origPlayAnim));
    if (st == MH_OK) st = MH_EnableHook(target);
    Log("sonda PlayAnim @0x37A040: %s", MH_StatusToString(st));
}

static void InstallInputProbe() {
    static const BYTE kPrologue[] = {0x48, 0x8B, 0xC4, 0x55, 0x56, 0x57, 0x41, 0x54, 0x41, 0x55, 0x41, 0x56};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x396860;
    // DSROmniRoll hookuje te sama funkcje z opoznieniem i wymaga oryginalnych bajtow - gdy jest
    // zaladowany, czekamy na jego hook i zakladamy nasz na wierzchu (MinHook relokuje jego skok).
    if (GetModuleHandleA("DSROmniRoll.dll")) {
        Log("sonda wejscia: wykryto DSROmniRoll - czekam na jego hook @0x396860");
        for (int i = 0; i < 240 && memcmp(target, kPrologue, sizeof(kPrologue)) == 0; ++i) Sleep(500);
        if (memcmp(target, kPrologue, sizeof(kPrologue)) == 0) {
            Log("sonda wejscia: OmniRoll nie zalozyl hooka w 120 s - zakladam nasz");
        } else if (target[0] != 0xE9 && !(target[0] == 0xFF && target[1] == 0x25)) {
            Log("sonda wejscia: nieznany poczatek funkcji (%02X %02X) - pomijam", target[0], target[1]);
            return;
        } else {
            Log("sonda wejscia: hook OmniRoll obecny (%02X) - dokladam nasz", target[0]);
        }
    } else if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("sonda wejscia: nieoczekiwane bajty @0x396860 - pomijam (inny build?)");
        return;
    }
    g_t0 = GetTickCount();
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&InputDetour), reinterpret_cast<void**>(&g_origInput));
    if (st == MH_OK) st = MH_EnableHook(target);
    Log("sonda wejscia @0x396860: %s", MH_StatusToString(st));
}

// Diagnostyka pada: co 5 s loguje, czy xinput1_3 gry widzi kontroler w slotach 0-3 i czy dane
// sie zmieniaja (dwPacketNumber). Zmiany stanu loguje od razu, stan staly - co 30 s.
static DWORD WINAPI PadDiagThread(LPVOID) {
    Sleep(60000);  // nie ruszamy XInput w trakcie startu gry (podejrzenie wplywu na wykrywanie pada)
    using GetStateFn = DWORD(WINAPI*)(DWORD, XINPUT_STATE*);
    GetStateFn getState = nullptr;
    for (int i = 0; i < 60 && !getState; ++i) {
        if (HMODULE m = GetModuleHandleA("xinput1_3.dll"))
            getState = reinterpret_cast<GetStateFn>(GetProcAddress(m, "XInputGetState"));
        if (!getState) Sleep(1000);
    }
    if (!getState) { Log("pad-diag: xinput1_3.dll nie zaladowany przez gre po 60 s"); return 0; }
    char last[64] = "";
    for (int tick = 0;; ++tick) {
        char now[64];
        int len = 0;
        for (DWORD slot = 0; slot < 4; ++slot) {
            XINPUT_STATE xs{};
            DWORD r = getState(slot, &xs);
            len += sprintf_s(now + len, sizeof(now) - len, " %lu:%s", slot, r == ERROR_SUCCESS ? "OK" : "--");
        }
        XINPUT_STATE s0{};
        DWORD packet = getState(0, &s0) == ERROR_SUCCESS ? s0.dwPacketNumber : 0;
        if (strcmp(now, last) != 0 || tick % 6 == 0)
            Log("[%7lu ms] pad-diag sloty%s, pakiet slot0=%lu", GetTickCount() - g_t0, now, packet);
        strcpy_s(last, now);
        Sleep(5000);
    }
}

#include "enemy_walk.h"
#if ER_DIAG != 0
#include "debug_panel.h"
#include "window_mode.h"  // no exclusive fullscreen while the panel is on: it would cover the panel's text
#endif
#include "enemy_tempo.h"


// Roll-scoped Havok yaw hold around FUN_1402bb150 (RVA 0x2BB150: character physics & yaw step).
// Ensures root motion rotation (FUN_1402bbe40) and yaw integration (FUN_1402bc380) use exact OmniRoll yaw
// from Frame 0 through kOmniHoldSec without modifying input, camera, or lock-on state.
using ChrPhysStepFn = void(__fastcall*)(BYTE* posData, float dt);
static ChrPhysStepFn g_origChrPhysStep = nullptr;

static void __fastcall ChrPhysStepDetour(BYTE* posData, float dt) {
    if (g_faceHold > 0 && posData && posData == ChrPosData()) {  // [Roll] AttackFaceTarget: turn held a few steps
        __try {
            *reinterpret_cast<float*>(posData + 0x04) = g_faceYaw;
            *reinterpret_cast<float*>(posData + 0x144) = 0.0f;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
        g_origChrPhysStep(posData, dt);
        __try {
            *reinterpret_cast<float*>(posData + 0x04) = g_faceYaw;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
        --g_faceHold;
        return;
    }
    if (g_jumpDirHold && posData && posData == ChrPosData()) {  // [Jump] LockOnDirections
        if (!g_momAnimOn) {
            g_jumpDirHold = false;  // the clip ended (or a jump attack took over)
        } else {
            const float d = dt > 0.0f && dt < 0.2f ? dt : 0.0f;
            g_jumpDirClk += d;
            float want = 0.0f;
            const float step = JumpDirTurnRate(g_jumpDir, g_jumpDirClk) * 0.017453293f * d;
            if (step > 0.0f && (g_jumpDir == kJumpDirSprint ? LockedStickYaw(&want) : LockTargetYaw(g_omniP3, &want))) {
                const float diff = WrapPi(want - g_jumpDirYaw);
                g_jumpDirYaw = fabsf(diff) <= step ? want : WrapPi(g_jumpDirYaw + (diff > 0.0f ? step : -step));
            }
            __try {
                *reinterpret_cast<float*>(posData + 0x04) = g_jumpDirYaw;
                *reinterpret_cast<float*>(posData + 0x144) = 0.0f;
            } __except (EXCEPTION_EXECUTE_HANDLER) {}
            g_origChrPhysStep(posData, dt);
            __try {
                *reinterpret_cast<float*>(posData + 0x04) = g_jumpDirYaw;
                *reinterpret_cast<float*>(posData + 0x144) = 0.0f;
            } __except (EXCEPTION_EXECUTE_HANDLER) {}
            return;
        }
    }
    if (LandRunSteers() && posData && posData == ChrPosData()) {  // landing while locked on: travel along the stick
        float stickYaw = 0.0f;
        const float step = kJumpDirLandDps * 0.017453293f * (dt > 0.0f && dt < 0.2f ? dt : 0.0f);
        if (LockedStickYaw(&stickYaw)) {
            const float diff = WrapPi(stickYaw - g_lrTravelOff - g_lrYaw);
            g_lrYaw = WrapPi(g_lrYaw + (fabsf(diff) <= step ? diff : diff > 0.0f ? step : -step));
        }
        __try {
            *reinterpret_cast<float*>(posData + 0x04) = g_lrYaw;
            *reinterpret_cast<float*>(posData + 0x144) = 0.0f;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
        g_origChrPhysStep(posData, dt);
        __try {
            *reinterpret_cast<float*>(posData + 0x04) = g_lrYaw;
            *reinterpret_cast<float*>(posData + 0x144) = 0.0f;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
        return;
    }
    if (g_lsHold && !g_omniActive && posData && posData == ChrPosData()) {  // [Roll] LockOnSprintFree v3 turn
        __try {
            *reinterpret_cast<float*>(posData + 0x04) = g_lsYaw;
            *reinterpret_cast<float*>(posData + 0x144) = 0.0f;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
        g_origChrPhysStep(posData, dt);
        __try {
            *reinterpret_cast<float*>(posData + 0x04) = g_lsYaw;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
        return;
    }
    if (g_omniFaceTurn && !g_omniActive && posData && posData == ChrPosData()) {  // [Roll] LockOnRollFaceTarget
        float want = 0.0f, yaw = 0.0f;
        bool go = false;
        __try {
            go = static_cast<BYTE*>(g_omniP3)[0x21D] == 0 && LockTargetYaw(g_omniP3, &want);
            yaw = *reinterpret_cast<float*>(posData + 0x04);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            go = false;
        }
        const float d = dt > 0.0f && dt < 0.2f ? dt : 0.0f;
        const float step = g_omniFaceRate * 0.017453293f * d;
        const float diff = go ? WrapPi(want - yaw) : 0.0f;
        const bool reached = go && fabsf(diff) <= step;
        g_omniFaceElapsed += d;
        if (go) {
            yaw = reached ? want : WrapPi(yaw + (diff > 0.0f ? step : -step));
            __try {
                *reinterpret_cast<float*>(posData + 0x04) = yaw;
                *reinterpret_cast<float*>(posData + 0x144) = 0.0f;
            } __except (EXCEPTION_EXECUTE_HANDLER) {}
        }
        g_origChrPhysStep(posData, dt);
        if (go) {
            __try { *reinterpret_cast<float*>(posData + 0x04) = yaw; } __except (EXCEPTION_EXECUTE_HANDLER) {}
        }
        if (!go || reached || g_omniFaceElapsed > kOmniFaceMaxSec) {
            g_omniFaceTurn = false;
            if (kDiag)
                Log("[%7lu ms] omniroll: face target %s after %.0f ms (%.0f deg left)", GetTickCount() - g_t0,
                    reached ? "reached" : (go ? "given up" : "stopped (no lock-on)"), g_omniFaceElapsed * 1000.0f,
                    fabsf(diff) * 57.29578f);
        }
        return;
    }
    bool hold = g_omniActive && g_omniRollOn && posData && posData == ChrPosData();
    if (hold) {
        __try {
            *reinterpret_cast<float*>(posData + 0x04) = g_omniActiveYaw;
            *reinterpret_cast<float*>(posData + 0x144) = 0.0f;
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            hold = false;
        }
    }
    g_origChrPhysStep(posData, dt);
    if (hold) {
        __try {
            *reinterpret_cast<float*>(posData + 0x04) = g_omniActiveYaw;
            *reinterpret_cast<float*>(posData + 0x144) = 0.0f;
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
        if (dt > 0.0f && dt < 0.2f) g_omniHoldElapsed += dt;
        if (g_omniHoldElapsed >= g_omniHoldSec) OmniFaceStart();
    }
}

// v3.2 lock-on sprint speed floor (see g_lsFloor). FUN_1402bbe40(posData, out, a3, a4), called from the physics step
// 0x2BB150, computes the character's velocity for this step (the animation's root motion, or +0xD0 with +0x1F3) and
// sets it on the Havok proxy (proxy+0x60); the step then moves the proxy with it and checks `out` for "moving".
// After it returns, a horizontal speed below the floor is replaced by the stick direction times the floor.
using ChrVelFn = float*(__fastcall*)(BYTE* posData, float* out, void* a3, void* a4);
static ChrVelFn g_origChrVel = nullptr;

// --- Ground under the jump clip in air mode ([Jump] GroundFollow, W-126, 2026-12-23) ---------------------------------
// A sprint jump up a flight of stairs meets them long before the clip lets it land (0.64 s; Elden Ring the same: the
// landing waits for SpEffect 98 at 0.633 s of 202020). Until then the air integration moves the character with plain
// Havok contacts, and the clip's vertical speed, which goes down after the apex, was pressed into the slope: the
// contact plane turns it into a push back down the stairs. Player log 23.12 (30 deg stairs): 7.0 -> 3.1 m/s in 0.25 s,
// then the landing clip at 7.4 m/s = "slows down, then speeds up". The game's ground walker has no such loss (it moves
// along the floor), so while the character touches a floor the velocity follows the floor instead of going into it.
// The contacts are the proxy's own manifold after the previous step: hkpCharacterProxy +0x20 = hkArray of hkpRootCdPoint
// (0x40 B each, normal at +0x10, pointing to the character), the array the 0x29E500 callback gets (underside_contact.h).
constexpr float kJumpFloorNy = 0.64f;  // floor up to 50 deg (a guess between the stairs, 30 deg, and walls)

// The flattest floor contact of the proxy; false = none.
static bool JumpFloorContact(const BYTE* proxy, float* n) {
    auto points = *reinterpret_cast<BYTE* const*>(proxy + 0x20);
    const int count = *reinterpret_cast<const int*>(proxy + 0x28);
    if (reinterpret_cast<ULONG_PTR>(points) < 0x10000 || count <= 0 || count > 256) return false;
    float best = kJumpFloorNy;
    bool found = false;
    for (int i = 0; i < count; ++i) {
        auto c = reinterpret_cast<const float*>(points + i * 0x40 + 0x10);
        const float len2 = c[0] * c[0] + c[1] * c[1] + c[2] * c[2];
        if (!(len2 > 0.98f && len2 < 1.02f) || c[1] < best) continue;  // layout guard, then the flattest
        best = c[1];
        n[0] = c[0]; n[1] = c[1]; n[2] = c[2];
        found = true;
    }
    return found;
}

// Vertical speed that keeps v on the floor instead of into it; true when it was changed.
static bool JumpGroundFollow(const BYTE* proxy, float* v) {
    float n[3];
    if (!g_jumpGroundFollow || !JumpFloorContact(proxy, n)) return false;
    if (v[0] * n[0] + v[1] * n[1] + v[2] * n[2] >= 0.f) return false;  // moving away from it
    const float was = v[1];
    v[1] = -(v[0] * n[0] + v[2] * n[2]) / n[1];
    if (kDiag) {
        static DWORD jump = 0;
        static int lines = 0;
        if (jump != g_jumpAirAt) { jump = g_jumpAirAt; lines = 0; }
        if (lines++ < 40)
            Log("[%7lu ms] jump ground: +%lu ms floor n %.2f %.2f %.2f, vy %.2f -> %.2f", GetTickCount() - g_t0,
                GetTickCount() - g_jumpAirAt, n[0], n[1], n[2], was, v[1]);
    }
    return true;
}

// Air mode wall descent (see g_jw): runs after the game set this step's root-motion velocity on the proxy.
static void JumpWallDescent(BYTE* posData, float* out) {
    JumpWallState& s = g_jw;
    if (s.jumpAt != g_jumpAirAt) { s = JumpWallState{}; s.jumpAt = g_jumpAirAt; }
    // After the jump profile's touchdown the character stands: the horizontal speed lost at the landing contact is
    // not a wall (log 10.12, jump up a stair step: the proxy was lifted onto the step, vy -1.78 -> +1.78, horizontal
    // 7.2 -> 4.6 m/s in the touchdown step, judged "wall" with n along the run, and the wall cut kept it at 0.3 m/s for
    // the 4 steps until the air mode ended). From the touchdown on, walls are the game's ground collision.
    if (g_jf.landed && g_jf.jumpAt == g_momJumpAt) {
        if (s.mode && kDiag)
            Log("[%7lu ms] jump wall: off at the touchdown (+%lu ms)", GetTickCount() - g_t0, GetTickCount() - g_jumpAirAt);
        s.mode = 0;
        s.have = false;
        return;
    }
    __try {
        auto proxy = *reinterpret_cast<BYTE**>(posData + 0x38);
        if (reinterpret_cast<ULONG_PTR>(proxy) < 0x10000) return;
        auto v = reinterpret_cast<float*>(proxy + 0x60);
        auto pos = reinterpret_cast<const float*>(posData + 0x10);
        DWORD t = GetTickCount() - g_jumpAirAt;
        // judge the previous step: what part of the horizontal speed it was given did it lose, and in which direction?
        if (s.have && s.dt > 0.f && s.dt < 0.2f && t >= kJumpWallFromMs && s.mode < 2) {
            float ax = (pos[0] - s.pos[0]) / s.dt, az = (pos[2] - s.pos[2]) / s.dt;
            float sent = sqrtf(s.sent[0] * s.sent[0] + s.sent[1] * s.sent[1]);
            // what a floor met in that step leaves of the horizontal speed is not lost against a wall (W-126: stairs met
            // at vy -1.4 were judged a wall, 7.0 -> 1.3 m/s for two steps)
            float ex = s.sent[0], ez = s.sent[1], fn[3];
            if (g_jumpGroundFollow && JumpFloorContact(proxy, fn)) {
                float into = ex * fn[0] + s.sentVy * fn[1] + ez * fn[2];
                if (into < 0.f) { ex -= into * fn[0]; ez -= into * fn[2]; }
            }
            float lx = ex - ax, lz = ez - az;
            float loss = sqrtf(lx * lx + lz * lz);
            bool along = lx * s.sent[0] + lz * s.sent[1] >= 0.3f * loss * sent;  // lost along the push, not drift
            if (sent >= kJumpWallMinSpeed && loss >= kJumpWallMinLoss && loss >= kJumpWallLoss * sent && along) {
                if (s.mode == 0) {
                    s.n[0] = lx / loss;
                    s.n[1] = lz / loss;
                    s.mode = 1;
                } else {
                    s.mode = 2;  // blocked again while sliding along the first wall
                }
                if (kDiag)
                    Log("[%7lu ms] jump wall: %s at +%lu ms (given %.2f m/s, moved %.2f m/s, vy %.2f, n %.2f %.2f)",
                        GetTickCount() - g_t0, s.mode == 1 ? "wall" : "corner", t, sent, sqrtf(ax * ax + az * az), v[1],
                        s.n[0], s.n[1]);
            }
        }
        if (s.mode == 1) {
            float into = v[0] * s.n[0] + v[2] * s.n[1];
            if (into > 0.f) { v[0] -= into * s.n[0]; v[2] -= into * s.n[1]; }
        } else if (s.mode == 2) {
            v[0] = 0.f;
            v[2] = 0.f;
        }
        if (s.mode && out) { out[0] = v[0]; out[2] = v[2]; }
        s.sent[0] = v[0];
        s.sent[1] = v[2];
        s.sentVy = v[1];
        s.pos[0] = pos[0]; s.pos[1] = pos[1]; s.pos[2] = pos[2];
        s.dt = g_jumpAirDt;
        s.have = true;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// The clip part of the jump while the game's gravity is off (see JumpFallState): keeps the clip's root motion in
// g_jf.raw, sets the horizontal velocity to raw * h + u, holds the take-off crouch (TakeoffDip) and from the
// lift-off sets the vertical velocity by the jump profile (JumpProfileVy). Runs before the Havok step.
static void JumpClipFallBrake(BYTE* posData, float* out) {
    if (!JumpFallCurrent()) return;
    float dt = g_jumpAir ? g_jumpAirDt : 0.f;
    if (!(dt > 0.f && dt < 0.1f)) dt = 1.f / 60.f;
    __try {
        auto proxy = *reinterpret_cast<BYTE**>(posData + 0x38);
        if (reinterpret_cast<ULONG_PTR>(proxy) < 0x10000) return;
        auto v = reinterpret_cast<float*>(proxy + 0x60);
        g_jf.raw[0] = v[0]; g_jf.raw[1] = v[1]; g_jf.raw[2] = v[2];
        g_jf.rawOk = true;
        if (!g_jf.y0Ok) { g_jf.y0 = PhysF(posData, 0x14); g_jf.y0Ok = true; }
        DWORD t = GetTickCount() - g_momJumpAt;
        float h = JumpReleaseStep(dt);
        if (t >= kAirFromMs) JumpAirCtlStep(PhysF(posData, 0x4), dt);  // not in the take-off crouch
        v[0] = g_jf.raw[0] * h + g_jf.u[0];
        v[2] = g_jf.raw[2] * h + g_jf.u[1];
        if (g_jf.anim != kJumpAnimStanding) {
            // run / sprint jump: the drift steers but adds no speed over the clip's own (in air mode the old position
            // drift had no effect since 23.11, so these jumps were tested at the clip's distance)
            float l = sqrtf(v[0] * v[0] + v[2] * v[2]);
            float cap = fmaxf(sqrtf(g_jf.raw[0] * g_jf.raw[0] + g_jf.raw[2] * g_jf.raw[2]),
                              sqrtf(g_jf.u[0] * g_jf.u[0] + g_jf.u[1] * g_jf.u[1]));
            if (l > cap && l > 1e-4f) { v[0] *= cap / l; v[2] *= cap / l; }
        }
        if (out) { out[0] = v[0]; out[2] = v[2]; }
        // TakeoffDip: hold the character on the ground through the clip's crouch, lift off where the clip's root is
        // back at the start height (no-op for a clip that never dips)
        if (g_jumpTakeoffDip && !g_jf.dipDone) {
            g_jf.dipY += g_jf.raw[1] * dt;
            if (g_jf.dipY < 0.f && t < kTakeoffDipMaxMs) {
                v[1] = 0.f;
            } else {
                if (g_jf.dipY > 0.f && g_jf.dipY < g_jf.raw[1] * dt) v[1] = g_jf.dipY / dt;  // surplus only
                g_jf.dipDone = true;
                JumpProfileStart();
                if (kDiag)
                    Log("[%7lu ms] jump takeoff dip: lift-off at +%lu ms (anim %d, clip vy %.2f, sent %.2f, sum %.3f m)",
                        GetTickCount() - g_t0, t, g_jf.anim, g_jf.raw[1], v[1], g_jf.dipY);
            }
            if (out) out[1] = v[1];
        } else if (g_jf.prof && g_jumpAir) {
            // the jump profile; after the game's gravity is back AirMomentumTick goes on with it
            float vy = 0.f;
            if (JumpProfileVy(PhysF(posData, 0x14) - g_jf.y0, dt, &vy)) {
                v[1] = vy;
                if (out) out[1] = v[1];
            }
        }
        if (g_jumpAir && JumpGroundFollow(proxy, v) && out) out[1] = v[1];
        g_jf.clk += dt;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

static float* __fastcall ChrVelDetour(BYTE* posData, float* out, void* a3, void* a4) {
    float* r = g_origChrVel(posData, out, a3, a4);
    // sprint jump soon after a sprint landing (LandDashJumpScale): scale the clip's horizontal motion until the fall
    if (g_jumpHScale < 1.f && g_momJumpAt && !g_momActive && g_momJumpAt - g_lastJumpInject < 400 && posData &&
        posData == ChrPosData()) {
        __try {
            auto proxy = *reinterpret_cast<BYTE**>(posData + 0x38);
            if (reinterpret_cast<ULONG_PTR>(proxy) >= 0x10000) {
                auto v = reinterpret_cast<float*>(proxy + 0x60);
                v[0] *= g_jumpHScale;
                v[2] *= g_jumpHScale;
                if (out) { out[0] = v[0]; out[2] = v[2]; }
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
    // only while the jump clip plays (a jump attack replaces it and has its own arc); after the sprint scale, so
    // g_jf.raw is the clip's motion as the jump uses it, and before the wall, which cuts the motion into a wall
    if (g_jumpAirHooked && !g_origJump && g_momJumpAt && !g_momActive && !g_momAtk && g_momAnimOn && !g_airAtkVOk &&
        posData && posData == ChrPosData())
        JumpClipFallBrake(posData, out);
    if (g_jumpAir && posData && posData == ChrPosData()) JumpWallDescent(posData, out);
    // landing into a run / sprint: root hold (horizontal only), speed bridge and smoothing (see g_lrBridge,
    // LandRunRootHold). g_lrBridgePrev / g_lrBridgeGround are tracked on every step, also outside the window.
    float step = g_landSmoothStep;
    if (posData && (g_lrHoldDetour || g_landDropBridge || step > 0.f) && posData == ChrPosData()) {
        __try {
            auto proxy = *reinterpret_cast<BYTE**>(posData + 0x38);
            if (reinterpret_cast<ULONG_PTR>(proxy) >= 0x10000) {
                auto v = reinterpret_cast<float*>(proxy + 0x60);
                bool hold = g_lrHoldDetour;
                bool ground = posData[0x32] != 0;
                g_lrBridgeGround = ground ? (g_lrBridgeGround < 100000 ? g_lrBridgeGround + 1 : g_lrBridgeGround) : 0;
                float prev = g_lrBridgePrev;
                float game = sqrtf(v[0] * v[0] + v[2] * v[2]);
                float want = game;  // horizontal speed to set; the direction stays v's (the game's, or the hold's)
                if (hold) {
                    v[0] = g_lrHoldV[0];
                    v[2] = g_lrHoldV[1];
                    float held = sqrtf(v[0] * v[0] + v[2] * v[2]);
                    want = held;
                    // smoothing: the hold starts from the speed in the air and moves to its own speed step by step
                    if (step > 0.f && g_lrBridge && prev > 0.f) want = fmaxf(prev - step, fminf(prev + step, held));
                    game = held;  // what the speed would be without the smoothing
                } else if (g_lrBridge && ground && g_lrBridgeGround > kLandBridgeGroundSteps && game >= kLandBridgeMinSpeed) {
                    if (g_landDropBridge && prev >= kLandBridgeMinPrev && game < kLandBridgeDrop * prev &&
                        g_lrBridgeRun < kLandBridgeMaxSteps) {
                        if (g_lrBridgeGameMin < 0.f || game < g_lrBridgeGameMin) g_lrBridgeGameMin = game;
                        ++g_lrBridgeHits;
                        ++g_lrBridgeRun;
                        want = prev;  // back to the previous step's speed
                    } else {
                        g_lrBridgeRun = 0;
                        if (step > 0.f) want = fmaxf(prev - step, fminf(prev + step, game));
                    }
                } else {
                    g_lrBridgeRun = 0;
                }
                float cur = sqrtf(v[0] * v[0] + v[2] * v[2]);
                if (cur > 0.01f && fabsf(want - cur) > 1e-4f) {
                    float k = want / cur;
                    v[0] *= k;
                    v[2] *= k;
                }
                if (hold || want != game) {
                    if (out) { out[0] = v[0]; out[2] = v[2]; }
                }
                if (g_lrBridge && fabsf(want - game) > 1e-3f && !(g_lrBridgeRun && want == prev)) {
                    ++g_lrSmoothHits;
                    if (fabsf(want - game) > g_lrSmoothMaxCut) g_lrSmoothMaxCut = fabsf(want - game);
                }
                g_lrBridgePrev = sqrtf(v[0] * v[0] + v[2] * v[2]);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
    float floorV = g_lsFloor;
    if (floorV > 0.f && posData && posData == ChrPosData()) {
        __try {
            auto proxy = *reinterpret_cast<BYTE**>(posData + 0x38);
            if (posData[0x32] && reinterpret_cast<ULONG_PTR>(proxy) >= 0x10000) {
                auto v = reinterpret_cast<float*>(proxy + 0x60);
                float m = sqrtf(v[0] * v[0] + v[2] * v[2]);
                if (m < floorV) {
                    if (g_lsFloorGameMin < 0.f || m < g_lsFloorGameMin) g_lsFloorGameMin = m;
                    ++g_lsFloorHits;
                    v[0] = g_lsFloorDir[0] * floorV;
                    v[2] = g_lsFloorDir[1] * floorV;
                    if (out) { out[0] = v[0]; out[2] = v[2]; }
                }
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {}
    }
#if ER_DIAG != 0
    if (g_debugPanelOn) dbgpanel::NoclipVelocity(posData, out);  // debug panel noclip: last word on this step
#endif
    return r;
}

// [Jump] AirMode: FUN_1402bb020(physics, dt, root motion, keepAir) runs for every character before its physics
// step and copies keepAir into +0x6D (see g_jumpAir above).
using PhysPrepFn = void(__fastcall*)(BYTE*, float, void*, char);
static PhysPrepFn g_origPhysPrep = nullptr;

static void __fastcall PhysPrepDetour(BYTE* ph, float dt, void* rm, char keepAir) {
    if (g_jumpAir && ph && ph == ChrPosData()) {
        g_jumpAirDt = dt;
        DWORD t = GetTickCount() - g_jumpAirAt;
        bool gravOff = true;
        __try { gravOff = ph[0x1F2] != 0; } __except (EXCEPTION_EXECUTE_HANDLER) {}
        if (t > kJumpAirMaxMs || (t > kJumpAirMinMs && !gravOff)) {
            g_jumpAir = false;
            if (kDiag) {
                float y = 0.f;
                __try { y = *reinterpret_cast<float*>(ph + 0x14); } __except (EXCEPTION_EXECUTE_HANDLER) {}
                Log("[%7lu ms] jump air mode: off after %lu ms (%s, y %.2f)", GetTickCount() - g_t0, t,
                    gravOff ? "fail-safe" : "gravity back", y);
            }
        } else {
            keepAir = 1;
        }
    }
    g_origPhysPrep(ph, dt, rm, keepAir);
}

static void InstallJumpAirHook() {
    static const BYTE kPrologue[] = {0x40, 0x53, 0x48, 0x83, 0xEC, 0x20, 0xFF, 0x81, 0x00, 0x01, 0x00, 0x00};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x2BB020;
    if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("jump air mode: unexpected prologue @0x2BB020 (%02X %02X) - off", target[0], target[1]);
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&PhysPrepDetour), reinterpret_cast<void**>(&g_origPhysPrep));
    if (st == MH_OK) st = MH_EnableHook(target);
    g_jumpAirHooked = st == MH_OK;
    Log("jump air mode hook @0x2BB020: %s", MH_StatusToString(st));
}

static void InstallChrVelHook() {
    static const BYTE kPrologue[] = {0x40, 0x55, 0x53, 0x56, 0x57, 0x41, 0x56, 0x48, 0x8D, 0x6C, 0x24, 0xC9,
                                     0x48, 0x81, 0xEC, 0xA0, 0x00, 0x00, 0x00};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x2BBE40;
    if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("speed floor: unexpected prologue @0x2BBE40 (%02X %02X) - no speed floor", target[0], target[1]);
        g_lockSprintSpeedHold = false;
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&ChrVelDetour), reinterpret_cast<void**>(&g_origChrVel));
    if (st == MH_OK) st = MH_EnableHook(target);
    if (st != MH_OK) { g_origChrVel = nullptr; g_lockSprintSpeedHold = false; }
    g_chrVelHooked = st == MH_OK;
    Log("speed floor hook @0x2BBE40 (lock-on sprint %d, landing hold %d, landing bridge %d): %s", g_lockSprintSpeedHold ? 1 : 0,
        g_landRunOn && g_landRunRootHoldMs ? 1 : 0, g_landDropBridge ? 1 : 0, MH_StatusToString(st));
}

// v3.4 lock mode setter (see g_lockSprintLockGuard). FUN_14037ac00(ChrCtrl, char free) writes ChrCtrl+0x21D (1 free
// movement, 0 lock-on movement) and, when the value changes, clears the sprint ramp (+0x1A8 -> +0x1B8). The lock-on code
// calls it with 0 every frame while a target is held, the lock-on event before the input handler.
using LockModeSetFn = void(__fastcall*)(BYTE* ctrl, char freeMove);
static LockModeSetFn g_origLockModeSet = nullptr;

static void __fastcall LockModeSetDetour(BYTE* ctrl, char freeMove) {
    if (!ctrl || ctrl != g_lsP3 || !g_lockSprintLockGuard) { g_origLockModeSet(ctrl, freeMove); return; }
    BYTE mode = ctrl[0x21D];
    if (freeMove == 0 && mode == 1 && !g_lsDeferLock && !g_lsDeferDone && g_lsPrevSprinting) {
        g_lsDeferLock = true;  // lock-on during a sprint: keep the free mode (no turn clip), the tick lets it through
        g_lsDeferCalls = 0;
        Log("[%7lu ms] lock-on sprint: lock-on during a sprint - lock mode switch held back", GetTickCount() - g_t0);
    }
    if (freeMove == 0 && g_lsDeferLock) {
        freeMove = 1;
        ++g_lsDeferCalls;
    }
    // a switch during a sprint keeps the ramp (the game clears it, and sprints again only above 0.3 after ~0.3 s)
    BYTE* mc = nullptr;
    float ramp = -1.f;
    if (static_cast<BYTE>(freeMove != 0) != mode && g_lsPrevSprinting) {
        mc = *reinterpret_cast<BYTE**>(ctrl + 0x1A8);
        if (mc) ramp = *reinterpret_cast<float*>(mc + 0x1B8);
    }
    g_origLockModeSet(ctrl, freeMove);
    if (mc && ramp > 0.f) {
        *reinterpret_cast<float*>(mc + 0x1B8) = ramp;
        Log("[%7lu ms] lock-on sprint: mode switch %d -> %d during a sprint, ramp %.2f kept", GetTickCount() - g_t0, mode,
            freeMove != 0 ? 1 : 0, ramp);
    }
}

static void InstallLockModeSetHook() {
    static const BYTE kPrologue[] = {0x3A, 0x91, 0x1D, 0x02, 0x00, 0x00, 0x74, 0x16, 0x48, 0x8B, 0x81, 0xA8, 0x01, 0x00, 0x00};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x37AC00;
    if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("lock-on sprint: unexpected prologue @0x37AC00 (%02X %02X) - no lock mode hook", target[0], target[1]);
        g_lockSprintLockGuard = false;
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&LockModeSetDetour), reinterpret_cast<void**>(&g_origLockModeSet));
    if (st == MH_OK) st = MH_EnableHook(target);
    if (st != MH_OK) { g_origLockModeSet = nullptr; g_lockSprintLockGuard = false; }
    Log("lock-on sprint: lock mode setter hook @0x37AC00: %s", MH_StatusToString(st));
}

// v3.7: turn dispatcher FUN_14039f5c0 (see g_lockTurnClipOff). The third argument is a float (the frame time, xmm2),
// passed through as the game's turn routines take it.
using TurnDispatchFn = void*(__fastcall*)(BYTE* t, void* out, float dt, void* p4, UINT64 p5, UINT64 p6, char p7);
static TurnDispatchFn g_origTurnDispatch = nullptr;

// The lock window: a mode switch made with the stick held within LockOnTurnClipWindow ms, the lock switch held back
// (v3.5) or the DLL's own sprint turn running.
static bool TcLockContext(DWORD now) {
    return (g_tcSwitchAt && now - g_tcSwitchAt < g_lockTurnClipWindowMs) || g_lsDeferLock || g_lsState != kLsIdle;
}

// Starts the lock window on a movement mode switch (ChrCtrl+0x21D) made with the stick held; called from both turn
// hooks, whichever sees the switch first in the frame. Returns whether the stick is held.
static bool TcNoteMode(BYTE* p3, DWORD now) {
    BYTE mode = p3[0x21D];
    bool stick = g_axis[0] * g_axis[0] + g_axis[1] * g_axis[1] >= 0.09f;
    if (mode != g_tcLastMode) {
        if (g_tcLastMode != 0xFF && stick) {
            g_tcSwitchAt = now ? now : 1;
            g_tcFromDll = g_lsDllActiveAt && now - g_lsDllActiveAt < kTcDllRecentMs;
            Log("[%7lu ms] turn clips: mode switch %d -> %d with the stick held, clips off for %lu ms (state %s, "
                "lock switch held %d, during the DLL sprint %d)", now - g_t0, g_tcLastMode, mode, g_lockTurnClipWindowMs,
                LsName(g_lsState), g_lsDeferLock ? 1 : 0, g_tcFromDll ? 1 : 0);
        }
        g_tcLastMode = mode;
    }
    return stick;
}

// For the player's turn object in the window: saves the five clip IDs to saved[] and sets them to -1.
static bool TcClipsOff(BYTE* t, int* saved) {
    __try {
        BYTE* p3 = g_lsP3;
        if (!p3 || *reinterpret_cast<BYTE**>(t + 0x10) != p3) return false;
        int* ids = reinterpret_cast<int*>(t + 0x18);
        DWORD now = GetTickCount();
        static bool idsLogged = false;
        if (!idsLogged) {
            idsLogged = true;
            Log("[%7lu ms] turn clips: player turn object %p, clips left %d / %d, right %d / %d, free %d", now - g_t0,
                t, ids[0], ids[2], ids[1], ids[3], ids[4]);
        }
        bool stick = TcNoteMode(p3, now);
        bool window = g_tcSwitchAt && now - g_tcSwitchAt < g_lockTurnClipWindowMs;
        if (!window && g_tcSwitchAt) {
            g_tcSwitchAt = 0;
            Log("[%7lu ms] turn clips: window over (%d calls with the clips off since the last line)", now - g_t0, g_tcCalls);
            g_tcCalls = 0;
        }
        if (!stick || !(window || TcLockContext(now))) return false;
        for (int i = 0; i < 5; ++i) {
            saved[i] = ids[i];
            ids[i] = -1;
        }
        ++g_tcCalls;
        return true;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
}

// Puts the game's IDs back, except where the game itself wrote a new one during the call.
static void TcClipsRestore(BYTE* t, const int* saved) {
    __try {
        int* ids = reinterpret_cast<int*>(t + 0x18);
        for (int i = 0; i < 5; ++i)
            if (ids[i] == -1) ids[i] = saved[i];
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// [Fixes] LockTurnLoop (W-134, 2026-12-23): the "hang" with a direction held. Locked on and facing 90 deg or more away from
// the target, the game plays a turn on the spot (602-605, FUN_14039fcc0). From 0.32 s a held direction may cut the clip
// (ActionCtrl+0xA0 bit 5, FUN_14037b3e0), but the character has not turned yet, so the same call starts the clip again,
// and while a turn runs the locomotion is reset every frame: no walking for as long as the direction is held. The free
// version of the routine (FUN_1403a0440) starts no new clip when the player's movement has cut the old one; the lock-on
// version has no such test (the game's bug). The test is added here with the game's own function: clip IDs -1 for the
// call that cuts the clip, so the routine turns the character while he walks, as it does whenever he already moves.
using MoveCutsClipFn = char(__fastcall*)(BYTE* chrCtrl);
static MoveCutsClipFn g_moveCutsClip = nullptr;

static bool LockTurnLoopOff(BYTE* t, char p7, int* saved) {
    __try {
        BYTE* p3 = g_playerChrCtrl;
        if (!g_moveCutsClip || p7 || !p3 || *reinterpret_cast<BYTE**>(t + 0x10) != p3 || p3[0x21D]) return false;
        if (*reinterpret_cast<int*>(t + 0x2C) == -1 || !g_moveCutsClip(p3)) return false;  // no turn clip, or not cut
        int* ids = reinterpret_cast<int*>(t + 0x18);
        for (int i = 0; i < 5; ++i) {
            saved[i] = ids[i];
            ids[i] = -1;
        }
        if (kDiag) Log("[%7lu ms] lock turn loop: turn clip cut by movement, no new one", GetTickCount() - g_t0);
        return true;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
}

static void* __fastcall TurnDispatchDetour(BYTE* t, void* out, float dt, void* p4, UINT64 p5, UINT64 p6, char p7) {
    int saved[5];
    bool off = t && ((g_lockTurnClipOff && TcClipsOff(t, saved)) || LockTurnLoopOff(t, p7, saved));
    void* r = g_origTurnDispatch(t, out, dt, p4, p5, p6, p7);
    if (off) TcClipsRestore(t, saved);
    return r;
}

// v3.7b: FUN_14039f980(T, limit deg, &turn) = "the wanted facing changed by more than the limit" (the U-turn clips
// 610 / 640 in FUN_140381fe0, see g_lsMoveYaw). Returns the game's answer with the low byte cleared when the DLL turns
// a "yes" off.
using BigTurnFn = UINT64(__fastcall*)(BYTE* t, float limitDeg, float* turn);
static BigTurnFn g_origBigTurn = nullptr;

// For the player: true when the game's "large turn" is not a real one (v3.7c): the DLL drives the facing (its sprint
// states), or in the window after a mode switch made during them (the character faces the stick by design), or in the
// window when the character has at most the game's limit left to turn (to the stick in the free mode, to the target
// in the lock-on mode; v3.7b). Outside of these the game's U-turn stays (a stick turned back in a free run).
static bool TcFalseUturn(BYTE* t, float limitDeg) {
    __try {
        BYTE* p3 = g_lsP3;
        if (!p3 || *reinterpret_cast<BYTE**>(t + 0x10) != p3) return false;
        DWORD now = GetTickCount();
        TcNoteMode(p3, now);
        bool window = g_tcSwitchAt && now - g_tcSwitchAt < g_lockTurnClipWindowMs;
        bool dll = g_lsState != kLsIdle;
        BYTE mode = p3[0x21D];
        float yaw = 0.f, want = 0.f, left = -1.f;
        bool haveYaw = false, haveWant = false;
        if (BYTE* pos = ChrPosData()) {
            yaw = *reinterpret_cast<float*>(pos + 0x04);
            haveYaw = true;
        }
        if (mode == 0) {
            haveWant = LockTargetYaw(p3, &want);
        } else if (g_lsMoveAt && now - g_lsMoveAt < kTcStickKeepMs) {
            want = g_lsMoveYaw;  // the last stick direction (the game's move vector is zero in the lock-off frame)
            haveWant = true;
        }
        if (haveYaw && haveWant) left = fabsf(WrapPi(want - yaw)) * 57.29578f;
        const char* why = dll                                       ? "the DLL turns the character"
                        : window && g_tcFromDll                     ? "lock switch during the DLL sprint"
                        : window && left >= 0.f && left <= limitDeg ? "already facing that way"
                                                                    : nullptr;
        if (why) ++g_tcUturnsOff;
        static DWORD lastLog = 0;
        if (now - lastLog >= 200) {
            lastLog = now;
            Log("[%7lu ms] turn clips: large turn (U-turn clip) %s%s%s: facing %.0f, %s %.0f, %.0f deg left (limit %.0f), "
                "mode %d, state %s, window %d (switch during the DLL sprint %d), stick seen %ld ms ago, %d turned off "
                "so far", now - g_t0, why ? "turned off (" : "kept", why ? why : "", why ? ")" : "", yaw * 57.29578f,
                mode == 0 ? "target" : "stick", want * 57.29578f, left, limitDeg, mode, LsName(g_lsState),
                window ? 1 : 0, g_tcFromDll ? 1 : 0, g_lsMoveAt ? static_cast<long>(now - g_lsMoveAt) : -1L,
                g_tcUturnsOff);
        }
        return why != nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
}

static UINT64 __fastcall BigTurnDetour(BYTE* t, float limitDeg, float* turn) {
    UINT64 r = g_origBigTurn(t, limitDeg, turn);
    if ((r & 0xFF) && t && TcFalseUturn(t, limitDeg)) return r & ~0xFFull;
    return r;
}

static void InstallBigTurnHook() {
    static const BYTE kPrologue[] = {0x48, 0x89, 0x5C, 0x24, 0x10, 0x4C, 0x63, 0x89, 0x80, 0x01, 0x00, 0x00, 0x49, 0x8B, 0xD8};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x39F980;
    if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("turn clips: unexpected prologue @0x39F980 (%02X %02X) - no U-turn check hook", target[0], target[1]);
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&BigTurnDetour), reinterpret_cast<void**>(&g_origBigTurn));
    if (st == MH_OK) st = MH_EnableHook(target);
    if (st != MH_OK) g_origBigTurn = nullptr;
    Log("turn clips: U-turn check hook @0x39F980: %s", MH_StatusToString(st));
}

// --- Lock-on target guard and range ([Roll] LockOnTargetGuard / LockOnRange, v3.8c/d, 2026-11-17) -----------------
// The manager LockTgtManImp ([exe+0x1C7A138], built by FUN_14040AD70, debug menu FUN_14040D7D0 names its fields):
// +0x1571 m_enableAutoLockChange (1), +0x152C ChrLockRangeMaxRadius (15), +0x1530 ChrAllRangeLockRadius (4),
// +0x1534 ChrFrontRangeLockHalfAng (30 deg), +0x1538 ChrFrontRangeLockRadius (15), +0x1548 CamAllRangeLockRadius (0),
// +0x154C camFrontRangeLockHalfAng (60 deg), +0x1550 CamFrontRangeLockRadius (15).
// Sprinting away from the target puts it behind the character, so only the camera's front cone holds it: 15 m from
// the camera, which sits ~3.8 m behind the character = the 11-12 m where the game switched and dropped the lock (the
// LockCamParam range did not change it). TargetManagerApply switches auto lock change off when LockOnTargetGuard=1
// and raises the range (LockOnRange) from the camera and from the character independently of LockOnTargetGuard.
constexpr ULONG_PTR kLockTgtManRva = 0x1C7A138;
static bool g_tgMgrLogged = false;

static void TargetManagerApply(BYTE* m) {
    __try {
        auto F = [m](int o) -> float& { return *reinterpret_cast<float*>(m + o); };
        if (!g_tgMgrLogged) {
            g_tgMgrLogged = true;
            Log("lock target manager %p: auto change %u limit %u manual %u, max %.1f, chr all %.1f front %.1f (%.0f deg), "
                "cam all %.1f front %.1f (%.0f deg), bonus %.1f", m, m[0x1571], m[0x1572], m[0x156F], F(0x152C),
                F(0x1530), F(0x1538), F(0x1534) * 57.29578f, F(0x1548), F(0x1550), F(0x154C) * 57.29578f, F(0x1520));
        }
        if (g_lockTargetGuard) m[0x1571] = 0;
        if (g_lockRange > 0.f) {
            if (F(0x152C) < g_lockRange) F(0x152C) = g_lockRange;
            if (F(0x1538) < g_lockRange) F(0x1538) = g_lockRange;
            if (F(0x1550) < g_lockRange) F(0x1550) = g_lockRange;
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

// v3.8d (test of v3.8c 17.11: range up to ~17 m OK, a kill now releases the lock - player 17.11: fine, matches ER's
// "Auto Target: Off" behavior by design - but at the new range limit the lock still jumped to another enemy). The manager update FUN_14040B0F0
// rates every candidate in range each frame (FUN_14040BE00, called at 0x14040BBBA) and takes the best; the current
// target (flag 0x20) gets the top rating (3.37e38) while locked, but only while it is in range. Out of range it drops
// out and the best other one wins: that is the switch. The manual switch (FUN_14040C2C0) only moves flag 0x20 to the
// new candidate (no rating). So while the lock is held (manager +0x1430 and last frame +0x1431), the rating returns
// -FLT_MAX (the selection needs more than that) at that one call site: only the current target can be taken, and when
// it leaves the range the game releases the lock its own way (puVar29 == 0 branch).
using TgtScoreFn = float(__fastcall*)(BYTE* mgr, float a, float b);
static TgtScoreFn g_origTgtScore = nullptr;
static ULONG_PTR g_tgtScoreSelRet = 0;  // exe+0x40BBBF, after the call in the selection loop
static int g_tgtScoreBlocked = 0;
static BYTE g_tgMgrLocked = 0;

static float __fastcall TgtScoreDetour(BYTE* mgr, float a, float b) {
    float s = g_origTgtScore(mgr, a, b);
    if (g_lockTargetGuard && reinterpret_cast<ULONG_PTR>(_ReturnAddress()) == g_tgtScoreSelRet) {
        __try {
            if (mgr[0x1430] && mgr[0x1431]) {
                ++g_tgtScoreBlocked;
                return -3.402823466e+38f;
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
        }
    }
    return s;
}

// Every frame (input handler): apply lock target manager guard / range with a single LockTgtManImp read.
static void TargetGuardTick() {
    if (!g_lockTargetGuard && g_lockRange <= 0.f) return;
    BYTE* m = nullptr;
    __try {
        m = *reinterpret_cast<BYTE**>(reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + kLockTgtManRva);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return;
    }
    if (reinterpret_cast<ULONG_PTR>(m) < 0x10000) return;
    TargetManagerApply(m);
    if (!g_lockTargetGuard) return;
    __try {
        BYTE locked = m[0x1430];
        if (g_tgMgrLocked && !locked)
            Log("[%7lu ms] lock target guard: lock released by the game (%d rival ratings blocked while locked)",
                GetTickCount() - g_t0, g_tgtScoreBlocked);
        if (!locked) g_tgtScoreBlocked = 0;
        g_tgMgrLocked = locked;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

static void InstallTargetGuardHooks() {
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    // v3.8d: target rating in the manager's selection loop (call E8 at 0x40BBBA -> 0x40BE00)
    static const BYTE kScorePro[] = {0xF3, 0x0F, 0x11, 0x4C, 0x24, 0x10, 0x48, 0x83, 0xEC, 0x18, 0xF3, 0x0F, 0x10, 0x99, 0x2C, 0x15};
    static const BYTE kCallSite[] = {0xE8, 0x41, 0x02, 0x00, 0x00};
    if (memcmp(base + 0x40BE00, kScorePro, sizeof(kScorePro)) != 0 || memcmp(base + 0x40BBBA, kCallSite, sizeof(kCallSite)) != 0) {
        Log("lock target guard: unexpected bytes @0x40BE00 / 0x40BBBA - no rating hook (the lock can still jump)");
        return;
    }
    g_tgtScoreSelRet = reinterpret_cast<ULONG_PTR>(base) + 0x40BBBF;
    MH_STATUS r = MH_CreateHook(base + 0x40BE00, reinterpret_cast<void*>(&TgtScoreDetour), reinterpret_cast<void**>(&g_origTgtScore));
    if (r == MH_OK) r = MH_EnableHook(base + 0x40BE00);
    Log("lock target guard: target rating hook @0x40BE00: %s", MH_StatusToString(r));
}

// --- Camera collision with characters (2026-11-17, PLAN task 18c) ---------------------------------------------
// The follow camera (FUN_140236c60) and the second camera update (FUN_14023e8f0) test their path with Havok sphere /
// linear casts through FUN_1402b0af0 / FUN_1402b0860 (world wrapper, filterInfo, from, dir, radius, out pos, out
// normal, out fraction), always with filterInfo 0x24 = collision layer 36. The world's FrpgCollisionFilter (vtable
// exe+0x1309058, collision matrix of 64 qwords at +0x48, row = layer A, bit = layer B; isCollisionEnabled at
// 0x29F0E0 tests row[cast layer] bit [object layer]) gives layer 36 the row 0x38021001 (layers 0, 12, 17, 27, 28,
// 29). For the camera's casts only, the DLL passes the unused layer 63 instead, whose row = row 36 minus
// [Camera] IgnoreLayers, so the camera passes through those layers and everything else stays the game's. The other
// two callers of FUN_1402b0860 (0x2BD650, 0x3874F0) keep their own layers. CollisionProbe (dev builds) logs which
// layer each camera hit belongs to (one extra cast per row-36 layer while hitting).
constexpr unsigned kCamLayer = 36, kCamFreeLayer = 63;
constexpr ULONG_PTR kCamFilterVt = 0x1309058;
using CamCastFn = unsigned long long(__fastcall*)(void*, unsigned, float*, float*, unsigned long long, float*, void*, float*);
static CamCastFn g_origCamCastS = nullptr, g_origCamCastR = nullptr;
static BYTE* g_camWorld = nullptr;
static unsigned long long* g_camMatrix = nullptr;  // FrpgCollisionFilter + 0x48
static DWORD g_camProbeLogAt[8] = {};
static int g_camProbeLast[8] = {};

static bool CamIsCameraCaller(ULONG_PTR rva) {
    return (rva >= 0x236C60 && rva < 0x23A420) || (rva >= 0x23E8F0 && rva < 0x2405A0);
}

static bool CamIsFrpgFilter(BYTE* q) {
    auto base = reinterpret_cast<ULONG_PTR>(GetModuleHandleA(nullptr));
    if (reinterpret_cast<ULONG_PTR>(q) < 0x10000 || (reinterpret_cast<ULONG_PTR>(q) & 7) || IsBadReadPtr(q, 0x250))
        return false;
    return *reinterpret_cast<ULONG_PTR*>(q) == base + kCamFilterVt;
}

// Finds the collision filter of the world the cast goes to (cached per world). hkpWorld::linearCast
// (FUN_1409b5430, "TtworldLinCast") takes the filter from world+0xC0; the first test (17.11) found no
// FrpgCollisionFilter directly in the world, so world+0xC0 may be a filter list: its pointers and the
// pointer arrays they lead to are searched too (two levels, up to 16 entries each).
static unsigned long long* CamFilterMatrix(void* wrap) {
    auto base = reinterpret_cast<ULONG_PTR>(GetModuleHandleA(nullptr));
    BYTE* found = nullptr;
    ULONG_PTR topVt = 0;
    int where = -1;
    __try {
        BYTE* world = *reinterpret_cast<BYTE**>(static_cast<BYTE*>(wrap) + 8);
        // Searched once per world (nullptr = not found). A new world can reuse the old one's address after a map change
        // (audit 2026-12-19, not seen in a log): the cached filter must still be a filter before it is written to.
        if (world == g_camWorld && (!g_camMatrix || CamIsFrpgFilter(reinterpret_cast<BYTE*>(g_camMatrix) - 0x48)))
            return g_camMatrix;
        g_camWorld = world;
        g_camMatrix = nullptr;
        if (reinterpret_cast<ULONG_PTR>(world) < 0x10000) return nullptr;
        BYTE* top = *reinterpret_cast<BYTE**>(world + 0xC0);
        if (reinterpret_cast<ULONG_PTR>(top) >= 0x10000 && !IsBadReadPtr(top, 0x100)) {
            topVt = *reinterpret_cast<ULONG_PTR*>(top) - base;
            if (CamIsFrpgFilter(top)) found = top, where = 0;
            for (int off = 8; !found && off < 0x100; off += 8) {
                BYTE* q = *reinterpret_cast<BYTE**>(top + off);
                if (CamIsFrpgFilter(q)) { found = q; where = off; break; }
                if (reinterpret_cast<ULONG_PTR>(q) < 0x10000 || (reinterpret_cast<ULONG_PTR>(q) & 7) ||
                    IsBadReadPtr(q, 16 * 8))
                    continue;
                for (int i = 0; i < 16; ++i) {  // q = an array of filter pointers (hkArray data)
                    BYTE* e = reinterpret_cast<BYTE**>(q)[i];
                    if (CamIsFrpgFilter(e)) { found = e; where = 0x1000 + off * 16 + i; break; }
                }
            }
        }
        if (found) {
            g_camMatrix = reinterpret_cast<unsigned long long*>(found + 0x48);
            Log("camera collision: filter found (world+0xC0 vtable rva %llX, place %X), layer %u row %016llX, layer %u "
                "row %016llX", static_cast<unsigned long long>(topVt), where, kCamLayer, g_camMatrix[kCamLayer],
                kCamFreeLayer, g_camMatrix[kCamFreeLayer]);
            return g_camMatrix;
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        g_camMatrix = nullptr;
    }
    Log("camera collision: no FrpgCollisionFilter for world %p (world+0xC0 vtable rva %llX) - camera casts left to "
        "the game", g_camWorld, static_cast<unsigned long long>(topVt));
    return nullptr;
}

// Dev probe: which row-36 layer does the vanilla camera cast hit? Leaves row 63 as the caller set it.
static void CamProbeHit(CamCastFn orig, ULONG_PTR rva, void* w, unsigned info, float* from, float* dir,
                        unsigned long long rad, unsigned long long* m) {
    unsigned long long row = m[kCamLayer], keep = m[kCamFreeLayer];
    unsigned freeInfo = (info & ~0x3Fu) | kCamFreeLayer;
    float f0 = 1.f, f = 1.f;
    m[kCamFreeLayer] = row;
    bool hit0 = orig(w, freeInfo, from, dir, rad, nullptr, nullptr, &f0) != 0;
    int layer = -1;
    if (hit0) {
        for (int l = 0; l < 63 && layer < 0; ++l) {
            if (!(row >> l & 1)) continue;
            m[kCamFreeLayer] = row & ~(1ull << l);
            f = 1.f;
            bool hit = orig(w, freeInfo, from, dir, rad, nullptr, nullptr, &f) != 0;
            if (!hit || f > f0 + 1e-4f) layer = l;
        }
    }
    m[kCamFreeLayer] = keep;
    int slot = static_cast<int>((rva >> 4) & 7);
    DWORD now = GetTickCount();
    int key = hit0 ? layer : -2;
    if (key != g_camProbeLast[slot] || (hit0 && now - g_camProbeLogAt[slot] >= 1000)) {
        if (hit0)
            Log("[%7lu ms] camera collision: cast @%06llX hits layer %d at %.2f of %.2f m%s", now - g_t0,
                static_cast<unsigned long long>(rva), layer, f0,
                sqrtf(dir[0] * dir[0] + dir[1] * dir[1] + dir[2] * dir[2]),
                layer >= 0 && (g_camIgnoreLayers >> layer & 1) ? " (ignored by the DLL)" : "");
        else if (g_camProbeLast[slot] >= -1)
            Log("[%7lu ms] camera collision: cast @%06llX clear", now - g_t0, static_cast<unsigned long long>(rva));
        g_camProbeLast[slot] = key;
        g_camProbeLogAt[slot] = now;
    }
}

static unsigned long long CamCastCommon(CamCastFn orig, ULONG_PTR ra, void* w, unsigned info, float* from, float* dir,
                                        unsigned long long rad, float* outPos, void* outN, float* outFrac) {
    auto base = reinterpret_cast<ULONG_PTR>(GetModuleHandleA(nullptr));
    ULONG_PTR rva = ra - base;
    if ((info & 0x3F) != kCamLayer || !CamIsCameraCaller(rva) || (!g_camIgnoreLayers && !g_camProbe))
        return orig(w, info, from, dir, rad, outPos, outN, outFrac);
    unsigned long long* m = CamFilterMatrix(w);
    if (!m) return orig(w, info, from, dir, rad, outPos, outN, outFrac);
    if (g_camProbe) CamProbeHit(orig, rva, w, info, from, dir, rad, m);
    if (!g_camIgnoreLayers) return orig(w, info, from, dir, rad, outPos, outN, outFrac);
    m[kCamFreeLayer] = m[kCamLayer] & ~g_camIgnoreLayers;
    return orig(w, (info & ~0x3Fu) | kCamFreeLayer, from, dir, rad, outPos, outN, outFrac);
}

static unsigned long long __fastcall CamCastSDetour(void* w, unsigned info, float* from, float* dir,
                                                    unsigned long long rad, float* outPos, void* outN, float* outFrac) {
    return CamCastCommon(g_origCamCastS, reinterpret_cast<ULONG_PTR>(_ReturnAddress()), w, info, from, dir, rad, outPos,
                         outN, outFrac);
}

static unsigned long long __fastcall CamCastRDetour(void* w, unsigned info, float* from, float* dir,
                                                    unsigned long long rad, float* outPos, void* outN, float* outFrac) {
    return CamCastCommon(g_origCamCastR, reinterpret_cast<ULONG_PTR>(_ReturnAddress()), w, info, from, dir, rad, outPos,
                         outN, outFrac);
}

static void InstallCamCastHooks() {
    static const BYTE kPro[] = {0x40, 0x55, 0x56, 0x57, 0x41, 0x54, 0x41, 0x55, 0x41, 0x56, 0x41, 0x57, 0x48, 0x8D, 0xAC, 0x24};
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    BYTE* s = base + 0x2B0AF0;
    BYTE* r = base + 0x2B0860;
    // FrpgCollisionFilter vtable slot 1 (0x29FBD0) as a check that the filter layout is the one read in Ghidra
    if (memcmp(s, kPro, sizeof(kPro)) != 0 || memcmp(r, kPro, sizeof(kPro)) != 0 ||
        *reinterpret_cast<ULONG_PTR*>(base + kCamFilterVt + 8) != reinterpret_cast<ULONG_PTR>(base) + 0x29FBD0) {
        Log("camera collision: unexpected bytes @0x2B0AF0 / 0x2B0860 - off");
        g_camIgnoreLayers = 0;
        g_camProbe = false;
        return;
    }
    MH_STATUS a = MH_CreateHook(s, reinterpret_cast<void*>(&CamCastSDetour), reinterpret_cast<void**>(&g_origCamCastS));
    if (a == MH_OK) a = MH_EnableHook(s);
    MH_STATUS b = MH_CreateHook(r, reinterpret_cast<void*>(&CamCastRDetour), reinterpret_cast<void**>(&g_origCamCastR));
    if (b == MH_OK) b = MH_EnableHook(r);
    if (a != MH_OK || b != MH_OK) {
        if (a == MH_OK) MH_DisableHook(s);
        if (b == MH_OK) MH_DisableHook(r);
        g_camIgnoreLayers = 0;
        g_camProbe = false;
    }
    Log("camera collision: cast hooks @0x2B0AF0 / 0x2B0860: %s / %s", MH_StatusToString(a), MH_StatusToString(b));
}

// Camera push-out spheres (Ghidra 17.11). At the end of the camera update FUN_140236c60, when the camera's +0x2C4 byte
// is set, the game walks the sphere list [[0x141C7A130]+0x10] (node: centre +0x0, radius byte +0x10, flags +0x11,
// next +0x18). Characters add one per model point of type 0xE4 (FUN_140810180; radius NpcParam pushOutCamRegionRadius,
// 0 for every DSR row, else the point's own size). A sphere with flag 2 that holds the camera moves it along the view
// ray, away from the player, to the sphere's far side (then a cast from the pivot clamps it). Test 17.11: near the
// Taurus Demons this put the rendered camera 3.1-3.6 m behind ChrFollowCam's own position (+0x100), inside the
// model, for 0.1-0.5 s, with a one-frame jump in and out. PushOut=0 turns the flag test
// "test byte [rdi+0x11], 2" (RVA 0x23A023) into "test byte [rdi+0x11], 0", so every sphere is skipped and the camera
// stays where ChrFollowCam put it.
static void PatchCamPushOut() {
    static const BYTE kExpect[] = {0xF6, 0x47, 0x11, 0x02, 0x0F, 0x84};
    BYTE* p = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x23A023;
    if (memcmp(p, kExpect, sizeof(kExpect)) != 0) {
        Log("camera push-out: unexpected bytes @0x23A023 (%02X %02X %02X %02X) - left on", p[0], p[1], p[2], p[3]);
        g_camPushOut = true;
        return;
    }
    DWORD old = 0;
    if (!VirtualProtect(p + 3, 1, PAGE_EXECUTE_READWRITE, &old)) {
        Log("camera push-out: VirtualProtect failed (%lu) - left on", GetLastError());
        g_camPushOut = true;
        return;
    }
    p[3] = 0x00;
    VirtualProtect(p + 3, 1, old, &old);
    FlushInstructionCache(GetCurrentProcess(), p, sizeof(kExpect));
    Log("camera push-out: off (flag test @0x23A023 patched)");
}

// Fall damage (Ghidra 17.11, measured in game 17.11: HP lost = rate * max HP, exact). The rate formula's constants
// are plain .data floats (the developers' GameRule debug menu edits them), so the change writes new values, no code
// patch. Player rate = pow(h / [0x1A2B620], [0x1A2B628]) * equip weight factor (0.7..1.0), 0 under [0x1A2B630] (5 m),
// 1.0 (= death) from [0x1A2B61C] (20 m). DamagePercent p scales the player's rate by p/100 through the player-only
// reference height: 20 / sqrt(p/100). DeathHeight moves the shared 20 m limit (enemies too, but their own curve
// (h/15)^1.8 already reaches 100% HP at about 15 m, so for them it changes almost nothing). The player's landing
// death itself is not this limit: c0000.esd sends f224() >= 20 to state 97 (anim 6070, death), test 17.11 (20.5 m:
// formula -614 HP, death 360 ms later). tools/esd_fall_death.py moves that ESD limit; keep both equal.
static void SetFallDamage() {
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    float* death = reinterpret_cast<float*>(base + 0x1A2B61C);
    float* refPl = reinterpret_cast<float*>(base + 0x1A2B620);
    float* expPl = reinterpret_cast<float*>(base + 0x1A2B628);
    float* minH = reinterpret_cast<float*>(base + 0x1A2B630);
    if (*death != 20.0f || *refPl != 20.0f || *expPl != 2.0f || *minH != 5.0f) {
        Log("fall damage: unexpected constants @0x1A2B61C (%.2f %.2f %.2f %.2f) - left as the game's", *death, *refPl,
            *expPl, *minH);
        return;
    }
    *refPl = 20.0f / sqrtf(static_cast<float>(g_fallDamagePct) / 100.0f);
    *death = static_cast<float>(g_fallDeathHeight);
    Log("fall damage: player %d%% (reference height %.2f m), death from %.0f m", g_fallDamagePct, *refPl, *death);
}

#if ER_DIAG == 1
// Fall damage probe (dev builds only, read-only: logs, never changes the result). Ghidra 17.11:
// PlayerIns vtable slot +0x2A8 (FUN_14035f750, RVA 0x35F750) = fall damage rate for a fall height in metres:
//   h < [0x141A2B630] (5)  -> 0;  h >= [0x141A2B61C] (20) -> 1.0;
//   else pow(h / [0x141A2B620] (20), [0x141A2B628] (2)) * weight factor (FUN_1402df580, equip weight vs
//   m_fallDamage_DefaultWeight [0x141A2B634] = 100: piecewise table 0x141A2B640 / 0x141A2B658, 0.7..1.0).
// EnemyIns slot +0x2A8 (FUN_14034b1f0, RVA 0x34B1F0): pow(h / [0x141A2B624] (15), [0x141A2B62C] (1.8))
//   * (100 - NpcParam byte +0x120) * 0.01, same 5 m / 20 m limits.
// The caller (call [rax+0x2A8] at 0x14032820A) sits in Arxan-obfuscated code; this probe checks in game how the
// rate turns into HP lost (expected: rate * max HP).
using FallRateFn = float(__fastcall*)(void* chr, float height);
static FallRateFn g_origFallRatePl = nullptr;
static FallRateFn g_origFallRateEn = nullptr;
static BYTE* g_fallChr = nullptr;      // player whose HP the tick follows after a logged fall
static int g_fallHp = 0;
static DWORD g_fallAt = 0;

static float FallRateLog(FallRateFn orig, void* chr, float h, const char* who) {
    float r = orig(chr, h);
    static DWORD lastAt = 0;
    static float lastH = -1.0f;
    DWORD now = GetTickCount();
    __try {
        auto c = static_cast<BYTE*>(chr);
        int hp = *reinterpret_cast<int*>(c + 0x3E8), maxHp = *reinterpret_cast<int*>(c + 0x3EC);
        if (now - lastAt > 300 || fabsf(h - lastH) > 0.01f) {
            auto g = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
            bool pl = who[0] == 'p';
            float q = h / *reinterpret_cast<float*>(g + (pl ? 0x1A2B620 : 0x1A2B624));
            float curve = powf(q, *reinterpret_cast<float*>(g + (pl ? 0x1A2B628 : 0x1A2B62C)));
            Log("[%7lu ms] fall probe: %s chr=%p height=%.2f m rate=%.4f (curve %.4f, factor %.3f) HP %d/%d -> expected -%d",
                now - g_t0, who, chr, h, r, curve, curve > 0.0f ? r / curve : 0.0f, hp, maxHp,
                static_cast<int>(r * static_cast<float>(maxHp)));
        }
        lastAt = now;
        lastH = h;
        if (who[0] == 'p') { g_fallChr = c; g_fallHp = hp; g_fallAt = now ? now : 1; }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    return r;
}
static float __fastcall FallRatePlDetour(void* chr, float h) { return FallRateLog(g_origFallRatePl, chr, h, "player"); }
static float __fastcall FallRateEnDetour(void* chr, float h) { return FallRateLog(g_origFallRateEn, chr, h, "enemy"); }

// Logs every HP change of the player for 2 s after a logged fall rate.
static void FallProbeTick() {
    if (!g_fallAt) return;
    DWORD now = GetTickCount();
    __try {
        int hp = *reinterpret_cast<int*>(g_fallChr + 0x3E8);
        if (hp != g_fallHp) {
            Log("[%7lu ms] fall probe: player HP %d -> %d (%+d, %lu ms after the rate call)", now - g_t0, g_fallHp, hp,
                hp - g_fallHp, now - g_fallAt);
            g_fallHp = hp;
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) { g_fallAt = 0; }
    if (now - g_fallAt > 2000) g_fallAt = 0;
}

static void InstallFallProbe() {
    static const BYTE kPl[] = {0x48, 0x83, 0xEC, 0x38, 0x48, 0x8B, 0x01, 0x0F, 0x29, 0x74, 0x24, 0x20};
    static const BYTE kEn[] = {0x40, 0x53, 0x48, 0x83, 0xEC, 0x30, 0x48, 0x8B, 0x01, 0x48, 0x8B, 0xD9};
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    BYTE* pl = base + 0x35F750;
    BYTE* en = base + 0x34B1F0;
    if (memcmp(pl, kPl, sizeof(kPl)) != 0 || memcmp(en, kEn, sizeof(kEn)) != 0) {
        Log("fall probe: unexpected bytes @0x35F750 / 0x34B1F0 - off");
        return;
    }
    MH_STATUS a = MH_CreateHook(pl, reinterpret_cast<void*>(&FallRatePlDetour), reinterpret_cast<void**>(&g_origFallRatePl));
    if (a == MH_OK) a = MH_EnableHook(pl);
    MH_STATUS b = MH_CreateHook(en, reinterpret_cast<void*>(&FallRateEnDetour), reinterpret_cast<void**>(&g_origFallRateEn));
    if (b == MH_OK) b = MH_EnableHook(en);
    Log("fall probe: rate hooks @0x35F750 / 0x34B1F0: %s / %s", MH_StatusToString(a), MH_StatusToString(b));
}
#endif

static void InstallTurnDispatchHook() {
    static const BYTE kPrologue[] = {0x40, 0x53, 0x56, 0x57, 0x48, 0x83, 0xEC, 0x70, 0x0F, 0x29, 0x74, 0x24, 0x60};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x39F5C0;
    if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("turn clips: unexpected prologue @0x39F5C0 (%02X %02X) - no turn dispatcher hook", target[0], target[1]);
        g_lockTurnClipOff = false;
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&TurnDispatchDetour), reinterpret_cast<void**>(&g_origTurnDispatch));
    if (st == MH_OK) st = MH_EnableHook(target);
    if (st != MH_OK) { g_origTurnDispatch = nullptr; g_lockTurnClipOff = false; }
    static const BYTE kCut[] = {0x48, 0x83, 0xEC, 0x28, 0x4C, 0x8B, 0x41, 0x48};
    auto cut = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x37B3E0;
    if (st == MH_OK && g_lockTurnLoopFix && memcmp(cut, kCut, sizeof(kCut)) == 0) g_moveCutsClip = reinterpret_cast<MoveCutsClipFn>(cut);
    Log("lock turn loop fix: %s", g_moveCutsClip ? "on" : "off");
    Log("turn clips: turn dispatcher hook @0x39F5C0: %s", MH_StatusToString(st));
}

static void InstallChrPhysStepHook() {
    static const BYTE kPrologue[] = {0x40, 0x57, 0x48, 0x81, 0xEC, 0x80, 0x00, 0x00, 0x00, 0x0F, 0x29, 0x7C, 0x24, 0x50};
    auto target = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)) + 0x2BB150;
    if (memcmp(target, kPrologue, sizeof(kPrologue)) != 0) {
        Log("omniroll: unexpected prologue @0x2BB150 (%02X %02X) - skipping phys yaw hook", target[0], target[1]);
        return;
    }
    MH_STATUS st = MH_CreateHook(target, reinterpret_cast<void*>(&ChrPhysStepDetour), reinterpret_cast<void**>(&g_origChrPhysStep));
    if (st == MH_OK) st = MH_EnableHook(target);
    if (st != MH_OK) g_origChrPhysStep = nullptr;
    Log("omniroll: Havok yaw hold hook @0x2BB150: %s", MH_StatusToString(st));
}

// Deterministic wait for Arxan .text decryption and visible game window (works in ER_DIAG=0 and ER_DIAG=1).
static void WaitForGameReady() {
    static const BYTE kRollWrite[] = {0xC6, 0x87, 0x93, 0x00, 0x00, 0x00, 0x01, 0x80, 0x8F, 0xC4, 0x01, 0x00, 0x00, 0x01};
    static const BYTE kInputPro[]  = {0x48, 0x8B, 0xC4, 0x55, 0x56, 0x57, 0x41, 0x54, 0x41, 0x55, 0x41, 0x56};
    static const BYTE kAnimPro[]   = {0x48, 0x89, 0x5C, 0x24, 0x08, 0x48, 0x89, 0x6C, 0x24, 0x10};
    static const BYTE kPhysPro[]   = {0x40, 0x57, 0x48, 0x81, 0xEC, 0x80, 0x00, 0x00, 0x00};
    auto base = reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr));
    struct Find { DWORD pid; HWND wnd; } f{GetCurrentProcessId(), nullptr};
    bool codeReady = false;
    for (int i = 0; i < 480; ++i) {  // up to 120 s (480 * 250 ms)
        if (!f.wnd) {
            EnumWindows([](HWND w, LPARAM lp) -> BOOL {
                auto* q = reinterpret_cast<Find*>(lp);
                DWORD pid = 0;
                GetWindowThreadProcessId(w, &pid);
                if (pid == q->pid && IsWindowVisible(w)) { q->wnd = w; return FALSE; }
                return TRUE;
            }, reinterpret_cast<LPARAM>(&f));
        }
        __try {
            codeReady = memcmp(base + 0x398E4F, kRollWrite, sizeof(kRollWrite)) == 0 &&
                        memcmp(base + 0x396860, kInputPro, sizeof(kInputPro)) == 0 &&
                        memcmp(base + 0x37A040, kAnimPro, sizeof(kAnimPro)) == 0 &&
                        memcmp(base + 0x2BB150, kPhysPro, sizeof(kPhysPro)) == 0;
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            codeReady = false;
        }
        if (f.wnd && codeReady) break;
        Sleep(250);
    }
    Sleep(3000);  // allow Arxan post-decryption checks to settle before installing hooks
    Log("startup: window=%s decrypted=%d - installing hooks", f.wnd ? "yes" : "timeout", codeReady ? 1 : 0);
}

static DWORD WINAPI InitThread(LPVOID) {
    if (kDiag) if (HANDLE t = CreateThread(nullptr, 0, PadDiagThread, nullptr, 0, nullptr)) CloseHandle(t);
    MH_STATUS st = MH_Initialize();
    Log("MinHook: %s", MH_StatusToString(st));
#if ER_DIAG != 0
    if (g_debugPanelOn) winmode::Install();
#endif
    if (!GetModuleHandleA("DSROmniRoll.dll")) {
        WaitForGameReady();
    }
    if (kDevDiag) DumpDecryptedText();
    InstallInputProbe();
    InstallPlayAnimProbe();
    InstallWeaponClipHook();
    InstallRollPressHook();
    InstallChrPhysStepHook();
    if (!g_origJump) footik::Install();
    if (!g_origJump) airblow::Install();
#if ER_DIAG == 1
#endif
    if (!g_lockSprintFreeOn) g_lockSprintSpeedHold = false;
    if (!g_landRunOn) g_landDropBridge = false;
    const bool physHooks = !(g_jumpOffMask & 4);  // [Debug] JumpOffMask 4: neither physics hook (dev bisect)
    bool panelHook = false;  // the debug panel's noclip drives the velocity through the same hook
#if ER_DIAG != 0
    panelHook = g_debugPanelOn;
#endif
    if (panelHook || (physHooks && (g_lockSprintSpeedHold || g_landDropBridge || (g_landRunOn && g_landRunRootHoldMs) ||
                                    ((g_jumpAirModeOn || g_jumpFallG > 0.f || g_jumpReleaseMs > 0) && !g_origJump))))
        InstallChrVelHook();
    if (physHooks && g_jumpAirModeOn && !g_origJump) InstallJumpAirHook();
    if (g_lockSprintFreeOn && g_lockSprintLockGuard) InstallLockModeSetHook();
    else g_lockSprintLockGuard = false;
    if (!g_lockSprintFreeOn) g_lockTurnClipOff = false;
    if (g_lockTurnClipOff || g_lockTurnLoopFix) InstallTurnDispatchHook();
    if (g_lockTurnClipOff) InstallBigTurnHook();  // needs the dispatcher hook (the lock window starts there)
    if (g_lockTargetGuard) InstallTargetGuardHooks();
    if (g_camIgnoreLayers || g_camProbe) InstallCamCastHooks();
    underside::Install();
    if (!g_camPushOut) PatchCamPushOut();
    if (g_fallDamagePct != 100 || g_fallDeathHeight != 20) SetFallDamage();
    if (kDevDiag) InstallSubmitProbes();
#if ER_DIAG == 1
    InstallFallProbe();
#endif
    InstallDrinkSlowWalk();
    return 0;
}

extern "C" HRESULT WINAPI DirectInput8Create(HINSTANCE inst, DWORD ver, REFIID iid, LPVOID* out, LPUNKNOWN outer) {
    using Fn = HRESULT(WINAPI*)(HINSTANCE, DWORD, REFIID, LPVOID*, LPUNKNOWN);
    if (!LoadReal()) return E_FAIL;
    auto fn = reinterpret_cast<Fn>(GetProcAddress(g_real, "DirectInput8Create"));
    if (!fn) return E_FAIL;
    HRESULT hr = fn(inst, ver, iid, out, outer);
    Log("DirectInput8Create(ver=%#x) -> %#x", ver, hr);
    return hr;
}

BOOL WINAPI DllMain(HMODULE self, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(self);
        OpenLog(self);
        LoadConfigIni();
        RollKeyLoad(self);
        Log("er_engine etap 0 zaladowany");
        DescribeProcess();
        // MinHook nie w DllMain (loader lock) - osobny watek.
        if (HANDLE t = CreateThread(nullptr, 0, InitThread, nullptr, 0, nullptr)) CloseHandle(t);
    } else if (reason == DLL_PROCESS_DETACH && g_log) {
        MH_Uninitialize();
        LogAutoDump("koniec gry", true);
        Log("er_engine wyladowany");
        fclose(g_log);
    }
    return TRUE;
}

