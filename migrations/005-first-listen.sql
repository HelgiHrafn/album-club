-- Migration 005 (Dec 2026): record whether an album was heard for the first time.
-- Run once in the Supabase SQL Editor after 004.
alter table public.reviews
  add column if not exists first_listen boolean;
