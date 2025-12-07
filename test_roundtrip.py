import time
from writer import write_tcf_from_csv
from reader import read_tcf, tcf_to_csv

CSV = 'sample.csv'
TCF = 'sample.csv.tcf'
OUT = 'sample.out.csv'

print("Writing TCF...")
write_tcf_from_csv(CSV, TCF)

print("Converting back to CSV...")
tcf_to_csv(TCF, OUT)

# Compare bytes (normalize CRLF)
with open(CSV, 'rb') as f1, open(OUT, 'rb') as f2:
    b1 = f1.read().replace(b'\r\n', b'\n')
    b2 = f2.read().replace(b'\r\n', b'\n')
print("Round-trip identical:", b1 == b2)

# measure CSV scan for single column
col = 'name'
t0 = time.perf_counter()
with open(CSV, newline='', encoding='utf-8') as f:
    import csv as _csv
    r = _csv.reader(f)
    hdr = next(r)
    idx = hdr.index(col)
    for row in r:
        _ = row[idx] if idx < len(row) else ''
t_csv = time.perf_counter() - t0

# measure TCF selective read
t0 = time.perf_counter()
names, cols = read_tcf(TCF, columns=[col])
t_tcf = time.perf_counter() - t0

print(f"CSV scan time: {t_csv:.6f}s, TCF selective read time: {t_tcf:.6f}s")
