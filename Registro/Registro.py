import sys
import os
import re
from pathlib import Path
import sqlite3

from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel,
                               QLineEdit, QCheckBox, QPushButton, QMessageBox)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette, QColor

# 🟡 Determinar ruta de la base de datos


from config import DB_PATH as db_path
from database.seguridad import hash_password


# 🛠 Asegurar creación de la tabla usuarios
def init_db():
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                identification TEXT NOT NULL UNIQUE,
                role TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )
        """)
        conn.commit()
    except Exception as e:
        print(f"[Error init_db]: {e}")
    finally:
        conn.close()

def registrar_usuario(name, identification, email, password, role="Nutricionista"):
    init_db()  # ← Se asegura de que la tabla exista
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM usuarios WHERE email = ? OR identification = ?", (email, identification))
        if cursor.fetchone():
            return False, "Ya existe un usuario con ese correo o identificación."

        cursor.execute("""
            INSERT INTO usuarios (name, identification, role, email, password)
            VALUES (?, ?, ?, ?, ?)
        """, (name, identification, role, email, hash_password(password)))

        conn.commit()
        return True, "Usuario registrado exitosamente."

    except Exception as e:
        return False, f"Error al registrar usuario: {e}"
    finally:
        conn.close()

# ================= INTERFAZ =================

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
        background-color: #f0f0f7;
        font-size: 14px;
        color: #000000;
    }
    QLineEdit::placeholder {
        color: #888;
    }
    QCheckBox {
        color: #000000;
        font-size: 12px;
    }
    QLabel {
        color: #000000;
    }
    .link-button {
        color: #1e88e5;
        font-size: 12px;
        background: none;
        border: none;
        padding: 5px;
        text-decoration: none;
    }
    .link-button:hover {
        text-decoration: underline;
    }
"""

class RegisterWindow(QMainWindow):
    def __init__(self, login_window=None):
        super().__init__()
        self.login_window = login_window
        self.setup_ui()

    def setup_ui(self):
        self.setWindowTitle("NutriClinicIMB - Registro")
        self.setGeometry(200, 200, 400, 600)
        self.setStyleSheet(STYLESHEET)

        palette = QPalette()
        palette.setColor(QPalette.Window, QColor("#e0f2f7"))
        palette.setColor(QPalette.WindowText, QColor("#000000"))
        palette.setColor(QPalette.Text, QColor("#000000"))
        palette.setColor(QPalette.Button, QColor("#26A69A"))
        palette.setColor(QPalette.ButtonText, QColor("#ffffff"))
        self.setPalette(palette)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        title = QLabel("Registro de Nuevo Usuario")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        main_layout.addWidget(title)

        subtitle = QLabel("Complete los campos para registrarse")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("font-size: 14px; color: #666;")
        main_layout.addWidget(subtitle)

        form_container = QWidget()
        form_layout = QVBoxLayout(form_container)
        form_layout.setSpacing(15)

        self.name_input = self.add_form_field(form_layout, "Nombre completo", "Ingresa tu nombre completo")
        self.id_input = self.add_form_field(form_layout, "Número de identificación", "Ingresa tu número de identificación")
        self.email_input = self.add_form_field(form_layout, "E-mail", "Ingresa tu email")
        self.password_input = self.add_form_field(form_layout, "Contraseña", "Ingresa tu contraseña", password=True)
        self.confirm_password_input = self.add_form_field(form_layout, "Confirmar contraseña", "Confirma tu contraseña", password=True)

        main_layout.addWidget(form_container, alignment=Qt.AlignCenter)

        self.terms_checkbox = QCheckBox("Acepto los términos y políticas de privacidad")
        main_layout.addWidget(self.terms_checkbox, alignment=Qt.AlignCenter)

        self.register_button = QPushButton("Completar Registro")
        self.register_button.clicked.connect(self.complete_registration)
        self.register_button.setFixedWidth(300)
        main_layout.addWidget(self.register_button, alignment=Qt.AlignCenter)

        back_to_login = QPushButton("¿Ya tienes cuenta? Inicia sesión")
        back_to_login.setStyleSheet(".link-button")
        back_to_login.setCursor(Qt.PointingHandCursor)
        back_to_login.clicked.connect(self.back_to_login)
        main_layout.addWidget(back_to_login, alignment=Qt.AlignCenter)

        footer = QLabel("NutriClinicIMB - 2025")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("font-size: 12px; color: #666;")
        main_layout.addWidget(footer)

    def add_form_field(self, layout, label_text, placeholder, password=False):
        label = QLabel(label_text)
        label.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(label)
        line_edit = QLineEdit()
        line_edit.setPlaceholderText(placeholder)
        line_edit.setFixedWidth(300)
        if password:
            line_edit.setEchoMode(QLineEdit.Password)
        layout.addWidget(line_edit)
        return line_edit

    def validate_email(self, email):
        return bool(re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email))

    def validate_password(self, password):
        password = password.strip()
        if len(password) < 8:
            return False, "La contraseña debe tener al menos 8 caracteres."
        if not re.search(r'[A-Z]', password):
            return False, "Debe contener una letra mayúscula."
        if not re.search(r'[0-9]', password):
            return False, "Debe contener un número."
        if not re.search(r'[+*_\-!@#$%^&*(),.?\":{}|<>]', password):
            return False, "Debe tener un carácter especial."
        return True, ""

    def validate_identification(self, identification):
        identification = identification.strip()
        if not identification.isdigit():
            return False, "Debe ser numérico."
        if not (8 <= len(identification) <= 10):
            return False, "Debe tener entre 8 y 10 dígitos."
        return True, ""

    def complete_registration(self):
        name = self.name_input.text().strip()
        identification = self.id_input.text().strip()
        email = self.email_input.text().strip()
        password = self.password_input.text().strip()
        confirm_password = self.confirm_password_input.text().strip()
        terms_accepted = self.terms_checkbox.isChecked()

        if not all([name, identification, email, password, confirm_password]):
            QMessageBox.warning(self, "Error", "Completa todos los campos.")
            return
        if not self.validate_email(email):
            QMessageBox.warning(self, "Error", "Correo inválido.")
            return
        valid_id, id_msg = self.validate_identification(identification)
        if not valid_id:
            QMessageBox.warning(self, "Error", id_msg)
            return
        valid_pass, pass_msg = self.validate_password(password)
        if not valid_pass:
            QMessageBox.warning(self, "Error", pass_msg)
            return
        if password != confirm_password:
            QMessageBox.warning(self, "Error", "Las contraseñas no coinciden.")
            return
        if not terms_accepted:
            QMessageBox.warning(self, "Error", "Debes aceptar los términos.")
            return

        exito, mensaje = registrar_usuario(name, identification, email, password)
        if exito:
            QMessageBox.information(self, "Éxito", mensaje)
            self.close()
            if self.login_window:
                self.login_window.show()
        else:
            QMessageBox.warning(self, "Error", mensaje)

    def back_to_login(self):
        self.close()
        if self.login_window:
            self.login_window.show()

# ================= EJECUCIÓN =================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = RegisterWindow()
    window.show()
    sys.exit(app.exec())
