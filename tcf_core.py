import struct
import zlib
from io import BytesIO
from typing import List, Tuple

MAGIC = b'TCF1'
ENDIAN = '<'  # little-endian for all packed data

# type codes
TYPE_INT32 = 1
TYPE_FLOAT64 = 2
TYPE_STRING = 3

# header helper sizes
UINT8 = 1
UINT16 = 2
UINT32 = 4
UINT64 = 8

# ----------------- helper functions -----------------
def pack_u8(v: int) -> bytes:
    return struct.pack(ENDIAN + 'B', v)

def pack_u16(v: int) -> bytes:
    return struct.pack(ENDIAN + 'H', v)

def pack_u32(v: int) -> bytes:
    return struct.pack(ENDIAN + 'I', v)

def pack_u64(v: int) -> bytes:
    return struct.pack(ENDIAN + 'Q', v)

def unpack_u8(b: bytes, offset: int) -> Tuple[int, int]:
    v = struct.unpack_from(ENDIAN + 'B', b, offset)[0]
    return v, offset + 1

def unpack_u16(b: bytes, offset: int) -> Tuple[int, int]:
    v = struct.unpack_from(ENDIAN + 'H', b, offset)[0]
    return v, offset + 2

def unpack_u32(b: bytes, offset: int) -> Tuple[int, int]:
    v = struct.unpack_from(ENDIAN + 'I', b, offset)[0]
    return v, offset + 4

def unpack_u64(b: bytes, offset: int) -> Tuple[int, int]:
    v = struct.unpack_from(ENDIAN + 'Q', b, offset)[0]
    return v, offset + 8

def compress_bytes(data: bytes) -> bytes:
    return zlib.compress(data)

def decompress_bytes(data: bytes) -> bytes:
    return zlib.decompress(data)
