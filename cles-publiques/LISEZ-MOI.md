# Clés publiques de signature

Ce dossier contient les clés publiques qui vérifient la signature des versions publiées. Une version est authentique si sa signature correspond à l'une de ces clés.

Chaque Mac qui signe des versions a sa propre clé. Pour produire la clé publique d'un Mac, lancer dans le dossier du projet :

```
swift outils/signer.swift cle-publique > cles-publiques/NOM-DU-MAC.pem
```
