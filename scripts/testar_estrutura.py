"""Compare files against the exact pre-migration baseline checkout."""
import hashlib
import json
from pathlib import Path
import tempfile
from preparar_workspace import prepare
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "baseline"
NEW = ROOT / "programa"

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def mapped(rel):
    parts = rel.parts
    old, tail = parts[0], parts[1:]
    if old == "APP_V3":
        return NEW.joinpath("interface", *tail)
    if old == "CONFIG":
        return NEW.joinpath("config", *tail)
    if old in ("MCR_V4", "MCR_V6", "_COMUM"):
        return NEW.joinpath("motores", old, *tail)
    if old == "ferramentas":
        return NEW.joinpath(old, *tail)
    return NEW.joinpath("pesquisas", *parts)

def main():
    assert {p.name for p in NEW.iterdir()} == {"interface","config","motores","ferramentas","pesquisas"}
    changes = {"ferramentas/mega_cruzamentos_temporais.py", "APP_V3/montar_dobro.py"}
    original = [p for p in (BASE / "programa").rglob("*") if p.is_file()]
    for file in original:
        rel = file.relative_to(BASE / "programa")
        dest = mapped(rel)
        assert dest.is_file(), str(rel)
        if rel.as_posix() not in changes:
            assert digest(dest) == digest(file), str(rel)
    for file in (BASE / "experiencias_externas").rglob("*"):
        if file.is_file():
            assert digest(file) == digest(NEW / "pesquisas" / "experiencias_externas" / file.relative_to(BASE / "experiencias_externas"))
    info = json.loads((ROOT / "release.json").read_text(encoding="utf-8-sig"))
    installer = ROOT / info["artifact"]
    assert installer.is_file() and installer.stat().st_size == info["bytes"]
    assert digest(installer) == info["sha256"]
    with installer.open("rb") as f:
        assert f.read(2) == b"MZ"
    # Existing binary contains the same interface assets: only excluded Python scripts changed.
    for file in (BASE / "programa/APP_V3").rglob("*"):
        if file.is_file() and file.suffix != ".py":
            assert digest(file) == digest(NEW / "interface" / file.relative_to(BASE / "programa/APP_V3"))
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "legado"
        prepare(ROOT, target)
        for file in original:
            rel = file.relative_to(BASE / "programa")
            assert digest(target / rel) == digest(mapped(rel))
        try:
            prepare(ROOT, target)
        except ValueError:
            pass
        else:
            raise AssertionError("Existing workspace overwrite accepted")
    print(f"{len(original)} arquivos anteriores localizados; somente dois scripts de caminhos adaptados. Instalador MZ e SHA-256 verificados.")

if __name__ == "__main__":
    main()
