// Borderless window instead of exclusive fullscreen, for builds with the debug panel (included from er_engine.cpp).
// Why: the panel's text is a window over the game (debug_hud.h). With the game in exclusive fullscreen that window is
// open, but the screen shows only the game, so the panel looks dead although its keys work (measured 2026-12-28:
// SHQueryUserNotificationState = QUNS_RUNNING_D3D_FULL_SCREEN, overlay visible=1, menu not in the picture).
// How: the swap chain is created windowed, a request for fullscreen is answered with S_OK and not passed on, the game
// is told that it is in fullscreen (it compares and would go back to a framed window), and its window loses the frame
// and covers the monitor. The game's own setting (DarkSouls.ini WindowMode) is not touched.
// er_panel.ini [Panel] Borderless=0 = the game decides as usual; read once at start.
#pragma once
#include <dxgi.h>

namespace winmode {

using CreateFactoryFn = HRESULT(WINAPI*)(REFIID, void**);
using CreateSwapChainFn = HRESULT(STDMETHODCALLTYPE*)(IDXGIFactory*, IUnknown*, DXGI_SWAP_CHAIN_DESC*, IDXGISwapChain**);
using GetFullscreenFn = HRESULT(STDMETHODCALLTYPE*)(IDXGISwapChain*, BOOL*, IDXGIOutput**);
using SetFullscreenFn = HRESULT(STDMETHODCALLTYPE*)(IDXGISwapChain*, BOOL, IDXGIOutput*);
static CreateSwapChainFn g_origCreate = nullptr;
static SetFullscreenFn g_origSetFull = nullptr;
static GetFullscreenFn g_origGetFull = nullptr;
static HWND g_wnd = nullptr;                // the window of the game's swap chain
static volatile LONG g_wantFull = 0;        // the game asked for fullscreen: keep its window borderless
static volatile LONG g_watching = 0;

constexpr int kVtCreateSwapChain = 10;      // IDXGIFactory::CreateSwapChain
constexpr int kVtSetFullscreen = 10;        // IDXGISwapChain::SetFullscreenState
constexpr int kVtGetFullscreen = 11;        // IDXGISwapChain::GetFullscreenState
constexpr LONG_PTR kFrame = WS_CAPTION | WS_THICKFRAME | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX;

// Own thread: changing the window's style from the game's render thread could wait for the window's thread.
// Looks twice a second, because the game may resize or restyle the window again (ResizeTarget, display settings).
static DWORD WINAPI WatchThread(LPVOID) {
    for (int fixes = 0;; Sleep(500)) {
        HWND w = g_wnd;
        if (!g_wantFull || !w || !IsWindow(w) || !IsWindowVisible(w) || IsIconic(w)) continue;
        MONITORINFO mi = {sizeof(mi)};
        if (!GetMonitorInfoW(MonitorFromWindow(w, MONITOR_DEFAULTTOPRIMARY), &mi)) continue;
        RECT rc = {};
        GetWindowRect(w, &rc);
        const LONG_PTR style = GetWindowLongPtrW(w, GWL_STYLE);
        const bool topmost = (GetWindowLongPtrW(w, GWL_EXSTYLE) & WS_EX_TOPMOST) != 0;
        if (!(style & kFrame) && !topmost && EqualRect(&rc, &mi.rcMonitor)) continue;
        SetWindowLongPtrW(w, GWL_STYLE, style & ~kFrame);
        SetWindowPos(w, HWND_NOTOPMOST, mi.rcMonitor.left, mi.rcMonitor.top, mi.rcMonitor.right - mi.rcMonitor.left,
                     mi.rcMonitor.bottom - mi.rcMonitor.top, SWP_FRAMECHANGED | SWP_NOACTIVATE | SWP_NOOWNERZORDER);
        if (++fixes <= 5)
            Log("window: borderless %ldx%ld (was %ld,%ld-%ld,%ld style %08llX topmost %d)", mi.rcMonitor.right - mi.rcMonitor.left,
                mi.rcMonitor.bottom - mi.rcMonitor.top, rc.left, rc.top, rc.right, rc.bottom,
                static_cast<unsigned long long>(style), topmost ? 1 : 0);
    }
}

static void Want(bool full) {
    InterlockedExchange(&g_wantFull, full ? 1 : 0);
    if (full && !InterlockedExchange(&g_watching, 1))
        if (HANDLE t = CreateThread(nullptr, 0, WatchThread, nullptr, 0, nullptr)) CloseHandle(t);
}

static HRESULT STDMETHODCALLTYPE SetFullscreenDetour(IDXGISwapChain* sc, BOOL full, IDXGIOutput* out) {
    static volatile LONG logged = 0;
    if (InterlockedIncrement(&logged) <= 5) Log("window: the game sets fullscreen %d%s", full, full ? " - kept borderless" : "");
    Want(full != FALSE);
    return full ? S_OK : g_origSetFull(sc, full, out);
}

static HRESULT STDMETHODCALLTYPE GetFullscreenDetour(IDXGISwapChain* sc, BOOL* full, IDXGIOutput** out) {
    const HRESULT hr = g_origGetFull(sc, full, out);
    if (FAILED(hr) || !g_wantFull) return hr;
    if (full) *full = TRUE;
    if (out && !*out) sc->GetContainingOutput(out);
    return hr;
}

static bool Hook(void* target, void* detour, void** orig, const char* name) {
    MH_STATUS st = MH_CreateHook(target, detour, orig);
    if (st == MH_OK) st = MH_EnableHook(target);
    Log("window: %s hook: %s", name, MH_StatusToString(st));
    return st == MH_OK;
}

static HRESULT STDMETHODCALLTYPE CreateSwapChainDetour(IDXGIFactory* f, IUnknown* dev, DXGI_SWAP_CHAIN_DESC* desc, IDXGISwapChain** out) {
    if (!desc || !out) return g_origCreate(f, dev, desc, out);
    DXGI_SWAP_CHAIN_DESC d = *desc;
    const bool full = !d.Windowed;
    d.Windowed = TRUE;
    const HRESULT hr = g_origCreate(f, dev, &d, out);
    Log("window: swap chain %ux%u windowed=%d -> 1, hr %08lX", d.BufferDesc.Width, d.BufferDesc.Height, full ? 0 : 1, hr);
    if (FAILED(hr) || !*out) return hr;
    g_wnd = d.OutputWindow;
    if (!g_origSetFull) {
        void** vt = *reinterpret_cast<void***>(*out);
        Hook(vt[kVtGetFullscreen], reinterpret_cast<void*>(&GetFullscreenDetour), reinterpret_cast<void**>(&g_origGetFull), "GetFullscreenState");
        Hook(vt[kVtSetFullscreen], reinterpret_cast<void*>(&SetFullscreenDetour), reinterpret_cast<void**>(&g_origSetFull), "SetFullscreenState");
    }
    Want(full);
    return hr;
}

// Right at the start, before the game makes its swap chain (it needs no game code, so it does not wait for the decryption).
static void Install() {
    char path[MAX_PATH];
    sprintf_s(path, "%ser_panel.ini", g_dir);
    if (!GetPrivateProfileIntA("Panel", "Borderless", 1, path)) { Log("window: borderless off (er_panel.ini)"); return; }
    HMODULE dxgi = LoadLibraryW(L"dxgi.dll");
    auto create = dxgi ? reinterpret_cast<CreateFactoryFn>(GetProcAddress(dxgi, "CreateDXGIFactory")) : nullptr;
    IDXGIFactory* f = nullptr;
    static const GUID kIidFactory = {0x7b7166ec, 0x21c7, 0x44ae, {0xb2, 0x1a, 0xc9, 0xae, 0x32, 0x1a, 0xe3, 0x69}};
    if (!create || FAILED(create(kIidFactory, reinterpret_cast<void**>(&f))) || !f) { Log("window: no DXGI factory"); return; }
    void* target = (*reinterpret_cast<void***>(f))[kVtCreateSwapChain];
    f->Release();
    Hook(target, reinterpret_cast<void*>(&CreateSwapChainDetour), reinterpret_cast<void**>(&g_origCreate), "CreateSwapChain");
}

}  // namespace winmode
