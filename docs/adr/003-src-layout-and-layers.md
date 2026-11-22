# ADR-003 : Layout src/ et dépendances entre couches

**Statut :** accepté

## Contexte
Avec un layout plat, les tests peuvent importer le code du dossier courant au lieu
du code installé et passer à tort.

## Décision
Le package vit dans src/code_auditor. Règle de dépendance : core n'importe jamais
analyzers, agents ni sandbox. errors/ n'importe aucune autre couche.
get_version est définie dans __init__.py, qui doit rester léger.

## Alternatives écartées
Layout plat : plus court, mais moins fiable pour les tests.

## Conséquences
La Policy Gate (dans core) est testable sans LLM ni Docker.
Risque : __init__.py s'exécute à chaque import, on n'y met rien d'autre.