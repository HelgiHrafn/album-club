-- Run once in the Supabase SQL editor.
create table public.members (
  user_id uuid primary key references auth.users(id) on delete cascade,
  name text not null
);
create table public.reviews (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references public.members(user_id) on delete cascade,
  week date not null,
  album jsonb not null,
  score int check (score between 1 and 10),
  replay text check (replay in ('Yes','Maybe','No')),
  best_track text,
  skip_track text,
  picked_by text,
  first_impression text,
  verdict text,
  updated_at timestamptz not null default now(),
  unique (user_id, week)
);

alter table public.members enable row level security;
alter table public.reviews enable row level security;

grant select on public.members, public.reviews to anon, authenticated;
grant insert, update, delete on public.reviews to authenticated;

-- Anyone with the link can read.
create policy "read members" on public.members for select using (true);
create policy "read reviews" on public.reviews for select using (true);

-- Members can only write their own rows.
create policy "insert own" on public.reviews for insert to authenticated
  with check (auth.uid() = user_id);
create policy "update own" on public.reviews for update to authenticated
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "delete own" on public.reviews for delete to authenticated
  using (auth.uid() = user_id);

-- After creating your login under Authentication > Users, run:
-- insert into public.members select id, 'Helgi' from auth.users where email = 'YOU@EXAMPLE.COM';
