// Lists instructions with an indirect CALL (CALL reg / CALL [mem]) in an address range, with the containing function.
// Used to find the loop that replays a command buffer of stored function pointers.
// Arguments: <output_file> <start_hex> <end_hex>
// @category ER_Engine
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import java.io.PrintWriter;

public class ListIndirectCalls extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        Address s = toAddr(Long.parseUnsignedLong(args[1], 16));
        Address e = toAddr(Long.parseUnsignedLong(args[2], 16));
        try (PrintWriter w = new PrintWriter(args[0], "UTF-8")) {
            InstructionIterator it = currentProgram.getListing().getInstructions(s, true);
            while (it.hasNext()) {
                Instruction ins = it.next();
                if (ins.getAddress().compareTo(e) > 0) break;
                if (!ins.getMnemonicString().equals("CALL")) continue;
                String t = ins.toString();
                if (t.contains("0x14") && !t.contains("[")) continue;  // direct call
                Function f = getFunctionContaining(ins.getAddress());
                w.println(ins.getAddress() + "\t" + t + "\t" + (f == null ? "-" : f.getName()));
            }
        }
        println("ListIndirectCalls done");
    }
}
