// ansi_path.h - paths for the ...A functions of Windows and the C runtime.
// A folder name with letters outside the Windows code page (e.g. C:\Users\<name with a Polish letter> on an English Windows,
// code page 1252) comes out of GetModuleFileNameA with other letters. er_engine.ini was then not found and every setting
// went back to its default without a word; the log had no file. The 8.3 name of the same path is plain ASCII, so it is used
// when the conversion would lose a letter. A drive without 8.3 names keeps the old behaviour (Setup.bat warns about it).
#pragma once
#include <windows.h>

static bool AnsiPath(const wchar_t* w, char* out, int n) {
    BOOL lost = FALSE;
    if (WideCharToMultiByte(CP_ACP, WC_NO_BEST_FIT_CHARS, w, -1, out, n, nullptr, &lost) && !lost) return true;
    wchar_t s[MAX_PATH];
    const DWORD len = GetShortPathNameW(w, s, MAX_PATH);
    lost = FALSE;
    if (len && len < MAX_PATH && WideCharToMultiByte(CP_ACP, WC_NO_BEST_FIT_CHARS, s, -1, out, n, nullptr, &lost) && !lost) return true;
    if (!WideCharToMultiByte(CP_ACP, 0, w, -1, out, n, nullptr, nullptr) && n) out[0] = 0;
    return false;
}

// Path of a loaded DLL. Only its folder is reliable: the file name may be the 8.3 one.
static bool ModulePathA(HMODULE m, char* out, int n) {
    wchar_t w[MAX_PATH];
    const DWORD len = GetModuleFileNameW(m, w, MAX_PATH);
    if (!len || len >= MAX_PATH) { if (n) out[0] = 0; return false; }
    AnsiPath(w, out, n);
    return out[0] != 0;
}
