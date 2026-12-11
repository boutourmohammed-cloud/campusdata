# Notice de remise — séances 1 et 2

**Projet :** CampusData, ingestion CSV et flux Kafka de mesures de qualité de l'air.\
**Responsable :** Mohammed Boutour.\
**Dépôt :** [boutourmohammed-cloud/campusdata](https://github.com/boutourmohammed-cloud/campusdata).\
**Périmètre demandé :** séances 1 et 2 ; exigences US01–US11 et F01–F34 du support consulté le 11 décembre 2026.\
**Version documentaire :** 11 décembre 2026.

Le [README à la racine](../README.md) constitue le point d'entrée opérationnel : installation, lancement et vérifications. Cette notice oriente la lecture de la remise et précise la portée des preuves.

## Fichiers à examiner

| Attendu | Emplacement | Contenu |
|---|---|---|
| Conception S1 | [architecture.md](architecture.md), [maquettes-s1.md](maquettes-s1.md) | Besoin, onze US avec responsable et critères Étant donné/Quand/Alors, deux écrans et leurs états, modèle de données, contrats, diagrammes et quatre décisions. |
| Réalisation S2 | `api/app/` | Modèles, API métier, CSV, transactions, worker, statistiques, simulateur et consommateur Kafka. |
| Interface S2 | `web/` | Gestion des jeux, dépôt et suivi, rapports CSV et flux cumulatif, relance, filtres et indicateurs. |
| Tests métier | `api/tests/` | 126 contrôles API, worker et flux avec PostgreSQL dédié et garde de sécurité avant collecte. |
| Reproductibilité | [README.md](../README.md), `scripts/`, `api/requirements-dev.lock` | Procédure depuis un nouveau terminal, dépendances et distinction entre base de travail et base de test. |
| Recette | [recette.md](recette.md), `documents/preuves-s2/` | Résultats Windows reçus et rapports de validation de la version révisée, avec leurs limites. |
| Explication et exploitation | [journal.md](journal.md), [runbook.md](runbook.md) | Décisions, incidents et diagnostics locaux. |
| Attribution | [SOURCES.md](SOURCES.md), notes `campusdata-s2-*-source.txt` | Origine du starter et des exemples, adaptations et assistance ChatGPT déclarée. |

## État de la livraison

Le backend complété a été vérifié dans un environnement Python neuf, installé depuis les dépendances verrouillées avec vérification SHA-256 : **126 tests réussis**, aucun échec, erreur ou test ignoré ; Ruff réussit. Les preuves de doublon et de qualité produites sur Windows le 26 novembre sont conservées dans leur état d'origine. L'interface a également passé **17 cas navigateur** avec l'API, le worker et PostgreSQL réels ; les simulations de panne et d'horloge sont identifiées dans son rapport séparé. Ce parcours utilise un serveur statique de vérification, sans exécuter Nginx ni Windows.

La version révisée comprend une interface et des tests métier qui n'existaient pas dans l'archive reçue. Les procédures locales doivent être suivies pour contrôler cette version sur l'ordinateur de l'étudiant. La recette ne transforme pas les tests Linux en observations Windows.

Le [contrôle F34 avec Kafka réel](preuves-s2/validation-kafka.json) obtient **30 messages, 24 acceptées, 3 rejetées, 3 doublons**, puis vérifie l'affichage du rapport dans le navigateur. Une coupure réelle de PostgreSQL est suivie d'une reprise sans perte du message en attente. Un nouveau groupe relit les messages sans ajouter de mesure en double. Le broker Apache Kafka 4.1.0 est lancé nativement sous Linux ; cette preuve ne revendique pas un lancement Docker Desktop.

La présence des modèles d'infrastructure des séances suivantes ne signifie pas que ces étapes ont été réalisées. Cette remise S1–S2 ne revendique ni publication d'images, ni déploiement Kubernetes/cloud, ni restauration de base, ni résultat de CI GitHub.

## Lecture rapide pour l'évaluation

1. Lire le besoin, le contrat et les décisions dans l'architecture.
2. Suivre le README pour lancer la base et Kafka, initialiser les tables, démarrer l'API, le worker et l'interface.
3. Créer un jeu au nom unique, déposer le fichier de référence et vérifier 63 mesures.
4. Déposer le même fichier dans le même jeu et vérifier 63 doublons sans augmentation du total.
5. Consulter le fichier mixte et l'en-tête invalide dans un autre jeu.
6. Suivre la démonstration Kafka sur un topic, un groupe et un jeu neufs : 30 messages, 24 acceptées, 3 rejetées, 3 doublons ; consulter le rapport dans l'interface.
7. Exécuter les tests sur la base dédiée puis comparer la sortie au rapport livré.

Ces étapes décrivent une vérification reproductible ; elles ne préjugent pas de la note attribuée. La reprise sur le poste Windows et la démonstration par un autre étudiant ne sont pas attestées par les tests Linux. L'étudiant doit pouvoir expliquer le parcours et les quatre décisions avant l'oral.

## Accès au dépôt

Le dépôt a été créé **privé**, puis rendu **public** à la demande de l'étudiant. Le professeur peut consulter les fichiers avec le lien indiqué ci-dessus, sans invitation.

L'archive de livraison ne contient pas le `.env` de travail ni le dossier `.venv`. `.env.example` reste un modèle à valeurs fictives. Les résultats d'installation locale et les secrets restent sur le poste ; les fichiers source, tests, données fictives et preuves sans secrets constituent le contenu à versionner.
