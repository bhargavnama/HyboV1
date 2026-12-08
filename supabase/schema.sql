-- ==============================================================================
-- HYBO-CityInsideOut: Supabase PostgreSQL Schema with pgvector & RLS
-- ==============================================================================

-- 1. EXTENSIONS
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- 2. ENUM TYPES
DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('CITIZEN', 'OFFICIAL', 'ADMIN');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE user_status AS ENUM ('active', 'pending_verification', 'rejected', 'suspended');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE doc_access_level AS ENUM ('PUBLIC', 'OFFICIAL_INTERNAL', 'CONFIDENTIAL_ADMIN');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE ingestion_status AS ENUM ('pending', 'extracting', 'chunking', 'embedding', 'indexed', 'failed');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- 3. PROFILES TABLE (Linked with auth or standalone application users)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE NOT NULL,
    hashed_password TEXT NOT NULL,
    full_name TEXT NOT NULL,
    phone TEXT,
    role user_role NOT NULL DEFAULT 'CITIZEN',
    department TEXT,
    district TEXT DEFAULT 'Hyderabad',
    gov_employee_id TEXT,
    designation TEXT,
    status user_status NOT NULL DEFAULT 'active',
    is_otp_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 4. OTP CODES FOR VERIFICATION
CREATE TABLE IF NOT EXISTS public.otp_verifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL,
    otp_hash TEXT NOT NULL,
    purpose TEXT NOT NULL DEFAULT 'registration',
    attempts INT DEFAULT 0,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 5. TELANGANA DISTRICTS (33 Districts Reference)
CREATE TABLE IF NOT EXISTS public.telangana_districts (
    district_id SERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    headquarters TEXT NOT NULL,
    zone TEXT,
    collectorate_contact TEXT,
    police_commissionerate TEXT,
    helpline_number TEXT,
    portal_url TEXT,
    district_no INT,
    collector_name TEXT,
    collector_phone TEXT,
    collector_email TEXT,
    additional_collector_name TEXT,
    additional_collector_desig TEXT,
    additional_collector_phone TEXT,
    additional_collector_email TEXT,
    police_chief_name TEXT,
    police_chief_desig TEXT,
    police_chief_phone TEXT,
    police_chief_email TEXT,
    mandals_count INT,
    population TEXT,
    area_sq_km TEXT,
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 6. GOVERNMENT DEPARTMENTS REFERENCE
CREATE TABLE IF NOT EXISTS public.government_departments (
    dept_id SERIAL PRIMARY KEY,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    official_portal TEXT,
    toll_free_number TEXT,
    emergency_contact TEXT,
    head_office_address TEXT,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 6B. TELANGANA TRANSPORT DEPARTMENT RTO DISTRICT CODES (TG SERIES)
CREATE TABLE IF NOT EXISTS public.transport_rto_offices (
    rto_id SERIAL PRIMARY KEY,
    rto_code TEXT UNIQUE NOT NULL,
    district_name TEXT NOT NULL,
    office_name TEXT NOT NULL,
    zone TEXT,
    helpline TEXT,
    portal_url TEXT,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 7. DOCUMENTS METADATA TABLE
-- Original files are stored in Supabase Storage bucket 'hybo-documents', NOT in postgres rows!
CREATE TABLE IF NOT EXISTS public.documents (
    document_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    department TEXT NOT NULL DEFAULT 'General Administration',
    district TEXT NOT NULL DEFAULT 'All Telangana',
    category TEXT NOT NULL DEFAULT 'Citizen Service',
    source TEXT NOT NULL DEFAULT 'Government of Telangana',
    source_url TEXT,
    access_level doc_access_level NOT NULL DEFAULT 'PUBLIC',
    required_role user_role NOT NULL DEFAULT 'CITIZEN',
    storage_path TEXT,
    file_size_bytes BIGINT NOT NULL DEFAULT 0,
    version TEXT NOT NULL DEFAULT '1.0',
    processing_status ingestion_status NOT NULL DEFAULT 'pending',
    error_message TEXT,
    uploaded_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    uploaded_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 8. DOCUMENT CHUNKS TABLE WITH PGVECTOR EMBEDDINGS
CREATE TABLE IF NOT EXISTS public.document_chunks (
    chunk_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES public.documents(document_id) ON DELETE CASCADE,
    chunk_index INT NOT NULL,
    chunk_content TEXT NOT NULL,
    token_count INT DEFAULT 0,
    -- 384 dimensions matches sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
    -- Adjust if switching to bge-m3 (1024) or e5-base (768)
    embedding vector(384),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- Vector Cosine Similarity Index (HNSW for lightning fast similarity search)
CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding 
ON public.document_chunks 
USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS idx_document_chunks_doc_id 
ON public.document_chunks(document_id);

CREATE INDEX IF NOT EXISTS idx_documents_access_level 
ON public.documents(access_level);

CREATE INDEX IF NOT EXISTS idx_documents_department 
ON public.documents(department);

-- 9. CHAT SESSIONS & MESSAGES (AUDIT & CHAT HISTORY)
CREATE TABLE IF NOT EXISTS public.chat_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.profiles(id) ON DELETE CASCADE,
    title TEXT DEFAULT 'Telangana Civic Assistance',
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE TABLE IF NOT EXISTS public.chat_messages (
    message_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES public.chat_sessions(session_id) ON DELETE CASCADE,
    sender TEXT NOT NULL CHECK (sender IN ('user', 'assistant')),
    content TEXT NOT NULL,
    language TEXT DEFAULT 'en',
    original_language TEXT DEFAULT 'en',
    sources JSONB DEFAULT '[]'::jsonb,
    is_telangana_scope BOOLEAN DEFAULT TRUE,
    response_type TEXT DEFAULT 'informational',
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- Message translations cache (preserves canonical message while caching translations)
CREATE TABLE IF NOT EXISTS public.message_translations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID NOT NULL,
    language TEXT NOT NULL,
    translated_content TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    UNIQUE(message_id, language)
);


-- 10. AUDIT LOGS FOR PRIVILEGED OFFICIAL & ADMIN OPERATIONS
CREATE TABLE IF NOT EXISTS public.audit_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    user_role TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    ip_address TEXT,
    status TEXT NOT NULL DEFAULT 'SUCCESS',
    details JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- ==============================================================================
-- 11. PERMISSION-AWARE VECTOR MATCH FUNCTION (RPC)
-- Crucial: Permission filtering happens BEFORE or DURING vector retrieval!
-- ==============================================================================
CREATE OR REPLACE FUNCTION match_document_chunks(
    query_embedding vector(384),
    match_threshold float,
    match_count int,
    user_role_param text,
    user_department_param text DEFAULT NULL
)
RETURNS TABLE (
    chunk_id UUID,
    document_id UUID,
    chunk_content TEXT,
    similarity float,
    metadata JSONB
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    RETURN QUERY
    SELECT
        dc.chunk_id,
        dc.document_id,
        dc.chunk_content,
        1 - (dc.embedding <=> query_embedding) AS similarity,
        jsonb_build_object(
            'filename', d.filename,
            'department', d.department,
            'district', d.district,
            'category', d.category,
            'source', d.source,
            'source_url', d.source_url,
            'access_level', d.access_level,
            'required_role', d.required_role,
            'version', d.version
        ) || dc.metadata AS metadata
    FROM public.document_chunks dc
    JOIN public.documents d ON dc.document_id = d.document_id
    WHERE 
        -- Status check
        d.processing_status = 'indexed'
        -- Similarity threshold
        AND 1 - (dc.embedding <=> query_embedding) > match_threshold
        -- PERMISSION-AWARE FILTERING (Enforced at DB Level)
        AND (
            -- ADMIN can access everything
            user_role_param = 'ADMIN'
            -- OFFICIAL can access PUBLIC and INTERNAL within their department
            OR (
                user_role_param = 'OFFICIAL' 
                AND (
                    d.access_level = 'PUBLIC' 
                    OR (d.access_level = 'OFFICIAL_INTERNAL' AND (user_department_param IS NULL OR d.department = user_department_param OR d.department = 'All Departments'))
                )
            )
            -- CITIZEN can ONLY access PUBLIC documents
            OR (
                user_role_param = 'CITIZEN' 
                AND d.access_level = 'PUBLIC'
            )
        )
    ORDER BY dc.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;

-- ==============================================================================
-- 12. ROW LEVEL SECURITY (RLS) POLICIES
-- ==============================================================================
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

-- Documents RLS:
-- Public can view PUBLIC documents
CREATE POLICY "Public users can view public documents" 
ON public.documents FOR SELECT 
USING (access_level = 'PUBLIC');

-- Document Chunks RLS:
CREATE POLICY "Public users can view public document chunks" 
ON public.document_chunks FOR SELECT 
USING (
    EXISTS (
        SELECT 1 FROM public.documents d 
        WHERE d.document_id = document_chunks.document_id 
        AND d.access_level = 'PUBLIC'
    )
);

-- ==============================================================================
-- 13. STORAGE BUCKET CONFIGURATION (Supabase Storage)
-- Buckets: hybo-public-documents, hybo-official-documents, hybo-restricted-documents, hybo-assets
-- ==============================================================================
INSERT INTO storage.buckets (id, name, public) 
VALUES 
    ('hybo-public-documents', 'hybo-public-documents', true),
    ('hybo-official-documents', 'hybo-official-documents', false),
    ('hybo-restricted-documents', 'hybo-restricted-documents', false),
    ('hybo-assets', 'hybo-assets', true),
    ('hybo-documents', 'hybo-documents', false)
ON CONFLICT (id) DO NOTHING;

-- Storage RLS Policies:
-- Public can read from public documents & assets
CREATE POLICY "Public read on hybo-public-documents"
ON storage.objects FOR SELECT
USING (bucket_id = 'hybo-public-documents');

CREATE POLICY "Public read on hybo-assets"
ON storage.objects FOR SELECT
USING (bucket_id = 'hybo-assets');

-- Service role has full access across all buckets (Strictly server-side)
CREATE POLICY "Service Role full access on all hybo buckets"
ON storage.objects FOR ALL
USING (bucket_id IN ('hybo-public-documents', 'hybo-official-documents', 'hybo-restricted-documents', 'hybo-assets', 'hybo-documents'));

