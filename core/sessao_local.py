from __future__ import annotations

import json
import os
from pathlib import Path
import keyring

SERVICE_NAME = "PetShopControl_Auth"


def _prefs_path() -> Path:
    base = Path(os.environ.get("APPDATA", Path.home())) / "PetShopControl"
    base.mkdir(parents=True, exist_ok=True)
    return base / "sessao.json"


def salvar_email_sessao(email: str, refresh_token: str | None = None, lembrar_sessao: bool = True) -> None:
    email_limpo = (email or "").strip().lower()
    if not email_limpo:
        return
    _prefs_path().write_text(
        json.dumps({"email": email_limpo, "manter_sessao": bool(lembrar_sessao and refresh_token)}, indent=2),
        encoding="utf-8",
    )
    if lembrar_sessao and refresh_token:
        try:
            keyring.set_password(SERVICE_NAME, email_limpo, refresh_token)
        except Exception:
            pass


def carregar_email_sessao() -> dict:
    path = _prefs_path()
    if not path.exists():
        return {"email": "", "manter_sessao": False, "refresh_token": None}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"email": "", "manter_sessao": False, "refresh_token": None}

    email = (data.get("email") or "").strip().lower()
    manter = bool(data.get("manter_sessao"))
    token = None
    if manter and email:
        try:
            token = keyring.get_password(SERVICE_NAME, email)
        except Exception:
            token = None
    return {"email": email, "manter_sessao": manter, "refresh_token": token}


def limpar_sessao_local(manter_email: bool = True) -> None:
    prefs = carregar_email_sessao()
    email = prefs.get("email") or ""
    if email:
        try:
            keyring.delete_password(SERVICE_NAME, email)
        except Exception:
            pass
    _prefs_path().write_text(
        json.dumps({"email": email if manter_email else "", "manter_sessao": False}, indent=2),
        encoding="utf-8",
    )