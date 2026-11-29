-- 002 pgvector semantic search (Phase 4). Requires pgvector extension.
CREATE EXTENSION IF NOT EXISTS vector;
ALTER TABLE code_chunks ADD COLUMN IF NOT EXISTS embedding vector(8);
CREATE INDEX IF NOT EXISTS idx_chunks_embedding ON code_chunks USING hnsw (embedding vector_cosine_ops);
