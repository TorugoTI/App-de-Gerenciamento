"""Testes de fumaça das telas de todos os 4 módulos."""
from __future__ import annotations

import os
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("PSC_KEYSTORE", "arquivo")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from core.backup import ServicoBackup  # noqa: E402
from core.contas import ServicoConta  # noqa: E402
from core.sessao import Sessao  # noqa: E402
from data.database import BancoDeDados  # noqa: E402
from tests.fakes import FakeFirebase  # noqa: E402
from ui.login import TelaLogin  # noqa: E402
from ui.menu import MenuPrincipalWindow  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _isolado(tmp_path, monkeypatch):
    monkeypatch.setenv("PSC_DATA_DIR", str(tmp_path))
    yield


def test_todos_modulos_abrem_sem_erro(qapp):
    fb = FakeFirebase()
    fb.doc_set("convites/ABCD1234EFGH5678", {
        "usado": False,
        "plano": "multi",
        "modulo": "multi",
        "max_sistemas": 4,
    })
    sc = ServicoConta(fb)
    perfil = sc.registrar(
        "a@b.com", "senha1234", "ABCD-1234-EFGH-5678",
        modulos_escolhidos=["petshop", "pilates", "psicanalise", "pessoal"]
    )
    sessao = Sessao(
        perfil=perfil,
        firebase=fb,
        contas=sc,
        backup=ServicoBackup(fb, perfil.uid, perfil.chave, "2.0.0", modulo=perfil.modulo),
        modulo_ativo=perfil.modulo,
    )
    janela = MenuPrincipalWindow(sessao=sessao, modo_demo=False)
    for idx in range(janela.cb_seletor_sistema.count()):
        janela.cb_seletor_sistema.setCurrentIndex(idx)
    janela.close()
