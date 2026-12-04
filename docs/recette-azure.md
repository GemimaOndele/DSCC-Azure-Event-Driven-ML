# Cahier de recette Azure — DSCC (Issue #11)

Version initiale du 28 novembre 2026, consolidée le 4 décembre à partir de l'état et des preuves de l'Issue #11. Les statuts distinguent explicitement les tests locaux, les observations Azure et les scénarios Azure non exécutés. Ce cahier reprend les identifiants E01–E11 du plan technique tests/e2e/README.md (PR #22). Il constitue une annexe du rapport Word collaboratif, non une autorisation de déploiement.

## Attribution des contributions

| Lot | Responsable | Périmètre |
|---|---|---|
| R1 | Elias | Modèle ML et API |
| R2 | Aminata | Pipeline événementiel |
| R3 | Gémima | Infrastructure Azure et CI/CD |
| R4 | Omar | Observabilité, dashboard et coûts |

Cette attribution décrit les lots de contribution ; elle ne remplace pas les opérateurs et contributeurs associés aux preuves individuelles ci-dessous.

## Conditions d'entrée et ordre d'exécution

1. Toute opération de provisionnement ou de déploiement reste soumise à une autorisation distincte de la propriétaire. Vérifier l'inventaire, le Free Tier, le budget et les droits avant toute opération ; arrêter en cas d'écart. Cette PR documentaire ne lance aucune opération Azure.
2. Les droits de données doivent rester limités au périmètre et à l'opération nécessaires. Les rôles de gestion Reader/Contributor ne garantissent pas les accès aux données.
3. Distinguer les tests locaux (pytest, Docker, Azurite, CI et validations statiques) de la recette exécutée sur les ressources Azure. Une réussite locale ne valide pas un scénario Azure.
4. Ne lancer aucun test de panne, changement RBAC à chaud, déploiement ou nettoyage sans autorisation explicite. Ne pas perturber les ressources actuellement fonctionnelles.
5. Les statuts ci-dessous reflètent les preuves rapportées dans l'Issue #11 au 04/12 ; les réserves restent ouvertes tant que les preuves complémentaires ne sont pas ajoutées et revues.

## Matrice de recette E01–E11

| ID | Action / résultat attendu | Preuve / environnement | Responsable de recette | État consolidé au 04/12 |
|---|---|---|---|---|
| E01 | Déposer un CSV synthétique unique ; résultat versionné et métadonnée persistée | Azure : premier essai 66 s après timeout/reprise ; deux essais à chaud distincts en 30 s et 15 s, résultat/recent concordants, modèle 1.2.0 | Gémima + Aminata | **PASS à chaud, réserve à froid/SLA** : les deux essais à chaud atteignent l'objectif ; conserver le premier essai à 66 s, sans garantie à froid |
| E02 | CSV invalide ; rejet JSON, aucune inférence ni valeur brute exposée | Azure : rejet, zéro output/recent, logs dispatcher seul, aucun appel modèle/worker sur la fenêtre vérifiée | Gémima | **PASS Azure** |
| E03 | Injection isolée HTTP 503 ; cinq livraisons puis poison, aucune sortie de succès ; restauration | Local : test Azurite rapporté le 04/12. Azure : injection 503 et poison non démontrés | Aminata + Gémima | **Test local rapporté ; Azure non exécuté**. Ne pas présenter le test Azurite comme une preuve Azure |
| E04 | Rejouer le même événement/ETag ; une sortie canonique et une métadonnée | Azure : un rejeu individuel et trois rapprochés, quatre doublons ignorés, JSON canonique et métadonnée inchangés | Gémima | **PASS Azure avec portée limitée** : rejeu après traitement réussi démontré ; concurrence lors du premier traitement d'un fichier inédit non prouvée |
| E05 | Remplacer le blob puis rejouer l'ancien événement ; préserver les deux versions sans nouvelle inférence obsolète | Azure : deux ETags et deux clés/résultats distincts ; JSON V1 préservé | Gémima + Aminata | **PARTIEL Azure** : le traitement des deux versions est observé ; le scénario d'événement ancien devenu obsolète sans nouvelle inférence reste à prouver |
| E06 | Nouveau lot valide ; dashboard actualisé automatiquement après persistance, KPI concordants | Azure : origine CORS exacte et HTTP 200 vérifiés ; configuration réelle publiée ; nouveau lot persisté et visible. Preuve navigateur sans clic Actualiser et concordance KPI encore attendues | Omar | **PARTIEL Azure** |
| E07 | Déploiement approuvé ; /health, /version et présence des Functions vérifiés | Azure : run de déploiement réussi, API préservée, Functions dispatcher/worker/recent vérifiées | Gémima + Aminata | **PASS Azure** |
| E08 | Observer après inactivité ; zéro réplica si la configuration le permet | Azure : état à zéro observé ; durée exacte de la fenêtre d'inactivité non chronométrée | Aminata | **OBSERVÉ Azure, fenêtre à documenter** ; ne pas assimiler l'observation à une mesure complète de scale-to-zero |
| E09 | Déclencher l'alerte avec trafic synthétique autorisé ; KQL, état Fired et e-mail observés | Azure : KQL, seuil dépassé, alerte Fired et notification métier documentés | Omar | **PASS Azure** |
| E10 | Vérifier coûts au RG, RBAC et absence de secrets ; respecter l'enveloppe | Azure : coût MTD rapporté 0,01332416 EUR / budget 4 EUR, contrôles Storage/Cosmos, identité runtime et Contributor GitHub au RG ; Secret Scanning 0 alerte. Push Protection non vérifiée ; facturation différée possible | Équipe | **Contrôles validés avec réserves** : coût provisoire et contrôles observés ; ne pas prétendre à une vérification complète de Push Protection ni à un coût final |
| E11 | Comparer digest GHCR approuvé, révision Container Apps et release ID /version | Azure : digest approuvé, révision à 100 % du trafic et version IBM 1.2.0 concordants | Gémima + Elias | **PASS Azure** |

## Lecture des statuts

- **PASS Azure** signifie que les preuves d'exécution Azure correspondantes sont rapportées dans l'Issue #11 ; cela ne valide pas automatiquement les autres scénarios.
- **PARTIEL**, **OBSERVÉ** et **PASS avec réserve** conservent les limites explicitement indiquées dans la matrice.
- **Test local rapporté** désigne un test hors Azure (notamment Azurite) et ne doit jamais être présenté comme une recette cloud.
- Les tests hors cloud de la CI, les tests pytest, Docker, les validations Bicep et les contrôles statiques ne remplacent pas les preuves E01–E11 exécutées sur Azure.

## Réserves sur les droits d'utilisation et la diffusion des artefacts

Les droits doivent rester distingués par source et par artefact. La source IBM utilisée pour le modèle 1.2.0 est documentée séparément sous Apache-2.0 ; cette licence ne couvre pas le classeur DSCC/PwC-Forage ni les artefacts historiques 1.1.0 dérivés de ce classeur. Les autorisations écrites relatives à l'usage pédagogique du classeur, à son téléchargement automatisé et à la diffusion des artefacts dérivés ne sont pas établies dans le dossier R1. Le texte de licence IBM et les notices ne sont pas attestés comme embarqués dans l'image 1.2.0 déjà publiée. Ne pas interpréter une validation CI, une empreinte, une publication technique ou une fusion comme une autorisation juridique. Ne pas télécharger à nouveau le classeur, réentraîner ou republier les artefacts historiques sans autorisation écrite et décision explicite du propriétaire. Ne pas écraser les tags immuables existants ; toute correction de packaging exige une nouvelle version approuvée.

## Fiche de résultat à recopier dans le Word partagé

| Champ | Valeur à renseigner |
|---|---|
| Scénario / date UTC / opérateur | |
| SHA / version du modèle / environnement (local ou Azure) | |
| Identifiant du fichier synthétique | |
| Résultat attendu / résultat observé | |
| Durée / statut PASS, FAIL, PARTIEL ou BLOQUÉ | |
| Capture ou lien de preuve interne | |
| Incident, correction, restauration éventuelle | |

Les preuves doivent être datées, expurgées et ne contenir aucune donnée client, jeton, secret, adresse personnelle ou identifiant d'abonnement. Les preuves détaillées non publiques restent dans l'espace autorisé ; le dépôt public ne doit contenir qu'un état synthétique approuvé. Ne pas clôturer l'Issue #11 ni la recette globale sur la base de cette consolidation : E03 Azure, la partie restante de E05, la preuve de refresh de E06, la fenêtre d'inactivité E08 et les réserves de E01/E10 demeurent à traiter. Le coût affiché est provisoire et la facturation peut être différée. Tout nettoyage post-soutenance exige une autorisation distincte et une preuve d'absence des ressources.
