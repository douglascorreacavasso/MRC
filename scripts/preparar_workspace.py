"""Prepare a private, independent copy for legacy relative paths.

This is a maintenance tool, not the installer. No experiment is executed.
The original research files remain in programa/pesquisas. A workspace is
optional and belongs outside the repository; never publish it by default.
"""
import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXED = {"interface": "APP_V3", "config": "CONFIG", "ferramentas": "ferramentas"}

def prepare(root, destination):
    root = Path(root).resolve()
    source = root / "programa"
    target = Path(destination).resolve()
    if target == root or root in target.parents or target in root.parents:
        raise ValueError("Escolha uma pasta de trabalho separada do repositório.")
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise ValueError("Destino deve estar vazio ou não existir.")
    items = [(source / k, v) for k, v in FIXED.items()]
    for group in ("motores", "pesquisas"):
        items.extend((p, p.name) for p in sorted((source / group).iterdir()) if p.is_dir())
    names = [name.casefold() for _, name in items]
    if len(names) != len(set(names)):
        raise ValueError("Colisão entre nomes legados.")
    if any(not p.is_dir() or p.is_symlink() for p, _ in items):
        raise ValueError("Estrutura de origem inválida.")
    if any(q.is_symlink() for p, _ in items for q in p.rglob("*")):
        raise ValueError("Links simbólicos não são copiados automaticamente.")
    target.mkdir(parents=True, exist_ok=True)
    for path, name in items:
        shutil.copytree(path, target / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return names

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--destino", required=True, type=Path)
    args = p.parse_args()
    names = prepare(ROOT, args.destino)
    print(f"Workspace independente preparado: {len(names)} pastas. Nenhum motor executado.")

if __name__ == "__main__":
    main()
