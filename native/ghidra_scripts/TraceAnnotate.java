// Prints the instruction at every RVA of a recorded execution trace (hitbox_trace.txt from the debug panel), in execution order.
// Disassembles in memory where Ghidra has no instruction (obfuscated code); nothing is saved.
// Arguments: <output_file> <trace_file> [image_base_hex, default 140000000]
// @category ER_Engine
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.Instruction;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.List;

public class TraceAnnotate extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        long base = args.length > 2 ? Long.parseUnsignedLong(args[2], 16) : 0x140000000L;
        List<String> lines = Files.readAllLines(Paths.get(args[1]));
        try (PrintWriter w = new PrintWriter(args[0], "UTF-8")) {
            int i = 0;
            for (String ln : lines) {
                ln = ln.trim();
                if (ln.isEmpty()) continue;
                long rva = Long.parseUnsignedLong(ln, 16);
                Address a = toAddr(base + rva);
                Instruction ins = getInstructionAt(a);
                if (ins == null) {
                    clearListing(a, a);
                    new DisassembleCommand(new AddressSet(a, a), null, false).applyTo(currentProgram, monitor);
                    ins = getInstructionAt(a);
                }
                w.println(i++ + "\t" + Long.toHexString(rva) + "\t" + (ins == null ? "??" : ins.toString()));
            }
        }
        println("TraceAnnotate done");
    }
}
