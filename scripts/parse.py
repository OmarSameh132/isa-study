"""Parse every disassembly in data/compiler_output/ and write results/results.csv.

For each (target, optimization level, kernel) the script counts the static instructions in the
object file, sorts each one into one of 11 categories (the instruction mix of the paper), and reads
the .text and .rodata sizes from the matching `size -A` output. One CSV row per object file: 180 rows.

Input layout (written by run_all.sh):
    data/compiler_output/<target>_<level>/<kernel>.dis    objdump -d --no-show-raw-insn
    data/compiler_output/<target>_<level>/<kernel>.size   size -A
x86-64 listings use Intel syntax (-M intel). RISC-V listings use -M no-aliases, so pseudo-instructions
such as li, mv and ret appear as the real instructions (addi, jalr, ...), and compressed instructions
keep their c. prefix (c.li, c.mv, c.addi, ...).

Other scripts (make_extra.py, make_figures.py, build_summary_extra.py, ablation_x86_novec.py) execute
the top part of this file to reuse the exact same classifier, so every table and figure agrees with
results.csv. They cut this file at the read_size definition or at the start of the main loop; keep
those two markers unique and keep the classifier above them.
"""
import os, re, csv, glob
from paths import OUT, res

# ------------------------------------------------------------------------------------------------
# Parsing one line of objdump output
# ------------------------------------------------------------------------------------------------

# An instruction line looks like "   1c:\tlui\ta4,0x2": hex address, colon, mnemonic, operands.
# Function labels ("0000000000000000 <fib>:") and section headers do not match.
INSN = re.compile(r'^\s*[0-9a-f]+:\s+(\S+)\s*(.*)$')

# x86-64 prefixes that objdump prints as a separate word before the real mnemonic
# (e.g. "rep stos", "notrack jmp", "data16 cs nop"). They are stripped so the real instruction is
# classified. A prefix with nothing after it (pure padding) is left as is and dropped as a no-op.
PREFIX = {'rep', 'repz', 'repnz', 'lock', 'notrack', 'bnd', 'cs', 'ds', 'data16'}

# x86-64 integer arithmetic/logic mnemonics. lea is included: it computes an address but does not
# access memory, so it is ALU work (see classify_x86).
X86_ALU = {'add','sub','imul','mul','idiv','div','and','or','xor','not','neg','shl','shr',
           'sar','sal','rol','ror','inc','dec','adc','sbb','cqo','cdq','cdqe','cwde','lea',
           'bsr','bsf','popcnt','tzcnt','lzcnt','bswap','shld','shrd'}

# RISC-V mnemonic groups, without the c. prefix (classify_rv strips it). The *sp forms
# (lwsp, sdsp, ...) and beqz/bnez/j/jr only occur as compressed instructions in a no-aliases listing.
RV_LOAD = {'lb','lbu','lh','lhu','lw','lwu','ld','lwsp','ldsp','flw','fld','flwsp','fldsp'}
RV_STORE = {'sb','sh','sw','sd','swsp','sdsp','fsw','fsd','fswsp','fsdsp'}
RV_BR = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez'}
RV_JMP = {'jal','jalr','j','jr'}

# The 11 categories of the instruction mix, in the column order of results.csv.
#   alu       integer arithmetic, logic, shifts, lea (x86-64); also RISC-V slt/sltu
#   load      read from memory into a register
#   store     write a register to memory
#   alu_mem   x86-64 only: ALU instruction with a memory operand (e.g. add rax, [rdi])
#   compare   x86-64 only: cmp/test. RISC-V has no flags; its branches compare two registers
#             directly, so RISC-V never uses this category
#   branch    conditional branch
#   jump      unconditional control transfer: jmp/call/ret, jal/jalr
#   move_imm  register copies and constant materialization (mov reg,reg / mov reg,imm; lui, auipc,
#             and addi forms that only copy a register or load a constant)
#   stack     x86-64 only: push/pop/leave. RISC-V saves registers with ordinary sd/ld (load/store)
#   vector    x86-64 only: any instruction with an xmm/ymm/zmm operand (SSE2; RISC-V has no V here)
#   other     everything else (cmov, setcc, fences, floating point, ...); no instruction in the
#             12 kernels falls here, so the category is empty in results.csv
CATS = ['alu','load','store','alu_mem','compare','branch','jump','move_imm','stack','vector','other']


def parse_line(line):
    """Return (mnemonic, operands) for an instruction line, or None for any other line."""
    m = INSN.match(line)
    if not m:
        return None
    # objdump appends comments after '#' (resolved addresses, symbol names); they are not operands.
    mn, ops = m.group(1), m.group(2).split('#')[0].strip()
    # Strip x86-64 prefixes: "rep stos ..." becomes mnemonic "stos". Repeat for stacked prefixes.
    while mn in PREFIX and ops:
        parts = ops.split(None, 1)
        mn = parts[0]
        ops = parts[1] if len(parts) > 1 else ''
    return mn, ops


# ------------------------------------------------------------------------------------------------
# Classifiers. Each returns a category from CATS, or None for a no-op. No-ops are not counted as
# instructions, but their bytes still count in the .text size (they only appear at -O0).
# The order of the tests matters: the first rule that matches decides the category.
# ------------------------------------------------------------------------------------------------

def classify_x86(mn, ops):
    # nop, nopw, nopl, and bare data16 padding are alignment filler, not instructions.
    if mn.startswith('nop') or mn == 'data16':
        return None
    # Any SSE/AVX instruction (including vector loads and stores) is 'vector'
    if re.search(r'\b[xyz]mm\d+\b', ops):
        return 'vector'
    if mn in ('call', 'ret', 'jmp'):
        return 'jump'
    # Every other j* mnemonic is a conditional jump (je, jne, jg, ja, ...).
    if mn.startswith('j'):
        return 'branch'
    if mn in ('push', 'pop', 'leave'):
        return 'stack'
    if mn in ('cmp', 'test'):
        return 'compare'
    # Moves are split by where the memory operand is. In Intel syntax the destination comes first
    # and memory operands are written in brackets: "mov [rsp+8], rax" is a store,
    # "mov rax, [rdi]" is a load, and register or immediate sources are move_imm.
    if mn in ('mov', 'movabs', 'movzx', 'movsx', 'movsxd'):
        dst, _, src = ops.partition(',')
        if '[' in dst:
            return 'store'
        if '[' in src:
            return 'load'
        return 'move_imm'
    # x86-64 can do arithmetic directly on memory (add [rdi], eax), which a load/store ISA cannot.
    # lea is the exception: its brackets describe an address calculation, with no memory access.
    # Note: xor eax, eax (the usual way to zero a register) counts as alu, not move_imm.
    if mn in X86_ALU:
        if mn != 'lea' and '[' in ops:
            return 'alu_mem'
        return 'alu'
    return 'other'


def classify_rv(mn, ops):
    # Compressed instructions (c.addi, c.ld, ...) are classified like their 32-bit equivalents;
    # they are counted separately as 'compressed' in the main loop.
    base = mn[2:] if mn.startswith('c.') else mn
    parts = [p.strip() for p in ops.split(',')] if ops else []
    if base == 'nop':                      # c.nop
        return None
    if base in RV_LOAD: return 'load'
    if base in RV_STORE: return 'store'
    if base in RV_BR: return 'branch'
    if base in RV_JMP: return 'jump'       # includes jalr zero,0(ra), i.e. ret
    # lui/auipc build constants and addresses; li and mv only appear as c.li and c.mv here.
    if base in ('lui', 'li', 'mv', 'auipc'): return 'move_imm'
    # addi is used for three different things, so it is split by its operands:
    #   addi zero, zero, 0   the canonical nop                -> not counted
    #   addi rd, zero, imm   load a small constant (li)        -> move_imm
    #   addi rd, rs, 0       copy a register (mv)              -> move_imm
    #   anything else        real addition                     -> alu
    # c.addi has two operands (rd, imm) with rd as the source too.
    if base == 'addi':
        if len(parts) == 3:
            rd, rs1, imm = parts
        elif len(parts) == 2:
            rd, imm = parts
            rs1 = rd
        else:
            return 'alu'
        if rd == 'zero' and imm == '0':
            return None
        if rs1 == 'zero' or imm == '0':
            return 'move_imm'
        return 'alu'
    if base in ('fence', 'fence.i', 'ecall', 'ebreak', 'unimp'):
        return 'other'
    # Remaining floating-point instructions (fmv, fadd, ...); the integer kernels do not use them.
    if base.startswith('f'):
        return 'other'
    # Everything else is integer computation: add, sub, mul, div, shifts, logic, slt, addiw, ...
    # This includes c.addi16sp and c.addi4spn (stack-pointer arithmetic).
    return 'alu'


def read_size(path):
    """Sum the .text* and .rodata* section sizes from `size -A` output.

    -ffunction-sections puts each function in its own .text.<name> section, so all .text* sections
    are added. Read-only data (switch jump tables, lookup tables, constants) is returned separately;
    the paper excludes it from code size.
    """
    text = rodata = 0
    for line in open(path):
        p = line.split()
        if len(p) >= 2 and p[0].startswith('.') and p[1].isdigit():
            if p[0].startswith('.text'):
                text += int(p[1])
            elif p[0].startswith('.rodata'):
                rodata += int(p[1])
    return text, rodata


# ------------------------------------------------------------------------------------------------
# Main loop: one row per object file
# ------------------------------------------------------------------------------------------------

rows = []
for d in sorted(glob.glob(OUT + '/*_O*')):
    cfg, opt = os.path.basename(d).split('_')          # e.g. "rv64gc_O2" -> ("rv64gc", "O2")
    for dis in sorted(glob.glob(d + '/*.dis')):
        bench = os.path.basename(dis)[:-4]
        counts = {c: 0 for c in CATS}
        total = compressed = 0
        for line in open(dis):
            r = parse_line(line)
            if not r:
                continue
            mn, ops = r
            if cfg == 'x86':
                cls = classify_x86(mn, ops)
            else:
                cls = classify_rv(mn, ops)
            if cls is None:                             # no-op: skip, but its bytes stay in .text
                continue
            counts[cls] += 1
            total += 1
            if cfg != 'x86' and mn.startswith('c.'):   # 16-bit RISC-V instruction (RV64GC only)
                compressed += 1
        text, rodata = read_size(dis[:-4] + '.size')
        row = {'config': cfg, 'opt': opt, 'bench': bench, 'instr_count': total,
               'text_bytes': text, 'rodata_bytes': rodata,
               # Average encoded length. Includes no-op bytes, so it is slightly high at -O0.
               'bytes_per_instr': round(text / total, 2) if total else 0,
               'compressed_count': compressed}
        row.update(counts)
        rows.append(row)

fields = ['config','opt','bench','instr_count','text_bytes','rodata_bytes','bytes_per_instr',
          'compressed_count'] + CATS
with open(res('results.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print(len(rows), 'rows written to', res('results.csv'))
