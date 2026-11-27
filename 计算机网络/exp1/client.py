import socket
import sys
from threading import Thread

host = "127.0.0.1"

def receive(conn):
    with conn.makefile("r", encoding="utf-8") as messages:
        for message in messages:
            print(message.rstrip(), flush=True)


with socket.create_connection((host, 9000)) as conn:
    worker = Thread(target=receive, args=(conn,))
    worker.start()
    try:
        print("Commands: list | get sensor1 | fan sensor1 on/off")
        while True:
            conn.sendall((input() + "\n").encode())
    except (EOFError, KeyboardInterrupt, OSError):
        pass
    finally:
        try:
            conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        worker.join()

