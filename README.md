# Telecom AI Advisor

## Installation
    python -m venv .venv
    source .venv/bin/activate      # Windows : .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env           # Windows : copy ; puis mettre la clé Google AI Studio
    python ingest.py
    streamlit run app.py

Sans clé, avec Ollama : `ollama pull llama3.2`, puis mettre `LLM=ollama` dans `.env`.

## Ajouter Inwi et Maroc Telecom
Copier leurs PDF dans `data/pdfs/` (`inwi_xxx.pdf`, `iam_xxx.pdf`) puis relancer `python ingest.py`.
Pour un filtre budget fiable, ajouter plutôt leurs offres dans `data/offres.csv`.
Le catalogue Orange est saisi dans ce CSV, car l'extraction automatique de ses tableaux mélange les prix.

## Tests obligatoires (ajouter les captures)
1. Quelles sont les offres mobiles proposées par les trois opérateurs ?
2. Quelles sont les offres data pour entreprises proposées par les trois opérateurs ?
3. Quelle offre recommandez-vous pour une entreprise ayant besoin d'une connexion Internet professionnelle ?

## Questions théoriques
**IA générative** : IA qui produit du contenu nouveau (texte, image, code). Un modèle de ML classique
est généralement entraîné pour une tâche précise (classer, prédire) sur des données souvent structurées.
Un LLM est pré-entraîné sur d'immenses corpus et réalise de nombreuses tâches à partir d'instructions.

**LLM** : réseau de neurones de grande taille, le plus souvent de type Transformer, qui prédit le token
suivant. Exemples : GPT, Claude, Gemini, Llama, Mistral.

**RAG** : on recherche des passages pertinents dans des documents et on les fournit au LLM avec la question.
Il réduit les hallucinations (sans les supprimer) et donne accès à des données récentes ou privées
sans réentraîner le modèle.

**Étapes** : extraction et nettoyage, découpage en chunks, calcul des embeddings, stockage vectoriel,
embedding de la question, recherche par similarité, ajout au prompt, génération avec sources.
