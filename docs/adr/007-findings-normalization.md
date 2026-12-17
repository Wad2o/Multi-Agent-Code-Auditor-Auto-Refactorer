# ADR-007 : Normalisation des findings

**Statut :** accepté

## Décisions
- Colonnes 1-indexées dans le modèle. Bandit (0-indexé) est converti dans le normaliseur.
- Chemins : résolus puis `relative_to(root)` en `as_posix()`. Bandit peut renvoyer un
  chemin relatif au dossier courant ou absolu : les deux sont acceptés.
- Fin de position : ligne de fin = max de `line_range`. Colonne de fin = `end_col_offset + 1`,
  ou la colonne de début si absente ou si la fin précède le début sur la même ligne.
- Fingerprint = SHA-256 de (outil, règle, fichier, ligne fautive normalisée). Sans numéro de
  ligne ni lignes de contexte : un code déplacé ou un voisin modifié ne change pas l'identité.
- Doublons : positions identiques appariées d'abord (unchanged), puis le reste dans l'ordre
  (moved), le surplus devient new ou resolved.

## Conséquence
Deux findings identiques dans un même fichier partagent un fingerprint ; la comparaison gère
ce cas par appariement un à un.
