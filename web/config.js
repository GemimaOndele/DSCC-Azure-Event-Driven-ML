// Configuration publique du tableau de bord (aucun secret ici).
// apiBaseUrl : URL de la Function App (Azure Functions), sans "/" final, par exemple
//   "https://func-<equipe>.azurewebsites.net". Le tableau de bord appelle
//   apiBaseUrl + recentPath = GET /api/recent de la fonction `recent`.
//   Ce n'est PAS l'URL de l'API FastAPI du modèle (Container App) : seule la
//   Function App expose /api/recent et l'en-tête CORS du site statique.
// Laisser vide pour utiliser les données simulées (sample-recent.json).
// Remplissage automatique au déploiement : scripts/configure-dashboard.sh.
// Paramètres d'URL utiles :
//   ?mock=1                         force le mode simulé ;
//   ?api=http://127.0.0.1:7071      remplace apiBaseUrl (localhost ou *.azurewebsites.net uniquement).
window.DSCC_CONFIG = {
  apiBaseUrl: "",
  recentPath: "/api/recent",
  refreshSeconds: 30,
  requestTimeoutMs: 10000,
  // Si l'API est configurée mais n'a jamais répondu, afficher les données simulées
  // (badge « API injoignable ») en continuant d'essayer l'API à chaque cycle.
  fallbackToMock: true,
};
