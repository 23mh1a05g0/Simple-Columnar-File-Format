import csv
import struct
from io import BytesIO
from typing import List, Optional
import zlib

from tcf_core import (
    MAGIC, ENDIAN, TYPE_INT32, TYPE_FLOAT64, TYPE_STRING,
    pack_u8, pack_u16, pack_u32, pack_u64, compress_bytes
)

# ----------------- Column schema class -----------------
class ColumnSchema:
    def __init__(self, name: str, type_code: int):
        self.name = name
        self.type_code = type_code

# ----------------- Build uncompressed column block -----------------
def build_column_block(type_code: int, values: List[str]) -> bytes:
    """
    Given a type code and list of string values (from CSV), return uncompressed column bytes.
    """
    if type_code == TYPE_INT32:
        buf = BytesIO()
        for v in values:
            if v == '' or v is None:
                vi = 0
            else:
                vi = int(v)
            buf.write(struct.pack(ENDIAN + 'i', vi))
        return buf.getvalue()
    elif type_code == TYPE_FLOAT64:
        buf = BytesIO()
        for v in values:
            if v == '' or v is None:
                vf = 0.0
            else:
                vf = float(v)
            buf.write(struct.pack(ENDIAN + 'd', vf))
        return buf.getvalue()
    elif type_code == TYPE_STRING:
        # offsets (uint32 end offsets) + payload
        offsets = []
        payload = BytesIO()
        cur = 0
        for v in values:
            s = '' if v is None else str(v)
            b = s.encode('utf-8')
            cur += len(b)
            offsets.append(cur)
            payload.write(b)
        off_buf = BytesIO()
        for o in offsets:
            off_buf.write(struct.pack(ENDIAN + 'I', o))
        return off_buf.getvalue() + payload.getvalue()
    else:
        raise ValueError("Unsupported type")

# ----------------- Header pack -----------------
def pack_header(schema: List[ColumnSchema], num_rows: int, col_meta: List[tuple]) -> bytes:
    """
    Pack header bytes.
    col_meta: list of tuples for each column: (offset, comp_sz, uncomp_sz, num_values)
    """
    parts = []
    # num_columns (uint16)
    parts.append(pack_u16(len(schema)))
    # num_rows (uint64)
    parts.append(pack_u64(num_rows))
    for col, meta in zip(schema, col_meta):
        offset, comp_sz, uncomp_sz, num_values = meta
        name_b = col.name.encode('utf-8')
        name_len = len(name_b)
        if name_len > 255:
            raise ValueError("Column name too long")
        parts.append(pack_u8(name_len))
        parts.append(name_b)
        parts.append(pack_u8(col.type_code))
        parts.append(pack_u64(offset))
        parts.append(pack_u64(comp_sz))
        parts.append(pack_u64(uncomp_sz))
        parts.append(pack_u64(num_values))
    return b''.join(parts)

# ----------------- Simple schema inference -----------------
def infer_schema_from_rows(header: List[str], rows: List[List[str]]) -> List[ColumnSchema]:
    schema = []
    ncols = len(header)
    for ci in range(ncols):
        typ = TYPE_STRING
        for r in rows:
            if ci >= len(r):
                continue
            v = r[ci]
            if v == '' or v is None:
                continue
            try:
                int(v)
                typ = TYPE_INT32
                break
            except:
                try:
                    float(v)
                    typ = TYPE_FLOAT64
                    break
                except:
                    typ = TYPE_STRING
                    break
        schema.append(ColumnSchema(header[ci], typ))
    return schema

# ----------------- Main writer -----------------
def write_tcf_from_csv(csv_path: str, out_path: str, schema: Optional[List[ColumnSchema]] = None, infer_schema: bool = True) -> str:
    """
    Read CSV and write a TCF file.

    - csv_path: path to CSV file (first row = header)
    - out_path: path for output .tcf file
    - schema: optional list of ColumnSchema to force types
    - infer_schema: if schema is None and this True, infer types
    """
    # Read CSV
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        rows = list(reader)
    if not rows:
        raise ValueError("Empty CSV")
    header = rows[0]
    data = rows[1:]
    num_rows = len(data)
    ncols = len(header)

    # Schema
    if schema is None:
        if infer_schema:
            schema = infer_schema_from_rows(header, data)
        else:
            schema = [ColumnSchema(name, TYPE_STRING) for name in header]

    # Build per-column lists
    cols_values = []
    for ci in range(ncols):
        vals = []
        for r in data:
            vals.append(r[ci] if ci < len(r) else '')
        cols_values.append(vals)

    # Build uncompressed column blocks
    uncompressed_blocks = []
    for s, vals in zip(schema, cols_values):
        block = build_column_block(s.type_code, vals)
        uncompressed_blocks.append(block)

    # Compress each block
    compressed_blocks = [compress_bytes(b) for b in uncompressed_blocks]

    # Compute header length (we need header size to compute offsets).
    # Header structure per column is fixed-size fields except the variable name bytes.
    # Build a temporary header to find header length:
    tmp_parts = []
    tmp_parts.append(pack_u16(len(schema)))
    tmp_parts.append(pack_u64(num_rows))
    for s in schema:
        nb = s.name.encode('utf-8')
        tmp_parts.append(pack_u8(len(nb)))
        tmp_parts.append(nb)
        tmp_parts.append(pack_u8(s.type_code))
        tmp_parts.append(b'\x00' * (8*4))  # placeholders for offset/comp/uncomp/num_values
    header_len = sum(len(p) for p in tmp_parts)

    # offsets start after MAGIC (4) + header_len_field (4) + header bytes
    first_offset = 4 + 4 + header_len
    offset = first_offset
    col_meta = []
    for comp_b, uncomp_b, s in zip(compressed_blocks, uncompressed_blocks, schema):
        comp_sz = len(comp_b)
        uncomp_sz = len(uncomp_b)
        if s.type_code == TYPE_INT32:
            num_values = uncomp_sz // 4
        elif s.type_code == TYPE_FLOAT64:
            num_values = uncomp_sz // 8
        elif s.type_code == TYPE_STRING:
            # offsets array is num_rows * 4 bytes so we use num_rows
            num_values = num_rows
        else:
            num_values = 0
        col_meta.append((offset, comp_sz, uncomp_sz, num_values))
        offset += comp_sz

    # pack final header
    header_bytes = pack_header(schema, num_rows, col_meta)

    # write file
    with open(out_path, 'wb') as out:
        out.write(MAGIC)
        out.write(pack_u32(len(header_bytes)))
        out.write(header_bytes)
        for comp_b in compressed_blocks:
            out.write(comp_b)

    return out_path

# Allow running as CLI for quick local testing
if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description="Write CSV to TCF")
    parser.add_argument('csv_path')
    parser.add_argument('out_path')
    args = parser.parse_args()
    write_tcf_from_csv(args.csv_path, args.out_path)
    print(f"Wrote TCF file to {args.out_path}")
