"""ExecutionEngine — priorité TP2 sur TP1, et pas de double fermeture.

⚠️ **Ce fichier était un SCRIPT, pas un test** (converti le 18/09/2026, contenu conservé).

Il vivait dans `backend/tests/`, donc pytest l'**importait à chaque collecte** — la bannière
s'imprimait, le moteur se construisait, les `assert` s'exécutaient. Mais il ne définissait
aucune fonction `test_*` : il apportait **zéro test** à la suite.

Ce que ça coûtait, et c'est pire que « invisible » :

- une régression du moteur d'exécution n'aurait pas produit un test rouge, mais une **erreur de
  collecte** — `Interrupted: 1 error during collection` — qui **arrête toute la suite** avant
  d'avoir lancé le moindre test ailleurs ;
- son `sys.exit(1)` sur échec d'ordre aurait **tué pytest** ;
- et le compte de tests du dépôt n'aurait pas bougé d'une unité, donc personne n'aurait vu
  qu'une vérification avait disparu.

Les contrôles ci-dessous sont **exactement** ceux du script, avec ses valeurs : un LONG SPY
entrée 100, stop 98, TP1 102, TP2 104, 50 parts. Rien n'a été affaibli.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from engines.execution.paper_trading import ExecutionEngine
from engines.risk_engine import RiskEngine
from models.risk import PositionSizingResult
from models.setup import Setup


@pytest.fixture
def moteur() -> ExecutionEngine:
    return ExecutionEngine(RiskEngine(initial_capital=10000.0))


@pytest.fixture
def setup_long() -> Setup:
    return Setup(
        symbol="SPY",
        direction="LONG",
        entry_price=100.0,
        stop_loss=98.0,
        take_profit_1=102.0,
        take_profit_2=104.0,
        risk_reward=2.0,
        quality="A",
        final_score=0.8,
        confluences_count=3,
        playbook_matches=[],
        timestamp=datetime.now(timezone.utc),
        trade_type="DAILY",
        market_bias="bullish",
        session="NY",
    )


@pytest.fixture
def allocation() -> dict:
    return {
        "risk_pct": 1.0,
        "risk_tier": 1.0,
        "risk_dollars": 100.0,
        "position_calc": PositionSizingResult(
            risk_amount=100.0,
            position_size=50.0,
            risk_tier=1.0,
            distance_stop=2.0,
            multiplier=1.0,
            valid=True,
        ),
    }


def _ouvrir(moteur, setup_long, allocation) -> str:
    resultat = moteur.place_order(
        setup_long, allocation, current_time=datetime.now(timezone.utc))
    assert resultat["success"], (
        # Le script faisait `sys.exit(1)` ici, ce qui tuait pytest au lieu de rapporter.
        f"l'ordre n'a pas ete place : {resultat.get('reason', 'raison inconnue')}"
    )
    return resultat["trade_id"]


def test_un_ordre_place_ouvre_exactement_un_trade(moteur, setup_long, allocation):
    _ouvrir(moteur, setup_long, allocation)
    assert len(moteur.open_trades) == 1


def test_le_prix_qui_atteint_TP2_ne_declenche_PAS_TP1(moteur, setup_long, allocation):
    """La priorité : à 104,5 le LONG a franchi TP1 (102) ET TP2 (104). Un seul doit tirer."""
    _ouvrir(moteur, setup_long, allocation)

    evenements = moteur.update_open_trades({"SPY": 104.5})
    types = [e["event_type"] for e in evenements]

    assert types.count("TP2_HIT") == 1, f"attendu 1 TP2_HIT, obtenu {types}"
    assert types.count("TP1_HIT") == 0, f"TP1 devait etre saute, obtenu {types}"


def test_le_trade_ferme_UNE_seule_fois_sur_TP2(moteur, setup_long, allocation):
    """« pas de double close » — le défaut que ce fichier a été écrit pour attraper."""
    _ouvrir(moteur, setup_long, allocation)
    moteur.update_open_trades({"SPY": 104.5})
    assert len(moteur.open_trades) == 0, (
        f"il reste {len(moteur.open_trades)} trade(s) ouvert(s) apres TP2")


def test_le_prix_qui_atteint_TP1_seul_ne_declenche_PAS_TP2(moteur, setup_long, allocation):
    """Le contrepoids : à 102,2 seul TP1 est franchi. Sans ce cas, une règle qui tirerait
    toujours TP2 passerait le test du dessus."""
    _ouvrir(moteur, setup_long, allocation)

    evenements = moteur.update_open_trades({"SPY": 102.2})
    types = [e["event_type"] for e in evenements]

    assert types.count("TP1_HIT") == 1, f"attendu 1 TP1_HIT, obtenu {types}"
    assert types.count("TP2_HIT") == 0, f"TP2 n'est pas atteint a 102,2, obtenu {types}"


def test_le_trade_ferme_aussi_sur_TP1_seul(moteur, setup_long, allocation):
    _ouvrir(moteur, setup_long, allocation)
    moteur.update_open_trades({"SPY": 102.2})
    assert len(moteur.open_trades) == 0
