// Debug panel for player tests (included from er_engine.cpp in ER_DIAG=1 and ER_DIAG=2 builds, never in release;
// the tester build ER_DIAG=2 runs it only with [Debug] Panel=1 in er_engine.ini).
// Keyboard only: every shortcut is Ctrl+Alt+<key>, active while the game window has focus.
//   1 noclip (gravity scale 0 + no map collision + height lock; PageUp / PageDown = up / down while on)
//   2 hitboxes, PAUSED (kHitboxEnabled = false: only reports "unavailable"; the game's own debug draw: CHR DBG object byte "All Draw Hit" + ChrFlags2.DrawHit on the player and every EnemyIns)
//   3 player cannot die (ChrDbg PlayerNoDead + NoDead flag + HP floor 1)        4 one-shot kills (ChrDbg PlayerExterminate)
//   5 freeze enemy AI (ChrDbg AllNoUpdateAI)         6 enemies do not attack (ChrDbg AllNoAttack)
//   7 save position                                   8 teleport to the saved position
//   9 arena reset: clear the boss-defeated event flags + warp to the last bonfire
//   0 write the panel state to the log
// Offsets are DSR-Gadget's for 1.03 (+0x10 on character fields), checked on this exe in
// docs\nieoficjalne\DZIENNIK_WNIOSKOW.md W-46; every toggle logs the raw flag words it wrote.
#pragma once
#include <tlhelp32.h>

namespace dbgpanel {

constexpr ULONG_PTR kChrDbgRva = 0x1C77E59;      // ChrDbg flag bytes (AOB 80 3D .. 00 48 8B 8F, instruction target)
constexpr ULONG_PTR kEventFlagsRva = 0x1C7C5F0;  // global: event flag manager (AOB 48 8B 0D .. 99 33 C2)
constexpr ULONG_PTR kSetEventFlagRva = 0x4F22B0; // FUN_1404f22b0(mgr, int id, char on, char create)
constexpr ULONG_PTR kFlagSlotRva = 0x4F39A0;     // FUN_1404f39a0(mgr, int id, char create) -> block holder (*holder = bit array)
constexpr ULONG_PTR kBonfireWarpRva = 0x4867E0;  // BonfireWarp(obj with *(obj+8) != 0, int action); action 1 = last bonfire
// chr+0x294 is NOT ChrFlags1 on this exe (test 2026-12-06: a changing float), so noclip uses the gravity scale of the
// physics controller instead (PosData+0x1E4, see PLAN "Kontroler fizyki").
constexpr int kChrFlags2 = 0x524;                // DrawHit 0x4, NoDead 0x20 (NoDead already used on bosses)
constexpr DWORD kDrawHit = 0x4, kNoDead = 0x20;
constexpr int kPhysGravityScale = 0x1E4;         // float in PosData (ChrMapData+0x28)
constexpr int kChrHealth = 0x3E8;                // int
constexpr int kMapFlags = 0x104;                 // ChrMapData: DisableMapHit 0x10
constexpr DWORD kDisableMapHit = 0x10;
constexpr int kMapWarp = 0x108, kMapWarpX = 0x110, kMapWarpY = 0x114, kMapWarpZ = 0x118, kMapWarpAngle = 0x124;
// ChrDbg indices (DSR-Gadget enum ChrDbg)
constexpr int kDbgPlayerNoDead = 0x0, kDbgPlayerExterminate = 0x1, kDbgAllNoAttack = 0xB, kDbgAllNoUpdateAI = 0xD;
// Boss-defeated flags read from the game's m*_*_00_00.emevd (work\analizy\debug_panel\boss_flags.py):
// event 1x?05392 of each boss map; 16 = Asylum Demon (m18_01), 15 = Gwyn (m18_00). 8 is the gap between 7 and 9, not seen.
constexpr int kBossFlags[] = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16,
                                   11500880, 11510880};  // + defeated flags: Devonia (m15_00), Godfrey (m15_01)
constexpr float kNoclipSpeed = 8.0f;  // m/s for PageUp / PageDown

static BYTE* Base() { return reinterpret_cast<BYTE*>(GetModuleHandleA(nullptr)); }

static bool Valid(const void* p) { return reinterpret_cast<ULONG_PTR>(p) > 0x10000; }

static BYTE* Player() {
    __try {
        BYTE* w = *reinterpret_cast<BYTE**>(Base() + 0x1C77E50);
        BYTE* p = Valid(w) ? *reinterpret_cast<BYTE**>(w + 0x68) : nullptr;
        return Valid(p) ? p : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

static BYTE* MapData(BYTE* chr) {
    __try {
        BYTE* m = *reinterpret_cast<BYTE**>(chr + 0x68);
        return Valid(m) ? m : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

static BYTE* PosData(BYTE* chr) {
    BYTE* m = MapData(chr);
    if (!m) return nullptr;
    __try {
        BYTE* p = *reinterpret_cast<BYTE**>(m + 0x28);
        return Valid(p) ? p : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

static DWORD* Dw(BYTE* base, int off) { return reinterpret_cast<DWORD*>(base + off); }

static void BeepAsync(DWORD freq, DWORD ms) {
    struct A { DWORD f, m; };
    CreateThread(nullptr, 0, [](LPVOID a) -> DWORD {
        A v = *static_cast<A*>(a);
        delete static_cast<A*>(a);
        Beep(v.f, v.m);
        return 0;
    }, new A{freq, ms}, 0, nullptr);
}

// Feedback has no HUD: high beep = on / done, low beep = off, very low long beep = failed. Always logged too.
static void Report(bool ok, bool on, const char* fmt, ...) {
    char msg[256];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf_s(msg, sizeof(msg), _TRUNCATE, fmt, ap);
    va_end(ap);
    Log("[%7lu ms] PANEL: %s", GetTickCount() - g_t0, msg);
    LogDump();  // the ring buffer is only written on F8; panel events go straight to the file
    if (!ok) BeepAsync(200, 300); else BeepAsync(on ? 1400 : 600, 90);
}

// Visit the player and every EnemyIns of WorldChrMan (same walk as ScanEnemyAggro).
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

static void SetFlagBits(BYTE* chr, int off, DWORD bits, bool on) {
    __try {
        if (on) *Dw(chr, off) |= bits; else *Dw(chr, off) &= ~bits;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// ---- 1: noclip -----------------------------------------------------------------------------------
static bool g_noclip = false;
static bool g_gravSaved = false;
static float g_gravOrig = 1.f;
static float g_holdY = 0.f;
constexpr float kNoclipLevels[] = {1.f, 2.f, 4.f, 8.f, 16.f};
constexpr int kNoclipLevelCount = 5;
static int g_noclipLevel = 2;  // x4 by default
static bool g_noclipHavePrev = false;  // previous-tick horizontal position, for the scaled step (reset on every toggle)
static float g_noclipPrevX = 0.f, g_noclipPrevZ = 0.f;

static void NoclipApply(bool on) {
    BYTE* pl = Player();
    BYTE* map = pl ? MapData(pl) : nullptr;
    BYTE* pos = pl ? PosData(pl) : nullptr;
    if (!pl || !map || !pos) { Report(false, false, "noclip: no player"); g_noclip = false; return; }
    g_noclipHavePrev = false;
    __try {
        float* gs = reinterpret_cast<float*>(pos + kPhysGravityScale);
        float before = *gs;
        if (on) {
            if (!g_gravSaved) { g_gravOrig = *gs; g_gravSaved = true; }
            *gs = 0.f;
            *Dw(map, kMapFlags) |= kDisableMapHit;
            g_holdY = *reinterpret_cast<float*>(pos + 0x14);
        } else {
            if (g_gravSaved) *gs = g_gravOrig;
            g_gravSaved = false;
            SetAnimSpeed(1.f);
            *Dw(map, kMapFlags) &= ~kDisableMapHit;
        }
        Report(true, on, "noclip %s (gravity scale pos+0x%X %.3f -> %.3f, MapFlags map+0x%X = 0x%08X)", on ? "ON" : "OFF",
               kPhysGravityScale, before, *gs, kMapFlags, *Dw(map, kMapFlags));
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Report(false, false, "noclip: exception while writing");
    }
}

static void NoclipTick(float dt) {
    if (!g_noclip) return;
    BYTE* pl = Player();
    BYTE* map = pl ? MapData(pl) : nullptr;
    BYTE* pos = pl ? PosData(pl) : nullptr;
    if (!pl || !map || !pos) return;
    __try {
        // keep it up: the game and the jump code rewrite these
        *reinterpret_cast<float*>(pos + kPhysGravityScale) = 0.f;
        *Dw(map, kMapFlags) |= kDisableMapHit;
        float up = 0.f;
        if (GetAsyncKeyState(VK_PRIOR) & 0x8000) up += 1.f;
        if (GetAsyncKeyState(VK_NEXT) & 0x8000) up -= 1.f;
        // Home / End = faster / slower: the walking animation (and with it the root motion) plays at kNoclipLevels[level],
        // the vertical keys scale the same way. Back to 1.0 when noclip goes off.
        static bool homePrev = false, endPrev = false;
        bool homeNow = (GetAsyncKeyState(VK_HOME) & 0x8000) != 0, endNow = (GetAsyncKeyState(VK_END) & 0x8000) != 0;
        if ((homeNow && !homePrev && g_noclipLevel < kNoclipLevelCount - 1) || (endNow && !endPrev && g_noclipLevel > 0)) {
            g_noclipLevel += (homeNow && !homePrev) ? 1 : -1;
            Report(true, homeNow, "noclip speed x%.0f", kNoclipLevels[g_noclipLevel]);
        }
        homePrev = homeNow;
        endPrev = endNow;
        // Horizontal speed: the walking animation stays at 1.0 and we multiply the step the game itself made since the
        // previous tick (test 2026-12-06: with the animation sped up x8 / x16 the horizontal speed did not come back down
        // after Home / End, only the vertical one did, because the gait logic reacted to the high speed). Linear in the
        // level, so it always returns with it.
        SetAnimSpeed(1.f);
        float* px = reinterpret_cast<float*>(pos + 0x10);
        float* pz = reinterpret_cast<float*>(pos + 0x18);
        bool scaled = false;
        float mult = kNoclipLevels[g_noclipLevel];
        if (g_noclipHavePrev && mult > 1.f) {
            float dx = *px - g_noclipPrevX, dz = *pz - g_noclipPrevZ;
            if (fabsf(dx) < 3.f && fabsf(dz) < 3.f && (dx != 0.f || dz != 0.f)) {  // not a warp / respawn jump
                *px += dx * (mult - 1.f);
                *pz += dz * (mult - 1.f);
                scaled = true;
            }
        }
        g_noclipPrevX = *px;
        g_noclipPrevZ = *pz;
        g_noclipHavePrev = true;
        // vertical speed grows slower than the horizontal one (test 2026-12-06: linear in the level made x8 / x16 fly up and
        // down far too fast): 3 m/s at x1, 5 at x2, 8.5 at x4, 14 at x8, 24 at x16
        g_holdY += up * kNoclipSpeed * 0.375f * powf(mult, 0.75f) * dt;
        *reinterpret_cast<float*>(pos + 0x14) = g_holdY;  // the height is ours while noclip is on
        if (up != 0.f || scaled) {
            // test 2026-12-06: a plain position write only stuck while W was held (the physics proxy overwrote it), so the
            // vertical (and the scaled horizontal) move also goes through the warp request, which the game applies to the
            // proxy as well
            *reinterpret_cast<float*>(map + kMapWarpX) = *reinterpret_cast<float*>(pos + 0x10);
            *reinterpret_cast<float*>(map + kMapWarpY) = g_holdY;
            *reinterpret_cast<float*>(map + kMapWarpZ) = *reinterpret_cast<float*>(pos + 0x18);
            *reinterpret_cast<float*>(map + kMapWarpAngle) = *reinterpret_cast<float*>(pos + 0x04);
            *(map + kMapWarp) = 1;
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// ---- 2: hitboxes ---------------------------------------------------------------------------------
// The game's own debug draw (work\analizy\hitbox_debugdraw, DZIENNIK W-47): the CHR DBG menu object `*(exe+0x1C77E88)` (created
// in retail too) holds the byte +0x39 "All Draw Hit"; the per-character debug function draws a capsule when that byte or one of
// ChrFlags2 bits 0xF (0x4 = DrawHit stays, 0x1/0x2/0x8 are one-shot and cleared by that function at its end) is set.
constexpr ULONG_PTR kDbgObjRva = 0x1C77E88;      // global pointer: CHR DBG object (0x120 bytes)
constexpr int kDbgAllDrawHit = 0x39, kDbgNpcLocal = 0x3A;
constexpr ULONG_PTR kDrawCtxRva = 0x1B68EC8;     // global pointer; *(+0x58) = draw context (FUN_14015e790), *(ctx+0x40) = command buffer
constexpr DWORD kDrawProbeBit = 0x1;             // one-shot ChrFlags2 bit used as a "was the debug function run" probe
// Paused 2026-12-06 (player's decision): the draw commands are built but nothing replays the buffer in retail, and
// writing dbg+0x39 crashed the game ~1.5 s after switching on. While false, Ctrl+Alt+2 only reports "unavailable":
// no HitboxApply, no hardware breakpoints, no dbg+0x39 write. The code below stays for a later attempt.
constexpr bool kHitboxEnabled = false;
static bool g_hitbox = false;
static DWORD g_hitboxAt = 0;
static DWORD g_probeAt = 0;
static int g_probeStep = 0;                      // 0 = idle, 1..6 = samples after switching on

static BYTE* DbgObj() {
    __try {
        BYTE* d = *reinterpret_cast<BYTE**>(Base() + kDbgObjRva);
        return Valid(d) ? d : nullptr;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

// ---- hardware breakpoints + one-shot instruction trace (DZIENNIK W-49/W-50) -----------------------
// Run 1 (14:44 build) showed the per-ChrIns debug function IS called ~26x per frame and always reaches its draw path, but the
// 0x7E emitter FUN_1401D7F30 never runs. This build records the real executed path of ONE call for the player: DR0 on the flags
// test (rdi = ChrIns) starts single-stepping (TF) inside the vectored handler, every executed RIP goes to a buffer until the
// function returns; the buffer is written to hitbox_trace.txt by the Tick thread (no I/O in the handler). DR1..DR3 only count
// the replay / render-pass entry points (about once a frame). Armed for ~3 s after Ctrl+Alt+2 on all threads, then cleared.
// The handler swallows every debug trap (stale DR values during re-arm must never reach the process as an unhandled exception).
struct HwBp { ULONG_PTR rva; const char* name; };
// Run 3 (W-51): the debug function records commands (trace of run 2: FUN_1402BF360 -> FUN_1401D8040 = cmd 0x7E), so the question is whether the
// render pass FUN_1401E1E40 (vtable slot, guard (pass+0x18) & (view+0x9C)) runs and replays the buffer (FUN_1401D9150 loop, handlers 0x1D9370 / 0x1D98C0).
// All four are at most once per frame. The one-shot trace (DR0 on 0x31F036) and the CHR DBG byte write are switched off: kUseDbgByte / kTrace.
constexpr bool kUseDbgByte = false;  // run 2 + 3 crashed ~1.5 s after switching on with dbg+0x39 = 1; run 3 separates that cause from the breakpoints
constexpr bool kTrace = false;
static const HwBp kHwSet[4] = {{0x1E1E40, "render pass exec"}, {0x1D9150, "buffer replay loop"}, {0x1D9370, "handler cmd 0x7E"}, {0x1D98C0, "handler payload"}};
static volatile DWORD g_passMaskA = 0xDEAD, g_passMaskB = 0xDEAD;  // (pass+0x18, view+0x9C) at the last execution of the render pass
constexpr int kTraceMax = 50000;
constexpr DWORD64 kTraceRspSlack = 0x140;  // stop when RSP rises this far above the start value (= function epilogue)
static ULONG_PTR g_hwAddr[4] = {};
static volatile LONG g_hwHits[4] = {};
static volatile LONG g_hwThreadsOk = 0, g_hwThreadsFail = 0, g_hwBusy = 0;
static PVOID g_hwVeh = nullptr;
static bool g_hwArmed = false;
static LONG g_hwPrev[4] = {};
static DWORD g_trRva[kTraceMax];
static volatile LONG g_trN = 0;
static volatile LONG g_trState = 0;  // 0 idle, 1 tracing, 2 done (waiting for the file), 3 written
static volatile DWORD g_trTid = 0;
static DWORD64 g_trRsp0 = 0;
static ULONG_PTR g_trChr = 0;

static void TraceRecord(CONTEXT* c) {
    ULONG_PTR b = reinterpret_cast<ULONG_PTR>(Base());
    LONG n = g_trN;
    if (n < kTraceMax) { g_trRva[n] = (c->Rip >= b && c->Rip < b + 0x2000000) ? static_cast<DWORD>(c->Rip - b) : 0xFFFFFFFFu; g_trN = n + 1; }
    if (g_trN >= kTraceMax || c->Rsp > g_trRsp0 + kTraceRspSlack) {
        c->EFlags &= ~0x100u;
        c->Dr7 &= ~1ull;  // DR0 off for this thread
        g_trState = 2;
    } else {
        c->EFlags |= 0x100u;  // TF: the next instruction traps again
    }
}

static LONG CALLBACK HwVeh(EXCEPTION_POINTERS* ep) {
    if (ep->ExceptionRecord->ExceptionCode != EXCEPTION_SINGLE_STEP) return EXCEPTION_CONTINUE_SEARCH;
    CONTEXT* c = ep->ContextRecord;
    DWORD64 dr6 = c->Dr6;
    bool bpHit = (dr6 & 0xF) != 0;
    bool tracingHere = g_trState == 1 && GetCurrentThreadId() == g_trTid;
    if (!bpHit && !(tracingHere && (dr6 & 0x4000))) return EXCEPTION_CONTINUE_SEARCH;
    bool started = false;
    if (bpHit) {
        for (int i = 0; i < 4; i++) {
            if (!((dr6 >> i) & 1) || !g_hwAddr[i] || c->Rip != g_hwAddr[i]) continue;  // stale / foreign: swallowed below
            InterlockedIncrement(&g_hwHits[i]);
            if (i == 0 && !kTrace) {  // render pass: rcx = pass object, rdx = view; remember the guard masks
                __try {
                    g_passMaskA = *reinterpret_cast<DWORD*>(c->Rcx + 0x18);
                    g_passMaskB = *reinterpret_cast<DWORD*>(c->Rdx + 0x9C);
                } __except (EXCEPTION_EXECUTE_HANDLER) {}
            }
            if (kTrace && i == 0 && g_trState == 0) {
                BYTE* chr = reinterpret_cast<BYTE*>(c->Rdi);
                if (chr && chr == Player()) {
                    g_trChr = reinterpret_cast<ULONG_PTR>(chr);
                    g_trTid = GetCurrentThreadId();
                    g_trRsp0 = c->Rsp;
                    g_trN = 0;
                    g_trState = 1;
                    started = true;
                }
            }
        }
        c->EFlags |= 0x10000;  // RF: resume past the breakpointed instruction without re-triggering
    }
    if (started) {
        TraceRecord(c);
        c->EFlags |= 0x10000;
    } else if (tracingHere && (dr6 & 0x4000)) {
        TraceRecord(c);
    }
    c->Dr6 = 0;
    return EXCEPTION_CONTINUE_EXECUTION;
}

// Worker thread: sets (or clears) DR0..3 on every other thread of the process. Runs in its own thread so the thread that calls
// the panel Tick (possibly the game's own) is covered too.
static DWORD WINAPI HwApplyThread(LPVOID arg) {
    bool arm = arg != nullptr;
    DWORD me = GetCurrentThreadId(), pid = GetCurrentProcessId();
    DWORD tids[512];
    int n = 0;
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    if (snap != INVALID_HANDLE_VALUE) {
        THREADENTRY32 te;
        te.dwSize = sizeof(te);
        if (Thread32First(snap, &te)) do {
            if (te.th32OwnerProcessID == pid && te.th32ThreadID != me && n < 512) tids[n++] = te.th32ThreadID;
        } while (Thread32Next(snap, &te));
        CloseHandle(snap);
    }
    LONG ok = 0, fail = 0;
    for (int i = 0; i < n; i++) {
        HANDLE h = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT | THREAD_SET_CONTEXT, FALSE, tids[i]);
        if (!h) { ++fail; continue; }
        if (SuspendThread(h) == static_cast<DWORD>(-1)) { CloseHandle(h); ++fail; continue; }
        CONTEXT c;
        ZeroMemory(&c, sizeof(c));
        c.ContextFlags = CONTEXT_DEBUG_REGISTERS;
        if (GetThreadContext(h, &c)) {
            c.Dr0 = arm ? g_hwAddr[0] : 0;
            c.Dr1 = arm ? g_hwAddr[1] : 0;
            c.Dr2 = arm ? g_hwAddr[2] : 0;
            c.Dr3 = arm ? g_hwAddr[3] : 0;
            c.Dr6 = 0;
            c.Dr7 = arm ? 0x55 : 0;  // L0..L3 set, RW/LEN = 0 (execute)
            if (SetThreadContext(h, &c)) ++ok; else ++fail;
        } else {
            ++fail;
        }
        ResumeThread(h);
        CloseHandle(h);
    }
    g_hwThreadsOk = ok;
    g_hwThreadsFail = fail;
    InterlockedExchange(&g_hwBusy, 0);
    return 0;
}

static void HwLog(const char* fmt, ...) {  // panel log line without a beep
    char msg[400];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf_s(msg, sizeof(msg), _TRUNCATE, fmt, ap);
    va_end(ap);
    Log("[%7lu ms] PANEL: %s", GetTickCount() - g_t0, msg);
    LogDump();
}

static void HwArm(bool on) {
    if (on && !g_hwVeh) g_hwVeh = AddVectoredExceptionHandler(1, HwVeh);
    if (on) {
        for (int i = 0; i < 4; i++) { g_hwAddr[i] = reinterpret_cast<ULONG_PTR>(Base()) + kHwSet[i].rva; g_hwHits[i] = 0; g_hwPrev[i] = 0; }
        g_trState = 0;
        g_trN = 0;
        char b[260];
        int len = 0;
        for (int i = 0; i < 4; i++) {
            __try {
                BYTE* p = reinterpret_cast<BYTE*>(g_hwAddr[i]);
                len += sprintf_s(b + len, sizeof(b) - len, "%s@%05llX=%02X%02X%02X%02X%02X%02X ", kHwSet[i].name,
                                 static_cast<unsigned long long>(kHwSet[i].rva), p[0], p[1], p[2], p[3], p[4], p[5]);
            } __except (EXCEPTION_EXECUTE_HANDLER) { len += sprintf_s(b + len, sizeof(b) - len, "%s=unreadable ", kHwSet[i].name); }
        }
        HwLog("HWBP live bytes: %s", b);
    }
    g_hwArmed = on;
    if (InterlockedCompareExchange(&g_hwBusy, 1, 0) != 0) { HwLog("HWBP: previous apply still running, skipped"); return; }
    HANDLE t = CreateThread(nullptr, 0, HwApplyThread, on ? reinterpret_cast<LPVOID>(1) : nullptr, 0, nullptr);
    if (t) CloseHandle(t); else InterlockedExchange(&g_hwBusy, 0);
}

static void TraceFinish() {  // Tick thread: write the recorded path once
    if (g_trState != 2) return;
    LONG n = g_trN;
    char path[MAX_PATH];
    sprintf_s(path, "%shitbox_trace.txt", g_dir);
    int emit = 0, at335079 = 0, outside = 0;
    FILE* f = nullptr;
    if (fopen_s(&f, path, "w") == 0 && f) {
        for (LONG i = 0; i < n; i++) {
            DWORD r = g_trRva[i];
            if (r == 0x1D7F30) ++emit;
            if (r == 0x335079) ++at335079;
            if (r == 0xFFFFFFFFu) ++outside;
            fprintf(f, "%X\n", r);
        }
        fclose(f);
    }
    char tail[160];
    int len = 0;
    for (LONG i = (n > 6 ? n - 6 : 0); i < n; i++) len += sprintf_s(tail + len, sizeof(tail) - len, "%X ", g_trRva[i]);
    HwLog("TRACE done: %ld instructions of one player call (chr %p, thread %lu), entered 0x1D7F30 x%d, reached 0x335079 x%d, outside-exe steps %d, last RVAs: %s-> %s",
          n, reinterpret_cast<void*>(g_trChr), g_trTid, emit, at335079, outside, tail, path);
    g_trState = 3;
}

static void HwSample(int idx) {
    LONG h[4];
    for (int i = 0; i < 4; i++) h[i] = g_hwHits[i];
    HwLog("HWBP #%d (threads ok %ld fail %ld): %s +%ld, %s +%ld, %s +%ld, %s +%ld | pass guard masks 0x%X & 0x%X | trace state %ld steps %ld",
          idx, g_hwThreadsOk, g_hwThreadsFail, kHwSet[0].name, h[0] - g_hwPrev[0], kHwSet[1].name, h[1] - g_hwPrev[1], kHwSet[2].name, h[2] - g_hwPrev[2],
          kHwSet[3].name, h[3] - g_hwPrev[3], g_passMaskA, g_passMaskB, g_trState, g_trN);
    for (int i = 0; i < 4; i++) g_hwPrev[i] = h[i];
}

// Raw state of the draw pipeline for the log: player ChrFlags2, command buffer cursor / base / size (cursor - base moves while
// commands are recorded), whether the debug object byte is set.
static void HitboxSample(const char* tag) {
    BYTE* pl = Player();
    BYTE* d = DbgObj();
    DWORD f2 = 0;
    unsigned dbgAll = 0xFF;
    ULONG_PTR p1 = 0, ctx = 0, cmd = 0, cur = 0, bas = 0, sz = 0;
    if (pl) __try { f2 = *Dw(pl, kChrFlags2); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (d) __try { dbgAll = *(d + kDbgAllDrawHit); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    __try {
        p1 = *reinterpret_cast<ULONG_PTR*>(Base() + kDrawCtxRva);
        if (Valid(reinterpret_cast<void*>(p1))) ctx = *reinterpret_cast<ULONG_PTR*>(p1 + 0x58);
        if (Valid(reinterpret_cast<void*>(ctx))) cmd = *reinterpret_cast<ULONG_PTR*>(ctx + 0x40);
        if (Valid(reinterpret_cast<void*>(cmd))) {
            cur = *reinterpret_cast<ULONG_PTR*>(cmd + 0x10);
            bas = *reinterpret_cast<ULONG_PTR*>(cmd + 0x18);
            sz = *reinterpret_cast<ULONG_PTR*>(cmd + 0x20);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    Report(true, true, "hitbox probe %s: player flags2=0x%08X (one-shot bit 0x%X %s) dbg+0x%X=%u drawctx=%p cmdbuf=%p cursor-base=%lld size=0x%llX",
           tag, f2, kDrawProbeBit, (f2 & kDrawProbeBit) ? "still set" : "cleared", kDbgAllDrawHit, dbgAll,
           reinterpret_cast<void*>(ctx), reinterpret_cast<void*>(cmd), static_cast<long long>(cur - bas),
           static_cast<unsigned long long>(sz));
}

static void HitboxApply(bool on) {
    BYTE* pl = Player();
    BYTE* d = DbgObj();
    int n = ForEachEnemy([&](BYTE* chr) { SetFlagBits(chr, kChrFlags2, kDrawHit, on); });
    if (pl) SetFlagBits(pl, kChrFlags2, kDrawHit, on);
    unsigned before = 0xFF, after = 0xFF;
    if (d && kUseDbgByte) __try { before = *(d + kDbgAllDrawHit); *(d + kDbgAllDrawHit) = on ? 1 : 0; after = *(d + kDbgAllDrawHit); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    DWORD w = 0;
    if (pl) __try { w = *Dw(pl, kChrFlags2); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    Report(pl != nullptr, on, "hitboxes %s: player + %d enemies (ChrFlags2 chr+0x%X = 0x%08X), All Draw Hit dbg(%p)+0x%X %u -> %u", on ? "ON" : "OFF",
           n, kChrFlags2, w, d, kDbgAllDrawHit, before, after);
    if (on && pl) {
        SetFlagBits(pl, kChrFlags2, kDrawProbeBit, true);  // the debug function clears it at its end: shows whether it runs at all
        g_probeStep = 1;
        g_probeAt = GetTickCount();
        HwArm(true);
    } else {
        g_probeStep = 0;
        if (g_hwArmed) HwArm(false);
    }
}

static void HitboxTick() {  // new enemies appear while walking: re-apply four times a second
    if (!g_hitbox) return;
    DWORD now = GetTickCount();
    TraceFinish();
    if (g_probeStep > 0 && now - g_probeAt >= 700) {  // 4 samples, 0.7 s apart, then breakpoints off and silence
        g_probeAt = now;
        HwSample(g_probeStep);
        if (++g_probeStep > 4) { g_probeStep = 0; HwArm(false); }
    }
    if (now - g_hitboxAt < 250) return;
    g_hitboxAt = now;
    if (BYTE* d = DbgObj()) if (kUseDbgByte) __try { *(d + kDbgAllDrawHit) = 1; } __except (EXCEPTION_EXECUTE_HANDLER) {}
    ForEachEnemy([&](BYTE* chr) { SetFlagBits(chr, kChrFlags2, kDrawHit, true); });
    if (BYTE* pl = Player()) SetFlagBits(pl, kChrFlags2, kDrawHit, true);
}

// ---- 3-6: ChrDbg flags ---------------------------------------------------------------------------
static bool g_immortal = false;

static void DbgToggle(int idx, const char* name) {
    __try {
        BYTE* f = Base() + kChrDbgRva + idx;
        *f = *f ? 0 : 1;
        Report(true, *f != 0, "ChrDbg.%s (+0x%X) = %u", name, idx, *f);
        if (idx == kDbgPlayerNoDead) {  // test 2026-12-06: ChrDbg alone left a rare death animation; add NoDead + HP floor
            g_immortal = *f != 0;
            if (BYTE* pl = Player()) SetFlagBits(pl, kChrFlags2, kNoDead, g_immortal);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Report(false, false, "ChrDbg.%s: exception", name);
    }
}

static void ImmortalTick() {
    if (!g_immortal) return;
    BYTE* pl = Player();
    if (!pl) return;
    __try {
        *Dw(pl, kChrFlags2) |= kNoDead;
        int* hp = reinterpret_cast<int*>(pl + kChrHealth);
        if (*hp < 1) *hp = 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

// ---- 7-8: position -------------------------------------------------------------------------------
static bool g_saved = false;
static float g_savedPos[3], g_savedAngle;

// The saved position survives restarts of the game: er_panel_pos.txt next to the DLL ("x y z angle"). It is only meaningful in the
// map it was saved in (no map id is stored).
static bool PosFile(char* path, size_t n) {
    HMODULE hm = nullptr;
    if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                            reinterpret_cast<LPCSTR>(&PosFile), &hm))
        return false;
    DWORD len = GetModuleFileNameA(hm, path, static_cast<DWORD>(n));
    if (!len || len >= n) return false;
    char* slash = strrchr(path, '\\');
    if (!slash || static_cast<size_t>(slash - path) + 20 > n) return false;
    strcpy_s(slash + 1, n - (slash + 1 - path), "er_panel_pos.txt");
    return true;
}

static void PosFileWrite() {
    char path[MAX_PATH];
    if (!PosFile(path, sizeof(path))) return;
    FILE* f = nullptr;
    if (fopen_s(&f, path, "w") == 0 && f) {
        fprintf(f, "%.6f %.6f %.6f %.6f\n", g_savedPos[0], g_savedPos[1], g_savedPos[2], g_savedAngle);
        fclose(f);
    }
}

static void PosFileLoad() {
    char path[MAX_PATH];
    if (!PosFile(path, sizeof(path))) return;
    FILE* f = nullptr;
    if (fopen_s(&f, path, "r") != 0 || !f) return;
    float v[4];
    if (fscanf_s(f, "%f %f %f %f", &v[0], &v[1], &v[2], &v[3]) == 4) {
        g_savedPos[0] = v[0]; g_savedPos[1] = v[1]; g_savedPos[2] = v[2]; g_savedAngle = v[3];
        g_saved = true;
        Log("[%7lu ms] PANEL: saved position loaded from file: %.2f %.2f %.2f angle %.3f", GetTickCount() - g_t0, v[0], v[1], v[2], v[3]);
    }
    fclose(f);
}

static void PosSave() {
    BYTE* pl = Player();
    BYTE* pos = pl ? PosData(pl) : nullptr;
    if (!pos) { Report(false, false, "save position: no player"); return; }
    __try {
        g_savedPos[0] = *reinterpret_cast<float*>(pos + 0x10);
        g_savedPos[1] = *reinterpret_cast<float*>(pos + 0x14);
        g_savedPos[2] = *reinterpret_cast<float*>(pos + 0x18);
        g_savedAngle = *reinterpret_cast<float*>(pos + 0x04);
        g_saved = true;
        PosFileWrite();
        Report(true, true, "position saved: %.2f %.2f %.2f angle %.3f", g_savedPos[0], g_savedPos[1], g_savedPos[2], g_savedAngle);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Report(false, false, "save position: exception");
    }
}

static void PosTeleport() {
    BYTE* pl = Player();
    BYTE* map = pl ? MapData(pl) : nullptr;
    if (!map) { Report(false, false, "teleport: no player"); return; }
    if (!g_saved) { Report(false, false, "teleport: no saved position (Ctrl+Alt+7 first)"); return; }
    if (g_noclip) { g_noclip = false; NoclipApply(false); }  // the noclip height lock would fight the warp
    __try {
        *reinterpret_cast<float*>(map + kMapWarpX) = g_savedPos[0];
        *reinterpret_cast<float*>(map + kMapWarpY) = g_savedPos[1];
        *reinterpret_cast<float*>(map + kMapWarpZ) = g_savedPos[2];
        *reinterpret_cast<float*>(map + kMapWarpAngle) = g_savedAngle;
        *(map + kMapWarp) = 1;
        Report(true, true, "teleport requested to %.2f %.2f %.2f", g_savedPos[0], g_savedPos[1], g_savedPos[2]);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        Report(false, false, "teleport: exception");
    }
}

// ---- 9: arena reset ------------------------------------------------------------------------------
static BYTE* EventMgr() {
    __try {
        BYTE* m = *reinterpret_cast<BYTE**>(Base() + kEventFlagsRva);
        return Valid(m) && *(m + 0x224) ? m : nullptr;  // the game's own functions test +0x224 first
    } __except (EXCEPTION_EXECUTE_HANDLER) { return nullptr; }
}

// Read one event flag through the game's own slot lookup (same maths as FUN_1404f2440 / FUN_1404f22b0). -1 = unknown.
static int EventFlagGet(BYTE* mgr, int id) {
    using SlotFn = ULONG_PTR*(__fastcall*)(void*, int, char);
    __try {
        auto slot = reinterpret_cast<SlotFn>(Base() + kFlagSlotRva);
        ULONG_PTR* h = slot(mgr, id, 0);
        if (!Valid(h) || !Valid(reinterpret_cast<void*>(*h))) return -1;
        unsigned n = static_cast<unsigned>(id) % 1000u;
        DWORD w = *reinterpret_cast<DWORD*>(*h + (n >> 5) * 4);
        return (w >> (0x1F - (n & 0x1F))) & 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) { return -1; }
}

static void EventFlagSet(BYTE* mgr, int id, bool on) {
    using SetFn = void(__fastcall*)(void*, int, char, char);
    __try {
        reinterpret_cast<SetFn>(Base() + kSetEventFlagRva)(mgr, id, on ? 1 : 0, 0);
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
}

static void ArenaReset() {
    BYTE* mgr = EventMgr();
    BYTE* pl = Player();
    BYTE* ctrl = pl;  // BonfireWarp only needs *(arg+8) != 0; PlayerIns+8 is the handle (PlayerIns+0x68+8 was 0, test 12-06)
    if (!mgr || !ctrl) { Report(false, false, "arena reset: no event manager or player (mgr=%p player=%p)", mgr, pl); return; }
    char before[160] = "", after[160] = "";
    int bl = 0, al = 0;
    for (int id : kBossFlags) {
        int b = EventFlagGet(mgr, id);
        if (b != 0) bl += sprintf_s(before + bl, sizeof(before) - bl, "%d:%d ", id, b);  // only those not already 0
        EventFlagSet(mgr, id, false);
        int a = EventFlagGet(mgr, id);
        if (a != 0) al += sprintf_s(after + al, sizeof(after) - al, "%d:%d ", id, a);
    }
    Log("[%7lu ms] PANEL: boss flags not 0 before clearing: [%s] still not 0 after: [%s]", GetTickCount() - g_t0, before, after);
    bool ok = false;
    __try {
        if (*reinterpret_cast<ULONG_PTR*>(ctrl + 8)) {
            using WarpFn = int(__fastcall*)(void*, int);
            int r = reinterpret_cast<WarpFn>(Base() + kBonfireWarpRva)(ctrl, 1);
            ok = true;
            Report(true, true, "arena reset: boss flags cleared, BonfireWarp(action 1) returned %d", r);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (!ok) Report(false, false, "arena reset: BonfireWarp not called or crashed (*(player+8) empty?)");
}

// ---- 0: state ------------------------------------------------------------------------------------
static void StateDump() {
    char dbg[96] = "";
    int l = 0;
    __try {
        for (int i = 0; i <= 0xD; i++) l += sprintf_s(dbg + l, sizeof(dbg) - l, "%u", *(Base() + kChrDbgRva + i));
    } __except (EXCEPTION_EXECUTE_HANDLER) {}
    BYTE* pl = Player();
    BYTE* pos = pl ? PosData(pl) : nullptr;
    float x = 0, y = 0, z = 0;
    DWORD f2 = 0;
    int hp = 0;
    float gs = -1.f;
    if (pos) __try { x = *reinterpret_cast<float*>(pos + 0x10); y = *reinterpret_cast<float*>(pos + 0x14); z = *reinterpret_cast<float*>(pos + 0x18); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (pl) __try { f2 = *Dw(pl, kChrFlags2); hp = *reinterpret_cast<int*>(pl + kChrHealth); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    if (pos) __try { gs = *reinterpret_cast<float*>(pos + kPhysGravityScale); } __except (EXCEPTION_EXECUTE_HANDLER) {}
    Report(pl != nullptr, true,
           "state: noclip=%d hitbox=%d immortal=%d saved=%d ChrDbg[0..D]=%s player pos %.2f %.2f %.2f hp=%d flags2=0x%08X gravScale=%.3f",
           g_noclip, g_hitbox, g_immortal, g_saved, dbg, x, y, z, hp, f2, gs);
}

// ---- keys ----------------------------------------------------------------------------------------
static void Tick(float dt) {
    DWORD pid = 0;
    HWND fg = GetForegroundWindow();
    if (fg) GetWindowThreadProcessId(fg, &pid);
    if (pid != GetCurrentProcessId()) return;
    static bool posLoaded = false;
    if (!posLoaded) { posLoaded = true; PosFileLoad(); }
    NoclipTick(dt);
    ImmortalTick();
    HitboxTick();
    static bool prev[10] = {};
    bool chord = (GetAsyncKeyState(VK_CONTROL) & 0x8000) && (GetAsyncKeyState(VK_MENU) & 0x8000);
    for (int i = 0; i < 10; i++) {
        bool down = chord && (GetAsyncKeyState('0' + i) & 0x8000);
        if (down && !prev[i]) {
            switch (i) {
                case 1: g_noclip = !g_noclip; NoclipApply(g_noclip); break;
                case 2:
                    if (kHitboxEnabled) { g_hitbox = !g_hitbox; HitboxApply(g_hitbox); }
                    else Report(false, false, "hitboxes: unavailable in this build (paused 2026-12-06)");
                    break;
                case 3: DbgToggle(kDbgPlayerNoDead, "PlayerNoDead"); break;
                case 4: DbgToggle(kDbgPlayerExterminate, "PlayerExterminate"); break;
                case 5: DbgToggle(kDbgAllNoUpdateAI, "AllNoUpdateAI"); break;
                case 6: DbgToggle(kDbgAllNoAttack, "AllNoAttack"); break;
                case 7: PosSave(); break;
                case 8: PosTeleport(); break;
                case 9: ArenaReset(); break;
                case 0: StateDump(); break;
            }
        }
        prev[i] = down;
    }
}

}  // namespace dbgpanel
