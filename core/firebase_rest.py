"""Cliente mínimo do Firebase (Auth + Firestore) via REST.

Roda no aplicativo do cliente SEM nenhuma credencial de administrador: tudo é
feito com o token do próprio usuário logado e limitado pelas regras do
Firestore (firebase/firestore.rules).
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import requests

from core.config import ConfigFirebase

_AUTH = "https://identitytoolkit.googleapis.com/v1"
_TOKEN = "https://securetoken.googleapis.com/v1/token"
_FS = "https://firestore.googleapis.com/v1"
_TIMEOUT = 25

_MENSAGENS = {
    "EMAIL_EXISTS": "Este e-mail já possui cadastro.",
    "INVALID_LOGIN_CREDENTIALS": "E-mail ou senha incorretos.",
    "INVALID_PASSWORD": "E-mail ou senha incorretos.",
    "EMAIL_NOT_FOUND": "E-mail ou senha incorretos.",
    "USER_DISABLED": "Esta conta foi desativada.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Muitas tentativas. Aguarde alguns minutos e tente de novo.",
    "WEAK_PASSWORD": "Senha muito fraca. Use pelo menos 8 caracteres.",
    "INVALID_EMAIL": "E-mail inválido.",
    "OPERATION_NOT_ALLOWED": "Operação não permitida pelo Firebase.",
    "CREDENTIAL_TOO_OLD_LOGIN_AGAIN": "Faça login novamente para continuar.",
    "TOKEN_EXPIRED": "Sessão expirada. Faça login novamente.",
}


class ErroFirebase(Exception):
    def __init__(self, codigo: str, mensagem: str | None = None, http: int = 0):
        self.codigo = codigo
        self.http = http
        super().__init__(mensagem or _MENSAGENS.get(codigo.split(" ")[0], f"Erro do Firebase ({codigo})."))


class SemConexao(ErroFirebase):
    def __init__(self):
        super().__init__("OFFLINE", "Sem conexão com a internet ou servidor indisponível.")


# --------------------------------------------------- valores do Firestore
def _enc(v: Any) -> dict:
    if v is None:
        return {"nullValue": None}
    if isinstance(v, bool):
        return {"booleanValue": v}
    if isinstance(v, int):
        return {"integerValue": str(v)}
    if isinstance(v, float):
        return {"doubleValue": v}
    if isinstance(v, datetime):
        return {"timestampValue": v.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")}
    if isinstance(v, str):
        return {"stringValue": v}
    if isinstance(v, dict):
        return {"mapValue": {"fields": {k: _enc(x) for k, x in v.items()}}}
    if isinstance(v, (list, tuple)):
        return {"arrayValue": {"values": [_enc(x) for x in v]}}
    raise TypeError(f"Tipo não suportado: {type(v)}")


def _dec(v: dict) -> Any:
    (tipo, valor), = v.items()
    if tipo == "nullValue":
        return None
    if tipo == "integerValue":
        return int(valor)
    if tipo == "mapValue":
        return {k: _dec(x) for k, x in valor.get("fields", {}).items()}
    if tipo == "arrayValue":
        return [_dec(x) for x in valor.get("values", [])]
    return valor  # string, boolean, double, timestamp (texto ISO)


def codificar_campos(d: dict) -> dict:
    return {k: _enc(v) for k, v in d.items()}


def decodificar_doc(doc: dict) -> dict:
    return {k: _dec(v) for k, v in doc.get("fields", {}).items()}


class FirebaseClient:
    def __init__(self, cfg: ConfigFirebase, sessao: requests.Session | None = None):
        self.cfg = cfg
        self.http = sessao or requests.Session()
        self.uid: str | None = None
        self.email: str | None = None
        self._id_token: str | None = None
        self._refresh: str | None = None
        self._expira = 0.0

    # ------------------------------------------------------------ infra
    def _req(self, metodo: str, url: str, **kw) -> dict:
        try:
            r = self.http.request(metodo, url, timeout=_TIMEOUT, **kw)
        except requests.RequestException as exc:
            raise SemConexao() from exc
        if r.status_code == 204:
            return {}
        try:
            corpo = r.json() if r.content else {}
        except ValueError:
            corpo = {}
        if r.status_code >= 400:
            err = corpo.get("error", {}) if isinstance(corpo, dict) else {}
            msg = err.get("message", f"HTTP {r.status_code}")
            if r.status_code == 403 and "status" in err:
                raise ErroFirebase("PERMISSION_DENIED", "Acesso negado pelo servidor.", 403)
            if r.status_code == 404:
                raise ErroFirebase("NOT_FOUND", "Não encontrado.", 404)
            raise ErroFirebase(msg, http=r.status_code)
        return corpo

    def _auth(self, endpoint: str, corpo: dict) -> dict:
        return self._req("POST", f"{_AUTH}/{endpoint}", params={"key": self.cfg.api_key}, json=corpo)

    def _guardar_sessao(self, d: dict) -> None:
        self._id_token = d.get("idToken") or d.get("id_token")
        self._refresh = d.get("refreshToken") or d.get("refresh_token")
        self.uid = d.get("localId") or d.get("user_id") or self.uid
        self._expira = time.time() + int(d.get("expiresIn") or d.get("expires_in") or 3600)

    def _token(self) -> str:
        if not self._id_token:
            raise ErroFirebase("TOKEN_EXPIRED")
        if time.time() > self._expira - 60 and self._refresh:
            d = self._req("POST", _TOKEN, params={"key": self.cfg.api_key},
                          data={"grant_type": "refresh_token", "refresh_token": self._refresh})
            self._guardar_sessao(d)
        return self._id_token

    # ------------------------------------------------------------- auth
    def entrar(self, email: str, senha: str) -> str:
        d = self._auth("accounts:signInWithPassword",
                       {"email": email, "password": senha, "returnSecureToken": True})
        self.email = email
        self._guardar_sessao(d)
        return self.uid  # type: ignore[return-value]

    def criar_conta(self, email: str, senha: str) -> str:
        d = self._auth("accounts:signUp", {"email": email, "password": senha, "returnSecureToken": True})
        self.email = email
        self._guardar_sessao(d)
        return self.uid  # type: ignore[return-value]

    def enviar_reset_senha(self, email: str) -> None:
        self._auth("accounts:sendOobCode", {"requestType": "PASSWORD_RESET", "email": email})

    def alterar_senha(self, nova: str) -> None:
        d = self._auth("accounts:update", {"idToken": self._token(), "password": nova, "returnSecureToken": True})
        self._guardar_sessao(d)

    def excluir_conta_atual(self) -> None:
        self._auth("accounts:delete", {"idToken": self._token()})
        self.sair()

    def sair(self) -> None:
        self.uid = self.email = self._id_token = self._refresh = None
        self._expira = 0.0

    @property
    def logado(self) -> bool:
        return bool(self._id_token)

    # -------------------------------------------------------- firestore
    def _base(self) -> str:
        return f"{_FS}/projects/{self.cfg.project_id}/databases/(default)/documents"

    def _fs(self, metodo: str, caminho: str, autenticado: bool = True, **kw) -> dict:
        headers = {"Authorization": f"Bearer {self._token()}"} if autenticado else {}
        params = kw.pop("params", None) or {}
        params = list(params.items()) if isinstance(params, dict) else list(params)
        params.append(("key", self.cfg.api_key))
        return self._req(metodo, f"{self._base()}{caminho}", headers=headers, params=params, **kw)

    def doc_get(self, caminho: str, autenticado: bool = True) -> dict | None:
        try:
            return decodificar_doc(self._fs("GET", f"/{caminho}", autenticado))
        except ErroFirebase as e:
            if e.http == 404 or e.codigo == "NOT_FOUND":
                return None
            raise

    def doc_set(self, caminho: str, dados: dict) -> None:
        self._fs("PATCH", f"/{caminho}", json={"fields": codificar_campos(dados)})

    def doc_update(self, caminho: str, dados: dict) -> None:
        """Atualiza só os campos informados (mantém os demais)."""
        params = [("updateMask.fieldPaths", k) for k in dados]
        params.append(("currentDocument.exists", "true"))
        self._fs("PATCH", f"/{caminho}", params=params, json={"fields": codificar_campos(dados)})

    def doc_delete(self, caminho: str) -> None:
        try:
            self._fs("DELETE", f"/{caminho}")
        except ErroFirebase as e:
            if e.http != 404:
                raise

    def doc_list(self, colecao: str) -> list[tuple[str, dict]]:
        saida: list[tuple[str, dict]] = []
        token_pagina = None
        while True:
            params = {"pageSize": 100}
            if token_pagina:
                params["pageToken"] = token_pagina
            d = self._fs("GET", f"/{colecao}", params=params)
            for doc in d.get("documents", []):
                saida.append((doc["name"].rsplit("/", 1)[-1], decodificar_doc(doc)))
            token_pagina = d.get("nextPageToken")
            if not token_pagina:
                return saida

    def commit(self, escritas: list[dict]) -> None:
        """Grava vários documentos de forma atômica.

        Cada item: {"caminho", "dados", "so_campos": bool, "existe": True|False|None}
        """
        prefixo = f"projects/{self.cfg.project_id}/databases/(default)/documents/"
        writes = []
        for e in escritas:
            w: dict[str, Any] = {"update": {"name": prefixo + e["caminho"], "fields": codificar_campos(e["dados"])}}
            if e.get("so_campos"):
                w["updateMask"] = {"fieldPaths": list(e["dados"])}
            if e.get("existe") is not None:
                w["currentDocument"] = {"exists": e["existe"]}
            writes.append(w)
        self._fs("POST", ":commit", json={"writes": writes})


def agora_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
