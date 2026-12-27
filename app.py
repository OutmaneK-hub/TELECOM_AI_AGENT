import streamlit as st
from dotenv import load_dotenv
from rag import base, repondre

load_dotenv()
st.set_page_config(page_title="Telecom AI Advisor", page_icon="📡", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@400;600;800&display=swap');
html, body, h1, h2, h3, p, label, button {font-family:'Bricolage Grotesque',sans-serif !important}
.titre {text-align:center;font-size:clamp(2.2rem,6vw,4rem);font-weight:800;line-height:1.1;margin:24px 0 8px}
.intro {text-align:center;margin-bottom:24px}
.ligne {display:flex;flex-wrap:wrap;gap:8px 24px;padding:18px 0;border-bottom:1px solid #cfded9}
.ligne b {min-width:13rem;font-size:1.5rem}
</style>""", unsafe_allow_html=True)

COULEURS = {"Inwi": "#a0157e", "Orange": "#c75100", "Maroc Telecom": "#0b57a4"}
NOMS = {"Orange": "Orange Maroc"}

charger = st.cache_resource(base)
db = charger()
DISPO = [o for o in COULEURS if db.get(where={"operateur": o}, limit=1)["ids"]]
if not DISPO:
    st.error("Base vide : lancez « python ingest.py », puis relancez l’application.")
    st.stop()

def demander(question, ops, budget=0, historique=()):
    try:
        with st.spinner("Recherche dans les catalogues…"):
            return repondre(db, question, ops, budget, 8, list(historique))
    except Exception as e:
        st.error(f"La réponse n’a pas pu être générée : {e}")
        st.stop()

def sources(docs):
    if docs:
        with st.expander("Sources utilisées"):
            for i, d in enumerate(docs, 1):
                m = d.metadata
                st.text(f"[{i}] {m['source']}, page {m['page']}\n{d.page_content}")

def choix_operateurs():
    return st.multiselect("Opérateurs", DISPO, default=DISPO)

def choix_budget():
    return st.number_input("Budget maximal en Dh TTC par mois (0 = aucun)", 0, 5000, 0, 50)

def accueil():
    st.markdown('<div class="titre">De quelle offre avez-vous besoin ?</div><p class="intro">Les réponses viennent des catalogues d’Inwi, Orange Maroc et Maroc Telecom.</p>', unsafe_allow_html=True)
    _, centre, _ = st.columns([1, 4, 1])
    with centre:
        with st.form("recherche", border=False):
            q = st.text_input("Votre besoin", placeholder="Internet professionnel pour 5 personnes", label_visibility="collapsed")
            envoyer = st.form_submit_button("Poser la question", type="primary", use_container_width=True)
        for exemple in ["Quelles sont les offres mobiles des trois opérateurs ?", "Quelles sont les offres data pour entreprises ?", "Quelle connexion Internet pour une entreprise ?"]:
            if st.button(exemple, use_container_width=True):
                q, envoyer = exemple, True
    if envoyer and q:
        st.session_state.attente = q
        st.switch_page(P_CHAT)
    for op, c in COULEURS.items():
        st.markdown(f'<div class="ligne"><b style="color:{c}">{NOMS.get(op, op)}</b><span>Extraits du catalogue, avec la page de chaque source.</span></div>', unsafe_allow_html=True)

def assistant():
    st.title("Assistant IA")
    with st.expander("Critères de recherche"):
        ops, budget = choix_operateurs(), choix_budget()
    messages = st.session_state.setdefault("messages", [])
    for m in messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            sources(m.get("docs"))
    q = st.chat_input("Décrivez votre besoin") or st.session_state.pop("attente", None)
    if q and not ops:
        st.warning("Choisissez au moins un opérateur.")
    elif q:
        st.chat_message("user").markdown(q)
        texte, docs = demander(q, ops, budget, messages)
        messages += [{"role": "user", "content": q}, {"role": "assistant", "content": texte, "docs": docs}]
        st.rerun()

def comparaison():
    st.title("Comparaison")
    ops, budget = choix_operateurs(), choix_budget()
    service = st.selectbox("Service", ["Forfaits mobiles", "Data pour entreprises", "Internet fixe et fibre"])
    if st.button("Comparer les offres", type="primary", disabled=not ops):
        texte, docs = demander(f"Compare dans un tableau les offres : {service}", ops, budget)
        st.markdown(texte)
        sources(docs)

def operateurs():
    st.title("Opérateurs")
    op = st.radio("Catalogue", DISPO, horizontal=True)
    mot = st.text_input("Filtrer par mot", placeholder="fibre, mobile, roaming")
    data = db.get(where={"operateur": op})
    for texte, m in zip(data["documents"], data["metadatas"]):
        if mot.lower() in texte.lower():
            with st.container(border=True):
                st.text(texte)
                st.caption(f"{m['source']}, page {m['page']}")

def recommandation():
    st.title("Recommandation")
    profil = st.selectbox("Vous êtes", ["Indépendant", "TPE", "PME", "Grande entreprise"])
    besoins = st.multiselect("Vos besoins", ["Mobile", "Data", "Internet fixe", "Fibre", "Appels internationaux", "Sécurité"])
    budget = choix_budget()
    if st.button("Obtenir une recommandation", type="primary", disabled=not besoins):
        texte, docs = demander(f"Recommande les offres adaptées à : {profil}. Besoins : {', '.join(besoins)}.", DISPO, budget)
        st.markdown(texte)
        sources(docs)

P_CHAT = st.Page(assistant, title="Assistant IA", icon=":material/chat:")
P_COMP = st.Page(comparaison, title="Comparaison", icon=":material/compare_arrows:")
st.navigation([
    st.Page(accueil, title="Accueil", icon=":material/home:", default=True),
    P_CHAT, P_COMP,
    st.Page(operateurs, title="Opérateurs", icon=":material/cell_tower:"),
    st.Page(recommandation, title="Recommandation", icon=":material/recommend:"),
], position="top").run()

