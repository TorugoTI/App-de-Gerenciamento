"""Cofre de chaves local do dispositivo."""
from __future__ import annotations

import base64
import logging
import os

from core.paths import pasta_conta

log = logging.getLogger(__name__)
SERVICO = "AppControleMulti"


def _keyring():
    if os.environ.get("PSC_KEYSTORE") == "arquivo":
        return None
    try:
        import keyring
        from keyring.backends import fail
        if isinstance(keyring.get_keyring(), fail.Keyring):
            return None
        return keyring
    except Exception:
        return None


def _arquivo(uid: str, nome: str = "chave.key"):
    return pasta_conta(uid) / nome


def salvar_chave(uid: str, chave: bytes) -> None:
    valor = base64.b64encode(chave).decode("ascii")
    kr = _keyring()
    if kr is not None:
        kr.set_password(SERVICO, f"dek:{uid}", valor)
        return
    destino = _arquivo(uid)
    destino.write_text(valor, encoding="ascii")
    try:
        os.chmod(destino, 0o600)
    except OSError:
        pass


def obter_chave(uid: str) -> bytes | None:
    kr = _keyring()
    valor = kr.get_password(SERVICO, f"dek:{uid}") if kr is not None else None
    if valor is None and _arquivo(uid).is_file():
        valor = _arquivo(uid).read_text(encoding="ascii").strip()
    if not valor:
        return None
    chave = base64.b64decode(valor)
    return chave if len(chave) == 32 else None


def obter_ou_criar_salt_anonimizacao(uid: str) -> bytes:
    """Segredo local do dispositivo usado para anonimização irreversível."""
    arq = _arquivo(uid, "anon_salt.key")
    if arq.is_file():
        raw = base64.b64decode(arq.read_text(encoding="ascii").strip())
        if len(raw) == 32:
            return raw
    salt = os.urandom(32)
    arq.write_text(base64.b64encode(salt).decode("ascii"), encoding="ascii")
    try:
        os.chmod(arq, 0o600)
    except OSError:
        pass
    return salt


def remover_chave(uid: str) -> None:
    kr = _keyring()
    if kr is not None:
        try:
            kr.delete_password(SERVICO, f"dek:{uid}")
        except Exception:
            pass
    arq = _arquivo(uid)
    if arq.is_file():
        arq.unlink()
