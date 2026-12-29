# MVP du chatbot RH TechSud : mise en route (version gratuite, sans clé API)

Tout tourne sur votre ordinateur : PostgreSQL, n8n et les modèles d'Ollama. Aucune clé, aucun paiement, et les questions ne quittent pas votre machine (utile pour la loi 2004-63, art. 51 et 52).

Rien ici n'a été testé de bout en bout : mon espace de travail n'a accès ni à Ollama, ni à n8n, ni à Docker. Seuls le découpage des documents (`python ingest.py --dry-run`) et le code JavaScript du workflow ont été exécutés.

## Étapes (environ 40 minutes, dont des téléchargements)

1. **Installer Ollama** : https://ollama.com/download (Windows, macOS, Linux). Puis, dans un terminal :
   ```
   ollama pull bge-m3         # recherche, 1,2 Go
   ollama pull qwen2.5:3b     # réponses, environ 2 Go
   ```
   Vérifiez que `ollama list` montre les deux modèles. Ollama doit rester lancé.
2. **Installer Docker Desktop** : https://www.docker.com/products/docker-desktop/ , puis dans ce dossier : `docker compose up -d` (lance PostgreSQL avec pgvector et n8n).
3. **Environnement Python et chargement des documents** :
   ```
   python -m venv venv
   venv\Scripts\Activate.ps1                 # macOS/Linux : source venv/bin/activate
   pip install requests psycopg2-binary
   $env:DATABASE_URL="postgresql://rh:rh_password_local@localhost:5432/rhbot"     # macOS/Linux : export DATABASE_URL=...
   python ingest.py
   ```
   Le script charge 78 extraits (quelques minutes sur CPU).
4. **Importer le workflow** : ouvrir http://localhost:5678, créer le compte local, puis « Import from file » et choisir `workflow_n8n.json`.
5. **Créer l'identifiant « Postgres RH » dans n8n** (les nœuds Postgres restent rouges tant qu'il manque) : hôte `db`, base `rhbot`, utilisateur `rh`, mot de passe `rh_password_local`, port 5432. Il n'y a rien d'autre à configurer pour les modèles.
6. **Activer le workflow** (bouton Active). L'adresse du chatbot est `http://localhost:5678/webhook/rh-chat`.
7. **Tester** :
   ```
   curl -X POST http://localhost:5678/webhook/rh-chat -H "Content-Type: application/json" -d "{\"question\":\"Combien de jours de congé ai-je par an ?\"}"
   python tester_questions.py
   ```
   La première question doit répondre 18 jours ouvrables, avec le minimum légal de 12 jours (art. 113).

## Comment ça marche
Question → vecteur (bge-m3) → les 5 extraits les plus proches dans PostgreSQL → si le meilleur score est inférieur à 0,30, la question est enregistrée dans `escalations` et transmise au RH ; sinon le modèle répond uniquement à partir de ces extraits, avec les sources. Chaque échange est écrit dans `chat_logs`.

## À régler pendant les tests
- **Vitesse** : sur un ordinateur sans carte graphique, une réponse prend 10 à 40 secondes avec `qwen2.5:3b`. Pour la démo de 2 minutes, préparez la vidéo de secours et envoyez une question « d'échauffement » juste avant. Si c'est trop lent, prenez un modèle plus petit (`qwen2.5:1.5b`) en changeant le nom dans le nœud « Réponse GPT ».
- **Qualité** : avec 8 Go de mémoire libres ou plus, `ollama pull qwen2.5:7b` répond mieux, surtout en darija. Changez aussi le nom dans le nœud « Réponse GPT ».
- **Seuil de 0,30** (nœud « Construire le contexte », dernière ligne) : s'il transmet trop de questions normales au RH, baissez-le ; s'il répond à des questions hors sujet, montez-le.
- **Docker ne joint pas Ollama** : sous Linux, le fichier `docker-compose.yml` ajoute déjà `host.docker.internal`. Si le nœud d'embedding échoue, vérifiez qu'Ollama tourne (`ollama list`).
- Dans le workflow, le nœud « Répondre » utilise `isExecuted` pour savoir quelle branche a servi ; si n8n le refuse, remplacez-le par deux nœuds « Répondre » (un par branche).

## Alternative gratuite en ligne
Si votre ordinateur est trop lent, Google propose une offre gratuite pour son API Gemini (clé sur https://aistudio.google.com/apikey), mais avec des limites de requêtes, et les questions partent chez Google. Dites-le-moi et j'adapte le workflow.

## Fichiers
`docker-compose.yml` · `init.sql` · `corpus/` (10 documents) · `ingest.py` · `workflow_n8n.json` · `tester_questions.py` · `questions_test.md`
