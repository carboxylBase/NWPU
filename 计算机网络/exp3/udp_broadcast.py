"""Send or listen for the lab's IPv4 UDP broadcast messages."""
import argparse
import socket
from ipaddress import IPv4Address

PREFIX = b"NWPU-EXP3: "


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("send", "receive"))
    parser.add_argument("--address", type=IPv4Address, default=IPv4Address("255.255.255.255"))
    parser.add_argument("--bind", type=IPv4Address, default=IPv4Address("0.0.0.0"))
    parser.add_argument("--port", type=int, default=37023)
    parser.add_argument("--message", default="Hello UDP broadcast")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be in 1–65535")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        if args.mode == "send":
            message = PREFIX + args.message.encode("utf-8")
            if len(message) > 1472:
                parser.error("the UTF-8 datagram including the lab prefix must fit in 1472 bytes")
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.bind((str(args.bind), 0))
            count = sock.sendto(message, (str(args.address), args.port))
            print(f"Sent {count} bytes from {sock.getsockname()} to {args.address}:{args.port}")
            return
        sock.bind((str(args.bind), args.port))
        print(f"Waiting on {args.bind}:{args.port}", flush=True)
        while True:
            message, peer = sock.recvfrom(65535)
            if message.startswith(PREFIX):
                print(f"Received {len(message)} bytes from {peer}: {message.decode('utf-8', 'replace')}", flush=True)


if __name__ == "__main__":
    main()
