"""Hash y verificación de contraseñas con PBKDF2-SHA256 (solo biblioteca estándar).

Formato guardado: pbkdf2_sha256$<iteraciones>$<sal_hex>$<hash_hex>
"""
import hashlib
import hmac
import secrets

_ALGORITMO = "pbkdf2_sha256"
_ITERACIONES = 600_000


def hash_password(password: str) -> str:
    sal = secrets.token_bytes(16)
    derivada = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sal, _ITERACIONES)
    return f"{_ALGORITMO}${_ITERACIONES}${sal.hex()}${derivada.hex()}"


def verify_password(password: str, guardado: str) -> bool:
    try:
        algoritmo, iteraciones, sal_hex, hash_hex = guardado.split("$")
    except (ValueError, AttributeError):
        return False
    if algoritmo != _ALGORITMO:
        return False
    derivada = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(sal_hex), int(iteraciones)
    )
    return hmac.compare_digest(derivada.hex(), hash_hex)
