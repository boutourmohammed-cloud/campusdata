# CampusData — S1/S2 validées, S3 préparée

Projet de **Mohammed Boutour** : dépôt de fichiers CSV et réception de mesures de salles par Kafka, contrôle de leur qualité et statistiques de CO₂, température et humidité.

**S1 et S2 : application et preuves conservées ci-dessous.** L’application comprend une API FastAPI, PostgreSQL, un worker CSV, un simulateur de capteurs, un consommateur Kafka et une interface web en français. Elle suit notamment la [tâche Kafka de la séance 2](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/02-developpement/).

## S3 — dockerisation préparée, recette Windows à exécuter

La pile Compose complète prépare les **sept services dans Docker**, avec deux images applicatives et le seul port web **8080** publié. Le lancement conserve les volumes de `campusdata-dev` et utilise des volumes distincts pour S3. **La construction et l’exécution des images sur le poste Windows, ainsi que les critères I01–I06 et I22, restent à observer et à documenter.** Les preuves S1/S2 ne valident pas ces nouveaux contrôles.

Suivre le **[guide S3 et ses commandes PowerShell](documents/dockerisation-s3.md)** : démarrage par `py -3.12 .\scripts\docker_local.py up`, état, persistance, panne DB et reprise du flux Kafka. Les procédures numérotées ci-dessous restent celles de l’environnement de développement S1/S2. Kubernetes, cloud et CI ne font pas partie de cette étape.

## État S1/S2 vérifié au 14 décembre 2026

| Vérification | Résultat et provenance |
|---|---|
| PostgreSQL et tables | Trois tables et leurs contraintes observées sur le poste Windows le 26 novembre 2026 ; disponibilité des tables confirmée par `/health/ready` le 14 décembre |
| Fichier CSV de référence | 63 acceptées, puis 0 nouvelle mesure et 63 doublons ; parcours repris dans l’interface Windows le 12 décembre |
| Qualité | Fichier mixte : 4 acceptées, 7 rejetées, 1 doublon ; mauvais en-tête : échec explicite, preuves Windows du 26 novembre |
| Tests métier — Windows | **126 tests réussis, 1 avertissement, en 27,98 s**, le 12 décembre ; Ruff réussit, base dédiée `campus_test`. [Sortie originale](documents/preuves-s2/tests-windows-20261212-195147.txt) |
| Tests métier — Linux | **126 tests réussis**, aucun échec ni test ignoré, sur PostgreSQL 17.12 et Python 3.12.16 ; installation neuve depuis le lock avec vérification des empreintes, le 11 décembre |
| Interface — Windows | Création du jeu, dépôt CSV et lecture du rapport de doublons observés le 12 décembre ; API `8000` et proxy Nginx `8080` accessibles le 14 décembre. [Bilan Windows](documents/preuves-s2/validation-windows-20261214.md) |
| Interface — Linux | **17 scénarios navigateur réussis**, aucune exception JavaScript, vues bureau et mobile ; détails dans la [preuve interface](documents/preuves-s2/validation-interface.json) |
| Kafka réel — Windows, F34 | **30 messages = 24 acceptées, 3 rejetées, 3 doublons**, **24 mesures enregistrées**, 8 par salle ; Apache Kafka 4.1.0 dans Docker Desktop. [Export du 14 décembre](documents/preuves-s2/kafka-windows-20261214-141409.json) |
| Kafka réel — Linux, F34 | **30/24/3/3**, rapport visible dans le navigateur ; Apache Kafka 4.1.0, Java 21 et PostgreSQL 17.12 natifs, le 11 décembre |
| Reprise du flux — Linux | Coupure réelle de PostgreSQL : offset non avancé, message enregistré après redémarrage ; relecture Kafka sans mesure supplémentaire |
| Analyse statique | Ruff réussit sous Windows et Linux ; contrôle syntaxique JavaScript réussi dans la revue Linux |

Les preuves originales du poste Windows, datées des **26 novembre, 12 et 14 décembre 2026**, sont conservées dans [preuves-s2](documents/preuves-s2/). Le [bilan Windows](documents/preuves-s2/validation-windows-20261214.md) relie les observations aux fichiers reçus. L’avertissement de la suite Windows est une dépréciation du client de test Starlette/httpx ; aucun test n’a échoué.

Le contrôle du **14 décembre à 14:14:09 +01:00** établit six réponses HTTP 200 sur l’API et le proxy ainsi qu’un broker Kafka accessible. Le rapport Kafka Windows est un export de l’API ; la capture Kafka et les scénarios de coupure SQL/relecture présentés dans la [preuve Linux du flux](documents/preuves-s2/validation-kafka.json) conservent leur environnement d’origine.

Le délai d’attente du **26 novembre** pendant l’essai de relance reste un incident dont le résultat exact n’a pas été reconstitué. Les suites automatisées ultérieures valident les scénarios du code dans leur base de test ; elles ne reconstituent pas cette requête ancienne.

**Lecture pour la remise :** [conception et décisions](documents/architecture.md) · [maquettes et états](documents/maquettes-s1.md) · [résultats F01–F34](documents/recette.md) · [validation Windows](documents/preuves-s2/validation-windows-20261214.md) · [capture du flux Kafka sous Linux](documents/preuves-s2/interface-kafka.png) · [sources et assistance](documents/SOURCES.md).

## 1. Prérequis et dossier de travail

- Windows PowerShell **5.1**, Python **3.12** et Docker Desktop démarré, avec Docker Compose v2.
- Ports locaux libres : **5432** pour PostgreSQL, **8000** pour l’API, **8080** pour l’interface, **9092** pour Kafka.
- Le projet extrait ou cloné : `README.md`, `api/`, `web/`, `data/`, `scripts/` et `compose.dev.yaml` doivent être au même niveau.

Les exemples utilisent le dossier de la recette Windows : `Downloads\CampusData_local\campusdata-main`. Après un clone ou une extraction dans un autre dossier, adaptez la première commande `Set-Location` de chaque terminal pour viser la racine contenant `README.md`, `api/` et `compose.dev.yaml`. Les commandes se collent sans le préfixe `PS C:\...>` et sans recopier les réponses JSON affichées.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"
py -3.12 --version
docker compose version
```

Sur Linux/macOS, les mêmes modules fonctionnent avec `python3.12` et `.venv/bin/python`, depuis la racine du dépôt. Les instructions détaillées ci-dessous ciblent le poste Windows utilisé pour la recette.

## 2. Premier démarrage — terminal 1 : préparation puis API

**Reprise de l’installation de Mohammed :** l’ancien dossier `Downloads\campusdata-starter` contient déjà le `.env` associé au volume DB. Après avoir déposé les sources propres sur GitHub, copier ce fichier privé dans le nouveau dossier avant la commande `env` :

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"
if (-not (Test-Path .\.env)) {
    Copy-Item -LiteralPath "$env:USERPROFILE\Downloads\campusdata-starter\.env" -Destination .\.env -ErrorAction Stop
}
```

Cette commande concerne seulement la reprise de cette installation existante. Pour une nouvelle installation sans ancien volume CampusData, passer directement aux commandes suivantes. Le fichier `.env` ainsi copié reste sur le poste ; il est exclu de Git et ne doit pas être ajouté par l’envoi manuel de fichiers sur le site GitHub.


**Dossier :** racine du projet. **Variables préalables :** aucune URL à recopier dans le terminal. Le script lit `.env` sans en afficher le contenu.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --require-hashes -r .\api\requirements-dev.lock
& .\.venv\Scripts\python.exe .\scripts\campus.py env
```

`env` crée un mot de passe aléatoire dans `.env` seulement si ce fichier n’existe pas. Un fichier existant est conservé. `.env.example` reste un modèle sans secret. Le mot de passe d’un volume PostgreSQL déjà initialisé ne change pas si l’on modifie `.env` : pour reprendre l’ancienne installation, conserver son `.env` privé et son volume.

```powershell
docker compose -f compose.dev.yaml up -d --wait --wait-timeout 180 db kafka
& .\.venv\Scripts\python.exe .\scripts\campus.py init
& .\.venv\Scripts\python.exe .\scripts\campus.py api
```

Attendre `Application startup complete`, puis **laisser ce terminal ouvert**. `init` crée les tables manquantes ; il n’efface pas les mesures et ne remplace pas un outil de migration. La commande API lance Uvicorn sur `0.0.0.0:8000` afin que le proxy Docker puisse joindre le processus du poste. Depuis le navigateur du poste, utiliser `127.0.0.1`, pas `0.0.0.0`.

Compose attend les contrôles de santé de PostgreSQL et Kafka. Le premier démarrage inclut le téléchargement des images ; si le délai de 180 secondes est dépassé, lire `docker compose -f compose.dev.yaml ps` et les logs du service concerné dans le [runbook](documents/runbook.md), puis reprendre la même commande. Le volume `devpgdata` garde la base existante. Le volume distinct `devkafkadata` conserve les messages, métadonnées et offsets Kafka lors des redémarrages.

Si une commande affiche une erreur, la corriger avant d’exécuter la suivante. Pour une installation déjà préparée, ne réinstaller les dépendances que si le lock change ; relancer DB, `init` puis API suffit.

## 3. Terminal 2 : worker CSV

Ouvrir une **deuxième fenêtre PowerShell**, dans le dossier du projet. Aucune variable préalable n’est nécessaire : le lanceur relit `.env`. Le worker prend les dépôts en attente dans PostgreSQL, traite les fichiers et enregistre leurs résultats. Le flux Kafka est traité par son propre consommateur, démarré à la section 5.2.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"
& .\.venv\Scripts\python.exe .\scripts\campus.py worker
```

Laisser ce terminal ouvert. Le worker recherche les dépôts toutes les 5 secondes. Pour traiter uniquement la file existante et revenir au terminal :

```powershell
& .\.venv\Scripts\python.exe .\scripts\campus.py worker --once
```

Ne lancer qu’une de ces deux variantes pour la démonstration. Un code de sortie 0 signifie que le passage s’est terminé ; lire aussi le **rapport du dépôt**, car un fichier invalide peut avoir le statut `failed`.

## 4. Terminal 3 : interface web et contrôle

**Dossier :** racine du projet. **Préconditions :** terminaux API et worker ouverts, PostgreSQL et Kafka démarrés. Cette fenêtre reste libre après les commandes suivantes. `status` effectue six lectures HTTP et une lecture des métadonnées du broker, sans créer de topic ni modifier les données.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"
docker compose -f compose.dev.yaml up -d web
& .\.venv\Scripts\python.exe .\scripts\campus.py status
Start-Process "http://127.0.0.1:8080"
```

- **Interface :** [http://127.0.0.1:8080](http://127.0.0.1:8080).
- **Documentation API :** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
- **Santé :** `/health/live` indique que le processus répond ; `/health/ready` vérifie PostgreSQL et les trois tables.

L’interface charge ses fichiers depuis Nginx et appelle `/api/...` sur la même origine. Le navigateur ne se connecte jamais directement à PostgreSQL. Ouvrir `web/index.html` en double-cliquant dans l’Explorateur ne remplace pas le serveur web.

| Processus | Où il tourne | Connexion / configuration |
|---|---|---|
| PostgreSQL | Conteneur `compose.dev.yaml` | `127.0.0.1:5432` depuis le poste ; volume `devpgdata` |
| API | Terminal 1, Python du venv | Base de travail `campus` ; `.env` lu par le script |
| Worker | Terminal 2, même venv | Même base de travail et mêmes tables |
| Nginx web | Conteneur `compose.dev.yaml` | Poste `8080` → `host.docker.internal:8000`, via `web/dev.conf` |
| Kafka | Conteneur Apache Kafka 4.1.0, mode KRaft | `127.0.0.1:9092` depuis le poste ; volume `devkafkadata` |
| Consommateur du flux | Terminal 4, même venv | Kafka → validation partagée → PostgreSQL → validation de l’offset |
| Simulateur | Terminal 5, même venv | Produit 30 messages puis termine dans la démonstration ci-dessous |
| Tests | Processus Python séparé | Base dédiée **`campus_test`**, jamais la base de travail |

Le script reconstruit l’URL locale à partir de `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` de `.env`. Une ancienne `DATABASE_URL` définie dans le terminal ne prend donc pas le dessus. L’URL `db:5432` de `.env` est réservée à la pile conteneurisée des séances suivantes.

Pour Kafka, la priorité est **variable du terminal → valeur dans `.env` → valeur par défaut**. Ainsi, l’ancien `.env` de Mohammed fonctionne sans être réécrit. Ces quatre paramètres ne sont pas des mots de passe :

| Variable | Valeur par défaut | Rôle |
|---|---|---|
| `KAFKA_BOOTSTRAP_SERVERS` | `127.0.0.1:9092` | Adresse initiale du broker pour les processus du poste |
| `KAFKA_TOPIC` | `campus.measurements` | Flux lu par le consommateur et alimenté par le simulateur |
| `KAFKA_GROUP_ID` | `campus-stream` | Groupe dont Kafka conserve la position de lecture |
| `STREAM_DATASET_NAME` | `Flux capteurs (Kafka)` | Jeu PostgreSQL réservé au consommateur |

L’image, le nom du projet Compose et les volumes sont stables. Ne pas modifier le `CLUSTER_ID` du broker ni le mot de passe PostgreSQL pour redémarrer les mêmes données.

## 5. Démonstration S1-S2

### 5.1. Dépôt CSV, qualité et statistiques

1. Dans l’interface, créer un jeu `Salles CampusData` avec un responsable, puis le sélectionner.
2. Déposer `data/mesures-salles-2026-10-05.csv`. La réponse `202` signifie **reçu et en attente**. Attendre `Terminé` : 63 lignes acceptées.
3. Vérifier les trois salles et leurs indicateurs. Déposer le même fichier : 63 doublons, 0 nouvelle mesure, jeu toujours à 63.
4. Filtrer `A101` : 21 mesures. Les dates saisies sont dans le fuseau du navigateur ; l’API reçoit des instants UTC. Début inclus, fin exclue.
5. Créer un jeu distinct `Qualité`. Déposer `mesures-avec-erreurs.csv` : 12 lignes, 4 acceptées, 7 rejetées, 1 doublon. Lire les raisons et numéros de ligne.
6. Déposer `en-tete-invalide.csv` : statut `Échec`. La relance remet le **même fichier** en attente ; elle ne corrige pas son en-tête et doit donc échouer à nouveau après traitement.
7. Consulter le [compte rendu de recette](documents/recette.md) pour les cas de limite, suppression, indisponibilité et preuves.

| Salle | Mesures | CO₂ moyen | CO₂ min. | CO₂ max. |
|---|---:|---:|---:|---:|
| A101 | 21 | 636,1 ppm | 430 ppm | 1092 ppm |
| A102 | 21 | 735,0 ppm | 480 ppm | 1304 ppm |
| B201 | 21 | 843,4 ppm | 520 ppm | 1572 ppm |

Le fichier de référence contient des données fictives datées du 5 octobre 2026. Si la démonstration est exécutée avant cette date, la règle de rejet des dates futures s’applique. Les tests injectent un instant de référence pour vérifier cette règle de façon reproductible.

### 5.2. Flux Kafka : une démonstration isolée de 30 messages

**Préconditions :** DB initialisée, Kafka sain, API et interface accessibles. Le simulateur produit des données fictives. Pour retrouver les compteurs exacts ci-dessous à chaque démonstration, utiliser **un topic, un groupe et un nom de jeu neufs**. Le bloc suivant génère un suffixe unique et ne supprime aucun jeu existant.

**Terminal 4 — PowerShell neuf, racine du projet :** il crée explicitement le topic, puis lance le consommateur. Les variables de ce terminal sont transmises au processus Python.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"
$campusDemo = [guid]::NewGuid().ToString("N")
$env:KAFKA_BOOTSTRAP_SERVERS = "127.0.0.1:9092"
$env:KAFKA_TOPIC = "campus.measurements.$campusDemo"
$env:KAFKA_GROUP_ID = "campus-stream-$campusDemo"
$env:STREAM_DATASET_NAME = "Flux capteurs (Kafka) $campusDemo"

docker compose -f compose.dev.yaml exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server 127.0.0.1:9092 --create --if-not-exists --topic $env:KAFKA_TOPIC --partitions 3 --replication-factor 1
if ($LASTEXITCODE -ne 0) { throw "Creation du topic impossible : consulter les logs Kafka." }

Write-Host "Topic a copier dans le terminal 5 : $env:KAFKA_TOPIC"
Write-Host "Jeu a ouvrir dans l'interface : $env:STREAM_DATASET_NAME"
& .\.venv\Scripts\python.exe .\scripts\campus.py stream
```

Laisser le terminal 4 ouvert. Le consommateur crée ou retrouve son jeu et un rapport `kafka:<topic>` ; ce rapport reste `succeeded` parce qu’il représente un flux continu. Il n’entre pas dans la file `pending` des CSV. Le code SQL de validation et la contrainte d’unicité des mesures sont partagés avec les dépôts CSV.

**Terminal 5 — autre PowerShell neuf, racine du projet :** coller uniquement le nom du topic demandé, par exemple `campus.measurements.…`, puis appuyer sur Entrée. Les variables d’un terminal ne passent pas automatiquement dans une autre fenêtre ; le simulateur doit viser exactement le même topic que le consommateur.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"
$env:KAFKA_BOOTSTRAP_SERVERS = "127.0.0.1:9092"
$env:KAFKA_TOPIC = Read-Host "Coller le topic affiche dans le terminal 4"
& .\.venv\Scripts\python.exe .\scripts\campus.py simulate --count 30 --interval 1
```

Cette commande émet **30 messages, avec une seconde entre les tours des trois salles**, attend leur confirmation de livraison, puis rend la main. Le passage prend environ dix secondes une fois Kafka prêt, auxquelles peuvent s’ajouter les attentes de livraison et de consommation ; le téléchargement initial du broker est distinct. Le lanceur impose un nombre fini et un intervalle d’au moins une seconde entre les tours. L’appel avancé direct `& ..\.venv\Scripts\python.exe -m app.simulator --count 0`, à lancer depuis le dossier `api` avec les variables Kafka déjà définies dans ce terminal, est continu et s’arrête avec `Ctrl+C`.

Dans l’interface, actualiser la liste des jeux puis choisir le nom affiché au terminal 4. Cliquer sur **Actualiser les dépôts** pour lire le rapport du flux, et actualiser les statistiques. Attendre la consommation des 30 messages avant de comparer :

| Contrôle sur un topic et un jeu neufs | Résultat attendu |
|---|---:|
| Messages lus (`rows_total`) | 30 |
| Mesures acceptées (`rows_accepted`) | 24 |
| Messages rejetés (`rows_rejected`) | 3 |
| Doublons (`rows_duplicate`) | 3 |
| Mesures du jeu (`measurement_count`) | 24 |
| Détails d’erreur | 3 : `Invalid co2_ppm`, `Invalid message`, `Invalid humidity_pct` |

Les erreurs peuvent apparaître dans un ordre différent selon la lecture des partitions. Le champ `line` du rapport est le numéro cumulatif du message reçu ; les logs du consommateur indiquent la partition et l’offset, avec le topic annoncé au démarrage. Les trois répétitions sont écartées par l’unicité `(dataset_id, room, measured_at)`. Une réussite du simulateur signifie que Kafka a reçu les messages : le rapport de l’application établit leur traitement.

**Reprise et deuxième passage :** conserver le même topic, groupe et jeu pour reprendre à l’offset enregistré. Les compteurs du rapport sont cumulatifs. Relancer le simulateur produit une nouvelle série d’instants ; les compteurs ne reviennent pas à zéro. Un groupe neuf sur un topic déjà rempli relit les messages conservés. Si le jeu reste le même, les mesures déjà connues deviennent des doublons. Le consommateur valide les écritures SQL **avant** l’offset Kafka : une interruption entre ces deux opérations peut entraîner une relecture, sans ajouter deux fois la même mesure. La preuve détaillée précise les scénarios réellement exécutés.

## 6. Tests reproductibles et isolation

**Dossier :** racine du dépôt, dans un terminal libre. **Précondition :** PostgreSQL de développement démarré et dépendances de développement installées. L’API, le worker et le consommateur n’ont pas besoin de tourner pour pytest. Les tests de logique Kafka emploient des messages et clients contrôlés ; la recette avec un broker réel est consignée séparément.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"
& .\.venv\Scripts\python.exe .\scripts\campus.py test
```

Cette commande crée `campus_test` si elle n’existe pas, puis lance Ruff et pytest. **Les lignes des tables métier de `campus_test` sont effacées entre les scénarios.** Ne conserver aucune donnée utile dans cette base. La base `campus` n’est pas nettoyée par cette commande.

La garde dans `api/tests/conftest.py` refuse une URL absente, un pilote différent de `postgresql+psycopg`, ou un nom différent de `campus_test`, avant l’import de l’application. Elle vérifie aussi le nom de la base réellement connectée. Les tests s’appuient sur un vrai PostgreSQL ; SQLite ne remplace pas ses contraintes et verrous.

Pour un environnement de tests déjà provisionné (ex. laboratoire), définir une `DATABASE_URL` vers sa base **`campus_test`**, puis exécuter directement :

```powershell
& .\.venv\Scripts\python.exe -m ruff check api scripts
& .\.venv\Scripts\python.exe -m pytest -q -ra
```

La suite couvre contrats HTTP, validation, contraintes SQL, statistiques, transactions, CSV, doublons, limite de 20 détails d’erreur, relance, concurrence entre workers, suppression en cascade et indisponibilité. Les tests Kafka ajoutent les contrats du message, le générateur déterministe et la cohérence du rapport avant validation des offsets.

**Exécutions conservées :** [sortie Windows du 12 décembre](documents/preuves-s2/tests-windows-20261212-195147.txt), **126 réussis, 1 avertissement, 27,98 s**, et [rapport Linux du 11 décembre](documents/preuves-s2/validation-linux.json), également 126 réussis. La [synthèse Windows](documents/preuves-s2/validation-windows-20261214.md) accompagne le journal original. Les recettes avec un broker réel sont séparées : [Windows avec Docker Desktop](documents/preuves-s2/kafka-windows-20261214-141409.json) et [Linux natif](documents/preuves-s2/validation-kafka.json).

L’avertissement Starlette/httpx relevé provient des versions verrouillées fournies ; les tests réussissent. Les locks n’ont pas été modifiés arbitrairement pour supprimer cet avertissement.

Les deux locks contiennent les versions exactes et les empreintes SHA-256 des distributions. La dépendance ajoutée pour S2 est `confluent-kafka==2.16.1`, comme dans le kit officiel. Les versions existantes restent conservées ; les marqueurs de plateforme incluent les dépendances nécessaires sur Windows. Pour installer, utiliser les locks, et non les fichiers `.in` qui décrivent les plages de versions.

## 7. Organisation du code

| Chemin | Rôle |
|---|---|
| `api/app/models.py` | Trois tables, clés étrangères, unicité et bornes des mesures |
| `api/app/schemas.py`, `routes.py`, `services.py` | Contrat JSON, HTTP, opérations métier et transactions |
| `api/app/database.py`, `init_db.py` | Connexions, session par requête et création explicite des tables |
| `api/app/ingestion.py`, `worker.py` | Analyse CSV, prise de travail verrouillée et insertion idempotente |
| `api/app/stream.py`, `simulator.py` | Consommation Kafka transactionnelle et génération de capteurs avec anomalies contrôlées |
| `api/tests/` | Suite pytest avec isolation PostgreSQL obligatoire |
| `web/` | Interface française et configuration de son proxy |
| `scripts/campus.py` | Commandes `env`, `init`, `api`, `worker`, `stream`, `simulate`, `test`, `status` |
| `data/` | Fichiers fictifs de recette, dont un fichier de 30 lignes invalides |
| `documents/` | Architecture, décisions, recette, exploitation et preuves |
| `compose.yaml`, `k8s/`, `github-workflows/` | Supports conservés pour les séances ultérieures, non validés comme déploiements dans cette remise |

## 8. Exploitation et limites

Pour arrêter API, worker et consommateur du flux, utiliser `Ctrl+C` dans leurs terminaux. Le lanceur laisse jusqu’à 35 secondes au processus pour se fermer et confirmer ses envois ; un second `Ctrl+C` force son arrêt. Le simulateur fini se termine seul. Pour arrêter PostgreSQL, Nginx et Kafka en conservant les volumes :

```powershell
docker compose -f compose.dev.yaml stop
```

Ne pas supprimer le volume pour résoudre un simple problème de connexion. En cas de port occupé, réponse `502`, dépôt bloqué ou délai dépassé, suivre le [runbook](documents/runbook.md). Après un POST ayant expiré, lire l’historique avant de répéter : la création peut déjà être enregistrée.

L’interface suit les dépôts toutes les 2 secondes pendant deux minutes maximum, puis propose une actualisation. Un dépôt resté `running` après interruption du worker ne possède pas de reprise automatique dans cette version. L’application pédagogique ne comporte pas d’authentification ; elle est destinée à la démonstration locale décrite ici.

## 9. Accès au dépôt et attribution

Dépôt : [boutourmohammed-cloud/campusdata](https://github.com/boutourmohammed-cloud/campusdata). Le dépôt est public : le professeur peut consulter les fichiers avec ce lien, sans invitation. La publication sur GitHub conserve les sources ; le serveur local `127.0.0.1` fonctionne seulement sur le poste qui l’exécute.

Base pédagogique : [support CampusData](https://mtbinds.github.io/AIVANCITY-PROJECT/) et kit fourni pour les séances 1-2. Les modules, corrections, interface, tests et documents ont été assemblés avec assistance de ChatGPT. Les preuves Windows proviennent des exécutions communiquées par l’étudiant ; les preuves complémentaires précisent leur environnement. Les références et limites sont détaillées dans [les sources et contributions](documents/SOURCES.md) et dans les notes de source conservées.
