import hashlib
import sys
import time
from pathlib import Path
from ethernet import Capture, parse, show

def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "received.bin")
    if path.exists():
        raise ValueError("Output already exists. Choose another output filename.")
    capture = Capture()
    chunks = {}
    expected = None
    last = None
    print("Waiting for file frames. Ctrl+C to stop.")
    try:
        while True:
            frame = capture.receive()
            if last is not None and time.monotonic() - last > 15:
                raise RuntimeError(f"Transfer incomplete: {len(chunks)}/{expected} frames. Restart both programs.")
            if frame is None:
                continue
            try:
                result = parse(frame)
            except ValueError as error:
                print("Rejected:", error)
                continue
            if result is None:
                continue
            sequence, total, data = result
            if expected is not None and expected != total:
                raise RuntimeError("Conflicting transfer. Use one sender at a time.")
            expected = total
            last = time.monotonic()
            chunks[sequence] = data
            show(frame)
            if len(chunks) == total:
                output = b"".join(chunks[i] for i in range(total))
                with path.open("xb") as file:
                    file.write(output)
                print(f"Saved {path}: {len(output)} bytes")
                print("SHA256", hashlib.sha256(output).hexdigest())
                return
    finally:
        capture.close()

if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyboardInterrupt) as error:
        print("Stopped:", error)
        sys.exit(1)
