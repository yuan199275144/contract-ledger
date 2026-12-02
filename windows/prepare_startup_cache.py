"""Build the desktop server's import cache with the interpreter we actually ship."""
import os
import sys
from pathlib import Path


def startup_sources():
    import uvicorn

    os.environ["CONTRACT_LEDGER_DESKTOP_TOKEN"] = "build-only"
    # Load the desktop application and its HTTP protocol without opening a
    # socket or starting the application's database lifespan.
    uvicorn.Config("main:app", host="127.0.0.1", access_log=False, log_level="warning").load()
    return {Path(module.__file__) for module in sys.modules.copy().values() if getattr(module, "__file__", None)}


def prepare_cache(output):
    paths = startup_sources()
    import py_compile
    import tempfile
    import zipfile

    runtime = Path(sys.executable).resolve().parent
    stdlib = runtime / f"python{sys.version_info.major}{sys.version_info.minor}.zip"
    members = {
        path.relative_to(stdlib).with_suffix(".py").as_posix()
        for path in paths if path.is_relative_to(stdlib) and path.suffix in {".py", ".pyc"}
    }
    # Windows keeps the running interpreter's archive open. The build script
    # installs the completed copy after this process has exited.
    with (
        tempfile.TemporaryDirectory() as scratch,
        zipfile.ZipFile(stdlib) as original,
        zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as rebuilt
    ):
        source = Path(scratch) / "source.py"
        compiled = Path(scratch) / "module.pyc"
        entries = set(original.namelist())
        for entry in original.infolist():
            name = entry.filename
            if name.endswith(".pyc") and name[:-1] in entries:
                continue  # Regenerate packaged caches when rebuilding an existing payload.
            data = original.read(entry)
            rebuilt.writestr(entry, data)
            if name in members:
                source.write_bytes(data)
                # Both representations ship in the same immutable zip.
                py_compile.compile(str(source), str(compiled), f"{stdlib.name}/{name}", doraise=True,
                                   invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
                bytecode_entry = zipfile.ZipInfo(name + "c", date_time=entry.date_time)
                rebuilt.writestr(bytecode_entry, compiled.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)

    for path in sorted(paths):
        if path.suffix == ".py" and path.is_relative_to(runtime.parent) and path.is_file():
            py_compile.compile(str(path), dfile=path.relative_to(runtime.parent).as_posix(), doraise=True,
                               invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)


if __name__ == "__main__":
    prepare_cache(Path(sys.argv[1]))
