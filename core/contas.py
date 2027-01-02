"""Cadastro com código de convite (plano simples ou multi-sistema), login e chaves."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from core import crypto, keystore
from core.config import MODULOS_DISPONIVEIS
from core.firebase_rest import ErroFirebase, FirebaseClient


class CodigoInvalido(Exception):
    pass


class SemLicenca(Exception):
    """Conta existe no Firebase mas não passou por um código de convite."""


class ChaveIndisponivel(Exception):
    def __init__(self, uid: str):
        self.uid = uid
        super().__init__("Chave de backup indisponível neste dispositivo.")


@dataclass
class PerfilUsuario:
    uid: str
    email: str
    modulo: str  # módulo principal/ativo
    chave: bytes
    modulos_habilitados: list[str] = field(default_factory=list)
    plano: str = "simples"  # "simples" (1 sistema) ou "multi" (2+ sistemas)
    max_sistemas: int = 1
    codigo_recuperacao_novo: str | None = None

    def __post_init__(self):
        if not self.modulos_habilitados:
            self.modulos_habilitados = [self.modulo]


def normalizar_codigo(codigo: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (codigo or "").upper())


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class ServicoConta:
    def __init__(self, fb: FirebaseClient):
        self.fb = fb

    def consultar_convite(self, codigo: str) -> dict:
        """Consulta os detalhes de um convite antes de finalizar o registro."""
        cod = normalizar_codigo(codigo)
        if len(cod) != 16:
            raise CodigoInvalido("Código de convite deve ter 16 caracteres.")
        conv = self.fb.doc_get(f"convites/{cod}", autenticado=False)
        if not conv or conv.get("usado") is not False:
            raise CodigoInvalido("Código inexistente ou já utilizado.")
        return conv

    def registrar(self, email: str, senha: str, codigo: str, modulos_escolhidos: list[str] | None = None) -> PerfilUsuario:
        cod = normalizar_codigo(codigo)
        if len(cod) != 16:
            raise CodigoInvalido("Código de convite inválido.")

        uid = self.fb.criar_conta(email, senha)
        try:
            conv = self.fb.doc_get(f"convites/{cod}")
            if not conv or conv.get("usado") is not False:
                raise CodigoInvalido("Código inexistente ou já utilizado.")

            plano = conv.get("plano", "simples")
            max_sistemas = int(conv.get("max_sistemas", 4 if plano == "multi" else 1))
            modulos_permitidos_conv = conv.get("modulos_permitidos") or list(MODULOS_DISPONIVEIS.keys())

            if modulos_escolhidos:
                selecionados = [m for m in modulos_escolhidos if m in modulos_permitidos_conv][:max_sistemas]
            else:
                mod_padrao = conv.get("modulo", "petshop")
                selecionados = [mod_padrao] if mod_padrao in MODULOS_DISPONIVEIS else ["petshop"]

            if not selecionados:
                selecionados = [conv.get("modulo", "petshop")]

            modulo_principal = selecionados[0]
            chave = crypto.gerar_chave()

            self.fb.commit([
                {"caminho": f"convites/{cod}", "so_campos": True, "existe": True,
                 "dados": {"usado": True, "usado_por": uid, "usado_em": _agora(), "email": email}},
                {"caminho": f"usuarios/{uid}", "existe": False,
                 "dados": {
                     "email": email,
                     "codigo": cod,
                     "modulo": modulo_principal,
                     "modulos_habilitados": selecionados,
                     "plano": plano,
                     "max_sistemas": max_sistemas,
                     "criado_em": _agora(),
                     "chave_embrulhada": crypto.embrulhar_chave(chave, senha),
                     "chave_check": crypto.verificador_chave(chave),
                 }},
            ])
        except ErroFirebase as e:
            self._desfazer_conta()
            if e.codigo == "PERMISSION_DENIED":
                raise CodigoInvalido("Código inexistente ou já utilizado.") from e
            raise
        except Exception:
            self._desfazer_conta()
            raise

        keystore.salvar_chave(uid, chave)
        return PerfilUsuario(
            uid=uid,
            email=email,
            modulo=modulo_principal,
            chave=chave,
            modulos_habilitados=selecionados,
            plano=plano,
            max_sistemas=max_sistemas,
            codigo_recuperacao_novo=crypto.chave_para_codigo(chave),
        )

    def _desfazer_conta(self) -> None:
        try:
            self.fb.excluir_conta_atual()
        except Exception:
            pass

    def entrar(self, email: str, senha: str) -> PerfilUsuario:
        uid = self.fb.entrar(email, senha)
        perfil = self.fb.doc_get(f"usuarios/{uid}")
        if perfil is None:
            self.fb.sair()
            raise SemLicenca("Esta conta não possui licença. Peça um código de convite ao administrador.")

        embrulho = perfil.get("chave_embrulhada")
        chave = keystore.obter_chave(uid)
        novo_codigo = None

        if chave is None:
            if embrulho:
                try:
                    chave = crypto.desembrulhar_chave(embrulho, senha)
                except crypto.ErroCripto as exc:
                    raise ChaveIndisponivel(uid) from exc
            else:
                chave = crypto.gerar_chave()
                novo_codigo = crypto.chave_para_codigo(chave)
                self._gravar_embrulho(uid, chave, senha)
            keystore.salvar_chave(uid, chave)
        else:
            self._sincronizar_embrulho(uid, chave, senha, embrulho, perfil.get("chave_check"))

        mod_principal = perfil.get("modulo", "petshop")
        habilitados = perfil.get("modulos_habilitados") or [mod_principal]
        if mod_principal not in habilitados:
            habilitados.insert(0, mod_principal)

        plano = perfil.get("plano", "multi" if len(habilitados) > 1 else "simples")
        max_sistemas = int(perfil.get("max_sistemas", len(habilitados)))

        return PerfilUsuario(
            uid=uid,
            email=email,
            modulo=mod_principal,
            chave=chave,
            modulos_habilitados=habilitados,
            plano=plano,
            max_sistemas=max_sistemas,
            codigo_recuperacao_novo=novo_codigo,
        )

    def adicionar_modulo_perfil(self, perfil: PerfilUsuario, novo_modulo: str, codigo_upgrade: str | None = None) -> list[str]:
        """Habilita outro sistema na conta se estiver dentro do limite do plano ou via código adicional."""
        if novo_modulo not in MODULOS_DISPONIVEIS:
            raise ValueError("Módulo inválido.")
        if novo_modulo in perfil.modulos_habilitados:
            return perfil.modulos_habilitados

        if len(perfil.modulos_habilitados) >= perfil.max_sistemas:
            if not codigo_upgrade:
                raise CodigoInvalido(
                    f"Seu plano ({perfil.plano}) permite até {perfil.max_sistemas} sistema(s). "
                    "Informe um código adicional ou adquira o plano Multi-Sistemas."
                )
            cod = normalizar_codigo(codigo_upgrade)
            conv = self.consultar_convite(cod)
            if conv.get("modulo") not in (novo_modulo, "multi"):
                raise CodigoInvalido("Este código não libera o sistema escolhido.")
            nova_lista = list(perfil.modulos_habilitados) + [novo_modulo]
            novo_max = max(perfil.max_sistemas, len(nova_lista))
            self.fb.commit([
                {"caminho": f"convites/{cod}", "so_campos": True, "existe": True,
                 "dados": {"usado": True, "usado_por": perfil.uid, "usado_em": _agora(), "email": perfil.email}},
                {"caminho": f"usuarios/{perfil.uid}", "so_campos": True, "existe": True,
                 "dados": {"modulos_habilitados": nova_lista, "plano": "multi", "max_sistemas": novo_max}},
            ])
            perfil.modulos_habilitados = nova_lista
            perfil.plano = "multi"
            perfil.max_sistemas = novo_max
            return nova_lista

        nova_lista = list(perfil.modulos_habilitados) + [novo_modulo]
        self.fb.doc_update(f"usuarios/{perfil.uid}", {"modulos_habilitados": nova_lista})
        perfil.modulos_habilitados = nova_lista
        return nova_lista

    def _gravar_embrulho(self, uid: str, chave: bytes, senha: str) -> None:
        self.fb.doc_update(f"usuarios/{uid}", {
            "chave_embrulhada": crypto.embrulhar_chave(chave, senha),
            "chave_check": crypto.verificador_chave(chave),
        })

    def _sincronizar_embrulho(self, uid, chave, senha, embrulho, check) -> None:
        try:
            if embrulho and crypto.desembrulhar_chave(embrulho, senha) == chave and check:
                return
        except crypto.ErroCripto:
            pass
        try:
            self._gravar_embrulho(uid, chave, senha)
        except ErroFirebase:
            pass

    def recuperar_chave(self, uid: str, codigo_ou_arquivo: str, senha: str) -> bytes:
        from pathlib import Path
        if Path(codigo_ou_arquivo).is_file():
            chave = crypto.importar_arquivo_recuperacao(codigo_ou_arquivo)
        else:
            chave = crypto.codigo_para_chave(codigo_ou_arquivo)
        perfil = self.fb.doc_get(f"usuarios/{uid}") or {}
        check = perfil.get("chave_check")
        if check and check != crypto.verificador_chave(chave):
            raise crypto.ErroCripto("Esta chave não pertence a esta conta.")
        keystore.salvar_chave(uid, chave)
        self._gravar_embrulho(uid, chave, senha)
        return chave

    def alterar_senha(self, email: str, atual: str, nova: str, uid: str, chave: bytes) -> None:
        self.fb.entrar(email, atual)
        self.fb.alterar_senha(nova)
        self._gravar_embrulho(uid, chave, nova)
