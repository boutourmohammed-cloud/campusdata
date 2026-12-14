# Runbook local — séances 1 et 2

**Contexte :** Windows PowerShell 5.1, projet CampusData, PostgreSQL et Kafka dans Docker Desktop, API, worker CSV, consommateur et simulateur Kafka sur le poste, interface servie par le proxy Nginx de développement.

Le [README](../README.md) contient la préparation et les commandes de démarrage depuis un nouveau terminal. Ce document sert à comprendre un résultat inattendu et à choisir la prochaine vérification. Les exemples ci-dessous n'affichent pas le mot de passe ni `DATABASE_URL`. Ils utilisent le dossier de la validation Windows des 12 et 14 décembre, `Downloads\CampusData_local\campusdata-main` ; adapter seulement `Set-Location` si le projet est installé ailleurs.

## 1. Repères

| Élément | Emplacement / adresse | Effet de son arrêt |
|---|---|---|
| PostgreSQL | Service `db`, `compose.dev.yaml`, port du poste `127.0.0.1:5432` | La readiness et les routes métier ne peuvent plus accéder aux données. |
| API | Terminal Python, port `8000` | Les requêtes HTTP ne répondent plus ; un proxy peut renvoyer 502. |
| Worker | Autre terminal Python | Les nouveaux dépôts restent `pending`. L'API peut rester prête. |
| Nginx web | Service `web`, port du poste `127.0.0.1:8080` | L'interface et ses appels via le proxy ne sont plus disponibles. |
| Kafka | Service `kafka`, port du poste `127.0.0.1:9092`, volume `devkafkadata` | La production et la consommation du flux s'interrompent. L'API et les CSV peuvent continuer. |
| Consommateur | Terminal `campus.py stream` | Le rapport du flux cesse de progresser ; le broker conserve les messages selon sa rétention. |
| Simulateur | Terminal `campus.py simulate --count 30 --interval 1` | Aucun nouveau message après la fin des 30 envois. Le consommateur reste disponible. |
| Base de travail | `campus`, volume Docker `devpgdata` | Contient les jeux et preuves locales ; ne sert pas au nettoyage des tests. |
| Base de test | `campus_test` | Les fixtures sont autorisées à nettoyer uniquement cette cible. |

Un terminal qui affiche Uvicorn, le worker ou le consommateur en boucle est occupé normalement. Utiliser un autre terminal pour les commandes de contrôle. `Ctrl+C` termine le processus au premier plan ; copier son résultat JSON à l'invite PowerShell n'est pas une nouvelle commande.

## 2. Diagnostic initial en lecture seule

Copier uniquement le bloc de commandes, sans les invites `PS ...>` ni les préfixes `>>` d'une transcription.

```powershell
# POSTE : nouveau PowerShell. Dossier : racine du projet reçu.
# Aucune variable secrète n'est nécessaire pour ces lectures HTTP.
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"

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

Ce contrôle lit aussi les métadonnées Kafka avec un délai de cinq secondes. Il ne crée pas de topic. Une API prête et un broker indisponible sont deux observations compatibles : `/health/ready` vérifie PostgreSQL et les tables, pas Kafka. `status` renvoie un code non nul si l'un des services contrôlés manque.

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

Un rapport dont le nom commence par `kafka:` appartient au consommateur du flux. Il reste `succeeded` et ses compteurs augmentent ; il ne signifie pas que le flux est terminé. Le worker CSV ignore ce rapport. L'interface propose une actualisation manuelle du flux ; elle ne le suit pas comme un CSV `pending`.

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

La relance réutilise le contenu enregistré : les compteurs, les dates de traitement et `error_message` redeviennent `null`, et la liste `errors` redevient `[]`. Ces compteurs ne deviennent numériques qu'après le nouveau traitement. Pour corriger le contenu du CSV, déposer un nouveau fichier corrigé ; relancer l'ancien ne le remplace pas.

## 7. Diagnostiquer le flux Kafka

Les quatre variables de connexion et d'identité du flux sont décrites dans le README. Le lanceur prend les valeurs du **terminal**, puis de `.env`, puis les valeurs par défaut. Un terminal neuf n'hérite pas des variables saisies dans une autre fenêtre PowerShell. Le producteur et le consommateur doivent partager le même `KAFKA_TOPIC` et le même broker.

### Lire l'état du broker et du topic

```powershell
# POSTE : nouveau PowerShell, racine du projet. Aucune variable secrète à saisir.
# Lit l'état, les journaux puis la configuration du topic ; ne modifie aucun offset.
Set-Location "$env:USERPROFILE\Downloads\CampusData_local\campusdata-main"
docker compose -f compose.dev.yaml ps
docker compose -f compose.dev.yaml logs --tail 80 kafka
$campusTopic = Read-Host "Topic exact affiche dans le terminal du consommateur"
docker compose -f compose.dev.yaml exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server 127.0.0.1:9092 --describe --topic $campusTopic
```

La configuration de développement utilise **Apache Kafka 4.1.0**, un broker et contrôleur KRaft, trois partitions pour les nouveaux topics et une réplication de 1. Le port 9093 du contrôleur n'est pas publié. Les clients du poste joignent `127.0.0.1:9092`, adresse annoncée par le broker. Le journal et les offsets sont conservés dans le volume `devkafkadata` ; cette instance unique ne prétend pas assurer une haute disponibilité.

Pour lire la position du groupe :

```powershell
# POSTE : même dossier ; choisir le groupe affiché au lancement du consommateur.
# LAG est le nombre de messages restant à lire dans les partitions du groupe.
$campusGroup = Read-Host "Groupe exact affiche dans le terminal du consommateur"
docker compose -f compose.dev.yaml exec -T kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server 127.0.0.1:9092 --describe --group $campusGroup
```

Un groupe sans offset peut ne pas apparaître avant sa première lecture. Avec le simulateur arrêté et le consommateur actif, un `LAG` qui rejoint zéro indique que les offsets sont rattrapés. Vérifier également le rapport SQL et le nombre de mesures dans l'interface : les rejets et doublons font aussi avancer le groupe.

| Observation | Interprétation et suite utile |
|---|---|
| Service Kafka absent ou non sain | Lancer `docker compose -f compose.dev.yaml up -d --wait --wait-timeout 180 kafka`, puis lire ses logs si l'attente échoue. Le premier lancement peut télécharger une image. |
| Connexion refusée sur 9092 | Vérifier le broker et le port libre ; conserver `127.0.0.1:9092` pour les processus Python du poste. |
| `Consumer group session timed out` ou `Timed out FetchRequest` après une longue pause | Lire d'abord `campus.py status`, les logs récents et le rapport déjà enregistré. Le message indique une interruption des échanges et une tentative de rejoindre le groupe ; il ne prouve pas une perte des mesures. Si le consommateur doit être relancé, conserver son topic, son groupe et son jeu comme indiqué ci-dessous. |
| `No module named confluent_kafka` | Réinstaller le lock de développement avec le Python du venv et `--require-hashes`, comme au README. |
| Simulateur terminé, compteurs encore incomplets | Les messages ont été produits, mais pas tous consommés. Lire le terminal `stream`, le topic et le retard du groupe. Actualiser le rapport. |
| Rapport `succeeded` avec compteurs qui changent | Comportement normal d'un flux continu. Il n'attend pas le worker CSV et n'est pas une relance de fichier. |
| Total supérieur à 30 | Le jeu ou topic contient un passage précédent, ou une relecture a eu lieu. Les compteurs sont cumulatifs. Utiliser la démonstration isolée du README pour retrouver 30/24/3/3. |
| Beaucoup de doublons après un nouveau groupe | Un groupe neuf lit les messages retenus depuis le début. Le même jeu reconnaît les mesures déjà insérées. |
| Aucun nouveau jeu dans l'interface | Vérifier que le consommateur tourne, que les tables sont initialisées et que son `STREAM_DATASET_NAME` est celui recherché. Actualiser la liste des jeux. |
| Rejet `Invalid message` | JSON illisible, valeur autre qu'un objet, ou clés différentes des cinq attendues. `line` est le numéro de réception cumulatif du rapport ; les logs permettent de retrouver partition et offset pour le topic annoncé. |
| Erreurs PostgreSQL dans le terminal `stream` | Rétablir DB/configuration. Le consommateur ne valide pas l'offset d'une transaction SQL échouée et retente le message. Ne pas déplacer manuellement les offsets pour masquer l'incident. |

### Reprendre un consommateur interrompu

Garder **le même topic, le même groupe et le même nom de jeu** que lors du lancement interrompu, puis relancer `campus.py stream`. Dans le même terminal, les variables sont conservées. Dans une nouvelle fenêtre, recopier explicitement ces trois valeurs affichées lors de la démonstration avant le lancement.

Le [contrôle Windows du 14 décembre](preuves-s2/validation-windows-20261214.md#disponibilité-après-linterruption-signalée) retrouve les services accessibles et les résultats 30/24/3/3 après un long délai signalé par le consommateur. Cette observation ne suffit pas à affirmer que le groupe est de nouveau actif. Contrôler sa position avec la commande ci-dessus et les nouveaux logs si la poursuite du flux est nécessaire. Ne pas relancer le simulateur, créer un nouveau groupe ou remettre les offsets à zéro uniquement pour tenter d'effacer le message d'incident : cela ajoute des envois ou provoque une relecture et change les compteurs.

La livraison est « au moins une fois » : chaque écriture SQL est validée avant l'offset Kafka. Si l'arrêt survient entre ces validations, le message peut être relu. La contrainte unique empêche une deuxième mesure ; les compteurs peuvent comptabiliser cette relecture comme un doublon. Le plafond de 20 détails d'erreur n'empêche pas le compteur total des rejets de continuer à augmenter.

Le simulateur du lanceur est fini par défaut (`30` messages, intervalle `1` seconde entre les tours des trois salles) et retourne un échec si la livraison à Kafka n'aboutit pas. Un nouveau lancement choisit de nouveaux instants de mesure. Pour reproduire exactement une série de test, la suite Python utilise `messages(start, interval)` avec un instant fixé ; un simple deuxième lancement de l'outil n'est pas un rejeu identique.

## 8. Arrêter et reprendre sans perdre les données

Pour interrompre les processus API, worker et consommateur de développement, utiliser `Ctrl+C` dans leurs terminaux. Le lanceur attend leur fermeture pendant au plus 35 secondes, afin de laisser le simulateur confirmer ses messages et le consommateur quitter son groupe. Un second `Ctrl+C` force l'arrêt ; relire ensuite le rapport avant de relancer. Le simulateur fini rend la main de lui-même. Pour arrêter temporairement les trois conteneurs de développement :

```powershell
# POSTE : racine du projet. Arrête les services, conserve les deux volumes de données.
docker compose -f compose.dev.yaml stop
```

Reprendre ensuite avec le démarrage du README. Le volume `devpgdata` conserve les données SQL ; `devkafkadata` conserve l'état du broker et des groupes, dans la limite de la rétention Kafka. Ne pas utiliser `down -v` pour résoudre un incident. Modifier `POSTGRES_PASSWORD` dans `.env` ne change pas automatiquement le mot de passe d'une base déjà initialisée. Ne pas changer le `CLUSTER_ID` pour réutiliser le même volume Kafka.

La suppression volontaire d'un jeu via l'application est définitive pour ce jeu, ses dépôts et ses mesures, en raison des clés étrangères en cascade. La confirmation affiche donc le nom ciblé.

## 9. Périmètre d'exploitation

Les procédures Kubernetes, cloud, promotion d'images, sauvegarde/restauration et clôture de ressources concernent les séances suivantes. Elles ne sont pas déclarées exécutées ici. Aucun RPO, RTO, digest, compte cloud ni restauration réussie n'est inventé pour compléter une trame.

La procédure ci-dessus vise Docker Desktop et PowerShell 5.1. Les [preuves Windows des 12 et 14 décembre](preuves-s2/validation-windows-20261214.md) confirment les 126 tests, le parcours CSV dans l'interface, le scénario Kafka 30/24/3/3 et la disponibilité des services locaux. Les essais avancés de coupure volontaire de PostgreSQL, reprise et relecture Kafka ainsi que les 17 groupes de tests navigateur gardent leur provenance Linux. La conteneurisation complète de l'application reste prévue pour une séance ultérieure.

Voir [architecture](architecture.md), [recette](recette.md) et [journal](journal.md) pour les choix et les résultats effectivement établis.
