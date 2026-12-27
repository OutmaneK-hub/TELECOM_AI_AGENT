"""Étape 3 : recherche et génération."""
import os
from langchain_chroma import Chroma
from ingest import DB, COLLECTION, embeddings

PROMPT = """Tu es un conseiller télécom au Maroc. Réponds en français.
Règles :
- Utilise uniquement le CONTEXTE. N'invente aucun tarif ni caractéristique.
- Cite la source de chaque offre sous la forme [n].
- Si une information ou un opérateur est absent du contexte, dis-le clairement.
- Distingue HT et TTC. Budget mensuel maximal : {budget}. Ne recommande rien au-dessus.
- Pour comparer, fais un tableau. Si le besoin est flou, précise tes hypothèses.

CONTEXTE :
{contexte}

HISTORIQUE :
{historique}

QUESTION : {question}"""

def llm():
    if os.getenv("LLM", "gemini") == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=os.getenv("MODEL", "llama3.2"), temperature=0, num_ctx=16384)
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=os.getenv("MODEL", "gemini-flash-latest"), temperature=0)

def base():
    return Chroma(persist_directory=DB, collection_name=COLLECTION, embedding_function=embeddings())

def rechercher(db, question, operateurs, budget, k):
    docs = []
    for op in operateurs:  # recherche séparée : chaque opérateur est représenté
        filtre = {"operateur": op}
        if budget:  # -1 = prix inconnu (extraits PDF), conservés
            filtre = {"$and": [filtre, {"prix_ttc": {"$lte": float(budget)}}]}
        docs += db.similarity_search(question, k=k, filter=filtre)
    return docs

def repondre(db, question, operateurs, budget, k, historique):
    # la question précédente aide à comprendre les questions de suivi
    precedente = [m["content"] for m in historique if m["role"] == "user"][-1:]
    docs = rechercher(db, " ".join(precedente + [question]), operateurs, budget, k)
    if not docs:
        return "Aucune offre trouvée avec ces critères.", []
    contexte = "\n".join(f"[{i}] {d.page_content}" for i, d in enumerate(docs, 1))
    hist = "\n".join(f"{m['role']}: {m['content']}" for m in historique[-4:])
    reponse = llm().invoke(PROMPT.format(contexte=contexte, historique=hist, question=question,
                           budget=f"{budget} Dh TTC" if budget else "non précisé"))
    return reponse.text if isinstance(reponse.text, str) else reponse.text(), docs
