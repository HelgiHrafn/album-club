-- Run once in the Supabase SQL editor for a NEW project.
-- (A project set up with an older schema instead runs the files in migrations/ it hasn't run yet.)
create table public.members (
  user_id uuid primary key references auth.users(id) on delete cascade,
  name text not null
);
create table public.reviews (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references public.members(user_id) on delete cascade,
  week date not null,
  album jsonb not null,
  score int check (score between 1 and 10),          -- half-stars: 7 = 3.5 stars
  replay text check (replay in ('Yes','Maybe','No')),
  thoughts text,
  fav_tracks text[] not null default '{}' check (cardinality(fav_tracks) <= 3),
  least_tracks text[] not null default '{}' check (cardinality(least_tracks) <= 3),
  picked_by text,
  status text not null default 'listened' check (status in ('listened','planned')),
  updated_at timestamptz not null default now()
);
create index reviews_week_idx on public.reviews (week);
create table public.themes (
  week date primary key,
  theme text not null check (length(theme) between 1 and 60),
  updated_by uuid not null default auth.uid() references public.members(user_id) on delete cascade
);

alter table public.members enable row level security;
alter table public.reviews enable row level security;
alter table public.themes enable row level security;

grant select on public.members, public.reviews, public.themes to anon, authenticated;
grant insert, update, delete on public.reviews, public.themes to authenticated;

-- Anyone with the link can read.
create policy "read members" on public.members for select using (true);
create policy "read reviews" on public.reviews for select using (true);
create policy "read themes" on public.themes for select using (true);

-- Members can only write their own reviews.
create policy "insert own" on public.reviews for insert to authenticated
  with check (auth.uid() = user_id);
create policy "update own" on public.reviews for update to authenticated
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "delete own" on public.reviews for delete to authenticated
  using (auth.uid() = user_id);

-- Any member can edit the shared weekly themes.
create policy "members add themes" on public.themes for insert to authenticated
  with check (exists (select 1 from public.members where user_id = auth.uid()));
create policy "members change themes" on public.themes for update to authenticated
  using (exists (select 1 from public.members where user_id = auth.uid()))
  with check (exists (select 1 from public.members where user_id = auth.uid()));
create policy "members remove themes" on public.themes for delete to authenticated
  using (exists (select 1 from public.members where user_id = auth.uid()));

-- After creating your login under Authentication > Users, run:
-- insert into public.members select id, 'Helgi' from auth.users where email = 'YOU@EXAMPLE.COM';
