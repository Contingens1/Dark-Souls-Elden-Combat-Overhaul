// Follows control flow through "spliced" code (blocks chained by JMP, typical of this exe): from each start address
// it disassembles until an unconditional JMP/RET, follows direct jump targets and both sides of conditional jumps
// (CALL targets are listed, not followed). Prints instructions in visit order with block headers.
// Arguments: <output_file> <max_instructions> <start> [<start> ...]   (hex)
// @category ER_Engine
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.FlowType;
import java.io.PrintWriter;
import java.util.*;

public class TraceFlow extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        int max = Integer.parseInt(args[1]);
        int count = 0;
        Set<Address> seen = new HashSet<>();
        ArrayDeque<Address> q = new ArrayDeque<>();
        for (int i = 2; i < args.length; i++) q.add(toAddr(Long.parseUnsignedLong(args[i], 16)));
        try (PrintWriter w = new PrintWriter(args[0], "UTF-8")) {
            while (!q.isEmpty() && count < max) {
                Address a = q.poll();
                if (seen.contains(a)) continue;
                w.println("-- block " + a);
                while (count < max) {
                    if (!seen.add(a)) { w.println("   (already visited " + a + ")"); break; }
                    Instruction ins = getInstructionAt(a);
                    if (ins == null) {
                        clearListing(a, a);
                        new DisassembleCommand(new AddressSet(a, a), null, false).applyTo(currentProgram, monitor);
                        ins = getInstructionAt(a);
                    }
                    if (ins == null) { w.println(a + "\t??"); break; }
                    StringBuilder hex = new StringBuilder();
                    for (byte b : ins.getBytes()) hex.append(String.format("%02X", b & 0xFF));
                    w.println(a + "\t" + hex + "\t" + ins);
                    count++;
                    if (ins.getMnemonicString().equals("MOV") && ins.getNumOperands() == 2 && ins.getRegister(0) != null
                        && ins.getScalar(1) != null) {   // "MOV reg,imm64" = a pushed / cmov-selected return address of spliced code
                        long v = ins.getScalar(1).getUnsignedValue();
                        if (v >= 0x140000000L && v < 0x143000000L) {
                            w.println("   (code pointer candidate " + Long.toHexString(v) + ")");
                            q.addLast(toAddr(v));
                        }
                    }
                    FlowType ft = ins.getFlowType();
                    if (ins.getMnemonicString().equals("JMP")) {
                        Object[] o0 = ins.getOpObjects(0);
                        if (o0.length == 1 && o0[0] instanceof Address) { a = (Address) o0[0]; w.println("   -> jump " + a); continue; }
                    }
                    if (ft.isTerminal() && !ft.isJump()) break;
                    if (ft.isJump()) {
                        Address[] fl = ins.getFlows();
                        if (fl.length == 0) {
                            Object[] ops = ins.getOpObjects(0);
                            if (ops.length == 1 && ops[0] instanceof Address) fl = new Address[] { (Address) ops[0] };
                        }
                        if (ft.isConditional()) {
                            for (Address f : fl) q.addFirst(f);
                            a = ins.getFallThrough();
                            if (a == null) break;
                            continue;
                        } else {
                            if (fl.length != 1) w.println("   (flows=" + fl.length + " type=" + ft + " ops=" + ins.getNumOperands() + ")");
                            if (fl.length == 1) { a = fl[0]; w.println("   -> jump " + a); continue; }
                            break;
                        }
                    }
                    a = ins.getFallThrough();
                    if (a == null) break;
                }
            }
        }
        println("TraceFlow done " + count);
    }
}
