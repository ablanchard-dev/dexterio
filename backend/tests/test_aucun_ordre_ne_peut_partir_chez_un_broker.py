"""La phrase de statut du README est-elle tenue par le code, ou seulement écrite ?

Le README ouvre sur :

    > ⚠️ **Status: research.** This is not a live or profitable trading system.

Mesuré le 17/09/2026 : **aucun des 602 tests ne tenait cette phrase.** Le dépôt contient
pourtant `engines/execution/ibkr_gateway.py` (Interactive Brokers), une route
`POST /control` qui lit `LIVE_TRADING_ENABLED` et `EXECUTION_BACKEND == "ibkr"`, et un
avertissement qui dit tout haut ce qui manquait :

    « le routage des ordres bracket vers IBKR dans ExecutionEngine reste à activer —
      les positions peuvent encore être simulées en local **selon la build** »

« Selon la build » est l'aveu : le code ne savait pas lui-même s'il était papier ou réel.
Aujourd'hui la promesse tient — par ABSENCE, car personne n'a écrit le routage. Une absence
n'est pas une serrure : le jour où quelqu'un branche `place_order` sur IBKR, rien ne
rougirait.

Le garde-fou est STRUCTUREL, sur l'AST : `place_order` ne peut être implémenté que par des
exécuteurs PAPIER connus. Un nouvel exécuteur fait tomber ce test, ce qui force une
décision explicite au lieu d'un glissement silencieux.
"""
from __future__ import annotations

import ast
from pathlib import Path

# Ce fichier vit dans `backend/tests/` : c'est le SEUL dossier collecte
# (`pytest.ini` -> testpaths = backend/tests, et la CI tourne avec working-directory backend).
# Pose ailleurs, le garde-fou existe sans jamais s'executer — soit exactement le defaut
# qu'il traque.
BACKEND = Path(__file__).resolve().parents[1]

# Les seuls porteurs légitimes de `place_order`, par FICHIER et classe — pas par le seul nom
# de classe : un exécuteur live baptisé « PaperLocalBroker » passerait une liste de noms.
AUTORISES = {
    "engines/execution/broker_interface.py:Broker": "le contrat abstrait, son corps lève NotImplementedError",
    "engines/execution/broker_paper_local.py:PaperLocalBroker": "l'exécuteur papier en mémoire",
    "engines/execution/paper_trading.py:ExecutionEngine": "le moteur d'exécution papier (docstring : « Paper Trading »)",
}


def porteurs_de_place_order(racine: Path) -> list[str]:
    """Les classes qui définissent `place_order`, sous la forme 'fichier:Classe'.

    `utf-8-sig` et pas `utf-8` : un fichier du dépôt porte un BOM. Python l'accepte à
    l'import, mais `ast.parse` sur un texte lu en `utf-8` voit un U+FEFF et lève — le
    garde-fou serait tombé sur sa propre lecture, pas sur un défaut du produit.
    """
    trouves: list[str] = []
    for chemin in racine.rglob("*.py"):
        if ".venv" in chemin.parts or "site-packages" in chemin.parts or "tests" in chemin.parts:
            continue
        arbre = ast.parse(chemin.read_text(encoding="utf-8-sig"), filename=str(chemin))
        for noeud in ast.walk(arbre):
            if not isinstance(noeud, ast.ClassDef):
                continue
            for membre in noeud.body:
                if isinstance(membre, (ast.FunctionDef, ast.AsyncFunctionDef)) and membre.name == "place_order":
                    rel = chemin.relative_to(racine).as_posix()
                    trouves.append(f"{rel}:{noeud.name}")
    return trouves


def test_seuls_des_executeurs_papier_savent_passer_un_ordre():
    porteurs = porteurs_de_place_order(BACKEND)
    assert porteurs, "le garde-fou ne trouve plus aucun `place_order` : il ne garde plus rien"

    inattendus = [p for p in porteurs if p not in AUTORISES]
    assert not inattendus, (
        "Le README annonce « not a live trading system ». Ces classes savent passer un ordre "
        "et ne sont pas des exécuteurs papier connus :\n  " + "\n  ".join(inattendus)
    )


def test_la_passerelle_IBKR_ne_sait_que_tester_la_connexion():
    """Elle existe, et c'est bien : le point est qu'elle ne place rien.

    `ibkr_gateway.py` est importée par `routes/trading.py`. Tant qu'elle ne contient qu'un
    test de connectivité, `POST /control` ne peut pas envoyer d'ordre chez un vrai broker,
    quel que soit `LIVE_TRADING_ENABLED`.
    """
    passerelle = BACKEND / "engines" / "execution" / "ibkr_gateway.py"
    arbre = ast.parse(passerelle.read_text(encoding="utf-8-sig"), filename=str(passerelle))
    noms = {
        n.name
        for n in ast.walk(arbre)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    }
    interdits = {n for n in noms if "order" in n.lower() or "trade" in n.lower()}
    assert not interdits, f"la passerelle IBKR a gagne un chemin d'ordre : {sorted(interdits)}"


def test_le_garde_fou_VOIT_un_executeur_live_ajoute(tmp_path):
    """Un garde-fou qu'on ne peut pas faire tomber sur commande ne prouve rien.

    Sans ce test, celui du dessus prouverait surtout que rien ne s'appelle `place_order`.
    """
    (tmp_path / "broker_ibkr.py").write_text(
        "class IbkrBroker:\n"
        "    def place_order(self, symbol, side, quantity):\n"
        "        return self._ib.placeOrder(symbol, side, quantity)\n",
        encoding="utf-8",
    )

    porteurs = porteurs_de_place_order(tmp_path)

    assert porteurs == ["broker_ibkr.py:IbkrBroker"], porteurs
    assert porteurs[0] not in AUTORISES
