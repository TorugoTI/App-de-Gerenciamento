"""Sincronização automática em tempo real (via de mão dupla sem depender de backup manual).

Envia e lê registros individuais em:
    sync_items/{uid}/modulos/{modulo}/itens/{itemId}
"""
from __future__ import annotations

import threading
from datetime import datetime, timezone
from typing import Any

_CHAVES_SENSIVEIS = ("token", "senha", "secret", "hash_comprovante")


def _agora_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _raiz(uid: str, modulo: str) -> str:
    return f"sync_items/{uid}/modulos/{modulo}/itens"


def _doc_id(tipo: str, item_id: str | int) -> str:
    raw = str(item_id)
    prefixo = f"{tipo}_"
    return raw if raw.startswith(prefixo) else f"{prefixo}{raw}"


def _sanitizar_extra(extra: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(extra, dict):
        return {}
    limpo: dict[str, Any] = {}
    for k, v in extra.items():
        if v is None:
            continue
        if any(seg in str(k).lower() for seg in _CHAVES_SENSIVEIS):
            continue
        if isinstance(v, (str, int, float, bool)):
            limpo[str(k)] = v
        elif isinstance(v, (list, dict)):
            limpo[str(k)] = v
        else:
            limpo[str(k)] = str(v)
    return limpo


def publicar_item(
    fb,
    uid: str,
    modulo: str,
    item_id: str | int,
    *,
    tipo: str = "atendimento",
    cliente: str = "",
    pet: str = "",
    servico: str = "",
    data: str = "",
    hora: str = "",
    valor: float = 0.0,
    pagamento: str = "",
    status: str = "pendente",
    aba: str = "agenda",
    excluido: bool = False,
    atualizado_em: str | None = None,
    origem: str = "exe",
    extra: dict[str, Any] | None = None,
    doc_id_override: str | None = None,
) -> dict[str, Any]:
    doc_id = doc_id_override or _doc_id(tipo, item_id)
    extra_limpo = _sanitizar_extra(extra)
    payload: dict[str, Any] = {
        "id": doc_id,
        "itemIdOriginal": str(item_id),
        "modulo": modulo,
        "tipo": tipo,
        "cliente": str(cliente or ""),
        "pet": str(pet or ""),
        "servico": str(servico or ""),
        "data": str(data or ""),
        "hora": str(hora or ""),
        "valor": float(valor or 0.0),
        "pagamento": str(pagamento or ""),
        "status": str(status or "pendente"),
        "aba": str(aba or ""),
        "atualizadoEm": atualizado_em or _agora_iso(),
        "origem": origem,
        "excluido": bool(excluido),
    }
    if extra_limpo:
        payload["extra"] = extra_limpo
    fb.doc_set(f"{_raiz(uid, modulo)}/{doc_id}", payload)
    return payload


def excluir_item_remoto(
    fb,
    uid: str,
    modulo: str,
    item_id: str | int,
    tipo: str = "atendimento",
    origem: str = "exe",
    doc_id_override: str | None = None,
) -> None:
    doc_id = doc_id_override or _doc_id(tipo, item_id)
    fb.doc_set(
        f"{_raiz(uid, modulo)}/{doc_id}",
        {
            "id": doc_id,
            "itemIdOriginal": str(item_id),
            "modulo": modulo,
            "tipo": tipo,
            "status": "cancelado",
            "atualizadoEm": _agora_iso(),
            "origem": origem,
            "excluido": True,
        },
    )


def publicar_em_background(fb, uid: str, modulo: str, item_id: str | int, **kwargs) -> None:
    if not fb or not uid:
        return

    def _run():
        try:
            publicar_item(fb, uid, modulo, item_id, **kwargs)
        except Exception as exc:
            print(f"[sync_items][bg] falha ao publicar {modulo}/{item_id}: {exc}")

    threading.Thread(target=_run, daemon=True).start()


def excluir_em_background(
    fb,
    uid: str,
    modulo: str,
    item_id: str | int,
    tipo: str = "atendimento",
    origem: str = "exe",
) -> None:
    if not fb or not uid:
        return

    def _run():
        try:
            excluir_item_remoto(fb, uid, modulo, item_id, tipo=tipo, origem=origem)
        except Exception as exc:
            print(f"[sync_items][bg] falha ao excluir {modulo}/{item_id}: {exc}")

    threading.Thread(target=_run, daemon=True).start()


def listar_itens_remotos(fb, uid: str, modulo: str, incluir_excluidos: bool = True) -> list[dict[str, Any]]:
    if not fb or not hasattr(fb, "doc_list"):
        return []
    itens: list[dict[str, Any]] = []
    for doc_id, dados in fb.doc_list(_raiz(uid, modulo)):
        if not isinstance(dados, dict):
            continue
        item = dict(dados)
        item.setdefault("id", str(doc_id))
        item.setdefault("modulo", modulo)

        # Compatibilidade com formato antigo (meta_*) + novo formato (extra map)
        extra_atual = dict(item.get("extra")) if isinstance(item.get("extra"), dict) else {}
        for k, v in list(item.items()):
            if k.startswith("meta_"):
                extra_atual.setdefault(k[5:], v)
        if extra_atual:
            item["extra"] = extra_atual

        if not incluir_excluidos and item.get("excluido"):
            continue
        itens.append(item)
    return itens


def chave_dedupe_petshop(item: dict) -> str:
    cliente = str(item.get("cliente") or "").strip().lower()
    servico = str(item.get("servico") or "").strip().lower()
    data = str(item.get("data") or "").strip()
    return f"{cliente}|{servico}|{data}"
