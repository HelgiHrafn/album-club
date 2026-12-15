-- Migration 009 (Dec 2026): the gloved hands on the album stage (looks D/E) are a secret mode.
-- gloves lists the members the admin has turned them on for. The admin is the other way round:
-- on unless listed (so the admin's own Gloves switch turns them off).
-- Everyone else sees only the sleeve and record. Run after 008.
alter table public.settings add column if not exists gloves uuid[] not null default '{}';
grant update (gloves) on public.settings to authenticated;
