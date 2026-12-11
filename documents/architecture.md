# Architecture de CampusData — séances 1 et 2

**Responsable du dépôt :** Mohammed Boutour. **Remise demandée :** séances 1 et 2. **Version documentaire :** 11 décembre 2026.

Ce document formalise la conception de la livraison CSV et Kafka. Il a été complété après l'implémentation ; il ne constitue pas une preuve de conception antérieure au code. Les critères ci-dessous décrivent les résultats à obtenir. Seuls les comptes rendus et preuves référencés dans [la recette](recette.md) établissent ce qui a réellement été exécuté, dans quel environnement et avec quelles limites.

## 1. Besoin et périmètre

Un responsable de salles veut connaître l'évolution du CO₂, de la température et de l'humidité sans rapprocher manuellement plusieurs fichiers. Les relevés peuvent être invalides ou arriver plusieurs fois. CampusData rassemble les mesures par jeu de données, conserve la trace des rejets et calcule des indicateurs par salle et période. L'utilisateur doit pouvoir expliquer pourquoi un relevé a été accepté, rejeté ou reconnu comme doublon.

Le périmètre des **séances 1 et 2** comprend deux entrées vers les mêmes mesures : les fichiers CSV déposés dans l'interface et un flux de capteurs simulé via Kafka. La [séance 1 officielle](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/01-conception/) demande US01 à US11, deux écrans, trois diagrammes et quatre décisions ; la [séance 2](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/02-developpement/) inclut le consommateur et le simulateur Kafka. Cette version ne suppose aucune dispense de ce flux.

L'authentification, les alertes sanitaires et les vrais capteurs sont hors périmètre. Compose complet, k3d, AWS et CI apparaissent comme **cibles d'architecture pour les séances suivantes** ; leur présence dans un schéma ne vaut pas validation d'un déploiement.

### Scénario de démonstration

1. Ouvrir l'interface et créer un jeu de données au nom unique.
2. Déposer `data/mesures-salles-2026-10-05.csv`.
3. Laisser le worker traiter le dépôt et lire le rapport `succeeded`.
4. Vérifier 63 mesures, réparties entre A101, A102 et B201.
5. Déposer le même fichier dans le même jeu.
6. Constater 63 doublons, aucune nouvelle mesure et un total inchangé de 63.

La démonstration du flux complète ce parcours : dans un flux neuf, démarrer le consommateur puis envoyer 30 messages avec le simulateur. Le jeu `Flux capteurs (Kafka)` doit contenir 24 mesures et son rapport `kafka:campus.measurements` doit compter **30 reçus = 24 acceptés + 3 rejetés + 3 doublons**. Après actualisation de l'interface, le même écran affiche son rapport et ses indicateurs. Ces chiffres sont des attentes de recette ; ils ne sont pas déduits d'un simple démarrage du programme.

## 2. Fonctionnalités et critères d'acceptation

La responsabilité de chaque fonctionnalité appartient à **Mohammed Boutour**. Le prénom ci-dessous désigne ce même responsable ; aucun second membre ni aucune revue de binôme non attestée n'est inventé. Le [journal](journal.md) et les [sources](SOURCES.md) décrivent les contributions et l'assistance reçues. Les intitulés suivent les US de l'[énoncé](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/#perimetre-fonctionnel).

| US et besoin utilisateur | Priorité | Responsable | Critère positif — Étant donné / Quand / Alors | Critère d'erreur — Étant donné / Quand / Alors |
|---|---|---|---|---|
| **US01 — Créer un jeu de données** | Haute, S2 | Mohammed | **Étant donné** un nom disponible et des champs valides, **quand** je crée le jeu, **alors** l'API renvoie 201 avec un UUID et 0 mesure, puis le jeu apparaît dans la liste. | **Étant donné** un jeu nommé `Salles campus`, **quand** je réutilise exactement ce nom, **alors** l'API renvoie 409 et aucun second jeu n'est créé. |
| **US02 — Lister et ouvrir les jeux** | Haute, S2 | Mohammed | **Étant donné** deux jeux créés et leurs mesures, **quand** j'ouvre la liste, **alors** elle affiche les plus récents d'abord et leur nombre réel de mesures ; sélectionner un jeu ouvre son détail. | **Étant donné** un UUID valide absent de la base, **quand** je demande ce jeu, **alors** l'API renvoie 404 et l'interface propose d'actualiser. Une liste sans jeu est un état vide normal. |
| **US03 — Supprimer un jeu** | Haute, S2 | Mohammed | **Étant donné** un jeu avec dépôts et mesures, **quand** je confirme sa suppression, **alors** l'API renvoie 204 sans corps et les trois ensembles de données liés disparaissent par cascade. | **Étant donné** le dialogue qui nomme le jeu, **quand** j'annule, **alors** aucune requête de suppression n'est envoyée. **Étant donné** un UUID absent, **quand** je le supprime, **alors** l'API renvoie 404. |
| **US04 — Déposer un fichier CSV** | Haute, S2 | Mohammed | **Étant donné** un jeu existant et un fichier de taille autorisée, **quand** je l'envoie en `text/csv`, **alors** le contenu est persisté et l'API répond 202, `pending`, un identifiant et `Location`. | **Étant donné** un fichier vide, **quand** je l'envoie, **alors** l'API renvoie 422 sans créer de dépôt ; le navigateur explique aussi ce refus. Un autre type reçoit 415 et un fichier trop grand 413. |
| **US05 — Voir son dépôt traité** | Haute, S2 | Mohammed | **Étant donné** le fichier de référence dans un jeu vide et un worker actif, **quand** le worker traite ce dépôt, **alors** il passe de `pending` à `running`, puis `succeeded` avec 63 acceptées et 63 mesures. | **Étant donné** `en-tete-invalide.csv`, **quand** le worker le traite, **alors** le rapport devient `failed` avec `Invalid header` et aucune mesure n'est ajoutée. |
| **US06 — Voir les lignes rejetées** | Haute, S2 | Mohammed | **Étant donné** `mesures-avec-erreurs.csv` dans un jeu vide, **quand** son traitement termine, **alors** le rapport affiche 12 lignes, 4 acceptées, 7 rejetées et 1 doublon, avec les numéros et raisons des rejets. | **Étant donné** 30 lignes de CO₂ invalide sous un en-tête correct, **quand** elles sont traitées, **alors** les 30 rejets sont comptés mais seules les 20 premières raisons sont conservées ; aucune mesure n'est insérée. |
| **US07 — Redéposer sans doublon** | Haute, S2 | Mohammed | **Étant donné** un jeu contenant les 63 mesures de référence, **quand** je redépose ce fichier et que le worker le traite, **alors** il réussit avec 0 acceptée et 63 doublons ; le jeu conserve 63 mesures. | **Étant donné** une ligne au même instant et dans la même salle qu'une mesure existante, mais avec un CO₂ invalide, **quand** elle est contrôlée, **alors** elle est rejetée avant toute insertion et n'est pas comptée comme doublon. |
| **US08 — Consulter les indicateurs** | Haute, S2 | Mohammed | **Étant donné** les 63 mesures de référence, **quand** je consulte les indicateurs sans filtre, **alors** A101, A102 et B201 ont chacune 21 mesures ; un filtre salle ou période limite réellement l'agrégation. | **Étant donné** une borne de début supérieure ou égale à la fin, **quand** je filtre, **alors** l'API renvoie 422 et l'interface explique la période invalide. Une période valide sans résultat renvoie `rooms: []`. |
| **US09 — Relancer un dépôt échoué** | Haute, S2 | Mohammed | **Étant donné** un dépôt `failed`, **quand** je demande sa relance, **alors** il revient à `pending` avec le même contenu ; compteurs et dates de traitement deviennent `null`, les erreurs deviennent `[]`, et le worker peut le reprendre. | **Étant donné** un dépôt `pending`, `running` ou `succeeded`, **quand** une relance est demandée, **alors** l'API renvoie 409 et aucun champ ne change. Le rapport Kafka reste `succeeded` et n'est donc pas relançable comme un CSV. |
| **US10 — Compter sur un service fiable** | Haute pour santé et persistance ; déploiements S3–S6 | Mohammed | **Étant donné** des données validées en PostgreSQL et un stockage conservé, **quand** l'API redémarre, **alors** une nouvelle session retrouve les mêmes identifiants et mesures ; l'interface indique les requêtes en cours. | **Étant donné** PostgreSQL indisponible, **quand** je consulte la santé, **alors** `ready` renvoie 503 et `live` reste à 200 ; une lecture métier indisponible affiche une erreur, sans fausse liste vide. |
| **US11 — Recevoir les mesures en continu** | Haute, S2 ; reprise d'infrastructure S3–S4 | Mohammed | **Étant donné** un flux neuf et un consommateur actif, **quand** le simulateur publie 30 messages, **alors** `Flux capteurs (Kafka)` contient 24 mesures et son rapport cumule 30 reçus, 24 acceptés, 3 rejetés et 3 doublons, visibles après actualisation. | **Étant donné** un message qui n'est pas du JSON, **quand** `stream` le consomme, **alors** il compte un rejet `Invalid message`, n'insère aucune mesure et continue avec le message suivant. Après un arrêt du consommateur, les messages encore conservés par Kafka doivent pouvoir être repris. |

Les cinq cas d'erreur explicitement demandés en S1 sont couverts par **US01** (nom utilisé), **US04** (fichier vide), **US05** (en-tête), **US09** (relance interdite) et **US11** (JSON invalide). Les critères Kafka correspondent à F32–F34 ; les scénarios d'arrêt, de lag et de reprise en conteneurs relèvent d'I22–I23. La [recette](recette.md) indique leur statut réel, sans confondre critère écrit et résultat observé.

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

### Deux maquettes et quatre états par liste

Les [maquettes textuelles annotées](maquettes-s1.md) présentent les deux écrans demandés : **liste des jeux avec création**, puis **détail avec dépôts et indicateurs**. Elles illustrent explicitement chargement, vide, données et erreur pour chacune des trois listes : jeux, historique des dépôts, résultats par salle. Elles sont une formalisation après implémentation, avec des données d'exemple identifiées, et non des preuves d'exécution.

Pour le flux Kafka, le jeu et son rapport permanent utilisent les mêmes listes. Le rapport reste `succeeded` pendant que ses compteurs augmentent : ce statut décrit un rapport exploitable, pas l'arrêt des capteurs. L'interface le distingue par **Flux continu**, **Rapport du flux**, **Messages lus** et **Message reçu** pour les erreurs. L'utilisateur peut utiliser **Actualiser** ou **Actualiser les dépôts** pour relire les compteurs et les statistiques. Le suivi automatique des CSV `pending` ou `running` ne constitue pas un abonnement au flux Kafka.

### Deux captures réelles annotées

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
    N["Navigateur"] -->|"HTTP 8080"| W["web : Nginx 8080"]
    W -->|"API HTTP 8000"| A["api : FastAPI 8000"]
    A -->|"SQL 5432"| D["db : PostgreSQL 5432"]
    T["worker : aucun port serveur"] -->|"CSV, règles communes, SQL"| D
    S["simulator : aucun port serveur"] -->|"JSON, port 9092"| K["kafka : port client 9092"]
    K -->|"Consommation du topic"| C["stream : aucun port serveur"]
    C -->|"JSON, règles communes, SQL"| D
    D --> V["Stockage PostgreSQL persistant"]
    K --> KV["Journal Kafka persistant"]
```

Le diagramme montre les sept services de l'application et leurs responsabilités. Dans `compose.dev.yaml`, le port client Kafka **9092** est publié uniquement sur `127.0.0.1:9092`, et le broker annonce cette même adresse aux programmes Python du poste. Son port de contrôleur 9093 reste interne. Le topic est `campus.measurements` et le groupe de consommation `campus-stream`. Ce réglage de développement ne convient pas à un consommateur placé dans un autre conteneur : la cible Compose complet devra annoncer un listener résolvable depuis son réseau interne.

En développement S2, Nginx, PostgreSQL et Kafka sont des conteneurs ; l'API, le worker, `stream` et le simulateur peuvent tourner dans les terminaux du poste. `web/dev.conf` dirige les appels vers `host.docker.internal:8000`. Uvicorn doit donc écouter une interface joignable depuis le conteneur (`0.0.0.0:8000`) pour ce parcours ; une vérification directe sur `127.0.0.1:8000` ne prouve pas le passage par Nginx. Les procédures exactes, terminaux et variables se trouvent dans le [runbook](runbook.md).

| Contexte | Entrée navigateur | Destination du proxy | Destination DB depuis API/worker | État de validation |
|---|---|---|---|---|
| Développement S2 | `127.0.0.1:8080` | `host.docker.internal:8000` | `127.0.0.1:5432/campus` | Observations Windows CSV dans la recette ; la validation Kafka et l'interface ont leurs propres preuves. |
| Tests Python | Aucun serveur web externe requis | TestClient appelle l'API dans le processus | Base dédiée `campus_test` | Voir rapport de tests ; aucune réinitialisation de `campus`. |
| Compose complet | `127.0.0.1:8080` | `api:8000` | `db:5432/campus` | Modèle CSV du starter ; intégration des conteneurs de flux et exécution complète à traiter en S3. |
| Kubernetes local | Entrée prévue `127.0.0.1:8081` | Service `api:8000` | Service `db:5432/campus` | Cible S4 ; aucun cluster validé dans cette livraison S1–S2. |
| Cloud AWS | Entrée prévue `127.0.0.1:8082` par tunnel SSH | Services internes | Service DB interne | Cible S5–S6 ; déploiement, digests et restauration non attestés ici. |

### Séquence d'un dépôt

```mermaid
sequenceDiagram
    participant N as Navigateur
    participant A as API 8000
    participant D as PostgreSQL 5432
    participant W as Worker sans port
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

Le navigateur ne lance pas le worker. Le worker ne reçoit pas les fichiers par HTTP : il lit les octets déjà persistés en base. Les mesures et le rapport final sont validés ensemble ; un échec global du fichier annule ses insertions avant la publication du statut `failed`.

### Séquence d'un message Kafka

```mermaid
sequenceDiagram
    participant S as Simulator
    participant K as Kafka 9092
    participant C as Stream
    participant D as PostgreSQL 5432
    S->>K: Publier le JSON dans campus.measurements
    K-->>S: Accusé de publication
    C->>K: Lire le prochain message du groupe
    K-->>C: Valeur, partition, offset
    C->>D: Verrouiller le rapport permanent
    C->>C: Contrôler JSON puis check_line commun au CSV
    C->>D: Insérer ou compter rejet/doublon et mettre à jour le rapport
    D-->>C: COMMIT SQL
    C->>K: Confirmer l'offset suivant
```

`stream` confirme l'offset **après** le commit SQL. Une erreur de DB ne doit donc pas confirmer le message. Un arrêt après le commit SQL mais avant celui de l'offset peut provoquer une relecture : la contrainte d'unicité évite une nouvelle mesure, et la tentative supplémentaire est comptée comme doublon. Le dispositif fournit un traitement **au moins une fois**, avec mesures dédupliquées ; il ne promet pas des compteurs « exactement une fois ». La reprise suppose le même groupe et des messages encore présents dans la rétention du broker.

CSV et Kafka appellent la même fonction métier `check_line` pour les cinq champs. Le flux ne réimplémente pas une autre plage de CO₂, une autre tolérance temporelle ou une autre clé d'unicité. Les deux voies écrivent dans les mêmes tables : leurs résultats sont donc lisibles par les mêmes routes HTTP et agrégations.

### Déploiements prévus et stockage

```mermaid
flowchart TD
    S["Sources et images communes"] --> C["Poste : Docker Compose"]
    S --> K["Poste : cluster k3d dans Docker"]
    S --> A["AWS : VM EC2 avec k3s"]
    C --> CW["web 8080, api 8000 et programmes de fond"]
    CW --> CD["db 5432, kafka 9092 : volumes nommés"]
    K --> KW["Pods web 8080, api 8000 et programmes de fond"]
    KW --> KD["Pods db 5432, kafka 9092 : PVC"]
    A --> AW["k3s : mêmes workloads dans campusdata"]
    AW --> AD["db 5432, kafka 9092 : PVC sur disque VM"]
```

Ce diagramme est une **conception de déploiement**, et non un inventaire de services déjà démarrés. Les placements visés sont précisés ci-dessous pour chaque conteneur. Les manifestes fournis par le starter ne prouvent pas à eux seuls que cette cible complète, notamment Kafka, est configurée et validée.

| Conteneur et port | Compose complet, cible S3 | k3d local, cible S4 | AWS, cible S5–S6 |
|---|---|---|---|
| `web`, 8080 | Conteneur Nginx, seul point d'entrée de la pile sur `127.0.0.1:8080`. | Pod web, Service et Ingress ; entrée locale 8081. | Même rôle dans k3s ; accès depuis le poste par tunnel SSH, entrée locale 8082. |
| `api`, 8000 | Conteneur sur le réseau Compose, appelé par `web`. | Pods du Deployment API, Service interne `api:8000`. | Même Deployment et Service interne ; images de la version livrée. |
| `worker`, aucun port | Processus continu dans un conteneur, lecture des dépôts SQL en attente. | Conteneur des Jobs créés par le CronJob `ingest`, exécution `--once`. | Même CronJob dans k3s. |
| `db`, 5432 | Conteneur PostgreSQL, volume nommé `pgdata`, réseau interne. | Pod PostgreSQL, Service `db:5432`, PVC `pgdata`. | Pod et PVC dans k3s ; stockage porté par le disque de la VM, sauvegarde distincte à prévoir. |
| `kafka`, listener client 9092 | Broker conteneurisé, adresse interne prévue `kafka:9092` pour les clients Docker ; listener à adapter par rapport au mode de développement. | Broker dans un Pod avec Service interne prévu `kafka:9092` et PVC. | Même broker et PVC dans k3s ; aucun port Kafka exposé sur Internet. |
| `simulator`, aucun port | Conteneur producteur, même image Python que l'API avec une autre commande. | Pod producteur, configuration du Service Kafka dans le cluster. | Même rôle dans k3s, mesures simulées. |
| `stream`, aucun port | Conteneur consommateur, accès à Kafka et PostgreSQL. | Pod consommateur de longue durée, contrairement au Job CSV ponctuel. | Même rôle dans k3s, groupe et offsets conservés par Kafka. |

Le volume `devpgdata` de développement et le volume `pgdata` de Compose complet sont distincts : passer de l'un à l'autre ne transfère pas les données. Le journal Kafka de développement utilise le volume `devkafkadata`. Les PVC sont des stockages de persistance, pas des sauvegardes. Une architecture à une seule VM et un seul broker ne fournit pas de haute disponibilité ; suppression du disque, expiration de la rétention ou perte du volume sont des limites à traiter dans les séances d'exploitation.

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
| `content` | BYTEA | Non | CSV brut ; octets vides pour le rapport permanent Kafka. Absent des réponses de l'API. |
| `rows_total`, `rows_accepted`, `rows_rejected`, `rows_duplicate` | INTEGER | Oui | Non calculés : `null`. Après réussite : total = acceptées + rejetées + doublons. |
| `errors` | JSONB | Non | Liste des 20 premières erreurs au maximum : `line` et `reason`. Pour Kafka, `line` est le numéro cumulatif de message traité, pas un offset Kafka. |
| `error_message` | TEXT | Oui | Motif d'échec global ; `null` sinon. |
| `created_at` | TIMESTAMPTZ | Non | Date UTC de réception. |
| `started_at`, `finished_at` | TIMESTAMPTZ | Oui | CSV : début et fin du traitement, remis à `null` lors d'une relance. Kafka : création du rapport et dernière mise à jour après traitement d'un message. |

Le flux réutilise ces trois tables sans quatrième table métier. Il crée ou retrouve le jeu nommé `Flux capteurs (Kafka)` (responsable `Capteurs`) et son ingestion permanente `kafka:campus.measurements`. Celle-ci reste `succeeded`, contient des octets vides et cumule des compteurs initialement à zéro. Elle n'entre donc jamais dans la file `pending` du worker et la route de relance la refuse. Le numéro affiché dans les erreurs reflète l'ordre de traitement observé par le consommateur ; Kafka n'impose pas d'ordre global entre plusieurs partitions.

### `measurements`

| Colonne | Type PostgreSQL | Null autorisé | Règle |
|---|---|---|---|
| `id` | BIGINT | Non | Clé primaire avec séquence. |
| `dataset_id` | UUID | Non | FK vers `datasets`, cascade. |
| `ingestion_id` | UUID | Non | FK vers `ingestions`, cascade. |
| `room` | VARCHAR(30) | Non | CSV et Kafka : 1 à 30 caractères après trim, via le même contrôle métier. |
| `measured_at` | TIMESTAMPTZ | Non | ISO 8601 avec fuseau ; au plus 5 minutes après l'instant de référence. |
| `co2_ppm` | INTEGER | Non | CHECK de 250 à 10 000. Exemple valide : 650 ; invalide : 1. |
| `temperature_c` | NUMERIC(4,1) | Non | CHECK de −30 à 60. Exemple valide : 20,5 ; invalide : 80. |
| `humidity_pct` | NUMERIC(4,1) | Non | CHECK de 0 à 100. Exemple valide : 50 ; invalide : 101. |

L'unicité `(dataset_id, room, measured_at)` protège l'idempotence des deux voies d'entrée. Une même salle au même instant dans **deux jeux différents** reste autorisée : la portée de l'unicité est le jeu. Les bornes numériques sont vérifiées par l'application et par les contraintes SQL ; le contrôle de date avec fuseau et tolérance de cinq minutes relève du code métier commun. La virgule utilisée pour séparer les colonnes CSV impose un point décimal dans les valeurs du fichier, par exemple `20.5`.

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
| `POST /api/ingestions/{id}/retry` | UUID | 200, `pending`, compteurs et dates de traitement à `null`, erreurs `[]` | 404 absent ; 409 si statut autre que `failed`. |
| `GET /api/datasets/{id}/stats` | `room`, `from`, `to` facultatifs | 200, agrégats par salle | 404 jeu absent ; 422 dates invalides ou `from >= to`. |

L'API vérifie les limites d'un dépôt dans l'ordre type, taille, corps vide, existence du jeu. Le maximum est **1 048 576 octets**. Le worker impose ensuite l'en-tête exact, UTF-8, au moins une ligne de données et au plus 10 000 lignes non vides. Une ligne invalide est comptée puis ignorée ; un fichier globalement invalide échoue sans ajout de mesure.

Les statistiques utilisent `room` par égalité exacte, `from` inclus et `to` exclu. Les moyennes sont arrondies à une décimale. Un jeu sans mesure correspondant au filtre renvoie une liste vide.

### Contrat du message Kafka

Le producteur publie des octets JSON UTF-8 dans `campus.measurements`. Le consommateur exige un objet contenant **exactement** les cinq clés ci-dessous, quel que soit leur ordre. Il transforme leurs valeurs en chaînes puis appelle `check_line`, conformément au contrat pédagogique. Un JSON illisible, une liste à la place d'un objet, une clé absente ou supplémentaire donnent `Invalid message` ; les violations métier donnent le même motif que le CSV (`Invalid co2_ppm`, par exemple).

```json
{"room":"A101","measured_at":"2026-10-05T08:00:00Z","co2_ppm":650,"temperature_c":20.0,"humidity_pct":50.0}
```

Ce message est un **exemple de contrat**, pas une preuve de publication. Les 10 000 lignes maximales s'appliquent à un fichier CSV ; le rapport de flux est cumulatif et n'a pas cette limite par fichier. Les détails d'erreur restent bornés à 20, tandis que tous les rejets sont comptés. Le simulateur fournit des anomalies déterministes : dans chaque bloc de dix, le cinquième message est invalide et le dixième reprend une mesure déjà publiée.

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

### Quatre décisions de conception

| Choix | Pourquoi ce choix | Conséquence et limite |
|---|---|---|
| **D1 — PostgreSQL dans tous les environnements, y compris pour les CSV en attente.** | Une seule source de vérité conserve le contenu, le statut, le rapport et les mesures. Les mêmes transactions et contraintes servent en développement, tests et déploiement. | Relancer reprend exactement les octets reçus ; la DB grossit avec les fichiers, d'où les limites de taille. Le test utilise une base dédiée, pas celle des données utilisateur. |
| **D2 — Un worker distinct de l'API.** | L'API répond après persistance du dépôt ; elle n'attend pas l'analyse de toutes ses lignes. Le traitement peut continuer indépendamment du navigateur. | `202` signifie reçu. Un worker arrêté laisse les dépôts en attente ; la présence du worker est nécessaire pour terminer le parcours. |
| **D3 — Une contrainte SQL d'unicité sur le jeu, la salle et l'instant.** | La base arbitre aussi les accès concurrents. Une simple recherche préalable en Python laisserait deux traitements insérer la même mesure. | `ON CONFLICT DO NOTHING` distingue les insertions effectives des doublons, aussi bien pour CSV que Kafka. Une valeur différente au même instant n'écrase pas silencieusement l'ancienne. |
| **D4 — Kafka entre le simulateur et le consommateur.** | Le producteur peut publier pendant que `stream` est arrêté ; le journal Kafka découple la production du rythme de traitement et permet une reprise par offsets. | Un service et un stockage supplémentaires sont nécessaires. SQL est validé avant l'offset ; la relecture reste possible, avec déduplication des mesures et compteurs de tentatives cumulés. |

### Précisions d'implémentation et limites

**Deux transactions distinguent réservation et traitement.** La première réserve un dépôt avec `FOR UPDATE SKIP LOCKED` et publie `running`. La seconde insère les mesures par lots de 1 000 et valide le rapport dans le même commit. Un échec annule tous les lots avant de noter `failed`. Un arrêt brutal après réservation peut laisser un dépôt `running` : aucune reprise automatique de cet état n'est implémentée.

**Une session SQL par requête.** La fermeture en `finally` rend les connexions au pool même en cas d'erreur. La liveness ne consulte pas PostgreSQL ; la readiness vérifie les trois tables. Cette readiness de l'API ne garantit pas que le worker ou `stream` tournent, ni que Kafka soit joignable : leurs journaux et la progression des rapports doivent aussi être contrôlés.

**La sécurité de publication reste distincte de l'authentification de l'application.** Les secrets viennent de l'environnement et ne doivent pas entrer dans Git. L'application n'a cependant aucun contrôle d'accès : le responsable d'un jeu est un libellé, pas une identité authentifiée. La version locale ne doit pas être présentée comme un service public sécurisé.

## Références

- [Énoncé du projet](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/) : besoin, US01–US11, sept services et résultats de référence.
- [Séance 1](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/01-conception/) : backlog, maquettes, modèle, exemples HTTP et choix d'architecture.
- [Conception détaillée du cours](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/conception/conception-detaillee/) : contrat et règles métier CSV/Kafka.
- [Séance 2](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/02-developpement/) : base pédagogique des modules API, worker, stream et simulator.
- [Recette et barème](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/evaluation/recette-et-bareme/) : identifiants des exigences.
- Code livré : [modèles](../api/app/models.py), [schémas](../api/app/schemas.py), [routes](../api/app/routes.py), [services](../api/app/services.py), [lecture et validation CSV](../api/app/ingestion.py), [worker](../api/app/worker.py), [stream](../api/app/stream.py), [simulateur](../api/app/simulator.py), [interface](../web/app.js).
- [Maquettes textuelles annotées](maquettes-s1.md), avec les quatre états des trois listes.
- [Sources et contributions](SOURCES.md) et [journal](journal.md).
