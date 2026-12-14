# Notice de remise — séances 1 et 2

**Projet :** CampusData, ingestion CSV et flux Kafka de mesures de qualité de l'air.\
**Responsable :** Mohammed Boutour.\
**Dépôt :** [boutourmohammed-cloud/campusdata](https://github.com/boutourmohammed-cloud/campusdata).\
**Périmètre demandé :** séances 1 et 2 ; exigences US01–US11 et F01–F34 du support consulté le 11 décembre 2026.\
**Version documentaire :** 14 décembre 2026.

Le [README à la racine](../README.md) constitue le point d'entrée opérationnel : installation, lancement et vérifications. Cette notice oriente la lecture de la remise et précise la portée des preuves.

## Fichiers à examiner

| Attendu | Emplacement | Contenu |
|---|---|---|
| Conception S1 | [architecture.md](architecture.md), [maquettes-s1.md](maquettes-s1.md) | Besoin, onze US avec responsable et critères Étant donné/Quand/Alors, deux écrans et leurs états, modèle de données, contrats, diagrammes et quatre décisions. |
| Réalisation S2 | `api/app/` | Modèles, API métier, CSV, transactions, worker, statistiques, simulateur et consommateur Kafka. |
| Interface S2 | `web/` | Gestion des jeux, dépôt et suivi, rapports CSV et flux cumulatif, relance, filtres et indicateurs. |
| Tests métier | `api/tests/` | 126 contrôles API, worker et flux avec PostgreSQL dédié et garde de sécurité avant collecte. |
| Reproductibilité | [README.md](../README.md), `scripts/`, `api/requirements-dev.lock` | Procédure depuis un nouveau terminal, dépendances et distinction entre base de travail et base de test. |
| Recette | [recette.md](recette.md), [bilan Windows](preuves-s2/validation-windows-20261214.md), [preuves](preuves-s2/) | Résultats Windows des 26 novembre, 12 et 14 décembre, puis vérifications Linux identifiées séparément. |
| Explication et exploitation | [journal.md](journal.md), [runbook.md](runbook.md) | Décisions, incidents et diagnostics locaux. |
| Attribution | [SOURCES.md](SOURCES.md), notes `campusdata-s2-*-source.txt` | Origine du starter et des exemples, adaptations et assistance ChatGPT déclarée. |

## État de la livraison

### Validation de la version révisée sur Windows

Le parcours local a été exécuté sur le poste de Mohammed les **12 et 14 décembre 2026**, avec les services de développement fournis par Docker Desktop et les processus Python sur Windows. Le [journal de tests original du 12 décembre](preuves-s2/tests-windows-20261212-195147.txt) indique **126 tests réussis, 1 avertissement, en 27,98 s**, dans la base dédiée `campus_test` ; Ruff réussit également. L’avertissement concerne la dépréciation du client de test Starlette/httpx.

Le parcours CSV de l’interface a été observé le 12 décembre : un premier dépôt accepte **63 lignes** ; le second compte **63 doublons, 0 acceptée et 0 rejetée**. Les deux rapports Windows de qualité et de statistiques du 26 novembre restent conservés dans leur état d’origine.

La [preuve Kafka Windows du 14 décembre](preuves-s2/kafka-windows-20261214-141409.json) établit **30 messages lus, 24 acceptées, 3 rejetées, 3 doublons**, avec **24 mesures enregistrées et 8 par salle**. À **14:14:09 +01:00**, le contrôle de disponibilité retourne six réponses HTTP 200 sur les ports 8000 et 8080, un broker Kafka accessible et un code de sortie 0. Le broker Apache Kafka 4.1.0 a été lancé dans Docker Desktop. Le [bilan Windows](preuves-s2/validation-windows-20261214.md) rassemble la provenance et les limites de ces observations.

### Vérifications complémentaires sous Linux

La revue du 11 décembre a installé les dépendances verrouillées dans un environnement Python neuf avec vérification SHA-256, puis obtenu **126 tests réussis** et un contrôle Ruff réussi. L’interface y a passé **17 cas navigateur** avec l’API, le worker et PostgreSQL réels. Son [rapport séparé](preuves-s2/validation-interface.json) précise les simulations de panne et d’horloge, ainsi que l’emploi d’un serveur statique de vérification.

Le [contrôle F34 avec Kafka réel sous Linux](preuves-s2/validation-kafka.json) obtient **30/24/3/3**, vérifie l’affichage du rapport dans le navigateur, provoque une coupure de PostgreSQL puis une reprise du message en attente, et relit les messages depuis un nouveau groupe sans mesure supplémentaire. Ces essais de reprise, la capture du rapport Kafka et les contrôles navigateur bureau/mobile appartiennent à cette revue Linux ; ils ne sont pas attribués à la nouvelle recette Windows.

### Périmètre de la remise

Le contrôle Windows de disponibilité établit l’accès aux services à son horodatage. Il ne reconstitue pas le résultat exact de la requête interrompue en novembre, ni ne démontre à lui seul la reprise automatique d’un groupe Kafka après un avertissement de session.

La présence des modèles d’infrastructure des séances suivantes ne signifie pas que ces étapes ont été réalisées. La **conteneurisation complète de l’application reste prévue pour la séance suivante**. Cette remise S1–S2 ne revendique ni publication d’images, ni déploiement Kubernetes/cloud, ni restauration de base, ni résultat de CI GitHub.

## Lecture rapide pour l’évaluation

1. Lire le besoin, le contrat et les décisions dans l’architecture.
2. Suivre le README pour lancer la base et Kafka, initialiser les tables, démarrer l’API, le worker et l’interface.
3. Créer un jeu au nom unique, déposer le fichier de référence et vérifier 63 mesures.
4. Déposer le même fichier dans le même jeu et vérifier 63 doublons sans augmentation du total.
5. Consulter le fichier mixte et l’en-tête invalide dans un autre jeu.
6. Suivre la démonstration Kafka sur un topic, un groupe et un jeu neufs : 30 messages, 24 acceptées, 3 rejetées, 3 doublons ; consulter le rapport dans l’interface.
7. Exécuter les tests sur la base dédiée puis comparer la sortie aux preuves Windows et Linux livrées.

Ces étapes décrivent une vérification reproductible ; elles ne préjugent pas de la note attribuée. Les preuves Windows proviennent des exécutions communiquées par Mohammed. Une démonstration réalisée par un autre étudiant ou une revue humaine de binôme n’est pas attestée. L’étudiant doit pouvoir expliquer le parcours et les quatre décisions avant l’oral.

## Accès au dépôt

Le dépôt a été créé **privé**, puis rendu **public** à la demande de l’étudiant. Le professeur peut consulter les fichiers avec le lien indiqué ci-dessus, sans invitation.

Le `.env` de travail et le dossier `.venv` restent sur le poste. `.env.example` est un modèle à valeurs fictives. Les fichiers source, tests, données fictives, documents et preuves de validation sans secrets constituent le contenu à versionner.
