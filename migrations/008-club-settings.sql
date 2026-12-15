-- Migration 008 (Dec 2026): club-wide settings, changed only by the club admin. Run after 007.
-- hide_until_rated: others' ratings and reviews of an album stay hidden until you have rated it (off by default).
create table if not exists public.settings (
  id boolean primary key default true check (id),     -- one row only
  admin uuid not null references public.members(user_id) on delete restrict,
  hide_until_rated boolean not null default false
);
alter table public.settings enable row level security;
grant select on public.settings to anon, authenticated;
grant update (hide_until_rated) on public.settings to authenticated;
create policy "read settings" on public.settings for select using (true);
create policy "admin changes settings" on public.settings for update to authenticated
  using (auth.uid() = admin) with check (auth.uid() = admin);
-- The admin is the member with handle 'helgi' (change the handle here if yours differs).
insert into public.settings (admin) select user_id from public.members where handle = 'helgi' on conflict (id) do nothing;
