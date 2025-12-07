1. Overview

The Tiny Columnar Format (TCF) is a simplified educational columnar storage format inspired by Parquet and ORC.
Its goals are:

Efficient columnar storage

Compression per column block

Ability to perform selective column reads (column pruning)

Simple, explicit binary layout

All values are encoded using little-endian order.

2. Magic Number

Every TCF file begins with a 4-byte ASCII magic value:

TCF1


Hex representation:

54 43 46 31


This identifies the file version.

3. File Layout (High-Level)
+----------------------+-------------------------------+
| Offset 0             | 4 bytes  - Magic "TCF1"       |
| Offset 4             | 4 bytes  - Header length (H)  |
| Offset 8             | H bytes  - Header             |
| Offset 8 + H         | Column Block 1 (compressed)   |
| ...                  | Column Block N (compressed)   |
+----------------------+-------------------------------+


Each column block is stored independently and compressed using zlib.

4. Supported Data Types
Type	Code	Description
INT32	1	32-bit signed integer
FLOAT64	2	64-bit IEEE 754 float
STRING	3	UTF-8 string (variable length)
5. Header Layout

The header is a variable-length binary structure whose size is stored as a 4-byte unsigned integer at offset 4.

Header Structure
uint16     num_columns
uint64     num_rows

Repeated for each column:
    uint8      name_length
    bytes[]    name (UTF-8)
    uint8      type_code
    uint64     offset (absolute byte offset of column block)
    uint64     compressed_size
    uint64     uncompressed_size
    uint64     num_values

Notes

Column names support up to 255 UTF-8 bytes.

offset is absolute from the start of the file.

num_values must equal num_rows.

All integers use little-endian encoding.

6. Column Block Layout (Uncompressed)

Each column is serialized into a single uncompressed byte region, then compressed with zlib.

6.1 INT32 (type_code = 1)

A contiguous sequence of 4-byte signed integers:

[int32][int32][int32] ...


Uncompressed size:

num_values × 4

6.2 FLOAT64 (type_code = 2)

A contiguous sequence of 8-byte floating-point values:

[float64][float64][float64] ...


Uncompressed size:

num_values × 8

6.3 STRING (type_code = 3)

Strings are stored using an offsets array + UTF-8 payload layout.

Uncompressed Layout
[uint32 end_offset_0]
[uint32 end_offset_1]
...
[uint32 end_offset_(n-1)]
[payload bytes...]


Each end_offset_i gives the ending byte position of string i relative to the start of the payload.

Empty strings repeat the previous offset.

Payload contains concatenated UTF-8 bytes of all strings.

Example
Row	String	UTF-8 Bytes	End Offset
0	"Hi"	48 69	2
1	""	—	2
2	"ABC"	41 42 43	5

Offsets array:

[2, 2, 5]

7. Compression

Each column block is compressed independently using:

zlib.compress(uncompressed_block)


The header stores:

compressed_size

uncompressed_size

This allows efficient seeking and validation.

8. Selective Column Reading

Efficient selective reads are possible because each column block is stored independently.

A reader must:

Read the header.

Identify requested column names.

Seek directly to each column's offset.

Read compressed_size bytes only.

Decompress and parse according to its type.

This avoids scanning unused column data and improves performance over CSV.

9. Error Handling Guidelines

Readers should reject a file when:

Magic number ≠ "TCF1"

Header length exceeds file size

Column offsets or sizes exceed file size limits

Decompressed size ≠ uncompressed_size

10. Versioning

"TCF1" identifies version 1.

Future versions may extend the format with:

Additional codecs

Column statistics

Null bitmaps

Checksums

Encryption

11. Example Header (Human-readable)

For a file with 3 columns:

num_columns = 3
num_rows    = 1000

Column 1 — name = "id", type = INT32
Field	Value
name_length	2
name	"id"
type_code	1
offset	8192
compressed_size	1200
uncompressed_size	4000
num_values	1000

Columns 2 and 3 follow the same structure.

12. Compatibility Requirements

A valid TCF implementation must:

Follow exact byte order rules

Follow the offsets + payload structure for strings

Produce a correct header with accurate offsets

Allow random access to any column block