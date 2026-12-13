-- Migration 007 (Dec 2026): what members are listening to, shared while their app is open. Run after 006.
create table if not exists public.now_playing (
  user_id uuid primary key default auth.uid() references public.members(user_id) on delete cascade,
  track text not null check (length(track) <= 300),
  artist text not null check (length(artist) <= 300),
  album text check (length(album) <= 300),
  cover text check (cover is null or cover ~ '^https://'),
  url text check (url is null or url ~ '^https://open\.spotify\.com/'),
  is_playing boolean not null default true,
  updated_at timestamptz not null default now()
);
alter table public.now_playing enable row level security;
grant select, insert, update, delete on public.now_playing to authenticated;
create policy "members see now playing" on public.now_playing for select to authenticated
  using (exists (select 1 from public.members where user_id = auth.uid()));
create policy "write own now playing" on public.now_playing for insert to authenticated with check (auth.uid() = user_id);
create policy "update own now playing" on public.now_playing for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "delete own now playing" on public.now_playing for delete to authenticated using (auth.uid() = user_id);
