import hashlib
import sys
import time
from pathlib import Path
from ethernet import Capture, CHUNK, build, show

def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else input("File to send: ").strip('"'))
    data = path.read_bytes()
    total = max(1, (len(data) + CHUNK - 1) // CHUNK)
    capture = Capture()
    try:
        input("Start receiver first, then press Enter to send.")
        for sequence in range(total):
            frame = build(data[sequence * CHUNK:(sequence + 1) * CHUNK], sequence, total)
            show(frame)
            capture.send(frame)
            time.sleep(0.01)
        print(f"Sent {len(data)} bytes, {total} frames")
        print("SHA256", hashlib.sha256(data).hexdigest())
    finally:
        capture.close()

if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyboardInterrupt) as error:
        print("Stopped:", error)
        sys.exit(1)
