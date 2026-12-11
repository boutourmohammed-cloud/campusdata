# Recette — séances 1 et 2

**Responsable :** Mohammed Boutour. **Version documentaire :** 11 décembre 2026.  
**Périmètre :** conception, API, ingestion CSV, interface et tests locaux du starter reçu. Les étapes Compose complet, Kubernetes, cloud et publication d'images appartiennent aux séances ultérieures.

## 1. Comment lire les preuves

Trois contextes restent séparés :

| Contexte | Ce qu'il atteste | Ce qu'il n'atteste pas |
|---|---|---|
| Poste Windows de Mohammed, 26 novembre 2026 | Commandes PowerShell, API locale, PostgreSQL Docker et worker exécutés sur le poste ; deux rapports JSON reçus avec le projet. | État actuel des processus, résultats de commandes interrompues, nouvelle interface ou suite de tests ajoutée après cette date. |
| Revue isolée Linux, 11 décembre 2026 | Exécution des tests sur les vrais modules backend de l'archive, avec PostgreSQL dédié et dépendances verrouillées. | Exécution de cette suite sur le poste Windows, passage réel par Docker Desktop, Kubernetes ou cloud. |
| Vérification navigateur de la version révisée | Contrôles décrits dans le rapport spécifique de l'interface, avec leurs conditions. | Parcours exécuté personnellement par l'étudiant ou déploiement sur son ordinateur. |

Aucun identifiant de commit ni digest d'image n'était joint à l'archive. Les empreintes SHA-256 du rapport automatisé relient les résultats au code testé. Après publication, l'historique Git permettra de situer la livraison ; aucun commit antérieur n'est fabriqué ici.

### Fichiers conservés

- [Doublon et statistiques — Windows](preuves-s2/duplicate-d6349cd7-df39-4ef7-a344-4dd4a07a0c52.json), enregistré le 26 novembre 2026 à 12:32:04, fuseau +01:00.
- [Qualité et en-tête — Windows](preuves-s2/qualite-184e7a1b-6cf0-4f28-9562-0c80070a7c62.json), enregistré le 26 novembre 2026 à 12:36:58, fuseau +01:00.
- [Validation automatisée API et worker — Linux](preuves-s2/validation-linux.json).
- [Validation de l'interface](preuves-s2/validation-interface.json).

Les deux fichiers Windows sont conservés sans transformation. Ils enregistrent des réponses de l'API, sans mot de passe ni contenu de `.env`.

## 2. Résultats réellement observés sur Windows

| Exigence | Action observée | Résultat observé | Preuve et portée |
|---|---|---|---|
| Initialisation SQL | Exécuter `app.init_db` deux fois puis inspecter les relations. | Trois tables présentes ; unicité de mesure, bornes et FK en cascade affichées. | Sortie terminal communiquée ; aucune copie autonome de cette sortie dans l'archive. |
| F10 | Envoyer le CSV de référence. | Dépôt `pending`, compteurs `null`, identifiant attribué. | Sortie terminal communiquée. L'en-tête HTTP `Location` n'a pas été conservé dans cette observation. |
| F13 | Faire traiter le premier CSV de référence. | `succeeded` ; total 63, acceptées 63, rejetées 0, doublons 0 ; jeu à 63. | Sortie terminal communiquée pour `bab3c4db-ab75-4694-bdc2-ee9b9a83f290`. Le jeu à 63 apparaît aussi dans la preuve de doublon. |
| F14 | Traiter le fichier mixte dans un nouveau jeu. | `succeeded` ; total 12, acceptées 4, rejetées 7, doublons 1 ; raisons aux lignes 5, 6, 7, 8, 9, 10, 12. | JSON qualité, clé `mixed_file` ; jeu final à 4. |
| F15 | Redéposer le fichier de référence dans le même jeu. | `succeeded` ; total 63, acceptées 0, rejetées 0, doublons 63 ; jeu toujours à 63. | JSON doublon, clés `ingestion` et `dataset`. |
| F16 | Traiter le fichier avec en-tête invalide. | `failed`, `Invalid header` ; jeu toujours à 4 mesures. | JSON qualité, clés `invalid_header` et `final_dataset`. |
| F17 | Envoyer un fichier de 30 lignes invalides puis lire son rapport. | Le bloc de commandes a expiré avant d'afficher le résultat. | **Non confirmé sur Windows** ; aucun rapport final reçu. |
| F20 | Relancer le dépôt à en-tête invalide puis exécuter le worker. | Même bloc interrompu par le délai HTTP ; état intermédiaire et résultat final non reçus. | **Non confirmé sur Windows** ; ne pas déduire une absence de mutation du timeout. |
| F23 | Lire les indicateurs du jeu à 63 mesures. | Trois salles, 21 mesures chacune, valeurs ci-dessous. | JSON doublon, clé `statistics`. |
| F26, partiel | Lire live et ready avec la DB disponible. | Réponses 200 observées. | Les pannes DB et l'absence de table n'ont pas été provoquées sur ce poste dans les preuves reçues. |
| F27 | Lire `/api/version`. | 200, `{"version":"dev"}`. | Sortie et capture Swagger communiquées. |

### Indicateurs du jeu témoin

Jeu : `65f5ccdb-0dff-45df-83f8-8c65a0f3fb82`. Source : JSON doublon, `statistics.rooms`.

| Salle | Mesures | CO₂ moyen | CO₂ min | CO₂ max | Température moyenne | Humidité moyenne | Dernier instant UTC |
|---|---:|---:|---:|---:|---:|---:|---|
| A101 | 21 | 636,1 | 430 | 1092 | 20,3 | 44,2 | 2026-10-05 16:00:00Z |
| A102 | 21 | 735,0 | 480 | 1304 | 20,5 | 44,9 | 2026-10-05 16:00:00Z |
| B201 | 21 | 843,4 | 520 | 1572 | 20,7 | 45,8 | 2026-10-05 16:00:00Z |

## 3. Tests automatisés sur le backend livré

**Résultat du 11 décembre 2026 : 90 tests réussis, 0 échec, 0 erreur, 0 test ignoré. Ruff réussit également.** La suite émet un avertissement de dépréciation lié aux dépendances Starlette/httpx ; il ne s'agit pas d'un échec de test. Source : [rapport Linux](preuves-s2/validation-linux.json).

L'environnement est Linux isolé, Python **3.12.16**, PostgreSQL **17.12**, base **`campus_test`**. Les versions des dépendances sont conservées dans `api/requirements-dev.lock` et enregistrées dans le rapport. Les modules `api/app/` testés sont identiques à ceux de l'archive reçue ; les tests ont été ajoutés dans `api/tests/`.

### Isolation

Avant la collecte des tests, la configuration refuse une URL absente, une base autre que `campus_test` et un autre pilote que `postgresql+psycopg`. Ces trois refus ont été exécutés et enregistrés dans le rapport. Les fixtures créent/nettoient les données de cette base dédiée ; elles ne ciblent pas la base de travail `campus`.

La méthode de lancement sur le poste est décrite dans le [README](../README.md). Le fait que la suite passe dans l'environnement de revue n'autorise pas à la déclarer exécutée sur Windows.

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

**F17 et F20 sont donc validés dans cette suite Linux.** La tentative Windows de novembre demeure un incident distinct dont le résultat exact n'est pas connu.

## 4. Interface et parcours navigateur

La page reçue affichait « Interface à réaliser en séance 2 ». La version révisée fournit le parcours de création, sélection, dépôt, suivi, rapport, relance, statistiques et suppression.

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

Les [deux vues annotées dans l'architecture](architecture.md#deux-vues-réalisées-et-annotées) montrent la création et le jeu traité. Les captures proviennent de cette vérification du 11 décembre, pas du poste Windows de Mohammed.

### Reprise de la version révisée sur Windows

Les exigences à contrôler lors de la reprise sur le poste sont :

| Domaine | Contrôle de reprise sur Windows | Résultat attendu |
|---|---|---|
| Parcours complet | Créer un jeu au nom unique, déposer le CSV, laisser tourner le worker, recharger la page. | Même jeu, 63 mesures, rapport final et indicateurs persistés. |
| États | Afficher un jeu vide, un dépôt en attente et une erreur réseau. | Messages distincts ; boutons utilisables après l'erreur. |
| Erreurs et relance | Déposer l'en-tête invalide puis relancer son dépôt. | `failed` lisible ; relance puis nouvel échec tant que le même fichier reste invalide. |
| Filtres | Choisir A101 et une période, puis une période inversée. | Sous-ensemble correct ; erreur lisible pour la période invalide. |
| Accessibilité | Naviguer avec Tab et Entrée ; afficher un nom contenant `<b>`. | Focus visible, libellés accessibles, balises affichées comme texte. |
| Suppression | Annuler puis confirmer la suppression d'un jeu créé pour l'essai. | Annulation sans mutation ; suppression confirmée et retrait de la liste. |

Cette table est une procédure de reprise, pas une preuve d'exécution sur le poste. Les jeux témoins de novembre n'ont pas besoin d'être supprimés pour la démonstration.

## 5. Limites et suites à donner

| Point | État et conséquence |
|---|---|
| Timeout Windows pendant F17/F20 | Cause non établie. La procédure de diagnostic est dans le runbook ; lire l'état existant avant de répéter un POST. |
| Nouvelle version sur Windows | Les fichiers révisés doivent être installés puis le parcours local relancé. Les preuves Linux ne garantissent pas la configuration du proxy Docker Desktop. |
| Worker interrompu après réservation | Un dépôt peut rester `running`. Il n'existe pas de récupération automatique ni de relance publique de cet état. |
| API sans authentification | Prototype local. Le champ `owner` ne contrôle pas les permissions. |
| GitHub privé | Le professeur doit disposer d'un accès au dépôt ; le lien seul ne donne pas cet accès. L'envoi du lien ne valide pas les fonctionnalités. |
| Étapes ultérieures | Compose complet, Kubernetes, cloud, sauvegarde/restauration et publication d'images ne sont pas déclarés exécutés. Ils ne font pas partie de cette remise S1–S2. |

## Références

- [Recette et barème du support](https://mtbinds.github.io/AIVANCITY-PROJECT/projet/evaluation/recette-et-bareme/) pour les identifiants F.
- [Architecture du code livré](architecture.md), [journal](journal.md) et [provenance](SOURCES.md).
- Les résultats ci-dessus portent sur le périmètre et les environnements annoncés ; ils ne constituent pas une estimation de note.
