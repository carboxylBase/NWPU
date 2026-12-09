"""Send one IPv4 ICMP Echo Request or inspect Echo packets in a classic pcap."""
import argparse
import os
import socket
import struct
import time
from pathlib import Path

ECHO = struct.Struct("!BBHHH")
PAYLOAD = b"NWPU-EXP4-ECHO"


def checksum(data):
    if len(data) % 2:
        data += b"\x00"
    total = sum(value for (value,) in struct.iter_unpack("!H", data))
    while total >> 16:
        total = (total & 0xffff) + (total >> 16)
    return (~total) & 0xffff


def decode(packet):
    if len(packet) < 20 or packet[0] >> 4 != 4 or packet[9] != socket.IPPROTO_ICMP:
        return None
    ihl = (packet[0] & 15) * 4
    length, identification, fragmentation = struct.unpack_from("!HHH", packet, 2)
    if ihl < 20 or length < ihl + ECHO.size or length > len(packet) or fragmentation & 0x3fff:
        return None
    message = packet[ihl:length]
    kind, code, check, identifier, sequence = ECHO.unpack_from(message)
    if kind not in (0, 8) or code != 0:
        return None
    return dict(src=socket.inet_ntoa(packet[12:16]), dst=socket.inet_ntoa(packet[16:20]),
                ihl=ihl, length=length, ip_id=identification, flags=fragmentation >> 13,
                ttl=packet[8], protocol=packet[9], ip_checksum=packet[10:12].hex(),
                type=kind, code=code, checksum=f"{check:04x}", valid=checksum(message) == 0,
                identifier=identifier, sequence=sequence, payload=message[ECHO.size:].hex())


def send(host):
    address = socket.gethostbyname(host)
    identifier = os.getpid() & 0xffff
    header = ECHO.pack(8, 0, 0, identifier, 1)
    check = checksum(header + PAYLOAD)
    request = ECHO.pack(8, 0, check, identifier, 1) + PAYLOAD
    started = time.monotonic()
    with socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP) as sock:
        sock.sendto(request, (address, 0))
        print(f"sent to={address} type=8 code=0 id={identifier} seq=1 "
              f"checksum={check:04x} payload={PAYLOAD.hex()}", flush=True)
        deadline = started + 3
        while (remaining := deadline - time.monotonic()) > 0:
            sock.settimeout(remaining)
            try:
                packet, peer = sock.recvfrom(65535)
            except TimeoutError:
                break
            offset = (packet[0] & 15) * 4
            if peer[0] == address and len(packet) >= offset + ECHO.size:
                echo = packet[offset:]
                kind, code, _, reply_id, seq = ECHO.unpack_from(echo)
                if (kind, code, reply_id, seq) == (0, 0, identifier, 1) and echo[ECHO.size:] == PAYLOAD and checksum(echo) == 0:
                    print(f"reply from={address} rtt_ms={(time.monotonic() - started) * 1000:.2f}")
                    return
        raise SystemExit("Echo Reply timed out.")


def inspect(path):
    with path.open("rb") as stream:
        header = stream.read(24)
        endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">",
                  b"\x4d\x3c\xb2\xa1": "<", b"\xa1\xb2\x3c\x4d": ">"}.get(header[:4])
        if len(header) != 24 or endian is None:
            raise ValueError("Expected classic pcap. Export as pcap in Wireshark.")
        link = struct.unpack_from(endian + "I", header, 20)[0] & 0xffff
        if link not in (0, 1, 12, 101, 108):
            raise ValueError(f"Unsupported pcap link type {link}")
        index = 0
        while record := stream.read(16):
            index += 1
            _, _, length, _ = struct.unpack(endian + "IIII", record)
            if length > 1048576:
                raise ValueError("Invalid capture record length.")
            packet = stream.read(length)
            if len(packet) != length:
                raise ValueError("Truncated capture record.")
            if link == 1:
                if packet[12:14] != b"\x08\x00":
                    continue
                packet = packet[14:]
            elif link in (0, 108):
                packet = packet[4:]
            result = decode(packet)
            if result:
                print(f"frame={index}", " ".join(f"{key}={value}" for key, value in result.items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    commands.add_parser("send").add_argument("host")
    commands.add_parser("inspect").add_argument("capture", type=Path)
    args = parser.parse_args()
    if args.mode == "send":
        send(args.host)
    else:
        inspect(args.capture)
