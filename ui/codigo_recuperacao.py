"""Janela exibida quando a chave do cliente é criada: permite salvar em arquivo."""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from core import crypto
from ui.components import BotaoPrincipal, COR_FUNDO_CREME, COR_TEXTO_ESCURO


class DialogoCodigoRecuperacao(QDialog):
    def __init__(self, codigo: str, parent=None, email: str = "", uid: str = "", chave: bytes | None = None):
        super().__init__(parent)
        self.codigo = codigo
        self.email = email
        self.uid = uid
        self.chave = chave
        self.setWindowTitle("Chave Exclusiva do Cliente")
        self.setFixedSize(500, 390)
        self.setStyleSheet(f"background-color: {COR_FUNDO_CREME};")
        self._montar()

    def _montar(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)

        titulo = QLabel("Salve sua Chave Exclusiva de Recuperação")
        titulo.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        titulo.setStyleSheet(f"color: {COR_TEXTO_ESCURO};")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(titulo)

        aviso = QLabel(
            "Seus dados são criptografados exclusivamente com a SUA chave. "
            "Nem o administrador possui acesso a ela. Se você esquecer a senha "
            "e trocar de aparelho, precisará deste código ou do arquivo de chave."
        )
        aviso.setWordWrap(True)
        aviso.setStyleSheet("color: #5C534E; font-size: 11px;")
        lay.addWidget(aviso)

        caixa = QLabel(self.codigo)
        caixa.setWordWrap(True)
        caixa.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        caixa.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caixa.setFont(QFont("Courier New", 11, QFont.Weight.Bold))
        caixa.setStyleSheet(
            "background: white; color: #3A3530; padding: 14px; "
            "border: 1px solid #D1C7BD; border-radius: 6px;"
        )
        lay.addWidget(caixa)

        botoes_arq = QHBoxLayout()
        btn_copiar = QPushButton("📋 Copiar Código")
        btn_copiar.setStyleSheet(
            "background-color: #D1C7BD; color: #3A3530; font-weight: bold; padding: 8px 12px; border-radius: 6px;"
        )
        btn_copiar.clicked.connect(self._copiar)
        botoes_arq.addWidget(btn_copiar)

        if self.chave is not None:
            btn_salvar_arq = QPushButton("💾 Salvar Arquivo de Chave (.json)")
            btn_salvar_arq.setStyleSheet(
                "background-color: #2980B9; color: white; font-weight: bold; padding: 8px 12px; border-radius: 6px;"
            )
            btn_salvar_arq.clicked.connect(self._salvar_arquivo)
            botoes_arq.addWidget(btn_salvar_arq)

        lay.addLayout(botoes_arq)

        self.chk_confirmo = QCheckBox("Guardei meu código ou arquivo de chave em local seguro.")
        self.chk_confirmo.setStyleSheet("color: #3A3530;")
        self.chk_confirmo.toggled.connect(lambda ok: self.btn_ok.setEnabled(ok))
        lay.addWidget(self.chk_confirmo)

        self.btn_ok = BotaoPrincipal("Continuar")
        self.btn_ok.setEnabled(False)
        self.btn_ok.clicked.connect(self.accept)
        lay.addWidget(self.btn_ok)

    def _copiar(self):
        QApplication.clipboard().setText(self.codigo)

    def _salvar_arquivo(self):
        arq, _ = QFileDialog.getSaveFileName(
            self, "Salvar Arquivo de Chave", f"chave_recuperacao_{self.uid[:8]}.json", "Arquivo de Chave (*.json)"
        )
        if not arq or self.chave is None:
            return
        crypto.exportar_arquivo_recuperacao(arq, self.email, self.uid, self.chave)
        self.chk_confirmo.setChecked(True)
        QMessageBox.information(self, "Salvo", f"Arquivo de chave salvo em:
{arq}")
