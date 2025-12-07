# inspect_tcf.py
import sys
from reader import read_header_bytes, ColumnSchema

def pretty_print_header(tcf_path):
    with open(tcf_path, 'rb') as f:
        num_columns, num_rows, schema, meta = read_header_bytes(f)
    print(f"num_columns: {num_columns}")
    print(f"num_rows:    {num_rows}")
    print("")
    for i, (col, m) in enumerate(zip(schema, meta)):
        offset, comp_sz, uncomp_sz, num_values = m
        print(f"Column {i}:")
        print(f"  name:            {col.name}")
        print(f"  type_code:       {col.type_code}")
        print(f"  offset:          {offset}")
        print(f"  compressed_size: {comp_sz}")
        print(f"  uncompressed_sz: {uncomp_sz}")
        print(f"  num_values:      {num_values}")
        print("")

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: python inspect_tcf.py file.tcf")
    else:
        pretty_print_header(sys.argv[1])
