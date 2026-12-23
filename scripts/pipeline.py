import shutil
import tempfile
from pathlib import Path

from code_auditor.agents.fixer import FixerError, propose_fix
from code_auditor.agents.llm import OllamaClient
from code_auditor.analyzers.bandit.normalize import normalize_bandit_report
from code_auditor.analyzers.bandit.runner import run_bandit
from code_auditor.analyzers.treesitter.symbols import extract_symbols
from code_auditor.core.comparison import compare_finding_sets
from code_auditor.core.grouping import attach_symbols
from code_auditor.core.patching import apply_patch
from code_auditor.core.verifier import is_fix_acceptable

root = Path("demo")
findings = normalize_bandit_report(run_bandit(root, 60), root)

# Les fonctions des fichiers où Bandit a trouvé quelque chose
symbols = []
for file in {f.location.file for f in findings}:
    text = (root / file).read_text(encoding="utf-8-sig")
    symbols += extract_symbols(text.encode("utf-8"), file)

attached = attach_symbols(findings, symbols)


def try_fix(finding, symbol, message):
    """Un essai, toujours depuis le code original. Renvoie (accepté, retour)."""
    file = finding.location.file
    source = (root / file).read_text(encoding="utf-8-sig")
    try:
        proposal = propose_fix(finding.rule_id, message, symbol, source, OllamaClient())
    except FixerError as error:
        return False, str(error)

    with tempfile.TemporaryDirectory() as temp:
        copy = Path(temp) / "demo"
        shutil.copytree(root, copy)
        patched = apply_patch(source, symbol, proposal.new_code, proposal.imports)
        (copy / file).write_text(patched, encoding="utf-8")
        after = normalize_bandit_report(run_bandit(copy, 60), copy)

    accepted = is_fix_acceptable(finding, attached, after)
    new = compare_finding_sets(attached, after).new
    feedback = " ".join(f"{f.rule_id}: {f.message}" for f in new) or "The finding is still there."
    return accepted, feedback


for finding in attached:
    if finding.symbol_id is None:
        continue
    symbol = next(e for e in symbols if e.symbol_id == finding.symbol_id)
    message = finding.message
    previous = None
    for attempt in range(1, 4):
        accepted, feedback = try_fix(finding, symbol, message)
        if accepted:
            break
        if previous == feedback:
            break
        else:
            previous = feedback
        print("    essai", attempt, "rejeté :", feedback)
        message = f"{finding.message} Previous attempt was rejected: {feedback}"

    print(finding.rule_id, "->", symbol.name, "accepté" if accepted else "à relire")
