"""Point de départ. Construisez votre API en suivant le TP 01."""


# Étape 5. Chargez le JSON au démarrage : GET /health doit annoncer la version du modèle.
# Étape 6. Décrivez les champs avec Pydantic, puis calculez le score dans POST /predict.
# Étape 7. Demandez un jeton sur /predict. Gardez /health accessible pour Render.

import os
import json
import math
import hmac

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, ConfigDict

app = FastAPI(title="Mon API de crédit fictive", version="1.0.0")

# ============================================================
# 2. CHARGEMENT DU MODELE JSON
# ============================================================

# Le fichier modele-credit.json doit être à côté de api.py
# Le fichier modele-credit.json doit être à côté de api.py

chemin = Path(__file__).resolve().parent / "modele-credit.json"

modele = json.loads(
    chemin.read_text(encoding="utf-8")
)


# ============================================================
# 3. AUTHENTIFICATION BEARER
# ============================================================

security = HTTPBearer(auto_error=False)


def verifier_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
):
    """
    Vérifie le jeton Bearer envoyé dans l'en-tête Authorization.
    """

    # Récupérer le jeton attendu
    token_attendu = os.environ.get("TP01_API_TOKEN", "")

    # Vérifier la configuration
    if not token_attendu:
        raise HTTPException(
            status_code=503,
            detail="Jeton API non configuré"
        )

    # Vérifier la présence du jeton Bearer
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Jeton Bearer manquant ou invalide",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Comparer les jetons de manière sécurisée
    if not hmac.compare_digest(
        credentials.credentials.encode("utf-8"),
        token_attendu.encode("utf-8")
    ):
        raise HTTPException(
            status_code=401,
            detail="Jeton Bearer invalide",
            headers={"WWW-Authenticate": "Bearer"}
        )


# ============================================================
# 4. MODELE PYDANTIC : DOSSIER
# ============================================================

class Dossier(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    # Identifiant : DEMO- suivi de trois chiffres
    dossier_id: str = Field(
        pattern=r"^DEMO-[0-9]{3}$"
    )

    # Revenu mensuel : entre 1 et 1 000 000 euros
    revenu_mensuel_eur: int = Field(
        gt=0,
        le=1000000
    )

    # Mensualité : entre 0 et 1 000 000 euros
    mensualite_eur: int = Field(
        ge=0,
        le=1000000
    )

    # Nombre de retards récents : entre 0 et 12
    retards_recents: int = Field(
        ge=0,
        le=12
    )


# ============================================================
# 5. ROUTE GET /health
# ============================================================

@app.get("/health")
def health():

    # Vérifier que le jeton serveur est configuré
    token_attendu = os.environ.get("TP01_API_TOKEN", "")

    if not token_attendu:
        raise HTTPException(
            status_code=503,
            detail="Jeton API non configuré"
        )

    return {
        "status": "ok",
        "version_modele": modele["version_modele"]
    }


# ============================================================
# 6. ROUTE POST /predict
# ============================================================

@app.post(
    "/predict",
    dependencies=[Depends(verifier_token)]
)
def predict(dossier: Dossier):

    # --------------------------------------------------------
    # Étape 1 : calculer la part du revenu
    # --------------------------------------------------------

    part_revenu = (
        dossier.mensualite_eur
        / dossier.revenu_mensuel_eur
    )

    # --------------------------------------------------------
    # Étape 2 : récupérer les coefficients du modèle JSON
    # --------------------------------------------------------

    intercept = modele["intercept"]

    poids_part_revenu = modele["coefficients"]["part_du_revenu"]

    poids_retards = modele["coefficients"]["retards_recents"]

    # --------------------------------------------------------
    # Étape 3 : calculer le logit
    # --------------------------------------------------------

    z = (
        intercept
        + poids_part_revenu * part_revenu
        + poids_retards * dossier.retards_recents
    )

    # --------------------------------------------------------
    # Étape 4 : appliquer la fonction sigmoïde
    # --------------------------------------------------------

    if z >= 0:
        p = 1 / (1 + math.exp(-z))
    else:
        exp_z = math.exp(z)
        p = exp_z / (1 + exp_z)

    # --------------------------------------------------------
    # Étape 5 : calculer le score sur 100
    # --------------------------------------------------------

    score = round(p * 100, 1)

    # --------------------------------------------------------
    # Étape 6 : retourner la prédiction
    # --------------------------------------------------------

    return {
        "dossier_id": dossier.dossier_id,
        "score_demo": score,
        "version_modele": modele["version_modele"]
    }