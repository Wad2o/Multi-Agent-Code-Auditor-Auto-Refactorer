# ADR-002 : Périmètre du MVP

**Statut :** accepté

## Contexte
Le projet est ambitieux. Sans limite, il ne sera jamais fini.

## Décision
MVP limité à Python, pytest, un dépôt Git local ou cloné, un seul fournisseur LLM
et des draft Pull Requests uniquement. Voir docs/scope.md.

## Alternatives écartées
Multi-langages, auto-merge, Kubernetes : trop de surface avant d'avoir un pipeline
qui fonctionne de bout en bout.

## Conséquences
Les fonctionnalités exclues sont ajoutées seulement après la fin du MVP.