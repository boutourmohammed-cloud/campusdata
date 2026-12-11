# Sources et contributions

## Support pédagogique

Le projet part du starter CampusData du cours AIVANCITY. Le starter reçu contient les fichiers de configuration Python, Docker, Nginx et Kubernetes, les fichiers CSV fictifs et des trames documentaires. Ces éléments ne sont pas présentés comme une création indépendante de l'étudiant.

- [Support du projet](https://mtbinds.github.io/AIVANCITY-PROJECT/)
- [Starter pédagogique](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/kit/campusdata-starter.zip)
- [Séance 2 — Développement et tests](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/02-developpement/)
- [Contrat de conception détaillée](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/conception/conception-detaillee/)
- [Recette et barème](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/evaluation/recette-et-bareme/)

Les notes d'installation des modules API et worker indiquent un instantané consulté le **26 novembre 2026**. Le support en ligne peut évoluer ; il comporte notamment une extension Kafka absente du starter utilisé dans cette remise. La demande de remise porte sur les **séances 1 et 2**, avec le parcours CSV de ce projet. Les modèles d'infrastructure conservés concernent des étapes ultérieures ; leur présence ne revendique aucune réalisation de ces étapes.

## Ce qui a été complété ou adapté

| Ensemble | Origine et travail livré |
|---|---|
| `api/app/database.py`, `models.py`, `init_db.py` | Modèle et initialisation réalisés à partir du contrat pédagogique ; séparation DB et API. Attribution initiale : `CampusData_S2_Tables_source.txt` à la racine. |
| `api/app/main.py`, `schemas.py`, `routes.py`, `services.py` | Exemples du cours, fonctions métier complétées et ajustements du contrat. Détails : [source API](campusdata-s2-api-source.txt). |
| `api/app/ingestion.py`, `worker.py` | Exemples du cours, validation des lignes, insertion par lots et traitement de cas de suppression concurrente. Détails : [source worker](campusdata-s2-worker-source.txt). |
| `web/index.html`, `app.js`, `styles.css` | Interface du parcours CSV complétée lors de la revue du 11 décembre 2026 à partir du contrat et des routes réelles. |
| `api/tests/` | Tests métier intégrés pour vérifier les comportements dans une base PostgreSQL dédiée, en complément des tests de santé du starter. |
| `scripts/` et README | Procédures de prise en main et de vérification préparées pour le projet Windows reçu. |
| `documents/` | Consignes remplacées par une architecture, un journal, une recette et un runbook fondés sur les éléments observables. Les deux preuves JSON Windows originales sont conservées. |

Ces travaux ont bénéficié d'une assistance **ChatGPT** pour l'explication, le code, la préparation des tests et la rédaction. La validation automatique et les observations locales sont distinguées dans [la recette](recette.md). Le responsable de la remise doit pouvoir expliquer les choix et les limites ; l'assistance ne remplace pas cette compréhension.

## Provenance des résultats

- Les JSON `duplicate-…` et `qualite-…` ont été produits par les commandes exécutées sur le poste Windows de Mohammed le 26 novembre 2026 et reçus avec son archive.
- Les sorties de terminal communiquées attestent également la création des tables et le premier traitement des 63 mesures, mais l'archive ne contient pas de fichier autonome pour chacune de ces sorties.
- Les rapports ajoutés pendant la revue du 11 décembre décrivent leur environnement et les contrôles réellement exécutés. Ils ne constituent pas une preuve de déploiement sur le poste Windows, dans Docker, dans Kubernetes ou dans le cloud.
- Les exemples HTTP de l'architecture sont des illustrations du contrat, explicitement séparées des preuves.

Le dépôt de l'étudiant ne déclare pas de nouvelle licence sur les sources du cours. Les mentions d'origine sont conservées ; les conditions du support pédagogique continuent de s'appliquer.
