# CampusData — séances 1 et 2

Projet de **Mohammed Boutour** : dépôt de fichiers CSV de mesures de salles, contrôle de leur qualité et statistiques de CO₂, température et humidité.

**Périmètre de cette remise : S1 et S2.** L’application comprend une API FastAPI, PostgreSQL, un worker de traitement et une interface web en français. Les fichiers de la pile Compose complète, Kubernetes et CI sont conservés comme supports des séances suivantes ; ils ne constituent pas des déploiements réalisés.

## État vérifié

| Vérification | Résultat et provenance |
|---|---|
| PostgreSQL et tables | Trois tables et leurs contraintes observées sur le poste Windows le 26 novembre 2026 |
| Fichier de référence | 63 mesures ; second dépôt : 0 nouvelle mesure, 63 doublons, total inchangé |
| Qualité | Fichier mixte : 4 acceptées, 7 rejetées, 1 doublon ; mauvais en-tête : échec explicite |
| Tests métier livrés | **90 tests réussis** sur PostgreSQL 17.12 et Python 3.12.16, en environnement Linux isolé le 11 décembre 2026 |
| Interface | Parcours navigateur vérifiés ; détails et limites dans la [preuve interface](documents/preuves-s2/validation-interface.json) |
| Analyse statique | Ruff valide le code et les tests ; contrôle syntaxique JavaScript réussi |

Les [preuves Windows originales](documents/preuves-s2/) sont conservées. Les vérifications complémentaires Linux et navigateur sont identifiées séparément. Le délai d’attente rencontré sur le poste Windows lors du dernier essai de relance n’est pas présenté comme un succès : le scénario passe dans les tests isolés, sans diagnostic certain de l’incident initial.

## 1. Prérequis et dossier de travail

- Windows PowerShell **5.1**, Python **3.12** et Docker Desktop démarré, avec Docker Compose v2.
- Ports locaux libres : **5432** pour PostgreSQL, **8000** pour l’API, **8080** pour l’interface.
- Le projet extrait ou cloné : `README.md`, `api/`, `web/`, `data/`, `scripts/` et `compose.dev.yaml` doivent être au même niveau.

Les exemples supposent une extraction dans `Downloads\CampusData_S1_S2_GitHub`. Si le dossier s’appelle `campusdata` ou `campusdata-starter`, adaptez uniquement la première commande `Set-Location` de chaque terminal. Les commandes se collent sans le préfixe `PS C:\...>` et sans recopier les réponses JSON affichées.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_S1_S2_GitHub"
py -3.12 --version
docker compose version
```

Sur Linux/macOS, les mêmes modules fonctionnent avec `python3.12` et `.venv/bin/python`, depuis la racine du dépôt. Les instructions détaillées ci-dessous ciblent le poste Windows utilisé pour la recette.

## 2. Premier démarrage — terminal 1 : préparation puis API

**Reprise de l’installation de Mohammed :** l’ancien dossier `Downloads\campusdata-starter` contient déjà le `.env` associé au volume DB. Après avoir déposé les sources propres sur GitHub, copier ce fichier privé dans le nouveau dossier avant la commande `env` :

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_S1_S2_GitHub"
if (-not (Test-Path .\.env)) {
    Copy-Item -LiteralPath "$env:USERPROFILE\Downloads\campusdata-starter\.env" -Destination .\.env -ErrorAction Stop
}
```

Cette commande concerne seulement la reprise de cette installation existante. Pour une nouvelle installation sans ancien volume CampusData, passer directement aux commandes suivantes. Le fichier `.env` ainsi copié reste sur le poste ; il est exclu de Git et ne doit pas être ajouté par l’envoi manuel de fichiers sur le site GitHub.


**Dossier :** racine du projet. **Variables préalables :** aucune URL à recopier dans le terminal. Le script lit `.env` sans en afficher le contenu.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_S1_S2_GitHub"
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r .\api\requirements-dev.lock
& .\.venv\Scripts\python.exe .\scripts\campus.py env
```

`env` crée un mot de passe aléatoire dans `.env` seulement si ce fichier n’existe pas. Un fichier existant est conservé. `.env.example` reste un modèle sans secret. Le mot de passe d’un volume PostgreSQL déjà initialisé ne change pas si l’on modifie `.env` : pour reprendre l’ancienne installation, conserver son `.env` privé et son volume.

```powershell
docker compose -f compose.dev.yaml up -d --wait db
& .\.venv\Scripts\python.exe .\scripts\campus.py init
& .\.venv\Scripts\python.exe .\scripts\campus.py api
```

Attendre `Application startup complete`, puis **laisser ce terminal ouvert**. `init` crée les tables manquantes ; il n’efface pas les mesures et ne remplace pas un outil de migration. La commande API lance Uvicorn sur `0.0.0.0:8000` afin que le proxy Docker puisse joindre le processus du poste. Depuis le navigateur du poste, utiliser `127.0.0.1`, pas `0.0.0.0`.

Si une commande affiche une erreur, la corriger avant d’exécuter la suivante. Pour une installation déjà préparée, ne réinstaller les dépendances que si le lock change ; relancer DB, `init` puis API suffit.

## 3. Terminal 2 : worker

Ouvrir une **deuxième fenêtre PowerShell**. Le worker prend les dépôts en attente dans PostgreSQL, traite les fichiers et enregistre leurs résultats.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_S1_S2_GitHub"
& .\.venv\Scripts\python.exe .\scripts\campus.py worker
```

Laisser ce terminal ouvert. Le worker recherche les dépôts toutes les 5 secondes. Pour traiter uniquement la file existante et revenir au terminal :

```powershell
& .\.venv\Scripts\python.exe .\scripts\campus.py worker --once
```

Ne lancer qu’une de ces deux variantes pour la démonstration. Un code de sortie 0 signifie que le passage s’est terminé ; lire aussi le **rapport du dépôt**, car un fichier invalide peut avoir le statut `failed`.

## 4. Terminal 3 : interface web et contrôle

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_S1_S2_GitHub"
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
| Tests | Processus Python séparé | Base dédiée **`campus_test`**, jamais la base de travail |

Le script reconstruit l’URL locale à partir de `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` de `.env`. Une ancienne `DATABASE_URL` définie dans le terminal ne prend donc pas le dessus. L’URL `db:5432` de `.env` est réservée à la pile conteneurisée des séances suivantes.

## 5. Démonstration S1-S2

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

## 6. Tests reproductibles et isolation

**Dossier :** racine du dépôt, dans un terminal libre. **Précondition :** PostgreSQL de développement démarré et dépendances de développement installées. L’API et le worker n’ont pas besoin de tourner pour pytest.

```powershell
Set-Location "$env:USERPROFILE\Downloads\CampusData_S1_S2_GitHub"
& .\.venv\Scripts\python.exe .\scripts\campus.py test
```

Cette commande crée `campus_test` si elle n’existe pas, puis lance Ruff et pytest. **Les lignes des tables métier de `campus_test` sont effacées entre les scénarios.** Ne conserver aucune donnée utile dans cette base. La base `campus` n’est pas nettoyée par cette commande.

La garde dans `api/tests/conftest.py` refuse une URL absente, un pilote différent de `postgresql+psycopg`, ou un nom différent de `campus_test`, avant l’import de l’application. Elle vérifie aussi le nom de la base réellement connectée. Les tests s’appuient sur un vrai PostgreSQL ; SQLite ne remplace pas ses contraintes et verrous.

Pour un environnement de tests déjà provisionné (ex. laboratoire), définir une `DATABASE_URL` vers sa base **`campus_test`**, puis exécuter directement :

```powershell
& .\.venv\Scripts\python.exe -m ruff check api scripts
& .\.venv\Scripts\python.exe -m pytest -q -ra
```

La suite couvre contrats HTTP, validation, contraintes SQL, statistiques, transactions, CSV, doublons, limite de 20 détails d’erreur, relance, concurrence entre workers, suppression en cascade et indisponibilité. [Résultat réel](documents/preuves-s2/validation-linux.json) · [Sortie pytest](documents/preuves-s2/pytest-linux.txt).

L’avertissement Starlette/httpx relevé provient des versions verrouillées fournies ; les tests réussissent. Les locks n’ont pas été modifiés arbitrairement pour supprimer cet avertissement.

## 7. Organisation du code

| Chemin | Rôle |
|---|---|
| `api/app/models.py` | Trois tables, clés étrangères, unicité et bornes des mesures |
| `api/app/schemas.py`, `routes.py`, `services.py` | Contrat JSON, HTTP, opérations métier et transactions |
| `api/app/database.py`, `init_db.py` | Connexions, session par requête et création explicite des tables |
| `api/app/ingestion.py`, `worker.py` | Analyse CSV, prise de travail verrouillée et insertion idempotente |
| `api/tests/` | Suite pytest avec isolation PostgreSQL obligatoire |
| `web/` | Interface française et configuration de son proxy |
| `scripts/campus.py` | Commandes de préparation, API, worker, tests et diagnostic local |
| `data/` | Fichiers fictifs de recette, dont un fichier de 30 lignes invalides |
| `documents/` | Architecture, décisions, recette, exploitation et preuves |
| `compose.yaml`, `k8s/`, `github-workflows/` | Supports conservés pour les séances ultérieures, non validés comme déploiements dans cette remise |

## 8. Exploitation et limites

Pour arrêter API et worker, utiliser `Ctrl+C` dans leurs terminaux. Pour arrêter PostgreSQL et Nginx en conservant le volume :

```powershell
docker compose -f compose.dev.yaml stop
```

Ne pas supprimer le volume pour résoudre un simple problème de connexion. En cas de port occupé, réponse `502`, dépôt bloqué ou délai dépassé, suivre le [runbook](documents/runbook.md). Après un POST ayant expiré, lire l’historique avant de répéter : la création peut déjà être enregistrée.

L’interface suit les dépôts toutes les 2 secondes pendant deux minutes maximum, puis propose une actualisation. Un dépôt resté `running` après interruption du worker ne possède pas de reprise automatique dans cette version. L’application pédagogique ne comporte pas d’authentification ; elle est destinée à la démonstration locale décrite ici.

## 9. Accès au dépôt et attribution

Dépôt : [boutourmohammed-cloud/campusdata](https://github.com/boutourmohammed-cloud/campusdata). Le dépôt est public : le professeur peut consulter les fichiers avec ce lien, sans invitation. La publication sur GitHub conserve les sources ; le serveur local `127.0.0.1` fonctionne seulement sur le poste qui l’exécute.

Base pédagogique : [support CampusData](https://mtbinds.github.io/AIVANCITY-PROJECT/) et kit fourni pour les séances 1-2. Les modules, corrections, interface, tests et documents ont été assemblés avec assistance de ChatGPT. Les preuves Windows proviennent des exécutions communiquées par l’étudiant ; les preuves complémentaires précisent leur environnement. Les références et limites sont détaillées dans [les sources et contributions](documents/SOURCES.md) et dans les notes de source conservées.
