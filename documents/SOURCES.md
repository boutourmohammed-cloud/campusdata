# Sources et contributions

## Support pédagogique

Le projet part du starter CampusData du cours AIVANCITY. Le starter reçu contient les fichiers de configuration Python, Docker, Nginx et Kubernetes, les fichiers CSV fictifs et des trames documentaires. Ces éléments ne sont pas présentés comme une création indépendante de l'étudiant.

- [Support du projet](https://mtbinds.github.io/AIVANCITY-PROJECT/)
- [Starter pédagogique](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/kit/campusdata-starter.zip)
- [Séance 1 — Conception](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/01-conception/)
- [Séance 2 — Développement et tests](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/02-developpement/)
- [Contrat de conception détaillée](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/conception/conception-detaillee/)
- [Recette et barème](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/evaluation/recette-et-bareme/)

Les notes d'installation des modules API et worker indiquent un instantané consulté le **26 novembre 2026**. La version de projet reçue ne comprenait pas le flux Kafka. La remise a été complétée le **11 décembre 2026** à partir des exigences S1–S2 consultées ce jour : US01–US11, quatre décisions de conception et contrôles F01–F34, dont Kafka. Cette différence entre les fichiers reçus et le support ne permet pas de dater une modification du cours. Les modèles d'infrastructure conservés concernent des étapes ultérieures ; leur présence ne revendique aucune réalisation de ces étapes.

## Ce qui a été complété ou adapté

| Ensemble | Origine et travail livré |
|---|---|
| `api/app/database.py`, `models.py`, `init_db.py` | Modèle et initialisation réalisés à partir du contrat pédagogique ; séparation DB et API. Attribution initiale : `CampusData_S2_Tables_source.txt` à la racine. |
| `api/app/main.py`, `schemas.py`, `routes.py`, `services.py` | Exemples du cours, fonctions métier complétées et ajustements du contrat. Détails : [source API](campusdata-s2-api-source.txt). |
| `api/app/ingestion.py`, `worker.py` | Exemples du cours, validation des lignes, insertion par lots et traitement de cas de suppression concurrente. Détails : [source worker](campusdata-s2-worker-source.txt). |
| `api/app/stream.py` | Adaptation du consommateur fourni à la tâche 5b de la séance 2 : `parse_message` complété avec le contrôle partagé des lignes, transactions et verrous conservés ; arrêt propre et validation de la reprise ajoutés. |
| `api/app/simulator.py` | Générateur déterministe repris du starter officiel consulté le 11 décembre ; mêmes messages, clés de salles, anomalies et doublons. Contrôle des arguments, arrêt propre et confirmation de livraison ajoutés. |
| `web/index.html`, `app.js`, `styles.css` | Interface du parcours CSV complétée lors de la revue du 11 décembre 2026 à partir du contrat et des routes réelles ; rapport Kafka cumulatif identifié séparément dans l'affichage. |
| `api/tests/` | Tests métier intégrés pour vérifier les comportements dans une base PostgreSQL dédiée, en complément des tests de santé du starter. |
| `compose.dev.yaml`, dépendances et `scripts/` | Service `apache/kafka:4.1.0` et client `confluent-kafka==2.16.1` alignés sur le kit actuel ; lanceur et procédures PowerShell adaptés. Les versions existantes des autres paquets sont conservées ; les verrous SHA-256 incluent les dépendances conditionnelles Windows. |
| `documents/` | Consignes remplacées par une architecture, des maquettes annotées, un journal, une recette et un runbook. Les maquettes sont formalisées après implémentation ; elles ne sont pas présentées comme des croquis datés antérieurement. Les deux preuves JSON Windows de novembre sont conservées ; les fichiers originaux de la validation Windows des 12 et 14 décembre ont été ajoutés ensuite. |

Ces travaux ont bénéficié d'une assistance **ChatGPT** pour l'explication, le code, la préparation des tests et la rédaction. La validation automatique et les observations locales sont distinguées dans [la recette](recette.md). Le responsable de la remise doit pouvoir expliquer les choix et les limites ; l'assistance ne remplace pas cette compréhension.

## Provenance des résultats

- Les JSON `duplicate-…` et `qualite-…` ont été produits par les commandes exécutées sur le poste Windows de Mohammed le 26 novembre 2026 et reçus avec son archive.
- Les sorties de terminal communiquées attestent également la création des tables et le premier traitement des 63 mesures, mais l'archive ne contient pas de fichier autonome pour chacune de ces sorties.
- Les rapports ajoutés pendant la revue du 11 décembre décrivent leur environnement et les contrôles réellement exécutés. Ils ne constituent pas une preuve de déploiement sur le poste Windows, dans Docker, dans Kubernetes ou dans le cloud.
- La validation Kafka du 11 décembre utilise la distribution officielle [Apache Kafka 4.1.0](https://archive.apache.org/dist/kafka/4.1.0/) téléchargée avec vérification SHA-512, un broker natif isolé, Java 21 et PostgreSQL 17.12. Le rapport distingue le scénario de 30 messages, l'interruption réelle de PostgreSQL, la reprise et la relecture. Ce lancement natif n'est pas présenté comme un lancement de l'image Docker.
- Le [journal des tests Windows du 12 décembre](preuves-s2/tests-windows-20261212-195147.txt) a été produit sur le poste de Mohammed : Ruff réussi, 126 tests réussis, un avertissement, en 27,98 secondes. Son encodage UTF-16 d'origine est conservé.
- La [capture CSV Windows du 12 décembre](preuves-s2/csv-interface-windows-20261212.png) a été fournie par Mohammed. Elle montre les résultats de deux dépôts : 63 acceptées, puis 63 doublons et aucune nouvelle ligne acceptée. Son contenu n'a pas été retouché ; seul son nom de fichier a été clarifié.
- Le [rapport Kafka Windows du 14 décembre](preuves-s2/kafka-windows-20261214-141409.json) a été produit par les lectures API et le diagnostic exécutés sur le poste de Mohammed après la démonstration avec Kafka dans Docker Desktop. Il contient 30 messages lus, 24 acceptés, 3 rejetés et 3 doublons, 24 mesures en base, six réponses HTTP 200 et un broker accessible. Son encodage et le texte reçus sont conservés sans correction, y compris l'anomalie d'accent du champ descriptif.
- La [synthèse Windows du 14 décembre](preuves-s2/validation-windows-20261214.md) rapproche ces sources sans inventer une nouvelle exécution. Le [manifeste SHA-256](preuves-s2/windows-sources-20261214.sha256) documente leur intégrité. La disponibilité ultérieure au timeout Kafka ne suffit pas à prouver la reprise du consommateur ; les essais avancés de panne/relecture restent ceux de Linux.
- Les exemples HTTP de l'architecture sont des illustrations du contrat, explicitement séparées des preuves.

Le dépôt de l'étudiant ne déclare pas de nouvelle licence sur les sources du cours. Les mentions d'origine sont conservées ; les conditions du support pédagogique continuent de s'appliquer.
