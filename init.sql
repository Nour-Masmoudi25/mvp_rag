CREATE EXTENSION IF NOT EXISTS vector;

-- Un extrait de document = une ligne. L'embedding fait 1024 nombres (modèle bge-m3 d'Ollama).
CREATE TABLE IF NOT EXISTS chunks (
  id           SERIAL PRIMARY KEY,
  doc_id       TEXT NOT NULL,          -- ex. techsud-02 ou legal-00
  titre        TEXT NOT NULL,
  source_type  TEXT,                   -- règle d'entreprise / loi
  version      TEXT,
  refs         TEXT,                   -- articles de loi cités par le document
  statut       TEXT,                   -- statut de vérification
  section      TEXT,
  content      TEXT NOT NULL,
  embedding    vector(1024)
);
CREATE INDEX IF NOT EXISTS chunks_doc_idx ON chunks (doc_id);

-- Questions que le chatbot n'a pas su traiter : transmises au service RH.
CREATE TABLE IF NOT EXISTS escalations (
  id          SERIAL PRIMARY KEY,
  question    TEXT NOT NULL,
  best_score  REAL,
  status      TEXT DEFAULT 'à traiter',
  created_at  TIMESTAMPTZ DEFAULT now()
);

-- Journal des échanges (traçabilité exigée par le sujet).
CREATE TABLE IF NOT EXISTS chat_logs (
  id          SERIAL PRIMARY KEY,
  question    TEXT NOT NULL,
  answer      TEXT,
  sources     TEXT,
  created_at  TIMESTAMPTZ DEFAULT now()
);
