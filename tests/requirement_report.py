"""
requirement_report.py : plugin pytest qui produit le rapport de validation.

Activé par :  python -m pytest --rapport

Il produit deux fichiers :
  - docs/traceability.md : la matrice de traçabilité exigence <-> tests <-> résultat.
    Elle ne contient ni date ni durée : elle change seulement si un résultat change.
    Elle est versionnée avec Git.
  - reports/rapport_exigences.html : le rapport de test détaillé, avec la date,
    l'environnement, la durée et le message d'erreur de chaque test.
    Il est régénéré à chaque fois et n'est pas versionné (reports/ est dans .gitignore).

Comment ça marche : pytest appelle des « hooks » (crochets) à chaque étape
de son travail. Ce plugin en utilise quatre :
  1. pytest_collection_finish : la liste des tests est connue -> on note l'exigence de chacun ;
  2. pytest_runtest_logreport : un test vient de s'exécuter -> on note son résultat ;
  3. pytest_sessionfinish : tout est fini -> on écrit les deux fichiers ;
  4. pytest_terminal_summary : on affiche le bilan dans le terminal.
"""

import datetime
import html
import platform
import re
from pathlib import Path

import can
import pytest

from requirements_catalog import REQUIREMENTS

VALIDATED, FAILED, NOT_COVERED, NOT_RUN = "VALIDÉE", "ÉCHEC", "NON COUVERTE", "NON EXÉCUTÉE"
ICONS = {VALIDATED: "✅", FAILED: "❌", NOT_COVERED: "⚠️", NOT_RUN: "⏸️"}
ANSI_COLORS = re.compile(r"\x1b\[[0-9;]*m")   # codes couleur du terminal, ex. \x1b[33m


class RequirementReport:

    def __init__(self, root: Path):
        self.root = Path(root)
        self.tests: dict[str, dict] = {}   # nodeid -> informations sur le test
        self.started = datetime.datetime.now()

    # ------------------------------------------------------------------
    # 1. Collecte : quels tests vérifient quelles exigences ?
    # ------------------------------------------------------------------

    def pytest_collection_finish(self, session):
        for item in session.items:
            reqs = [mark.args[0] for mark in item.iter_markers("requirement")]
            if reqs:
                self.tests[item.nodeid] = {
                    "name": item.name,                     # ex. test_req01_…[50]
                    "function": item.originalname,         # ex. test_req01_…
                    "doc": (item.function.__doc__ or "").strip(),
                    "reqs": reqs,
                    "outcome": "non exécuté",
                    "duration": 0.0,
                    "message": "",
                }

    # ------------------------------------------------------------------
    # 2. Exécution : le résultat de chaque test
    # ------------------------------------------------------------------

    def pytest_runtest_logreport(self, report):
        test = self.tests.get(report.nodeid)
        if test is None:
            return                     # test sans exigence (test unitaire) : ignoré ici
        test["duration"] += report.duration
        if report.failed:
            test["outcome"] = "échoué"
            crash = getattr(report.longrepr, "reprcrash", None)
            message = crash.message if crash else str(report.longrepr)
            test["message"] = ANSI_COLORS.sub("", message)   # retire les codes couleur du terminal
        elif report.skipped:
            test["outcome"] = "ignoré"
        elif report.when == "call" and test["outcome"] == "non exécuté":
            test["outcome"] = "réussi"

    # ------------------------------------------------------------------
    # 3. Verdict de chaque exigence
    # ------------------------------------------------------------------

    def requirement_rows(self):
        """Pour chaque exigence : ses tests et son verdict."""
        rows = []
        for req_id, (text, criterion) in REQUIREMENTS.items():
            tests = [t for t in self.tests.values() if req_id in t["reqs"]]
            outcomes = {t["outcome"] for t in tests}
            if not tests:
                verdict = NOT_COVERED
            elif "échoué" in outcomes:
                verdict = FAILED
            elif outcomes == {"réussi"}:
                verdict = VALIDATED
            else:
                verdict = NOT_RUN
            rows.append({"id": req_id, "text": text, "criterion": criterion,
                         "tests": tests, "verdict": verdict})
        return rows

    @staticmethod
    def group_by_function(tests):
        """Regroupe les variantes d'un test paramétré : test_req01_…  3/3."""
        groups: dict[str, list] = {}
        for t in tests:
            groups.setdefault(t["function"], []).append(t)
        return [(name, sum(t["outcome"] == "réussi" for t in group), len(group))
                for name, group in groups.items()]

    # ------------------------------------------------------------------
    # 4. Écriture des fichiers et bilan
    # ------------------------------------------------------------------

    def pytest_sessionfinish(self, session):
        rows = self.requirement_rows()
        self.write_traceability(rows, self.root / "docs" / "traceability.md")
        self.write_html(rows, self.root / "reports" / "rapport_exigences.html")

    def pytest_terminal_summary(self, terminalreporter):
        rows = self.requirement_rows()
        tr = terminalreporter
        tr.write_sep("=", "Validation du cahier des charges")
        for row in rows:
            groups = self.group_by_function(row["tests"])
            passed = sum(p for _, p, _ in groups)
            total = sum(n for _, _, n in groups)
            tr.write_line(f"{row['id']}  {row['verdict']:<13} {passed}/{total} tests   {row['text']}")
        validated = sum(r["verdict"] == VALIDATED for r in rows)
        tr.write_line(f"\nBilan : {validated}/{len(rows)} exigences validées")
        tr.write_line("Matrice  : docs/traceability.md")
        tr.write_line("Rapport  : reports/rapport_exigences.html")

    def summary(self, rows):
        validated = sum(r["verdict"] == VALIDATED for r in rows)
        outcomes = [t["outcome"] for t in self.tests.values()]
        return (validated, len(rows), len(outcomes),
                outcomes.count("réussi"), outcomes.count("échoué"))

    def write_traceability(self, rows, path: Path):
        validated, n_req, n_tests, passed, failed = self.summary(rows)
        lines = [
            "# Matrice de traçabilité",
            "",
            "> Générée automatiquement par `python -m pytest --rapport`. Ne pas modifier à la main.",
            "> Chaque exigence du cahier des charges est reliée aux tests qui la vérifient, et à leur résultat.",
            "",
            f"**Bilan : {validated}/{n_req} exigences validées** · "
            f"{n_tests} tests de validation : {passed} réussis, {failed} en échec.",
            "",
            "| Exigence | Description | Critère de validation | Tests (`tests/test_requirements.py`) | Résultat |",
            "|---|---|---|---|---|",
        ]
        for row in rows:
            groups = self.group_by_function(row["tests"])
            tests = "<br>".join(f"`{name}` ({p}/{n})" for name, p, n in groups) or "aucun"
            lines.append(f"| {row['id']} | {row['text']} | {row['criterion']} | {tests} "
                         f"| {ICONS[row['verdict']]} {row['verdict']} |")
        lines += ["", "Niveau de test : **SIL** (Software-in-the-Loop), ECU simulé sur bus CAN virtuel.", ""]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines), encoding="utf-8")

    def html_requirement_row(self, row) -> str:
        e = html.escape
        groups = self.group_by_function(row["tests"])
        tests = "<br>".join(f"<code>{e(name)}</code> {p}/{n}" for name, p, n in groups) or "aucun"
        css = "ok" if row["verdict"] == VALIDATED else "ko"
        return (f"<tr><td class='id'>{row['id']}</td>"
                f"<td>{e(row['text'])}<div class='crit'>{e(row['criterion'])}</div></td>"
                f"<td>{tests}</td><td><span class='v {css}'>{row['verdict']}</span></td></tr>")

    @staticmethod
    def html_test_row(test) -> str:
        e = html.escape
        error = f"<pre>{e(test['message'])}</pre>" if test["message"] else ""
        css = "ok" if test["outcome"] == "réussi" else "ko"
        return (f"<tr><td><code>{e(test['name'])}</code><div class='crit'>{e(test['doc'])}</div>{error}</td>"
                f"<td>{', '.join(test['reqs'])}</td><td>{test['duration'] * 1000:.0f} ms</td>"
                f"<td><span class='v {css}'>{test['outcome']}</span></td></tr>")

    def write_html(self, rows, path: Path):
        e = html.escape
        validated, n_req, n_tests, passed, failed = self.summary(rows)
        ok = validated == n_req
        req_rows = "".join(self.html_requirement_row(r) for r in rows)
        test_rows = "".join(self.html_test_row(t) for t in self.tests.values())
        page = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Rapport de validation — Diagnostic CAN</title>
<style>
 body {{ font-family: Calibri, Segoe UI, sans-serif; color: #222; margin: 32px auto; max-width: 1000px; padding: 0 16px; }}
 h1 {{ color: #1F3A5F; margin-bottom: 4px; }} h2 {{ color: #1F3A5F; margin-top: 32px; }}
 .sub {{ color: #1B7F86; font-style: italic; }}
 .banner {{ padding: 14px 18px; border-radius: 6px; font-size: 1.15em; font-weight: bold; margin: 20px 0;
           background: {'#E6F4EA' if ok else '#FDECEA'}; color: {'#1E6B34' if ok else '#A12622'}; }}
 table {{ border-collapse: collapse; width: 100%; font-size: .93em; }}
 th {{ background: #1F3A5F; color: white; text-align: left; padding: 6px 8px; }}
 td {{ border-bottom: 1px solid #C5D1DE; padding: 6px 8px; vertical-align: top; }}
 tr:nth-child(even) td {{ background: #F4F7FA; }}
 .id {{ font-weight: bold; white-space: nowrap; }} .crit {{ color: #666; font-size: .9em; margin-top: 2px; }}
 .v {{ padding: 2px 8px; border-radius: 10px; font-weight: bold; font-size: .85em; white-space: nowrap; }}
 .ok {{ background: #E6F4EA; color: #1E6B34; }} .ko {{ background: #FDECEA; color: #A12622; }}
 pre {{ background: #FDECEA; padding: 6px; white-space: pre-wrap; margin: 4px 0 0; }}
 .env td {{ border: none; padding: 2px 12px 2px 0; background: none !important; }}
</style></head><body>
<h1>Rapport de validation</h1>
<div class="sub">Simulateur de diagnostic OBD-II sur bus CAN — niveau SIL (ECU simulé, bus CAN virtuel)</div>
<div class="banner">{validated}/{n_req} exigences validées · {n_tests} tests : {passed} réussis, {failed} en échec</div>
<table class="env">
 <tr><td>Date</td><td>{self.started:%d/%m/%Y %H:%M:%S}</td></tr>
 <tr><td>Environnement</td><td>Python {platform.python_version()} · python-can {can.__version__} · pytest {pytest.__version__} · {e(platform.platform())}</td></tr>
 <tr><td>Commande</td><td><code>python -m pytest --rapport</code></td></tr>
</table>
<h2>Matrice de traçabilité</h2>
<table><tr><th>Exigence</th><th>Description et critère</th><th>Tests</th><th>Résultat</th></tr>{req_rows}</table>
<h2>Détail des tests de validation</h2>
<table><tr><th>Test</th><th>Exigence</th><th>Durée</th><th>Résultat</th></tr>{test_rows}</table>
</body></html>
"""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page, encoding="utf-8")
