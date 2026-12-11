# ADR-005 : Invocation des outils externes

**Statut :** accepté
**Vérifié le :** 2026-12-10 (Bandit 1.9.4 dans le venv)

## Contexte
Semgrep et Bandit sont des outils à exécuter, pas des bibliothèques à importer.
Leurs dépendances peuvent entrer en conflit avec celles du projet.

## Décision
Appel en sous-processus, jamais avec shell=True, avec un timeout, en capturant
stdout et stderr. Ils ne sont pas dans les dépendances d'exécution du paquet.

## Alternatives écartées
Les importer comme bibliothèques : conflits de versions et API instable.

## Conséquences
Il faut distinguer finding, erreur d'outil et JSON invalide dans les wrappers.

Pour ce jalon, le sous-processus hérite de l'environnement du processus parent.
Le jalon sandbox devra limiter les variables transmises aux outils externes.
