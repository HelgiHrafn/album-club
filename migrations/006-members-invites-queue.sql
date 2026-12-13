-- Migration 006 (Dec 2026): profiles, invites, personal queue. Run once in the SQL Editor after 005.

-- Profiles
alter table public.members add column if not exists handle text;
alter table public.members add column if not exists bio text;
update public.members set handle = coalesce(nullif(left(lower(regexp_replace(name,'[^a-zA-Z0-9_-]','','g')),24),''),'m') || case when length(regexp_replace(name,'[^a-zA-Z0-9_-]','','g'))<2 then '-'||left(user_id::text,4) else '' end where handle is null;
alter table public.members alter column handle set not null;
alter table public.members add constraint members_handle_key unique (handle);
alter table public.members add constraint members_handle_chk check (handle ~ '^[a-z0-9_-]{2,24}$');
alter table public.members add constraint members_name_chk check (length(name) between 1 and 40);
alter table public.members add constraint members_bio_chk check (bio is null or length(bio) <= 280);
grant update (name, handle, bio) on public.members to authenticated;
create policy "update own profile" on public.members for update to authenticated
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Personal queue: an album with no week yet. Only planned albums can be unscheduled.
alter table public.reviews alter column week drop not null;
alter table public.reviews add constraint reviews_queue_planned check (week is not null or status = 'planned');

-- Invites: created and redeemed only through the two functions below.
create table if not exists public.invites (
  code text primary key,
  created_by uuid not null references public.members(user_id) on delete cascade,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now() + interval '14 days',
  used_by uuid references auth.users(id) on delete set null,
  used_at timestamptz
);
alter table public.invites enable row level security;
grant select, delete on public.invites to authenticated;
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
