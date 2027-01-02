"""Cliente Firestore/Auth em memória para os testes."""
from __future__ import annotations

import copy
import hashlib

from core.firebase_rest import ErroFirebase


class FakeFirebase:
    def __init__(self):
        self.contas: dict[str, dict] = {}
        self.docs: dict[str, dict] = {}
        self.uid_atual: str | None = None
        self.token: str | None = None

    def criar_conta(self, email: str, senha: str) -> str:
        if email in self.contas:
            raise ErroFirebase("EMAIL_EXISTS")
        uid = "uid_" + hashlib.sha1(email.encode()).hexdigest()[:12]
        self.contas[email] = {"uid": uid, "senha": senha}
        self.uid_atual = uid
        self.token = "tok_" + uid
        return uid

    def entrar(self, email: str, senha: str) -> str:
        c = self.contas.get(email)
        if not c or c["senha"] != senha:
            raise ErroFirebase("INVALID_LOGIN_CREDENTIALS")
        self.uid_atual = c["uid"]
        self.token = "tok_" + c["uid"]
        return c["uid"]

    def alterar_senha(self, nova: str) -> None:
        for c in self.contas.values():
            if c["uid"] == self.uid_atual:
                c["senha"] = nova

    def enviar_redefinicao_senha(self, email: str) -> None:
        pass

    def excluir_conta_atual(self) -> None:
        self.contas = {e: c for e, c in self.contas.items() if c["uid"] != self.uid_atual}
        self.sair()

    def sair(self) -> None:
        self.uid_atual = None
        self.token = None

    def doc_get(self, caminho: str):
        d = self.docs.get(caminho)
        return copy.deepcopy(d) if d is not None else None

    def doc_set(self, caminho: str, dados: dict) -> None:
        self.docs[caminho] = copy.deepcopy(dados)

    def doc_update(self, caminho: str, dados: dict) -> None:
        if caminho not in self.docs:
            raise ErroFirebase("NOT_FOUND")
        self.docs[caminho].update(copy.deepcopy(dados))

    def doc_delete(self, caminho: str) -> None:
        self.docs.pop(caminho, None)

    def doc_list(self, colecao: str) -> list[tuple[str, dict]]:
        prefixo = colecao.rstrip("/") + "/"
        res = []
        for k, v in self.docs.items():
            if k.startswith(prefixo) and "/" not in k[len(prefixo):]:
                res.append((k[len(prefixo):], copy.deepcopy(v)))
        return res

    def commit(self, operacoes: list[dict]) -> None:
        for op in operacoes:
            c = op["caminho"]
            existe = c in self.docs
            if op.get("existe") is True and not existe:
                raise ErroFirebase("NOT_FOUND")
            if op.get("existe") is False and existe:
                raise ErroFirebase("ALREADY_EXISTS")
            if c.startswith("convites/"):
                if not existe or self.docs[c].get("usado") is not False:
                    raise ErroFirebase("PERMISSION_DENIED")
            if op.get("so_campos"):
                self.docs[c].update(copy.deepcopy(op["dados"]))
            else:
                self.docs[c] = copy.deepcopy(op["dados"])
