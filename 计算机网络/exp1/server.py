import socket
from threading import Lock, Thread

devices = {}
clients = set()
lock = Lock()


def send(conn, message):
    conn.sendall((message + "\n").encode())


def receive_sensor(udp):
    while True:
        packet, _ = udp.recvfrom(1024)
        try:
            device, value = packet.decode().split()
            temperature = float(value)
        except ValueError:
            continue

        with lock:
            previous, fan = devices.get(device, (0, "off"))
            devices[device] = (temperature, fan)
            print(f"UDP {device}: {temperature:g} C", flush=True)
            if previous <= 30 < temperature:
                for conn in list(clients):
                    try:
                        send(conn, f"ALERT {device}: {temperature:g} C > 30 C")
                    except OSError:
                        clients.discard(conn)


def reply(command):
    match command.split():
        case ["list"]:
            return "Devices: " + (", ".join(sorted(devices)) or "(none)")
        case ["get", device] if device in devices:
            temperature, fan = devices[device]
            return f"{device}: {temperature:g} C, fan {fan}"
        case ["fan", device, state] if device in devices and state in ("on", "off"):
            devices[device] = (devices[device][0], state)
            return f"OK {device}: fan {state}"
        case _:
            return "ERROR: unknown device or invalid command"


def serve(conn):
    try:
        with conn, conn.makefile("r", encoding="utf-8") as requests:
            with lock:
                clients.add(conn)
            for command in requests:
                with lock:
                    print(f"TCP {command.strip()}", flush=True)
                    send(conn, reply(command))
    except (OSError, UnicodeError):
        pass
    finally:
        with lock:
            clients.discard(conn)


with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp, socket.socket() as tcp:
    udp.bind(("0.0.0.0", 9001))
    tcp.bind(("0.0.0.0", 9000))
    tcp.listen()
    print("Listening on TCP 9000 and UDP 9001", flush=True)
    Thread(target=receive_sensor, args=(udp,), daemon=True).start()
    while True:
        conn, _ = tcp.accept()
        Thread(target=serve, args=(conn,), daemon=True).start()
