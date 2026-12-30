-- Migration 011 (Dec 2026): drop reviews.first_listen; familiarity (010) replaces it.
-- Run after the page that no longer writes first_listen (?v=31) is live, or saves from the older page fail.
alter table public.reviews drop column if exists first_listen;
