import sys
from pathlib import Path
import json
import re
from datetime import datetime
import sqlite3
from contextlib import contextmanager
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QLineEdit, QFormLayout, QInputDialog, QComboBox,
    QDateEdit, QFileDialog, QScrollArea  # ← Agregado QScrollArea
)
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QPalette, QColor, QPainter, QImage
from PySide6.QtCharts import QChart, QChartView, QLineSeries, QValueAxis
from PySide6.QtWidgets import QSizePolicy


from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from PySide6.QtWidgets import QFileDialog
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")

from config import DB_PATH as db_path, PROJECT_ROOT as project_root



# Configurar el directorio raíz del proyecto


# Estilos centralizados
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
    QLineEdit, QDateEdit, QComboBox {
        padding: 8px;
        border: 1px solid #ccc;
        border-radius: 5px;
        background-color: #f0f0f7;
        font-size: 14px;
        color: #000000;
    }
    QLineEdit[valid="false"] {
        border: 2px solid #e53935;
    }
    QTableWidget {
        background-color: white;
        border: 1px solid #ccc;
        border-radius: 5px;
        selection-background-color: #bbdefb;
        selection-color: black;
    }
    QHeaderView::section {
        background-color: #e0e0e0;
        padding: 8px;
        font-weight: bold;
        border-bottom: 1px solid #ccc;
        color: #000000;
    }
    QTableWidget::item {
        padding: 5px;
        color: #000000;
    }
    QLabel {
        color: #000000;
    }
"""

# Datos de Fenton (simulados como JSON; idealmente cargar desde archivo externo)
FENTON_DATA = {
    
    "edad": list(range(22, 51)),
    "peso": {
        "p3": [0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.15, 1.25, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6],
        "p50": [0.50, 0.60, 0.70, 0.80, 0.90, 1.0,  1.1,  1.2,  1.35, 1.55, 1.75, 1.95, 2.2, 2.45, 2.7, 2.95, 3.2, 3.45, 3.7, 3.95, 4.2, 4.35, 4.5, 4.6, 4.7, 4.8, 4.9, 5.0, 5.1],
        "p97": [0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.2,  1.35, 1.5,  1.7,  1.9,  2.1,  2.4, 2.7,  3.0, 3.3, 3.6, 3.9, 4.2, 4.5, 4.8, 5.0, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8]
    },
    "longitud": {
        "p3": [29.0, 30.0, 31.0, 32.0, 33.5, 35.0, 36.5, 38.0, 39.5, 41.0, 42.5, 44.0, 45.5, 47.0, 48.5, 50.0, 51.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0, 60.0, 61.0, 62.0, 63.0],
        "p50": [30.0, 31.0, 32.0, 33.0, 34.5, 36.0, 37.5, 39.0, 40.5, 42.0, 43.5, 45.0, 46.5, 48.0, 49.5, 51.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0, 60.0, 61.0, 62.0, 63.0, 64.0],
        "p97": [31.0, 32.0, 33.0, 34.0, 35.5, 37.0, 38.5, 40.0, 41.5, 43.0, 44.5, 46.0, 47.5, 49.0, 50.5, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0, 60.0, 61.0, 62.0, 63.0, 64.0, 65.0]
    },
    "pc": {
        "p3": [21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0, 30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 38.5, 39.0, 39.5, 40.0, 40.5, 41.0, 41.5, 42.0, 42.5, 43.0, 43.5],
        "p50": [22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0, 30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 39.0, 39.5, 40.0, 40.5, 41.0, 41.5, 42.0, 42.5, 43.0, 43.5, 44.0, 44.5],
        "p97": [23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0, 30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 39.0, 40.0, 40.5, 41.0, 41.5, 42.0, 42.5, 43.0, 43.5, 44.0, 44.5, 45.0, 45.5]
    } 
}

class DashboardWindow(QMainWindow):
    """Ventana principal de NutriClinicIMB para gestión nutricional de neonatos y niños."""
    
    def __init__(self, user_name="Ana Ruiz",db_path=db_path):
        """Inicializa la ventana principal con la interfaz y la base de datos."""
        super().__init__()
        self.setWindowTitle("NutriClinicIMB - Dashboard")
        self.setGeometry(100, 100, 1000, 600)
        self.user_name = user_name
        self.db_path = db_path
        self.init_db()

        # Configurar paleta y estilo
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor("#e0f2f7"))
        palette.setColor(QPalette.WindowText, QColor("#000000"))
        palette.setColor(QPalette.Text, QColor("#000000"))
        palette.setColor(QPalette.Button, QColor("#26A69A"))
        palette.setColor(QPalette.ButtonText, QColor("#ffffff"))
        self.setPalette(palette)
        self.setStyleSheet(STYLESHEET)

        # Configurar widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Barra lateral
        sidebar = self.create_sidebar()
        main_layout.addWidget(sidebar)

        # Área de contenido
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        main_layout.addWidget(self.content)

        # Mostrar pacientes por defecto
        self.mostrar_pacientes()

    def init_db(self):
        """Inicializa la base de datos SQLite y crea tablas si no existen."""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()

                # Crear tabla pacientes
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS pacientes (
                        cedula TEXT PRIMARY KEY,
                        nombre TEXT NOT NULL,
                        fecha_nac TEXT NOT NULL,
                        edad TEXT,
                        sexo TEXT NOT NULL,
                        tipo TEXT NOT NULL,
                        edad_gestacional TEXT,
                        talla_nacer TEXT,
                        peso_nacer TEXT,
                        pc_nacer TEXT,
                        enfermedad TEXT,
                        detalles_enfermedad TEXT
                    )
                """)

                # Crear tabla alimentos
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS alimentos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nombre TEXT NOT NULL,
                        calorias TEXT NOT NULL,
                        proteinas TEXT NOT NULL,
                        carbohidratos TEXT NOT NULL,
                        grasas TEXT NOT NULL
                    )
                """)

                # Crear tabla medidas antropométricas
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS medidas_antropometricas (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        cedula TEXT NOT NULL,
                        peso REAL NOT NULL,
                        altura REAL NOT NULL,
                        circunferencia_cabeza REAL NOT NULL,
                        fecha TEXT NOT NULL,
                        FOREIGN KEY (cedula) REFERENCES pacientes (cedula)
                    )
                """)
                # Crear tabla mediciones
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS mediciones (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT NOT NULL,
                        patient_id TEXT NOT NULL,
                        height REAL,
                        weight REAL,
                        waist REAL,
                        hip REAL,
                        triceps REAL,
                        subscapular REAL,
                        FOREIGN KEY (patient_id) REFERENCES pacientes (cedula)
                    )
                """)
                # Crear tabla planes alimenticios
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS planes_alimenticios (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        cedula TEXT NOT NULL,
                        alimento_id INTEGER NOT NULL,
                        cantidad REAL NOT NULL,
                        FOREIGN KEY (cedula) REFERENCES pacientes (cedula),
                        FOREIGN KEY (alimento_id) REFERENCES alimentos (id)
                    )
                """)
                # Crear tabla usuarios
                # Dentro de init_db()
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

                # Insertar datos iniciales si las tablas están vacías
                cursor.execute("SELECT COUNT(*) FROM pacientes")
                if cursor.fetchone()[0] == 0:
                    pacientes_iniciales = [
                        ("12345678", "Santiago Silva", "1986-07-15", "38", "Masculino", "P", None, None, None, None, None, None),
                        ("87654321", "Sofía Morales", "1995-01-22", "30", "Femenino", "P", None, None, None, None, None, None),
                        ("99999999", "Ana López", "2025-05-20", "N/A", "Femenino", "N", "38", "51", "2900", "35", None, None)
                    ]
                    cursor.executemany(
                        "INSERT INTO pacientes (cedula, nombre, fecha_nac, edad, sexo, tipo, edad_gestacional, talla_nacer, peso_nacer, pc_nacer, enfermedad, detalles_enfermedad) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        pacientes_iniciales
                    )

                cursor.execute("SELECT COUNT(*) FROM alimentos")
                if cursor.fetchone()[0] == 0:
                    alimentos_iniciales = [
                        ("Manzana", "52 kcal", "0.3 g", "14 g", "0.2 g"),
                        ("Pollo (pechuga)", "165 kcal", "31 g", "0 g", "3.6 g")
                    ]
                    cursor.executemany(
                        "INSERT INTO alimentos (nombre, calorias, proteinas, carbohidratos, grasas) VALUES (?, ?, ?, ?, ?)",
                        alimentos_iniciales
                    )

                cursor.execute("SELECT COUNT(*) FROM medidas_antropometricas")
                if cursor.fetchone()[0] == 0:
                    medidas_iniciales = [
                        ("99999999", 3.2, 50, 35, "2024-04-15"),
                        ("99999999", 3.5, 52, 36, "2024-05-15"),
                        ("99999999", 3.8, 54, 37, "2024-06-15"),
                        ("99999999", 4.0, 55, 38, "2024-07-15")
                    ]
                    cursor.executemany(
                        "INSERT INTO medidas_antropometricas (cedula, peso, altura, circunferencia_cabeza, fecha) VALUES (?, ?, ?, ?, ?)",
                        medidas_iniciales
                    )

                conn.commit()

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudo inicializar la base de datos: {e}")

    @contextmanager
    def get_db_connection(self):
        """Proporciona una conexión a la base de datos con manejo automático de cierre."""
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
        finally:
            conn.close()

    def create_sidebar(self):
        """Crea la barra lateral con el menú de navegación."""
        sidebar = QWidget()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet("""
            background-color: #26A69A;
            color: white;
        """)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(10, 20, 10, 20)

        sidebar_title = QLabel("NutriClinicIMB")
        sidebar_title.setStyleSheet("font-size: 20px; margin-bottom: 20px;")
        sidebar_layout.addWidget(sidebar_title)

        menu_title = QLabel("Menú")
        menu_title.setStyleSheet("font-weight: bold; padding: 10px;")
        sidebar_layout.addWidget(menu_title)

        menu_items = [
            ("Crear plan alimenticio", "🍽"),
            ("Ver informes", "📄"),
            ("Registro de neonatos", "👶"),
            ("Gráficas de crecimiento", "📊"),
            ("Cerrar sesión", "✖"),
        ]

        for text, icon in menu_items:
            btn = QPushButton(f"{icon}  {text}")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setAccessibleName(text)
            if text == "Crear plan alimenticio":
                btn.clicked.connect(self.mostrar_crear_plan_alimenticio)
            elif text == "Ver informes":
                btn.clicked.connect(self.mostrar_informes)
            elif text == "Registro de neonatos":
                btn.clicked.connect(self.mostrar_registro_neonato)
            elif text == "Gráficas de crecimiento":
                btn.clicked.connect(self.mostrar_graficas_crecimiento)
            elif text == "Cerrar sesión":
                btn.clicked.connect(self.close)
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch()
        return sidebar

    def clear_layout(self, layout):
        """Limpia todos los widgets de un layout de forma eficiente."""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def validar_entrada(self, nombre, fecha_nac, sexo, cedula, peso=None, altura=None, circunferencia_cabeza=None, calorias=None, proteinas=None, carbohidratos=None, grasas=None, cantidad=None):
        """Valida las entradas del usuario según reglas específicas."""
        if not all([nombre, fecha_nac, sexo, cedula]):
            return False, "Todos los campos son obligatorios."
        if not re.match(r"^[a-zA-Z\s]+$", nombre):
            return False, "El nombre solo debe contener letras y espacios."
        try:
            datetime.strptime(fecha_nac, "%Y-%m-%d")
        except ValueError:
            return False, "Formato de fecha inválido. Use YYYY-MM-DD."
        if sexo not in ["Masculino", "Femenino"]:
            return False, "El sexo debe ser 'Masculino' o 'Femenino'."
        if not re.match(r"^\d{8,10}$", cedula):
            return False, "La cédula debe contener entre 8 y 10 dígitos."
        if peso is not None:
            try:
                peso = float(peso)
                if peso <= 0 or peso > 100:
                    return False, "El peso debe estar entre 0 y 100 kg."
            except ValueError:
                return False, "El peso debe ser un número válido."
        if altura is not None:
            try:
                altura = float(altura)
                if altura <= 0 or altura > 200:
                    return False, "La altura debe estar entre 0 y 200 cm."
            except ValueError:
                return False, "La altura debe ser un número válido."
        if circunferencia_cabeza is not None:
            try:
                circunferencia_cabeza = float(circunferencia_cabeza)
                if circunferencia_cabeza <= 0 or circunferencia_cabeza > 100:
                    return False, "La circunferencia de cabeza debe estar entre 0 y 100 cm."
            except ValueError:
                return False, "La circunferencia de cabeza debe ser un número válido."
        if calorias is not None:
            if not re.match(r"^\d+\s*kcal$", calorias):
                return False, "Las calorías deben estar en formato 'número kcal'."
        for nutrient in [proteinas, carbohidratos, grasas]:
            if nutrient is not None:
                if not re.match(r"^\d+(\.\d+)?\s*g$", nutrient):
                    return False, "Los nutrientes deben estar en formato 'número g'."
        if cantidad is not None:
            try:
                cantidad = float(cantidad)
                if cantidad <= 0:
                    return False, "La cantidad debe ser mayor que 0."
            except ValueError:
                return False, "La cantidad debe ser un número válido."
        return True, ""

    def cargar_pacientes(self, limit=50, offset=0):
        """Carga pacientes desde la base de datos con paginación."""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM pacientes LIMIT ? OFFSET ?", (limit, offset))
                return [
                    {
                        "cedula": row[0],
                        "nombre": row[1],
                        "fecha_nac": row[2],
                        "edad": row[3],
                        "sexo": row[4],
                        "tipo": row[5],
                        "edad_gestacional": row[6] if len(row) > 6 else None,
                        "talla_nacer": row[7] if len(row) > 7 else None,
                        "peso_nacer": row[8] if len(row) > 8 else None,
                        "pc_nacer": row[9] if len(row) > 9 else None,
                        "enfermedad": row[10] if len(row) > 10 else None,
                        "detalles_enfermedad": row[11] if len(row) > 11 else None
                        
                    } for row in cursor.fetchall()
                ]
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar los pacientes: {e}")
            return []

    def cargar_alimentos(self, limit=50, offset=0):
        """Carga alimentos desde la base de datos con paginación."""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM alimentos LIMIT ? OFFSET ?", (limit, offset))
                return [
                    {
                        "id": row[0],
                        "nombre": row[1],
                        "calorias": row[2],
                        "proteinas": row[3],
                        "carbohidratos": row[4],
                        "grasas": row[5]
                    } for row in cursor.fetchall()
                ]
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar los alimentos: {e}")
            return []

    def cargar_medidas(self, cedula):
        """Carga medidas antropométricas para un paciente."""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM medidas_antropometricas WHERE TRIM(cedula) = ?", (cedula.strip(),))

                return [
                    {
                        "id": row[0],
                        "cedula": row[1],
                        "peso": row[2],
                        "altura": row[3],
                        "circunferencia_cabeza": row[4],
                        "fecha": row[5]
                    } for row in cursor.fetchall()
                ]
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar las medidas: {e}")
            return []

    def cargar_plan_alimenticio(self, cedula):
        """Carga el plan alimenticio de un paciente."""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT a.nombre, p.cantidad, a.calorias, a.proteinas, a.carbohidratos, a.grasas
                    FROM planes_alimenticios p
                    JOIN alimentos a ON p.alimento_id = a.id
                    WHERE p.cedula = ?
                """, (cedula,))
                return [
                    {
                        "alimento": row[0],
                        "cantidad": row[1],
                        "calorias": row[2],
                        "proteinas": row[3],
                        "carbohidratos": row[4],
                        "grasas": row[5]
                    } for row in cursor.fetchall()
                ]
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudo cargar el plan alimenticio: {e}")
            return []

    def create_form(self, fields, title, submit_text, submit_callback, back_callback):
        """Crea un formulario genérico con los campos especificados."""
        self.clear_layout(self.content_layout)

        # Encabezado
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        back_button = QPushButton("⬅ Volver")
        back_button.clicked.connect(back_callback)
        header_layout.addWidget(back_button)
        title_label = QLabel(title)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; margin-left: 10px;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        self.content_layout.addWidget(header_widget)

        # Formulario
        form_widget = QWidget()
        form_layout = QFormLayout(form_widget)
        inputs = {}
        for field_name, placeholder, input_type in fields:
            if input_type == "text":
                input_widget = QLineEdit()
                input_widget.setPlaceholderText(placeholder)
                input_widget.textChanged.connect(lambda text, w=input_widget, n=field_name: self.validate_input(w, n, text))
            elif input_type == "date":
                input_widget = QDateEdit()
                input_widget.setCalendarPopup(True)
                input_widget.setDate(QDate.currentDate())
                input_widget.setDisplayFormat("yyyy-MM-dd")
            elif input_type == "combo":
                input_widget = QComboBox()
                input_widget.addItem(placeholder, "")
                if field_name == "Paciente":
                    patients = self.cargar_pacientes()
                    for patient in patients:
                        input_widget.addItem(f"{patient['nombre']} (Cédula: {patient['cedula']})", patient['cedula'])
                elif field_name == "Alimento":
                    alimentos = self.cargar_alimentos()
                    for alimento in alimentos:
                        input_widget.addItem(alimento['nombre'], alimento['id'])
                elif field_name == "Tipo de paciente":
                    input_widget.addItems(["N", "P"])
                elif field_name == "Sexo":
                    input_widget.addItems(["Masculino", "Femenino"])
            input_widget.setAccessibleName(field_name)
            form_layout.addRow(QLabel(f"{field_name}:"), input_widget)
            inputs[field_name] = input_widget
        self.content_layout.addWidget(form_widget)
                # Ocultar dinámicamente campos de neonatos si el tipo es 'P'
        if "Tipo de paciente" in inputs:
            tipo_combo = inputs["Tipo de paciente"]

            def toggle_neonato_fields(index):
                tipo = tipo_combo.currentText()
                mostrar = tipo == "N"
                for campo in [
                    "Edad gestacional al nacer",
                    "Peso al nacer",
                    "Talla al nacer",
                    "PC al nacer"
                ]:
                    if campo in inputs:
                        inputs[campo].setVisible(mostrar)
                        label = form_layout.labelForField(inputs[campo])
                        if label:
                            label.setVisible(mostrar)

            tipo_combo.currentIndexChanged.connect(toggle_neonato_fields)
            toggle_neonato_fields(tipo_combo.currentIndex())  # Ejecutar al inicio
        # Botón de envío
        submit_button = QPushButton(submit_text)
        submit_button.clicked.connect(lambda: submit_callback(inputs))
        self.content_layout.addWidget(submit_button)

        # Pie de página
        footer = QLabel("NutriClinicIMB - 2025")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("margin-top: 20px;")
        self.content_layout.addWidget(footer)

    def validate_input(self, widget, field_name, text):
        """Valida entradas en tiempo real y actualiza el estilo del widget."""
        if field_name == "Nombre":
            valid = bool(re.match(r"^[a-zA-Z\s]+$", text))
        elif field_name == "Número de identificación":
            valid = bool(re.match(r"^\d{8,10}$", text))
        elif field_name == "Sexo":
            valid = text in ["Masculino", "Femenino"]
        elif field_name in ["Peso (kg)", "Altura (cm)", "Circunferencia de cabeza (cm)", "Cantidad"]:
            try:
                value = float(text)
                valid = 0 < value < (100 if field_name != "Cantidad" else 1000)
            except ValueError:
                valid = False
        elif field_name == "Calorías":
            valid = bool(re.match(r"^\d+\s*kcal$", text))
        elif field_name in ["Proteínas", "Carbohidratos", "Grasas"]:
            valid = bool(re.match(r"^\d+(\.\d+)?\s*g$", text))
        else:
            valid = True
        widget.setProperty("valid", valid)
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    def mostrar_pacientes(self):
        """Muestra la lista de pacientes recientes."""
        self.clear_layout(self.content_layout)

        # Encabezado
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        greeting = QLabel(f"Bienvenid@, Dr. {self.user_name}")
        greeting.setStyleSheet("font-size: 24px; font-weight: bold;")
        header_layout.addWidget(greeting)
        header_layout.addStretch()
        self.content_layout.addWidget(header_widget)

        subtitle = QLabel("Su plataforma para la gestión nutricional de neonatos y niños")
        subtitle.setStyleSheet("margin-bottom: 20px;")
        self.content_layout.addWidget(subtitle)

        # Botones de acción
        add_patient_button = QPushButton("➕ Añadir nuevo paciente")
        add_patient_button.setCursor(Qt.PointingHandCursor)
        add_patient_button.clicked.connect(self.mostrar_registro_paciente)
        self.content_layout.addWidget(add_patient_button)

        measurements_button = QPushButton("Registrar medidas antropométricas")
        measurements_button.setCursor(Qt.PointingHandCursor)
        measurements_button.clicked.connect(self.mostrar_registro_medidas)
        self.content_layout.addWidget(measurements_button)

        # Tabla de pacientes
        patients_label = QLabel("Pacientes Recientes")
        patients_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-top: 20px;")
        self.content_layout.addWidget(patients_label)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Nombre del Paciente", "Fecha de Nacimiento", "Edad", "Sexo", "Acciones"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.content_layout.addWidget(self.table)

        self.actualizar_tabla_pacientes()

        # Pie de página
        footer = QLabel("NutriClinicIMB - 2025")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("margin-top: 20px;")
        self.content_layout.addWidget(footer)

    def mostrar_registro_paciente(self):
        """Muestra el formulario para registrar un nuevo paciente."""
        QComboBox()
        fields = [
            ("Nombre", "Nombre del paciente", "text"),
            ("Fecha de nacimiento", "Fecha de nacimiento (YYYY-MM-DD)", "date"),
            ("Sexo", "Sexo (Masculino/Femenino)", "text"),
            ("Número de identificación", "Número de identificación", "text"),
            ("Tipo de paciente", "Seleccione tipo (N para neonato, P para normal)", "combo"), 
            #campos para neonatos
            ("Edad gestacional al nacer", "Edad en semanas", "text"),
            ("Peso al nacer", "Peso en gramos", "text"),
            ("Talla al nacer", "Talla en cm", "text"),
            ("PC al nacer", "Perímetro cefálico en cm", "text")
        ]
        self.create_form(
            fields,
            "Registrar Nuevo Paciente",
            "Registrar Paciente",
            lambda inputs: self.registrar_paciente(
            inputs["Nombre"].text(),
            inputs["Fecha de nacimiento"].date().toString("yyyy-MM-dd"),
            inputs["Sexo"].text() if isinstance(inputs["Sexo"], QLineEdit) else inputs["Sexo"].currentText(),
            inputs["Número de identificación"].text(),
            inputs["Tipo de paciente"].currentText(),
            inputs["Edad gestacional al nacer"].text() if "Edad gestacional al nacer" in inputs else None,
            inputs["Talla al nacer"].text() if "Talla al nacer" in inputs else None,
            inputs["Peso al nacer"].text() if "Peso al nacer" in inputs else None,
            inputs["PC al nacer"].text() if "PC al nacer" in inputs else None,
        

            ),
            self.mostrar_pacientes
        )

    def registrar_paciente(self, nombre, fecha_nac, sexo, cedula, tipo, edad_gestacional=None,
                            talla_nacer=None, peso_nacer=None, pc_nacer=None, enfermedad=None, detalles_enfermedad=None):
       # he agregado otros campos para el registro de pacientes neonatos
       # tipo de paciente, edad_gestacional(para neonatos), talla_nacer, peso_nacer, pc_nacer, enfermedad y detalles_enfermedad
       
        """Registra un nuevo paciente en la base de datos."""
        valido, mensaje = self.validar_entrada(nombre, fecha_nac, sexo, cedula)
        if not valido:
            QMessageBox.warning(self, "Error", mensaje)
            return
        try:
            dob_date = datetime.strptime(fecha_nac, "%Y-%m-%d")
            today = datetime.now()
            age = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))
            age_str = str(age) if age >= 0 else "N/A"
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO pacientes (cedula, nombre, fecha_nac, edad, sexo, tipo, edad_gestacional, talla_nacer, peso_nacer, pc_nacer, enfermedad, detalles_enfermedad) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (cedula, nombre, fecha_nac, age_str, sexo, tipo, edad_gestacional, talla_nacer, peso_nacer, pc_nacer, enfermedad, detalles_enfermedad)
                )

                conn.commit()
            QMessageBox.information(self, "Éxito", f"Paciente {nombre} registrado correctamente.")
            self.mostrar_pacientes()
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Error", "La cédula ya está registrada.")
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudo registrar el paciente: {e}")

    def mostrar_registro_neonato(self):
        """Muestra el formulario para registrar un nuevo neonato directamente en el dashboard."""
        fields = [
            ("Nombre", "Nombre del neonato", "text"),
            ("Fecha de nacimiento", "Fecha de nacimiento (YYYY-MM-DD)", "date"),
            ("Sexo", "Seleccione el sexo", "combo"),
            ("Número de identificación", "Número de identificación", "text"),
            ("Tipo de paciente", "Seleccione tipo (N para neonato, P para normal)", "combo"),
            ("Edad gestacional al nacer", "Edad en semanas", "text"),
            ("Peso al nacer", "Peso en gramos", "text"),
            ("Talla al nacer", "Talla en cm", "text"),
            ("PC al nacer", "Perímetro cefálico en cm", "text")

        ]
        self.create_form(
            fields,
            "Registrar Nuevo Neonato",
            "Registrar Neonato",
            lambda inputs: self.registrar_paciente(
                inputs["Nombre"].text(),
                inputs["Fecha de nacimiento"].date().toString("yyyy-MM-dd"),
                inputs["Sexo"].currentText(),
                inputs["Número de identificación"].text(),
                inputs["Tipo de paciente"].currentText(),
                inputs["Edad gestacional al nacer"].text(),
                inputs["Peso al nacer"].text(),
                inputs["Talla al nacer"].text(),
                inputs["PC al nacer"].text()
            ),
            self.mostrar_pacientes
        )

    def mostrar_crear_plan_alimenticio(self):
        """Muestra la interfaz para crear un plan alimenticio."""
        self.clear_layout(self.content_layout)

        # Encabezado
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        back_button = QPushButton("⬅ Volver al inicio")
        back_button.clicked.connect(self.mostrar_pacientes)
        header_layout.addWidget(back_button)
        title = QLabel("Crear Plan Alimenticio")
        title.setStyleSheet("font-size: 24px; font-weight: bold; margin-left: 10px;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        self.content_layout.addWidget(header_widget)

        # Selección de paciente
        patient_combo = QComboBox()
        patient_combo.addItem("Seleccione un paciente", "")
        patients = self.cargar_pacientes()
        for patient in patients:
            patient_combo.addItem(f"{patient['nombre']} (Cédula: {patient['cedula']})", patient['cedula'])
        patient_combo.setAccessibleName("Paciente")
        self.content_layout.addWidget(patient_combo)

        # Búsqueda de alimentos
        search_widget = QWidget()
        search_layout = QHBoxLayout(search_widget)
        search_input = QLineEdit()
        search_input.setPlaceholderText("Buscar alimento")
        search_button = QPushButton("Buscar")
        search_button.clicked.connect(lambda: self.buscar_alimentos(search_input.text()))
        search_layout.addWidget(search_input)
        search_layout.addWidget(search_button)
        self.content_layout.addWidget(search_widget)

        # Tabla de alimentos
        self.food_table = QTableWidget()
        self.food_table.setColumnCount(5)
        self.food_table.setHorizontalHeaderLabels(["Nombre del alimento", "Calorías (kcal)", "Proteínas (g)", "Carbohidratos (g)", "Grasas (g)"])
        self.food_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.food_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.content_layout.addWidget(self.food_table)

        self.actualizar_tabla_alimentos()

        # Tabla de plan alimenticio
        plan_label = QLabel("Plan Alimenticio Actual")
        plan_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-top: 20px;")
        self.content_layout.addWidget(plan_label)

        self.plan_table = QTableWidget()
        self.plan_table.setColumnCount(6)
        self.plan_table.setHorizontalHeaderLabels(["Alimento", "Cantidad", "Calorías", "Proteínas", "Carbohidratos", "Grasas"])
        self.plan_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.plan_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.content_layout.addWidget(self.plan_table)

        patient_combo.currentTextChanged.connect(lambda: self.actualizar_tabla_plan(patient_combo.currentData()))

        # Botones de acción
        button_widget = QWidget()
        button_layout = QHBoxLayout(button_widget)
        add_food_button = QPushButton("Agregar alimento al plan")
        add_food_button.clicked.connect(lambda: self.mostrar_agregar_alimento_plan(patient_combo.currentData()))
        button_layout.addWidget(add_food_button)
        new_food_button = QPushButton("Agregar nuevo alimento")
        new_food_button.clicked.connect(self.mostrar_formulario_agregar_alimento)
        button_layout.addWidget(new_food_button)
        self.content_layout.addWidget(button_widget)

        # Pie de página
        footer = QLabel("NutriClinicIMB - 2025")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("margin-top: 20px;")
        self.content_layout.addWidget(footer)

    def buscar_alimentos(self, texto):
        """Busca alimentos por nombre y actualiza la tabla."""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM alimentos WHERE nombre LIKE ?", (f"%{texto}%",))
                alimentos_filtrados = [
                    {
                        "nombre": row[1],
                        "calorias": row[2],
                        "proteinas": row[3],
                        "carbohidratos": row[4],
                        "grasas": row[5]
                    } for row in cursor.fetchall()
                ]
                self.food_table.setRowCount(len(alimentos_filtrados))
                for row, alimento in enumerate(alimentos_filtrados):
                    self.food_table.setItem(row, 0, QTableWidgetItem(alimento["nombre"]))
                    self.food_table.setItem(row, 1, QTableWidgetItem(alimento["calorias"]))
                    self.food_table.setItem(row, 2, QTableWidgetItem(alimento["proteinas"]))
                    self.food_table.setItem(row, 3, QTableWidgetItem(alimento["carbohidratos"]))
                    self.food_table.setItem(row, 4, QTableWidgetItem(alimento["grasas"]))
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudo buscar alimentos: {e}")

    def mostrar_formulario_agregar_alimento(self):
        """Muestra el formulario para agregar un nuevo alimento."""
        fields = [
            ("Nombre", "Nombre del alimento (ej. Banana)", "text"),
            ("Calorías", "Calorías (ej. 89 kcal)", "text"),
            ("Proteínas", "Proteínas (ej. 1.1 g)", "text"),
            ("Carbohidratos", "Carbohidratos (ej. 23 g)", "text"),
            ("Grasas", "Grasas (ej. 0.3 g)", "text")
        ]
        self.create_form(
            fields,
            "Agregar Nuevo Alimento",
            "Agregar Alimento",
            lambda inputs: self.agregar_alimento(
                inputs["Nombre"].text(),
                inputs["Calorías"].text(),
                inputs["Proteínas"].text(),
                inputs["Carbohidratos"].text(),
                inputs["Grasas"].text()
            ),
            self.mostrar_crear_plan_alimenticio
        )

    def agregar_alimento(self, nombre, calorias, proteinas, carbohidratos, grasas):
        """Agrega un nuevo alimento a la base de datos."""
        valido, mensaje = self.validar_entrada(
            nombre, "2025-01-01", "Masculino", "12345678",
            calorias=calorias, proteinas=proteinas, carbohidratos=carbohidratos, grasas=grasas
        )
        if not valido:
            QMessageBox.warning(self, "Error", mensaje)
            return
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO alimentos (nombre, calorias, proteinas, carbohidratos, grasas) VALUES (?, ?, ?, ?, ?)",
                    (nombre, calorias, proteinas, carbohidratos, grasas)
                )
                conn.commit()
            QMessageBox.information(self, "Éxito", f"Alimento '{nombre}' agregado correctamente.")
            self.mostrar_crear_plan_alimenticio()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudo agregar el alimento: {e}")

    def mostrar_agregar_alimento_plan(self, cedula):
        """Muestra el formulario para agregar un alimento al plan de un paciente."""
        if not cedula:
            QMessageBox.warning(self, "Error", "Por favor seleccione un paciente.")
            return
        fields = [
            ("Alimento", "Seleccione un alimento", "combo"),
            ("Cantidad", "Cantidad (ej. 100)", "text")
        ]
        self.create_form(
            fields,
            "Agregar Alimento al Plan",
            "Agregar al Plan",
            lambda inputs: self.agregar_alimento_plan(
                cedula,
                inputs["Alimento"].currentData(),
                inputs["Cantidad"].text()
            ),
            self.mostrar_crear_plan_alimenticio
        )

    def agregar_alimento_plan(self, cedula, alimento_id, cantidad):
        """Agrega un alimento al plan alimenticio de un paciente."""
        valido, mensaje = self.validar_entrada(
            "Dummy", "2025-01-01", "Masculino", cedula, cantidad=cantidad
        )
        if not valido:
            QMessageBox.warning(self, "Error", mensaje)
            return
        if not alimento_id:
            QMessageBox.warning(self, "Error", "Por favor seleccione un alimento.")
            return
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT cedula FROM pacientes WHERE cedula = ?", (cedula,))
                if not cursor.fetchone():
                    QMessageBox.warning(self, "Error", "No se encontró un paciente con esa cédula.")
                    return
                cursor.execute(
                    "INSERT INTO planes_alimenticios (cedula, alimento_id, cantidad) VALUES (?, ?, ?)",
                    (cedula, alimento_id, float(cantidad))
                )
                conn.commit()
            QMessageBox.information(self, "Éxito", "Alimento agregado al plan correctamente.")
            self.mostrar_crear_plan_alimenticio()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudo agregar el alimento al plan: {e}")
    #apartado registro de medias antropometricas
    def mostrar_registro_medidas(self):
        """Muestra el formulario para registrar medidas antropométricas."""
        self.clear_layout(self.content_layout)

        # Encabezado
        header = QLabel("Registrar Medidas Antropométricas")
        header.setStyleSheet("font-size: 24px; font-weight: bold; margin-left: 10px;")
        self.content_layout.addWidget(header)

        # Contenedor de formulario (clave para evitar duplicaciones)
        self.form_widget = QWidget()
        self.form_layout = QFormLayout(self.form_widget)

        # Combo de pacientes
        self.patient_combo = QComboBox()
        self.patient_combo.addItem("Seleccione un paciente", "")
        self.pacientes_cache = self.cargar_pacientes()
        for p in self.pacientes_cache:
            self.patient_combo.addItem(f"{p['nombre']} (Cédula: {p['cedula']})", p['cedula'])
        self.content_layout.addWidget(self.patient_combo)

        # Campos principales
        self.widgets = {}
        def add_field(label, key, tipo="text"):
            if tipo == "text":
                w = QLineEdit()
            elif tipo == "date":
                w = QDateEdit()
                w.setCalendarPopup(True)
                w.setDate(QDate.currentDate())
            self.form_layout.addRow(label, w)
            self.widgets[key] = w

        add_field("Peso (kg)", "peso")
        add_field("Altura (cm)", "altura")
        add_field("Circunferencia de cabeza (cm)", "pc")
        add_field("Fecha de medición", "fecha", "date")

        # Campos adicionales ocultos
        extra_fields = {
            "edad_gestacional": "Edad gestacional al nacer (semanas)",
            "talla_nacer": "Talla al nacer (cm)",
            "peso_nacer": "Peso al nacer (g)",
            "pc_nacer": "PC al nacer (cm)",
            "cintura": "Medida de cintura (cm)",
            "cadera": "Medida de cadera (cm)",
            "enfermedad": "¿Tiene enfermedad/discapacidad?",
            "detalles": "Detalles (si aplica)"
        }

        for key, label in extra_fields.items():
            w = QLineEdit()
            w.setVisible(False)
            self.form_layout.addRow(label, w)
            self.widgets[key] = w

        # Agrega el formulario encapsulado en un widget
        self.content_layout.addWidget(self.form_widget)
        self.patient_combo.currentIndexChanged.connect(self.on_paciente_changed)
        self.on_paciente_changed(0)  # Ejecutarla al inicio para ocultar todo
        # Botón registrar
        registrar_btn = QPushButton("Registrar")
        registrar_btn.clicked.connect(self._registrar_wrapper)
        self.content_layout.addWidget(registrar_btn)


    # Función dinámica para mostrar u ocultar campos
    def on_paciente_changed(self, index):
        if index == 0:
            for k in ["edad_gestacional", "talla_nacer", "peso_nacer", "pc_nacer",
                    "cintura", "cadera", "enfermedad", "detalles"]:
                self.widgets[k].setVisible(False)
                label = self.form_layout.labelForField(self.widgets[k])
                if label:
                    label.setVisible(False)
            return

        cedula = self.patient_combo.itemData(index)
        paciente = next((p for p in self.pacientes_cache if p['cedula'] == cedula), None)
        if not paciente:
            return

        tipo = paciente['tipo']
        for k in ["edad_gestacional", "talla_nacer", "peso_nacer", "pc_nacer"]:
            self.widgets[k].setVisible(tipo == "N")
            label = self.form_layout.labelForField(self.widgets[k])
            if label:
                label.setVisible(tipo == "N")
        for k in ["cintura", "cadera", "enfermedad", "detalles"]:
            self.widgets[k].setVisible(tipo == "P")
            label = self.form_layout.labelForField(self.widgets[k])
            if label:
                label.setVisible(tipo == "P")

    #logica para encapsular el registro de medidas
    def _registrar_wrapper(self):
        cedula = self.patient_combo.currentData()
        self.registrar_medidas(
            cedula=cedula,
            peso=self.widgets["peso"].text(),
            altura=self.widgets["altura"].text(),
            circunferencia_cabeza=self.widgets["pc"].text(),
            fecha=self.widgets["fecha"].date().toString("yyyy-MM-dd"),
            cintura=self.widgets["cintura"].text(),
            cadera=self.widgets["cadera"].text()
        )


    def registrar_medidas(self, cedula, peso, altura, circunferencia_cabeza, fecha, cintura=None, cadera=None):
        """Registra medidas antropométricas para un paciente."""
        if not cedula:
            QMessageBox.warning(self, "Error", "Por favor seleccione un paciente.")
            return
        if not fecha:
            fecha = datetime.now().strftime("%Y-%m-%d")
        valido, mensaje = self.validar_entrada(
            "Dummy", "2025-01-01", "Masculino", cedula,
            peso=peso, altura=altura, circunferencia_cabeza=circunferencia_cabeza
        )
        if not valido:
            QMessageBox.warning(self, "Error", mensaje)
            return
        try:
            datetime.strptime(fecha, "%Y-%m-%d")
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT cedula FROM pacientes WHERE TRIM(cedula) = ?", (cedula.strip(),))
                result = cursor.fetchone()
                if not result:
                    QMessageBox.warning(self, "Error", f"No se encontró un paciente con la cédula: {cedula}")
                    return
                cursor.execute("SELECT tipo FROM pacientes WHERE cedula = ?", (cedula,))
                tipo = cursor.fetchone()[0]

                if tipo == "N":
                    cursor.execute("""
                        INSERT INTO medidas_antropometricas (cedula, peso, altura, circunferencia_cabeza, fecha)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        cedula,
                        float(peso),
                        float(altura),
                        float(circunferencia_cabeza),
                        fecha
                    ))
                else:
                    cursor.execute("""
                        INSERT INTO mediciones (date, patient_id, height, weight, waist, hip, triceps, subscapular)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        fecha,
                        cedula,
                        float(altura),
                        float(peso),
                        float(cintura) if cintura else None,
                        float(cadera) if cadera else None,
                        None,
                        None
                    ))

                conn.commit()
            QMessageBox.information(self, "Éxito", f"Medidas registradas para el paciente con cédula {cedula}.")
            self.mostrar_pacientes()
        except ValueError:
            QMessageBox.warning(self, "Error", "Formato de fecha inválido. Use YYYY-MM-DD.")
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudieron registrar las medidas: {e}")

    def mostrar_informes(self):
        """Muestra la interfaz para generar informes."""
        self.clear_layout(self.content_layout)

        # Encabezado
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        back_button = QPushButton("⬅ Volver al inicio")
        back_button.clicked.connect(self.mostrar_pacientes)
        header_layout.addWidget(back_button)
        title = QLabel("Generar Informe")
        title.setStyleSheet("font-size: 24px; font-weight: bold; margin-left: 10px;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        self.content_layout.addWidget(header_widget)

        # Selección de paciente
        patient_combo = QComboBox()
        patient_combo.addItem("Seleccione un paciente", "")
        patients = self.cargar_pacientes()
        for patient in patients:
            patient_combo.addItem(f"{patient['nombre']} (Cédula: {patient['cedula']})", patient['cedula'])
        patient_combo.setAccessibleName("Paciente")
        self.content_layout.addWidget(patient_combo)

        # Botón de generación
        generate_button = QPushButton("Generar Informe")
        generate_button.clicked.connect(lambda: self.generar_informe(patient_combo.currentData()))
        self.content_layout.addWidget(generate_button)

        # Área de texto del informe
        self.informe_text = QLabel()
        self.informe_text.setStyleSheet("background-color: white; border: 1px solid #ccc; padding: 10px;")
        self.informe_text.setWordWrap(True)
        self.content_layout.addWidget(self.informe_text)

        # Botón de exportación
        export_button = QPushButton("Exportar Informe")
        export_button.clicked.connect(lambda: self.exportar_informe(patient_combo.currentData()))
        self.content_layout.addWidget(export_button)

        # Pie de página
        footer = QLabel("NutriClinicIMB - 2025")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("margin-top: 20px;")
        self.content_layout.addWidget(footer)

    def generar_informe(self, cedula):
        """Genera un informe para un paciente."""
        if not cedula:
            QMessageBox.warning(self, "Error", "Por favor seleccione un paciente.")
            return
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM pacientes WHERE cedula = ?", (cedula,))
                paciente = cursor.fetchone()
                if not paciente:
                    QMessageBox.warning(self, "Error", "Paciente no encontrado.")
                    return

                tipo = paciente[5]  # Campo 'tipo': N o P

                # Obtener medidas según el tipo
                if tipo == "N":
                    cursor.execute("SELECT * FROM medidas_antropometricas WHERE cedula = ? ORDER BY fecha DESC", (cedula,))
                    medidas = cursor.fetchall()
                    medidas_text = ""
                    if medidas:
                        for m in medidas:
                            medidas_text += f"<b>Fecha:</b> {m[5]} | <b>Peso:</b> {m[2]} kg | <b>Altura:</b> {m[3]} cm | <b>PC:</b> {m[4]} cm<br>"
                    else:
                        medidas_text = "No hay medidas registradas.<br>"
                else:
                    cursor.execute("SELECT * FROM mediciones WHERE patient_id = ? ORDER BY date DESC", (cedula,))
                    mediciones = cursor.fetchall()
                    medidas_text = ""
                    if mediciones:
                        for m in mediciones:
                            medidas_text += f"<b>Fecha:</b> {m[1]} | <b>Peso:</b> {m[3]} kg | <b>Altura:</b> {m[2]} cm | "
                            medidas_text += f"<b>Cintura:</b> {m[4] if m[4] is not None else '-'} cm | "
                            medidas_text += f"<b>Cadera:</b> {m[5] if m[5] is not None else '-'} cm<br>"
                    else:
                        medidas_text = "No hay medidas registradas.<br>"

                # Obtener plan alimenticio
                cursor.execute("""
                    SELECT a.nombre, p.cantidad
                    FROM planes_alimenticios p
                    JOIN alimentos a ON p.alimento_id = a.id
                    WHERE p.cedula = ?
                """, (cedula,))
                plan = cursor.fetchall()
                plan_text = ""
                if plan:
                    for p in plan:
                        plan_text += f"<b>Alimento:</b> {p[0]} | <b>Cantidad:</b> {p[1]}<br>"
                else:
                    plan_text = "No hay plan alimenticio registrado.<br>"

                # Construcción del informe HTML
                informe = f"<h2>Informe del Paciente</h2>"
                informe += f"<b>Nombre:</b> {paciente[1]}<br>"
                informe += f"<b>Cédula:</b> {paciente[0]}<br>"
                informe += f"<b>Fecha de Nacimiento:</b> {paciente[2]}<br>"
                informe += f"<b>Sexo:</b> {paciente[4]}<br>"
                informe += "<h3>Medidas Antropométricas</h3>"
                informe += medidas_text
                informe += "<h3>Plan Alimenticio</h3>"
                informe += plan_text

                self.informe_text.setText(informe)
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error", f"No se pudo generar el informe: {e}")

    def exportar_informe(self, cedula):
        """Exporta el informe del paciente a un archivo PDF."""
        if not cedula:
            QMessageBox.warning(self, "Error", "Por favor seleccione un paciente.")
            return
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM pacientes WHERE cedula = ?", (cedula,))
                paciente = cursor.fetchone()
                if not paciente:
                    QMessageBox.warning(self, "Error", "Paciente no encontrado.")
                    return

                tipo = paciente[5]  # tipo: "N" o "P"

                if tipo == "N":
                    cursor.execute("SELECT * FROM medidas_antropometricas WHERE cedula = ? ORDER BY fecha DESC", (cedula,))
                    medidas = cursor.fetchall()
                else:
                    cursor.execute("SELECT * FROM mediciones WHERE patient_id = ? ORDER BY date DESC", (cedula,))
                    medidas = cursor.fetchall()

                cursor.execute("""
                    SELECT a.nombre, p.cantidad
                    FROM planes_alimenticios p
                    JOIN alimentos a ON p.alimento_id = a.id
                    WHERE p.cedula = ?
                """, (cedula,))
                plan = cursor.fetchall()

            # 📝 Seleccionar ruta de guardado
            default_name = f"informe_{cedula}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Guardar informe como",
                str(Path.home() / default_name),
                "PDF files (*.pdf)"
            )
            if not file_path:
                return

            # ✍️ Crear PDF
            c = canvas.Canvas(str(file_path), pagesize=letter)
            c.setFont("Helvetica", 12)

            # Encabezado
            c.drawString(100, 750, f"Informe del Paciente - {paciente[1]}")
            c.drawString(100, 730, f"Cédula: {paciente[0]}")
            c.drawString(100, 710, f"Fecha de Generación: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

            y = 680
            c.drawString(100, y, "Medidas Antropométricas:")
            y -= 20

            if medidas:
                if tipo == "N":
                    for m in medidas:
                        c.drawString(100, y, f"Fecha: {m[5]} | Peso: {m[2]} kg | Altura: {m[3]} cm | PC: {m[4]} cm")
                        y -= 20
                        if y < 50:
                            c.showPage()
                            y = 750
                else:
                    for m in medidas:
                        try:
                            altura = float(m[2])
                            peso = float(m[3])
                            imc = round(peso / ((altura / 100) ** 2), 2) if altura > 0 else "-"
                        except (TypeError, ValueError):
                            imc = "-"

                        c.drawString(100, y, f"Fecha: {m[1]} | Altura: {altura} cm | Peso: {peso} kg | Cintura: {m[4]} cm | Cadera: {m[5]} cm | IMC: {imc}")
                        y -= 20
                        if y < 50:
                            c.showPage()
                            y = 750
            else:
                c.drawString(100, y, "No hay medidas registradas.")
                y -= 20

            # Plan alimenticio
            c.drawString(100, y, "Plan Alimenticio:")
            y -= 20
            if plan:
                for p in plan:
                    c.drawString(100, y, f"Alimento: {p[0]} | Cantidad: {p[1]}")
                    y -= 20
                    if y < 50:
                        c.showPage()
                        y = 750
            else:
                c.drawString(100, y, "No hay plan alimenticio registrado.")
                y -= 20

            c.save()
            QMessageBox.information(self, "Éxito", f"Informe exportado como: {file_path}")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo exportar el informe: {e}")

    def calculate_age(self, dob, measurement_date):
        """Calcula la edad en meses a partir de la fecha de nacimiento y la fecha de medición."""
        try:
            dob_date = datetime.strptime(dob, "%Y-%m-%d")
            measurement_date = datetime.strptime(measurement_date, "%Y-%m-%d")
            age_days = (measurement_date - dob_date).days
            return age_days / 30.42
        except ValueError:
            return 0

    

    def create_chart(self, title, paciente_nombre, edades, valores, fenton_edad, fenton_data, x_label, y_label):
        """Crea un gráfico de líneas para una métrica específica."""
        chart = QChart()
        chart.setTitle(f"{title} - {paciente_nombre}")

        # Serie del paciente
        paciente_series = QLineSeries()
        paciente_series.setName(f"{title.split(' ')[0]} del Paciente")
        for edad, valor in zip(edades, valores):
            paciente_series.append(edad, valor)
        chart.addSeries(paciente_series)

        # Series de Fenton
        for percentil in ["p3", "p50", "p97"]:
            series = QLineSeries()
            series.setName(f"Percentil {percentil[1:]}")
            for edad, valor in zip(fenton_edad, fenton_data[percentil]):
                series.append(edad, valor)
            chart.addSeries(series)

        # Ejes
        axis_x = QValueAxis()
        axis_x.setTitleText(x_label)
        axis_x.setRange(min(edades + fenton_edad, default=0) - 0.5, max(edades + fenton_edad, default=3) + 0.5)
        axis_y = QValueAxis()
        axis_y.setTitleText(y_label)
        axis_y.setRange(min(valores + fenton_data["p3"], default=0) - 1, max(valores + fenton_data["p97"], default=10) + 1)
        chart.addAxis(axis_x, Qt.AlignBottom)
        chart.addAxis(axis_y, Qt.AlignLeft)

        for series in chart.series():
            series.attachAxis(axis_x)
            series.attachAxis(axis_y)

        return chart

    def exportar_a_pdf(self, cedula, paciente, medidas):
        """Exporta un informe de crecimiento a PDF con gráficos."""
        if not medidas:
            QMessageBox.warning(self, "Error", "No hay medidas para exportar.")
            return

        try:
            default_name = f"informe_crecimiento_{cedula}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            file_path, _ = QFileDialog.getSaveFileName(self, "Guardar informe como", str(Path.home() / default_name), "PDF files (*.pdf)")

            if not file_path:
                return  # El usuario canceló

            pdf_path = Path(file_path)


            c = canvas.Canvas(str(pdf_path), pagesize=letter)
            c.setFont("Helvetica", 12)

            # Encabezado
            c.drawString(100, 750, f"Informe de Crecimiento - {paciente['nombre']}")
            c.drawString(100, 730, f"Cédula: {cedula}")
            c.drawString(100, 710, "Fecha de Generación: 2025-05-19 13:46:00")

            # Tabla de medidas
            y = 670
            c.drawString(100, y, "Medidas Antropométricas:")
            y -= 20
            c.drawString(100, y, "Fecha\tPeso (kg)\tAltura (cm)\tPC (cm)\tEdad (meses)")
            y -= 20
            edades = []
            for m in medidas:
                edad_meses = self.calculate_age(paciente["fecha_nac"], m["fecha"])
                edades.append(edad_meses)
                c.drawString(100, y, f"{m['fecha']}\t{m['peso']}\t{m['altura']}\t{m['circunferencia_cabeza']}\t{edad_meses:.2f}")
                y -= 20
                if y < 50:
                    c.showPage()
                    y = 750

            # Generar gráficos
            # Generar gráfica combinada
            pesos = [float(m["peso"]) for m in medidas]
            longitudes = [float(m["altura"]) for m in medidas]
            pcs = [float(m["circunferencia_cabeza"]) for m in medidas]

            grafico_peso = self.generar_grafica_peso_matplotlib(
            edades, pesos, FENTON_DATA["edad"], FENTON_DATA, "grafica_peso_fenton.png",
            edad_gestacional_inicial=paciente.get("edad_gestacional", 38))
        
            grafico_pc_long = self.generar_grafica_longitud_pc_matplotlib(
            edades, longitudes, pcs, FENTON_DATA["edad"], FENTON_DATA, "grafica_pc_long_fenton.png",
            edad_gestacional_inicial=paciente.get("edad_gestacional", 38))


            # Inserta primera gráfica (peso)
            if y < 300:
                c.showPage()
                y = 750
            c.drawImage(str(grafico_peso), 50, y - 250, width=500, height=250)
            y -= 270

            # Verifica si hay espacio para segunda gráfica
            if y < 300:
                c.showPage()
                y = 750
            c.drawImage(str(grafico_pc_long), 50, y - 250, width=500, height=250)
            # Exportar gráficos a imágenes
                        
            c.save()
            QMessageBox.information(self, "Éxito", f"Informe exportado como {pdf_path}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo exportar el informe: {e}")

  

    def mostrar_graficas_crecimiento(self):
        """Muestra la interfaz para gráficos de crecimiento sin afectar botones ni diseño."""
        self.clear_layout(self.content_layout)

        # Encabezado
        title = QLabel("Gráficas de Fenton")
        title.setStyleSheet("font-size: 24px; font-weight: bold; margin-bottom: 20px;")
        self.content_layout.addWidget(title)

        # Selección de paciente
        patient_combo = QComboBox()
        patient_combo.addItem("Seleccione un paciente", "")
        pacientes = [p for p in self.cargar_pacientes() if p.get("tipo") == "N"]
        for p in pacientes:
            patient_combo.addItem(f"{p['nombre']} (Cédula: {p['cedula']})", p['cedula'])

        patient_combo.setAccessibleName("Paciente")
        patient_combo.currentTextChanged.connect(lambda: self.cargar_datos_crecimiento(patient_combo.currentData()))
        self.content_layout.addWidget(patient_combo)

        # Scroll area para gráficas
        self.scroll_graficas = QScrollArea()
        self.scroll_graficas.setWidgetResizable(True)
        self.graficas_container = QWidget()
        self.graficas_layout = QVBoxLayout(self.graficas_container)
        self.scroll_graficas.setWidget(self.graficas_container)
        self.content_layout.addWidget(self.scroll_graficas)

        # Tabla de medidas
        self.growth_table = QTableWidget()
        self.growth_table.setColumnCount(6)
        self.growth_table.setHorizontalHeaderLabels(["Fecha", "Peso (kg)", "Longitud (cm)", "PC (cm)", "Edad (meses)", "Acciones"])
        self.growth_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.growth_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.content_layout.addWidget(self.growth_table)

        # Botones
        button_widget = QWidget()
        button_layout = QHBoxLayout(button_widget)
        button_layout.addStretch()
        expandir_button = QPushButton("Expandir todas las gráficas")
        expandir_button.clicked.connect(self.expandir_todas_las_graficas)
        button_layout.addWidget(expandir_button)

        export_button = QPushButton("Exportar a PDF")
        export_button.clicked.connect(lambda: self.exportar_a_pdf(
            patient_combo.currentData(),
            *self.get_paciente_y_medidas(patient_combo.currentData())
        ))
        button_layout.addWidget(export_button)
        back_button = QPushButton("Volver al dashboard")
        back_button.clicked.connect(self.mostrar_pacientes)
        button_layout.addWidget(back_button)
        button_layout.addStretch()
        self.content_layout.addWidget(button_widget)

        # Pie de página
        footer = QLabel("NutriClinicIMB - 2025")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("margin-top: 20px;")
        self.content_layout.addWidget(footer)


    def get_paciente_y_medidas(self, cedula):
            """Obtiene los datos de un paciente y sus medidas."""
            try:
                print("🔍 Cédula recibida:", repr(cedula))
                with self.get_db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT * FROM pacientes WHERE cedula = ?", (cedula,))
                    paciente_row = cursor.fetchone()
                    if not paciente_row:
                        print("❌ No se encontró paciente con esa cédula.")
                        return None, []
                    paciente = {
                        "cedula": paciente_row[0],
                        "nombre": paciente_row[1],
                        "fecha_nac": paciente_row[2],
                        "edad": paciente_row[3],
                        "sexo": paciente_row[4],
                        "tipo": paciente_row[5]
                    }

                    medidas = self.cargar_medidas(cedula)

                    print("✅ Paciente encontrado:", paciente)
                    print("📏 Medidas encontradas:", medidas)

                    return paciente, medidas
            except sqlite3.Error as e:
                print(" Error al acceder a la base de datos:", e)
                return None, []


    def cargar_datos_crecimiento(self, cedula):
        """Carga los datos de crecimiento y actualiza la tabla y gráficos."""
        if not cedula:
            QMessageBox.warning(self, "Error", "Por favor seleccione un paciente.")
            return

        paciente, medidas = self.get_paciente_y_medidas(cedula)
        if not paciente:
            QMessageBox.warning(self, "Error", "No se encontró un paciente con esa cédula.")
            return
        if not medidas:
            QMessageBox.warning(self, "Error", "No se encontraron medidas para este paciente.")
            return

        edades = []
        pesos = []
        longitudes = []
        pcs = []
        fechas = []

        for medida in medidas:
            edad_meses = self.calculate_age(paciente["fecha_nac"], medida["fecha"])
            edades.append(round(edad_meses, 2))
            pesos.append(float(medida["peso"]))
            longitudes.append(float(medida["altura"]))
            pcs.append(float(medida["circunferencia_cabeza"]))
            fechas.append(medida["fecha"])

        self.growth_table.setRowCount(len(medidas))
        for row, (fecha, peso, longitud, pc, edad) in enumerate(zip(fechas, pesos, longitudes, pcs, edades)):
            self.growth_table.setItem(row, 0, QTableWidgetItem(fecha))
            self.growth_table.setItem(row, 1, QTableWidgetItem(str(peso)))
            self.growth_table.setItem(row, 2, QTableWidgetItem(str(longitud)))
            self.growth_table.setItem(row, 3, QTableWidgetItem(str(pc)))
            self.growth_table.setItem(row, 4, QTableWidgetItem(f"{edad:.2f}"))
            view_more_btn = QPushButton("Ver más")
            view_more_btn.setMinimumWidth(80)  # Establece un ancho mínimo
            view_more_btn.setMaximumWidth(100)  # Establece un ancho máximo
            view_more_btn.setStyleSheet("""
                background-color: #1e88e5;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 5px 10px;
            """)
            view_more_btn.clicked.connect(lambda _, m=medida: self.mostrar_detalle_medida(m))
            self.growth_table.setCellWidget(row, 5, view_more_btn)
            self.growth_table.item(row,0).setTextAlignment(Qt.AlignCenter)

        # Generar imágenes con matplotlib
        grafico_peso = self.generar_grafica_peso_matplotlib(
            edades, pesos, FENTON_DATA["edad"], FENTON_DATA, "grafica_peso_fenton.png",
            edad_gestacional_inicial=paciente.get("edad_gestacional", 38)
        )
        grafico_pc_long = self.generar_grafica_longitud_pc_matplotlib(
            edades, longitudes, pcs, FENTON_DATA["edad"], FENTON_DATA, "grafica_pc_long_fenton.png",
            edad_gestacional_inicial=paciente.get("edad_gestacional", 38)
        )
        self.mostrar_imagen_en_layout(grafico_peso)
        self.mostrar_imagen_en_layout(grafico_pc_long)

    def mostrar_detalle_medida(self, medida):
        """Muestra los detalles de una medida antropométrica."""
        detalle = (
            f"Detalles de la Medida:\n"
            f"ID: {medida['id']}\n"
            f"Cédula: {medida['cedula']}\n"
            f"Peso: {medida['peso']} kg\n"
            f"Altura: {medida['altura']} cm\n"
            f"Circunferencia de Cabeza: {medida['circunferencia_cabeza']} cm\n"
            f"Fecha: {medida['fecha']}"
        )
        QMessageBox.information(self, "Detalles", detalle)
    # expandir graficas
    def expandir_todas_las_graficas(self):
        """Abre una ventana con ambas gráficas ampliadas y scroll vertical."""
        ventana = QMainWindow()
        ventana.setWindowTitle("Gráficas Ampliadas del Paciente")

        # Contenedor con scroll
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)

        # Contenido vertical con ambas gráficas
        container = QWidget()
        layout = QVBoxLayout(container)

        for ruta in ["grafica_peso_temp.png", "grafica_pc_long_temp.png"]:
            ruta_completa = project_root / ruta
            if ruta_completa.exists():
                label = QLabel()
                pixmap = QPixmap(str(ruta_completa))
                scaled = pixmap.scaled(950, 450, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                label.setPixmap(scaled)
                label.setAlignment(Qt.AlignCenter)
                layout.addWidget(label)

        container.setLayout(layout)
        scroll_area.setWidget(container)

        ventana.setCentralWidget(scroll_area)
        ventana.resize(1000, 800)
        ventana.show()
        self.ventana_expandida = ventana



    def actualizar_tabla_pacientes(self):
        """Actualiza la tabla de pacientes con los datos actuales."""
        pacientes = self.cargar_pacientes()
        self.table.setRowCount(len(pacientes))
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Nombre", "Fecha Nac.", "Edad", "Sexo", "Tipo", "Acciones"])
        for row, paciente in enumerate(pacientes):
            self.table.setItem(row, 0, QTableWidgetItem(paciente["nombre"]))
            self.table.setItem(row, 1, QTableWidgetItem(paciente["fecha_nac"]))
            self.table.setItem(row, 2, QTableWidgetItem(paciente["edad"]))
            self.table.setItem(row, 3, QTableWidgetItem(paciente["sexo"]))
            self.table.setItem(row, 4, QTableWidgetItem(paciente["tipo"]))

            # ✅ Primero se crea el botón
            details_btn = QPushButton("Ver detalles")
            details_btn.setStyleSheet("""
                background-color: #1e88e5;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 5px 10px;
            """)
            details_btn.clicked.connect(lambda _, p=paciente: self.abrir_detalles_paciente(p))

            # ✅ Luego se asigna
            self.table.setCellWidget(row, 5, details_btn)
    def actualizar_tabla_alimentos(self):
        """Actualiza la tabla de alimentos con los datos actuales."""
        alimentos = self.cargar_alimentos()
        self.food_table.setRowCount(len(alimentos))
        for row, alimento in enumerate(alimentos):
            self.food_table.setItem(row, 0, QTableWidgetItem(alimento["nombre"]))
            self.food_table.setItem(row, 1, QTableWidgetItem(alimento["calorias"]))
            self.food_table.setItem(row, 2, QTableWidgetItem(alimento["proteinas"]))
            self.food_table.setItem(row, 3, QTableWidgetItem(alimento["carbohidratos"]))
            self.food_table.setItem(row, 4, QTableWidgetItem(alimento["grasas"]))

    def actualizar_tabla_plan(self, cedula):
        """Actualiza la tabla del plan alimenticio para un paciente."""
        if not cedula:
            self.plan_table.setRowCount(0)
            return
        plan = self.cargar_plan_alimenticio(cedula)
        self.plan_table.setRowCount(len(plan))
        for row, item in enumerate(plan):
            self.plan_table.setItem(row, 0, QTableWidgetItem(item["alimento"]))
            self.plan_table.setItem(row, 1, QTableWidgetItem(str(item["cantidad"])))
            self.plan_table.setItem(row, 2, QTableWidgetItem(item["calorias"]))
            self.plan_table.setItem(row, 3, QTableWidgetItem(item["proteinas"]))
            self.plan_table.setItem(row, 4, QTableWidgetItem(item["carbohidratos"]))
            self.plan_table.setItem(row, 5, QTableWidgetItem(item["grasas"]))

    def apply_palette_recursively(self, widget):
        """Aplica la paleta de colores a todos los widgets recursivamente."""
        widget.setPalette(self.palette())
        for child in widget.findChildren(QWidget):
            child.setPalette(self.palette())

    def abrir_detalles_paciente(self, paciente):
        """Abre la ventana de detalles del paciente usando clase interna."""
        self.detalle_window = DetallesPacienteWindow(paciente, self.db_path)
        self.detalle_window.show()
        self.detalle_window.raise_()
        self.detalle_window.activateWindow()

    def abrir_registro_neonato(self):
        """Abre el formulario para registrar un nuevo neonato."""
        self.mostrar_registro_neonato()

    

    def generar_grafica_combinada_matplotlib(self, edades, pesos, longitudes, pcs, fenton_edad, fenton_data, filename, edad_gestacional_inicial=38):
        import matplotlib.pyplot as plt

        # Convertir meses a semanas y sumar edad gestacional inicial
        edad_gestacional_x = [round(e * 4.345 + float(edad_gestacional_inicial)) for e in edades]

        fig, ax1 = plt.subplots(figsize=(10, 6))

        # Eje izquierdo para longitud y perímetro cefálico
        ax1.set_xlabel("Edad gestacional (semanas)")
        ax1.set_ylabel("Longitud / PC (cm)", color='black')
        ax1.plot(edad_gestacional_x, longitudes, 'o-', label="Longitud Paciente (cm)", color='blue')
        ax1.plot(edad_gestacional_x, pcs, 's-', label="PC Paciente (cm)", color='green')
        for p, ls in zip(["p3", "p50", "p97"], ['--', '-', '--']):
            ax1.plot(fenton_edad, fenton_data["longitud"][p], ls, label=f"Longitud P{p[1:]}", color='blue', alpha=0.3)
            ax1.plot(fenton_edad, fenton_data["pc"][p], ls, label=f"PC P{p[1:]}", color='green', alpha=0.3)
        ax1.tick_params(axis='y')

        # Eje derecho para peso
        ax2 = ax1.twinx()
        ax2.set_ylabel("Peso (kg)", color='black')
        ax2.plot(edad_gestacional_x, pesos, 'd-', label="Peso Paciente (kg)", color='red')
        for p, ls in zip(["p3", "p50", "p97"], ['--', '-', '--']):
            ax2.plot(fenton_edad, fenton_data["peso"][p], ls, label=f"Peso P{p[1:]}", color='red', alpha=0.3)
        ax2.tick_params(axis='y')

        fig.suptitle("Curvas de Crecimiento Fenton + Datos del Paciente")
        fig.legend(loc='center left', bbox_to_anchor=(1.02, 0.5), fontsize=8)
        fig.tight_layout()

        output_path = project_root / filename
        fig.savefig(output_path, dpi=300)
        plt.close(fig)
        return output_path
    def generar_grafica_peso_matplotlib(self, edades, pesos, fenton_edad, fenton_data, filename, edad_gestacional_inicial=38):
        import matplotlib.pyplot as plt
        edad_gestacional_x = [round(e * 4.345 + float(edad_gestacional_inicial)) for e in edades]

        fig, ax = plt.subplots(figsize=(10, 5))
        ax.set_xlabel("Edad gestacional (semanas)")
        ax.set_ylabel("Peso (kg)", color='red')
        ax.plot(edad_gestacional_x, pesos, 'o-', label="Peso Paciente", color='red')

        for p, ls in zip(["p3", "p50", "p97"], ['--', '-', '--']):
            ax.plot(fenton_edad, fenton_data["peso"][p], ls, label=f"Peso Fenton P{p[1:]}", color='red', alpha=0.5)

        ax.set_xlim(22, max(edad_gestacional_x + fenton_edad))
        ax.set_ylim(0, max(pesos + fenton_data["peso"]["p97"]) + 1)
        ax.set_title("Curva de Peso según Fenton")
        ax.legend(fontsize=8)
        ax.grid(True)

        output_path = project_root / filename
        fig.tight_layout()
        fig.savefig(output_path, dpi=300)
        plt.close(fig)
        return output_path
 
    def generar_grafica_longitud_pc_matplotlib(self, edades, longitudes, pcs, fenton_edad, fenton_data, filename, edad_gestacional_inicial=38):
        import matplotlib.pyplot as plt
        edad_gestacional_x = [round(e * 4.345 + float(edad_gestacional_inicial)) for e in edades]

        fig, ax = plt.subplots(figsize=(10, 5))
        ax.set_xlabel("Edad gestacional (semanas)")
        ax.set_ylabel("Longitud / PC (cm)", color='black')
        ax.plot(edad_gestacional_x, longitudes, 'o-', label="Longitud Paciente", color='blue')
        ax.plot(edad_gestacional_x, pcs, 's-', label="PC Paciente", color='green')

        for p, ls in zip(["p3", "p50", "p97"], ['--', '-', '--']):
            ax.plot(fenton_edad, fenton_data["longitud"][p], ls, label=f"Longitud P{p[1:]}", color='blue', alpha=0.5)
            ax.plot(fenton_edad, fenton_data["pc"][p], ls, label=f"PC P{p[1:]}", color='green', alpha=0.5)

        ax.set_xlim(22, max(edad_gestacional_x + fenton_edad))
        ax.set_ylim(25, max(longitudes + pcs + fenton_data["longitud"]["p97"] + fenton_data["pc"]["p97"]) + 5)
        ax.set_title("Curva de Longitud y PC según Fenton")
        ax.legend(fontsize=8)
        ax.grid(True)

        output_path = project_root / filename
        fig.tight_layout()
        fig.savefig(output_path, dpi=300)
        plt.close(fig)
        return output_path
    
    def mostrar_imagen_en_layout(self, ruta_imagen):
        """Muestra la imagen en el layout de gráficas de manera escalable."""
        label = QLabel()
        pixmap_original = QPixmap(str(ruta_imagen))  # NO ESCALAR aún
        # Copia reducida para vista previa
        pixmap_preview = pixmap_original.scaled(900, 400, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        label.setPixmap(pixmap_preview)

        #EXPANDIR IMAGEN
        def expandir_imagen():
            ventana = QMainWindow()
            ventana.setWindowTitle("Gráfica Ampliada del Paciente")

            scroll.setWidgetResizable(True)

            label_ampliado = QLabel()
            label_ampliado.setAlignment(Qt.AlignCenter)

            # Ajustar automáticamente el tamaño al contenedor visible
            def ajustar_imagen():
                ancho = scroll.viewport().width()
                alto = scroll.viewport().height()
                scaled_pixmap = pixmap_original.scaled(
                    ancho, alto,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                label_ampliado.setPixmap(scaled_pixmap)

            scroll.viewport().resizeEvent = lambda event: ajustar_imagen()

            label_ampliado.setPixmap(pixmap_original)  # Se carga en alta resolución
            scroll.setWidget(label_ampliado)

            ventana.setCentralWidget(scroll)
            ventana.resize(1000, 700)
            ventana.show()

            ajustar_imagen()  # Aplicar escalado inicial
            self.ventana_imagen = ventana  # mantener referencia para evitar GC

        label.mousePressEvent = lambda event: expandir_imagen()
        self.graficas_layout.addWidget(label)



class DetallesPacienteWindow(QMainWindow):
    def __init__(self, paciente, db_path):
        super().__init__()
        self.setWindowTitle("Detalles del Paciente")
        self.setGeometry(200, 200, 600, 400)

        self.db_path = db_path
        self.paciente = paciente

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        ident = paciente.get('cedula') or paciente.get('numero_identificacion', 'Sin ID')
        label = QLabel(f"Historial de mediciones de {paciente.get('nombre', 'Desconocido')} (ID: {ident})")
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("font-size: 18px; font-weight: bold; margin: 10px;")
        layout.addWidget(label)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Fecha", "Altura", "Peso", "Cintura", "Cadera", "IMC"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        self.cargar_mediciones()

    def cargar_mediciones(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT date, height, weight, waist, hip 
                FROM mediciones 
                WHERE patient_id = ? 
                ORDER BY date DESC
            """, (self.paciente["cedula"],))

            resultados = cursor.fetchall()
            print("CEDULA:", self.paciente["cedula"])
            print("RESULTADOS:", resultados)
            self.table.setRowCount(len(resultados))

            for row, (fecha, altura, peso, cintura, cadera) in enumerate(resultados):
                imc = round(peso / ((altura / 100) ** 2), 2) if altura and peso else "-"
                self.table.setItem(row, 0, QTableWidgetItem(str(fecha)))
                self.table.setItem(row, 1, QTableWidgetItem(str(altura)))
                self.table.setItem(row, 2, QTableWidgetItem(str(peso)))
                self.table.setItem(row, 3, QTableWidgetItem(str(cintura) if cintura else "-"))
                self.table.setItem(row, 4, QTableWidgetItem(str(cadera) if cadera else "-"))
                self.table.setItem(row, 5, QTableWidgetItem(str(imc)))
        except Exception as e:
            print(f"Error cargando mediciones: {e}")
        finally:
            conn.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = DashboardWindow()
    window.show()
    sys.exit(app.exec())