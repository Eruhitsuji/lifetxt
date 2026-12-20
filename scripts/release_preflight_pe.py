"""Compare an unsigned PE with its Authenticode-signed representation.

Cryptographic signature and signer validation must be performed separately.
Only the checksum, security directory, alignment padding and appended
WIN_CERTIFICATE may differ.
"""

import struct


def require(condition, message):
    if not condition:
        raise ValueError(message)


def signing_fields(data):
    require(len(data) >= 64 and data[:2] == b"MZ", "invalid PE DOS header")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    require(pe >= 64 and pe + 24 <= len(data) and data[pe:pe + 4] == b"PE\0\0",
            "invalid PE header")
    optional_size = struct.unpack_from("<H", data, pe + 20)[0]
    optional = pe + 24
    require(optional_size >= 2 and optional + optional_size <= len(data),
            "invalid PE optional header")
    magic = struct.unpack_from("<H", data, optional)[0]
    require(magic in (0x10B, 0x20B), "unsupported PE optional header")
    directory = optional + (96 if magic == 0x10B else 112)
    require(directory + 40 <= optional + optional_size, "missing PE security directory")
    count = struct.unpack_from("<I", data, directory - 4)[0]
    require(count >= 5, "missing PE security directory")
    return optional + 64, directory + 32


def verify_signed_copy(original, signed):
    checksum, security = signing_fields(original)
    signed_checksum, signed_security = signing_fields(signed)
    require((checksum, security) == (signed_checksum, signed_security),
            "signed Core PE layout changed")
    require(struct.unpack_from("<II", original, security) == (0, 0),
            "staged Core already has a PE certificate")
    offset, size = struct.unpack_from("<II", signed, security)
    expected_offset = (len(original) + 7) & ~7
    require(offset == expected_offset and size >= 8 and size % 8 == 0
            and offset + size == len(signed), "invalid signed Core certificate table")
    require(signed[len(original):offset] == b"\0" * (offset - len(original)),
            "invalid signed Core alignment padding")
    length, revision, kind = struct.unpack_from("<IHH", signed, offset)
    require(8 < length <= size and (length + 7) & ~7 == size
            and revision == 0x200 and kind == 2
            and signed[offset + length:] == b"\0" * (size - length),
            "invalid signed Core certificate entry")
    before = bytearray(original)
    after = bytearray(signed[:len(original)])
    for start, width in ((checksum, 4), (security, 8)):
        before[start:start + width] = b"\0" * width
        after[start:start + width] = b"\0" * width
    require(before == after, "signed Core content changed")
