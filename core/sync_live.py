"""Ponte global de sincronização imediata para o .exe (sem depender de backup)."""
from __future__ import annotations

from typing import Any

from core import sync_items

_SESSAO_ATIVA: dict[str, Any] = {
    "fb": None,
    "uid": None,
    "modulo": "petshop",
}


def configurar_sync_ativo(fb, uid: str, modulo: str = "petshop") -> None:
    _SESSAO_ATIVA["fb"] = fb
    _SESSAO_ATIVA["uid"] = uid
    _SESSAO_ATIVA["modulo"] = modulo


def limpar_sync_ativo() -> None:
    _SESSAO_ATIVA["fb"] = None
    _SESSAO_ATIVA["uid"] = None


def notificar_registro_salvo(
    modulo: str,
    tipo: str,
    item_id: str | int,
    *,
    cliente: str = "",
    pet: str = "",
    servico: str = "",
    data: str = "",
    hora: str = "",
    valor: float = 0.0,
    pagamento: str = "",
    status: str = "pendente",
    aba: str = "agenda",
    extra: dict[str, Any] | None = None,
) -> None:
    fb = _SESSAO_ATIVA.get("fb")
    uid = _SESSAO_ATIVA.get("uid")
    if not fb or not uid:
        return
    sync_items.publicar_em_background(
        fb,
        uid,
        modulo or _SESSAO_ATIVA.get("modulo") or "petshop",
        item_id,
        tipo=tipo,
        cliente=cliente,
        pet=pet,
        servico=servico,
        data=data,
        hora=hora,
        valor=valor,
        pagamento=pagamento,
        status=status,
        aba=aba,
        excluido=False,
        extra=extra,
    )


def notificar_registro_excluido(modulo: str, tipo: str, item_id: str | int) -> None:
    fb = _SESSAO_ATIVA.get("fb")
    uid = _SESSAO_ATIVA.get("uid")
    if not fb or not uid:
        return
    sync_items.excluir_em_background(
        fb,
        uid,
        modulo or _SESSAO_ATIVA.get("modulo") or "petshop",
        item_id,
        tipo=tipo,
    )
