# Recette — séances 1 et 2

**Responsable :** Mohammed Boutour. **Version documentaire :** 14 décembre 2026.\
**Périmètre :** conception S1, API, ingestion CSV, flux Kafka, interface et tests S2, selon les contrôles F01–F34 du support consulté le 11 décembre 2026. Les étapes Compose complet, Kubernetes, cloud et publication d'images appartiennent aux séances ultérieures.

## 1. Comment lire les preuves

Les preuves sont regroupées par date et environnement :

| Contexte | Ce qu'il atteste | Ce qu'il n'atteste pas |
|---|---|---|
| Poste Windows de Mohammed, 26 novembre 2026 | Commandes PowerShell, API locale, PostgreSQL Docker et worker exécutés sur le poste ; deux rapports JSON reçus avec le projet. | État actuel des processus, résultats de commandes interrompues, nouvelle interface ou suite de tests ajoutée après cette date. |
| Revue isolée Linux, 11 décembre 2026 | Exécution des tests sur les vrais modules backend de l'archive, avec PostgreSQL dédié et dépendances verrouillées. | Exécution de cette suite sur le poste Windows, passage réel par Docker Desktop, Kubernetes ou cloud. |
| Vérification navigateur Linux, 11 décembre 2026 | Dix-sept cas décrits dans le rapport spécifique de l'interface, avec leurs conditions. | Exécution de ces dix-sept cas sur Windows. |
| Poste Windows de Mohammed, 12 et 14 décembre 2026 | Parcours CSV dans l'interface, Ruff et 126 tests sur `campus_test`, puis flux Kafka réel avec Docker Desktop ; log de tests et export JSON reçus. | Suite complète de tests navigateur sur Windows, capture du rapport Kafka dans le navigateur, coupure volontaire de PostgreSQL ou relecture depuis un autre groupe sur ce poste. |

Aucun identifiant de commit ni digest d'image n'était joint à l'archive initiale. Les empreintes SHA-256 du rapport automatisé Linux relient ses résultats au code testé. La version révisée a été publiée le 11 décembre au commit [c7e66b0](https://github.com/boutourmohammed-cloud/campusdata/commit/c7e66b04b74d74f48462274ec549867843a685af). Les nouvelles preuves Windows proviennent des exécutions communiquées par l'étudiant, puis des fichiers originaux transmis ; elles sont distinguées des vérifications Linux.

### Fichiers conservés

- [Doublon et statistiques — Windows](preuves-s2/duplicate-d6349cd7-df39-4ef7-a344-4dd4a07a0c52.json), enregistré le 26 novembre 2026 à 12:32:04, fuseau +01:00.
- [Qualité et en-tête — Windows](preuves-s2/qualite-184e7a1b-6cf0-4f28-9562-0c80070a7c62.json), enregistré le 26 novembre 2026 à 12:36:58, fuseau +01:00.
- [Validation automatisée API et worker — Linux](preuves-s2/validation-linux.json).
- [Validation de l'interface](preuves-s2/validation-interface.json).
- [Validation Kafka avec broker réel — Linux](preuves-s2/validation-kafka.json).
- [Parcours CSV dans l'interface — Windows, 12 décembre](preuves-s2/csv-interface-windows-20261212.png).
- [Sortie originale de Ruff et pytest — Windows, 12 décembre](preuves-s2/tests-windows-20261212-195147.txt).
- [Export original Kafka, statistiques et disponibilité — Windows, 14 décembre](preuves-s2/kafka-windows-20261214-141409.json).
- [Synthèse de la validation Windows des 12 et 14 décembre](preuves-s2/validation-windows-20261214.md).

Les deux JSON de novembre et les deux nouveaux fichiers de résultats Windows sont conservés sans transformation. Ils ne contiennent ni mot de passe ni contenu de `.env`.

## 2. Observations Windows du 26 novembre 2026

| Exigence | Action observée | Résultat observé | Preuve et portée |
|---|---|---|---|
| Initialisation SQL | Exécuter `app.init_db` deux fois puis inspecter les relations. | Trois tables présentes ; unicité de mesure, bornes et FK en cascade affichées. | Sortie terminal communiquée ; aucune copie autonome de cette sortie dans l'archive. |
| F10 | Envoyer le CSV de référence. | Dépôt `pending`, compteurs `null`, identifiant attribué. | Sortie terminal communiquée. L'en-tête HTTP `Location` n'a pas été conservé dans cette observation. |
| F13 | Faire traiter le premier CSV de référence. | `succeeded` ; total 63, acceptées 63, rejetées 0, doublons 0 ; jeu à 63. | Sortie terminal communiquée pour `bab3c4db-ab75-4694-bdc2-ee9b9a83f290`. Le jeu à 63 apparaît aussi dans la preuve de doublon. |
| F14 | Traiter le fichier mixte dans un nouveau jeu. | `succeeded` ; total 12, acceptées 4, rejetées 7, doublons 1 ; raisons aux lignes 5, 6, 7, 8, 9, 10, 12. | JSON qualité, clé `mixed_file` ; jeu final à 4. |
| F15 | Redéposer le fichier de référence dans le même jeu. | `succeeded` ; total 63, acceptées 0, rejetées 0, doublons 63 ; jeu toujours à 63. | JSON doublon, clés `ingestion` et `dataset`. |
| F16 | Traiter le fichier avec en-tête invalide. | `failed`, `Invalid header` ; jeu toujours à 4 mesures. | JSON qualité, clés `invalid_header` et `final_dataset`. |
| F17 | Envoyer un fichier de 30 lignes invalides puis lire son rapport. | Le bloc de commandes a expiré avant d'afficher le résultat. | **Non confirmé pour cette tentative du 26 novembre** ; aucun rapport final reçu. |
| F20 | Relancer le dépôt à en-tête invalide puis exécuter le worker. | Même bloc interrompu par le délai HTTP ; état intermédiaire et résultat final non reçus. | **Non confirmé pour cette tentative du 26 novembre** ; ne pas déduire une absence de mutation du timeout. |
| F23 | Lire les indicateurs du jeu à 63 mesures. | Trois salles, 21 mesures chacune, valeurs ci-dessous. | JSON doublon, clé `statistics`. |
| F26, partiel | Lire live et ready avec la DB disponible. | Réponses 200 observées. | Les preuves de cette recette interactive du 26 novembre ne montrent pas de panne DB ni d'absence de table provoquée. |
| F27 | Lire `/api/version`. | 200, `{"version":"dev"}`. | Sortie et capture Swagger communiquées. |

### Indicateurs du jeu témoin

Jeu : `65f5ccdb-0dff-45df-83f8-8c65a0f3fb82`. Source : JSON doublon, `statistics.rooms`.

| Salle | Mesures | CO₂ moyen | CO₂ min | CO₂ max | Température moyenne | Humidité moyenne | Dernier instant UTC |
|---|---:|---:|---:|---:|---:|---:|---|
| A101 | 21 | 636,1 | 430 | 1092 | 20,3 | 44,2 | 2026-10-05 16:00:00Z |
| A102 | 21 | 735,0 | 480 | 1304 | 20,5 | 44,9 | 2026-10-05 16:00:00Z |
| B201 | 21 | 843,4 | 520 | 1572 | 20,7 | 45,8 | 2026-10-05 16:00:00Z |

## 3. Tests automatisés sur le backend livré

### Exécution Linux du 11 décembre 2026

**Résultat final du 11 décembre 2026 : 126 tests réussis, 0 échec, 0 erreur, 0 test ignoré. Ruff réussit également sur `api` et `scripts`.** La suite émet un avertissement de dépréciation lié aux dépendances Starlette/httpx ; il ne s'agit pas d'un échec de test. Source : [rapport Linux](preuves-s2/validation-linux.json) et [sortie pytest](preuves-s2/pytest-linux.txt).

L'environnement est Linux isolé, Python **3.12.16**, PostgreSQL **17.12**, base **`campus_test`**. Les dépendances ont été installées dans un environnement neuf depuis `api/requirements-dev.lock`, avec vérification SHA-256 (`--require-hashes`). Les versions sont enregistrées dans le rapport. Les modules CSV/API reçus sont conservés ; `stream.py` et `simulator.py` complètent désormais `api/app/`. La suite comprend 90 cas API/CSV et 36 cas Kafka. Les tests de la boucle Kafka utilisent des clients contrôlés autour de vraies transactions PostgreSQL ; le broker réel fait l'objet de la section 5.

### Exécution Windows du 12 décembre 2026

**Résultat reçu : `126 passed, 1 warning in 27.98s`. Ruff affiche `All checks passed!`.** Source : [journal original Windows](preuves-s2/tests-windows-20261212-195147.txt).

La commande `scripts/campus.py test` a été exécutée à la racine du projet sur le poste Windows, avec PowerShell 5.1, Python 3.12 et PostgreSQL dans Docker Desktop. Le journal annonce explicitement la base dédiée **`campus_test`** avant de lancer les contrôles. Les dépendances ont été installées depuis `api/requirements-dev.lock` avec `--require-hashes`, d'après la commande et la sortie d'installation communiquées.

L'avertissement de dépréciation Starlette/httpx est conservé dans le journal ; les 126 tests réussissent. Les tests de logique Kafka emploient des clients contrôlés : la démonstration Windows avec le broker Docker réel est consignée à la section 5.2.

### Isolation

Avant la collecte des tests, la configuration refuse une URL absente, une base autre que `campus_test` et un autre pilote que `postgresql+psycopg`. Ces trois refus ont été exécutés et enregistrés dans le rapport Linux. Les fixtures créent/nettoient les données de cette base dédiée ; elles ne ciblent pas la base de travail `campus`.

La méthode de lancement sur le poste est décrite dans le [README](../README.md). L'exécution Windows est désormais attestée par son propre journal du 12 décembre ; elle n'est pas déduite du succès Linux.

### Couverture des contrôles

| Domaine | Contrôles exécutés | Exigences correspondantes |
|---|---|---|
| Jeux de données | Valeurs par défaut, normalisation, bornes, champs inconnus, unicité, ordre, UUID absents/invalides, suppression et cascade vérifiée. | F01–F09 |
| Réception CSV | 202 et `Location`, contenu brut stocké mais non exposé, types MIME, taille, vide, nom de fichier, absence de jeu, absence de mutation après refus. | F10–F12 |
| Ingestion | 63 mesures, fichier mixte, fichier globalement invalide, idempotence, maximum de 20 détails pour 30 rejets, temps injecté, bornes, 10 000 lignes. | F13–F18 |
| Concurrence et transaction | Deux sessions avec ligne verrouillée et `SKIP LOCKED`, absence de double réservation, annulation de tous les lots après échec ultérieur, suppressions concurrentes. | F19 et invariants d'atomicité |
| Relance et suivi | Remise à zéro d'un échec, nouveau traitement, refus sans mutation des autres statuts, listes et filtres. | F20–F22 |
| Indicateurs et persistance | Agrégats par salle, filtres exacts et intervalle semi-ouvert, fuseaux UTC, relecture en nouvelle session. | F23–F25 |
| Santé et version | Live indépendant de la DB, erreurs génériques 503 avec connexion réelle injoignable, table manquante, tables vides, version. | F26–F27 |
| Résistance aux entrées | Valeurs ressemblant à du SQL traitées comme données ; contraintes SQL sur écritures directes ; vraie commande worker `--once`. | Contrôles complémentaires |
| Messages Kafka | Objet JSON exact à cinq champs, rejets de structure et règles CSV communes ; 30 messages déterministes donnent 24 acceptées, 3 rejetées, 3 doublons. | F32–F33 |
| Transactions du flux | Concurrence lors du premier message et mise à jour des compteurs, relecture sans double mesure, annulation SQL, plafond de 20 détails ; un lecteur SQL indépendant observe le commit avant la confirmation Kafka. | Invariants du flux |
| Boucle et simulateur | Seek/reprise après erreur SQL, échec de confirmation d'offset, SIGTERM, fermeture du consommateur ; confirmation du producteur, envois non confirmés et file pleine. | Cycle de vie du flux, clients Kafka contrôlés |

**Les cas F17 et F20 de la suite passent sous Linux le 11 décembre et sous Windows le 12 décembre.** La tentative interactive Windows du 26 novembre demeure un incident distinct : ces tests ne reconstituent pas le résultat exact des requêtes qui avaient expiré.

## 4. Interface et parcours navigateur

La page reçue affichait « Interface à réaliser en séance 2 ». La version révisée fournit le parcours de création, sélection, dépôt, suivi, rapport, relance, statistiques et suppression (**F28–F31**). Elle identifie aussi le rapport Kafka permanent comme un « Flux continu », avec un compteur de messages et une actualisation manuelle.

**Résultat du 11 décembre 2026 : 17 cas navigateur réussis et aucune exception JavaScript non interceptée pendant les parcours testés.** Source : [rapport de vérification de l'interface](preuves-s2/validation-interface.json).

L'exécution utilise Chromium **159.0.8154.59** et Playwright **1.62.0** sous Linux, une vraie API, le vrai worker et PostgreSQL 17.12 dans la base dédiée **`campus_ui_test`**. Les fichiers HTML/CSS/JavaScript sont servis sur la même origine avec `StaticFiles` pour la vérification. **Nginx, Docker Desktop et Windows ne sont pas exécutés dans cet environnement.** Les vues contrôlées sont 1440 × 1080 et 390 × 844, avec le fuseau `Europe/Paris`.

| Contrôle navigateur | Résultat et mode de vérification |
|---|---|
| État vide, version API, accès au clavier | Réussi avec API et PostgreSQL réels. |
| Création et nom contenant des balises | Réussi ; caractères affichés comme texte. |
| Erreurs 409 et validation 422 sous forme de liste | Réponses réelles, message lisible et bouton de nouveau utilisable. |
| Réception CSV et état d'attente | 202 réel ; `pending` visible sans compteurs inventés. |
| Premier traitement et suivi automatique | Worker réel ; 63 mesures et trois salles. |
| Second dépôt | 63 doublons ; compteur du jeu inchangé. |
| Filtres de salle et de dates | Instants locaux convertis en UTC ; début inclus et fin exclue vérifiés. |
| Période invalide, résultat vide, remise à zéro | États distincts et récupération vérifiée. |
| Petit écran | Mise en page Chromium à 390 pixels, sans débordement horizontal de la page. |
| Fichier mixte | 4 acceptées, 7 rejetées, 1 doublon et raisons de lignes affichées. |
| En-tête invalide et relance | Échec réel, remise en attente puis nouvel échec du même contenu. |
| Trente lignes invalides | 30 rejets, 20 détails seulement, aucune mesure supplémentaire. |
| Fichier vide ou trop volumineux | Validation réelle dans le navigateur avant envoi. |
| Suppression annulée puis confirmée | Annulation sans mutation, puis 204 réel et cascade vérifiée. |
| Erreurs réseau et réponse HTML 502 | **Pannes simulées dans le navigateur** pour vérifier le message, la récupération du bouton et l'actualisation. |
| Fin du suivi après deux minutes et reprise manuelle | Dépôt réel en attente ; **horloge navigateur avancée** pour exercer la borne sans attendre deux minutes réelles. |
| Exceptions JavaScript | Aucune exception non interceptée reçue par l'écouteur `pageerror` pendant les parcours. |

Les [maquettes S1 annotées](maquettes-s1.md) distinguent les états chargement, vide, données et erreur. Les captures de l'[architecture](architecture.md) montrent la création et le jeu traité. Elles proviennent de cette vérification du 11 décembre, pas du poste Windows de Mohammed.

### Parcours Windows du 12 décembre 2026

La nouvelle interface a été ouverte sur **`http://127.0.0.1:8080`**, avec Nginx dans Docker Desktop, l'API et le worker CSV sur le poste. La [capture Windows du suivi des dépôts](preuves-s2/csv-interface-windows-20261212.png) montre les deux traitements suivants du fichier `mesures-salles-2026-10-05.csv` :

| Dépôt affiché | Statut | Acceptées | Rejetées | Doublons |
|---|---|---:|---:|---:|
| 12 décembre, 12:52 | Terminé | 63 | 0 | 0 |
| 12 décembre, 12:53 | Terminé | 0 | 0 | 63 |

Les sorties de l'API communiquées associent ce parcours au jeu `cb45a8e1-85bc-47e0-80cc-e61bd8eb6864`, au premier dépôt `55f8ea42-3d54-4705-bb5d-110a92cbcd3e` et au second dépôt `06e66303-08af-4d20-9606-fb798ebbc774`. La capture atteste les compteurs des deux rapports et l'absence de nouvelle mesure acceptée au deuxième dépôt. Elle n'affiche pas les statistiques de ce jeu.

Le contrôle du 14 décembre complète ces observations avec six réponses HTTP 200 : `live`, `ready` et `version` sur l'API directe **8000** et sur le proxy web **8080**. Source : clé `service_checks` de l'[export Windows](preuves-s2/kafka-windows-20261214-141409.json).

Les **17 cas navigateur** du tableau précédent restent des vérifications Linux. Les captures Windows reçues ne couvrent pas tous les états d'erreur, les filtres, le clavier, la vue mobile et la suppression. Aucune capture du rapport Kafka dans le navigateur Windows n'a été fournie ; ses résultats persistés sont établis par le JSON de la section 5.2.

## 5. Kafka réel — F34 et reprise

### 5.1. Linux — 11 décembre 2026

**Résultat du 11 décembre 2026 : réussi.** [Rapport complet](preuves-s2/validation-kafka.json), [journal du simulateur](preuves-s2/kafka-simulator.txt), [journal du consommateur](preuves-s2/kafka-stream.txt) et [capture réelle de l'interface](preuves-s2/interface-kafka.png).

Environnement : **Apache Kafka 4.1.0**, distribution officielle vérifiée par SHA-512, **Java 21**, client Python **confluent-kafka 2.16.1** et **PostgreSQL 17.12**. Le broker KRaft à un nœud, la base `campus_kafka_test`, le topic neuf à trois partitions et les processus de l'application sont lancés dans un environnement Linux isolé. Les ports locaux sont attribués pour cette recette. **Le conteneur Docker et le poste Windows ne sont pas exécutés par ce contrôle.**

#### Démonstration contractuelle Linux

Commande réellement lancée depuis `api/`, avec les variables de connexion de l'environnement isolé : `python -m app.simulator --count 30 --interval 1`. Le consommateur réel tourne avec `python -m app.stream`.

| Contrôle | Observation réelle |
|---|---|
| Livraison du simulateur | Retour 0 ; tous les messages envoyés confirmés par Kafka. |
| Jeu créé | `Flux capteurs (Kafka)`, **24 mesures**. |
| Rapport permanent | `kafka:campus.measurements`, statut `succeeded`. |
| Compteurs | **30 lus, 24 acceptés, 3 rejetés, 3 doublons**. |
| Motifs des trois rejets | `Invalid co2_ppm`, `Invalid message`, `Invalid humidity_pct`. |
| Statistiques | Trois salles, huit mesures chacune ; total 24. |
| Offsets du groupe | Toutes les partitions ayant reçu des messages sont confirmées jusqu'à leur fin. La partition vide n'a aucun offset à valider. |
| Affichage | Rapport « Flux continu », compteurs 30/24/3/3, trois erreurs, trois salles, relance masquée ; actualisation manuelle et mise en page à 390 pixels contrôlées. Aucune exception JavaScript. |

L'interface utilise le même Chromium que la section 4, la vraie API et les fichiers livrés, servis sur une même origine par `StaticFiles`. Le journal et la capture montrent les rangs réels des erreurs. L'ordre entre partitions peut varier ; les attentes portent sur les compteurs et les motifs, pas sur des rangs globaux imposés à 5/15/25.

#### Coupure de base et relecture sous Linux

Ces contrôles complémentaires sont réalisés **après** la capture du résultat contractuel. Ils modifient donc les compteurs de cette base d'essai ; ils ne changent pas le résultat des trente premiers messages.

| Étape réelle | Résultat observé |
|---|---|
| Arrêter PostgreSQL, puis publier une mesure valide supplémentaire | Kafka confirme l'envoi ; le consommateur signale l'indisponibilité SQL et reste actif. Les offsets confirmés ne changent pas. |
| Redémarrer le même cluster PostgreSQL | Le message en attente est relu et enregistré : **31 lus, 25 acceptés, 3 rejetés, 3 doublons**. L'offset avance après la transaction. |
| Arrêter proprement le consommateur puis lancer un nouveau groupe sur les mêmes 31 messages | Le nombre de mesures reste **25**. Le rapport cumulé devient **62 lus, 25 acceptés, 6 rejetés, 31 doublons**. Les trois messages invalides sont à nouveau comptés comme rejets. |

La garantie est un traitement **au moins une fois**, avec déduplication des mesures par contrainte SQL. Les compteurs décrivent les traitements reçus et incluent les relectures ; ils ne sont pas une déduplication globale des événements Kafka. Les écritures SQL sont validées avant les offsets. La procédure de démonstration du README utilise un topic, un groupe et un jeu neufs afin de retrouver le résultat contractuel sans effacer des données existantes.

### 5.2. Windows et Docker Desktop — 14 décembre 2026

**Résultat : 30 messages lus, 24 acceptés, 3 rejetés, 3 doublons et 24 mesures persistées.** La source est l'[export original](preuves-s2/kafka-windows-20261214-141409.json), enregistré le **14 décembre 2026 à 14:14:09, fuseau +01:00**.

Les sorties PowerShell communiquées montrent le service **`apache/kafka:4.1.0`** démarré dans Docker Desktop et marqué `healthy`, puis la création du topic à trois partitions. Le consommateur et le simulateur s'exécutent avec Python sur le poste. La commande de la procédure de démonstration est `scripts/campus.py simulate --count 30 --interval 1` ; les résultats reçus attestent le traitement des trente messages.

| Contrôle | Observation Windows et source dans l'export |
|---|---|
| Topic neuf | `campus.measurements.987d47f7e49a422f8a6002be5297c108` ; clé `topic`. |
| Groupe | `campus-stream-987d47f7e49a422f8a6002be5297c108` ; clé `consumer_group`. |
| Jeu | `c540a232-506d-4adc-9d6f-4b9e87e50ef5`, **24 mesures** ; clé `dataset`. |
| Rapport permanent | `60674fa0-2d98-4286-9fe0-8c517db5bfaf`, statut **`succeeded`**, aucun `error_message` ; clé `ingestion`. |
| Compteurs persistés | **30 lus, 24 acceptés, 3 rejetés, 3 doublons** ; clés `rows_total`, `rows_accepted`, `rows_rejected`, `rows_duplicate`. |
| Détails des rejets | Message reçu n° 4 : `Invalid co2_ppm` ; n° 15 : `Invalid message` ; n° 27 : `Invalid humidity_pct`. |
| Disponibilité lors de l'export | Six réponses HTTP 200 sur les ports 8000 et 8080, un broker accessible sur `127.0.0.1:9092`, code de contrôle **0**. |

Les trois rejets et les trois doublons font partie des données du simulateur. Le rang du message reçu varie selon l'ordre de lecture des partitions ; il n'est pas assimilé à un numéro global imposé par le producteur.

| Salle | Mesures | CO₂ moyen (ppm) | CO₂ min (ppm) | CO₂ max (ppm) | Température moyenne (°C) | Humidité moyenne (%) |
|---|---:|---:|---:|---:|---:|---:|
| A101 | 8 | 947,0 | 547 | 1367 | 21,7 | 44,5 |
| A102 | 8 | 919,6 | 670 | 1246 | 21,0 | 46,1 |
| B201 | 8 | 1015,1 | 670 | 1326 | 20,8 | 44,3 |

Après les trente traitements, le journal du consommateur a signalé un délai de session d'environ **85 minutes** sans réponse du coordinateur et une tentative de rejoindre le groupe. La cause exacte n'est pas établie. La vérification à 14:14 confirme les données sauvegardées et l'accessibilité des services à cet instant ; elle ne consigne pas l'état d'adhésion du consommateur au groupe.

Les essais de coupure volontaire de PostgreSQL et de relecture depuis un nouveau groupe restent ceux de la **recette Linux, section 5.1**. Le résultat Windows décrit ici porte sur le lot de trente messages, sa persistance, ses statistiques et les sondes de disponibilité.

## 6. Limites et suites à donner

| Point | État et conséquence |
|---|---|
| Timeout Windows du 26 novembre pendant F17/F20 | Résultat des requêtes initiales et cause non établis. Les cas correspondants passent dans les suites Linux et Windows ultérieures ; ces succès ne reconstituent pas l'incident. |
| Portée de la validation Windows | Nouvelle version installée, parcours CSV observé, 126 tests réussis, Kafka réel et sondes API/proxy/broker vérifiés les 12 et 14 décembre. Les 17 scénarios navigateur complets restent des contrôles Linux. |
| Avertissements Kafka du 14 décembre | Les résultats sauvegardés et les services sont vérifiés après les avertissements. La cause de l'interruption et l'état exact du groupe après reprise ne sont pas établis par l'export. |
| Worker interrompu après réservation | Un dépôt peut rester `running`. Il n'existe pas de récupération automatique ni de relance publique de cet état. |
| API sans authentification | Prototype local. Le champ `owner` ne contrôle pas les permissions. |
| Revue par un autre binôme | Le parcours par un autre étudiant, demandé dans le support, n'est pas attesté. La revue assistée et les tests automatiques ne sont pas présentés comme une observation de binôme. |
| Accès GitHub | Le dépôt est public et peut être consulté avec son lien. L'envoi du lien ne valide pas les fonctionnalités. |
| Étapes ultérieures | Compose complet, Kubernetes, cloud, sauvegarde/restauration et publication d'images ne sont pas déclarés exécutés. Ils ne font pas partie de cette remise S1–S2. |

## Références

- [Recette et barème du support](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/evaluation/recette-et-bareme/) pour les identifiants F.
- [Architecture du code livré](architecture.md), [journal](journal.md) et [provenance](SOURCES.md).
- Les résultats ci-dessus portent sur le périmètre et les environnements annoncés ; ils ne constituent pas une estimation de note.
