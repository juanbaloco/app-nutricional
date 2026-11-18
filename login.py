import sys
import sqlite3
from pathlib import Path


from config import DB_PATH as db_path
from database.seguridad import verify_password


from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette, QColor

# 💡 Importaciones locales
from Registro.Registro import RegisterWindow
from Inicio_seccion.olvidaste_tu_contrasena import ForgotPasswordWindow
from Dashboard.dashboard import DashboardWindow

# 🎨 Estilos globales
STYLESHEET = """
    QWidget {
        background-color: #e0f2f7;
        color: #000000;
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
    QLineEdit {
        padding: 8px;
        border: 1px solid #ccc;
        border-radius: 5px;
        background-color: #f0f0f7;
        font-size: 14px;
    }
    QLineEdit::placeholder {
        color: #888;
    }
    QLabel {
        color: #000000;
    }
    .link-button {
        color: #1e88e5;
        font-size: 13px;
        background: none;
        border: none;
        padding: 5px;
    }
    .link-button:hover {
        text-decoration: underline;
    }
"""

class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        init_db()  # ⚠️ Asegura que la tabla se cree antes de cualquier acción
        self.setup_ui()

    def setup_ui(self):
        self.setWindowTitle("NutriClinicIMB - Inicio de Sesión")
        self.setGeometry(200, 200, 400, 500)
        self.setStyleSheet(STYLESHEET)

        palette = QPalette()
        palette.setColor(QPalette.Window, QColor("#e0f2f7"))
        palette.setColor(QPalette.Button, QColor("#26A69A"))
        palette.setColor(QPalette.ButtonText, QColor("#ffffff"))
        self.setPalette(palette)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(20)

        title = QLabel("NutriClinicIMB")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(title)

        # 📧 Email
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("E-mail")
        layout.addWidget(self.email_input)

        # 🔒 Contraseña
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Contraseña")
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password_input)

        # 🔓 Botón login
        login_btn = QPushButton("Iniciar Sesión")
        login_btn.clicked.connect(self.login)
        layout.addWidget(login_btn)

        # 🔗 Accesos
        forgot_btn = QPushButton("¿Olvidaste tu contraseña?")
        forgot_btn.setStyleSheet(".link-button")
        forgot_btn.clicked.connect(self.open_forgot_password)
        layout.addWidget(forgot_btn)

        register_btn = QPushButton("¿No tienes cuenta? Regístrate")
        register_btn.setStyleSheet(".link-button")
        register_btn.clicked.connect(self.open_register)
        layout.addWidget(register_btn)

        # 📅 Footer
        footer = QLabel("NutriClinicIMB - 2025")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("font-size: 12px; color: #666;")
        layout.addWidget(footer)

    def login(self):
        email = self.email_input.text().strip()
        password = self.password_input.text().strip()

        if email and password:
            exito, mensaje, usuario = autenticar_usuario(email, password)
            if exito:
                QMessageBox.information(self, "Éxito", mensaje)
                self.dashboard = DashboardWindow(user_name=usuario.name, db_path=db_path)
                self.dashboard.show()
                self.close()
            else:
                QMessageBox.warning(self, "Error", mensaje)
        else:
            QMessageBox.warning(self, "Error", "Por favor ingrese email y contraseña.")

    def open_register(self):
        self.register_window = RegisterWindow(login_window=self)
        self.register_window.show()

    def open_forgot_password(self):
        self.forgot_window = ForgotPasswordWindow()
        self.forgot_window.show()

# 🔐 Función de autenticación
def autenticar_usuario(email, password):
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name, email, password FROM usuarios WHERE email = ?", (email,))
        row = cursor.fetchone()
        if row and verify_password(password, row[2]):
            class Usuario:
                def __init__(self, name):
                    self.name = name
            return True, "Inicio de sesión exitoso.", Usuario(row[0])
        return False, "Correo o contraseña incorrectos.", None
    except Exception as e:
        return False, f"Error al autenticar: {e}", None
    finally:
        conn.close()

# 🧱 Inicializar base si no existe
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
        print(f"[ERROR DB INIT] {e}")
    finally:
        conn.close()

# 🏁 Ejecutar aplicación
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = LoginWindow()
    window.show()
    sys.exit(app.exec())
