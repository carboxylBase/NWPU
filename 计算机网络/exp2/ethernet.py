"""Ethernet framing and the Windows WinPcap/Npcap interface."""
import ctypes as C
import os
import struct
import zlib

TYPE = b"\x08\x00"
MAGIC = b"NWPU"
HEADER = struct.Struct("!4sIIH")  # signature, sequence, total frames, data length
CHUNK = 1500 - HEADER.size
BROADCAST = b"\xff" * 6
SOURCE = bytes.fromhex("02 00 00 00 00 01")


def build(data, sequence, total):
    payload = HEADER.pack(MAGIC, sequence, total, len(data)) + data
    body = BROADCAST + SOURCE + TYPE + payload.ljust(46, b"\0")
    return body + struct.pack("<I", zlib.crc32(body))


def parse(frame):
    if len(frame) < 64 or frame[12:14] != TYPE:
        return None
    if frame[14:18] != MAGIC or frame[:6] != BROADCAST:
        return None
    magic, sequence, total, size = HEADER.unpack_from(frame, 14)
    end = max(60, 14 + HEADER.size + size)
    if size > CHUNK or total == 0 or sequence >= total or len(frame) < end + 4:
        raise ValueError("Invalid frame length or sequence")
    body = frame[:end]
    if frame[end:end + 4] != struct.pack("<I", zlib.crc32(body)):
        raise ValueError("CRC-32 mismatch")
    return sequence, total, frame[14 + HEADER.size:14 + HEADER.size + size]


def show(frame):
    print("DA=" + frame[:6].hex(":") + " SA=" + frame[6:12].hex(":")
          + " TYPE=" + frame[12:14].hex() + " FCS=" + frame[-4:].hex())
    print(frame.hex(" "), flush=True)


class Device(C.Structure):
    pass


Device._fields_ = [("next", C.POINTER(Device)), ("name", C.c_char_p),
                  ("description", C.c_char_p), ("addresses", C.c_void_p),
                  ("flags", C.c_uint)]


class PacketHeader(C.Structure):
    _fields_ = [("seconds", C.c_long), ("microseconds", C.c_long),
                ("captured", C.c_uint), ("original", C.c_uint)]


class Capture:
    def __init__(self):
        folder = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "System32", "Npcap")
        self.dll_directory = os.add_dll_directory(folder) if os.path.isdir(folder) else None
        try:
            self.lib = C.CDLL(os.path.join(folder, "wpcap.dll") if self.dll_directory else "wpcap.dll")
        except OSError as error:
            raise RuntimeError("Install Npcap first, then run a 64-bit Python terminal as administrator.") from error
        signatures = {
            "pcap_findalldevs": ([C.POINTER(C.POINTER(Device)), C.c_char_p], C.c_int),
            "pcap_freealldevs": ([C.POINTER(Device)], None),
            "pcap_open_live": ([C.c_char_p, C.c_int, C.c_int, C.c_int, C.c_char_p], C.c_void_p),
            "pcap_datalink": ([C.c_void_p], C.c_int),
            "pcap_sendpacket": ([C.c_void_p, C.c_char_p, C.c_int], C.c_int),
            "pcap_next_ex": ([C.c_void_p, C.POINTER(C.POINTER(PacketHeader)), C.POINTER(C.POINTER(C.c_ubyte))], C.c_int),
            "pcap_geterr": ([C.c_void_p], C.c_char_p),
            "pcap_close": ([C.c_void_p], None),
        }
        for name, (args, result) in signatures.items():
            fn = getattr(self.lib, name)
            fn.argtypes, fn.restype = args, result
        error = C.create_string_buffer(256)
        devices = C.POINTER(Device)()
        if self.lib.pcap_findalldevs(C.byref(devices), error):
            raise RuntimeError(error.value.decode(errors="replace"))
        choices = []
        try:
            current = devices
            while current:
                item = current.contents
                choices.append((item.name, item.description or item.name))
                current = item.next
        finally:
            self.lib.pcap_freealldevs(devices)
        if not choices:
            raise RuntimeError("No capture adapters found.")
        for i, (_, description) in enumerate(choices):
            print(i, description.decode(errors="replace"))
        index = int(input("Adapter number: "))
        if not 0 <= index < len(choices):
            raise ValueError("Invalid adapter number")
        self.handle = self.lib.pcap_open_live(choices[index][0], 65536, 1, 500, error)
        if not self.handle:
            raise RuntimeError(error.value.decode(errors="replace"))
        if self.lib.pcap_datalink(self.handle) != 1:
            self.close()
            raise RuntimeError("Choose an Ethernet adapter (not loopback).")

    def send(self, frame):
        if self.lib.pcap_sendpacket(self.handle, frame, len(frame)):
            raise RuntimeError(self.lib.pcap_geterr(self.handle).decode(errors="replace"))

    def receive(self):
        header = C.POINTER(PacketHeader)()
        data = C.POINTER(C.c_ubyte)()
        result = self.lib.pcap_next_ex(self.handle, C.byref(header), C.byref(data))
        if result == 0:
            return None
        if result != 1:
            raise RuntimeError("Capture stopped or failed")
        return C.string_at(data, header.contents.captured)

    def close(self):
        self.lib.pcap_close(self.handle)
