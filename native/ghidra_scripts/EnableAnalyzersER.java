// Pre-script drugiego przebiegu analizy exe ER: wlacza analizatory wylaczone przez LightAnalysisER.
// Argument: A (potrzebne w drugiej kolejnosci: RTTI, nazwy klas, switche) albo B (reszta: ciezkie).
// Opcje programu zostaja zapisane w projekcie, wiec nastepny przebieg dziedziczy ustawienia.
// @category ER_Engine
import ghidra.app.script.GhidraScript;

public class EnableAnalyzersER extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        String pass = args.length > 0 ? args[0].toUpperCase() : "A";
        String[] on;
        if (pass.equals("A")) {
            on = new String[] {
                "Windows x86 PE RTTI Analyzer",   // nazwy klas i tablice wirtualne z RTTI
                "Demangler Microsoft",            // czytelne nazwy symboli
                "Decompiler Switch Analysis",     // tablice skokow w dispatcherach
            };
        } else if (pass.equals("B")) {
            on = new String[] {
                "Non-Returning Functions - Discovered", // poprawia przeplyw (kod po noreturn)
                "Data Reference",
                "Create Address Tables",                // wczesniej wywalal pamiec: najciezszy
                "Stack",
                "Call Convention ID",
                "Decompiler Parameter ID",              // sygnatury w dekompilacie: wiele godzin
            };
        } else {
            printerr("Nieznany przebieg: " + pass + " (A albo B)");
            return;
        }
        for (String name : on) {
            try {
                setAnalysisOption(currentProgram, name, "true");
                println("wlaczono: " + name);
            } catch (Exception e) {
                println("pomijam (brak takiej opcji): " + name);
            }
        }
    }
}
