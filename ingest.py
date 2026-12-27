import csv, re
from pathlib import Path
import chromadb, fitz  # PyMuPDF
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

DB, COLLECTION = "chroma_db", "offres"
OPERATEURS = {"orange": "Orange", "inwi": "Inwi", "iam": "Maroc Telecom", "maroc": "Maroc Telecom"}

def embeddings():
    return HuggingFaceEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

def docs_csv():
    """Offres vérifiées à la main : une offre = un chunk."""
    docs = []
    with open("data/offres.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f, delimiter=";"):
            prix = float(r["prix"]) if r["prix"] else -1.0
            if prix >= 0 and r["taxe"] == "HT":
                prix = round(prix * 1.2, 2)  # TVA 20 %
            tarif = f"{r['prix']} Dh {r['taxe']}" if r["prix"] else "non indiqué"
            texte = f"{r['operateur']} | {r['type']} | {r['nom']} | Prix : {tarif}. {r['details']}"
            docs.append(Document(page_content=texte, metadata={
                "operateur": r["operateur"], "type": r["type"], "prix_ttc": prix,
                "source": r["source"], "page": int(r["page"])}))
    return docs

def docs_pdf(deja):
    """PDF des opérateurs absents du CSV (nom : inwi_*.pdf, iam_*.pdf)."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)
    docs = []
    for path in sorted(Path("data/pdfs").glob("*.pdf")):
        op = next((v for k, v in OPERATEURS.items() if path.name.lower().startswith(k)), None)
        if op is None or op in deja:
            print(f"Ignoré : {path.name}")
            continue
        for num, page in enumerate(fitz.open(path), 1):
            texte = re.sub(r"[ \t]+", " ", page.get_text("text", sort=True)).strip()
            if not texte:
                print(f"Attention : {path.name} page {num} sans texte (scan ?)")
            for chunk in splitter.split_text(texte):
                docs.append(Document(page_content=f"{op} | {chunk}", metadata={
                    "operateur": op, "type": "catalogue", "prix_ttc": -1.0,
                    "source": path.name, "page": num}))
    return docs

if __name__ == "__main__":
    docs = docs_csv()
    docs += docs_pdf({d.metadata["operateur"] for d in docs})
    client = chromadb.PersistentClient(path=DB)
    if COLLECTION in [getattr(c, "name", c) for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    Chroma.from_documents(docs, embeddings(), client=client, collection_name=COLLECTION)
    print(f"{len(docs)} segments indexés")
