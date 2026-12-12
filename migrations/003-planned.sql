-- Migration 003 (Dec 2026): mark an album as planned (not listened to yet) or listened.
-- Run once in the Supabase SQL editor after 002. Existing albums become 'listened'.
alter table public.reviews
  add column status text not null default 'listened' check (status in ('listened', 'planned'));
