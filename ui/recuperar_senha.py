from PyQt6.QtWidgets import QDialog, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout

from core.firebase_rest import ErroFirebase
from ui.theme import ajustar_janela_na_tela
from ui.util import espera


class JanelaRecuperacao(QDialog):
    """Envia o link oficial de redefinição de senha do Firebase por e-mail."""

    def __init__(self, firebase, email_inicial="", parent=None):
        super().__init__(parent)
        self.firebase = firebase
        self.setWindowTitle("Recuperar senha")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(12)

        info = QLabel(
            "Informe seu e-mail. Enviaremos um link para você criar uma nova senha.<br><br>"
            "<small>Dica: se você trocar a senha por este link e usar um computador novo, "
            "será pedido o seu <b>código de recuperação</b> (mostrado no primeiro acesso).</small>"
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        self.txt_email = QLineEdit(email_inicial)
        self.txt_email.setPlaceholderText("E-mail cadastrado")
        layout.addWidget(self.txt_email)

        btn = QPushButton("Enviar link")
        btn.setObjectName("btnAccent")
        btn.clicked.connect(self.enviar)
        layout.addWidget(btn)

        ajustar_janela_na_tela(self, 400, 270, min_w=320, min_h=220)

    def enviar(self):
        email = self.txt_email.text().strip()
        if not email:
            QMessageBox.warning(self, "Campo vazio", "Informe o e-mail.")
            return
        try:
            with espera():
                self.firebase.enviar_reset_senha(email)
        except ErroFirebase as e:
            if e.codigo.startswith("EMAIL_NOT_FOUND"):
                pass  # não revela se o e-mail existe
            else:
                QMessageBox.warning(self, "Erro", str(e))
                return
        QMessageBox.information(
            self,
            "Verifique seu e-mail",
            "Se o e-mail estiver cadastrado, você receberá o link em instantes.",
        )
        self.accept()
