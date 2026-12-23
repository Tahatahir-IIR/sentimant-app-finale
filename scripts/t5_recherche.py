"""T5 : recherche dans l'index ChromaDB sans appeler le modèle de langage.

Usage :
    python scripts/t5_recherche.py "Quelle commande télécharge le modèle de langage ?"
    python scripts/t5_recherche.py "Comment lancer les services ?" TP6
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.retrieve import Retriever  # noqa: E402


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit('Usage : python scripts/t5_recherche.py "votre question" [TPx]')
    question = sys.argv[1]
    tp = sys.argv[2] if len(sys.argv) > 2 else None
    retriever = Retriever()
    hits = retriever.search(question, k=4, tp=tp)
    print(f"Question : {question}" + (f" (filtre tp={tp})" if tp else ""))
    print(f"Passages trouvés : {len(hits)}\n")
    for i, h in enumerate(hits, 1):
        extrait = " ".join(h.texte.split())[:140]
        print(f"  {i}. score={h.score:.4f} | {h.source} | {h.section} | tp={h.tp}")
        print(f"     {extrait}...")


if __name__ == "__main__":
    main()
