# Séance 3 — dockerisation de CampusData

**Responsable :** Mohammed Boutour. **Préparation :** 14 décembre 2026.

**État : préparé ; recette Docker sur Windows non encore exécutée dans cette remise.**

S1/S2 disposent de leurs [preuves Windows](preuves-s2/validation-windows-20261214.md) et de leur [recette métier](recette.md). S3 ajoute l’exécution complète dans Docker : les contrôles ci-dessous doivent produire leurs propres observations. Aucun résultat de construction, UID, persistance Compose ou rattrapage Kafka n’est considéré comme acquis avant cette exécution.

Références : [séance 3 officielle](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/03-docker/) et [recette infrastructure I01–I06 / I22](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/evaluation/recette-et-bareme/#3-recette-infrastructure-et-exploitation). Ce guide couvre la dockerisation locale ; Kubernetes, cloud et CI restent hors de cette étape.

## Préparation vérifiée hors Docker

Les vérifications suivantes ont été réalisées dans l’environnement de préparation Linux le 14 décembre 2026 :

| Contrôle | Observation | Portée |
|---|---|---|
| Configuration Compose | CLI Compose **5.8.1**, validation réelle du fichier et contrôles de sa représentation JSON réussis | Assemblage et configuration ; moteur Docker non exécuté |
| Dépendances d’exécution | Téléchargement de **19 wheels Linux** sous Python 3.12 avec `--require-hashes --only-binary=:all:` réussi ; `tzdata`, réservé à Windows par le lock, ignoré sur Linux | Disponibilité et empreintes des dépendances ; image non construite |
| Lanceur S3 | **7 tests `unittest` réussis**, contrôle Ruff réussi | Configuration, protection des volumes, conservation de la version et rapport JSON fidèle ; appels Docker simulés dans les tests |

Pour rejouer les six contrôles du lanceur sous Windows, depuis la racine S3 :

```powershell
py -3.12 -m unittest discover -s .\scripts -p test_docker_local.py -v
```

La construction des images, les sept conteneurs sur Docker Desktop et les preuves I01–I06/I22 restent à exécuter. Les commandes de recette suivantes décrivent ce travail restant.

## 1. Ce qui tourne dans Docker

Deux images applicatives sont construites : `campus-api:local` et `campus-web:local`. L’image API sert à quatre processus différents ; leur commande de démarrage détermine leur rôle.

| Service | Image | Rôle et adresse interne | Port publié sur Windows |
|---|---|---|---|
| `web` | `campus-web:local` | Nginx sert l’interface et transmet `/api/` et `/health/` à `api:8000` | **`127.0.0.1:8080`** |
| `api` | `campus-api:local` | Uvicorn sur `8000`, connexion SQL à `db:5432` | Aucun |
| `worker` | `campus-api:local` | `python -m app.worker`, traitement automatique des CSV | Aucun |
| `db` | `postgres:17-alpine` | PostgreSQL sur `5432` | Aucun |
| `kafka` | `apache/kafka:4.1.0` | Broker KRaft sur `kafka:9092` | Aucun |
| `simulator` | `campus-api:local` | `python -m app.simulator`, envoi continu des mesures | Aucun |
| `stream` | `campus-api:local` | `python -m app.stream`, Kafka → validation → PostgreSQL → confirmation de l’offset | Aucun |

Le navigateur utilise uniquement **[http://127.0.0.1:8080](http://127.0.0.1:8080)**. Depuis un conteneur, `localhost` désigne ce conteneur : les connexions aux autres services utilisent `db`, `api` et `kafka`. Un affichage `8000/tcp` sans flèche dans `compose ps` est une déclaration de l’image, pas un port publié. Worker, simulateur et consommateur héritent de cette déclaration sans lancer de serveur HTTP.

L’API utilise l’UID/GID `10001:10001`. Sa version est le **SHA complet des sources**, transmis au build et écrit dans `/app/app/VERSION`. `/api/version` et la version de l’interface doivent correspondre à ce SHA. Une image reconstruite avec du nouveau code doit recevoir la version de ces sources ; définir seulement une variable après le build ne modifie pas le fichier embarqué. Les dépendances proviennent du lock ; les contextes et les copies excluent les secrets. Ces points sont à vérifier conformément aux [tâches 1 à 5 de S3](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/03-docker/#tache-1).

## 2. Données de développement et données S3

| Environnement | Projet Compose | Volumes déclarés | Effet du passage à S3 |
|---|---|---|---|
| Développement S1/S2 | `campusdata-dev` | `devpgdata`, `devkafkadata` | Conteneurs arrêtés, volumes conservés |
| Pile complète S3 | `campusdata` | `pgdata`, `kafkadata` | Volumes distincts pour PostgreSQL et Kafka |

**La base S3 peut être vide au premier lancement.** Les jeux S1/S2 restent dans l’ancien volume ; ils ne sont pas automatiquement copiés. Le jeu du flux apparaît quand le consommateur reçoit ses premiers messages. Cette séparation est celle du [parcours officiel de lancement](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/03-docker/#tache-4).

Conserver le `.env` privé déjà associé à l’installation : ne pas régénérer son mot de passe pour réutiliser un volume existant. Les identifiants PostgreSQL sont lus par le lanceur, qui prépare l’adresse interne adaptée à S3 sans afficher les secrets. Les anciennes variables de connexion de l’API locale ne doivent pas transformer la connexion conteneurisée en `127.0.0.1:5432`.

Le lanceur accepte le format simple du fichier généré pour ce projet : une affectation `CLE=valeur` par ligne, avec des guillemets simples ou doubles facultatifs autour de la valeur. Placer les commentaires sur leur propre ligne ; ne pas ajouter de commentaire à la fin d’une affectation ni utiliser d’expansion de variables dans les trois valeurs PostgreSQL.

Les arrêts décrits ici conservent les volumes. **Ne pas utiliser `down -v`, supprimer les volumes ou lancer un nettoyage de volumes pendant cette recette.** Le test de persistance utilise précisément `down` sans suppression des données.

## 3. Premier lancement sous Windows

**Préconditions :** Docker Desktop démarré en mode conteneurs Linux, Compose v2 disponible, Python 3.12 installé, sources S3 et `.env` privé dans le même dossier de projet. Le lanceur utilise la bibliothèque standard de Python ; les dépendances applicatives sont installées dans l’image.

Dans les anciens terminaux Python S1/S2, terminer l’API, le worker et le consommateur avec **`Ctrl+C`** ; arrêter aussi un éventuel simulateur encore actif. Fermer seulement la fenêtre du navigateur n’arrête pas ces processus. Le lanceur s’occupe de l’arrêt des conteneurs de développement après la construction des images.

L’installateur place les sources S3 dans `Downloads\CampusData_Docker\campusdata-s3`, distinct du dossier S1/S2 `CampusData_local`, qui reste conservé. Ouvrir PowerShell **5.1** à la racine contenant `README.md`, `compose.yaml` et `scripts/`. Adapter la première ligne si le projet est installé ailleurs :

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_Docker\campusdata-s3"
py -3.12 .\scripts\docker_local.py up
if ($LASTEXITCODE -ne 0) { throw "Demarrage S3 interrompu : lire le message precedent." }
Start-Process "http://127.0.0.1:8080"
```

La commande `up` résout la version à partir du dépôt Git ou du fichier `.source-commit` écrit par l’installateur pour l’archive. Si cette information manque, fournir le SHA complet des sources avec l’option `up --version` ; ne pas inventer une version pour contourner ce contrôle.

Cette version est une déclaration de provenance, pas un contrôle automatique de chaque fichier. L’installateur télécharge une archive liée à un commit précis. Dans un clone modifié, enregistrer les changements dans Git avant le build de livraison ; dans une archive modifiée, ne pas présenter le SHA initial comme celui de ces nouvelles sources. Pour une archive, un SHA fourni explicitement à `up --version` est conservé dans `.source-commit` pour les commandes suivantes.

Le lancement construit les deux images **avant d’arrêter `campusdata-dev`**, conserve ses volumes, démarre PostgreSQL et Kafka, attend leur disponibilité, initialise les tables explicitement puis démarre la pile. L’initialisation crée les tables manquantes ; elle ne réinitialise pas une base existante. Une API prête doit pouvoir lire les trois tables, même vides.

À observer avant de poursuivre : sept services actifs ; DB, API et Kafka sains ; readiness à 200 ; interface accessible ; version SHA cohérente ; CSV traité par le worker sans intervention ; jeu `Flux capteurs (Kafka)` alimenté. Une erreur de téléchargement ou de build n’est pas une preuve d’exécution Docker réussie.

`up` effectue déjà le contrôle `status` et enregistre son observation dans `proofs/s3-demarrage-<date>.json`. Chaque appel ultérieur à `status` produit aussi son fichier daté ; conserver les fichiers `proofs/s3-demarrage-*.json`. Ce rapport décrit uniquement l’état observé à cet instant ; les preuves de persistance, panne DB et rattrapage Kafka restent à produire séparément.

### Commandes quotidiennes

Le sous-ordre `compose` sélectionne le projet **S3 `campusdata`**, son fichier et sa configuration. Utiliser ce même lanceur pour éviter de cibler par erreur `campusdata-dev` ou de réutiliser une ancienne URL SQL du terminal.

```powershell
py -3.12 .\scripts\docker_local.py status
py -3.12 .\scripts\docker_local.py compose ps
py -3.12 .\scripts\docker_local.py compose logs --tail 30 api worker stream
```

Pour arrêter la pile en gardant conteneurs et volumes :

```powershell
py -3.12 .\scripts\docker_local.py compose stop
```

Pour reprendre la pile avec ses données et attendre les contrôles de santé, sans reconstruire les images :

```powershell
py -3.12 .\scripts\docker_local.py compose up -d --wait --wait-timeout 180
if ($LASTEXITCODE -ne 0) { throw "Reprise incomplete : consulter les logs." }
py -3.12 .\scripts\docker_local.py status
```

Après modification du code ou des fichiers web, relancer `up` avec la version correspondante pour reconstruire les images. Pour la preuve de persistance ou de reprise DB, utiliser les commandes ciblées ci-dessous : ces contrôles ne doivent pas dépendre d’une reconstruction ni d’une réinitialisation.

## 4. Critères S3 et preuves à produire

Le domaine **Docker et Compose vaut 15 points** : images/contexte 4 ; assemblage/configuration, Kafka compris, 4 ; persistance 4 ; non-root/probes 3. Source : [barème officiel](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/evaluation/recette-et-bareme/#6-bareme-sur-100-points).

| Critère | Résultat attendu | État au moment de la préparation |
|---|---|---|
| I01 | UID API non root, prévu `10001` | Non exécuté sur Windows |
| I02 | Seul web publié ; secrets exclus du contexte de build | Non exécuté sur Windows |
| I03 | Sept services opérationnels ; schéma initialisé ; worker traite un dépôt automatiquement | Non exécuté sur Windows |
| I04 | Après `down` / `up` : même UUID, 63 mesures, mêmes indicateurs ; second dépôt 0 acceptée et 63 doublons | Non exécuté sur Windows |
| I05 | DB arrêtée : live 200, ready 503, erreur métier contrôlée, erreur du worker journalisée | Non exécuté sur Windows |
| I06 | DB rétablie : nouvelle ingestion traitée sans rebuild, réinitialisation ni relance manuelle du worker | Non exécuté sur Windows |
| I22 | Stream arrêté 30 s : lag positif ; après reprise : lag nul et mesures de l’arrêt présentes | Non exécuté sur Windows |

Fichiers demandés par la séance : **`proofs/s3-persistance.txt`**, **`proofs/s3-panne-db.txt`**, **`proofs/s3-flux.txt`**. Le fichier complémentaire `proofs/s3-images-reseau.txt` peut regrouper UID, taille, version et ports. Ces fichiers sont créés par les manipulations suivantes, pas préremplis avec des résultats attendus.

Pour chaque critère, noter commit/version, environnement, préconditions, action, résultat attendu, observation et statut `validé`, `échoué`, `non exécuté` ou `non applicable` justifié. Ajouter ensuite ces observations à une section S3 de la recette, en conservant les résultats S1/S2. Une commande seule ne prouve pas son résultat : voir le [principe officiel de validation](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/evaluation/recette-et-bareme/#1-principe-de-validation).

## 5. Préparer la fenêtre de recette

Effectuer les sections 5 à 9 dans **la même fenêtre PowerShell**, depuis la racine du projet, avec S3 démarrée. Les fonctions ci-dessous n’installent rien : elles appellent le lanceur, lisent HTTP et attendent une réponse observable. Un code de sortie natif non nul provoque une erreur explicite.

```powershell
New-Item -ItemType Directory -Force -Path .\proofs -ErrorAction Stop | Out-Null
$campusUrl = "http://127.0.0.1:8080"

function Invoke-CampusCompose {
    & py -3.12 .\scripts\docker_local.py compose @args
    if ($LASTEXITCODE -ne 0) { throw "Commande Compose en echec : code $LASTEXITCODE." }
}

function Get-CampusHttpStatus([string]$Path) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri "$campusUrl$Path" -TimeoutSec 15 -ErrorAction Stop
        return [int]$response.StatusCode
    } catch {
        if ($null -eq $_.Exception.Response) { throw }
        return [int]$_.Exception.Response.StatusCode
    }
}

function Wait-CampusReady {
    $deadline = (Get-Date).AddSeconds(180)
    do {
        try {
            if ((Get-CampusHttpStatus "/health/ready") -eq 200) { return }
        } catch { }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $deadline)
    throw "Readiness toujours indisponible apres 180 secondes : consulter les logs."
}

function Wait-CampusIngestion([string]$Identifier) {
    $deadline = (Get-Date).AddSeconds(120)
    do {
        $report = Invoke-RestMethod -Uri "$campusUrl/api/ingestions/$Identifier" -TimeoutSec 15 -ErrorAction Stop
        if ($report.status -in @("succeeded", "failed")) { return $report }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $deadline)
    throw "Depot non termine apres 120 secondes : consulter son rapport et les logs worker."
}

Wait-CampusReady
$campusVersion = Invoke-RestMethod -Uri "$campusUrl/api/version" -TimeoutSec 15 -ErrorAction Stop
$campusContext = @(
    "Date UTC : $([DateTime]::UtcNow.ToString('o'))",
    "Environnement : Windows / Docker Desktop / Compose campusdata",
    "Version API observee : $($campusVersion.version)"
)
$campusContext
```

Les noms de base et d’utilisateur utilisés par les commandes SQL suivantes sont ceux du socle : **`campus`**. Si l’installation a volontairement changé ces noms, adapter `psql -U campus -d campus` aux valeurs connues sans publier le mot de passe. Ne pas recopier une sortie complète de `.env`, `env` ou `compose config` dans les preuves.

## 6. Images, réseau et premier dépôt — I01 à I03

```powershell
$campusContext | Tee-Object -FilePath .\proofs\s3-images-reseau.txt
Invoke-CampusCompose ps --format "{{.Service}} {{.Ports}}" | Tee-Object -FilePath .\proofs\s3-images-reseau.txt -Append
Invoke-CampusCompose exec -T api id | Tee-Object -FilePath .\proofs\s3-images-reseau.txt -Append
Invoke-CampusCompose exec -T api python -c "import socket; print(socket.gethostbyname('db'))" | Tee-Object -FilePath .\proofs\s3-images-reseau.txt -Append
$campusVersion | ConvertTo-Json | Tee-Object -FilePath .\proofs\s3-images-reseau.txt -Append
docker image ls campus-api:local | Tee-Object -FilePath .\proofs\s3-images-reseau.txt -Append
docker image ls campus-web:local | Tee-Object -FilePath .\proofs\s3-images-reseau.txt -Append
```

Vérifier la seule publication de web, l’UID `10001`, la résolution de `db` et le SHA affiché aussi dans l’interface. Relire les Dockerfiles et les exclusions du contexte pour I02. Un port déclaré sans publication ne donne pas accès au service depuis Windows.

Le bloc suivant crée un **nouveau jeu témoin**, dépose le fichier de référence puis attend le worker. Le nom comporte l’heure pour ne pas réutiliser un jeu déjà rempli. Les données existantes restent intactes.

```powershell
$campusName = "Temoin S3 " + (Get-Date -Format "yyyyMMdd-HHmmss")
$campusBody = @{ name = $campusName } | ConvertTo-Json
$campusDataset = Invoke-RestMethod -Method Post -Uri "$campusUrl/api/datasets" -ContentType "application/json" -Body $campusBody -TimeoutSec 15 -ErrorAction Stop
$campusWitness = [Guid]$campusDataset.id
$campusUpload = Invoke-RestMethod -Method Post -Uri "$campusUrl/api/datasets/$campusWitness/ingestions?filename=ref.csv" -ContentType "text/csv" -InFile .\data\mesures-salles-2026-10-05.csv -TimeoutSec 15 -ErrorAction Stop
$campusReport = Wait-CampusIngestion $campusUpload.id
$campusContext | Tee-Object -FilePath .\proofs\s3-persistance.txt
$campusReport | ConvertTo-Json -Depth 10 | Tee-Object -FilePath .\proofs\s3-persistance.txt -Append
if ($campusReport.status -ne "succeeded" -or $campusReport.rows_accepted -ne 63 -or $campusReport.rows_rejected -ne 0 -or $campusReport.rows_duplicate -ne 0) {
    throw "Premier depot non conforme : conserver le rapport et corriger avant le redemarrage."
}
Invoke-CampusCompose logs --tail 20 worker | Tee-Object -FilePath .\proofs\s3-persistance.txt -Append
```

Ouvrir ce jeu dans l’interface et lire son rapport ainsi que ses trois salles. Le dépôt doit avoir été pris en charge par le **service worker déjà lancé**, sans commande `worker --once`. Vérifier aussi que le jeu du flux Kafka reçoit de nouvelles mesures ; ses compteurs sont cumulatifs et ne restent pas fixés à 30/24/3/3.

## 7. Persistance et second dépôt — I04

La recette officielle exige le même identifiant, 63 mesures **et les mêmes indicateurs**, puis un redépôt sans nouvelle mesure. La somme de contrôle du témoin de référence est **46 504**. Les commandes gardent le témoin et ses valeurs dans la fenêtre PowerShell.

```powershell
$campusBefore = Invoke-RestMethod -Uri "$campusUrl/api/datasets/$campusWitness" -TimeoutSec 15 -ErrorAction Stop
$campusStatsBefore = Invoke-RestMethod -Uri "$campusUrl/api/datasets/$campusWitness/stats" -TimeoutSec 15 -ErrorAction Stop
[ordered]@{ phase = "AVANT"; dataset = $campusBefore; stats = $campusStatsBefore } | ConvertTo-Json -Depth 12 | Tee-Object -FilePath .\proofs\s3-persistance.txt -Append
$campusSql = "SELECT dataset_id, count(*) AS mesures, sum(co2_ppm) AS somme_co2 FROM measurements WHERE dataset_id = '$campusWitness' GROUP BY dataset_id;"
Invoke-CampusCompose exec -T db psql -U campus -d campus -v ON_ERROR_STOP=1 -c $campusSql | Tee-Object -FilePath .\proofs\s3-persistance.txt -Append

Invoke-CampusCompose down
Invoke-CampusCompose up -d --wait --wait-timeout 180
Wait-CampusReady

$campusAfter = Invoke-RestMethod -Uri "$campusUrl/api/datasets/$campusWitness" -TimeoutSec 15 -ErrorAction Stop
$campusStatsAfter = Invoke-RestMethod -Uri "$campusUrl/api/datasets/$campusWitness/stats" -TimeoutSec 15 -ErrorAction Stop
[ordered]@{ phase = "APRES"; dataset = $campusAfter; stats = $campusStatsAfter } | ConvertTo-Json -Depth 12 | Tee-Object -FilePath .\proofs\s3-persistance.txt -Append
Invoke-CampusCompose exec -T db psql -U campus -d campus -v ON_ERROR_STOP=1 -c $campusSql | Tee-Object -FilePath .\proofs\s3-persistance.txt -Append

if ($campusAfter.id -ne $campusBefore.id -or $campusAfter.measurement_count -ne 63) {
    throw "Persistance non conforme : UUID ou nombre de mesures different."
}
if (($campusStatsBefore | ConvertTo-Json -Depth 12 -Compress) -ne ($campusStatsAfter | ConvertTo-Json -Depth 12 -Compress)) {
    throw "Les indicateurs du temoin ont change."
}

$campusDuplicate = Invoke-RestMethod -Method Post -Uri "$campusUrl/api/datasets/$campusWitness/ingestions?filename=ref.csv" -ContentType "text/csv" -InFile .\data\mesures-salles-2026-10-05.csv -TimeoutSec 15 -ErrorAction Stop
$campusDuplicateReport = Wait-CampusIngestion $campusDuplicate.id
$campusDuplicateReport | ConvertTo-Json -Depth 10 | Tee-Object -FilePath .\proofs\s3-persistance.txt -Append
$campusFinalWitness = Invoke-RestMethod -Uri "$campusUrl/api/datasets/$campusWitness" -TimeoutSec 15 -ErrorAction Stop
$campusFinalWitness | ConvertTo-Json | Tee-Object -FilePath .\proofs\s3-persistance.txt -Append
if ($campusDuplicateReport.status -ne "succeeded" -or $campusDuplicateReport.rows_accepted -ne 0 -or $campusDuplicateReport.rows_rejected -ne 0 -or $campusDuplicateReport.rows_duplicate -ne 63 -or $campusFinalWitness.measurement_count -ne 63) {
    throw "Redepot non conforme : lire le rapport conserve."
}
```

Comparer également les deux sorties SQL : **63 / 46504**. L’absence d’erreur dans le terminal ne dispense pas de lire les résultats. Le flux Kafka, indépendant du jeu témoin, continue à croître ; son volume conserve ses messages et offsets.

## 8. Panne PostgreSQL et reprise — I05 et I06

Cette manipulation arrête seulement la DB **S3**. Le bloc `finally` demande son redémarrage même si une lecture HTTP échoue. Si la fenêtre PowerShell est fermée pendant la panne, rétablir d’abord la DB avec `py -3.12 .\scripts\docker_local.py compose start db`.

```powershell
$campusContext | Tee-Object -FilePath .\proofs\s3-panne-db.txt
try {
    Invoke-CampusCompose stop db
    Start-Sleep -Seconds 6
    $campusLive = Get-CampusHttpStatus "/health/live"
    $campusReady = Get-CampusHttpStatus "/health/ready"
    $campusBusiness = Get-CampusHttpStatus "/api/datasets"
    @("Date panne UTC : $([DateTime]::UtcNow.ToString('o'))", "live : $campusLive", "ready : $campusReady", "metier : $campusBusiness") | Tee-Object -FilePath .\proofs\s3-panne-db.txt -Append
    Invoke-CampusCompose logs --tail 20 worker stream 2>&1 | Tee-Object -FilePath .\proofs\s3-panne-db.txt -Append
} finally {
    Invoke-CampusCompose start db
}
Wait-CampusReady
"ready apres reprise : $(Get-CampusHttpStatus '/health/ready')" | Tee-Object -FilePath .\proofs\s3-panne-db.txt -Append
if ($campusLive -ne 200 -or $campusReady -ne 503 -or $campusBusiness -ne 503) {
    throw "Codes pendant la panne non conformes : examiner la preuve avant de valider I05."
}

$campusQualityName = "Qualite S3 " + (Get-Date -Format "yyyyMMdd-HHmmss")
$campusQualityBody = @{ name = $campusQualityName } | ConvertTo-Json
$campusQuality = Invoke-RestMethod -Method Post -Uri "$campusUrl/api/datasets" -ContentType "application/json" -Body $campusQualityBody -TimeoutSec 15 -ErrorAction Stop
$campusQualityId = [Guid]$campusQuality.id
$campusQualityUpload = Invoke-RestMethod -Method Post -Uri "$campusUrl/api/datasets/$campusQualityId/ingestions?filename=erreurs.csv" -ContentType "text/csv" -InFile .\data\mesures-avec-erreurs.csv -TimeoutSec 15 -ErrorAction Stop
$campusQualityReport = Wait-CampusIngestion $campusQualityUpload.id
$campusQualityReport | ConvertTo-Json -Depth 10 | Tee-Object -FilePath .\proofs\s3-panne-db.txt -Append
if ($campusQualityReport.status -ne "succeeded" -or $campusQualityReport.rows_accepted -ne 4 -or $campusQualityReport.rows_rejected -ne 7 -or $campusQualityReport.rows_duplicate -ne 1) {
    throw "Depot apres reprise non conforme : lire le rapport et les logs."
}
```

Contrôler l’erreur explicite du worker pendant la panne, puis sa reprise autonome. Le consommateur doit conserver les messages non validés et reprendre après la reconnexion SQL. **Une réponse Nginx 502 n’est pas la réponse readiness 503 attendue de l’API.** Aucun build, `init_db` ou redémarrage du worker ne doit être nécessaire pour réussir I06.

## 9. Arrêt du consommateur Kafka — I22

Laisser **simulator et Kafka actifs**. Le test arrête uniquement `stream`, relève le retard de son groupe, puis le relance. Le groupe de cette pile est `campus-stream`, le topic `campus.measurements` et le jeu `Flux capteurs (Kafka)`.

```powershell
$campusContext | Tee-Object -FilePath .\proofs\s3-flux.txt
$campusDatasets = Invoke-RestMethod -Uri "$campusUrl/api/datasets" -TimeoutSec 15 -ErrorAction Stop
$campusFlows = @($campusDatasets | Where-Object { $_.name -eq "Flux capteurs (Kafka)" })
if ($campusFlows.Count -ne 1) { throw "Jeu du flux absent : verifier simulator et stream avant le test." }
$campusFlowId = [Guid]$campusFlows[0].id

try {
    Invoke-CampusCompose stop stream
    $campusPauseUtc = [DateTime]::UtcNow.ToString('o')
    $campusFlowBefore = Invoke-RestMethod -Uri "$campusUrl/api/datasets/$campusFlowId" -TimeoutSec 15 -ErrorAction Stop
    "== CONSOMMATEUR ARRETE : $campusPauseUtc" | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
    $campusFlowBefore | ConvertTo-Json | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
    Start-Sleep -Seconds 30
    Invoke-CampusCompose exec -T kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group campus-stream 2>&1 | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
    Invoke-CampusCompose logs --since 40s simulator 2>&1 | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
    $campusResumeUtc = [DateTime]::UtcNow.ToString('o')
} finally {
    Invoke-CampusCompose start stream
}

Start-Sleep -Seconds 10
"== CONSOMMATEUR RELANCE : $campusResumeUtc" | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
Invoke-CampusCompose exec -T kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group campus-stream 2>&1 | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
Invoke-CampusCompose logs --since 30s stream 2>&1 | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
$campusFlowAfter = Invoke-RestMethod -Uri "$campusUrl/api/datasets/$campusFlowId" -TimeoutSec 15 -ErrorAction Stop
$campusFlowAfter | ConvertTo-Json | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
$campusFlowSql = "SELECT room, measured_at, co2_ppm FROM measurements WHERE dataset_id = '$campusFlowId' AND measured_at >= '$campusPauseUtc'::timestamptz AND measured_at < '$campusResumeUtc'::timestamptz ORDER BY measured_at, room;"
Invoke-CampusCompose exec -T db psql -U campus -d campus -v ON_ERROR_STOP=1 -c $campusFlowSql | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
```

Lire les observations avant de marquer I22 validé :

- Pendant l’arrêt, le groupe n’a plus de membre actif et **au moins une partition présente un lag positif** ; les logs du simulateur montrent qu’il a continué à publier.
- Après la reprise, le lag doit être **0 sur chaque partition contenant des messages**. Si un retard subsiste, attendre et relever de nouveau la description du groupe ; ne pas transformer une attente en succès présumé.
- Une partition vide peut afficher `-` pour l’offset/lag et `0` pour la fin du journal : le [support officiel](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/03-docker/#tache-7b) prévoit ce cas.
- Lire le rapport et les mesures du jeu : les données produites pendant l’arrêt doivent être présentes après rattrapage. La requête SQL relève les instants de mesure du créneau ; les comparer aux logs du simulateur. Si les horodatages du simulateur décalent ce créneau, examiner ses instants réels avant de conclure. Une hausse du compteur ou un lag nul seuls ne remplacent pas cette vérification.
- Les anomalies et doublons volontaires n’ajoutent pas de mesures : la hausse du nombre de mesures n’est donc pas nécessairement égale au nombre de messages accumulés.

Pour refaire uniquement la lecture du lag :

```powershell
Invoke-CampusCompose exec -T kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group campus-stream 2>&1 | Tee-Object -FilePath .\proofs\s3-flux.txt -Append
```

## 10. Clôturer S3

Avant de déclarer S3 réalisée, relire les preuves des sept critères, compléter leur statut et conserver les résultats observés, même en cas d’échec. Mettre à jour la recette et identifier le commit testé ainsi que celui de la livraison documentaire s’ils diffèrent.

Vérifier enfin qu’une modification de texte dans l’interface apparaît après reconstruction de l’image web, et qu’une autre personne peut lancer le projet à partir des instructions. Les sources et le README ne contiennent ni `.env`, ni mot de passe, ni sortie révélant les secrets. Le commit S3 doit relier les changements livrés aux observations conservées.

**À ce stade documentaire, I01–I06 et I22 restent non exécutés sur Windows.** La prochaine étape est l’exécution du lancement et de cette recette sur Docker Desktop ; aucune preuve S1/S2 n’est renommée en preuve S3.
