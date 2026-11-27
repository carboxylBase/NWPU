import socket
import sys
from threading import Event, Thread

host = "127.0.0.1"
temperature = 25.0
stop = Event()


def report():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        while not stop.is_set():
            udp.sendto(f"sensor1 {temperature:g}".encode(), (host, 9001))
            stop.wait(1)


worker = Thread(target=report)
worker.start()
try:
    print("Reporting sensor1 at 25 C. Enter a new temperature, e.g. 35.")
    while True:
        value = input()
        try:
            temperature = float(value)
        except ValueError:
            print("Enter a number.")
except (EOFError, KeyboardInterrupt):
    pass
finally:
    stop.set()
    worker.join()
