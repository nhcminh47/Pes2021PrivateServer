import struct
import hashlib


def build_observed_nclmio_frame(payload, sequence, token):
    """Build the 8 + 16 + framed-body layout observed from a real client.

    The captured 0x2E04 request declared a 96-byte logical payload and a
    128-byte framed body, preceded by a 16-byte session token. Until the
    remaining 32 bytes are understood, preserve the measured layout with
    zero padding rather than inventing a cipher.
    """
    if len(token) != 16:
        raise ValueError("NclMio session token must be 16 bytes")
    framed_body = payload + bytes(32)
    header = struct.pack('>HHI', len(payload), len(framed_body), sequence)
    return header + token + framed_body

def build_nclmio_packet(command_id, payload, sequence=0):
    """
    Encapsulates payload in NclMio packet structure.
    Header: [Command ID (2)] [Payload Length (2)] [Sequence/Checksum (4)]
    """
    # Payload Length (2 bytes)
    length = len(payload)

    # Construct Header (8 bytes)
    # Format: >H (Cmd) >H (Len) >I (Seq)
    header = struct.pack('>HHI', command_id, length, sequence)

    return header + payload
