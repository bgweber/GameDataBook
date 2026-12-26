"""A fingerprint of the engine source that the match3 Python package is built from.

    python tools/engine_fingerprint.py engine

The tools image records it when it builds the package, and code/try_it.py
compares it with the engine in the repository, so a stale image says so
instead of failing with a missing argument somewhere in the simulator.
Line endings are normalized, so a Windows checkout matches its own build.
"""
import hashlib
import pathlib
import sys


def fingerprint(engine: pathlib.Path) -> str:
    files = sorted(
        [*engine.glob("core/src/**/*.rs"), *engine.glob("python/src/**/*.rs"),
         engine / "core" / "Cargo.toml", engine / "python" / "Cargo.toml"])
    h = hashlib.sha256()
    for f in files:
        h.update(f.relative_to(engine).as_posix().encode())
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


if __name__ == "__main__":
    print(fingerprint(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "engine")))
