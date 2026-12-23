"""Parse data/ablation_output/ with the same classifier as parse.py and write results/ablation_x86_novec.csv."""
import csv, glob, os
from paths import OUT_ABLATION, PARSE_PY, res
exec(open(PARSE_PY).read().split("rows = []")[0])      # INSN, parse_line, classify_x86, CATS, read_size
rows = []
for d in sorted(glob.glob(OUT_ABLATION + "/x86_*")):
    _, opt, variant = os.path.basename(d).split("_")
    for dis in sorted(glob.glob(d + "/*.dis")):
        counts = {c: 0 for c in CATS}
        n = 0
        for line in open(dis):
            r = parse_line(line)
            if not r:
                continue
            cls = classify_x86(*r)
            if cls is None:
                continue
            counts[cls] += 1
            n += 1
        text, _ = read_size(dis[:-4] + ".size")
        rows.append(dict(opt=opt, variant=variant, bench=os.path.basename(dis)[:-4],
                         instr_count=n, text_bytes=text, vector=counts["vector"]))
with open(res("ablation_x86_novec.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["opt", "variant", "bench", "instr_count", "text_bytes", "vector"])
    w.writeheader(); w.writerows(rows)
print(len(rows), "rows written to", res("ablation_x86_novec.csv"))
