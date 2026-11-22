# Périmètre du MVP

**Invariants :** un LLM ne crée pas seul une finding bloquante, ne déclare pas seul
une vulnérabilité corrigée, ne crée ni ne fusionne seul une Pull Request.

## Objectif
À partir d'un dépôt Python, détecter des vulnérabilités avec des outils déterministes,
proposer un correctif via un LLM, le valider en sandbox, puis ouvrir une draft PR.

## Inclus
Python, pytest, dépôt Git local ou cloné, Tree-Sitter Python, Semgrep, Bandit,
NetworkX, Docker, un seul fournisseur LLM, correctifs locaux à faible blast radius,
draft PR uniquement.

## Exclu
Autres langages, Kubernetes, interface graphique complexe, auto-merge,
ML sophistiqué, analyse Big-O présentée comme vérité, analyse inter-fichiers parfaite.

## MVP fini quand
1. Sur un dépôt de test contrôlé, le système produit une draft PR.
2. Le patch résout la finding ciblée (re-scan Semgrep/Bandit).
3. Aucune nouvelle finding critique ou élevée n'apparaît.
4. Les tests existants passent, aucun n'est supprimé.
5. Chaque décision de la Policy Gate est expliquée par des preuves.