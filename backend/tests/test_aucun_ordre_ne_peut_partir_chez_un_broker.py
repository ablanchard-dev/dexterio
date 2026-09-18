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


# ── Ce qui compte comme « savoir passer un ordre ». ──────────────────────────────────────────
#
# ⚠️ 18/09/2026 — LA LISTE BLANCHE NE PROTÉGEAIT QUE CE QU'ELLE RECONNAISSAIT.
#
# Elle cherchait UN nom de méthode : `place_order`. Une liste blanche est pourtant plus solide
# qu'une liste noire — mais seulement sur sa surface de reconnaissance, et celle-ci était une
# ORTHOGRAPHE. Mesuré en lui présentant les noms qu'un développeur donnerait à la même
# opération : **1 reconnu sur 12**. Passaient `submit_order` (le nom d'Interactive Brokers),
# `create_order` (celui de ccxt), `send_order`, `execute_order`, `open_position`, `buy`,
# `sell`…
#
# 🔴 Et le plus parlant : **`place_bracket_order`**. C'est le nom même que l'avertissement du
# README cite comme « reste à activer » — le routage des ordres bracket vers IBKR. Ce garde-fou
# a été écrit à propos de cette phrase, et ne l'aurait pas vue passer.
#
# On reconnaît donc une CAPACITÉ : un nom qui veut dire « envoyer un ordre / ouvrir une
# position ». Et on dit explicitement ce qui reste dehors, sinon la garde accuserait un
# backtest qui lit, annule ou simule des ordres — et se ferait retirer.
VERBES_D_ENVOI = ("place", "submit", "send", "execute", "route", "open", "enter", "create")

# Ce qui n'ouvre AUCUNE position, et doit rester libre : un backtest en a besoin.
# `cancel_order` est volontairement ici — annuler ne prend pas de position. Si un jour le dépôt
# annule chez un vrai broker, c'est le garde de la passerelle ci-dessous qui le dira.
NON_ACCUSES = ("get_", "cancel_", "simulate_", "_record", "on_", "to_dict", "from_", "load_",
               "read_", "list_", "count_", "fetch_")


def sait_envoyer_un_ordre(nom: str) -> bool:
    """Ce nom de méthode désigne-t-il l'envoi d'un ordre ?"""
    n = nom.lower().lstrip("_")
    if any(n.startswith(p) or p in n for p in NON_ACCUSES):
        return False
    if n in {"buy", "sell"} or n.endswith(("_buy", "_sell")):
        return True
    if "order" in n or "position" in n or "trade" in n:
        # 🔴 Le verbe doit être en TÊTE, pas n'importe où. Première version de cette règle :
        # elle acceptait le verbe en infixe, et a immédiatement accusé
        # `TradingPipeline.update_open_positions` — où « open positions » est un NOM (les
        # positions ouvertes), pas le verbe « ouvrir une position ». C'est le code d'Alex qui
        # a attrapé mon erreur, en l'exécutant. Une méthode qui envoie un ordre commence par
        # son verbe : `place_order`, `submit_order`, `open_position`, `enter_trade`.
        return any(n.startswith(v) for v in VERBES_D_ENVOI)
    return False


def porteurs_de_place_order(racine: Path) -> list[str]:
    """Les classes qui savent envoyer un ordre, sous la forme 'fichier:Classe'.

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
                if isinstance(membre, (ast.FunctionDef, ast.AsyncFunctionDef)) and sait_envoyer_un_ordre(membre.name):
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


def test_la_reconnaissance_voit_chaque_facon_de_nommer_un_envoi_d_ordre():
    """🔴 Sans ceci, la liste blanche protège une seule orthographe et personne ne le sait.

    Mesure du 18/09/2026 : la version d'avant en reconnaissait **1 sur 12**. Dont
    `place_bracket_order` — le nom même que l'avertissement du README cite comme « reste à
    activer ». Le garde-fou avait été écrit à propos de cette phrase.
    """
    aveugles = [
        f"{nom}  ({pourquoi})"
        for nom, pourquoi in [
            ("place_order", "deja reconnu"),
            ("submit_order", "le nom d'Interactive Brokers"),
            ("send_order", "les passerelles FIX"),
            ("create_order", "le nom de ccxt"),
            ("execute_order", "les moteurs maison"),
            ("route_order", "le vocabulaire du routage"),
            ("open_position", "dit en termes de position"),
            ("enter_trade", "dit en termes de trade"),
            ("place_bracket_order", "celui que le README cite comme 'reste a activer'"),
            ("buy", "la forme la plus courte, et la plus facile a ecrire"),
            ("sell", "idem"),
            ("market_buy", "variante"),
        ]
        if not sait_envoyer_un_ordre(nom)
    ]
    assert not aveugles, "la reconnaissance ne voit pas :\n  " + "\n  ".join(aveugles)


def test_la_reconnaissance_n_accuse_pas_ce_qui_n_ouvre_aucune_position():
    """Le contrepoids, et il n'est pas théorique : sans lui cette garde accusait le pipeline.

    Un backtest lit, annule, simule et journalise des ordres. Une garde qui refuse tout ne
    protège rien — elle se fait retirer à la première exécution rouge sans faute.
    """
    accuses = [
        f"{nom}  ({pourquoi})"
        for nom, pourquoi in [
            ("get_order", "lecture"),
            ("cancel_order", "annulation — n'ouvre aucune position"),
            ("simulate_order", "simulation explicite"),
            ("_record_order", "journalisation interne"),
            ("order_to_dict", "serialisation"),
            ("on_order_filled", "rappel d'evenement"),
            ("update_open_positions", "« positions ouvertes » est un NOM, pas un verbe"),
            ("close_all_positions_eod", "fermeture de fin de journee"),
            ("count_orders", "comptage"),
            ("fetch_order_status", "lecture distante"),
        ]
        if sait_envoyer_un_ordre(nom)
    ]
    assert not accuses, "faux positifs :\n  " + "\n  ".join(accuses)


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
