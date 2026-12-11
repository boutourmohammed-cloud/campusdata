# Maquettes de CampusData — séances 1 et 2

**Responsable : Mohammed Boutour · 11 décembre 2026**

Ces deux maquettes **en texte**, format autorisé par la [séance 1](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/01-conception/), formalisent l'interface après son implémentation. Les données sont des exemples choisis pour expliquer le comportement attendu. Elles ne constituent ni des captures d'exécution ni une preuve de test. Les [captures réelles et leurs annotations](architecture.md#deux-captures-réelles-annotées) et la [recette](recette.md) sont distinctes.

Les numéros **A1–A4** et **B1–B6** servent uniquement aux annotations de ce document. Ils ne sont pas des boutons supplémentaires de l'application. Les libellés de boutons sont en gras ; les messages visibles sont entre guillemets. Chaque liste possède ci-dessous ses quatre états : **chargement, vide, données, erreur**.

## Écran A — Liste des jeux et création

### Maquette de la vue initiale

| Colonne de gauche : gestion des jeux | Zone principale : accueil |
|---|---|
| **A1 — Jeux de données · 0** | **CampusData — Mesures des salles** |
| « Aucun jeu de données. Créez votre premier jeu ci-dessous. » | « Vos données, salle par salle. » · bouton **Actualiser** |
| **A2 — Nouveau jeu** | **A4 — Choisissez un jeu de données** |
| Nom du jeu, obligatoire : `Salles campus` | « Créez un jeu ou sélectionnez-en un dans la liste pour déposer un fichier CSV, suivre son traitement et explorer les mesures. » |
| Responsable, obligatoire : `Mohammed` | Parcours annoncé : **01 Créer un jeu · 02 Déposer un CSV · 03 Lire les résultats** |
| Description, facultative : `Campagne du bâtiment A` | Aucun rapport ni indicateur tant qu'un jeu n'est pas sélectionné. |
| Bouton **Créer le jeu** | **A3 — Zone de message** : succès ou erreur de la dernière action, sous le titre de la page. |

### A1 — Les quatre états de la liste des jeux

| État | Contenu visible dans la liste | Action et annotation |
|---|---|---|
| **Chargement** | Titre **Jeux de données** ; « Chargement des jeux de données… » | La zone annonce son activité (`aria-busy`). Un premier chargement ne présente pas une liste vide comme résultat définitif. |
| **Vide** | Compteur **0** ; « Aucun jeu de données. Créez votre premier jeu ci-dessous. » | Le formulaire A2 est accessible. L'état vide est un succès de lecture, pas une erreur. |
| **Données** | **Salles campus** — Mohammed · **63 mesure(s)** ; **Essai qualité** — Mohammed · **4 mesure(s)** | Chaque jeu est un bouton. Le jeu choisi est marqué comme sélectionné ; un clic ouvre l'écran B. L'ordre est la date de création décroissante. |
| **Erreur** | « Connexion à l'API impossible. Vérifiez que l'API et son proxy sont démarrés. » | Bouton **Actualiser** accessible. Lors d'un premier chargement, aucun faux jeu n'est créé. Lors d'un rafraîchissement, une ancienne liste peut rester visible avec l'erreur : elle ne constitue pas un résultat actualisé. |

### A2–A4 — Annotations de fonctionnement

- **A2 — Créer** : les champs conservent leurs libellés ; le nom accepte 3 à 120 caractères après retrait des espaces, le responsable 2 à 60 et la description au plus 2 000. Le bouton devient indisponible pendant l'envoi pour éviter un double clic. Une création réussie ouvre le jeu créé.
- **A3 — Erreur de création** : pour un nom déjà pris, le bandeau affiche « Ce nom de jeu de données existe déjà. » Les champs restent remplis afin de corriger seulement le nom. Le professeur peut relier ce cas à US01 et au code HTTP 409.
- **A3 — Requête incertaine** : après une coupure pendant un envoi, le message demande d'actualiser avant de répéter l'opération, car celle-ci a pu être enregistrée. L'interface ne rejoue pas automatiquement la création.
- **A4 — Sans sélection** : le texte d'aide reste affiché ; on ne peut pas déposer de CSV sans savoir à quel jeu il sera rattaché. Sur un écran étroit, les zones passent l'une sous l'autre, dans le même ordre de lecture.

## Écran B — Jeu, dépôts et indicateurs

### Maquette de la vue avec données

| Zone de la page | Exemple de contenu visible | Annotation |
|---|---|---|
| **B1 — Jeu sélectionné** | **Salles campus** · Responsable : Mohammed · **63 mesure(s) enregistrée(s)** · bouton **Supprimer le jeu** | Le titre désigne le jeu auquel toutes les actions suivantes s'appliquent. La suppression ouvre un dialogue qui nomme ce jeu et annonce la suppression de ses dépôts et mesures. |
| **B2 — Déposer des mesures** | Fichier CSV : `mesures-salles-2026-10-05.csv` · bouton **Déposer le fichier** · indication **CSV · 1 Mio max.** | « Le fichier est reçu puis traité en arrière-plan. Un dépôt “En attente” n'a pas encore été analysé. » Le format exact et les bornes métier sont accessibles dans une section dépliable. |
| **B3 — Suivre les dépôts** | Bouton **Actualiser les dépôts** ; tableau **Fichier · Déposé le · Statut · Résultat · Rapport** | Exemple de ligne : `mesures-salles-2026-10-05.csv` · **Terminé** · **0 acceptée(s) · 0 rejetée(s) · 63 doublon(s)** · **Voir le rapport**. |
| **B4 — Rapport du dépôt sélectionné** | **Lignes lues 63 · Acceptées 0 · Rejetées 0 · Doublons 63** | Le second dépôt du fichier de référence ajoute zéro mesure. Le rapport est lié au dépôt sélectionné, pas nécessairement au plus récent lors des actualisations. |
| **B5 — Explorer les mesures** | Salle : vide (**Toutes les salles**) · Depuis : vide (**inclus**) · Jusqu'à : vide (**exclu**) · **Filtrer** · **Réinitialiser** | Les dates saisies utilisent le fuseau du navigateur ; les requêtes utilisent des instants avec fuseau. |
| **B6 — Résultats par salle** | **3 salle(s) · 63 mesure(s)** | Tableau des agrégats ci-dessous ; ses lignes changent selon les filtres B5. |

Exemple illustratif du tableau B6, avec les valeurs de référence attendues :

| Salle | Mesures | CO₂ moyen, ppm | CO₂ min., ppm | CO₂ max., ppm |
|---|---:|---:|---:|---:|
| A101 | 21 | 636,1 | 430 | 1 092 |
| A102 | 21 | 735,0 | 480 | 1 304 |
| B201 | 21 | 843,4 | 520 | 1 572 |

L'écran réel contient aussi température moyenne, humidité moyenne et dernière mesure. Ces colonnes ne sont pas remplacées par une valeur inventée dans la maquette.

### B3 — Les quatre états de l'historique des dépôts

| État | Contenu visible dans l'historique | Rapport et action |
|---|---|---|
| **Chargement** | « Chargement des dépôts… » | À la première ouverture du jeu, le tableau et le rapport sont masqués jusqu'à réception des données. Le bouton **Actualiser les dépôts** permet de consulter à nouveau. |
| **Vide** | « Aucun dépôt pour ce jeu. » | Aucun rapport fictif n'apparaît. B2 reste disponible pour le premier CSV. Un jeu vide n'est pas en erreur. |
| **Données** | `mesures-salles-2026-10-05.csv` · **Terminé** · **63 acceptées · 0 rejetée · 0 doublon** · **Voir le rapport** | Le clic affiche B4. Un dépôt actif montre **En attente** ou **En cours** et « Rapport en attente », avec des tirets pour les compteurs non encore calculés. |
| **Erreur** | « La base de données est indisponible. Réessayez après son redémarrage. » | **Actualiser les dépôts** relance la lecture après rétablissement. Un historique précédemment chargé peut rester visible ; le message annonce que son actualisation a échoué. Les compteurs ne deviennent pas artificiellement zéro. |

**Erreur métier visible dans B4, distincte d'une erreur de lecture :** un dépôt peut être correctement chargé mais porter le statut **Échec**, avec « En-tête CSV invalide. Vérifiez le nom et l'ordre des cinq colonnes. » Le bouton **Relancer ce dépôt** n'apparaît que pour `failed`. La relance reprend le même contenu ; sans changement de contenu ou de règle, le même en-tête sera encore refusé. Annuler la suppression de B1 n'envoie aucune requête.

Un CSV partiellement invalide peut rester **Terminé** : son tableau d'erreurs affiche, par exemple, **Ligne 5 — CO₂ invalide (entier entre 250 et 10 000 ppm)**. Il indique le nombre de détails affichés et leur limite de 20. Si la liste d'erreurs est vide, cette section est masquée ; si le rapport est encore attendu ou sa lecture échoue, elle suit l'état de B3 et ne présente pas des erreurs inventées.

### B6 — Les quatre états de la liste des indicateurs

| État | Contenu visible sous les filtres | Action et annotation |
|---|---|---|
| **Chargement** | « Chargement des indicateurs… » | Les anciennes lignes sont masquées pendant la requête ; les résultats d'un ancien filtre ne sont pas présentés comme ceux du nouveau. |
| **Vide** | **0 salle(s) · 0 mesure(s)** ; « Aucune mesure ne correspond à ce filtre. » | Les filtres restent visibles. **Réinitialiser** permet de revenir à tous les instants et toutes les salles. |
| **Données** | **3 salle(s) · 63 mesure(s)** ; lignes A101, A102, B201 comme dans l'exemple ci-dessus. | En filtrant `A101`, seule cette salle reste affichée. Les unités figurent dans les en-têtes ; le nombre affiché est celui des mesures correspondant au filtre. |
| **Erreur** | « La date de début doit précéder strictement la date de fin. » | Aucun tableau de résultat n'est affiché pour cette période invalide. L'utilisateur corrige la date puis utilise **Filtrer**, ou choisit **Réinitialiser**. Une erreur réseau s'affiche au même endroit avec son propre motif. |

Les états de B3 et B6 sont indépendants : une erreur d'historique n'est pas une preuve d'absence de mesures. Les commandes et filtres restent identifiables au clavier, les messages d'erreur sont annoncés aux technologies d'assistance, et les tableaux sont contenus dans une zone défilable sur un petit écran.

### Variante de B — Le flux de capteurs

Le flux réutilise la même vue. Le jeu s'appelle **Flux capteurs (Kafka)**, son responsable **Capteurs**, et l'historique contient le rapport **kafka:campus.measurements**. Exemple contractuel après les 30 premiers messages d'un flux neuf :

| Zone | Contenu attendu |
|---|---|
| B1 | **Flux capteurs (Kafka) · 24 mesure(s) enregistrée(s)** |
| B3 | `kafka:campus.measurements` · **Flux continu** · **24 acceptées · 3 rejetées · 3 doublons** · **Voir le rapport** |
| B4 | **Rapport du flux** · **Messages lus 30 · Acceptées 24 · Rejetées 3 · Doublons 3** ; explication des compteurs cumulés et bouton **Actualiser les dépôts**. |
| Erreurs de B4 | Colonnes **Message reçu · Motif** : `Invalid co2_ppm`, `Invalid message`, `Invalid humidity_pct`, chacun associé à son rang réel de traitement. L'interface traduit les motifs ; la table représente ici les valeurs du contrat. |
| B5–B6 | Les mêmes filtres et agrégations portent sur les mesures réellement insérées. |

Le numéro de message indique l'ordre cumulatif de traitement ; ce n'est pas un offset ni une garantie d'ordre entre partitions. Le rapport reste `succeeded` et ses compteurs continuent d'évoluer. Le libellé **Flux continu** évite de laisser croire que le flux est terminé. Aucune relance CSV n'est proposée pour ce rapport. L'utilisateur actualise pour lire les nouveaux messages ; le suivi automatique des CSV n'est pas un abonnement Kafka.

## Correspondance avec les exigences

| Exigence de conception S1 | Illustration dans ce document |
|---|---|
| Deux écrans annotés | Écran A : liste et création ; écran B : jeu, dépôts et indicateurs. |
| Quatre états pour chaque liste | A1 pour les jeux, B3 pour les dépôts, B6 pour les indicateurs. |
| Au moins un état d'erreur visible | Erreur API dans A1 ; nom déjà pris en A3 ; indisponibilité DB en B3 ; dates invalides en B6. |
| Réception distincte du traitement | B2 et B3 : `pending` affiche « En attente » et aucun compteur calculé. |
| Rejets, doublons et relance | B4 : rapport, détails bornés et action réservée à `failed`. |
| Flux Kafka compréhensible | Variante B : rapport permanent, compteurs de messages, actualisation et erreurs du flux. |

Référence de cohérence : [HTML de l'interface](../web/index.html), [comportements de l'interface](../web/app.js) et [contrat de données et HTTP](architecture.md).
