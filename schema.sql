-- Run once in the Supabase SQL editor for a NEW project.
-- (A project set up with an older schema instead runs the files in migrations/ it hasn't run yet.)
create table public.members (
  user_id uuid primary key references auth.users(id) on delete cascade,
  name text not null check (length(name) between 1 and 40),
  handle text not null unique check (handle ~ '^[a-z0-9_-]{2,24}$'),
  bio text check (bio is null or length(bio) <= 280)
);
create table public.reviews (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references public.members(user_id) on delete cascade,
  week date,                                          -- null = in the member's personal queue
  album jsonb not null,
  score int check (score between 1 and 10),          -- half-stars: 7 = 3.5 stars
  replay text check (replay in ('Yes','Maybe','No')),
  thoughts text,
  fav_tracks text[] not null default '{}',
  least_tracks text[] not null default '{}',
  picked_by text,
  status text not null default 'listened' check (status in ('listened','planned')),
  first_listen boolean,                               -- old; familiarity = 0 means the same
  familiarity smallint check (familiarity between 0 and 2), -- 0 first listen, 1 heard before, 2 know it well
  updated_at timestamptz not null default now(),
  constraint reviews_queue_planned check (week is not null or status = 'planned')
);
create index reviews_week_idx on public.reviews (week);
create table public.themes (
  week date primary key,
  theme text not null check (length(theme) between 1 and 60),
  updated_by uuid not null default auth.uid() references public.members(user_id) on delete cascade
);
create table public.invites (
  code text primary key,
  created_by uuid not null references public.members(user_id) on delete cascade,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now() + interval '14 days',
  used_by uuid references auth.users(id) on delete set null,
  used_at timestamptz
);

alter table public.members enable row level security;
alter table public.reviews enable row level security;
alter table public.themes enable row level security;
alter table public.invites enable row level security;

grant select on public.members, public.reviews, public.themes to anon, authenticated;
grant insert, update, delete on public.reviews, public.themes to authenticated;
grant update (name, handle, bio) on public.members to authenticated;
grant select, delete on public.invites to authenticated;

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

-- Members edit only their own profile.
create policy "update own profile" on public.members for update to authenticated
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Invites: created and redeemed only through the two functions below.
create policy "see own invites" on public.invites for select to authenticated using (created_by = auth.uid());
create policy "revoke own unused invites" on public.invites for delete to authenticated using (created_by = auth.uid() and used_by is null);

create or replace function public.create_invite() returns text
language plpgsql security definer set search_path = '' as $$
declare c text;
begin
  if not exists (select 1 from public.members where user_id = auth.uid()) then raise exception 'Only members can invite'; end if;
  if (select count(*) from public.invites where created_by = auth.uid() and used_by is null and expires_at > now()) >= 10 then
    raise exception 'Too many open invites'; end if;
  c := encode(extensions.gen_random_bytes(12), 'hex');
  insert into public.invites (code, created_by) values (c, auth.uid());
  return c;
end $$;

create or replace function public.redeem_invite(p_code text, p_name text, p_handle text) returns void
language plpgsql security definer set search_path = '' as $$
declare inv public.invites%rowtype;
begin
  if auth.uid() is null then raise exception 'Sign in first'; end if;
  if exists (select 1 from public.members where user_id = auth.uid()) then return; end if;
  select * into inv from public.invites where code = p_code for update;
  if not found or inv.used_by is not null or inv.expires_at < now() then raise exception 'This invite is used or has expired'; end if;
  insert into public.members (user_id, name, handle) values (auth.uid(), p_name, lower(p_handle));
  update public.invites set used_by = auth.uid(), used_at = now() where code = p_code;
end $$;

revoke all on function public.create_invite() from public, anon;
revoke all on function public.redeem_invite(text, text, text) from public, anon;
grant execute on function public.create_invite() to authenticated;
grant execute on function public.redeem_invite(text, text, text) to authenticated;

-- What members are listening to (migration 007): readable by members only, each member writes their own row.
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

-- Club settings (migration 008). After creating your login and members row (below), run:
-- insert into public.settings (admin) select user_id from public.members where handle = 'helgi';
-- hide_until_rated: others' ratings and reviews of an album stay hidden until you have rated it (off by default).
create table if not exists public.settings (
  id boolean primary key default true check (id),     -- one row only
  admin uuid not null references public.members(user_id) on delete restrict,
  hide_until_rated boolean not null default false,
  gloves uuid[] not null default '{}'                -- migration 009: members who see the gloved hands (the admin: on unless listed)
);
alter table public.settings enable row level security;
grant select on public.settings to anon, authenticated;
grant update (hide_until_rated, gloves) on public.settings to authenticated;
create policy "read settings" on public.settings for select using (true);
create policy "admin changes settings" on public.settings for update to authenticated
  using (auth.uid() = admin) with check (auth.uid() = admin);

-- After creating your login under Authentication > Users, run:
-- insert into public.members (user_id, name, handle) select id, 'Helgi', 'helgi' from auth.users where email = 'YOU@EXAMPLE.COM';
