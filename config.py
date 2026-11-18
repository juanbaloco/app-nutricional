# config.py
import sys
from pathlib import Path

if getattr(sys, 'frozen', False):
    BASE_PATH = Path(sys.executable).parent
else:
    BASE_PATH = Path(__file__).resolve().parent

DB_PATH = BASE_PATH / "nutriclinic.db"
PROJECT_ROOT = Path(__file__).resolve().parent.parent

