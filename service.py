"""Ajouter l’identité de la livraison à l’API de crédit construite au TP01a."""

from hashlib import sha256
from pathlib import Path

from api import app

# Lire les octets au démarrage, au moment où api.py charge les coefficients.
VERSION_SERVICE = Path("release.txt").read_text(encoding="utf-8").strip()
EMPREINTE_MODELE = sha256(Path("modele-credit.json").read_bytes()).hexdigest()


@app.get("/release")
def release() -> dict[str, str]:
    """Identifier la livraison et les poids effectivement embarqués."""
    return {"release": VERSION_SERVICE, "modele_sha256": EMPREINTE_MODELE}
