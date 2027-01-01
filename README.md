# Ngor-AI - Code Review Bot

Ngor-AI est un agent de revue de code configurable (GPT-4 par défaut) qui s'intègre à GitLab via des webhooks.

## Architecture

- `core/` : Logiciel métier (interaction avec GitLab et LLM)
- `handlers/` : Webhook FastAPI
- `config/` : Configuration par variables d’environnement
- `prompts/` : Template de prompt modifiable
- `main.py` : Point d'entrée principal

## Lancer

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Choisir le modèle de revue

Définissez les variables dans l’environnement du processus ou dans un fichier `.env` local non versionné. Utilisez seulement la clé du service retenu.

| `LLM_PROVIDER` | Exemple de `LLM_MODEL` | Variable de clé | Destination |
| --- | --- | --- | --- |
| `openai` (par défaut) | `gpt-4` (par défaut) | `OPENAI_API_KEY` | api.openai.com |
| `ollama` | `llama3.2` | aucune | 127.0.0.1:11434 |
| `mistral` | `mistral-small-latest` | `MISTRAL_API_KEY` | api.mistral.ai |
| `deftrouter` | `openai-gpt-5-4-mini` | `DEFTROUTER_API_KEY` | api.deftrouter.com |

La revue envoie le chemin et le contenu du fichier à la destination choisie. Vérifiez que le modèle est disponible et que vous pouvez y envoyer ce code. Les appels distants peuvent être facturés. Un échec ne déclenche ni nouvel envoi ni bascule vers un autre service.

### Essai local sans GitLab

Si Ollama est déjà lancé avec le modèle indiqué, exécutez depuis la racine du projet après installation des dépendances

```bash
LLM_PROVIDER=ollama LLM_MODEL=llama3.2 python -c 'from core.llm_agent import review_file_content; print(review_file_content("exemple.py", "def double(x): return x + x"))'
```

La fonction renvoie un dictionnaire de commentaires par numéro de ligne. Un résultat vide peut aussi indiquer une erreur signalée dans les journaux. Le webhook actuel liste les fichiers modifiés sans lancer la revue ni publier ces commentaires.

Pour retrouver le comportement par défaut, retirez `LLM_PROVIDER` et `LLM_MODEL` et configurez `OPENAI_API_KEY`. Si `OPENAI_BASE_URL` désigne un autre serveur, la revue OpenAI est bloquée pour éviter un envoi involontaire.

Les tests `python -m unittest discover -s tests` utilisent un transport simulé, sans modèle ni compte GitLab.
