"""La porte X-API-KEY : la seule chose qui protège les routes sensibles, et rien ne la testait.

Trouvé le 18/09/2026 en activant CodeQL sur les dépôts publics — 20 alertes, dont **une seule
haute**, et elle pointait ici : `py/weak-sensitive-data-hashing`, `backend/security/api_key.py:21`.

Ce que l'alerte a révélé, et ce n'est pas ce qu'elle croyait : **la porte elle-même n'avait aucun
test**. Ni le mode dev (pas de clé configurée → pas d'exigence), ni le refus d'un en-tête absent,
ni le refus d'une mauvaise clé. Une régression sur `require_dexterio_api_key` aurait ouvert les
routes de backtest et de trading sans qu'une ligne rouge n'apparaisse.

Sur l'alerte elle-même : le SHA-256 ici ne stocke **rien** — les deux côtés sont des textes clairs
hachés à la volée, pour que `compare_digest` porte sur deux tampons de même longueur et ne fuite
pas la longueur du secret. Ce n'est donc pas un stockage de mot de passe, et passer à un KDF
serait faux (on ne compare pas deux clairs avec bcrypt). Le condensé est en revanche
**reproductible par quiconque devine la clé**, ce qu'une clé HMAC tirée au démarrage supprime —
c'est la construction canonique, et c'est ce que le module fait désormais.
"""
from __future__ import annotations

import hashlib
import importlib

import pytest
from fastapi import HTTPException

import security.api_key as gate


@pytest.fixture(autouse=True)
def _sans_cle(monkeypatch):
    monkeypatch.delenv("DEXTERIO_API_KEY", raising=False)
    yield


def test_sans_cle_configuree_la_porte_est_ouverte():
    """Mode dev : personne ne doit avoir à inventer un secret pour lancer le projet."""
    assert gate.require_dexterio_api_key(None) is None


def test_avec_une_cle_configuree_un_en_tete_absent_est_refuse(monkeypatch):
    monkeypatch.setenv("DEXTERIO_API_KEY", "secret-de-prod")
    with pytest.raises(HTTPException) as e:
        gate.require_dexterio_api_key(None)
    assert e.value.status_code == 401


@pytest.mark.parametrize("fourni", ["", "   ", "mauvaise", "secret-de-prod-plus-long", "secret"])
def test_une_mauvaise_cle_est_refusee_quelle_que_soit_sa_longueur(monkeypatch, fourni):
    monkeypatch.setenv("DEXTERIO_API_KEY", "secret-de-prod")
    with pytest.raises(HTTPException) as e:
        gate.require_dexterio_api_key(fourni)
    assert e.value.status_code == 401
    assert e.value.detail == "Unauthorized", "le message ne doit jamais dire CE qui a échoué"


def test_la_bonne_cle_passe_meme_entouree_d_espaces(monkeypatch):
    monkeypatch.setenv("DEXTERIO_API_KEY", "  secret-de-prod  ")
    assert gate.require_dexterio_api_key(" secret-de-prod ") is None


def test_la_comparaison_ne_depend_pas_de_la_longueur():
    """Le point de tout le détour par un condensé : deux tampons de même taille."""
    assert gate._constant_time_key_match("abc", "abc") is True
    assert gate._constant_time_key_match("abc", "abcdefghijklmnop") is False


def test_le_condense_compare_n_est_PAS_reproductible_a_partir_du_seul_secret():
    """🔴 Le fond de l'alerte CodeQL, et la vraie amélioration.

    Avec un `sha256(secret)` nu, quiconque devine la clé peut fabriquer le condensé exact que
    le module compare. Avec une clé HMAC tirée au démarrage du processus et jamais écrite,
    c'est impossible — même en connaissant la clé d'API.
    """
    nu = hashlib.sha256(b"secret-de-prod").digest()
    assert gate._empreinte("secret-de-prod") != nu


def test_la_cle_de_hachage_change_a_chaque_processus():
    """Elle est tirée au hasard au chargement : deux chargements ne donnent pas la même."""
    avant = gate._empreinte("x")
    recharge = importlib.reload(gate)
    assert recharge._empreinte("x") != avant
