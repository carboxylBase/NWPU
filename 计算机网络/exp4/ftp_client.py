"""List a directory via passive FTP using two processes."""
import argparse
import ftplib
import getpass
import multiprocessing as mp
import socket
from contextlib import closing

TIMEOUT = 8


def data_worker(host, port, channel):
    """Connect the data socket, then collect the raw bytes until the server closes."""
    with channel:
        try:
            with socket.create_connection((host, port), timeout=TIMEOUT) as sock:
                channel.send(("ready", sock.getsockname()))
                with sock.makefile("rb") as stream:
                    channel.send(("data", stream.read()))
        except OSError as error:
            channel.send(("error", str(error)))


def receive(channel, expected):
    if not channel.poll(TIMEOUT):
        raise TimeoutError(f"Data process did not return {expected}")
    status, value = channel.recv()
    if status != expected:
        raise RuntimeError(f"Data process returned {status}: {value}")
    return value


def list_directory(host, port, user, password):
    ctx = mp.get_context("spawn")
    with ftplib.FTP(timeout=TIMEOUT) as ftp:
        print("CONNECT", ftp.connect(host, port), flush=True)
        print("LOGIN", ftp.login(user, password), flush=True)
        print("TYPE A", ftp.voidcmd("TYPE A"), flush=True)
        passive = ftp.sendcmd("PASV")
        _, data_port = ftplib.parse227(passive)
        peer = ftp.sock.getpeername()[0]
        print("PASV", passive, flush=True)
        parent, child = ctx.Pipe(duplex=False)
        with closing(parent), closing(child):
            worker = ctx.Process(target=data_worker, args=(peer, data_port, child))
            worker.start()
            child.close()
            try:
                local = receive(parent, "ready")
                print(f"DATA pid={worker.pid} local={local} peer={(peer, data_port)}", flush=True)
                response = ftp.sendcmd("LIST")
                print("LIST", response, flush=True)
                if response[0] != "1":
                    raise ftplib.error_reply(response)
                listing = receive(parent, "data")
                print("TRANSFER", ftp.voidresp(), flush=True)
            finally:
                worker.join(timeout=0.25)
                if worker.is_alive():
                    worker.terminate()
                    worker.join()
        print("QUIT", ftp.quit(), flush=True)
    return listing


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host")
    parser.add_argument("--port", type=int, default=21)
    parser.add_argument("--user", default="anonymous")
    args = parser.parse_args()
    secret = "experiment@example.invalid" if args.user == "anonymous" else getpass.getpass("FTP password: ")
    try:
        listing = list_directory(args.host, args.port, args.user, secret)
    except ftplib.all_errors + (RuntimeError,) as error:
        parser.exit(1, f"FTP failed: {error}\n")
    print(f"LIST payload: {len(listing)} bytes")
    print(listing.decode("utf-8", errors="replace"), end="")
