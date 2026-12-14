// On-screen part of the debug panel (ER_DIAG builds only, included from debug_panel.h).
// A transparent, click-through window over the top right corner of the game window. It shows panel changes as
// "name  ON / OFF" for a few seconds, and the key menu (HOME) while it is open. Text is drawn with GDI into a
// per-pixel alpha bitmap: no DirectX hook and no third-party library.
// All text is plain ASCII (Polish without diacritics), so the compiler reads it the same on every system.
#pragma once
#include <cwchar>
#include <cstring>

namespace dbghud {

constexpr int kW = 620;          // window size (px)
constexpr int kH = 880;
constexpr int kMaxLines = 6;     // flash lines at the top
constexpr int kMaxRows = 20;     // menu rows
constexpr int kLineH = 34;
constexpr int kMenuTop = 236;    // the menu starts below the flash lines
constexpr int kRowH = 26;
constexpr DWORD kFlashMs = 3000; // how long a flash line stays

enum Tone { kToneNeutral = 0, kToneOn, kToneOff, kToneBad, kToneSel, kToneCount };

struct Line { wchar_t label[64]; wchar_t value[24]; int tone; };
struct Row { wchar_t label[64]; wchar_t key[40]; int tone; int keyTone; };
struct Pub {
    bool enabled;
    wchar_t font[64];
    int nLines;
    Line lines[kMaxLines];
    bool menu;
    wchar_t header[64];
    int nRows;
    Row rows[kMaxRows];
    wchar_t foot1[96];
    wchar_t foot2[96];
};

static const COLORREF kToneColor[kToneCount] = {
    RGB(0xE8, 0xDC, 0xC0),  // neutral: parchment
    RGB(0xE8, 0xB0, 0x40),  // on: gold
    RGB(0x80, 0x80, 0x80),  // off: grey
    RGB(0xE0, 0x50, 0x40),  // bad: red
    RGB(0xF5, 0xC8, 0x60),  // selected row: bright gold
};

template <size_t N> static void CopyW(wchar_t (&dst)[N], const wchar_t* src) {
    wcsncpy_s(dst, N, src ? src : L"", _TRUNCATE);
}

// ---- flash lines (game thread) -------------------------------------------------------------------
static Line g_flash[kMaxLines];
static DWORD g_flashUntil[kMaxLines];
static int g_flashN = 0;

static void Flash(const wchar_t* label, const wchar_t* value, int tone) {
    if (g_flashN == kMaxLines) {  // full: the oldest line goes
        for (int i = 1; i < kMaxLines; i++) {
            g_flash[i - 1] = g_flash[i];
            g_flashUntil[i - 1] = g_flashUntil[i];
        }
        g_flashN--;
    }
    Line& l = g_flash[g_flashN];
    CopyW(l.label, label);
    CopyW(l.value, value);
    l.tone = tone;
    g_flashUntil[g_flashN] = GetTickCount() + kFlashMs;
    g_flashN++;
}

// ---- shared state (game thread writes, overlay thread reads) --------------------------------------
static CRITICAL_SECTION g_cs;
static bool g_started = false;
static Pub g_shared;
static Pub g_last;
static bool g_lastValid = false;
static volatile LONG g_gen = 0;  // +1 every time g_shared changes

// ---- drawing -------------------------------------------------------------------------------------
static DWORD g_acc[kW * kH];  // the picture so far, premultiplied BGRA

// Composites one colour layer (text drawn in `col` on black, so each pixel = colour * coverage) over g_acc.
static void Composite(const DWORD* src, COLORREF col) {
    const int cr = GetRValue(col), cg = GetGValue(col), cb = GetBValue(col);
    int cmax = cr;
    int shift = 16;
    if (cg > cmax) { cmax = cg; shift = 8; }
    if (cb > cmax) { cmax = cb; shift = 0; }
    if (cmax <= 0) return;
    const int n = kW * kH;
    for (int i = 0; i < n; i++) {
        const DWORD s = src[i];
        if (!s) continue;
        const int sb = s & 0xFF, sg = (s >> 8) & 0xFF, sr = (s >> 16) & 0xFF;
        int a = static_cast<int>((s >> shift) & 0xFF) * 255 / cmax;  // coverage of the strongest colour channel
        if (a > 255) a = 255;
        const int ia = 255 - a;
        const int pr = sr < a ? sr : a, pg = sg < a ? sg : a, pb = sb < a ? sb : a;
        const DWORD d = g_acc[i];
        const int da = (d >> 24) & 0xFF, dr = (d >> 16) & 0xFF, dg = (d >> 8) & 0xFF, db = d & 0xFF;
        const int oa = a + da * ia / 255;
        const int orr = pr + dr * ia / 255, og = pg + dg * ia / 255, ob = pb + db * ia / 255;
        g_acc[i] = (static_cast<DWORD>(oa) << 24) | (static_cast<DWORD>(orr) << 16) |
                   (static_cast<DWORD>(og) << 8) | static_cast<DWORD>(ob);
    }
}

static void Put(HDC dc, int tone, int want, RECT rc, const wchar_t* text, UINT fmt) {
    if (tone != want || !text || !text[0]) return;
    DrawTextW(dc, text, -1, &rc, fmt);
}

// Draws every item of one tone (the caller sets the text colour).
static void DrawTone(HDC dc, const Pub& p, int t) {
    const UINT single = DT_SINGLELINE | DT_VCENTER | DT_NOPREFIX | DT_END_ELLIPSIS;
    for (int i = 0; i < p.nLines; i++) {
        const int y = 16 + i * kLineH;
        Put(dc, kToneNeutral, t, RECT{16, y, kW - 220, y + kLineH}, p.lines[i].label, single | DT_LEFT);
        Put(dc, p.lines[i].tone, t, RECT{kW - 220, y, kW - 16, y + kLineH}, p.lines[i].value, single | DT_RIGHT);
    }
    if (!p.menu) return;
    Put(dc, kToneSel, t, RECT{16, kMenuTop, kW - 16, kMenuTop + 36}, p.header, single | DT_LEFT);
    for (int i = 0; i < p.nRows; i++) {
        const int y = kMenuTop + 40 + i * kRowH;
        Put(dc, p.rows[i].tone, t, RECT{16, y, kW - 230, y + kRowH}, p.rows[i].label, single | DT_LEFT);
        Put(dc, p.rows[i].keyTone, t, RECT{kW - 230, y, kW - 16, y + kRowH}, p.rows[i].key, single | DT_RIGHT);
    }
    const int fy = kMenuTop + 40 + p.nRows * kRowH + 8;
    Put(dc, kToneOff, t, RECT{16, fy, kW - 16, fy + 26}, p.foot1, single | DT_LEFT);
    Put(dc, kToneOff, t, RECT{16, fy + 26, kW - 16, fy + 52}, p.foot2, single | DT_LEFT);
}

static void Render(HWND hwnd, const Pub& p, HDC mem, HFONT& font, wchar_t (&fontName)[64], DWORD* bits) {
    if (!font || wcscmp(fontName, p.font) != 0) {
        if (font) DeleteObject(font);
        font = CreateFontW(-24, 0, 0, 0, FW_BOLD, FALSE, FALSE, FALSE, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                           CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY, VARIABLE_PITCH | FF_DONTCARE, p.font);
        CopyW(fontName, p.font);
    }
    SelectObject(mem, font);
    SetBkMode(mem, TRANSPARENT);
    memset(g_acc, 0, sizeof(g_acc));
    if (p.menu) {  // dark backdrop under the menu (premultiplied black, alpha 160)
        for (int y = kMenuTop - 10; y < kH; y++)
            for (int x = 0; x < kW; x++) g_acc[y * kW + x] = 0xA0000000u;
    }
    for (int t = 0; t < kToneCount; t++) {
        memset(bits, 0, sizeof(g_acc));
        SetTextColor(mem, kToneColor[t]);
        DrawTone(mem, p, t);
        Composite(bits, kToneColor[t]);
    }
    memcpy(bits, g_acc, sizeof(g_acc));
    POINT src = {0, 0};
    SIZE sz = {kW, kH};
    BLENDFUNCTION bf = {AC_SRC_OVER, 0, 255, AC_SRC_ALPHA};
    RECT wr;
    GetWindowRect(hwnd, &wr);
    POINT dst = {wr.left, wr.top};
    HDC screen = GetDC(nullptr);
    UpdateLayeredWindow(hwnd, screen, &dst, &sz, mem, &src, 0, &bf, ULW_ALPHA);
    ReleaseDC(nullptr, screen);
}

// ---- placement -----------------------------------------------------------------------------------
struct FindCtx { HWND self; HWND best; LONG area; };

static BOOL CALLBACK FindGameWindow(HWND h, LPARAM lp) {
    FindCtx* c = reinterpret_cast<FindCtx*>(lp);
    DWORD pid = 0;
    GetWindowThreadProcessId(h, &pid);
    if (pid != GetCurrentProcessId() || h == c->self || !IsWindowVisible(h) || GetWindow(h, GW_OWNER)) return TRUE;
    RECT rc;
    GetClientRect(h, &rc);
    const LONG area = (rc.right - rc.left) * (rc.bottom - rc.top);
    if (area > c->area) { c->area = area; c->best = h; }
    return TRUE;
}

// Top right of the game's client area (or of the screen when the game window is not found).
static void PlaceWindow(HWND hwnd) {
    FindCtx c = {hwnd, nullptr, 0};
    EnumWindows(FindGameWindow, reinterpret_cast<LPARAM>(&c));
    int x = GetSystemMetrics(SM_CXSCREEN) - kW - 12, y = 12;
    if (c.best) {
        RECT rc;
        GetClientRect(c.best, &rc);
        POINT pt = {0, 0};
        ClientToScreen(c.best, &pt);
        x = pt.x + (rc.right - rc.left) - kW - 12;
        y = pt.y + 12;
    }
    SetWindowPos(hwnd, HWND_TOPMOST, x, y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE);
}

static bool GameInFront() {
    DWORD pid = 0;
    GetWindowThreadProcessId(GetForegroundWindow(), &pid);
    return pid == GetCurrentProcessId();
}

// ---- overlay thread ------------------------------------------------------------------------------
static DWORD WINAPI ThreadProc(LPVOID) {
    WNDCLASSEXW wc = {};
    wc.cbSize = sizeof(wc);
    wc.lpfnWndProc = DefWindowProcW;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.lpszClassName = L"ErDebugPanelHud";
    RegisterClassExW(&wc);
    HWND hwnd = CreateWindowExW(WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
                                wc.lpszClassName, L"", WS_POPUP, 0, 0, kW, kH, nullptr, nullptr, wc.hInstance, nullptr);
    if (!hwnd) return 1;
    HDC screen = GetDC(nullptr);
    HDC mem = CreateCompatibleDC(screen);
    BITMAPINFO bmi = {};
    bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    bmi.bmiHeader.biWidth = kW;
    bmi.bmiHeader.biHeight = -kH;  // top-down
    bmi.bmiHeader.biPlanes = 1;
    bmi.bmiHeader.biBitCount = 32;
    bmi.bmiHeader.biCompression = BI_RGB;
    void* raw = nullptr;
    HBITMAP dib = CreateDIBSection(screen, &bmi, DIB_RGB_COLORS, &raw, nullptr, 0);
    ReleaseDC(nullptr, screen);
    if (!dib) return 1;
    SelectObject(mem, dib);
    DWORD* bits = static_cast<DWORD*>(raw);
    HFONT font = nullptr;
    wchar_t fontName[64] = {};
    Pub local = {};
    LONG shown = -1;
    bool visible = false;
    DWORD nextPlace = 0;
    for (;;) {
        MSG msg;
        while (PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        const DWORD now = GetTickCount();
        if (static_cast<int>(now - nextPlace) >= 0) {
            nextPlace = now + 250;
            PlaceWindow(hwnd);
        }
        const LONG gen = g_gen;
        if (gen != shown) {
            shown = gen;
            EnterCriticalSection(&g_cs);
            local = g_shared;
            LeaveCriticalSection(&g_cs);
            Render(hwnd, local, mem, font, fontName, bits);
        }
        const bool want = local.enabled && (local.nLines > 0 || local.menu) && GameInFront();
        if (want != visible) {
            ShowWindow(hwnd, want ? SW_SHOWNOACTIVATE : SW_HIDE);
            visible = want;
        }
        Sleep(30);
    }
}

// ---- game thread: called once per panel tick ----------------------------------------------------------
// Fills in the flash lines (expired ones are dropped) and publishes the picture when it changed.
static void Submit(Pub& p) {
    if (!g_started) {
        g_started = true;
        InitializeCriticalSection(&g_cs);
        CreateThread(nullptr, 0, ThreadProc, nullptr, 0, nullptr);
    }
    const DWORD now = GetTickCount();
    for (int i = 0; i < g_flashN;) {
        if (static_cast<int>(g_flashUntil[i] - now) <= 0) {
            for (int j = i + 1; j < g_flashN; j++) {
                g_flash[j - 1] = g_flash[j];
                g_flashUntil[j - 1] = g_flashUntil[j];
            }
            g_flashN--;
        } else {
            i++;
        }
    }
    p.nLines = g_flashN;
    for (int i = 0; i < g_flashN; i++) p.lines[i] = g_flash[i];
    if (g_lastValid && memcmp(&p, &g_last, sizeof(Pub)) == 0) return;
    g_last = p;
    g_lastValid = true;
    EnterCriticalSection(&g_cs);
    g_shared = p;
    LeaveCriticalSection(&g_cs);
    InterlockedIncrement(&g_gen);
}

}  // namespace dbghud
