# Simple-Columnar-File-Format
# Tiny Columnar Format (TCF) — Educational Columnar File Format

**Short:** A compact educational columnar binary format with zlib-compressed per-column blocks and selective (pruned) column reads.

This repository contains:
- `SPEC.md` — formal binary layout specification.
- `tcf_core.py` — core implementation (constants & helpers).
- `writer.py` — CSV → TCF writer (complete).
- `reader.py` — TCF → in-memory / selective-reader (complete).
- `csv_to_custom.py` and `custom_to_csv.py` — command-line wrappers.
- `sample.csv` — example CSV for testing.
- `test_roundtrip.py` — optional test script (see README for usage).

---

## Requirements

- Python 3.8+
- No external packages required — uses Python standard library only (`struct`, `zlib`, `csv`, `argparse`).

---

## Quick Setup

1. Clone or download the repository and `cd` into it.
2. (Optional) create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate      # Linux/Mac
   venv\Scripts\activate         # Windows
