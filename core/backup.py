"""Backup criptografado por módulo na nuvem.

- Os dados bancários (tokens/conexões) nunca são enviados ao backup.
- Módulos clínicos (psicanalise, pilates) são anonimizados antes da cifragem.
- Cada módulo possui sua própria trilha de backups (backups/{uid}/modulos/{modulo}/versoes).
"""
from __future__ import annotations

import base64
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone

from core import crypto, keystore
from core.firebase_rest import FirebaseClient

TAMANHO_PARTE = 600_000
MANTER_VERSOES = 5


class BackupInvalido(Exception):
    pass


@dataclass
class InfoBackup:
    id: str
    criado_em: str
    tamanho: int
    versao_app: str
    modulo: str = "petshop"

    @property
    def rotulo(self) -> str:
        try:
            dt = datetime.strptime(self.criado_em, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            data = dt.astimezone().strftime("%d/%m/%Y %H:%M")
        except ValueError:
            data = self.criado_em
        return f"[{self.modulo.upper()}] {data}  ({self.tamanho / 1024:.0f} KB)  [{self.id}]"


class ServicoBackup:
    def __init__(self, fb: FirebaseClient, uid: str, chave: bytes, versao_app: str, modulo: str = "petshop"):
        self.fb = fb
        self.uid = uid
        self.chave = chave
        self.versao_app = versao_app
        self.modulo = modulo

    @property
    def _raiz(self) -> str:
        return f"backups/{self.uid}/modulos/{self.modulo}/versoes"

    def preparar(self, dados_db: bytes) -> bytes:
        salt_local = keystore.obter_ou_criar_salt_anonimizacao(self.uid)
        sanitizado = crypto.anonimizar_snapshot_sqlite(dados_db, self.modulo, segredo_local=salt_local)
        aad = f"{self.uid}:{self.modulo}".encode("utf-8")
        return crypto.criptografar(self.chave, sanitizado, aad=aad)

    def enviar_preparado(self, blob: bytes) -> str:
        vid = "v" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        partes = [blob[i:i + TAMANHO_PARTE] for i in range(0, len(blob), TAMANHO_PARTE)] or [b""]
        for n, parte in enumerate(partes):
            self.fb.doc_set(f"{self._raiz}/{vid}/partes/{n}",
                            {"dados": base64.b64encode(parte).decode("ascii")})
        self.fb.doc_set(f"{self._raiz}/{vid}", {
            "criado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tamanho": len(blob),
            "partes": len(partes),
            "sha256": hashlib.sha256(blob).hexdigest(),
            "versao_app": self.versao_app,
            "modulo": self.modulo,
        })
        self._rotacionar()
        return vid

    def enviar(self, dados_db: bytes) -> str:
        return self.enviar_preparado(self.preparar(dados_db))

    def listar(self) -> list[InfoBackup]:
        itens = [
            InfoBackup(i, d.get("criado_em", ""), int(d.get("tamanho", 0)), d.get("versao_app", ""), d.get("modulo", self.modulo))
            for i, d in self.fb.doc_list(self._raiz) if "partes" in d
        ]
        return sorted(itens, key=lambda b: (b.criado_em, b.id), reverse=True)

    def baixar(self, vid: str) -> bytes:
        meta = self.fb.doc_get(f"{self._raiz}/{vid}")
        if not meta:
            raise BackupInvalido("Backup não encontrado.")
        blob = b""
        for n in range(int(meta["partes"])):
            parte = self.fb.doc_get(f"{self._raiz}/{vid}/partes/{n}")
            if parte is None:
                raise BackupInvalido("Backup incompleto na nuvem.")
            blob += base64.b64decode(parte["dados"])
        if hashlib.sha256(blob).hexdigest() != meta.get("sha256"):
            raise BackupInvalido("Backup corrompido (checksum não confere).")
        aad = f"{self.uid}:{self.modulo}".encode("utf-8")
        return crypto.descriptografar(self.chave, blob, aad=aad)

    def _rotacionar(self) -> None:
        for b in self.listar()[MANTER_VERSOES:]:
            meta = self.fb.doc_get(f"{self._raiz}/{b.id}") or {}
            self.fb.doc_delete(f"{self._raiz}/{b.id}")
            for n in range(int(meta.get("partes", 0))):
                self.fb.doc_delete(f"{self._raiz}/{b.id}/partes/{n}")
