import sys
import re
import sqlite3
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette, QColor

from pathlib import Path


from config import DB_PATH as db_path
from database.seguridad import hash_password


STYLESHEET = """
    QWidget {
        background-color: #e0f2f7;
        color: #000000;
    }
    QMainWindow {
        background-color: #e0f2f7;
    }
    QPushButton {
        background-color: #26A69A;
        color: white;
        border: none;
        padding: 10px 15px;
        border-radius: 5px;
        font-weight: bold;
    }
    QPushButton:hover {
        background-color: #00695C;
    }
    QPushButton:disabled {
        background-color: #cccccc;
    }
    QLineEdit {
        padding: 8px;
        border: 1px solid #ccc;
        border-radius: 5px;
        background-color: #f0f0f0;
        font-size: 14px;
        color: #000000;
    }
    QLineEdit::placeholder {
        color: #888;
    }
    QLabel {
        color: #000000;
    }
"""

class ForgotPasswordWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setup_ui()

    def setup_ui(self):
        self.setWindowTitle("NutriClinicIMB - Olvidaste tu Contraseña")
        self.setGeometry(200, 200, 400, 450)
        self.setStyleSheet(STYLESHEET)

        palette = QPalette()
        palette.setColor(QPalette.Window, QColor("#e0f2f7"))
        palette.setColor(QPalette.Text, QColor("#000000"))
        self.setPalette(palette)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        title = QLabel("Recuperar Contraseña")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        main_layout.addWidget(title)

        subtitle = QLabel("Ingresa tu email para recuperar tu contraseña")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("font-size: 14px; color: #666;")
        main_layout.addWidget(subtitle)

        # Email container
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Ingresa tu email")
        self.email_input.setFixedWidth(300)
        self.send_button = QPushButton("Enviar")
        self.send_button.clicked.connect(self.verify_email)

        main_layout.addWidget(self.email_input, alignment=Qt.AlignCenter)
        main_layout.addWidget(self.send_button, alignment=Qt.AlignCenter)

        # Password container (oculto inicialmente)
        self.new_password_input = QLineEdit()
        self.new_password_input.setPlaceholderText("Ingresa tu nueva contraseña")
        self.new_password_input.setEchoMode(QLineEdit.Password)
        self.new_password_input.setFixedWidth(300)
        self.new_password_input.hide()

        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setPlaceholderText("Confirma tu nueva contraseña")
        self.confirm_password_input.setEchoMode(QLineEdit.Password)
        self.confirm_password_input.setFixedWidth(300)
        self.confirm_password_input.hide()

        self.save_button = QPushButton("Guardar Contraseña")
        self.save_button.clicked.connect(self.save_new_password)
        self.save_button.hide()

        main_layout.addWidget(self.new_password_input, alignment=Qt.AlignCenter)
        main_layout.addWidget(self.confirm_password_input, alignment=Qt.AlignCenter)
        main_layout.addWidget(self.save_button, alignment=Qt.AlignCenter)

        footer = QLabel("NutriClinicIMB - 2025")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("font-size: 12px; color: #666;")
        main_layout.addWidget(footer)

    def validate_email(self, email):
        pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        return re.match(pattern, email)

    def validate_password(self, password):
        if len(password) < 8:
            return False, "La contraseña debe tener al menos 8 caracteres."
        if not re.search(r'[A-Z]', password):
            return False, "Debe contener una letra mayúscula."
        if not re.search(r'[0-9]', password):
            return False, "Debe contener un número."
        if not re.search(r'[+*_\-!@#$%^&*(),.?":{}|<>]', password):
            return False, "Debe tener un carácter especial."
        return True, ""

    def verify_email(self):
        email = self.email_input.text().strip()
        if not self.validate_email(email):
            QMessageBox.warning(self, "Error", "Correo inválido.")
            return

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM usuarios WHERE email = ?", (email,))
            user = cursor.fetchone()
            if user:
                self.current_email = email
                QMessageBox.information(self, "Éxito", "Correo verificado. Ingresa tu nueva contraseña.")
                self.new_password_input.show()
                self.confirm_password_input.show()
                self.save_button.show()
                self.email_input.setEnabled(False)
                self.send_button.setEnabled(False)
            else:
                QMessageBox.warning(self, "Error", "Correo no registrado.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error: {str(e)}")
        finally:
            conn.close()

    def save_new_password(self):
        password = self.new_password_input.text().strip()
        confirm = self.confirm_password_input.text().strip()

        if password != confirm:
            QMessageBox.warning(self, "Error", "Las contraseñas no coinciden.")
            return

        valid, message = self.validate_password(password)
        if not valid:
            QMessageBox.warning(self, "Error", message)
            return

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("UPDATE usuarios SET password = ? WHERE email = ?", (hash_password(password), self.current_email))
            conn.commit()
            QMessageBox.information(self, "Éxito", "Contraseña actualizada correctamente.")
            self.close()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo actualizar: {str(e)}")
        finally:
            conn.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = ForgotPasswordWindow()
    window.show()
    sys.exit(app.exec())
