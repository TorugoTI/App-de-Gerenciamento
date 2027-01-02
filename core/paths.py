"""Caminhos do aplicativo.

Os dados ficam salvos localmente no dispositivo do cliente (SQLite), isolados por
conta (uid) e por módulo (sistema). Assim o mesmo cliente pode ter vários
sistemas sem misturar nem perder dados ao alternar entre eles.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

NOME_APP = "AppControleMulti"


def raiz_recursos() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def pasta_dados() -> Path:
    sobrescrita = os.environ.get("PSC_DATA_DIR")
    if sobrescrita:
        base = Path(sobrescrita)
    elif sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / NOME_APP
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / NOME_APP
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / NOME_APP
    base.mkdir(parents=True, exist_ok=True)
    return base


def _id_seguro(valor: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", valor or ""):
        raise ValueError(f"Identificador inválido: {valor}")
    return valor


def pasta_conta(uid: str) -> Path:
    p = pasta_dados() / "contas" / _id_seguro(uid)
    p.mkdir(parents=True, exist_ok=True)
    return p


def caminho_banco(uid: str, modulo: str = "petshop") -> Path:
    mod = _id_seguro(modulo)
    return pasta_conta(uid) / f"dados_{mod}.db"


def pasta_comprovantes(uid: str, modulo: str = "psicanalise") -> Path:
    p = pasta_conta(uid) / f"comprovantes_{_id_seguro(modulo)}"
    p.mkdir(parents=True, exist_ok=True)
    return p


def pasta_backups_locais(uid: str) -> Path:
    p = pasta_conta(uid) / "backups"
    p.mkdir(parents=True, exist_ok=True)
    return p


def bancos_legados() -> list[Path]:
    candidatos = [raiz_recursos() / "data" / "petshop.db", raiz_recursos() / "petshop.db"]
    if getattr(sys, "frozen", False):
        candidatos.insert(0, Path(sys.executable).parent / "petshop.db")
    return [c for c in candidatos if c.is_file()]
