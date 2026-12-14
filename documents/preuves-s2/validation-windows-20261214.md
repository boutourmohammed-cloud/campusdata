# Validation locale Windows — 12 et 14 décembre 2026

## Résultats établis

Les commandes ont été exécutées par **Mohammed Boutour sur son poste Windows**, puis les sorties, la capture et les fichiers ci-dessous ont été transmis pour compléter la remise S1–S2. Ce document synthétise ces observations ; les fichiers originaux sont conservés sans modification de leur contenu ni de leur encodage.

| Contrôle | Observation | Preuve |
|---|---|---|
| Analyse Ruff et suite Python, 12 décembre | `All checks passed!` puis **126 tests réussis, 1 avertissement, 27,98 s** | [Journal original des tests](tests-windows-20261212-195147.txt) |
| Premier dépôt CSV dans l'interface, 12 décembre à 12:52 | **63 acceptées, 0 rejetée, 0 doublon**, statut « Terminé » | [Capture de l'interface Windows](csv-interface-windows-20261212.png) |
| Second dépôt du même CSV, 12 décembre à 12:53 | **0 acceptée, 0 rejetée, 63 doublons**, statut « Terminé » | Même capture |
| Démonstration Kafka, 14 décembre | **30 messages lus : 24 acceptés, 3 rejetés, 3 doublons** ; **24 mesures en base**, 8 dans chaque salle | [Rapport JSON original](kafka-windows-20261214-141409.json) |
| Disponibilité à 14:14:09, heure de Paris, le 14 décembre | Six réponses HTTP 200, un broker Kafka accessible, code de sortie du diagnostic `0` | Même rapport JSON |

Le [manifeste SHA-256](windows-sources-20261214.sha256) permet de contrôler l'intégrité des trois fichiers sources. La capture a seulement été renommée pour obtenir un chemin explicite dans le dépôt. Les règles `.gitattributes` conservent les deux sorties textuelles originales octet pour octet lors d'un clonage.

## Environnement et exécution

Le dossier utilisé est `C:\Users\User\Downloads\CampusData_local\campusdata-main`, dans **Windows PowerShell 5.1**. Les sorties de démarrage communiquées montrent Python 3.12 dans `.venv`, PostgreSQL `postgres:17-alpine`, Nginx `nginxinc/nginx-unprivileged:stable-alpine` et Kafka `apache/kafka:4.1.0` dans Docker Desktop via `compose.dev.yaml`. L'API, le worker CSV et le consommateur Kafka s'exécutent avec Python sur le poste. Les adresses utilisées sont l'API sur `127.0.0.1:8000`, l'interface sur `127.0.0.1:8080` et le broker sur `127.0.0.1:9092`.

La procédure complète et commentée se trouve dans le [README](../../README.md). La présence de conteneurs PostgreSQL, Nginx et Kafka correspond au développement local ; la conteneurisation complète de l'application et le déploiement des séances suivantes ne sont pas déclarés réalisés ici.

## Tests Python et Ruff

Le fichier du 12 décembre a été produit avec la commande suivante, depuis la racine du projet et avec les dépendances déjà installées. Elle lance le contrôle Ruff puis les tests Python dans la base dédiée `campus_test` ; le lanceur ne nettoie pas la base de travail `campus`.

```powershell
& .\.venv\Scripts\python.exe .\scripts\campus.py test
```

Extraits exacts du journal reçu :

```text
Tests sur campus_test uniquement : ses tables de test seront reinitialisees.
All checks passed!
126 passed, 1 warning in 27.98s
```

L'avertissement `StarletteDeprecationWarning` concerne l'utilisation de `httpx` par le client de test Starlette. Il apparaît dans le journal et n'a pas fait échouer la suite. Cette livraison ne modifie pas les dépendances à la seule fin de faire disparaître cet avertissement.

Le journal original est encodé en **UTF-16**, tel qu'enregistré par PowerShell. Le télécharger si l'aperçu GitHub ne l'affiche pas correctement ; les lignes ci-dessus facilitent sa lecture sans remplacer l'original.

## Parcours CSV dans l'interface

La capture montre deux dépôts de `mesures-salles-2026-10-05.csv` : le premier accepte 63 mesures ; le second reconnaît les 63 lignes comme des doublons et n'ajoute aucune nouvelle mesure. Le rapport sélectionné affiche 63 lignes lues, 0 acceptée, 0 rejetée et 63 doublons.

![Deux dépôts CSV dans l'interface Windows : 63 mesures acceptées, puis 63 doublons](csv-interface-windows-20261212.png)

Les journaux API communiqués séparément identifient le jeu `cb45a8e1-85bc-47e0-80cc-e61bd8eb6864`, le premier dépôt `55f8ea42-3d54-4705-bb5d-110a92cbcd3e` et le second `06e66303-08af-4d20-9606-fb798ebbc774`. Ces identifiants ne sont pas visibles sur la capture. Elle établit les résultats des deux dépôts ; elle ne montre pas le compteur global du jeu ni une nouvelle exécution des 17 groupes de tests navigateur de la revue Linux.

## Démonstration Kafka réelle

Le rapport est enregistré le **14 décembre 2026 à 14:14:09,1961132 +01:00**. Il contient les identifiants suivants :

| Élément | Valeur |
|---|---|
| Topic | `campus.measurements.987d47f7e49a422f8a6002be5297c108` |
| Groupe | `campus-stream-987d47f7e49a422f8a6002be5297c108` |
| Jeu | `c540a232-506d-4adc-9d6f-4b9e87e50ef5` |
| Rapport cumulatif | `60674fa0-2d98-4286-9fe0-8c517db5bfaf` |
| Statut au moment de la lecture | `succeeded` |
| Total / acceptés / rejetés / doublons | `30 / 24 / 3 / 3` |
| Mesures stockées | `24` |

Les trois erreurs détaillées sont `Invalid co2_ppm` à la réception 4, `Invalid message` à la réception 15 et `Invalid humidity_pct` à la réception 27. Elles correspondent aux anomalies volontaires de la démonstration ; les trois doublons sont comptés séparément des rejets. L'identité `30 = 24 + 3 + 3` est respectée.

| Salle | Mesures | CO₂ moyen (ppm) | CO₂ minimum (ppm) | CO₂ maximum (ppm) |
|---|---:|---:|---:|---:|
| A101 | 8 | 947,0 | 547 | 1 367 |
| A102 | 8 | 919,6 | 670 | 1 246 |
| B201 | 8 | 1 015,1 | 670 | 1 326 |

Les trois comptes par salle totalisent bien les 24 mesures du jeu. Ces statistiques proviennent des lectures API présentes dans le JSON. Aucune capture de l'affichage Kafka sur le navigateur Windows n'est fournie avec ces preuves.

Le JSON est conservé dans son encodage **UTF-8 avec BOM** et avec ses fins de ligne originales. Son champ descriptif contient `reÃ§ues` ; cette anomalie de texte est présente dans le fichier reçu et n'a pas été corrigée dans la preuve. Les identifiants, compteurs et valeurs statistiques restent lisibles. Ces éléments seuls ne permettent pas d'attribuer l'anomalie à une étape précise d'encodage ou de décodage.

## Disponibilité après l'interruption signalée

Après les 30 messages, le terminal du consommateur a signalé un dépassement du délai de session et d'une requête, après environ **5 071 secondes sans réponse réussie du coordinateur**. La cause de cette interruption n'est pas établie par les sorties reçues. Le message annonce une révocation des partitions et une tentative de rejoindre à nouveau le groupe.

Le contrôle ultérieur enregistré dans le JSON établit que :

- `/health/live`, `/health/ready` et `/api/version` répondent chacun **HTTP 200** sur les ports **8000 et 8080** ;
- les métadonnées Kafka indiquent **un broker accessible** sur `127.0.0.1:9092` ;
- le diagnostic retourne **0** et les 24 mesures ainsi que le rapport 30/24/3/3 sont toujours lisibles.

Ce contrôle prouve la disponibilité retrouvée des services vérifiés et la présence des données. Il ne contient pas une inspection de l'état du groupe ni un nouveau message consommé après l'incident : la reprise effective de ce consommateur n'est donc pas affirmée. Le [runbook](../runbook.md#7-diagnostiquer-le-flux-kafka) explique comment reprendre avec les mêmes identifiants sans rejouer inutilement la démonstration.

## Périmètre de la validation

Cette preuve complète les résultats du [11 décembre sous Linux](validation-linux.json), du [navigateur Linux](validation-interface.json) et du [broker Kafka Linux](validation-kafka.json). Les essais avancés de coupure volontaire de PostgreSQL, de reprise et de relecture Kafka ainsi que les 17 groupes de tests navigateur conservent leur provenance Linux. Ils ne sont pas transformés en essais manuels Windows.

Le timeout historique du 26 novembre, lors du bloc combinant plafond d'erreurs et relance, reste documenté comme un incident dont le point d'échec n'a pas été déterminé. La nouvelle suite automatisée Windows est une validation distincte des comportements testés ; elle ne reconstitue pas rétroactivement cet incident.

La [recette](../recette.md), le [journal](../journal.md) et la [revue de livraison](../revue-livraison.md) situent ces observations dans la remise S1–S2. Aucune revue humaine extérieure, note garantie, exécution cloud, CI distante ou conteneurisation complète n'est revendiquée par ce compte rendu.
