"""« no network or API keys required » — la promesse du README, mise à l'épreuve.

Mesuré le 18/09/2026 : les 618 tests passent avec TOUTE sortie réseau bloquée **et** les deux
variables de clé retirées de l'environnement. La promesse était vraie, et tenue par rien. Un
test qui appellerait une API passerait au vert sur une machine connectée et casserait chez qui
clone, sans qu'une ligne le dise.

Le blocage vit dans `conftest.py` (il doit s'installer avant tout import de test). Ce fichier
existe pour une seule raison : **prouver qu'il mord encore**.

⚠️ Ce test a d'abord été écrit DANS `conftest.py` — que pytest ne collecte pas. Il n'a jamais
tourné, et le compte de tests n'avait pas bougé : 618 avant, 618 après. C'est exactement le
défaut que ce dépôt a déjà connu (une garde posée hors des `testpaths`). Il vit donc ici.
"""
import socket

import pytest


def test_le_blocage_reseau_MORD_vraiment():
    """🔴 Un bloqueur devenu inopérant laisserait passer exactement ce qu'il doit arrêter.

    C'est le défaut le plus discret possible : la suite resterait verte, et « no network »
    ne serait plus tenu par rien, sans qu'aucune ligne ne change.
    """
    # On ne fait PAS `from conftest import ...` : selon la disposition du depot, le dossier du
    # conftest n'est pas sur `sys.path`. Verifier le NOM ecarte aussi un faux positif : une
    # panne DNS leve `gaierror`, pas ca.
    with pytest.raises(Exception) as leve:
        socket.create_connection(("example.com", 80), timeout=1)
    assert type(leve.value).__name__ == "SortieReseauInterdite", (
        f"la sortie a echoue pour une autre raison ({type(leve.value).__name__})"
    )


def test_la_boucle_locale_reste_ouverte():
    """Le contrepoids : couverture et débogueur s'en servent. Tout interdire testerait pytest."""
    serveur = socket.socket()
    serveur.bind(("127.0.0.1", 0))
    serveur.listen(1)
    try:
        with socket.create_connection(serveur.getsockname(), timeout=2):
            pass
    finally:
        serveur.close()
