# ADR-004 : Outils de qualité

**Statut :** accepté

## Contexte
La qualité doit être vérifiée mécaniquement dès le premier jour.

## Décision
ruff (lint et format), mypy en mode strict, pytest avec pytest-cov.
Familles ruff : E, W, F, I, B, C4, UP.

## Alternatives écartées
flake8 + black + isort : trois outils au lieu d'un.

## Conséquences
Une vérification complète tient en trois commandes : ruff, mypy, pytest.