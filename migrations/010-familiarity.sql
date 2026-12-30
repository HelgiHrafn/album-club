-- Migration 010 (Dec 2026): how well the member knew an album before this listen.
-- 0 = first listen, 1 = heard before (once or a few times), 2 = know it well. Null = not said.
-- Replaces first_listen, which stays for now and is kept in step by the page (true only at 0).
-- Old answers carry over: first listen -> 0, heard before -> 1. Run after 009.
alter table public.reviews
  add column if not exists familiarity smallint check (familiarity between 0 and 2);
update public.reviews
  set familiarity = case when first_listen then 0 else 1 end
  where familiarity is null and first_listen is not null;
