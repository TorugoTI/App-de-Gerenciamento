# backend_sync.py
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sqlite3
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlparse

from core import sync_items
from core.paths import caminho_banco
from data.database import BancoDeDados

log = logging.getLogger("backend_sync")

MODULOS_SUPORTADOS = ("petshop", "pilates", "psicanalise", "pessoal")

# (tabela_sqlite, tipo_item_canonico, aba_frontend)
TABELAS_POR_MODULO: dict[str, list[tuple[str, str, str]]] = {
    "petshop": [
        ("tutores", "tutor", "cadastros"),
        ("pets", "pet", "cadastros"),
        ("servicos", "servico", "cadastros"),
        ("atendimentos", "atendimento", "agenda"),
        ("produtos", "estoque", "estoque"),
        ("gastos", "gasto", "financeiro"),
    ],
    "pilates": [
        ("alunos_pilates", "aluno_pilates", "matriculas"),
        ("mensalidades_pilates", "mensalidade_pilates", "mensalidades"),
        ("presencas_pilates", "presenca_pilates", "presenca"),
    ],
    "psicanalise": [
        ("pacientes_psicanalise", "paciente_psicanalise", "analisandos"),
        ("sessoes_psicanalise", "sessao_psicanalise", "agenda_comprovantes"),
        ("gastos", "gasto", "gastos"),
    ],
    "pessoal": [
        ("contas_bancarias_pessoal", "conta_bancaria", "conexoes"),
        ("movimentacoes_pessoal", "movimentacao_pessoal", "movimentacoes"),
        ("gastos_mensais_pessoal", "gasto_mensal_pessoal", "gastos_mensais"),
    ],
}

# Mapeia (modulo, tipo_ou_alias) -> (tabela_sqlite, tipo_canonico, aba)
_ALIAS_TABELA: dict[tuple[str, str], tuple[str, str, str]] = {
    # petshop
    ("petshop", "tutor"): ("tutores", "tutor", "cadastros"),
    ("petshop", "pet"): ("pets", "pet", "cadastros"),
    ("petshop", "servico"): ("servicos", "servico", "cadastros"),
    ("petshop", "atendimento"): ("atendimentos", "atendimento", "agenda"),
    ("petshop", "estoque"): ("produtos", "estoque", "estoque"),
    ("petshop", "produto"): ("produtos", "estoque", "estoque"),
    ("petshop", "gasto"): ("gastos", "gasto", "financeiro"),
    ("petshop", "financeiro"): ("gastos", "gasto", "financeiro"),
    # pilates
    ("pilates", "aluno_pilates"): ("alunos_pilates", "aluno_pilates", "matriculas"),
    ("pilates", "aluno"): ("alunos_pilates", "aluno_pilates", "matriculas"),
    ("pilates", "matricula"): ("alunos_pilates", "aluno_pilates", "matriculas"),
    ("pilates", "mensalidade_pilates"): ("mensalidades_pilates", "mensalidade_pilates", "mensalidades"),
    ("pilates", "mensalidade"): ("mensalidades_pilates", "mensalidade_pilates", "mensalidades"),
    ("pilates", "presenca_pilates"): ("presencas_pilates", "presenca_pilates", "presenca"),
    ("pilates", "presenca"): ("presencas_pilates", "presenca_pilates", "presenca"),
    # psicanalise
    ("psicanalise", "paciente_psicanalise"): ("pacientes_psicanalise", "paciente_psicanalise", "analisandos"),
    ("psicanalise", "paciente"): ("pacientes_psicanalise", "paciente_psicanalise", "analisandos"),
    ("psicanalise", "analisando"): ("pacientes_psicanalise", "paciente_psicanalise", "analisandos"),
    ("psicanalise", "sessao_psicanalise"): ("sessoes_psicanalise", "sessao_psicanalise", "agenda_comprovantes"),
    ("psicanalise", "sessao"): ("sessoes_psicanalise", "sessao_psicanalise", "agenda_comprovantes"),
    ("psicanalise", "gasto"): ("gastos", "gasto", "gastos"),
    ("psicanalise", "financeiro"): ("gastos", "gasto", "gastos"),
    # pessoal
    ("pessoal", "conta_bancaria"): ("contas_bancarias_pessoal", "conta_bancaria", "conexoes"),
    ("pessoal", "conta"): ("contas_bancarias_pessoal", "conta_bancaria", "conexoes"),
    ("pessoal", "conexao_bancaria"): ("contas_bancarias_pessoal", "conta_bancaria", "conexoes"),
    ("pessoal", "movimentacao_pessoal"): ("movimentacoes_pessoal", "movimentacao_pessoal", "movimentacoes"),
    ("pessoal", "movimentacao"): ("movimentacoes_pessoal", "movimentacao_pessoal", "movimentacoes"),
    ("pessoal", "gasto_mensal_pessoal"): ("gastos_mensais_pessoal", "gasto_mensal_pessoal", "gastos_mensais"),
    ("pessoal", "gasto_mensal"): ("gastos_mensais_pessoal", "gasto_mensal_pessoal", "gastos_mensais"),
    ("pessoal", "despesa_mensal"): ("gastos_mensais_pessoal", "gasto_mensal_pessoal", "gastos_mensais"),
}

_QUERIES_ENRIQUECIDAS: dict[str, str] = {
    "pets": """
        SELECT p.*, COALESCE(t.nome, '') AS tutor_nome
        FROM pets p
        LEFT JOIN tutores t ON p.tutor_id = t.id
    """,
    "atendimentos": """
        SELECT a.*, COALESCE(p.nome, '') AS pet_nome, COALESCE(t.nome, '') AS tutor_nome
        FROM atendimentos a
        LEFT JOIN pets p ON a.pet_id = p.id
        LEFT JOIN tutores t ON p.tutor_id = t.id
    """,
    "mensalidades_pilates": """
        SELECT m.*, COALESCE(a.nome, '') AS aluno_nome, COALESCE(a.tipo_modalidade, '') AS tipo_modalidade
        FROM mensalidades_pilates m
        LEFT JOIN alunos_pilates a ON m.aluno_id = a.id
    """,
    "presencas_pilates": """
        SELECT pr.*, COALESCE(a.nome, '') AS aluno_nome, COALESCE(a.tipo_modalidade, '') AS tipo_modalidade
        FROM presencas_pilates pr
        LEFT JOIN alunos_pilates a ON pr.aluno_id = a.id
    """,
    "sessoes_psicanalise": """
        SELECT s.*, COALESCE(p.nome, '') AS paciente_nome
        FROM sessoes_psicanalise s
        LEFT JOIN pacientes_psicanalise p ON s.paciente_id = p.id
    """,
    "movimentacoes_pessoal": """
        SELECT m.*, COALESCE(c.instituicao, '') AS instituicao, COALESCE(c.ultimos_digitos, '') AS ultimos_digitos
        FROM movimentacoes_pessoal m
        LEFT JOIN contas_bancarias_pessoal c ON m.conta_id = c.id
    """,
}

_CHAVES_SENSIVEIS = ("token", "senha", "secret", "hash_comprovante")


def _agora_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _hoje_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _parse_iso(valor: str | None) -> float:
    if not valor:
        return 0.0
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def _normalizar_data(valor: Any, default_hoje: bool = True) -> str:
    texto = str(valor or "").strip()
    if not texto:
        return _hoje_iso() if default_hoje else ""
    m_iso = re.search(r"(\d{4}-\d{2}-\d{2})", texto)
    if m_iso:
        return m_iso.group(1)
    m_br = re.search(r"(\d{2})/(\d{2})/(\d{4})", texto)
    if m_br:
        return f"{m_br.group(3)}-{m_br.group(2)}-{m_br.group(1)}"
    return texto


def _extrair_int_id(valor: Any) -> int | None:
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, int):
        return valor
    s = str(valor).strip()
    if re.fullmatch(r"\d+", s):
        val = int(s)
        # Evita usar timestamps em ms (> 2^31) como PK de tabela SQLite diretamente quando vêm do Expo
        if 0 < val < 2_000_000_000:
            return val
    return None


def _row_hash(row: dict[str, Any]) -> str:
    limpo = {
        k: v
        for k, v in row.items()
        if k not in ("atualizado_em", "sync_hash")
        and not any(s in str(k).lower() for s in _CHAVES_SENSIVEIS)
    }
    raw = json.dumps(limpo, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _garantir_tabela_sync_map(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS _sync_map (
            remote_id TEXT PRIMARY KEY,
            tabela TEXT NOT NULL,
            tipo TEXT NOT NULL,
            local_id INTEGER NOT NULL,
            atualizado_em TEXT DEFAULT ''
        )
        """
    )


def _normalizar_linha(
    modulo: str,
    tabela: str,
    tipo: str,
    aba: str,
    row: dict[str, Any],
    remote_id_override: str | None = None,
) -> dict[str, Any]:
    item_id = row.get("id") or row.get("codigo") or _row_hash(row)[:10]
    doc_id = remote_id_override or f"{tipo}_{item_id}"

    cliente = (
        row.get("tutor_nome")
        or row.get("aluno_nome")
        or row.get("paciente_nome")
        or row.get("cliente")
        or row.get("instituicao")
        or row.get("nome")
        or ""
    )
    pet = (
        row.get("pet_nome")
        or (row.get("nome") if tipo == "pet" else "")
        or row.get("pet")
        or row.get("tipo_modalidade")
        or row.get("tipo_conta")
        or ""
    )
    servico = (
        row.get("servico")
        or row.get("descricao")
        or row.get("modalidade")
        or row.get("tipo_aula")
        or row.get("categoria")
        or row.get("nome")
        or ""
    )
    data_val = (
        row.get("data_atendimento")
        or row.get("data_sessao")
        or row.get("data_aula")
        or row.get("data_gasto")
        or row.get("data_movimentacao")
        or row.get("data_vencimento")
        or row.get("data_inicio")
        or (
            f"{row.get('competencia')}-{int(row.get('dia_vencimento') or 10):02d}"
            if row.get("competencia")
            else ""
        )
        or row.get("data")
        or ""
    )
    hora_val = (
        row.get("hora_atendimento")
        or row.get("hora_sessao")
        or row.get("hora_aula")
        or row.get("hora")
        or ""
    )
    valor_val = (
        row.get("valor")
        if row.get("valor") is not None
        else (
            row.get("valor_previsto")
            if row.get("valor_previsto") is not None
            else (
                row.get("preco")
                if row.get("preco") is not None
                else (
                    row.get("preco_venda")
                    if row.get("preco_venda") is not None
                    else (
                        row.get("valor_mensalidade")
                        if row.get("valor_mensalidade") is not None
                        else (
                            row.get("valor_sessao")
                            if row.get("valor_sessao") is not None
                            else (
                                row.get("saldo_atual")
                                if row.get("saldo_atual") is not None
                                else (row.get("limite_cartao") or 0.0)
                            )
                        )
                    )
                )
            )
        )
    )
    pagamento = (
        row.get("forma_pagamento")
        or row.get("meio_pagamento")
        or row.get("pagamento")
        or row.get("tipo_conta")
        or ""
    )
    status_val = (
        row.get("status_presenca")
        or row.get("status_pagamento")
        or row.get("status_sessao")
        or row.get("status_conexao")
        or row.get("status")
        or row.get("tipo")
        or ("ativo" if row.get("ativo") == 1 else "pendente")
    )

    extra_seguro = {
        k: v
        for k, v in row.items()
        if v is not None and not any(s in str(k).lower() for s in _CHAVES_SENSIVEIS)
    }

    return {
        "id": doc_id,
        "itemIdOriginal": str(item_id),
        "modulo": modulo,
        "tabela": tabela,
        "tipo": tipo,
        "aba": aba,
        "cliente": str(cliente),
        "pet": str(pet),
        "servico": str(servico),
        "data": str(data_val),
        "hora": str(hora_val),
        "valor": float(valor_val or 0.0),
        "pagamento": str(pagamento),
        "status": str(status_val),
        "excluido": False,
        "origem": "exe",
        "extra": extra_seguro,
    }


class BackendSyncEmbutido:
    """Backend local em segundo plano com sync bidirecional SQLite <-> Firebase & HTTP."""

    def __init__(
        self,
        db_path: str | Path,
        fb_client: Any,
        uid: str,
        modulo: str = "petshop",
        intervalo_seg: float = 2.5,
        porta_http: int = 8787,
        on_remote_change: Callable[[str], None] | None = None,
    ) -> None:
        self.db_path = str(db_path)
        self.fb = fb_client
        self.uid = uid
        self.modulo = modulo
        self.intervalo_seg = intervalo_seg
        self.porta_http = porta_http
        self.on_remote_change = on_remote_change

        self._stop_event = threading.Event()
        self._thread_sync: threading.Thread | None = None
        self._thread_http: threading.Thread | None = None
        self._httpd: HTTPServer | None = None
        self._cache_hashes: dict[str, str] = {}
        # chave -> (modulo, tabela, tipo, local_id, doc_id)
        self._cache_meta: dict[str, tuple[str, str, str, str, str]] = {}
        self._timestamps_remotos: dict[str, float] = {}
        self._ultimos_itens: dict[str, list[dict[str, Any]]] = {}
        self._ultimo_sync: str | None = None
        self._lock = threading.RLock()

    def iniciar(self) -> None:
        if self._thread_sync and self._thread_sync.is_alive():
            return
        self._stop_event.clear()
        self._thread_sync = threading.Thread(target=self._loop_sync, daemon=True)
        self._thread_sync.start()

        self._thread_http = threading.Thread(target=self._iniciar_http, daemon=True)
        self._thread_http.start()
        log.info("Backend sync bidirecional iniciado (DB=%s, porta=%s)", self.db_path, self.porta_http)

    def parar(self) -> None:
        self._stop_event.set()
        if self._httpd:
            try:
                self._httpd.shutdown()
            except Exception:
                pass
        log.info("Backend sync embutido encerrado.")

    def _notificar_ui(self, modulo: str) -> None:
        cb = self.on_remote_change
        if cb:
            try:
                cb(modulo)
            except Exception as exc:
                log.debug("Erro no callback on_remote_change: %s", exc)

    def _resolver_db_modulo(self, modulo: str, criar_se_ausente: bool = False) -> str:
        modulo_norm = modulo.lower()
        try:
            candidato = Path(caminho_banco(self.uid, modulo_norm))
            if candidato.exists():
                return str(candidato)
            if criar_se_ausente:
                db = BancoDeDados(caminho=candidato, modulo=modulo_norm)
                db.fechar_conexao()
                return str(candidato)
        except Exception as exc:
            log.debug("Erro ao resolver banco para %s: %s", modulo_norm, exc)
        if modulo_norm == self.modulo.lower() and os.path.exists(self.db_path):
            return self.db_path
        return ""

    def _ler_tabela(self, conn: sqlite3.Connection, tabela: str) -> list[dict[str, Any]]:
        query = _QUERIES_ENRIQUECIDAS.get(tabela, f"SELECT * FROM {tabela}")
        try:
            cur = conn.execute(query)
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]
        except sqlite3.OperationalError:
            try:
                cur = conn.execute(f"SELECT * FROM {tabela}")
                cols = [d[0] for d in cur.description]
                return [dict(zip(cols, row)) for row in cur.fetchall()]
            except sqlite3.OperationalError:
                return []

    def _mapa_local_para_remote(self, conn: sqlite3.Connection) -> dict[tuple[str, int], str]:
        _garantir_tabela_sync_map(conn)
        cur = conn.execute("SELECT tabela, local_id, remote_id FROM _sync_map")
        return {(str(t), int(lid)): str(rid) for t, lid, rid in cur.fetchall()}

    def listar_itens_locais(self, modulo: str | None = None) -> list[dict[str, Any]]:
        modulo_alvo = (modulo or self.modulo).lower()
        db_alvo = self._resolver_db_modulo(modulo_alvo, criar_se_ausente=False)
        if not db_alvo or not os.path.exists(db_alvo):
            return self._ultimos_itens.get(modulo_alvo, [])

        itens: list[dict[str, Any]] = []
        vistas: set[str] = set()
        tabelas = TABELAS_POR_MODULO.get(modulo_alvo, TABELAS_POR_MODULO["petshop"])

        with self._lock:
            conn = sqlite3.connect(db_alvo, timeout=5.0)
            try:
                mapa_remoto = self._mapa_local_para_remote(conn)
                for tabela, tipo, aba in tabelas:
                    for row in self._ler_tabela(conn, tabela):
                        lid = _extrair_int_id(row.get("id"))
                        rid = mapa_remoto.get((tabela, lid)) if lid is not None else None
                        item = _normalizar_linha(modulo_alvo, tabela, tipo, aba, row, remote_id_override=rid)
                        if item["id"] in vistas:
                            continue
                        vistas.add(item["id"])
                        itens.append(item)
            finally:
                conn.close()

        self._ultimos_itens[modulo_alvo] = itens
        return itens

    def _buscar_itens_remotos(self, modulo: str) -> list[dict[str, Any]]:
        if not self.fb or not self.uid:
            return []
        try:
            return sync_items.listar_itens_remotos(self.fb, self.uid, modulo, incluir_excluidos=True)
        except Exception as exc:
            log.debug("Falha ao listar itens remotos (%s): %s", modulo, exc)
            return []

    # --------- Helpers de resolução de FKs no SQLite ---------
    def _garantir_tutor(self, conn: sqlite3.Connection, nome: str) -> int | None:
        nome_limpo = (nome or "").strip()
        if not nome_limpo:
            return None
        row = conn.execute("SELECT id FROM tutores WHERE LOWER(nome) = LOWER(?) LIMIT 1", (nome_limpo,)).fetchone()
        if row:
            return int(row[0])
        cur = conn.execute("INSERT INTO tutores (nome) VALUES (?)", (nome_limpo,))
        return int(cur.lastrowid)

    def _garantir_pet(self, conn: sqlite3.Connection, pet_nome: str, tutor_nome: str = "") -> int | None:
        pet_limpo = (pet_nome or "").strip()
        if not pet_limpo:
            return None
        row = conn.execute("SELECT id FROM pets WHERE LOWER(nome) = LOWER(?) LIMIT 1", (pet_limpo,)).fetchone()
        if row:
            return int(row[0])
        tid = self._garantir_tutor(conn, tutor_nome) if tutor_nome else None
        cur = conn.execute(
            "INSERT INTO pets (tutor_id, nome, especie, raca) VALUES (?, ?, 'Cão', 'SRD')",
            (tid, pet_limpo),
        )
        return int(cur.lastrowid)

    def _garantir_aluno_pilates(self, conn: sqlite3.Connection, nome: str, tipo_aula: str = "Aparelho") -> int:
        nome_limpo = re.sub(r"\s*\([^)]*\)\s*$", "", (nome or "").strip()) or "Aluno"
        row = conn.execute("SELECT id FROM alunos_pilates WHERE LOWER(nome) = LOWER(?) LIMIT 1", (nome_limpo,)).fetchone()
        if row:
            return int(row[0])
        cur = conn.execute(
            """
            INSERT INTO alunos_pilates
                (nome, data_inicio, tipo_modalidade, tipo_aula, plano_frequencia, valor_mensalidade, dia_vencimento, ativo)
            VALUES (?, ?, 'Pilates Clássico', ?, '2x na semana', 300.0, 10, 1)
            """,
            (nome_limpo, _hoje_iso(), tipo_aula or "Aparelho"),
        )
        return int(cur.lastrowid)

    def _garantir_paciente_psic(self, conn: sqlite3.Connection, nome: str) -> int | None:
        nome_limpo = (nome or "").strip()
        if not nome_limpo:
            return None
        row = conn.execute(
            "SELECT id FROM pacientes_psicanalise WHERE LOWER(nome) = LOWER(?) LIMIT 1",
            (nome_limpo,),
        ).fetchone()
        if row:
            return int(row[0])
        cur = conn.execute(
            "INSERT INTO pacientes_psicanalise (nome, valor_sessao, frequencia) VALUES (?, 150.0, 'Semanal')",
            (nome_limpo,),
        )
        return int(cur.lastrowid)

    def _garantir_conta_pessoal(self, conn: sqlite3.Connection, nome_banco: str) -> int | None:
        nome_limpo = (nome_banco or "").strip()
        if not nome_limpo:
            return None
        m = re.match(r"^(.+?)\s*\((\d{2,4})\)$", nome_limpo)
        inst = m.group(1).strip() if m else nome_limpo
        dig = m.group(2) if m else ""
        row = conn.execute(
            "SELECT id FROM contas_bancarias_pessoal WHERE LOWER(instituicao) = LOWER(?) LIMIT 1",
            (inst,),
        ).fetchone()
        if row:
            return int(row[0])
        cur = conn.execute(
            """
            INSERT INTO contas_bancarias_pessoal
                (instituicao, tipo_conta, ultimos_digitos, limite_cartao, saldo_atual, status_conexao)
            VALUES (?, 'Conta Corrente', ?, 0.0, 0.0, 'Conectado (Local)')
            """,
            (inst, dig),
        )
        return int(cur.lastrowid)

    def _preparar_campos_tabela(
        self,
        conn: sqlite3.Connection,
        tabela: str,
        item: dict[str, Any],
        extra: dict[str, Any],
    ) -> dict[str, Any]:
        cliente = str(item.get("cliente") or extra.get("nome") or "").strip()
        pet = str(item.get("pet") or extra.get("pet_nome") or "").strip()
        servico = str(item.get("servico") or extra.get("descricao") or "").strip()
        data_iso = _normalizar_data(item.get("data") or extra.get("data"), default_hoje=True)
        hora = str(item.get("hora") or extra.get("hora") or "09:00").strip() or "09:00"
        valor = float(item.get("valor") or 0.0)
        pagamento = str(item.get("pagamento") or item.get("pgto") or extra.get("forma_pagamento") or "").strip()
        status = str(item.get("status") or "Pendente").strip()
        obs = str(item.get("observacao") or extra.get("observacao") or extra.get("observacoes") or "").strip()

        if tabela == "tutores":
            return {
                "nome": cliente or str(extra.get("nome") or "Tutor"),
                "cpf": str(extra.get("cpf") or ""),
                "telefone": str(extra.get("telefone") or ""),
                "email": str(extra.get("email") or ""),
            }

        if tabela == "pets":
            tutor_id = _extrair_int_id(extra.get("tutor_id"))
            if tutor_id is None and cliente:
                tutor_id = self._garantir_tutor(conn, cliente)
            return {
                "tutor_id": tutor_id,
                "nome": pet or str(extra.get("nome") or cliente or "Pet"),
                "especie": str(extra.get("especie") or "Cão"),
                "raca": str(extra.get("raca") or "SRD"),
            }

        if tabela == "servicos":
            return {
                "nome": servico or cliente or str(extra.get("nome") or "Serviço"),
                "preco": float(extra.get("preco") if extra.get("preco") is not None else valor),
            }

        if tabela == "atendimentos":
            pet_id = _extrair_int_id(extra.get("pet_id"))
            if pet_id is None and pet:
                pet_id = self._garantir_pet(conn, pet, cliente)
            return {
                "pet_id": pet_id,
                "servico": servico or "Atendimento",
                "data_atendimento": data_iso,
                "hora_atendimento": hora,
                "valor": abs(valor),
                "status": status or "Agendado",
                "forma_pagamento": pagamento,
            }

        if tabela == "produtos":
            return {
                "nome": str(extra.get("nome") or servico or cliente or "Produto"),
                "quantidade": int(extra.get("quantidade") or extra.get("qtd") or 1),
                "preco_custo": float(extra.get("preco_custo") or extra.get("custo") or 0.0),
                "preco_venda": float(extra.get("preco_venda") or extra.get("venda") or valor),
            }

        if tabela == "gastos":
            return {
                "descricao": str(extra.get("descricao") or servico or cliente or "Despesa"),
                "valor": abs(valor),
                "data_gasto": data_iso,
                "categoria": str(extra.get("categoria") or "Geral"),
            }

        if tabela == "alunos_pilates":
            return {
                "nome": cliente or str(extra.get("nome") or "Aluno"),
                "cpf": str(extra.get("cpf") or ""),
                "telefone": str(extra.get("telefone") or ""),
                "email": str(extra.get("email") or ""),
                "data_inicio": _normalizar_data(extra.get("data_inicio") or data_iso, default_hoje=True),
                "tipo_modalidade": str(extra.get("tipo_modalidade") or extra.get("modalidade") or pet or "Pilates Clássico"),
                "tipo_aula": str(extra.get("tipo_aula") or servico or "Aparelho"),
                "plano_frequencia": str(extra.get("plano_frequencia") or extra.get("frequencia") or "2x na semana"),
                "valor_mensalidade": float(extra.get("valor_mensalidade") or valor or 0.0),
                "dia_vencimento": int(extra.get("dia_vencimento") or 10),
                "ativo": int(extra.get("ativo") if extra.get("ativo") is not None else 1),
                "observacoes": obs,
            }

        if tabela == "mensalidades_pilates":
            aluno_id = _extrair_int_id(extra.get("aluno_id"))
            if aluno_id is None:
                aluno_id = self._garantir_aluno_pilates(conn, cliente or str(extra.get("aluno_nome") or "Aluno"))
            comp = str(extra.get("competencia") or data_iso[:7] or _hoje_iso()[:7])
            return {
                "aluno_id": aluno_id,
                "competencia": comp,
                "data_vencimento": _normalizar_data(extra.get("data_vencimento") or data_iso, default_hoje=True),
                "data_pagamento": _normalizar_data(extra.get("data_pagamento"), default_hoje=False) if status.lower() == "pago" else (extra.get("data_pagamento") or ""),
                "valor": abs(valor),
                "status": status or "Pendente",
                "forma_pagamento": pagamento,
            }

        if tabela == "presencas_pilates":
            tipo_aula = str(extra.get("tipo_aula") or servico or "Aparelho")
            aluno_id = _extrair_int_id(extra.get("aluno_id"))
            if aluno_id is None:
                aluno_id = self._garantir_aluno_pilates(conn, cliente or str(extra.get("aluno_nome") or "Aluno"), tipo_aula)
            return {
                "aluno_id": aluno_id,
                "data_aula": data_iso,
                "hora_aula": hora,
                "tipo_aula": tipo_aula,
                "status_presenca": status or "Presente",
                "eh_reposicao": int(1 if extra.get("eh_reposicao") or "reposi" in obs.lower() else 0),
                "data_referencia_falta": str(extra.get("data_referencia_falta") or ""),
                "observacao": obs,
            }

        if tabela == "pacientes_psicanalise":
            return {
                "nome": cliente or str(extra.get("nome") or "Analisando"),
                "cpf": str(extra.get("cpf") or ""),
                "telefone": str(extra.get("telefone") or ""),
                "email": str(extra.get("email") or ""),
                "valor_sessao": float(extra.get("valor_sessao") or valor or 150.0),
                "frequencia": str(extra.get("frequencia") or "Semanal"),
                "observacoes_clinicas": str(extra.get("observacoes_clinicas") or obs),
            }

        if tabela == "sessoes_psicanalise":
            paciente_id = _extrair_int_id(extra.get("paciente_id"))
            if paciente_id is None and cliente:
                paciente_id = self._garantir_paciente_psic(conn, cliente)
            status_sessao = str(extra.get("status_sessao") or ("Realizada" if status.lower() == "realizada" else "Agendada"))
            status_pgto = str(
                extra.get("status_pagamento")
                or (status if status.lower() in ("pago", "verificado", "pendente", "aguardando comprovante") else "Pendente")
            )
            return {
                "paciente_id": paciente_id,
                "data_sessao": data_iso,
                "hora_sessao": hora,
                "modalidade": str(extra.get("modalidade") or servico or "Presencial"),
                "valor": abs(valor),
                "status_sessao": status_sessao,
                "status_pagamento": status_pgto,
                "forma_pagamento": pagamento or "Pix",
                "caminho_comprovante": str(extra.get("caminho_comprovante") or ""),
            }

        if tabela == "contas_bancarias_pessoal":
            return {
                "instituicao": str(extra.get("instituicao") or cliente or "Banco"),
                "tipo_conta": str(extra.get("tipo_conta") or pet or "Conta Corrente"),
                "ultimos_digitos": str(extra.get("ultimos_digitos") or extra.get("final_conta") or ""),
                "limite_cartao": float(extra.get("limite_cartao") or 0.0),
                "saldo_atual": float(extra.get("saldo_atual") if extra.get("saldo_atual") is not None else valor),
                "status_conexao": str(extra.get("status_conexao") or status or "Conectado (Local)"),
            }

        if tabela == "movimentacoes_pessoal":
            banco_nome = str(extra.get("banco") or extra.get("instituicao") or "").strip()
            conta_id = _extrair_int_id(extra.get("conta_id"))
            if conta_id is None and banco_nome:
                conta_id = self._garantir_conta_pessoal(conn, banco_nome)
            tipo_mov = str(extra.get("tipo") or status or ("Saída" if valor < 0 else "Entrada"))
            if tipo_mov.lower() not in ("entrada", "saída", "saida"):
                tipo_mov = "Saída" if valor < 0 else "Entrada"
            elif tipo_mov.lower() == "saida":
                tipo_mov = "Saída"
            else:
                tipo_mov = "Entrada" if tipo_mov.lower() == "entrada" else "Saída"
            return {
                "conta_id": conta_id,
                "tipo": tipo_mov,
                "meio_pagamento": str(extra.get("meio_pagamento") or pagamento or "Pix"),
                "categoria": str(extra.get("categoria") or "Outros"),
                "descricao": str(extra.get("descricao") or servico or cliente or "Movimentação"),
                "valor": abs(valor),
                "data_movimentacao": data_iso,
                "parcela_atual": int(extra.get("parcela_atual") or 1),
                "total_parcelas": int(extra.get("total_parcelas") or 1),
            }

        if tabela == "gastos_mensais_pessoal":
            comp = str(extra.get("competencia") or data_iso[:7] or _hoje_iso()[:7]).strip()
            dia_venc = int(extra.get("dia_vencimento") or (int(data_iso[8:10]) if len(data_iso) >= 10 and data_iso[8:10].isdigit() else 10))
            dia_venc = max(1, min(31, dia_venc))
            st_mensal = str(extra.get("status") or status or "Pendente").strip()
            if st_mensal.lower() not in ("pago", "pendente"):
                st_mensal = "Pago" if "pag" in st_mensal.lower() else "Pendente"
            else:
                st_mensal = "Pago" if st_mensal.lower() == "pago" else "Pendente"
            return {
                "descricao": str(extra.get("descricao") or servico or cliente or "Gasto Mensal"),
                "categoria": str(extra.get("categoria") or "Moradia"),
                "valor_previsto": abs(float(extra.get("valor_previsto") if extra.get("valor_previsto") is not None else valor)),
                "dia_vencimento": dia_venc,
                "competencia": comp,
                "status": st_mensal,
                "forma_pagamento": str(extra.get("forma_pagamento") or pagamento or "Pix / Débito"),
            }

        return {}

    def aplicar_item_externo(
        self,
        modulo: str,
        item: dict[str, Any],
        *,
        forcar: bool = False,
        republicar_nuvem: bool = False,
    ) -> dict[str, Any] | None:
        """Aplica um item vindo do Expo (via Firestore ou HTTP local) no SQLite do .exe."""
        modulo_norm = modulo.lower()
        origem = str(item.get("origem") or "").lower()
        if not forcar and origem == "exe":
            return None

        doc_id = str(item.get("id") or "").strip()
        atualizado_iso = str(item.get("atualizadoEm") or item.get("atualizado_em") or _agora_iso())
        atualizado_ts = _parse_iso(atualizado_iso)
        if not forcar and doc_id and atualizado_ts and self._timestamps_remotos.get(doc_id, 0.0) >= atualizado_ts:
            return None

        tipo_bruto = str(item.get("tipo") or "").lower()
        entrada_mapa = _ALIAS_TABELA.get((modulo_norm, tipo_bruto))
        if not entrada_mapa:
            return None
        tabela, tipo_canonico, aba = entrada_mapa

        # Ignora itens sintéticos de entrada financeira gerados só para resumo no front antigo
        if doc_id.startswith("fin_pet_") or doc_id.startswith("fin_psic_"):
            return None

        db_alvo = self._resolver_db_modulo(modulo_norm, criar_se_ausente=True)
        if not db_alvo:
            return None

        excluido = bool(item.get("excluido"))
        extra = item.get("extra") if isinstance(item.get("extra"), dict) else {}
        remote_id = doc_id or f"{tipo_canonico}_{item.get('itemIdOriginal') or _row_hash(item)[:10]}"

        with self._lock:
            conn = sqlite3.connect(db_alvo, timeout=5.0)
            try:
                _garantir_tabela_sync_map(conn)
                cur = conn.execute(f"PRAGMA table_info({tabela})")
                colunas = {row[1] for row in cur.fetchall()}
                if not colunas:
                    return None

                # Resolve local_id via _sync_map ou inteiro válido
                local_id: int | None = None
                mapped = conn.execute(
                    "SELECT local_id FROM _sync_map WHERE remote_id = ? AND tabela = ?",
                    (remote_id, tabela),
                ).fetchone()
                if mapped:
                    local_id = int(mapped[0])
                else:
                    local_id = _extrair_int_id(item.get("itemIdOriginal")) or _extrair_int_id(extra.get("id"))
                    if local_id is None and remote_id.startswith(f"{tipo_canonico}_"):
                        local_id = _extrair_int_id(remote_id[len(tipo_canonico) + 1 :])

                if excluido:
                    if local_id is not None:
                        conn.execute(f"DELETE FROM {tabela} WHERE id = ?", (local_id,))
                    conn.execute("DELETE FROM _sync_map WHERE remote_id = ?", (remote_id,))
                    conn.commit()

                    if doc_id:
                        self._timestamps_remotos[doc_id] = atualizado_ts or _parse_iso(_agora_iso())
                    chave = f"{modulo_norm}:{remote_id}"
                    self._cache_hashes.pop(chave, None)
                    self._cache_meta.pop(chave, None)
                    if local_id is not None:
                        chave_canon = f"{modulo_norm}:{tipo_canonico}_{local_id}"
                        self._cache_hashes.pop(chave_canon, None)
                        self._cache_meta.pop(chave_canon, None)

                    if republicar_nuvem and self.fb and self.uid:
                        sync_items.excluir_em_background(
                            self.fb,
                            self.uid,
                            modulo_norm,
                            str(local_id or item.get("itemIdOriginal") or remote_id),
                            tipo=tipo_canonico,
                            origem=origem or "web",
                        )
                    self._notificar_ui(modulo_norm)
                    return {"id": remote_id, "excluido": True}

                campos_preparados = self._preparar_campos_tabela(conn, tabela, item, extra)
                campos = {k: v for k, v in campos_preparados.items() if k in colunas}
                if not campos:
                    return None

                if local_id is not None:
                    existe = conn.execute(f"SELECT 1 FROM {tabela} WHERE id = ?", (local_id,)).fetchone()
                else:
                    existe = None

                if existe and local_id is not None:
                    sets_sql = ", ".join(f"{k} = ?" for k in campos.keys())
                    conn.execute(
                        f"UPDATE {tabela} SET {sets_sql} WHERE id = ?",
                        [*campos.values(), local_id],
                    )
                else:
                    if local_id is not None and "id" in colunas:
                        campos_insert = {"id": local_id, **campos}
                    else:
                        campos_insert = dict(campos)
                    cols_sql = ", ".join(campos_insert.keys())
                    placeholders = ", ".join("?" for _ in campos_insert)
                    if tabela == "servicos" and "nome" in campos_insert:
                        sql = (
                            f"INSERT INTO {tabela} ({cols_sql}) VALUES ({placeholders}) "
                            "ON CONFLICT(nome) DO UPDATE SET preco = excluded.preco"
                        )
                        cur_ins = conn.execute(sql, list(campos_insert.values()))
                        row_s = conn.execute(
                            "SELECT id FROM servicos WHERE nome = ?", (campos_insert["nome"],)
                        ).fetchone()
                        local_id = int(row_s[0]) if row_s else int(cur_ins.lastrowid)
                    else:
                        cur_ins = conn.execute(
                            f"INSERT INTO {tabela} ({cols_sql}) VALUES ({placeholders})",
                            list(campos_insert.values()),
                        )
                        local_id = local_id if local_id is not None else int(cur_ins.lastrowid)

                conn.execute(
                    """
                    INSERT INTO _sync_map (remote_id, tabela, tipo, local_id, atualizado_em)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(remote_id) DO UPDATE SET
                        local_id = excluded.local_id,
                        atualizado_em = excluded.atualizado_em
                    """,
                    (remote_id, tabela, tipo_canonico, int(local_id), atualizado_iso),
                )
                conn.commit()

                # Relê a linha completa enriquecida para atualizar cache de hash sem causar echo loop
                linhas = self._ler_tabela(conn, tabela)
                row_salva = next((r for r in linhas if _extrair_int_id(r.get("id")) == local_id), None)
                if row_salva is not None:
                    normalizado = _normalizar_linha(
                        modulo_norm, tabela, tipo_canonico, aba, row_salva, remote_id_override=remote_id
                    )
                    chave = f"{modulo_norm}:{normalizado['id']}"
                    self._cache_hashes[chave] = _row_hash(row_salva)
                    self._cache_meta[chave] = (modulo_norm, tabela, tipo_canonico, str(local_id), normalizado["id"])
                else:
                    normalizado = {**item, "id": remote_id, "itemIdOriginal": str(local_id), "tipo": tipo_canonico}

                if doc_id:
                    self._timestamps_remotos[doc_id] = atualizado_ts or _parse_iso(_agora_iso())

                if republicar_nuvem and self.fb and self.uid:
                    sync_items.publicar_em_background(
                        self.fb,
                        self.uid,
                        modulo_norm,
                        str(local_id),
                        tipo=tipo_canonico,
                        cliente=normalizado.get("cliente", ""),
                        pet=normalizado.get("pet", ""),
                        servico=normalizado.get("servico", ""),
                        data=normalizado.get("data", ""),
                        hora=normalizado.get("hora", ""),
                        valor=float(normalizado.get("valor") or 0.0),
                        pagamento=normalizado.get("pagamento", ""),
                        status=normalizado.get("status", "pendente"),
                        aba=aba,
                        excluido=False,
                        atualizado_em=atualizado_iso,
                        origem=origem or "web",
                        extra=normalizado.get("extra"),
                        doc_id_override=remote_id,
                    )

                self._notificar_ui(modulo_norm)
                return normalizado
            except sqlite3.Error as exc:
                log.warning("Falha ao aplicar item remoto em %s.%s (%s): %s", modulo_norm, tabela, remote_id, exc)
                return None
            finally:
                conn.close()

    def puxar_remotos_agora(self, modulo: str | None = None) -> int:
        modulo_alvo = (modulo or self.modulo).lower()
        remotos = self._buscar_itens_remotos(modulo_alvo)
        # Aplica cadastros pais (tutores, alunos, pacientes, contas) antes de filhos (pets, atendimentos, presencas, sessoes, movs)
        prioridade = {
            "tutor": 1,
            "aluno_pilates": 1,
            "aluno": 1,
            "matricula": 1,
            "paciente_psicanalise": 1,
            "paciente": 1,
            "analisando": 1,
            "conta_bancaria": 1,
            "conta": 1,
            "pet": 2,
            "servico": 2,
        }
        remotos.sort(key=lambda it: prioridade.get(str(it.get("tipo") or "").lower(), 5))

        aplicados = 0
        for item in remotos:
            if isinstance(item, dict) and self.aplicar_item_externo(modulo_alvo, item):
                aplicados += 1
        if aplicados > 0:
            self._ultimo_sync = _agora_iso()
            log.info("Sync bidirecional (pull): %d item(ns) aplicado(s) no SQLite (%s).", aplicados, modulo_alvo)
        return aplicados

    def sincronizar_agora(self, modulo: str | None = None) -> int:
        if not self.fb or not self.uid:
            return 0

        modulos_alvo = [modulo.lower()] if modulo else list(MODULOS_SUPORTADOS)
        total_alterados = 0

        for modulo_alvo in modulos_alvo:
            aplicados_remotos = self.puxar_remotos_agora(modulo_alvo)
            db_alvo = self._resolver_db_modulo(modulo_alvo, criar_se_ausente=False)
            if not db_alvo or not os.path.exists(db_alvo):
                total_alterados += aplicados_remotos
                continue

            enviados = 0
            ativos_agora: set[str] = set()
            tabelas = TABELAS_POR_MODULO.get(modulo_alvo, TABELAS_POR_MODULO["petshop"])

            with self._lock:
                conn = sqlite3.connect(db_alvo, timeout=5.0)
                try:
                    mapa_remoto = self._mapa_local_para_remote(conn)
                    for tabela, tipo, aba in tabelas:
                        for row in self._ler_tabela(conn, tabela):
                            lid = _extrair_int_id(row.get("id"))
                            rid = mapa_remoto.get((tabela, lid)) if lid is not None else None
                            item = _normalizar_linha(modulo_alvo, tabela, tipo, aba, row, remote_id_override=rid)
                            chave = f"{modulo_alvo}:{item['id']}"
                            ativos_agora.add(chave)

                            h = _row_hash(row)
                            if self._cache_hashes.get(chave) == h:
                                continue

                            sync_items.publicar_item(
                                self.fb,
                                self.uid,
                                modulo_alvo,
                                item["itemIdOriginal"],
                                tipo=tipo,
                                cliente=item["cliente"],
                                pet=item["pet"],
                                servico=item["servico"],
                                data=item["data"],
                                hora=item["hora"],
                                valor=item["valor"],
                                pagamento=item["pagamento"],
                                status=item["status"],
                                aba=aba,
                                excluido=False,
                                origem="exe",
                                extra=item["extra"],
                                doc_id_override=item["id"],
                            )
                            self._cache_hashes[chave] = h
                            self._cache_meta[chave] = (
                                modulo_alvo,
                                tabela,
                                tipo,
                                item["itemIdOriginal"],
                                item["id"],
                            )
                            enviados += 1
                finally:
                    conn.close()

            prefixo = f"{modulo_alvo}:"
            removidos = [
                chave
                for chave in list(self._cache_hashes.keys())
                if chave.startswith(prefixo) and chave not in ativos_agora
            ]
            for chave in removidos:
                meta = self._cache_meta.pop(chave, None)
                self._cache_hashes.pop(chave, None)
                if meta:
                    _, _tabela, tipo, item_id, doc_id = meta
                else:
                    _, tipo_item = chave.split(":", 1)
                    tipo, item_id = tipo_item.rsplit("_", 1)
                    doc_id = tipo_item
                sync_items.excluir_item_remoto(
                    self.fb,
                    self.uid,
                    modulo_alvo,
                    item_id,
                    tipo=tipo,
                    origem="exe",
                    doc_id_override=doc_id,
                )
                enviados += 1

            total_alterados += enviados + aplicados_remotos

        if total_alterados > 0:
            self._ultimo_sync = _agora_iso()
            log.info("Sync bidirecional concluído: %d alteração(ões).", total_alterados)
        return total_alterados

    def _loop_sync(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.sincronizar_agora()
            except Exception as exc:
                log.warning("Erro no loop de sync automático: %s", exc)
            self._stop_event.wait(self.intervalo_seg)

    def _iniciar_http(self) -> None:
        backend = self

        class Handler(BaseHTTPRequestHandler):
            def _json(self, code: int, payload: dict[str, Any]) -> None:
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _ler_corpo_json(self) -> dict[str, Any]:
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                    raw = self.rfile.read(length) if length > 0 else b"{}"
                    data = json.loads(raw.decode("utf-8"))
                    return data if isinstance(data, dict) else {}
                except Exception:
                    return {}

            def do_OPTIONS(self):
                self._json(200, {"ok": True})

            def do_GET(self):
                parsed = urlparse(self.path)
                qs = parse_qs(parsed.query)
                if parsed.path == "/health":
                    self._json(200, {
                        "status": "ok",
                        "uid": backend.uid,
                        "modulo": backend.modulo,
                        "ultimo_sync": backend._ultimo_sync,
                    })
                elif parsed.path == "/items":
                    modulo = (qs.get("modulo") or [backend.modulo])[0].lower()
                    itens = backend.listar_itens_locais(modulo)
                    self._json(200, {
                        "status": "ok",
                        "uid": backend.uid,
                        "modulo": modulo,
                        "ultimo_sync": backend._ultimo_sync,
                        "itens": itens,
                    })
                else:
                    self._json(404, {"error": "not_found"})

            def do_POST(self):
                parsed = urlparse(self.path)
                qs = parse_qs(parsed.query)
                if parsed.path == "/sync/now":
                    modulo = (qs.get("modulo") or [None])[0]
                    qtd = backend.sincronizar_agora(modulo)
                    self._json(200, {"enviados": qtd, "ultimo_sync": backend._ultimo_sync})
                elif parsed.path == "/items":
                    body = self._ler_corpo_json()
                    modulo = str(body.get("modulo") or (qs.get("modulo") or [backend.modulo])[0]).lower()
                    item = body.get("item") if isinstance(body.get("item"), dict) else body
                    aplicado = backend.aplicar_item_externo(
                        modulo,
                        item,
                        forcar=True,
                        republicar_nuvem=True,
                    )
                    if aplicado is None:
                        self._json(400, {"status": "error", "error": "item_invalido_ou_nao_suportado"})
                    else:
                        backend._ultimo_sync = _agora_iso()
                        self._json(200, {"status": "ok", "item": aplicado, "ultimo_sync": backend._ultimo_sync})
                elif parsed.path == "/items/delete":
                    body = self._ler_corpo_json()
                    modulo = str(body.get("modulo") or (qs.get("modulo") or [backend.modulo])[0]).lower()
                    item_del = {
                        "id": body.get("id") or body.get("itemId"),
                        "itemIdOriginal": body.get("itemIdOriginal") or body.get("itemId") or body.get("id"),
                        "tipo": body.get("tipo"),
                        "excluido": True,
                        "origem": body.get("origem") or "web",
                        "atualizadoEm": body.get("atualizadoEm") or _agora_iso(),
                    }
                    aplicado = backend.aplicar_item_externo(
                        modulo,
                        item_del,
                        forcar=True,
                        republicar_nuvem=True,
                    )
                    if aplicado is None:
                        self._json(400, {"status": "error", "error": "nao_foi_possivel_excluir"})
                    else:
                        backend._ultimo_sync = _agora_iso()
                        self._json(200, {"status": "ok", "ultimo_sync": backend._ultimo_sync})
                else:
                    self._json(404, {"error": "not_found"})

            def log_message(self, format, *args):
                pass

        host = os.getenv("SYNC_HTTP_HOST", "127.0.0.1")
        try:
            self._httpd = HTTPServer((host, self.porta_http), Handler)
            self._httpd.serve_forever()
        except OSError as exc:
            log.warning("Porta HTTP %s já em uso (%s). Sync continua em segundo plano.", self.porta_http, exc)
