# Preuves de release IBM 1.2.0 — 02 décembre 2026

> **Périmètre :** modèle IBM indépendant `1.2.0`, API et image privée GHCR.
> Cette fiche distingue les contrôles CI, la publication effectivement
> observée et le déploiement. Elle ne constitue pas un avis juridique.

## 1. Provenance et droits

| Élément | Valeur / état |
|---|---|
| Source | IBM `telco-customer-churn-on-icp4d`, commit [`d5371f5d83a446ad5673cbcca3b814b926491f8a`](https://github.com/IBM/telco-customer-churn-on-icp4d/tree/d5371f5d83a446ad5673cbcca3b814b926491f8a) |
| Fichier | `data/Telco-Customer-Churn.csv`, 7 043 lignes, 21 colonnes |
| SHA-256 | `16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91` |
| Git blob | `3de7a612d1609f25f21a455bda77948729369002` |
| Licence amont | Le dépôt IBM déclare Apache-2.0 ; la copie du texte est conservée dans [`third_party/licenses/IBM-APACHE-2.0.txt`](../third_party/licenses/IBM-APACHE-2.0.txt). |

`model/train_ibm_candidate.py` vérifie le SHA-256, l'identifiant Git blob, les
21 colonnes attendues, les 7 043 identifiants uniques et la répartition des
classes (`No=5174`, `Yes=1869`). Le candidat utilise les 19 variables du
contrat ; `customerID` et `Churn` ne sont pas des entrées. Le CSV n'est pas
versionné. Depuis cette mise à jour, les URL de téléchargement des deux
workflows IBM pointent sur le commit ci-dessus plutôt que sur `master`.

Cette source est indépendante du classeur DSCC/PwC-Forage. La licence IBM
n'établit aucun droit sur le classeur ni sur les artefacts historiques `1.1.0`
entraînés à partir de celui-ci. La publication privée de `1.2.0` est attestée
ci-dessous et le commentaire de clôture de [l'issue #8](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/8#issuecomment-7329566906)
consigne le contrôle opérateur du package privé. La référence détaillée de la
décision de droits n'est pas publiée dans ce dépôt ; elle doit rester dans
l'espace institutionnel autorisé. Ne pas traiter une approbation de code,
une empreinte ou une publication technique comme un avis juridique.

**Limite de conformité de l'image :** le Dockerfile de la release ne copie ni
`THIRD_PARTY_NOTICES.md`, ni le texte Apache, ni le `provenance.json` temporaire
dans l'image. Le texte de licence est présent dans le dépôt, mais son
inclusion dans l'image `1.2.0` n'est pas attestée. Ne pas réécrire les tags
immuables ; une correction de packaging, si requise par la revue des droits,
nécessite une version distincte et une approbation explicite. La licence du
classeur et des artefacts historiques `1.1.0` reste une question séparée.

## 2. Métriques du modèle

Entraînement indépendant sur la source IBM épinglée, seed `42`, split stratifié
80/20 (1 409 lignes de test), seuil `0.5`, régression logistique équilibrée.
Imputation médiane, standardisation et encodage one-hot sont ajustés dans le
pipeline sklearn sur le train uniquement.

Valeurs extraites du job `Train on official IBM sample and verify ONNX parity`
du [run d'intégration IBM 46839266250](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46839266250)
(commit `a18da45`), réussi le 02/12 :

| Métrique | IBM 1.2.0 | Baseline `most_frequent` |
|---|---:|---:|
| ROC-AUC | **0.8412978894** | 0.5000000000 |
| F1 | **0.6136125654** | 0.0000000000 |
| Accuracy | **0.7381121363** | 0.7345635202 |
| Matrice de confusion (TN, FP / FN, TP) | `[[747, 288], [81, 293]]` | `[[1035, 0], [374, 0]]` |

L'écart maximal de probabilité entre sklearn et ONNX est
`1.494579696115217e-07` dans le run d'intégration. Le run de release
`46768403285` a réentraîné le candidat et mesuré `1.4945781712238926e-07`.
Les valeurs sont des mesures de holdout pour le dataset épinglé, pas une
garantie de performance en production.

## 3. Preuves ML, API et conteneur

| Contrôle | Preuve et portée |
|---|---|
| CI candidate | [Run 46839266250](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46839266250) : job `ibm-candidate` réussi ; workflows validés, source vérifiée par empreintes, entraînement ONNX, test d'intégration du pipeline avec services simulés, build et smoke-test Docker. Aucun déploiement Azure et aucune publication dans ce run. |
| API candidate | Le smoke-test vérifie `/health` (`model_loaded=true`), `/version` (`api_version=1.2.0`, `model_version=1.2.0`) et une requête synthétique `/predict` dont la probabilité est dans `[0,1]`. Le contrat embarqué est comparé octet par octet au contrat du candidat. |
| Garde de taille | Le build et le smoke-test du conteneur passent la limite `<500,000,000` octets. La taille exacte de l'image n'est pas récupérable dans les preuves conservées ; les `size: 856` des logs `docker push` désignent la taille du manifeste OCI, pas celle de l'image. |
| Déploiement | [Run 46863034290](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46863034290) réussi sur `main` `777f700`. Le job valide le digest approuvé, la version OCI `1.2.0`, le hash source et les 19 entrées. L'artefact [deployed-api-version](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46863034290/artifacts/15593708707) contient `{"api_version":"1.2.0+dce4f4c7822d","model_version":"1.2.0"}`. |
| Recette | Les états E07 et E11 sont rapportés PASS dans [l'issue #11](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/11). Ce constat ne couvre pas les scénarios explicitement partiels ou non exécutés de cette issue. |

Ces tests prouvent la compatibilité du candidat et un smoke-test HTTP, pas une
mesure de latence de production ni un benchmark de charge.

## 4. Versionnement et publication Docker

Image : `ghcr.io/gemimaondele/dscc-azure-event-driven-ml/churn-api`

| Identifiant | Résultat |
|---|---|
| Tag de version | `1.2.0` |
| Tag immuable de commit | `sha-dce4f4c7822d1360e99751b57d817ed9bd96924a` |
| Digest OCI commun | `sha256:8a4b5614aac074e97ecacd9de2be03c878a3be606d2834e9f4c0b420afa2b59b` |
| Version exposée par l'API déployée | `1.2.0+dce4f4c7822d` (API), modèle `1.2.0` |
| Visibilité | Publication privée ; le commentaire opérateur de l'issue #8 rapporte le refus de pull anonyme et l'égalité de digest des deux tags. Le run de déploiement a ensuite téléchargé le digest exact. |

Les deux `docker push` ont réussi dans le [run de release 46768403285](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46768403285)
sur le commit `dce4f4c7822d1360e99751b57d817ed9bd96924a` et ont rapporté le
même digest. Le job est néanmoins **en échec après le push**, avant
l'upload de l'artefact `ibm-release-evidence` ; ne pas présenter cette
exécution comme un job de release entièrement réussi. Le [run 46768508056](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46768508056)
a ensuite refusé de réécrire les tags existants. Ne pas relancer la
publication ni écraser ces tags. Le digest est confirmé par le contrôle
opérateur consigné dans l'issue #8 et par son téléchargement/vérification dans
le run de déploiement ci-dessus.

Le run de release ne conserve pas l'artefact automatique avec la taille exacte,
le SHA-256 du fichier ONNX et le reçu complet de publication. Les logs des
deux push, le commentaire opérateur et le reçu `/version` constituent les
preuves actuellement disponibles ; ce manque est explicite et non remplacé
par une valeur supposée.

## 5. État de ce dépôt

- Le contrat de référence commité `model/features.json` et les artefacts
  historiques `1.1.0` ne sont pas réécrits par cette preuve runtime `1.2.0`.
- Le script et les workflows IBM utilisent désormais l'URL immuable du commit
  source ; le manifeste généré inclut `source_commit`.
- Aucun nouveau tag, push GHCR, déploiement ou changement de visibilité n'a
  été effectué pour cette mise à jour documentaire.
- La vérification locale Docker n'était pas disponible (daemon Docker absent) ;
  les preuves de build et smoke-test citées sont celles de GitHub Actions.


## 6. Complément d'exploitation communiqué le 4 décembre 2026

Les éléments ci-dessous proviennent du compte rendu d'équipe communiqué le
04/12 ; ils ne sont pas des logs Actions joints à cette fiche. Ils complètent
les preuves CI du 02/12 sans les remplacer.

| Contrôle | Résultat rapporté | Portée / limite |
|---|---|---|
| Jeu IBM | 7 043 lignes, 19 variables utilisées par le modèle | Le fichier source comporte 21 colonnes ; les 19 variables correspondent aux entrées prédictives, hors identifiant et cible. |
| Métriques | ROC-AUC 0,8413 ; F1 0,6136 ; accuracy 0,7381 | Cohérent avec les valeurs de holdout détaillées à la section 2. |
| Parité ONNX / sklearn | Erreur maximale rapportée : `1,49 × 10⁻⁷` | Cohérent avec la mesure CI détaillée à la section 2 ; ne constitue pas un benchmark de charge. |
| API sur Azure | Déploiement `1.2.0` rapporté et vérifications de `/health`, `/version` et `/predict/batch` | Compte rendu d'équipe ; les journaux HTTP et identifiants d'exécution ne sont pas annexés ici. Ne pas confondre `/predict/batch` avec le smoke-test CI `/predict`. |
| Profils synthétiques | Trois profils testés ; deux prédictions classées à risque | Échantillon illustratif, non représentatif et non utilisable comme mesure de performance. |
| R2/R3 E03 | Retry / poison queue testé sous Azurite | Test local uniquement ; ne valide pas le comportement de la queue Azure réelle. |
| R2/R3 E05 | Test Azure partiel : deux versions du Blob observées et préservation du premier résultat rapportée | Ne pas marquer E05 PASS : le compte rendu ne documente pas l'ensemble des assertions ni les preuves brutes. |

Le compte rendu disponible s'interrompt au milieu de la description de E05 ;
aucun résultat supplémentaire ni statut des autres scénarios R3 n'est déduit.
Les preuves détaillées (horodatages, réponses expurgées, identifiants de
versions/ETags et captures) doivent être conservées dans l'espace d'équipe
autorisé avant toute promotion de ces scénarios en PASS. Les tests Azurite
restent distincts des tests sur les services Azure.