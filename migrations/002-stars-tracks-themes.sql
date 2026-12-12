-- Migration 002 (Dec 2026): one thoughts box, favourite/least favourite tracks,
-- several albums per week, and editable weekly themes.
-- Run once in the Supabase SQL editor on a database set up with the original schema.sql.
-- Scores stay 1-10: the app now shows them as half-stars (7 = 3.5 stars).

-- 1. New review fields
alter table public.reviews
  add column thoughts text,
  add column fav_tracks text[] not null default '{}',
  add column least_tracks text[] not null default '{}';

-- 2. Carry existing reviews over
update public.reviews set
  thoughts = nullif(concat_ws(E'\n\n', nullif(first_impression, ''), nullif(verdict, '')), ''),
  fav_tracks = case when coalesce(best_track, '') <> '' then array[best_track] else '{}' end,
  least_tracks = case when coalesce(skip_track, '') <> '' then array[skip_track] else '{}' end;

-- 3. Drop the old fields, cap the track lists at 3
alter table public.reviews
  drop column first_impression,
  drop column verdict,
  drop column best_track,
  drop column skip_track,
  add constraint fav_tracks_max3 check (cardinality(fav_tracks) <= 3),
  add constraint least_tracks_max3 check (cardinality(least_tracks) <= 3);

-- 4. Allow more than one album per person per week
alter table public.reviews drop constraint if exists reviews_user_id_week_key;
create index reviews_week_idx on public.reviews (week);

-- 5. Editable themes, shared by the whole club. A week without a row uses the built-in theme.
create table public.themes (
  week date primary key,
  theme text not null check (length(theme) between 1 and 60),
  updated_by uuid not null default auth.uid() references public.members(user_id) on delete cascade
);
alter table public.themes enable row level security;
grant select on public.themes to anon, authenticated;
grant insert, update, delete on public.themes to authenticated;
create policy "read themes" on public.themes for select using (true);
create policy "members add themes" on public.themes for insert to authenticated
  with check (exists (select 1 from public.members where user_id = auth.uid()));
create policy "members change themes" on public.themes for update to authenticated
  using (exists (select 1 from public.members where user_id = auth.uid()))
  with check (exists (select 1 from public.members where user_id = auth.uid()));
create policy "members remove themes" on public.themes for delete to authenticated
  using (exists (select 1 from public.members where user_id = auth.uid()));
