# NutriClinicIMB — Sistema de Gestión Nutricional Antropométrica

Aplicación de escritorio para nutricionistas de una clínica de cuarto nivel en Cali. Centraliza el registro de pacientes (regulares y neonatos), sus medidas antropométricas y la evolución del crecimiento comparada con las **curvas de Fenton**, y genera informes en PDF.

> Nació como proyecto de Ingeniería de Software en la Universidad Autónoma de Occidente (2025) y hoy **lo usa en su trabajo diario una nutricionista de una clínica de cuarto nivel en Cali**. Los datos de las capturas son ficticios.

<p align="center">
  <img src="assets/curva-peso-fenton.png" width="48%" alt="Curva de peso según Fenton">
  <img src="assets/curva-longitud-pc-fenton.png" width="48%" alt="Curva de longitud y perímetro cefálico según Fenton">
</p>

## El problema

Hoy la gestión nutricional en el área se hace a mano o con herramientas que no cubren a todos los pacientes: neonatos, adultos mayores, pacientes con discapacidad motora o de larga estancia. NutriClinicIMB reúne en un solo lugar el registro, el seguimiento y los reportes.

## Funcionalidades

- **Autenticación**: inicio de sesión, registro de nutricionistas con validación de contraseña fuerte y recuperación de contraseña.
- **Pacientes**: registro de pacientes regulares y neonatos (con edad gestacional).
- **Medidas antropométricas**: peso, talla, perímetro cefálico, cintura y cadera, con validación de entradas.
- **Curvas de crecimiento**: gráficas de peso, longitud y perímetro cefálico frente a los percentiles P3, P50 y P97 de Fenton.
- **Plan alimenticio**: base de alimentos con macronutrientes y planes por paciente.
- **Informes en PDF**: reporte del paciente con su historial y gráficas.
- **Ejecutable**: empaquetado para Windows con PyInstaller.

## Tecnologías

| Área | Herramienta |
|---|---|
| Lenguaje | Python 3.12 |
| Interfaz | PySide6 (Qt) y Qt Charts |
| Datos | SQLite, SQLAlchemy |
| Gráficas | Matplotlib |
| Reportes | ReportLab |
| Empaquetado | PyInstaller |

## Estructura

```text
NutriClinicIMB/
├── login.py                 Punto de entrada (inicio de sesión)
├── config.py                Rutas de la app y de la base de datos
├── tables.py                Crea las tablas con SQLAlchemy
├── Dashboard/               Panel principal: pacientes, medidas, gráficas, planes, informes
├── Registro/                Registro de nutricionistas
├── Inicio_seccion/          Recuperación de contraseña
├── database/                Conexión, registro de usuarios y hash de contraseñas
├── models/                  Modelos: Usuario, Paciente, PacienteNeonato, Medicion
└── assets/                  Diagrama de casos de uso y capturas
```

## Cómo ejecutarlo

```bash
python -m venv .venv
.venv\Scripts\activate          # en Windows
pip install -r requirements.txt
python login.py
```

La base de datos `nutriclinic.db` se crea sola la primera vez. Para generar el ejecutable: `pyinstaller NutriClinicIMB.spec`.

## Diseño

<p align="center"><img src="assets/diagrama-casos-de-uso.png" width="80%" alt="Diagrama de casos de uso"></p>

## Seguridad

- Las contraseñas se guardan con hash **PBKDF2-SHA256** (600.000 iteraciones y sal aleatoria), nunca en texto plano.
- Las consultas SQL usan parámetros, lo que previene la inyección SQL.
- La base de datos y los informes generados quedan fuera del repositorio (`.gitignore`).

## Equipo

Juan José Baloco Sánchez · Juan Andrés Montealegre Calambas · José David Aguirre Salinas · David Astudillo · Gabriel Armando Gil

Docente: Sandra Lucía Guañarita Fernández
