"""Hook automático para BancoDados (data/database.py).

Envolve a instância de BancoDados para que INSERT/UPDATE/DELETE relevantes
(tutores, pets, atendimentos, gastos, pacientes/sessões, alunos/mensalidades,
movimentações pessoais sem tokens) disparem sincronização em background
para o Firestore sem exigir backup manual.
"""
from __future__ import annotations

import sqlite3
from typing import Any

from core.sync_live import notificar_registro_excluido, notificar_registro_salvo


class BancoDadosSincronizado:
    def __init__(self, db):
        self._db = db

    def __getattr__(self, name: str):
        return getattr(self._db, name)

    def registrar_atendimento_sync(
        self,
        atendimento_id: int | str,
        *,
        cliente: str = "",
        pet: str = "",
        servico: str = "",
        data: str = "",
        hora: str = "",
        valor: float = 0.0,
        pagamento: str = "",
        status: str = "pendente",
    ) -> None:
        modulo = getattr(self._db, "modulo", "petshop") or "petshop"
        notificar_registro_salvo(
            modulo=modulo,
            tipo="atendimento",
            item_id=atendimento_id,
            cliente=cliente,
            pet=pet,
            servico=servico,
            data=data,
            hora=hora,
            valor=valor,
            pagamento=pagamento,
            status=status,
            aba="agenda",
        )

    def registrar_cadastro_sync(
        self,
        tipo: str,
        item_id: int | str,
        nome: str,
        detalhe: str = "",
        valor: float = 0.0,
        aba: str = "cadastros",
    ) -> None:
        modulo = getattr(self._db, "modulo", "petshop") or "petshop"
        notificar_registro_salvo(
            modulo=modulo,
            tipo=tipo,
            item_id=item_id,
            cliente=nome,
            servico=detalhe,
            valor=valor,
            status="ativo",
            aba=aba,
        )

    def excluir_sync(self, tipo: str, item_id: int | str) -> None:
        modulo = getattr(self._db, "modulo", "petshop") or "petshop"
        notificar_registro_excluido(modulo=modulo, tipo=tipo, item_id=item_id)

    def sincronizar_tudo_do_sqlite(self) -> int:
        """Varre registros existentes no SQLite e publica em sync_items (uso inicial/manual)."""
        conn: sqlite3.Connection | None = getattr(self._db, "conexao", None)
        if conn is None:
            return 0
        modulo = getattr(self._db, "modulo", "petshop") or "petshop"
        total = 0

        try:
            cur = conn.cursor()
            tabelas = {
                r[0]
                for r in cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if "atendimentos" in tabelas:
                rows = cur.execute(
                    """
                    SELECT a.id, a.servico, a.data_atendimento, a.hora_atendimento,
                           a.valor, a.status, a.forma_pagamento,
                           p.nome AS pet_nome, t.nome AS tutor_nome
                    FROM atendimentos a
                    LEFT JOIN pets p ON a.pet_id = p.id
                    LEFT JOIN tutores t ON p.tutor_id = t.id
                    """
                ).fetchall()
                for r in rows:
                    row_dict: dict[str, Any] = (
                        dict(r)
                        if isinstance(r, sqlite3.Row)
                        else {
                            "id": r[0],
                            "servico": r[1],
                            "data_atendimento": r[2],
                            "hora_atendimento": r[3],
                            "valor": r[4],
                            "status": r[5],
                            "forma_pagamento": r[6],
                            "pet_nome": r[7],
                            "tutor_nome": r[8],
                        }
                    )
                    notificar_registro_salvo(
                        modulo=modulo,
                        tipo="atendimento",
                        item_id=row_dict.get("id", ""),
                        cliente=str(row_dict.get("tutor_nome") or ""),
                        pet=str(row_dict.get("pet_nome") or ""),
                        servico=str(row_dict.get("servico") or ""),
                        data=str(row_dict.get("data_atendimento") or ""),
                        hora=str(row_dict.get("hora_atendimento") or ""),
                        valor=float(row_dict.get("valor") or 0.0),
                        pagamento=str(row_dict.get("forma_pagamento") or ""),
                        status=str(row_dict.get("status") or "pendente"),
                        aba="agenda",
                    )
                    total += 1
        except Exception as exc:
            print(f"[sync_hook] falha ao varrer SQLite: {exc}")

        return total
