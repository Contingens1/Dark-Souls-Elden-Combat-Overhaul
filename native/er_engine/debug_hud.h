// On-screen part of the debug panel (ER_DIAG builds only, included from debug_panel.h).
// A transparent, click-through window over the top right corner of the game window. It shows panel changes as
// "name  ON / OFF" badges for a few seconds, and the key menu (HOME) while it is open. Text is drawn with GDI into a
// per-pixel alpha bitmap: no DirectX hook and no third-party library. Exclusive fullscreen would cover it,
// so window_mode.h keeps the game in a borderless window.
// Sizes are written for a 1080 px high game window and scaled to the real height.
// The Polish text needs the /utf-8 compiler switch (build.bat and build_release.ps1 pass it).
#pragma once
#include <cmath>
#include <cstring>
#include <cwchar>
#include <initializer_list>

static_assert(L"ł"[0] == 0x142, "compile with /utf-8, otherwise the Polish text breaks");

namespace dbghud {

constexpr int kW = 560;           // canvas size at scale 1
constexpr int kH = 960;
constexpr int kMargin = 20;       // distance from the game window's edges
constexpr int kMaxLines = 6;      // badges shown at once
constexpr int kMaxRows = 25;      // menu rows
constexpr int kBadgeH = 38;
constexpr int kBadgeGap = 6;
constexpr int kRowH = 29;
constexpr DWORD kFlashMs = 3000;  // how long a badge stays
constexpr DWORD kFadeMs = 300;    // the last part of that time, fading out

enum Tone { kToneNeutral = 0, kToneOn, kToneOff, kToneBad, kToneCount };

struct Line { wchar_t label[64]; wchar_t value[24]; int tone; DWORD until; };
struct Row { wchar_t label[64]; wchar_t key[40]; int keyTone; };
struct Pub {
    bool enabled;
    wchar_t font[64];
    int nLines;
    Line lines[kMaxLines];
    bool menu;
    wchar_t header[64];
    int nRows;
    int sel;
    Row rows[kMaxRows];
    wchar_t foot1[96];
    wchar_t foot2[96];
};

constexpr COLORREF kColText = RGB(0xEC, 0xE4, 0xD2);   // parchment
constexpr COLORREF kColGold = RGB(0xE6, 0xB4, 0x50);
constexpr COLORREF kColMuted = RGB(0xA0, 0x9A, 0x8C);
constexpr COLORREF kColBack = RGB(0x12, 0x10, 0x0E);   // warm near-black
static const COLORREF kToneColor[kToneCount] = {kColText, kColGold, kColMuted, RGB(0xF0, 0x68, 0x55)};

template <size_t N> static void CopyW(wchar_t (&dst)[N], const wchar_t* src) {
    wcsncpy_s(dst, N, src ? src : L"", _TRUNCATE);
}

// ---- badges (game thread) ------------------------------------------------------------------------
static Line g_flash[kMaxLines];
static int g_flashN = 0;

static void FlashRemove(int i) {
    for (int j = i + 1; j < g_flashN; j++) g_flash[j - 1] = g_flash[j];
    g_flashN--;
}

// A badge with the same label replaces the old one, so a key pressed several times does not fill the screen.
static void Flash(const wchar_t* label, const wchar_t* value, int tone) {
    for (int i = 0; i < g_flashN; i++)
        if (!wcscmp(g_flash[i].label, label)) { FlashRemove(i); break; }
    if (g_flashN == kMaxLines) FlashRemove(0);  // full: the oldest goes
    Line& l = g_flash[g_flashN++];
    l = {};
    CopyW(l.label, label);
    CopyW(l.value, value);
    l.tone = tone;
    l.until = GetTickCount() + kFlashMs;
}

// ---- canvas --------------------------------------------------------------------------------------
struct Canvas {
    int w = 0, h = 0;
    float s = 1.f;            // scale: 1 = game window 1080 px high
    HDC dc = nullptr;
    HBITMAP dib = nullptr;
    HGDIOBJ oldBmp = nullptr;
    DWORD* bits = nullptr;    // GDI draws text here (white on black = coverage); also the bitmap handed to Windows
    DWORD* px = nullptr;      // the picture, premultiplied BGRA
    HFONT body = nullptr, title = nullptr, small_ = nullptr;
    wchar_t fontName[64] = {};

    int S(int v) const { return static_cast<int>(v * s + 0.5f); }

    void FreeFonts() {
        if (dc) SelectObject(dc, GetStockObject(SYSTEM_FONT));
        for (HFONT* f : {&body, &title, &small_}) {
            if (*f) DeleteObject(*f);
            *f = nullptr;
        }
        fontName[0] = 0;
    }

    void Free() {
        FreeFonts();
        if (dc) {
            SelectObject(dc, oldBmp);
            DeleteDC(dc);
        }
        if (dib) DeleteObject(dib);
        delete[] px;
        dc = nullptr; dib = nullptr; bits = nullptr; px = nullptr; w = h = 0;
    }

    bool Resize(float scale) {
        if (dc && scale == s) return true;
        Free();
        s = scale;
        w = S(kW);
        h = S(kH);
        BITMAPINFO bmi = {};
        bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
        bmi.bmiHeader.biWidth = w;
        bmi.bmiHeader.biHeight = -h;  // top-down
        bmi.bmiHeader.biPlanes = 1;
        bmi.bmiHeader.biBitCount = 32;
        bmi.bmiHeader.biCompression = BI_RGB;
        dc = CreateCompatibleDC(nullptr);
        void* raw = nullptr;
        dib = dc ? CreateDIBSection(dc, &bmi, DIB_RGB_COLORS, &raw, nullptr, 0) : nullptr;
        if (!dib) {
            if (dc) DeleteDC(dc);
            dc = nullptr;
            return false;
        }
        oldBmp = SelectObject(dc, dib);
        bits = static_cast<DWORD*>(raw);
        px = new DWORD[static_cast<size_t>(w) * h];
        SetBkMode(dc, TRANSPARENT);
        SetTextColor(dc, RGB(255, 255, 255));
        return true;
    }

    HFONT MakeFont(int size, int weight, const wchar_t* name) const {
        return CreateFontW(-S(size), 0, 0, 0, weight, FALSE, FALSE, FALSE, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                           CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY, VARIABLE_PITCH | FF_DONTCARE, name);
    }

    void SetFont(const wchar_t* name) {
        if (body && !wcscmp(fontName, name)) return;
        FreeFonts();
        body = MakeFont(19, FW_SEMIBOLD, name);
        title = MakeFont(24, FW_BOLD, name);
        small_ = MakeFont(16, FW_NORMAL, name);
        CopyW(fontName, name);
    }

    // col with alpha a (0-255) over one pixel
    void Blend(DWORD& d, COLORREF col, int a) const {
        if (a <= 0) return;
        const int ia = 255 - a;
        const int oa = a + static_cast<int>(d >> 24) * ia / 255;
        const int r = (GetRValue(col) * a + static_cast<int>((d >> 16) & 0xFF) * ia) / 255;
        const int g = (GetGValue(col) * a + static_cast<int>((d >> 8) & 0xFF) * ia) / 255;
        const int b = (GetBValue(col) * a + static_cast<int>(d & 0xFF) * ia) / 255;
        d = (static_cast<DWORD>(oa) << 24) | (static_cast<DWORD>(r) << 16) | (static_cast<DWORD>(g) << 8) | static_cast<DWORD>(b);
    }

    // Filled rectangle with rounded, smoothed corners (pixels, already scaled).
    void Fill(RECT rc, int radius, COLORREF col, int alpha) {
        for (int y = rc.top < 0 ? 0 : rc.top; y < rc.bottom && y < h; y++) {
            for (int x = rc.left < 0 ? 0 : rc.left; x < rc.right && x < w; x++) {
                int a = alpha;
                if (radius > 0) {
                    const float cx = x + 0.5f, cy = y + 0.5f, r = static_cast<float>(radius);
                    const float dx = cx < rc.left + r ? rc.left + r - cx : (cx > rc.right - r ? cx - (rc.right - r) : 0.f);
                    const float dy = cy < rc.top + r ? rc.top + r - cy : (cy > rc.bottom - r ? cy - (rc.bottom - r) : 0.f);
                    if (dx > 0.f && dy > 0.f) {
                        const float cover = r + 0.5f - sqrtf(dx * dx + dy * dy);
                        if (cover <= 0.f) continue;
                        if (cover < 1.f) a = static_cast<int>(a * cover);
                    }
                }
                Blend(px[static_cast<size_t>(y) * w + x], col, a);
            }
        }
    }

    int TextWidth(HFONT f, const wchar_t* t) const {
        SelectObject(dc, f);
        SIZE sz = {};
        GetTextExtentPoint32W(dc, t, static_cast<int>(wcslen(t)), &sz);
        return sz.cx;
    }

    // One line of text, vertically centred in rc.
    void Text(HFONT f, RECT rc, const wchar_t* t, COLORREF col, int alpha, UINT align) {
        if (!t[0]) return;
        if (rc.left < 0) rc.left = 0;
        if (rc.top < 0) rc.top = 0;
        if (rc.right > w) rc.right = w;
        if (rc.bottom > h) rc.bottom = h;
        if (rc.left >= rc.right || rc.top >= rc.bottom) return;
        GdiFlush();
        for (int y = rc.top; y < rc.bottom; y++) memset(bits + static_cast<size_t>(y) * w + rc.left, 0, (rc.right - rc.left) * sizeof(DWORD));
        SelectObject(dc, f);
        RECT r = rc;
        DrawTextW(dc, t, -1, &r, DT_SINGLELINE | DT_VCENTER | DT_NOPREFIX | DT_END_ELLIPSIS | align);
        GdiFlush();
        for (int y = rc.top; y < rc.bottom; y++)
            for (int x = rc.left; x < rc.right; x++) {
                const size_t i = static_cast<size_t>(y) * w + x;
                const int cover = static_cast<int>((bits[i] >> 8) & 0xFF);
                if (cover) Blend(px[i], col, cover * alpha / 255);
            }
    }
};

// ---- drawing -------------------------------------------------------------------------------------
// 0-255, 0 = expired. The overlay thread works it out, so a badge also goes away during a loading screen, when the
// game thread does not call Submit.
static int LineAlpha(const Line& l, DWORD now) {
    const int left = static_cast<int>(l.until - now);
    if (left <= 0) return 0;
    return left >= static_cast<int>(kFadeMs) ? 255 : left * 255 / static_cast<int>(kFadeMs);
}

static int DrawMenu(Canvas& c, const Pub& p) {
    const int rowsTop = 62, rowsH = p.nRows * kRowH, footTop = rowsTop + rowsH + 10, height = footTop + 60;
    const RECT box = {0, 0, c.w, c.S(height)};
    c.Fill(box, c.S(10), kColBack, 225);
    c.Text(c.title, RECT{c.S(22), c.S(10), c.w - c.S(22), c.S(50)}, p.header, kColGold, 255, DT_LEFT);
    c.Fill(RECT{c.S(22), c.S(54), c.w - c.S(22), c.S(54) + c.S(1)}, 0, kColGold, 130);
    for (int i = 0; i < p.nRows; i++) {
        const int y0 = c.S(rowsTop + i * kRowH), y1 = c.S(rowsTop + (i + 1) * kRowH);
        const bool sel = i == p.sel;
        if (sel) {
            c.Fill(RECT{c.S(10), y0, c.w - c.S(10), y1}, c.S(5), kColGold, 48);
            c.Fill(RECT{c.S(10), y0 + c.S(5), c.S(13), y1 - c.S(5)}, 0, kColGold, 255);
        }
        const int labelRight = p.rows[i].key[0] ? c.S(330) : c.w - c.S(22);  // no key column: the label takes the row
        c.Text(c.body, RECT{c.S(22), y0, labelRight, y1}, p.rows[i].label, sel ? RGB(255, 255, 255) : kColText, 255, DT_LEFT);
        c.Text(c.body, RECT{c.S(330), y0, c.w - c.S(22), y1}, p.rows[i].key, kToneColor[p.rows[i].keyTone], 255, DT_RIGHT);
    }
    c.Fill(RECT{c.S(22), c.S(footTop), c.w - c.S(22), c.S(footTop) + c.S(1)}, 0, kColGold, 70);
    c.Text(c.small_, RECT{c.S(22), c.S(footTop + 6), c.w - c.S(22), c.S(footTop + 29)}, p.foot1, kColMuted, 255, DT_LEFT);
    c.Text(c.small_, RECT{c.S(22), c.S(footTop + 29), c.w - c.S(22), c.S(footTop + 52)}, p.foot2, kColMuted, 255, DT_LEFT);
    return height + 10;
}

static void DrawBadge(Canvas& c, const Line& l, int top, int alpha) {
    const int pad = c.S(16), gap = l.value[0] ? c.S(22) : 0;
    const int valueW = l.value[0] ? c.TextWidth(c.body, l.value) : 0;
    int left = c.w - (pad * 2 + c.TextWidth(c.body, l.label) + gap + valueW + c.S(6));
    if (left < 0) left = 0;
    const int y0 = c.S(top), y1 = c.S(top + kBadgeH);
    const COLORREF col = kToneColor[l.tone];
    c.Fill(RECT{left, y0, c.w, y1}, c.S(7), kColBack, 215 * alpha / 255);
    c.Fill(RECT{left + c.S(6), y0 + c.S(9), left + c.S(9), y1 - c.S(9)}, 0, col, alpha);
    c.Text(c.body, RECT{left + pad + c.S(2), y0, c.w - pad - valueW - gap, y1}, l.label, l.tone == kToneBad ? col : kColText, alpha, DT_LEFT);
    c.Text(c.body, RECT{c.w - pad - valueW - c.S(2), y0, c.w - pad + c.S(2), y1}, l.value, col, alpha, DT_RIGHT);
}

// Draws the whole picture and leaves it in c.bits.
static void Paint(Canvas& c, const Pub& p, DWORD now) {
    c.SetFont(p.font);
    const size_t bytes = static_cast<size_t>(c.w) * c.h * sizeof(DWORD);
    memset(c.px, 0, bytes);
    int top = p.menu ? DrawMenu(c, p) : 0;
    for (int i = 0; i < p.nLines; i++) {
        const int a = LineAlpha(p.lines[i], now);
        if (!a) continue;
        DrawBadge(c, p.lines[i], top, a);
        top += kBadgeH + kBadgeGap;
    }
    GdiFlush();
    memcpy(c.bits, c.px, bytes);
}

// ---- shared state (game thread writes, overlay thread reads) --------------------------------------
static CRITICAL_SECTION g_cs;
static bool g_started = false;
static Pub g_shared;
static Pub g_last;
static bool g_lastValid = false;
static volatile LONG g_gen = 0;  // +1 every time g_shared changes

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

// Top right corner and height of the game's client area (of the main screen when the game window is not found).
static void GameCorner(HWND self, POINT& corner, int& height) {
    FindCtx c = {self, nullptr, 0};
    EnumWindows(FindGameWindow, reinterpret_cast<LPARAM>(&c));
    corner = {GetSystemMetrics(SM_CXSCREEN), 0};
    height = GetSystemMetrics(SM_CYSCREEN);
    if (!c.best) return;
    RECT rc;
    GetClientRect(c.best, &rc);
    corner = {rc.right, 0};
    ClientToScreen(c.best, &corner);
    height = rc.bottom;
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
    Canvas c;
    Pub local = {};
    LONG shown = -1;
    bool visible = false, wasLive = false;
    POINT corner = {}, placed = {-1, -1};
    int height = 1080;
    DWORD nextPlace = GetTickCount();
    for (;;) {
        MSG msg;
        while (PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        const DWORD now = GetTickCount();
        const LONG gen = g_gen;
        bool dirty = gen != shown;
        if (dirty) {
            shown = gen;
            EnterCriticalSection(&g_cs);
            local = g_shared;
            LeaveCriticalSection(&g_cs);
        }
        bool live = local.menu;
        for (int i = 0; i < local.nLines; i++) {
            const int a = LineAlpha(local.lines[i], now);
            if (a) live = true;
            if (a < 255 && static_cast<int>(now - local.lines[i].until) < 200) dirty = true;  // fading or just gone
        }
        const bool want = local.enabled && live && GameInFront();
        if (want) {
            if (!visible || static_cast<int>(now - nextPlace) >= 0) {
                nextPlace = now + 250;
                GameCorner(hwnd, corner, height);
            }
            float scale = height / 1080.f;
            scale = scale < 0.6f ? 0.6f : (scale > 3.f ? 3.f : scale);
            if (!c.dc || scale != c.s) {
                if (!c.Resize(scale)) return 1;
                dirty = true;
            }
            POINT dst = {corner.x - c.w - c.S(kMargin), corner.y + c.S(kMargin)};
            if (dirty || !wasLive || dst.x != placed.x || dst.y != placed.y) {
                Paint(c, local, now);
                POINT src = {0, 0};
                SIZE sz = {c.w, c.h};
                BLENDFUNCTION bf = {AC_SRC_OVER, 0, 255, AC_SRC_ALPHA};
                UpdateLayeredWindow(hwnd, nullptr, &dst, &sz, c.dc, &src, 0, &bf, ULW_ALPHA);
                placed = dst;
            }
        }
        wasLive = want;
        if (want != visible) {
            if (want) SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW);
            else ShowWindow(hwnd, SW_HIDE);
            visible = want;
        }
        Sleep(30);
    }
}

// ---- game thread: called once per panel tick ----------------------------------------------------------
// Fills in the badges (expired ones are dropped) and publishes the picture when it changed.
static void Submit(Pub& p) {
    if (!g_started) {
        g_started = true;
        InitializeCriticalSection(&g_cs);
        if (HANDLE t = CreateThread(nullptr, 0, ThreadProc, nullptr, 0, nullptr)) CloseHandle(t);
    }
    const DWORD now = GetTickCount();
    for (int i = 0; i < g_flashN;) {
        if (LineAlpha(g_flash[i], now) == 0) FlashRemove(i);
        else i++;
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
