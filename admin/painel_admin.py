"""Ferramenta LOCAL do administrador para gerar códigos de convite (Simples ou Multi-Sistemas)."""
from __future__ import annotations

import os
import secrets
import string
import sys
from datetime import datetime, timezone
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from core.config import MODULOS_DISPONIVEIS  # noqa: E402

ALFABETO = "".join(c for c in string.ascii_uppercase + string.digits if c not in "O0I1L")


def novo_codigo() -> str:
    bruto = "".join(secrets.choice(ALFABETO) for _ in range(16))
    return "-".join(bruto[i:i + 4] for i in range(0, 16, 4))


class PainelAdmin(QDialog):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.setWindowTitle("Admin — Códigos de Convite (Simples & Multi-Sistemas)")
        self.resize(780, 520)
        self._montar()
        self._carregar()

    def _montar(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(12)

        t = QLabel("Gerenciador de Convites — Acesso Admin (Zero Acesso aos Dados dos Clientes)")
        t.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        lay.addWidget(t)

        barra1 = QHBoxLayout()
        self.cb_plano = QComboBox()
        self.cb_plano.addItem("Plano Individual (1 Sistema)", "simples")
        self.cb_plano.addItem("Plano Especial / Multi-Sistemas (Cliente escolhe)", "multi")
        self.cb_plano.currentIndexChanged.connect(self._ao_mudar_plano)

        self.cb_modulo = QComboBox()
        for k, nome in MODULOS_DISPONIVEIS.items():
            self.cb_modulo.addItem(nome, k)

        self.spin_max = QSpinBox()
        self.spin_max.setRange(1, len(MODULOS_DISPONIVEIS))
        self.spin_max.setValue(1)
        self.spin_max.setEnabled(False)

        self.txt_nota = QLineEdit()
        self.txt_nota.setPlaceholderText("Observação (ex: Clínica Dra. Ana / Estúdio Pilates)")

        btn_gerar = QPushButton("Gerar Código")
        btn_gerar.clicked.connect(self._gerar)

        barra1.addWidget(self.cb_plano)
        barra1.addWidget(self.cb_modulo)
        barra1.addWidget(QLabel("Máx:"))
        barra1.addWidget(self.spin_max)
        barra1.addWidget(self.txt_nota, stretch=1)
        barra1.addWidget(btn_gerar)
        lay.addLayout(barra1)

        self.tabela = QTableWidget(0, 6)
        self.tabela.setHorizontalHeaderLabels(["Código", "Plano", "Módulo / Máx", "Observação", "Status", "Usado por"])
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabela.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.tabela)

        rodape = QHBoxLayout()
        btn_copiar = QPushButton("Copiar selecionado")
        btn_copiar.clicked.connect(self._copiar)
        btn_revogar = QPushButton("Excluir não usado")
        btn_revogar.clicked.connect(self._excluir)
        btn_atualizar = QPushButton("Atualizar")
        btn_atualizar.clicked.connect(self._carregar)
        rodape.addWidget(btn_copiar)
        rodape.addWidget(btn_revogar)
        rodape.addStretch()
        rodape.addWidget(btn_atualizar)
        lay.addLayout(rodape)

    def _ao_mudar_plano(self):
        eh_multi = self.cb_plano.currentData() == "multi"
        self.spin_max.setEnabled(eh_multi)
        self.spin_max.setValue(len(MODULOS_DISPONIVEIS) if eh_multi else 1)
        self.cb_modulo.setEnabled(not eh_multi)

    def _gerar(self):
        formatado = novo_codigo()
        cod = formatado.replace("-", "")
        plano = self.cb_plano.currentData()
        max_s = self.spin_max.value() if plano == "multi" else 1
        modulo = "multi" if plano == "multi" else self.cb_modulo.currentData()

        self.db.collection("convites").document(cod).set({
            "usado": False,
            "plano": plano,
            "modulo": modulo,
            "max_sistemas": max_s,
            "modulos_permitidos": list(MODULOS_DISPONIVEIS.keys()),
            "nota": self.txt_nota.text().strip(),
            "criado_em": datetime.now(timezone.utc),
        })
        self.txt_nota.clear()
        QApplication.clipboard().setText(formatado)
        self._carregar()
        QMessageBox.information(self, "Código gerado", f"Copiado para a área de transferência:

{formatado}")

    def _carregar(self):
        self.tabela.setRowCount(0)
        for doc in self.db.collection("convites").stream():
            d = doc.to_dict() or {}
            cod = "-".join(doc.id[i:i + 4] for i in range(0, len(doc.id), 4))
            r = self.tabela.rowCount()
            self.tabela.insertRow(r)
            plano = d.get("plano", "simples")
            mod_info = f"{d.get('modulo', '')} (até {d.get('max_sistemas', 1)})"
            vals = [
                cod,
                plano.upper(),
                mod_info,
                d.get("nota", ""),
                "Usado" if d.get("usado") else "Disponível",
                d.get("email", ""),
            ]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(str(v))
                if c == 0:
                    it.setData(Qt.ItemDataRole.UserRole, doc.id)
                self.tabela.setItem(r, c, it)

    def _selecionado(self):
        r = self.tabela.currentRow()
        if r < 0:
            return None, None
        return self.tabela.item(r, 0).data(Qt.ItemDataRole.UserRole), self.tabela.item(r, 4).text()

    def _copiar(self):
        r = self.tabela.currentRow()
        if r >= 0:
            QApplication.clipboard().setText(self.tabela.item(r, 0).text())

    def _excluir(self):
        cod, status = self._selecionado()
        if not cod:
            return
        if status == "Usado":
            QMessageBox.warning(self, "Já usado", "Códigos já usados não podem ser removidos.")
            return
        self.db.collection("convites").document(cod).delete()
        self._carregar()


def _conectar_admin(app: QApplication):
    import firebase_admin
    from firebase_admin import credentials, firestore

    cred_path = os.getenv("FIREBASE_ADMIN_CREDENTIALS", "").strip()
    if not cred_path:
        for candidato in [RAIZ / "config" / "firebase-key.json", RAIZ / "firebase-key.json"]:
            if candidato.is_file():
                cred_path = str(candidato)
                break
    if not cred_path or not Path(cred_path).is_file():
        cred_path, _ = QFileDialog.getOpenFileName(
            None, "Selecione a chave de serviço do Firebase (Admin)", str(RAIZ), "JSON (*.json)"
        )
    if not cred_path:
        sys.exit(0)
    firebase_admin.initialize_app(credentials.Certificate(cred_path))
    return firestore.client()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    db = _conectar_admin(app)
    PainelAdmin(db).exec()
