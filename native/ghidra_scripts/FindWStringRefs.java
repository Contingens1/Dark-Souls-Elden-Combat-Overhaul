// Finds UTF-16LE strings (substring match, so "Draw Hit" matches "Draw Hit: %d") and lists every reference
// to the string start: function, instruction context (code) or neighbouring qwords (data).
// Arguments: <output_file> <string> [string ...]
// @category ER_Engine
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.symbol.Reference;
import java.io.PrintWriter;

public class FindWStringRefs extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        Memory mem = currentProgram.getMemory();
        Listing listing = currentProgram.getListing();
        try (PrintWriter w = new PrintWriter(args[0], "UTF-8")) {
            for (int i = 1; i < args.length; i++) {
                byte[] pat = args[i].getBytes("UTF-16LE");
                Address start = mem.getMinAddress();
                int found = 0;
                while (start != null && found < 12) {
                    Address a = mem.findBytes(start, pat, null, true, monitor);
                    if (a == null) break;
                    found++;
                    boolean exact = true;
                    try { exact = mem.getShort(a.subtract(2)) == 0; } catch (Exception e) { }
                    w.println("== \"" + args[i] + "\" @ " + a + " (rva 0x" + Long.toHexString(a.getOffset() - currentProgram.getImageBase().getOffset()) + ")" + (exact ? "" : " (inside longer string)"));
                    for (Reference r : getReferencesTo(a)) {
                        Address from = r.getFromAddress();
                        Function f = getFunctionContaining(from);
                        w.println("  ref from " + from + " in " + (f == null ? "?" : f.getEntryPoint() + " " + f.getName()) + " type " + r.getReferenceType());
                        Instruction ins = listing.getInstructionAt(from);
                        if (ins != null) {
                            Instruction p = ins;
                            for (int k = 0; k < 4 && p.getPrevious() != null; k++) p = p.getPrevious();
                            for (int k = 0; k < 10 && p != null; k++, p = p.getNext())
                                w.println("     " + p.getAddress() + (p.getAddress().equals(from) ? " > " : "   ") + p);
                        } else {
                            for (int k = -2; k <= 3; k++) {
                                Address q = from.add(k * 8L);
                                try { w.println(String.format("     %s %s %016x", q, k == 0 ? ">" : " ", mem.getLong(q))); } catch (Exception e) { }
                            }
                        }
                    }
                    start = a.add(1);
                }
                if (found == 0) w.println("== \"" + args[i] + "\" not found");
            }
        }
        println("FindWStringRefs done: " + args[0]);
    }
}
