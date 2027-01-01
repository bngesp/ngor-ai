import logging

from core.llm_client import ConfigurationError, get_llm_client


def review_file_content(file_path, content):
    prompt = f"""
    Tu es un expert en code review. Analyse le fichier {file_path} et signale les lignes problématiques.

    Format attendu:
    ligne: numéro | commentaire: explication claire du problème

    Contenu du fichier:
    {content}
    """

    try:
        review_text = get_llm_client().complete(prompt)
        if not review_text.strip():
            raise ValueError("Réponse vide")
        comments = {}

        for line in review_text.split("\n"):
            if line.startswith("ligne:"):
                try:
                    parts = line.split("|")
                    line_number = int(parts[0].split(":")[1].strip())
                    comment = parts[1].split("commentaire:")[1].strip()
                    comments[line_number] = comment
                except (IndexError, ValueError):
                    logging.warning("Format de commentaire inattendu")

        return comments

    except ConfigurationError as exc:
        logging.error("Configuration LLM invalide (%s)", exc)
        return {}
    except Exception as e:
        logging.error("Échec de la revue LLM (%s)", type(e).__name__)
        return {}
