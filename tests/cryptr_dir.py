#!/usr/bin/env python3
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

DIRECTORY = "/tmp/cryptr-data"


def encrypt_file(cryptr, path):
    try:
        subprocess.run([cryptr, "encrypt", path],
            check=True,
            stdin=subprocess.DEVNULL,
            env={**os.environ, "CRYPTR_PASSWORD": "randomness"},
        )
    except subprocess.CalledProcessError as error:
        print(f"Failed {path!r} (exit {error.returncode})", file=sys.stderr)
        return False
    except OSError as error:
        print(f"Failed {path!r}: {error}", file=sys.stderr)
        return False
    return True


def main():
    try:
        with os.scandir(DIRECTORY) as entries:
            files = [
                entry.path
                for entry in entries
                if entry.is_file(follow_symlinks=False)
                and not entry.name.lower().endswith(".aes")
            ]
    except OSError as error:
        print(f"Cannot scan {DIRECTORY}: {error}", file=sys.stderr)
        return 1

    if not files:
        print(f"No regular files found in {DIRECTORY}.")
        return 0

    cryptr = shutil.which("cryptr")
    if cryptr is None:
        print("Could not find cryptr on PATH.", file=sys.stderr)
        return 1

    cpu_count = getattr(os, "process_cpu_count", os.cpu_count)() or 1
    workers = min(cpu_count, len(files))
    print(f"Encrypting {len(files)} file(s) with up to {workers} concurrent processes.", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        try:
            results = pool.map(lambda path: encrypt_file(cryptr, path), files)
            succeeded = sum(results)
        except KeyboardInterrupt:
            pool.shutdown(cancel_futures=True)
            print("Interrupted.", file=sys.stderr)
            return 130

    failed = len(files) - succeeded
    print(f"Encrypted {succeeded} file(s), {failed} failed.")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())

