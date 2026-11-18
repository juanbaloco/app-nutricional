import sqlite3
from pathlib import Path
import sys


from config import DB_PATH as db_path
from database.seguridad import hash_password



def registrar_usuario(name, identification, email, password, role="Nutricionista"):
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Verificar duplicados
        cursor.execute("SELECT * FROM usuarios WHERE email = ? OR identification = ?", (email, identification))
        if cursor.fetchone():
            return False, "Ya existe un usuario con ese correo o identificación."

        # Insertar el nuevo usuario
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
