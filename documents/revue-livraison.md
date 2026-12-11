# Revue du projet reçu — 11 décembre 2026

**Remise concernée : séances 1 et 2.** La revue porte sur l'archive du vrai projet Windows de Mohammed, puis sur sa version révisée. Elle ne s'appuie pas uniquement sur les captures Swagger ni sur le dépôt GitHub encore vide au moment de la réception.

## Constat sur l'archive reçue

| Partie | État reçu | Travail dans la version révisée |
|---|---|---|
| API et worker | Modules métier présents ; ingestion, doublons et qualité déjà observés sur le poste. | Modules CSV/API conservés et vérifiés avec des tests métier intégrés au dépôt. |
| Flux Kafka S2 | Absent de la version reçue alors que le support consulté le 11 décembre comporte F32–F34. | Consommateur transactionnel, simulateur, service de développement et rapport d'interface ajoutés ; attribution au code du cours conservée. |
| Interface | Une page annonçait « Interface à réaliser en séance 2 » ; `app.js` contenait un plan sans implémentation. | Interface française implémentée pour les jeux, dépôts, rapports, relance et indicateurs. |
| Tests | Deux tests de santé seulement. | Suite de 126 tests sur PostgreSQL dédié, garde de cible avant collecte et vérification de contraintes/transactions/flux. |
| Documentation | README de starter, trames vierges et copie du texte de la séance 1 dans l'architecture. | Onze US, critères positifs et erreurs, maquettes et leurs douze états de listes, quatre décisions ; README opérationnel, journal factuel, recette et runbook local. |
| Preuves | Deux JSON Windows : doublon/statistiques et qualité/en-tête. | Preuves originales conservées ; rapports de revue ajoutés séparément. |
| Prise en main | Plusieurs commandes manuelles avec variables propres au terminal. | Lanceur local `scripts/campus.py` pour préparer et démarrer les composants sans afficher les secrets. |
| Infrastructure ultérieure | Modèles Compose complet, Kubernetes et CI présents. | Conservés comme supports ; aucun résultat de ces séances n'est revendiqué dans la remise S1–S2. |

## Vérification obtenue

Le [rapport backend](preuves-s2/validation-linux.json) établit **126 tests réussis** sous Python 3.12.16 et PostgreSQL 17.12 dans un environnement Linux isolé, avec installation neuve des dépendances verrouillées et vérification des empreintes. Ruff réussit. La suite comprend le plafond de 20 erreurs détaillées pour 30 rejets, la relance d'un dépôt échoué, les invariants d'idempotence et de transaction, ainsi que 36 cas Kafka. Le rapport du flux vérifie séparément le passage par un broker réel : les clients contrôlés des tests unitaires ne sont pas présentés comme une validation de réseau.

L'interface a passé **17 cas navigateur** avec l'API, le worker et PostgreSQL réels ; [le rapport interface](preuves-s2/validation-interface.json) distingue les pannes réseau et l'avancement d'horloge simulés. Le serveur statique utilisé pour conserver la même origine ne constitue pas un test de Nginx ou Docker Desktop. Les résultats automatiques de revue ne sont pas présentés comme une nouvelle exécution sur le poste Windows. Les anciens rapports Windows restent visibles dans [la recette](recette.md).

La [recette Kafka réelle](preuves-s2/validation-kafka.json) complète cette vérification : **30/24/3/3** pour F34, affichage dans le navigateur, arrêt réel de PostgreSQL puis reprise du message en attente, relecture depuis un nouveau groupe sans mesure supplémentaire. Le broker Apache Kafka 4.1.0 utilise Java 21 dans l'environnement Linux isolé. Les compteurs cumulés après les essais complémentaires sont distingués du premier résultat contractuel.

## Points de remise

- Suivre le README pour vérifier la version révisée sur le poste, notamment le passage du navigateur par Nginx et la présence du worker.
- Publier les fichiers source, tests, données fictives et documents ; conserver `.env` et `.venv` hors Git.
- Ouvrir le dépôt GitHub après publication et vérifier que le README et les dossiers sont présents à sa racine.
- Vérifier que le lien public du dépôt est accessible avant de le transmettre au professeur.
- Expliquer les décisions du code et l'assistance reçue, documentée dans [SOURCES.md](SOURCES.md) et [journal.md](journal.md).

La réalisation S1–S2 est distinguée des séances suivantes. Cette revue fournit des éléments vérifiables pour la remise ; elle ne prédit pas la note du professeur et ne certifie pas un déploiement non exécuté.
