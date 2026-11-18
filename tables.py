from database.db import engine, Base
from models.usuario import Usuario
from models.medicion import Medicion
from models.paciente import Paciente
from models.paciente_neonato import PacienteNeonato
Base.metadata.create_all(bind=engine)

print("¡Tablas creadas exitosamente!")

