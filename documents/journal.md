# Journal de réalisation — séances 1 et 2

**Responsable du dépôt :** Mohammed Boutour.  
**Dépôt :** [boutourmohammed-cloud/campusdata](https://github.com/boutourmohammed-cloud/campusdata).  
**Périmètre de la remise confirmé :** séances 1 et 2, parcours CSV du starter reçu.

Ce journal est reconstitué à partir des sorties de terminal communiquées, des deux preuves JSON reçues et des fichiers présents dans l'archive du projet. Il ne revendique ni dates de travail supplémentaires, ni commits antérieurs non disponibles, ni alternance ou revue de binôme non documentée.

## Étapes et décisions observables

| Date | Étape | Observation | Décision et preuve |
|---|---|---|---|
| 26 novembre 2026 | Démarrage local | PostgreSQL est `healthy` et l'API renvoie 200 avec `{"status":"ready"}`. `/api/version` renvoie `dev`. | Conserver le terminal Uvicorn ouvert et utiliser un second terminal pour les requêtes. Les sorties de terminal ont été communiquées pendant l'accompagnement. |
| 26 novembre 2026 | Compréhension des réponses | Une réponse JSON copiée dans PowerShell produit `UnexpectedToken`. | Le JSON affiché est un résultat ; seules les commandes doivent être exécutées. Cette erreur de saisie n'indique pas une panne de l'API. |
| 26 novembre 2026 | Modèle SQL | Les trois tables sont créées ; une seconde initialisation se termine également. Les contraintes d'unicité, de bornes et les FK en cascade sont affichées. | Initialisation explicite par `app.init_db` ; contrainte SQL pour les doublons. Sortie SQL communiquée, sans fichier autonome dans le dossier reçu. |
| 26 novembre 2026 | API métier | Une première création de jeu avait renvoyé 404 alors que les routes de santé fonctionnaient. L'API métier a ensuite été installée et un dépôt `pending` obtenu. | Les probes de santé seules ne prouvent pas la présence des routes métier. Modules API et attribution présents dans le projet. |
| 26 novembre 2026 | Premier traitement | Le worker traite le fichier de référence : 63 lignes acceptées, aucune rejetée et aucun doublon ; le jeu contient 63 mesures. | Un dépôt reçu n'est pas encore traité. Lire le rapport après le passage du worker. Sortie terminal conservée dans l'échange ; l'état final du jeu figure dans la preuve de doublon. |
| 26 novembre 2026 | Idempotence | Un second dépôt produit 0 acceptée, 0 rejetée, 63 doublons et toujours 63 mesures. | [Preuve de doublon](preuves-s2/duplicate-d6349cd7-df39-4ef7-a344-4dd4a07a0c52.json). |
| 26 novembre 2026 | Qualité | Le fichier mixte produit 4 acceptées, 7 rejetées, 1 doublon. Le mauvais en-tête échoue avec `Invalid header` ; le jeu reste à 4 mesures. | [Preuve de qualité](preuves-s2/qualite-184e7a1b-6cf0-4f28-9562-0c80070a7c62.json). |
| 26 novembre 2026 | Limite des erreurs et relance | Le bloc de contrôle des 30 rejets et de la relance expire après le délai HTTP. Le poste ne fournit pas de rapport final pour cette tentative. | Conserver le résultat comme non confirmé sur Windows. Ne pas répéter une requête POST avant d'avoir relu les dépôts existants. |
| 11 décembre 2026 | Préparation de la remise | Le compte GitHub et le dépôt privé `campusdata` sont créés. La capture montre encore un dépôt vide. | Une URL existe, mais elle ne prouve pas la présence du projet ni l'accès du professeur. |
| 11 décembre 2026 | Revue des vrais fichiers | L'archive reçue contient l'API et le worker, les deux preuves JSON, une interface encore à réaliser, deux tests de santé seulement et des documents de consigne. | Compléter l'interface, intégrer les tests métier et remplacer les documents de consigne avant publication. |
| 11 décembre 2026 | Préparation de la version révisée | Interface, tests et procédures sont regroupés dans la version révisée. | Les résultats exécutés pendant la revue figurent dans [la recette](recette.md), distincts des observations Windows. |
| 11 décembre 2026 | Vérification de l’interface révisée | 17 cas réussis avec Chromium, API et worker réels, PostgreSQL isolé ; aucune exception JavaScript non interceptée. | [Rapport interface](preuves-s2/validation-interface.json) et deux captures dans l’architecture. Le serveur statique conserve la même origine ; Nginx et Windows ne sont pas testés ici. Pannes réseau et horloge accélérée sont signalées comme simulations. |

## Incident : expiration d'une requête pendant la recette

**Résultat attendu :** un dépôt de 30 lignes invalides, puis la relance d'un dépôt échoué et la lecture de leurs rapports.

**Observation :** PowerShell affiche « Le délai d'attente de l'opération a expiré ». Le bloc ne précise pas laquelle des requêtes HTTP a expiré ; aucun nouveau rapport JSON n'est reçu. On ne peut donc pas affirmer que le fichier n'a pas été enregistré ou que la relance a échoué.

**Hypothèses ouvertes :** API arrêtée ou occupée, attente d'accès SQL, autre problème de communication. Aucun résultat n'établit une cause unique. Le fait que `retry_ingestion` verrouille une ligne SQL n'est pas, à lui seul, une preuve de verrou bloquant dans cet incident.

**Démarche retenue :** vérifier `/health/live`, puis `/health/ready`, puis la liste des dépôts du jeu concerné avec des délais bornés. Comparer les identifiants et les statuts avant toute nouvelle mutation. Le [runbook](runbook.md) donne les commandes.

**État de clôture :** reprise du scénario Windows non confirmée. Un succès ultérieur des tests automatisés dans une base isolée valide le comportement du code testé, mais ne reconstitue pas le résultat exact de la requête Windows qui avait expiré.

## Assistance et provenance

| Travail | Aide utilisée | Adaptation ou contrôle | Limite |
|---|---|---|---|
| Modèles et initialisation | Exemples et contrat du cours ; accompagnement ChatGPT. | Tables créées, contraintes inspectées sur le poste. | Pas de migration automatique d'un schéma déjà incompatible. |
| API métier | Code pédagogique complété et adapté avec ChatGPT. | Validation des dates avec fuseau, type MIME exact, erreurs et transactions ; preuve de création et de dépôt. | Les validations complètes sont détaillées dans les tests, pas déduites d'une seule capture Swagger. |
| Lecture CSV et worker | Code pédagogique, solutions du cours et adaptations avec ChatGPT. | Traitement par lots, idempotence SQL, numéros physiques de lignes ; fichiers de référence et de qualité traités sur Windows. | Reprise automatique d'un dépôt `running` après arrêt brutal non implémentée. |
| Interface et tests | Implémentation et préparation assistées par ChatGPT à partir du code réel et du contrat. | Vérifications consignées dans les rapports de revue, avec leur environnement. | Ne pas attribuer ces exécutions Linux au poste Windows ni à un binôme humain. |
| Documentation et remise | Relecture des fichiers réels et synthèse assistée. | Distinction entre résultats observés, attendus et non exécutés ; conservation des sources. | L'étudiant reste responsable de relire, comprendre et expliquer le code remis. |

Les attributions détaillées sont conservées dans [SOURCES.md](SOURCES.md), `campusdata-s2-api-source.txt` et `campusdata-s2-worker-source.txt`. Aucun commit, run GitHub Actions, digest d'image ou déploiement n'est inventé dans ce journal.

## Points à expliquer à l'oral

- Pourquoi 202 signifie « enregistré en attente » et non « traitement réussi ».
- Pourquoi un doublon est compté sans ajouter une mesure ni faire échouer le dépôt.
- Pourquoi une erreur de ligne peut laisser un dépôt `succeeded`, tandis qu'un mauvais en-tête produit `failed`.
- Pourquoi `live` peut répondre 200 quand la base est indisponible.
- Pourquoi les tests utilisent une base dédiée et ne doivent pas nettoyer `campus`.
- Pourquoi le proxy web en conteneur utilise `host.docker.internal` en S2.
