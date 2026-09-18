"""
Vérification X-API-KEY pour routes sensibles (backtests, trading).

Quand DEXTERIO_API_KEY est défini dans l'environnement, toute requête doit
envoyer le même secret en en-tête X-API-KEY. Comparaison résistante au timing sur une
empreinte HMAC-SHA-256 des deux chaînes, sous une clé tirée au démarrage du processus.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from typing import Optional

from fastapi import Header, HTTPException, status


# Clé de hachage tirée au démarrage, jamais écrite nulle part et jamais la même d'un
# processus à l'autre. Elle ne protège aucun stockage — il n'y en a pas — mais elle rend le
# condensé comparé **non reproductible** : avec un `sha256(secret)` nu, quiconque devine la clé
# d'API fabrique exactement le tampon que ce module compare. Signalé par CodeQL le 18/09/2026
# (`py/weak-sensitive-data-hashing`, seule alerte HAUTE des sept dépôts publics).
_PEPPER = secrets.token_bytes(32)


def _empreinte(valeur: str) -> bytes:
    """Le tampon de taille fixe sur lequel porte la comparaison."""
    return hmac.new(_PEPPER, valeur.encode("utf-8"), hashlib.sha256).digest()


def _constant_time_key_match(provided: str, expected: str) -> bool:
    """Compare deux secrets sans dépendre de longueurs identiques.

    Le détour par un condensé n'est pas du stockage de mot de passe : les deux côtés sont des
    textes clairs, hachés à la volée pour que `compare_digest` porte sur deux tampons de MÊME
    taille — sinon la comparaison fuite la longueur du secret attendu. Passer à un KDF serait
    donc faux ici : on ne compare pas deux clairs avec bcrypt.
    """
    return hmac.compare_digest(_empreinte(provided), _empreinte(expected))


def require_dexterio_api_key(
    x_api_key: Optional[str] = Header(None, alias="X-API-KEY"),
) -> None:
    """
    Dépendance FastAPI : exige X-API-KEY si DEXTERIO_API_KEY est configuré.

    Mode dev : si DEXTERIO_API_KEY est absent ou vide après strip → pas d'exigence.
    Réponse unique 401 (message générique) si fourni invalide ou manquant en prod.
    """
    expected = (os.getenv("DEXTERIO_API_KEY") or "").strip()
    if not expected:
        return

    if not x_api_key or not x_api_key.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )

    if not _constant_time_key_match(x_api_key.strip(), expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )
