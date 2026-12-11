# Architecture de CampusData — périmètre CSV S2

**Responsable du dépôt :** Mohammed Boutour. **Remise demandée :** séances 1 et 2. **Version documentaire :** 11 décembre 2026.

Ce document décrit le code livré dans ce dépôt. Les observations d'exécution et leurs limites sont dans [la recette](recette.md). Les documents d'origine étaient des consignes de travail ; cette version les remplace par la description de l'application et de ses décisions.

## 1. Besoin et périmètre

Un responsable de salles consulte des mesures de CO₂, température et humidité exportées par des capteurs. Les fichiers séparés rendent le suivi difficile et peuvent contenir des erreurs ou des doublons. CampusData permet de créer un jeu de données, d'y déposer un CSV et de suivre son traitement. L'application conserve les dépôts, les mesures valides et les motifs de rejet, puis calcule des indicateurs par salle. Cette livraison couvre le parcours CSV local ; elle ne fournit pas d'authentification, de contrôle d'accès, d'alerte sanitaire ni de déploiement cloud validé.

Cette remise porte explicitement sur les séances 1 et 2 à partir du starter reçu. Le support en ligne a évolué et comprend aussi Kafka ; cette version documente le parcours CSV du starter utilisé. Les modèles Compose complet, Kubernetes, cloud et CI appartiennent aux étapes ultérieures. Ils sont conservés comme supports, sans présenter leur exécution comme acquise ni en faire un prérequis de cette remise S1–S2.

### Scénario de démonstration

1. Ouvrir l'interface et créer un jeu de données au nom unique.
2. Déposer `data/mesures-salles-2026-10-05.csv`.
3. Laisser le worker traiter le dépôt et lire le rapport `succeeded`.
4. Vérifier 63 mesures, réparties entre A101, A102 et B201.
5. Déposer le même fichier dans le même jeu.
6. Constater 63 doublons, aucune nouvelle mesure et un total inchangé de 63.

## 2. Fonctionnalités et critères d'acceptation

La responsabilité de la remise appartient à Mohammed. Le journal décrit l'assistance reçue ; aucune alternance de binôme ni revue humaine non attestée n'est revendiquée. Le tableau est un contrat de réalisation, pas une liste de tests tous exécutés sur Windows.

| US | Priorité | Besoin | Critère positif | Critère d'erreur |
|---|---|---|---|---|
| US01 | Haute | Déclarer un jeu | Un nom valide crée un UUID, avec 0 mesure et le responsable attendu. | Un nom déjà utilisé renvoie 409 ; un nom trop court renvoie 422 sans création. |
| US02 | Haute | Consulter les jeux | Après deux créations, la liste est classée par date de création décroissante. | Un jeu absent renvoie 404 ; une liste vide reste un résultat normal. |
| US03 | Haute | Supprimer un jeu | Après confirmation, 204 sans corps ; dépôts et mesures liés disparaissent. | L'annulation dans l'interface n'envoie aucune suppression ; un UUID absent renvoie 404. |
| US04 | Haute | Déposer un CSV | Le fichier brut `text/csv` reçoit 202, un `Location` et le statut `pending`. | Mauvais type : 415 ; trop grand : 413 ; corps vide : 422. |
| US05 | Haute | Traiter les dépôts | Le worker réserve un dépôt, insère les lignes valides et conclut son rapport. | Un en-tête invalide produit `failed` et n'ajoute aucune mesure. |
| US06 | Haute | Expliquer les rejets | Le fichier mixte produit 4 acceptées, 7 rejetées et 1 doublon. | 30 lignes invalides restent toutes comptées mais seules 20 raisons sont détaillées. |
| US07 | Haute | Éviter les doublons | Un second dépôt du fichier de référence ajoute 0 mesure et compte 63 doublons. | Une ligne invalide reste un rejet ; elle n'est pas reclassée en doublon. |
| US08 | Haute | Consulter les indicateurs | Les salles sont triées ; les filtres limitent réellement l'agrégation. | `from >= to` renvoie 422 ; une période vide renvoie `rooms: []`. |
| US09 | Haute | Suivre et relancer | Un dépôt `failed` peut revenir à `pending`, puis être retraité. | Relancer `pending`, `running` ou `succeeded` renvoie 409 sans mutation. |
| US10 | Haute, puis extension | Persister et diagnostiquer | Une nouvelle session retrouve les données ; live et ready ont des rôles distincts. | Une DB indisponible rend ready indisponible mais ne doit pas faire échouer live. Les preuves d'infrastructure restent séparées. |

## 3. Organisation de l'interface

Deux vues fonctionnelles partagent la même page et la même origine HTTP.

| Zone | Contenu et actions | États attendus |
|---|---|---|
| Liste des jeux | Nom, responsable, nombre de mesures ; création et sélection. | Chargement annoncé ; aucun jeu ; liste renseignée ; erreur avec nouvelle tentative. |
| Création | Nom obligatoire, responsable, description ; bouton d'envoi. | Validation des champs, envoi désactivant le bouton, succès ou erreur lisible. |
| Jeu sélectionné | Informations du jeu et suppression avec confirmation nommée. | Aucun jeu sélectionné ; détail disponible ; ressource supprimée ou indisponible. |
| Dépôt CSV | Sélecteur de fichier, bouton d'envoi, suivi du dépôt. | Fichier absent ; envoi ; attente de traitement ; rapport réussi ou échoué. |
| Historique | Fichier, statut, dates, compteurs, erreurs de lignes et relance des échecs. | Aucun dépôt ; suivi en cours ; rapport final ; interruption du suivi annoncée. |
| Indicateurs | Salle, début et fin de période, tableau des agrégats. | Chargement ; résultats ; aucune mesure ; période invalide ou erreur réseau. |

Les champs ont des libellés, les états sont annoncés avec du texte et le focus reste visible au clavier. Les données serveur sont écrites comme du texte, afin qu'un nom tel que `Salles <b>A</b>` reste visible littéralement. Un `202` annonce la réception, jamais la réussite du traitement. Le suivi doit s'arrêter après une durée bornée et permettre une nouvelle consultation.

Les dates de filtre saisies dans le navigateur représentent le fuseau local du navigateur ; l'API reçoit des instants ISO 8601 avec fuseau et renvoie des instants normalisés en UTC.

### Deux vues réalisées et annotées

Ces captures ont été réalisées le **11 décembre 2026** pendant la vérification navigateur de la version révisée. Elles illustrent la conception actualisée après implémentation ; elles ne sont pas présentées comme des maquettes antérieures au développement. Les données affichées sont celles d'une base de vérification isolée.

**Vue 1 — liste vide et création**

![Liste vide et formulaire de création de CampusData](preuves-s2/interface-creation.png)

- À gauche, la liste explique explicitement l'absence de jeu, puis le formulaire propose un nom, un responsable et une description facultative.
- Au centre, l'état sans sélection décrit les trois actions du parcours ; aucun faux rapport ni indicateur n'est affiché.
- En haut à gauche, le lien « Aller au contenu » est visible parce qu'il a reçu le focus lors du contrôle au clavier. La version API reste visible à droite.

**Vue 2 — jeu sélectionné, rapport et indicateurs**

![Jeu sélectionné avec doublons et statistiques par salle](preuves-s2/interface-desktop.png)

- Le jeu sélectionné est repéré dans la liste et son compteur confirme les 63 mesures enregistrées.
- Les trois zones suivent l'ordre de travail : déposer, suivre, explorer. L'historique montre le premier dépôt et le second ; son rapport affiche 63 doublons et 0 nouvelle mesure.
- Le tableau de statistiques conserve les trois salles et leurs valeurs. Les filtres indiquent les bornes temporelles et le fuseau du navigateur.
- Le nom de test contenant `<b>A</b>` apparaît littéralement : la capture illustre l'écriture des données comme texte. Les valeurs d'essai du formulaire ne sont pas des données personnelles.

Le [rapport navigateur](preuves-s2/validation-interface.json) décrit **17 cas réussis**, dont un affichage de 390 pixels de large, avec une vraie API et un vrai worker. Le serveur statique de vérification conserve la même origine ; cette exécution n'utilise pas Nginx et ne valide pas Docker Desktop ni Windows.

## 4. Composants et réseau

```mermaid
flowchart TD
    N["Navigateur : 127.0.0.1:8080"] --> W["Web Nginx : 8080"]
    W --> A["API FastAPI : 8000"]
    A --> D["PostgreSQL : 5432"]
    T["Worker Python : sans port HTTP"] --> D
    D --> V["Volume de données"]
```

En développement S2, Nginx et PostgreSQL sont des conteneurs, tandis que l'API et le worker tournent sur le poste. `web/dev.conf` dirige les appels vers `host.docker.internal:8000`. Uvicorn doit donc écouter une interface joignable depuis le conteneur (`0.0.0.0:8000`) pour ce parcours ; une vérification directe depuis le poste peut réussir sur `127.0.0.1` sans prouver le passage par Nginx.

| Contexte | Entrée navigateur | Destination du proxy | Destination DB depuis API/worker | État de validation |
|---|---|---|---|---|
| Développement S2 | `127.0.0.1:8080` | `host.docker.internal:8000` | `127.0.0.1:5432/campus` | Observations API/worker Windows dans la recette ; parcours navigateur évalué séparément. |
| Tests Python | Aucun serveur web externe requis | TestClient appelle l'API dans le processus | Base dédiée `campus_test` | Voir rapport de tests ; aucune réinitialisation de `campus`. |
| Compose complet | `127.0.0.1:8080` | `api:8000` | `db:5432/campus` | Configuration fournie ; exécution complète non attestée par les preuves Windows reçues. |
| Kubernetes local | Entrée prévue `127.0.0.1:8081` | Service `api:8000` | Service `db:5432/campus` | Manifestes présents ; aucun cluster validé dans cette livraison. |
| Cloud | Entrée prévue par tunnel SSH | Services internes | Service DB interne | Déploiement, digests et restauration non exécutés dans cette revue. |

### Séquence d'un dépôt

```mermaid
sequenceDiagram
    participant N as Navigateur
    participant A as API
    participant D as PostgreSQL
    participant W as Worker
    N->>A: POST CSV brut
    A->>D: Créer ingestion pending + contenu
    D-->>A: COMMIT
    A-->>N: 202 + identifiant + Location
    W->>D: Réserver pending avec SKIP LOCKED
    W->>D: COMMIT running
    W->>W: Contrôler le CSV
    W->>D: Mesures + rapport dans une transaction
    D-->>W: COMMIT ou ROLLBACK
    N->>A: GET ingestion
    A->>D: Lire le rapport
    A-->>N: Statut et compteurs
```

Le navigateur ne lance pas le worker. Le worker ne reçoit pas les fichiers par HTTP : il lit les octets déjà persistés en base.

### Déploiements prévus et stockage

```mermaid
flowchart TD
    S["Code source commun"] --> C["Compose local : API, worker, web, DB"]
    S --> K["Kubernetes : API, web, DB, CronJob"]
    C --> CV["Volume nommé pgdata"]
    K --> KV["PVC PostgreSQL"]
    K --> CL["Cible cloud : configuration à valider"]
```

Le diagramme décrit les configurations prévues. Il ne présente pas un déploiement Kubernetes ou cloud comme réalisé. Le volume `devpgdata` de développement et le volume `pgdata` de Compose complet sont distincts : passer de l'un à l'autre ne transfère pas automatiquement les données.

## 5. Modèle de données

```mermaid
erDiagram
    DATASETS ||--o{ INGESTIONS : recoit
    DATASETS ||--o{ MEASUREMENTS : contient
    INGESTIONS ||--o{ MEASUREMENTS : insere
    DATASETS {
        uuid id PK
        varchar name UK
        varchar owner
    }
    INGESTIONS {
        uuid id PK
        uuid dataset_id FK
        varchar status
        bytea content
    }
    MEASUREMENTS {
        bigint id PK
        uuid dataset_id FK
        uuid ingestion_id FK
        varchar room
        timestamptz measured_at
    }
```

### `datasets`

| Colonne | Type PostgreSQL | Null autorisé | Règle |
|---|---|---|---|
| `id` | UUID | Non | Clé primaire, générée par l'application. |
| `name` | VARCHAR(120) | Non | Unique ; API : espaces retirés puis 3 à 120 caractères. |
| `description` | TEXT | Oui | API : au plus 2 000 caractères. |
| `owner` | VARCHAR(60) | Non | API : 2 à 60 caractères après trim ; `Équipe` si omis. |
| `created_at` | TIMESTAMPTZ | Non | Date UTC générée lors de la création. |

### `ingestions`

| Colonne | Type PostgreSQL | Null autorisé | Règle |
|---|---|---|---|
| `id` | UUID | Non | Clé primaire. |
| `dataset_id` | UUID | Non | FK vers `datasets`, suppression en cascade. |
| `filename` | VARCHAR(255) | Non | API : 1 à 255 caractères, sans `/` ni `\`. |
| `status` | VARCHAR(10) | Non | Contrainte `pending`, `running`, `succeeded` ou `failed`. |
| `content` | BYTEA | Non | Fichier brut ; absent des réponses de l'API. |
| `rows_total`, `rows_accepted`, `rows_rejected`, `rows_duplicate` | INTEGER | Oui | Non calculés : `null`. Après réussite : total = acceptées + rejetées + doublons. |
| `errors` | JSONB | Non | Liste des 20 premières erreurs de ligne au maximum. |
| `error_message` | TEXT | Oui | Motif d'échec global ; `null` sinon. |
| `created_at` | TIMESTAMPTZ | Non | Date UTC de réception. |
| `started_at`, `finished_at` | TIMESTAMPTZ | Oui | Début et fin du traitement, remis à `null` lors d'une relance. |

### `measurements`

| Colonne | Type PostgreSQL | Null autorisé | Règle |
|---|---|---|---|
| `id` | BIGINT | Non | Clé primaire avec séquence. |
| `dataset_id` | UUID | Non | FK vers `datasets`, cascade. |
| `ingestion_id` | UUID | Non | FK vers `ingestions`, cascade. |
| `room` | VARCHAR(30) | Non | CSV : 1 à 30 caractères après trim. |
| `measured_at` | TIMESTAMPTZ | Non | ISO 8601 avec fuseau ; au plus 5 minutes après l'instant de référence. |
| `co2_ppm` | INTEGER | Non | CHECK de 250 à 10 000. Exemple valide : 650 ; invalide : 1. |
| `temperature_c` | NUMERIC(4,1) | Non | CHECK de −30 à 60. Exemple valide : 20,5 ; invalide : 80. |
| `humidity_pct` | NUMERIC(4,1) | Non | CHECK de 0 à 100. Exemple valide : 50 ; invalide : 101. |

L'unicité `(dataset_id, room, measured_at)` protège l'idempotence. La virgule utilisée pour séparer les colonnes CSV impose un point décimal dans les valeurs du fichier, par exemple `20.5`.

## 6. Contrat HTTP

Le schéma détaillé est disponible dans `/docs` et `/openapi.json` quand l'API fonctionne. Les UUID invalides et les paramètres non conformes produisent 422. Les erreurs opérationnelles de connexion DB sont converties en 503 avec un message générique.

| Méthode et route | Entrée | Succès | Erreurs principales |
|---|---|---|---|
| `GET /health/live` | Aucune | 200, processus vivant | Ne consulte pas la DB. |
| `GET /health/ready` | Aucune | 200, DB et trois tables accessibles | 503, DB ou table indisponible. |
| `GET /api/version` | Aucune | 200, `version` ; `dev` sans fichier VERSION | — |
| `POST /api/datasets` | JSON nom, description facultative, responsable facultatif | 201, jeu créé | 409 nom utilisé ; 422 validation. |
| `GET /api/datasets` | Aucune | 200, liste avec compteurs | 503 DB. |
| `GET /api/datasets/{id}` | UUID | 200, détail | 404 absent. |
| `DELETE /api/datasets/{id}` | UUID | 204, aucun corps | 404 absent. |
| `POST /api/datasets/{id}/ingestions?filename=...` | Octets CSV, `Content-Type: text/csv` | 202, dépôt `pending`, `Location` | 415 type, 413 taille, 422 corps vide ou nom, 404 jeu absent. |
| `GET /api/datasets/{id}/ingestions` | Filtre `status` facultatif | 200, liste décroissante par création | 404 jeu absent ; 422 statut inconnu. |
| `GET /api/ingestions/{id}` | UUID | 200, rapport sans contenu brut | 404 absent. |
| `POST /api/ingestions/{id}/retry` | UUID | 200, `pending`, compteurs et dates remis à zéro | 404 absent ; 409 si statut autre que `failed`. |
| `GET /api/datasets/{id}/stats` | `room`, `from`, `to` facultatifs | 200, agrégats par salle | 404 jeu absent ; 422 dates invalides ou `from >= to`. |

L'API vérifie les limites d'un dépôt dans l'ordre type, taille, corps vide, existence du jeu. Le maximum est **1 048 576 octets**. Le worker impose ensuite l'en-tête exact, UTF-8, au moins une ligne de données et au plus 10 000 lignes non vides. Une ligne invalide est comptée puis ignorée ; un fichier globalement invalide échoue sans ajout de mesure.

Les statistiques utilisent `room` par égalité exacte, `from` inclus et `to` exclu. Les moyennes sont arrondies à une décimale. Un jeu sans mesure correspondant au filtre renvoie une liste vide.

### Quatre exemples de contrat

Les exemples suivants sont illustratifs : ce ne sont pas des journaux de requêtes exécutées. Les identifiants et dates servent uniquement à montrer la forme des messages.

**1. Création d'un jeu**

```http
POST /api/datasets
Content-Type: application/json

{"name":"Salles démonstration","owner":"Mohammed"}
```

```http
HTTP/1.1 201 Created
Content-Type: application/json

{"id":"11111111-1111-4111-8111-111111111111","name":"Salles démonstration","description":null,"owner":"Mohammed","created_at":"2026-12-11T08:00:00Z","measurement_count":0}
```

**2. Réception d'un fichier**

```http
POST /api/datasets/11111111-1111-4111-8111-111111111111/ingestions?filename=exemple.csv
Content-Type: text/csv

room,measured_at,co2_ppm,temperature_c,humidity_pct
A101,2026-10-05T08:00:00Z,650,20.0,50.0
```

```http
HTTP/1.1 202 Accepted
Location: /api/ingestions/22222222-2222-4222-8222-222222222222
Content-Type: application/json

{"id":"22222222-2222-4222-8222-222222222222","dataset_id":"11111111-1111-4111-8111-111111111111","filename":"exemple.csv","status":"pending","rows_total":null,"rows_accepted":null,"rows_rejected":null,"rows_duplicate":null,"errors":[],"error_message":null,"created_at":"2026-12-11T08:01:00Z","started_at":null,"finished_at":null}
```

**3. Consultation après traitement**

```http
GET /api/ingestions/22222222-2222-4222-8222-222222222222
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"id":"22222222-2222-4222-8222-222222222222","dataset_id":"11111111-1111-4111-8111-111111111111","filename":"exemple.csv","status":"succeeded","rows_total":1,"rows_accepted":1,"rows_rejected":0,"rows_duplicate":0,"errors":[],"error_message":null,"created_at":"2026-12-11T08:01:00Z","started_at":"2026-12-11T08:01:01Z","finished_at":"2026-12-11T08:01:02Z"}
```

**4. Refus de relancer une réussite**

```http
POST /api/ingestions/22222222-2222-4222-8222-222222222222/retry
```

```http
HTTP/1.1 409 Conflict
Content-Type: application/json

{"detail":"Ingestion cannot be retried"}
```

## 7. Décisions et limites

**PostgreSQL conserve la file des dépôts.** À ce volume, conserver le CSV brut avec le rapport permet de retraiter exactement le même contenu sans service de fichiers supplémentaire. Cela augmente la taille de la DB ; ce choix n'est pas adapté sans évolution à des fichiers volumineux.

**Le worker est séparé de l'API.** La réception HTTP termine après la persistance du dépôt. Le navigateur suit ensuite le traitement. Un worker absent laisse des dépôts `pending` ; fermer son terminal n'est pas une erreur de validation CSV.

**L'idempotence repose sur une contrainte SQL.** `ON CONFLICT DO NOTHING` compte les insertions effectives. Une vérification préalable en Python seule laisserait une course entre deux traitements concurrents.

**Deux transactions distinguent réservation et traitement.** La première réserve un dépôt avec `FOR UPDATE SKIP LOCKED` et publie `running`. La seconde insère les mesures par lots de 1 000 et valide le rapport dans le même commit. Un échec annule tous les lots avant de noter `failed`. Un arrêt brutal après réservation peut laisser un dépôt `running` : aucune reprise automatique de cet état n'est implémentée.

**Une session SQL par requête.** La fermeture en `finally` rend les connexions au pool même en cas d'erreur. La liveness ne consulte pas PostgreSQL ; la readiness vérifie les trois tables.

**La sécurité de publication reste distincte de l'authentification de l'application.** Les secrets viennent de l'environnement et ne doivent pas entrer dans Git. L'application n'a cependant aucun contrôle d'accès : le responsable d'un jeu est un libellé, pas une identité authentifiée. La version locale ne doit pas être présentée comme un service public sécurisé.

## Références

- [Conception détaillée du cours](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/conception/conception-detaillee/) : contrat et règles métier ; le périmètre décrit ici correspond au starter CSV reçu pour S1–S2.
- [Séance 2](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/02-developpement/) : base pédagogique des modules API et worker.
- [Recette et barème](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/evaluation/recette-et-bareme/) : identifiants des exigences.
- Code livré : [modèles](../api/app/models.py), [schémas](../api/app/schemas.py), [routes](../api/app/routes.py), [services](../api/app/services.py), [lecture CSV](../api/app/ingestion.py), [worker](../api/app/worker.py).
- [Sources et contributions](SOURCES.md) et [journal](journal.md).
