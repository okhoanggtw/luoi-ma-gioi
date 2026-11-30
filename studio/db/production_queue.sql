BEGIN;

CREATE TABLE IF NOT EXISTS public.production_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_code INTEGER NOT NULL UNIQUE CHECK (project_code > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN (
        'queued', 'rendering', 'render_failed', 'review', 'scheduling', 'verify_buffer', 'scheduled'
    )),
    render_started_at TIMESTAMPTZ,
    render_token UUID,
    video_path TEXT,
    title TEXT,
    caption TEXT,
    approved_at TIMESTAMPTZ,
    scheduled_at TIMESTAMPTZ,
    buffer_channel_id TEXT,
    buffer_post_id TEXT UNIQUE,
    error TEXT,
    CHECK (status NOT IN ('review', 'scheduling', 'verify_buffer', 'scheduled') OR
        (video_path IS NOT NULL AND title IS NOT NULL AND caption IS NOT NULL)),
    CHECK (status NOT IN ('scheduling', 'verify_buffer', 'scheduled') OR
        (approved_at IS NOT NULL AND scheduled_at IS NOT NULL AND buffer_channel_id IS NOT NULL)),
    CHECK (status <> 'scheduled' OR buffer_post_id IS NOT NULL)
);

ALTER TABLE public.production_jobs ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.production_jobs FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON public.production_jobs TO service_role;

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('lmg-production', 'lmg-production', false, 50000000, ARRAY['video/mp4'])
ON CONFLICT (id) DO NOTHING;

COMMIT;
