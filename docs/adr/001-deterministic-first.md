# ADR-001 : Architecture Deterministic-First

**Statut :** accepté

## Contexte
Les LLM peuvent halluciner : ils ne peuvent pas être source de vérité pour la sécurité.

## Décision
Les outils déterministes (Tree-Sitter, Semgrep, Bandit) établissent les faits.
Le LLM propose des analyses et des patchs. La sandbox exécute. La Policy Gate décide.
Un LLM ne peut jamais : créer seul une finding bloquante, déclarer seul une
vulnérabilité corrigée, modifier les règles de sécurité, supprimer des tests,
ni créer ou fusionner seul une Pull Request.

## Alternatives écartées
Laisser un agent LLM décider de bout en bout : plus simple, mais non vérifiable.

## Conséquences
Plus de code à écrire, mais chaque décision est explicable par des preuves.