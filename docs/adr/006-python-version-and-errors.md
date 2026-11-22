# ADR-006 : Version de Python et gestion d'erreur de get_version

**Statut :** accepté, vérification de compatibilité en attente

## Contexte
tomllib (stdlib) exige Python 3.11 ou plus.

## Décision
requires-python >= 3.11. À CONFIRMER : compatibilité avec Semgrep, tree-sitter,
langgraph et pydantic (page PyPI, "Requires: Python"), date de vérification : ____.
get_version laisse remonter importlib.metadata.PackageNotFoundError.

## Alternatives écartées
Traduire l'exception en erreur du projet : plus de code pour un gain nul à ce stade.
À reconsidérer si l'API devient publique et stable.

## Conséquences
Développement sous 3.12 alors que 3.11 est annoncé : à tester plus tard en CI.