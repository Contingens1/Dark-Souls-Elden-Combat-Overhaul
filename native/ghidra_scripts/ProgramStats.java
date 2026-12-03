// Statystyki programu: bloki pamieci, liczba funkcji, instrukcji, danych, ciagow. Argument: <plik_wyjsciowy>
// @category ER_Engine
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.MemoryBlock;
import java.io.PrintWriter;

public class ProgramStats extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        try (PrintWriter w = new PrintWriter(args[0], "UTF-8")) {
            w.println("program: " + currentProgram.getName() + " base " + currentProgram.getImageBase());
            for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
                w.println("blok " + b.getName() + " " + b.getStart() + " rozmiar " + b.getSize()
                    + (b.isExecute() ? " X" : "") + (b.isInitialized() ? "" : " (niezainicjowany)"));
            }
            int funcs = 0, thunks = 0;
            for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
                funcs++;
                if (f.isThunk()) thunks++;
            }
            int ins = 0;
            for (Instruction i : currentProgram.getListing().getInstructions(true)) ins++;
            int defStr = 0;
            for (Data d : currentProgram.getListing().getDefinedData(true)) {
                if (d.hasStringValue()) defStr++;
            }
            w.println("funkcje " + funcs + " (thunki " + thunks + ")");
            w.println("instrukcje " + ins);
            w.println("zdefiniowane ciagi " + defStr);
            w.println("symbole " + currentProgram.getSymbolTable().getNumSymbols());
        }
        println("done");
    }
}
