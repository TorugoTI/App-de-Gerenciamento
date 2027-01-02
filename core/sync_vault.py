import base64
import json
import os
from datetime import datetime, timezone
import requests
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

def obter_codigo_sync(sessao) -> str | None:
    if sessao is None or getattr(sessao, "perfil", None) is None:
        return None
    perfil = sessao.perfil
    for attr in ("codigo_backup", "chave_backup", "codigo_usuario", "chave"):
        val = getattr(perfil, attr, None)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None

def obter_codigo_da_sessao(sessao) -> str | None:
    if sessao is None:
        return None
    perfil = getattr(sessao, "perfil", None)
    chave = getattr(perfil, "chave", None)
    if isinstance(chave, (bytes, bytearray)) and len(chave) > 0:
        # Usa a mesma chave de backup da conta em formato texto ASCII estável
        return base64.b64encode(bytes(chave)).decode("ascii")
    return None

def derivar_chave(codigo_usuario: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=150000,
    )
    return kdf.derive(codigo_usuario.encode("utf-8"))


def criptografar_payload(dados: dict, codigo_usuario: str) -> str:
    salt = os.urandom(16)
    iv = os.urandom(12)
    chave = derivar_chave(codigo_usuario, salt)
    texto = json.dumps(dados, ensure_ascii=False).encode("utf-8")
    ct = AESGCM(chave).encrypt(iv, texto, None)
    envelope = {
        "v": 1,
        "salt": base64.b64encode(salt).decode("ascii"),
        "iv": base64.b64encode(iv).decode("ascii"),
        "ct": base64.b64encode(ct).decode("ascii"),
    }
    return json.dumps(envelope)


def descriptografar_payload(envelope_json: str, codigo_usuario: str) -> dict:
    envelope = json.loads(envelope_json)
    salt = base64.b64decode(envelope["salt"])
    iv = base64.b64decode(envelope["iv"])
    ct = base64.b64decode(envelope["ct"])
    chave = derivar_chave(codigo_usuario, salt)
    texto = AESGCM(chave).decrypt(iv, ct, None).decode("utf-8")
    return json.loads(texto)


def _doc_url(uid: str, modulo: str) -> str:
    api_key = os.getenv("FIREBASE_API_KEY", "").strip()
    project_id = os.getenv("FIREBASE_PROJECT_ID", "").strip()
    ns = os.getenv("SYNC_NS") or os.getenv("EXPO_PUBLIC_SYNC_NS") or "state_vault"
    if not api_key or not project_id:
        raise RuntimeError("FIREBASE_API_KEY ou FIREBASE_PROJECT_ID não configurados.")
    doc_id = f"{uid}__{modulo}"
    return (
        f"https://firestore.googleapis.com/v1/projects/{project_id}"
        f"/databases/(default)/documents/{ns}/{doc_id}?key={api_key}"
    )


def enviar_estado_remoto(
    uid: str,
    modulo: str,
    dados: dict,
    codigo_usuario: str,
    id_token: str | None = None,
) -> None:
    envelope_str = criptografar_payload(dados, codigo_usuario.strip())
    headers = {"Content-Type": "application/json"}
    if id_token:
        headers["Authorization"] = f"Bearer {id_token}"

    body = {
        "fields": {
            "payload": {"stringValue": envelope_str},
            "atualizadoEm": {"stringValue": datetime.now(timezone.utc).isoformat()},
        }
    }
    url = (
        f"{_doc_url(uid, modulo)}"
        "&updateMask.fieldPaths=payload&updateMask.fieldPaths=atualizadoEm"
    )
    resp = requests.patch(url, headers=headers, json=body, timeout=15)
    resp.raise_for_status()


def buscar_estado_remoto(
    uid: str,
    modulo: str,
    codigo_usuario: str,
    id_token: str | None = None,
) -> dict | None:
    headers = {"Content-Type": "application/json"}
    if id_token:
        headers["Authorization"] = f"Bearer {id_token}"

    resp = requests.get(_doc_url(uid, modulo), headers=headers, timeout=15)
    if resp.status_code == 404:
        return None
    resp.raise_for_status()

    fields = resp.json().get("fields", {})
    envelope_str = fields.get("payload", {}).get("stringValue")
    if not envelope_str:
        return None
    return descriptografar_payload(envelope_str, codigo_usuario.strip())

import hashlib

def hash_espelho_modulo(uid: str, modulo: str) -> str:
    """Identificador determinístico (SHA-256) para espelho/sincronização sem expor chave."""
    digest = hashlib.sha256(f"{uid}:{modulo}".encode("utf-8")).hexdigest()
    return f"{uid}__{modulo}__{digest[:16]}"
