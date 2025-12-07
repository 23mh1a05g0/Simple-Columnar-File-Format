import struct
import zlib
import csv
from typing import List, Optional, Tuple

from tcf_core import MAGIC, ENDIAN, TYPE_INT32, TYPE_FLOAT64, TYPE_STRING, unpack_u16, unpack_u64, unpack_u8, unpack_u32, decompress_bytes

# ---------- helper ColumnSchema (reader view) ----------
class ColumnSchema:
    def __init__(self, name: str, type_code: int):
        self.name = name
        self.type_code = type_code

# ---------- header parse ----------
def read_header_bytes(f) -> Tuple[int, int, List[ColumnSchema], List[tuple]]:
    """
    Reads file header from open binary file object f (at start).
    Returns: (num_columns, num_rows, schema_list, meta_list)
    meta_list entries: (offset, compressed_size, uncompressed_size, num_values)
    """
    f.seek(0)
    magic = f.read(4)
    if magic != MAGIC:
        raise ValueError("Not a TCF file (bad magic)")

    header_len_b = f.read(4)
    header_len = struct.unpack(ENDIAN + 'I', header_len_b)[0]
    header_bytes = f.read(header_len)
    pos = 0
    num_columns = struct.unpack_from(ENDIAN + 'H', header_bytes, pos)[0]
    pos += 2
    num_rows = struct.unpack_from(ENDIAN + 'Q', header_bytes, pos)[0]
    pos += 8
    schema = []
    meta = []
    for _ in range(num_columns):
        name_len = struct.unpack_from(ENDIAN + 'B', header_bytes, pos)[0]; pos += 1
        name = header_bytes[pos:pos+name_len].decode('utf-8'); pos += name_len
        type_code = struct.unpack_from(ENDIAN + 'B', header_bytes, pos)[0]; pos += 1
        offset = struct.unpack_from(ENDIAN + 'Q', header_bytes, pos)[0]; pos += 8
        comp_sz = struct.unpack_from(ENDIAN + 'Q', header_bytes, pos)[0]; pos += 8
        uncomp_sz = struct.unpack_from(ENDIAN + 'Q', header_bytes, pos)[0]; pos += 8
        num_values = struct.unpack_from(ENDIAN + 'Q', header_bytes, pos)[0]; pos += 8
        schema.append(ColumnSchema(name, type_code))
        meta.append((offset, comp_sz, uncomp_sz, num_values))
    return num_columns, num_rows, schema, meta

# ---------- parse uncompressed column block ----------
def parse_column_block(type_code: int, uncompressed: bytes, num_values: int) -> List[str]:
    """
    Return values as strings for simplicity (CSV compatibility).
    """
    out = []
    if type_code == TYPE_INT32:
        for i in range(num_values):
            v = struct.unpack_from(ENDIAN + 'i', uncompressed, i*4)[0]
            out.append(str(v))
        return out
    elif type_code == TYPE_FLOAT64:
        for i in range(num_values):
            v = struct.unpack_from(ENDIAN + 'd', uncompressed, i*8)[0]
            out.append(str(v))
        return out
    elif type_code == TYPE_STRING:
        # first part: num_values * uint32 ends
        ends = []
        for i in range(num_values):
            end = struct.unpack_from(ENDIAN + 'I', uncompressed, i*4)[0]
            ends.append(end)
        payload = uncompressed[num_values*4:]
        prev = 0
        for end in ends:
            if end <= prev:
                s = ''
            else:
                s = payload[prev:end].decode('utf-8')
            out.append(s)
            prev = end
        return out
    else:
        raise ValueError("Unknown type")

# ---------- public API: read_tcf ----------
def read_tcf(file_path: str, columns: Optional[List[str]] = None) -> Tuple[List[str], List[List[str]]]:
    """
    Read the TCF file and return (column_names, [list_of_values_for_each_column]).
    If columns is provided (list of column names), read only those columns (selective read).
    """
    with open(file_path, 'rb') as f:
        num_columns, num_rows, schema, meta = read_header_bytes(f)
        # map name -> index
        name_to_idx = {c.name: i for i, c in enumerate(schema)}
        if columns is None:
            indices = list(range(len(schema)))
        else:
            indices = [name_to_idx[c] for c in columns]

        result_cols = []
        names = []
        for idx in indices:
            col_schema = schema[idx]
            offset, comp_sz, uncomp_sz, num_values = meta[idx]
            f.seek(offset)
            comp_bytes = f.read(comp_sz)
            uncompressed = decompress_bytes(comp_bytes)
            if len(uncompressed) != uncomp_sz:
                # Not necessarily fatal — still try to parse, but warn
                raise ValueError("Uncompressed size mismatch")
            vals = parse_column_block(col_schema.type_code, uncompressed, num_values)
            result_cols.append(vals)
            names.append(col_schema.name)
        return names, result_cols

# ---------- helper: convert TCF to CSV ----------
def tcf_to_csv(in_path: str, out_csv_path: str):
    names, cols = read_tcf(in_path, columns=None)
    if not cols:
        # no columns -> write header only
        with open(out_csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([])
        return
    num_rows = len(cols[0])
    with open(out_csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(names)
        for r in range(num_rows):
            row = [cols[c][r] for c in range(len(cols))]
            writer.writerow(row)

# CLI for quick testing
if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description="Read TCF and optionally convert to CSV.")
    parser.add_argument('tcf_path')
    parser.add_argument('--to-csv', dest='out_csv', help='Write CSV output to this file')
    parser.add_argument('--columns', nargs='*', help='Column names to read selectively')
    args = parser.parse_args()
    names, cols = read_tcf(args.tcf_path, columns=args.columns)
    print("Read columns:", names)
    if args.out_csv:
        tcf_to_csv(args.tcf_path, args.out_csv)
        print("Wrote CSV to", args.out_csv)
