# Runbook local — séances 1 et 2

**Contexte :** Windows PowerShell 5.1, projet CampusData, PostgreSQL dans Docker Desktop, API et worker sur le poste, interface servie par le proxy Nginx de développement.

Le [README](../README.md) contient la préparation et les commandes de démarrage depuis un nouveau terminal. Ce document sert à comprendre un résultat inattendu et à choisir la prochaine vérification. Les exemples ci-dessous n'affichent pas le mot de passe ni `DATABASE_URL`. Ils utilisent le même dossier que le README, `Downloads\CampusData_S1_S2_GitHub` ; adapter seulement `Set-Location` si le projet est installé ailleurs.

## 1. Repères

| Élément | Emplacement / adresse | Effet de son arrêt |
|---|---|---|
| PostgreSQL | Service `db`, `compose.dev.yaml`, port du poste `127.0.0.1:5432` | La readiness et les routes métier ne peuvent plus accéder aux données. |
| API | Terminal Python, port `8000` | Les requêtes HTTP ne répondent plus ; un proxy peut renvoyer 502. |
| Worker | Autre terminal Python | Les nouveaux dépôts restent `pending`. L'API peut rester prête. |
| Nginx web | Service `web`, port du poste `127.0.0.1:8080` | L'interface et ses appels via le proxy ne sont plus disponibles. |
| Base de travail | `campus`, volume Docker `devpgdata` | Contient les jeux et preuves locales ; ne sert pas au nettoyage des tests. |
| Base de test | `campus_test` | Les fixtures sont autorisées à nettoyer uniquement cette cible. |

Un terminal qui affiche Uvicorn ou le worker en boucle est occupé normalement. Utiliser un autre terminal pour les commandes de contrôle. `Ctrl+C` termine le processus au premier plan ; copier son résultat JSON à l'invite PowerShell n'est pas une nouvelle commande.

## 2. Diagnostic initial en lecture seule

Copier uniquement le bloc de commandes, sans les invites `PS ...>` ni les préfixes `>>` d'une transcription.

```powershell
# POSTE : nouveau PowerShell. Dossier : racine du projet reçu.
# Aucune variable secrète n'est nécessaire pour ces lectures HTTP.
Set-Location "$env:USERPROFILE\Downloads\CampusData_S1_S2_GitHub"

# Vérifie les services de développement sans les recréer.
docker compose -f compose.dev.yaml ps

# Trois contrôles distincts avec des délais bornés.
curl.exe -i --connect-timeout 2 --max-time 5 http://127.0.0.1:8000/health/live
curl.exe -i --connect-timeout 2 --max-time 5 http://127.0.0.1:8000/health/ready
curl.exe -i --connect-timeout 2 --max-time 5 http://127.0.0.1:8000/api/version
```

| Observation | Interprétation et vérification suivante |
|---|---|
| Live 200, ready 200 | Le processus et les trois tables sont accessibles. Vérifier la route métier concernée. |
| Live 200, ready 503 | L'API tourne, mais la connexion DB ou une table manque. Lire l'état et les logs DB ; vérifier l'initialisation et la configuration sans afficher les secrets. |
| Connexion refusée sur 8000 | Vérifier le terminal de l'API : processus fermé, erreur au démarrage ou port différent. Relancer avec la procédure du README. |
| Délai dépassé | Conserver l'heure et la route en cause. Lire les logs de l'API et l'état DB ; ne pas supposer que la dernière mutation a été annulée. |
| 404 sur `/api/datasets` mais santé 200 | Le processus peut charger un ancien code ou un autre projet. Vérifier le dossier du terminal et la présence de la route dans `/docs`. |
| Réponse `{"status":"ready"}` suivie d'une erreur PowerShell | La première réponse était normale. L'erreur de syntaxe vient de l'exécution du JSON comme une commande. |

Pour lire les journaux du conteneur DB :

```powershell
# POSTE : racine du projet. Lecture limitée aux 50 dernières lignes.
docker compose -f compose.dev.yaml logs --tail 50 db
```

Les variables définies dans un PowerShell ne sont pas automatiquement disponibles dans un autre. Le lanceur du projet recharge la configuration locale pour chaque processus ; la procédure du README évite de copier une URL contenant un secret. Depuis la racine, ce diagnostic regroupé peut aussi être lancé :

```powershell
# POSTE : racine du projet, environnement Python déjà installé.
& .\.venv\Scripts\python.exe .\scripts\campus.py status
```

## 3. L'API répond directement, mais l'interface échoue

```powershell
# POSTE : racine du projet, API déjà démarrée.
# Compare le trajet direct au trajet navigateur -> Nginx -> API.
curl.exe -i --connect-timeout 2 --max-time 5 http://127.0.0.1:8080/api/version
docker compose -f compose.dev.yaml logs --tail 50 web
```

Nginx en conteneur utilise `host.docker.internal:8000`. Une API liée uniquement à `127.0.0.1` peut fonctionner pour `curl` sur le poste sans être joignable par le conteneur. Le démarrage de l'API prévu pour l'interface écoute `0.0.0.0:8000` ; dans le navigateur, on ouvre toujours `http://127.0.0.1:8080`.

Une erreur **502** provient du proxy qui ne rejoint pas correctement l'API. Une erreur **503** JSON `Database unavailable` provient de l'API qui ne rejoint pas correctement PostgreSQL. Vérifier le maillon concerné avant de redémarrer les autres.

Le fichier `web/index.html` doit être servi par Nginx ; ne pas l'ouvrir directement en `file://`. Les appels relatifs `/api/...` doivent conserver la même origine.

## 4. Un dépôt reste en attente

Dans l'interface, relever l'identifiant du dépôt. La liste du jeu permet aussi de vérifier les demandes déjà enregistrées, notamment après un timeout.

```powershell
# POSTE : tout dossier. Lecture du jeu qualité déjà créé le 26 novembre.
# Cet identifiant correspond à la preuve reçue ; un nouveau projet vide ne l'aura pas.
$campusApi = "http://127.0.0.1:8000"
$campusQualityId = "184e7a1b-6cf0-4f28-9562-0c80070a7c62"
Invoke-RestMethod -Uri "$campusApi/api/datasets/$campusQualityId/ingestions" -TimeoutSec 10 |
    Format-Table id, filename, status, rows_total, rows_accepted, rows_rejected, rows_duplicate
```

| Statut | Signification | Suite utile |
|---|---|---|
| `pending` | Fichier persisté, pas encore réservé. | Vérifier que le worker tourne, ou exécuter un passage `--once` depuis la procédure du README. |
| `running` | Réservation validée et traitement commencé. | Lire le terminal du worker. Un arrêt brutal peut laisser ce statut ; ne pas conclure automatiquement à un traitement encore actif. |
| `succeeded` | Traitement conclu. | Lire les quatre compteurs et les erreurs de ligne ; une réussite peut contenir des rejets. |
| `failed` | Fichier globalement invalide ou erreur de traitement. | Lire `error_message`. Une relance du même mauvais en-tête échouera de nouveau. |

Le worker `--once` traite tous les dépôts disponibles, puis se termine. Son code de sortie 0 ne signifie pas que chaque fichier a réussi : les rejets de fichiers sont des résultats métier normaux. Relire le rapport par l'API après son passage.

Un dépôt laissé `running` par une interruption ne peut pas être relancé via l'API actuelle, qui accepte uniquement `failed`. La récupération de cet état n'est pas automatisée ; conserver son identifiant et diagnostiquer l'arrêt avant toute intervention sur la DB. Ne pas forcer plusieurs traitements concurrents du même dépôt.

## 5. Reprendre le timeout de novembre

Le bloc précédent combinait un dépôt de 30 lignes invalides, une relance et plusieurs lectures. Un délai HTTP ne prouve pas l'absence d'enregistrement. Commencer par les lectures de la section 2, puis la liste de la section 4.

```powershell
# POSTE : tout dossier, API active. Lit le dépôt en échec connu sans le relancer.
$campusRetryId = "123de6d3-7d18-4e2d-9b12-26ed7da75f60"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ingestions/$campusRetryId" -TimeoutSec 10 |
    Format-List id, status, rows_total, rows_accepted, rows_rejected, rows_duplicate, error_message, started_at, finished_at
```

Chercher également un fichier commençant par `recette-30-invalides-` dans la liste des dépôts. S'il est déjà présent, utiliser son identifiant pour consulter son rapport au lieu de créer un second dépôt sans le savoir.

Si la DB est saine mais une opération reste bloquée, cette lecture SQL peut distinguer un processus en attente sans afficher le texte des requêtes ni les mots de passe :

```powershell
# POSTE : racine du projet ; PostgreSQL du compose.dev.yaml déjà actif.
# Lecture seule des états de connexion dans la base campus.
docker compose -f compose.dev.yaml exec -T db psql -U campus -d campus -c "SELECT pid, state, wait_event_type, wait_event FROM pg_stat_activity WHERE datname = current_database();"
```

Un `wait_event_type` de verrou est une observation à rapprocher du processus concerné ; ce n'est pas une raison pour terminer arbitrairement toutes les connexions. Les sorties reçues en novembre ne permettent pas d'attribuer le timeout à un verrou précis.

## 6. Comprendre les erreurs de fichier

| Message | Niveau | Action |
|---|---|---|
| `Expected text/csv` | Réception HTTP, 415 | Envoyer le fichier brut avec `Content-Type: text/csv`, pas un objet JSON ni un formulaire multipart. |
| `File too large` | Réception HTTP, 413 | Respecter la limite de 1 Mio du contrat. |
| `Empty file` | Réception HTTP, 422 | Choisir un fichier contenant un en-tête et des lignes. |
| `Invalid header` | Worker, `failed` | Vérifier l'ordre exact des cinq colonnes, l'absence de colonne supplémentaire et l'encodage. |
| `File is not valid UTF-8` | Worker, `failed` | Réexporter le fichier en UTF-8. |
| `No data rows` | Worker, `failed` | Ajouter des lignes non vides après l'en-tête. |
| `Too many rows` | Worker, `failed` | Limite de 10 000 lignes de données non vides. |
| `Invalid co2_ppm`, etc. | Ligne rejetée | Corriger la valeur indiquée ; les autres lignes peuvent être acceptées. |
| `measured_at in the future` | Ligne rejetée | Vérifier date, fuseau et horloge ; tolérance maximale de 5 minutes. |
| `Processing error` | Worker, `failed` | Consulter les logs et l'état de la DB. Le rapport public ne révèle pas de détails internes. |

En-tête exact :

```csv
room,measured_at,co2_ppm,temperature_c,humidity_pct
```

La relance réutilise le contenu enregistré et remet les compteurs, erreurs et dates de traitement à zéro. Pour corriger le contenu du CSV, déposer un nouveau fichier corrigé ; relancer l'ancien ne le remplace pas.

## 7. Arrêter et reprendre sans perdre les données

Pour interrompre les processus API et worker de développement, utiliser `Ctrl+C` dans leurs terminaux. Pour arrêter temporairement les deux conteneurs de développement :

```powershell
# POSTE : racine du projet. Arrête les services, conserve leur volume.
docker compose -f compose.dev.yaml stop
```

Reprendre ensuite avec le démarrage du README. Le volume `devpgdata` conserve les données ; ne pas utiliser `down -v` pour résoudre un incident. Modifier `POSTGRES_PASSWORD` dans `.env` ne change pas automatiquement le mot de passe d'une base déjà initialisée.

La suppression volontaire d'un jeu via l'application est définitive pour ce jeu, ses dépôts et ses mesures, en raison des clés étrangères en cascade. La confirmation affiche donc le nom ciblé.

## 8. Périmètre d'exploitation

Les procédures Kubernetes, cloud, promotion d'images, sauvegarde/restauration et clôture de ressources concernent les séances suivantes. Elles ne sont pas déclarées exécutées ici. Aucun RPO, RTO, digest, compte cloud ni restauration réussie n'est inventé pour compléter une trame.

Voir [architecture](architecture.md), [recette](recette.md) et [journal](journal.md) pour les choix et les résultats effectivement établis.
