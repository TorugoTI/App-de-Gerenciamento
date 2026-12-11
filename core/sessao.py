"""Sessão do usuário logado e controle do backup automático por módulo."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from core.backup import ServicoBackup
from core.contas import PerfilUsuario, ServicoConta
from core.firebase_rest import FirebaseClient
from core.paths import pasta_conta


@dataclass
class Sessao:
    perfil: PerfilUsuario
    firebase: FirebaseClient
    contas: ServicoConta
    backup: ServicoBackup
    modulo_ativo: str = "petshop"

    @property
    def uid(self) -> str:
        return self.perfil.uid

    @property
    def email(self) -> str:
        return self.perfil.email


def _estado(uid: str, modulo: str = "petshop"):
    return pasta_conta(uid) / f"estado_{modulo}.json"


def ultimo_backup(uid: str, modulo: str = "petshop") -> datetime | None:
    try:
        return datetime.fromisoformat(json.loads(_estado(uid, modulo).read_text())["ultimo_backup"])
    except (OSError, ValueError, KeyError):
        return None


def marcar_backup_feito(uid: str, modulo: str = "petshop") -> None:
    _estado(uid, modulo).write_text(json.dumps({"ultimo_backup": datetime.now(timezone.utc).isoformat()}))


def backup_vencido(uid: str, modulo: str = "petshop", dias: int = 7) -> bool:
    ultimo = ultimo_backup(uid, modulo)
    return ultimo is None or datetime.now(timezone.utc) - ultimo > timedelta(days=dias)
