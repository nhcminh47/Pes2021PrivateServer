import struct


def get_command_id(decrypted_packet):
    """
    Parses the NclMio header to determine the Command ID based on Payload Length.
    Header Format observed from a PES 2021 client:
    [0-1]: Logical payload length (Big Endian); command is derived from it
    [2-3]: Framed/encrypted body length (Big Endian)
    [4-7]: Sequence/Checksum

    Formula from issue: cmd_id = payload_length ^ 0x2E64
    Note: The user states "taille_payload ^ 0x2E64".
    The payload length is at offset 2 (2 bytes).
    """
    if len(decrypted_packet) < 8:
        return None, 0

    # A captured header starts 00 60 00 80 for command 0x2E04:
    # logical length 0x60 XOR 0x2E64 = 0x2E04, followed by a framed
    # body length of 0x80. The old parser incorrectly used bytes 2-3.

    try:
        payload_len = struct.unpack('>H', decrypted_packet[0:2])[0]
    except:
        return None, 0

    # Calculate Command ID
    cmd_id = payload_len ^ 0x2E64

    return cmd_id, payload_len
