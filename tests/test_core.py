"""Testes unitários do núcleo: criptografia, anonimização, convites multi-sistema e backup."""
from __future__ import annotations

import os
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

os.environ.setdefault("PSC_KEYSTORE", "arquivo")

from core import crypto, keystore  # noqa: E402
from core.backup import BackupInvalido, ServicoBackup  # noqa: E402
from core.contas import ChaveIndisponivel, CodigoInvalido, SemLicenca, ServicoConta  # noqa: E402
from core.paths import caminho_banco  # noqa: E402
from core.sessao import backup_vencido, marcar_backup_feito  # noqa: E402
from data.database import BancoDeDados  # noqa: E402
from tests.fakes import FakeFirebase  # noqa: E402


@pytest.fixture(autouse=True)
def _data_dir_isolado(tmp_path, monkeypatch):
    monkeypatch.setenv("PSC_DATA_DIR", str(tmp_path))
    yield


def test_cripto_e_arquivo_recuperacao(tmp_path):
    chave = crypto.gerar_chave()
    arq = crypto.exportar_arquivo_recuperacao(tmp_path / "rec.json", "a@b.com", "u1", chave)
    assert crypto.importar_arquivo_recuperacao(arq) == chave


def test_anonimizacao_clinica_e_sanitizacao_bancaria(tmp_path):
    db_psi = BancoDeDados(caminho=tmp_path / "psi.db", modulo="psicanalise")
    db_psi.conexao.execute(
        "INSERT INTO pacientes_psicanalise (nome, cpf, telefone, observacoes_clinicas) VALUES ('João Silva', '123.456.789-00', '27999990000', 'Nota sigilosa')"
    )
    db_psi.conexao.commit()
    snap = db_psi.exportar_snapshot()
    db_psi.fechar_conexao()

    anon = crypto.anonimizar_snapshot_sqlite(snap, "psicanalise", segredo_local=b"x" * 32)
    tmp_check = tmp_path / "check.db"
    tmp_check.write_bytes(anon)
    con = sqlite3.connect(tmp_check)
    nome, cpf, obs = con.execute("SELECT nome, cpf, observacoes_clinicas FROM pacientes_psicanalise").fetchone()
    con.close()
    assert nome.startswith("PAC-") and "João" not in nome
    assert cpf.startswith("DOC-")
    assert obs == "[ANONIMIZADO]"

    db_pes = BancoDeDados(caminho=tmp_path / "pes.db", modulo="pessoal")
    db_pes.conexao.execute("INSERT INTO contas_bancarias_pessoal (instituicao, tipo_conta) VALUES ('Nubank', 'CC')")
    db_pes.conexao.execute("INSERT INTO conexoes_bancarias (conta_id, provedor, token_acesso, status) VALUES (1, 'Nubank', 'TOKEN_SECRETO_123', 'Conectado')")
    db_pes.conexao.commit()
    snap_pes = db_pes.exportar_snapshot()
    db_pes.fechar_conexao()

    san = crypto.anonimizar_snapshot_sqlite(snap_pes, "pessoal", segredo_local=b"x" * 32)
    tmp_pes = tmp_path / "check_pes.db"
    tmp_pes.write_bytes(san)
    con2 = sqlite3.connect(tmp_pes)
    tok, st = con2.execute("SELECT token_acesso, status FROM conexoes_bancarias").fetchone()
    con2.close()
    assert tok is None
    assert st == "Requer reconexão"


def test_registro_convite_multi_sistema():
    fb = FakeFirebase()
    fb.doc_set("convites/MULTI12345678901", {
        "usado": False,
        "plano": "multi",
        "modulo": "multi",
        "max_sistemas": 3,
        "modulos_permitidos": ["petshop", "pilates", "psicanalise", "pessoal"],
    })
    sc = ServicoConta(fb)
    perfil = sc.registrar("cliente@teste.com", "senhaForte1", "MULTI-1234-5678-901", modulos_escolhidos=["pilates", "psicanalise"])
    assert perfil.modulos_habilitados == ["pilates", "psicanalise"]
    assert perfil.modulo == "pilates"

    # Adiciona 3º sistema dentro do limite do plano sem precisar de novo código
    sc.adicionar_modulo_perfil(perfil, "pessoal")
    assert "pessoal" in perfil.modulos_habilitados


def test_backup_por_modulo_e_rotacao(tmp_path):
    fb = FakeFirebase()
    chave = crypto.gerar_chave()
    bkp = ServicoBackup(fb, "u1", chave, "2.0.0", modulo="pilates")
    db = BancoDeDados(caminho=caminho_banco("u1", "pilates"), modulo="pilates")
    db.conexao.execute(
        "INSERT INTO alunos_pilates (nome, data_inicio, tipo_modalidade, tipo_aula) VALUES ('Ana', '2026-12-01', 'Clássico', 'Aparelho')"
    )
    db.conexao.commit()

    vid = bkp.enviar(db.exportar_snapshot())
    db.conexao.execute("DELETE FROM alunos_pilates")
    db.conexao.commit()

    db.restaurar_de_bytes(bkp.baixar(vid))
    nome_restaurado = db.conexao.execute("SELECT nome FROM alunos_pilates").fetchone()[0]
    assert nome_restaurado.startswith("ALU-")
    db.fechar_conexao()
