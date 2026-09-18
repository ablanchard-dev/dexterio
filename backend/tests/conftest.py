import sys
from pathlib import Path

import pytest

# Ensure the backend/ dir is on sys.path so tests can import 'models', 'engines', 'backtest', 'scripts'.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


# ---------------------------------------------------------------------------
# Dette de test connue et documentée.
#
# Ces tests échouent pour des raisons explicites (pas des bugs cachés). Ils
# sont marqués `xfail` avec leur cause exacte plutôt que d'être supprimés, pour
# rester visibles et traçables. À lever un par un quand le sujet est traité.
# ---------------------------------------------------------------------------
_R_BREAKEVEN = (
    "ExecutionEngine moves the breakeven stop to entry+0.7R (profit-lock) whereas paper_trading "
    "moves it to exact entry; this test asserts exact-entry. Needs a domain decision on the "
    "intended breakeven target (and the two engines reconciled) before changing the assertion."
)

_KNOWN_XFAILS = {
    "test_phase3b_execution.py::test_legacy_playbook_breakeven_uses_yaml_value": _R_BREAKEVEN,
    # Résolus depuis (donc plus listés ici) : gap ET-flooring, migration pytz→zoneinfo,
    # drift d'allowlist (modes.yml), valeurs YAML News_Fade re-tunées, signature du mock
    # evaluate_all_playbooks, encodage Windows UTF-8 ; test_date_slicing -> skip si la
    # donnée parquet est absente.
}


def pytest_collection_modifyitems(config, items):
    for item in items:
        for suffix, reason in _KNOWN_XFAILS.items():
            if item.nodeid.endswith(suffix):
                item.add_marker(pytest.mark.xfail(reason=reason, strict=False))
                break


# ─────────────────────────────────────────────────────────────────────────────────────────
# « no network or API keys required » — la promesse du README, tenue par la suite elle-même.
#
# Mesuré le 18/09/2026 : les 618 tests passent avec TOUTE sortie réseau bloquée et les deux
# variables de clé de l'environnement retirées. La promesse était donc vraie — et tenue par
# rien. Un test qui appellerait une API passerait au vert sur une machine connectée et
# casserait chez qui clone, sans qu'une ligne le dise.
#
# La boucle locale reste ouverte : la couverture et le débogueur s'en servent, et l'interdire
# testerait pytest plutôt que le produit.
import socket as _socket

_CONNECT = _socket.socket.connect
_CONNECT_EX = _socket.socket.connect_ex


class SortieReseauInterdite(RuntimeError):
    """Un test a tenté de sortir. Le README promet que la suite n'en a pas besoin."""


def _est_local(adresse) -> bool:
    try:
        hote = adresse[0]
    except (TypeError, IndexError):
        return False
    return hote in {"127.0.0.1", "::1", "localhost", ""}


def _refuser(vrai):
    def _appel(self, adresse, *a, **kw):
        if not _est_local(adresse):
            raise SortieReseauInterdite(
                f"sortie réseau vers {adresse!r} — le README promet « no network required »")
        return vrai(self, adresse, *a, **kw)
    return _appel


_socket.socket.connect = _refuser(_CONNECT)
_socket.socket.connect_ex = _refuser(_CONNECT_EX)
