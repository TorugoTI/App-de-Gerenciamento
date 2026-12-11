from PyQt6.QtWidgets import QDialog, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout

from core.firebase_rest import ErroFirebase
from ui.util import espera


class JanelaRecuperacao(QDialog):
    """Envia o link oficial de redefinição de senha do Firebase por e-mail."""

    def __init__(self, firebase, email_inicial="", parent=None):
        super().__init__(parent)
        self.firebase = firebase
        self.setWindowTitle("Recuperar senha")
        self.setFixedSize(380, 260)
        self.setStyleSheet("background-color: #EFECE6;")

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
        self.txt_email.setStyleSheet("padding: 10px; border: 1px solid #D1C7BD; border-radius: 6px; background: white;")
        layout.addWidget(self.txt_email)

        btn = QPushButton("Enviar link")
        btn.setStyleSheet("background-color: #8CA485; color: white; font-weight: bold; padding: 12px; border-radius: 6px; border: none;")
        btn.clicked.connect(self.enviar)
        layout.addWidget(btn)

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
        QMessageBox.information(self, "Verifique seu e-mail",
                                "Se o e-mail estiver cadastrado, você receberá o link em instantes.")
        self.accept()
