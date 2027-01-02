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
from ui.components import BotaoPrincipal
from ui.theme import ajustar_janela_na_tela


class DialogoCodigoRecuperacao(QDialog):
    def __init__(self, codigo: str, parent=None, email: str = "", uid: str = "", chave: bytes | None = None):
        super().__init__(parent)
        self.codigo = codigo
        self.email = email
        self.uid = uid
        self.chave = chave
        self.setWindowTitle("Chave Exclusiva do Cliente")
        self._montar()
        ajustar_janela_na_tela(self, 520, 410, min_w=380, min_h=330)

    def _montar(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)

        titulo = QLabel("Salve sua Chave Exclusiva de Recuperação")
        titulo.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(titulo)

        aviso = QLabel(
            "Seus dados são criptografados exclusivamente com a SUA chave. "
            "Nem o administrador possui acesso a ela. Se você esquecer a senha "
            "e trocar de aparelho, precisará deste código ou do arquivo de chave."
        )
        aviso.setObjectName("lblMuted")
        aviso.setWordWrap(True)
        lay.addWidget(aviso)

        caixa = QLabel(self.codigo)
        caixa.setObjectName("caixaCodigo")
        caixa.setWordWrap(True)
        caixa.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        caixa.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caixa.setFont(QFont("Courier New", 11, QFont.Weight.Bold))
        lay.addWidget(caixa)

        botoes_arq = QHBoxLayout()
        btn_copiar = QPushButton("📋 Copiar Código")
        btn_copiar.clicked.connect(self._copiar)
        botoes_arq.addWidget(btn_copiar)

        if self.chave is not None:
            btn_salvar_arq = QPushButton("💾 Salvar Arquivo de Chave (.json)")
            btn_salvar_arq.setObjectName("btnAzul")
            btn_salvar_arq.clicked.connect(self._salvar_arquivo)
            botoes_arq.addWidget(btn_salvar_arq)

        lay.addLayout(botoes_arq)

        self.chk_confirmo = QCheckBox("Guardei meu código ou arquivo de chave em local seguro.")
        self.chk_confirmo.toggled.connect(lambda ok: self.btn_ok.setEnabled(ok))
        lay.addWidget(self.chk_confirmo)

        self.btn_ok = BotaoPrincipal("Continuar")
        self.btn_ok.setObjectName("btnAccent")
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
        QMessageBox.information(self, "Salvo", f"Arquivo de chave salvo em:\n{arq}")
