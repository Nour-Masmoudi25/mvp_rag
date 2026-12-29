#!/usr/bin/env python3
"""Charge les documents du dossier corpus/ dans PostgreSQL (table chunks).

Usage :
  python ingest.py --dry-run          # teste le découpage, sans clé ni base
  ollama pull bge-m3                  # une seule fois, 1,2 Go
  export DATABASE_URL=postgresql://rh:rh_password_local@localhost:5432/rhbot
  python ingest.py                    # vide la table puis recharge tout

Dépendances : pip install requests psycopg2-binary
"""
import os, re, sys, glob, json, argparse

MAX_CHARS = 1400      # taille maximale d'un extrait
EMBED_MODEL = "bge-m3"   # modèle gratuit d'Ollama, multilingue (français, arabe)
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")


def parse_front_matter(text):
    """Renvoie (métadonnées, corps). Les documents sans en-tête --- renvoient {}."""
    meta = {}
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        text = text[m.end():]
    return meta, text


def split_sections(body):
    """Découpe par titres '## ' ; un titre '# ' sert de titre de document."""
    title, sections, current, buf = None, [], "Introduction", []
    for line in body.splitlines():
        if line.startswith("# ") and title is None:
            title = line[2:].strip()
        elif line.startswith("## "):
            if "".join(buf).strip():
                sections.append((current, "\n".join(buf).strip()))
            current, buf = line[3:].strip(), []
        else:
            buf.append(line)
    if "".join(buf).strip():
        sections.append((current, "\n".join(buf).strip()))
    return title, sections


def cut(text, limit=MAX_CHARS):
    """Coupe un texte long aux sauts de ligne sans dépasser limit."""
    parts, cur = [], ""
    for para in text.split("\n"):
        if len(cur) + len(para) + 1 > limit and cur:
            parts.append(cur.strip())
            cur = ""
        cur += para + "\n"
    if cur.strip():
        parts.append(cur.strip())
    return parts


def build_chunks(path):
    name = os.path.basename(path)
    num = re.match(r"(\d+)", name).group(1)
    raw = open(path, encoding="utf-8").read()
    meta, body = parse_front_matter(raw)
    title, sections = split_sections(body)
    doc_id = meta.get("id") or ("legal-" + num if num == "00" else "doc-" + num)
    titre = meta.get("titre") or title or name
    chunks = []
    for sec, text in sections:
        if sec.lower().startswith("points de vigilance"):
            continue  # notes internes de l'équipe, à ne pas montrer au chatbot
        if sec.lower().startswith("questions fréquentes"):
            # une question-réponse par extrait : la recherche et le modèle ne confondent plus les réponses
            pieces = [l.strip() for l in text.splitlines() if l.strip().startswith("- *")]
        else:
            pieces = cut(text)
        for piece in pieces:
            # L'intitulé est répété dans le texte pour que la recherche retrouve le bon document.
            content = f"{titre} — {sec}\n{piece}"
            chunks.append({
                "doc_id": doc_id, "titre": titre,
                "source_type": meta.get("type", "texte de loi" if num == "00" else ""),
                "version": meta.get("version", ""),
                "refs": meta.get("references_legales", ""),
                "statut": meta.get("statut_verification", ""),
                "section": sec, "content": content,
            })
    return chunks


def embed(texts):
    import requests
    r = requests.post(f"{OLLAMA_URL}/api/embed",
                      json={"model": EMBED_MODEL, "input": texts}, timeout=600)
    r.raise_for_status()
    return r.json()["embeddings"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--dir", default=os.path.join(os.path.dirname(__file__), "corpus"))
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.dir, "*.md")))
    all_chunks = []
    for f in files:
        cs = build_chunks(f)
        all_chunks += cs
        print(f"{os.path.basename(f):60s} {len(cs):3d} extraits")
    print(f"Total : {len(all_chunks)} extraits")
    if a.dry_run:
        print("\nExemple :\n", json.dumps(all_chunks[3], ensure_ascii=False, indent=2))
        return

    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Définissez DATABASE_URL (voir l'en-tête du fichier).")
    import psycopg2
    conn = psycopg2.connect(url)
    cur = conn.cursor()
    cur.execute("TRUNCATE chunks RESTART IDENTITY")
    for i in range(0, len(all_chunks), 10):
        batch = all_chunks[i:i + 10]
        vecs = embed([c["content"] for c in batch])
        for c, v in zip(batch, vecs):
            cur.execute(
                """INSERT INTO chunks (doc_id,titre,source_type,version,refs,statut,section,content,embedding)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s::vector)""",
                (c["doc_id"], c["titre"], c["source_type"], c["version"], c["refs"],
                 c["statut"], c["section"], c["content"], "[" + ",".join(map(str, v)) + "]"))
        print(f"  {min(i + 10, len(all_chunks))}/{len(all_chunks)} chargés")
    conn.commit()
    cur.close(); conn.close()
    print("Terminé.")


if __name__ == "__main__":
    main()
