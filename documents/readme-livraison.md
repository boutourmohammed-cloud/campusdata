# Notice de remise — séances 1 et 2

**Projet :** CampusData, ingestion CSV de mesures de qualité de l'air.  
**Responsable :** Mohammed Boutour.  
**Dépôt :** [boutourmohammed-cloud/campusdata](https://github.com/boutourmohammed-cloud/campusdata).  
**Périmètre demandé :** séances 1 et 2 à partir du starter reçu.  
**Version documentaire :** 11 décembre 2026.

Le [README à la racine](../README.md) constitue le point d'entrée opérationnel : installation, lancement et vérifications. Cette notice oriente la lecture de la remise et précise la portée des preuves.

## Fichiers à examiner

| Attendu | Emplacement | Contenu |
|---|---|---|
| Conception S1 | [architecture.md](architecture.md) | Besoin, scénario, critères d'acceptation, vues de l'interface, données, contrat HTTP, diagrammes et décisions. |
| Réalisation S2 | `api/app/` | Modèles, API métier, CSV, transactions, worker et statistiques. |
| Interface S2 | `web/` | Gestion des jeux, dépôt et suivi, rapports, relance, filtres et indicateurs. |
| Tests métier | `api/tests/` | Contrôles API et worker avec PostgreSQL dédié et garde de sécurité avant collecte. |
| Reproductibilité | [README.md](../README.md), `scripts/`, `api/requirements-dev.lock` | Procédure depuis un nouveau terminal, dépendances et distinction entre base de travail et base de test. |
| Recette | [recette.md](recette.md), `documents/preuves-s2/` | Résultats Windows reçus et rapports de validation de la version révisée, avec leurs limites. |
| Explication et exploitation | [journal.md](journal.md), [runbook.md](runbook.md) | Décisions, incidents et diagnostics locaux. |
| Attribution | [SOURCES.md](SOURCES.md), notes `campusdata-s2-*-source.txt` | Origine du starter et des exemples, adaptations et assistance ChatGPT déclarée. |

## État de la livraison

Le backend reçu a été vérifié sur PostgreSQL isolé : **90 tests réussis**, aucun échec, erreur ou test ignoré ; Ruff réussit. Les preuves de doublon et de qualité produites sur Windows le 26 novembre sont conservées dans leur état d'origine. L'interface a également passé **17 cas navigateur** avec l'API, le worker et PostgreSQL réels ; les simulations de panne et d'horloge sont identifiées dans son rapport séparé. Ce parcours utilise un serveur statique de vérification, sans exécuter Nginx ni Windows.

La version révisée comprend une interface et des tests métier qui n'existaient pas dans l'archive reçue. Les procédures locales doivent être suivies pour contrôler cette version sur l'ordinateur de l'étudiant. La recette ne transforme pas les tests Linux en observations Windows.

La présence des modèles d'infrastructure des séances suivantes ne signifie pas que ces étapes ont été réalisées. Cette remise S1–S2 ne revendique ni publication d'images, ni déploiement Kubernetes/cloud, ni restauration de base, ni résultat de CI GitHub.

## Lecture rapide pour l'évaluation

1. Lire le besoin, le contrat et les décisions dans l'architecture.
2. Suivre le README pour lancer la base, initialiser les tables, démarrer l'API, le worker et l'interface.
3. Créer un jeu au nom unique, déposer le fichier de référence et vérifier 63 mesures.
4. Déposer le même fichier dans le même jeu et vérifier 63 doublons sans augmentation du total.
5. Consulter le fichier mixte et l'en-tête invalide dans un autre jeu.
6. Exécuter les tests sur la base dédiée puis comparer la sortie au rapport livré.

Ces étapes décrivent une vérification reproductible ; elles ne préjugent pas de la note attribuée.

## Accès au dépôt

Le dépôt a été créé **privé**. Après publication des fichiers, le professeur doit avoir accès au dépôt avec son compte GitHub, ou la visibilité doit être adaptée selon la consigne de remise. Une URL vers un dépôt privé ne donne pas d'accès à une personne non autorisée.

L'archive de livraison ne contient pas le `.env` de travail ni le dossier `.venv`. `.env.example` reste un modèle à valeurs fictives. Les résultats d'installation locale et les secrets restent sur le poste ; les fichiers source, tests, données fictives et preuves sans secrets constituent le contenu à versionner.
