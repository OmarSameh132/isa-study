import os, re, csv, glob
from paths import OUT, res

INSN = re.compile(r'^\s*[0-9a-f]+:\s+(\S+)\s*(.*)$')
PREFIX = {'rep', 'repz', 'repnz', 'lock', 'notrack', 'bnd', 'cs', 'ds', 'data16'}
X86_ALU = {'add','sub','imul','mul','idiv','div','and','or','xor','not','neg','shl','shr',
           'sar','sal','rol','ror','inc','dec','adc','sbb','cqo','cdq','cdqe','cwde','lea',
           'bsr','bsf','popcnt','tzcnt','lzcnt','bswap','shld','shrd'}
RV_LOAD = {'lb','lbu','lh','lhu','lw','lwu','ld','lwsp','ldsp','flw','fld','flwsp','fldsp'}
RV_STORE = {'sb','sh','sw','sd','swsp','sdsp','fsw','fsd','fswsp','fsdsp'}
RV_BR = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez'}
RV_JMP = {'jal','jalr','j','jr'}
CATS = ['alu','load','store','alu_mem','compare','branch','jump','move_imm','stack','vector','other']

def parse_line(line):
    m = INSN.match(line)
    if not m:
        return None
    mn, ops = m.group(1), m.group(2).split('#')[0].strip()
    while mn in PREFIX and ops:
        parts = ops.split(None, 1)
        mn = parts[0]
        ops = parts[1] if len(parts) > 1 else ''
    return mn, ops

def classify_x86(mn, ops):
    if mn.startswith('nop') or mn == 'data16':
        return None
    # Any SSE/AVX instruction (including vector loads and stores) is 'vector'
    if re.search(r'\b[xyz]mm\d+\b', ops):
        return 'vector'
    if mn in ('call', 'ret', 'jmp'):
        return 'jump'
    if mn.startswith('j'):
        return 'branch'
    if mn in ('push', 'pop', 'leave'):
        return 'stack'
    if mn in ('cmp', 'test'):
        return 'compare'
    if mn in ('mov', 'movabs', 'movzx', 'movsx', 'movsxd'):
        dst, _, src = ops.partition(',')
        if '[' in dst:
            return 'store'
        if '[' in src:
            return 'load'
        return 'move_imm'
    if mn in X86_ALU:
        if mn != 'lea' and '[' in ops:
            return 'alu_mem'
        return 'alu'
    return 'other'

def classify_rv(mn, ops):
    base = mn[2:] if mn.startswith('c.') else mn
    parts = [p.strip() for p in ops.split(',')] if ops else []
    if base == 'nop':
        return None
    if base in RV_LOAD: return 'load'
    if base in RV_STORE: return 'store'
    if base in RV_BR: return 'branch'
    if base in RV_JMP: return 'jump'
    if base in ('lui', 'li', 'mv', 'auipc'): return 'move_imm'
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
    if base.startswith('f'):
        return 'other'
    return 'alu'

def read_size(path):
    text = rodata = 0
    for line in open(path):
        p = line.split()
        if len(p) >= 2 and p[0].startswith('.') and p[1].isdigit():
            if p[0].startswith('.text'):
                text += int(p[1])
            elif p[0].startswith('.rodata'):
                rodata += int(p[1])
    return text, rodata

rows = []
for d in sorted(glob.glob(OUT + '/*_O*')):
    cfg, opt = os.path.basename(d).split('_')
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
            if cls is None:
                continue
            counts[cls] += 1
            total += 1
            if cfg != 'x86' and mn.startswith('c.'):
                compressed += 1
        text, rodata = read_size(dis[:-4] + '.size')
        row = {'config': cfg, 'opt': opt, 'bench': bench, 'instr_count': total,
               'text_bytes': text, 'rodata_bytes': rodata,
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
