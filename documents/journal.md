# Journal de réalisation — séances 1 et 2

**Responsable du dépôt :** Mohammed Boutour.  
**Dépôt :** [boutourmohammed-cloud/campusdata](https://github.com/boutourmohammed-cloud/campusdata).  
**Périmètre de la remise confirmé :** séances 1 et 2, parcours CSV et flux Kafka.\
**Version documentaire :** 14 décembre 2026.

Ce journal est reconstitué à partir des sorties de terminal communiquées, des rapports JSON originaux, du journal de tests Windows, des captures reçues et des fichiers du projet. Les preuves de novembre, la revue Linux du 11 décembre et les exécutions Windows des 12 et 14 décembre restent distinguées. Les dates et les responsabilités ci-dessous correspondent aux éléments reçus.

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
| 11 décembre 2026 | Relecture des exigences S1–S2 actuelles | Le support consulté comporte US01–US11, quatre décisions et F32–F34 pour Kafka ; le projet reçu ne contient pas encore ce flux. | Compléter ce périmètre et corriger la documentation qui limitait trop la séance 2 au CSV. La différence ne suffit pas à dater une évolution du support. |
| 11 décembre 2026 | Complément de conception | Responsabilité individuelle, critères Étant donné/Quand/Alors, deux écrans annotés et douze états de listes explicités. | [Architecture](architecture.md) et [maquettes](maquettes-s1.md), formalisées après implémentation. Aucune revue humaine de binôme n'est inventée. |
| 11 décembre 2026 | Implémentation Kafka | Consommateur transactionnel, simulateur fini, service local et dépendances ajoutés ; interface adaptée au rapport cumulatif. | Réutilisation des règles CSV ; écriture SQL avant validation d'offset ; unicité SQL pour les relectures. Attribution dans [SOURCES.md](SOURCES.md). |
| 11 décembre 2026 | Installation et tests finaux | Installation neuve depuis le verrou avec vérification des empreintes, puis **126 tests réussis** sur PostgreSQL 17.12 ; Ruff réussit. | [Rapport backend](preuves-s2/validation-linux.json). Les 36 nouveaux cas Kafka incluent validation, concurrence, annulation SQL, ordre de confirmation et arrêts propres. |
| 11 décembre 2026 | Recette Kafka réelle sous Linux | Apache Kafka 4.1.0 natif, Java 21 et PostgreSQL 17.12 : **30/24/3/3**, rapport visible dans le navigateur ; coupure SQL et relecture vérifiées. | [Rapport du flux](preuves-s2/validation-kafka.json), logs et capture. Ces essais utilisent Linux ; les observations Windows suivantes ont leurs propres preuves. |
| 11 décembre 2026 | Publication de la version S1–S2 | Le dépôt est devenu public et contient la version révisée. | Commit public [c7e66b0](https://github.com/boutourmohammed-cloud/campusdata/commit/c7e66b04b74d74f48462274ec549867843a685af), « S1–S2 : finaliser la livraison CSV et Kafka documentée ». |
| 12 décembre 2026 | Installation sur le poste Windows | Le projet publié est extrait dans `Downloads\CampusData_local\campusdata-main`. Les dépendances verrouillées sont installées avec vérification des empreintes ; la configuration de la base existante est reprise. PostgreSQL est `healthy`, les trois tables sont prêtes et Uvicorn termine son démarrage. | Sorties PowerShell communiquées. Le fichier privé `.env` reste local ; API et worker tournent sur le poste, le serveur web sur le port 8080 dans Docker Desktop. |
| 12 décembre 2026 | Recette CSV de la nouvelle interface | Deux rapports du fichier de référence : **63 acceptées / 0 rejetée / 0 doublon**, puis **0 acceptée / 0 rejetée / 63 doublons**, tous deux `Terminé`. | [Capture Windows du suivi](preuves-s2/csv-interface-windows-20261212.png), à 12:52 et 12:53. Le second dépôt n'ajoute aucune mesure ; la capture ne montre pas les statistiques du jeu. |
| 12 décembre 2026 | Tests automatisés sur Windows | Ruff réussit ; **126 tests passent en 27,98 s**, avec un avertissement de dépréciation Starlette/httpx. Le lanceur annonce la base isolée `campus_test`. | [Journal original](preuves-s2/tests-windows-20261212-195147.txt). Ce résultat Windows complète la validation Linux ; il ne reconstitue pas les requêtes de novembre qui avaient expiré. |
| 14 décembre 2026 | Démarrage Kafka dans Docker Desktop | L'image `apache/kafka:4.1.0` est téléchargée, le service est `healthy` sur `127.0.0.1:9092`, un topic à trois partitions est créé. | Sorties Docker et PowerShell communiquées. Un suffixe unique est utilisé pour le topic, le groupe et le jeu afin d'isoler le lot de trente messages. |
| 14 décembre 2026 | Recette Kafka sur Windows | Les trente messages sont traités : **24 acceptées, 3 rejetées, 3 doublons** ; le jeu contient **24 mesures**, huit par salle. | [Export JSON original](preuves-s2/kafka-windows-20261214-141409.json) ; jeu `c540a232-506d-4adc-9d6f-4b9e87e50ef5`, rapport `60674fa0-2d98-4286-9fe0-8c517db5bfaf`. |
| 14 décembre 2026 | Lecture après avertissements de session Kafka | Le consommateur a signalé une longue absence de réponse du coordinateur. À **14:14:09 +01:00**, les six sondes HTTP répondent 200, un broker est accessible et les compteurs enregistrés restent **30/24/3/3** avec 24 mesures. | Code du contrôle de disponibilité **0**, réponses API et statistiques conservées dans l'export. La cause de l'interruption et l'état d'adhésion au groupe ne sont pas établis ; aucun nouveau lot n'est envoyé pour modifier les compteurs. |

## Incident du 26 novembre : expiration d'une requête HTTP

**Résultat attendu :** un dépôt de 30 lignes invalides, puis la relance d'un dépôt échoué et la lecture de leurs rapports.

**Observation :** PowerShell affiche « Le délai d'attente de l'opération a expiré ». Le bloc ne précise pas laquelle des requêtes HTTP a expiré ; aucun nouveau rapport JSON n'est reçu. On ne peut donc pas affirmer que le fichier n'a pas été enregistré ou que la relance a échoué.

**Hypothèses ouvertes :** API arrêtée ou occupée, attente d'accès SQL, autre problème de communication. Aucun résultat n'établit une cause unique. Le fait que `retry_ingestion` verrouille une ligne SQL n'est pas, à lui seul, une preuve de verrou bloquant dans cet incident.

**Démarche retenue :** vérifier `/health/live`, puis `/health/ready`, puis la liste des dépôts du jeu concerné avec des délais bornés. Comparer les identifiants et les statuts avant toute nouvelle mutation. Le [runbook](runbook.md) donne les commandes.

**État de clôture :** résultat des requêtes initiales non confirmé. Les cas F17/F20 passent dans les suites automatisées Linux du 11 décembre et Windows du 12 décembre, en base isolée. Ils valident le comportement du code testé, sans reconstituer le résultat exact de la requête du 26 novembre qui avait expiré.

## Incident du 14 décembre : délai de session Kafka

**Observation :** après les trente lignes de traitement du lot, le consommateur affiche une absence de réponse du coordinateur d'environ 85 minutes, puis annonce une tentative de rejoindre le groupe. Les lignes du lot comprennent 24 résultats `accepted`, trois motifs de rejet prévus et trois `duplicate`.

**Interprétation limitée aux éléments reçus :** une mise en veille du poste, une suspension de Docker ou une interruption de communication peuvent expliquer ce délai ; aucun de ces événements n'est confirmé par le journal. Le message de tentative de reprise ne prouve pas à lui seul que le consommateur a rejoint son groupe.

**Démarche :** conserver le topic, le groupe et le jeu existants ; relire les sondes de disponibilité, le rapport d'ingestion et les statistiques, puis enregistrer les réponses originales. Les règles de reprise figurent dans le [runbook](runbook.md).

**Résultat observé à 14:14:09 +01:00 :** six réponses HTTP 200 sur l'API et le proxy, un broker accessible, code de contrôle 0 ; le rapport reste `succeeded` avec **30 lus / 24 acceptées / 3 rejetées / 3 doublons**. Les **24 mesures** sont toujours présentes, à raison de huit par salle. Source : [export Windows](preuves-s2/kafka-windows-20261214-141409.json).

Cette lecture atteste les données sauvegardées et la disponibilité des services à cet instant. Elle ne contient pas l'état d'adhésion du consommateur au groupe. Les essais de coupure volontaire de PostgreSQL et de relecture depuis un groupe neuf restent ceux de la recette Linux du 11 décembre.

## Assistance et provenance

| Travail | Aide utilisée | Adaptation ou contrôle | Limite |
|---|---|---|---|
| Modèles et initialisation | Exemples et contrat du cours ; accompagnement ChatGPT. | Tables créées, contraintes inspectées sur le poste. | Pas de migration automatique d'un schéma déjà incompatible. |
| API métier | Code pédagogique complété et adapté avec ChatGPT. | Validation des dates avec fuseau, type MIME exact, erreurs et transactions ; preuve de création et de dépôt. | Les validations complètes sont détaillées dans les tests, pas déduites d'une seule capture Swagger. |
| Lecture CSV et worker | Code pédagogique, solutions du cours et adaptations avec ChatGPT. | Traitement par lots, idempotence SQL, numéros physiques de lignes ; fichiers de référence et de qualité traités sur Windows. | Reprise automatique d'un dépôt `running` après arrêt brutal non implémentée. |
| Kafka et simulateur | Consommateur du cours, générateur du kit et adaptations avec ChatGPT. | Validation commune CSV/JSON, traitement au moins une fois, confirmation après commit SQL, tests isolés et recette du broker décrite séparément. | Les compteurs du rapport portent sur les messages reçus ; une relecture peut augmenter rejets ou doublons. |
| Interface et tests | Implémentation et préparation assistées par ChatGPT à partir du code réel et du contrat. | Rapports Linux, journal de tests Windows et capture du parcours CSV Windows conservés avec leur date et leur environnement. | Les 17 scénarios navigateur sont exécutés sous Linux ; aucune revue par un binôme humain n'est revendiquée. |
| Documentation et remise | Relecture des fichiers réels et synthèse assistée. | Distinction entre résultats observés, attendus et non exécutés ; conservation des sources. | L'étudiant reste responsable de relire, comprendre et expliquer le code remis. |

Les attributions détaillées sont conservées dans [SOURCES.md](SOURCES.md), `campusdata-s2-api-source.txt` et `campusdata-s2-worker-source.txt`. La [synthèse Windows](preuves-s2/validation-windows-20261214.md) relie les nouveaux résultats à leurs fichiers reçus. Aucun commit, run GitHub Actions, digest d'image ou déploiement n'est inventé dans ce journal. La dockerisation complète de l'application et les déploiements des séances ultérieures restent hors du périmètre validé ici.

## Points à expliquer à l'oral

- Pourquoi 202 signifie « enregistré en attente » et non « traitement réussi ».
- Pourquoi un doublon est compté sans ajouter une mesure ni faire échouer le dépôt.
- Pourquoi une erreur de ligne peut laisser un dépôt `succeeded`, tandis qu'un mauvais en-tête produit `failed`.
- Pourquoi `live` peut répondre 200 quand la base est indisponible.
- Pourquoi les tests utilisent une base dédiée et ne doivent pas nettoyer `campus`.
- Pourquoi le proxy web en conteneur utilise `host.docker.internal` en S2.
- Pourquoi Kafka conserve les messages si le consommateur est arrêté, et pourquoi le groupe mémorise sa position.
- Pourquoi valider l'offset seulement après le commit SQL évite de perdre une mesure lorsque PostgreSQL est indisponible.
- Pourquoi une relecture peut augmenter le compteur de doublons sans augmenter le nombre de mesures stockées.
- Pourquoi l'ordre entre plusieurs salles peut varier entre partitions, alors que les compteurs finaux restent identiques.
- Comment distinguer les résultats déjà enregistrés dans PostgreSQL de l'état courant de la connexion du consommateur Kafka.
