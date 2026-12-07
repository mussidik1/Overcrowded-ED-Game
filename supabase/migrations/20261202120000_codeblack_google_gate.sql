-- Code Black v0.47.0: the private-testing gate signs in with Google (the owner, Dec 2, 2026).
--
-- What changes:
--   * codeblack.testers: the Google accounts allowed in while the gate is on (email, lower case), and which one is the owner's.
--     The owner's account must also pass an authenticator code (Supabase Auth's TOTP, the session's "aal2") before it gets in.
--     Nobody's email is in this file (the repo is public): the owner adds rows in the SQL editor, for example
--       insert into codeblack.testers (email, owner) values ('someone@example.com', false);
--   * public.cb_tester_check(): the game's one question, asked with the signed-in session. Answers {"ok": true}, or
--     {"error": "signed_out" | "not_tester" | "mfa"}. With the gate off (launch) it answers {"ok": true} to anyone.
--     Only a session that signed in with Google counts, matched on the Google identity's address (not the session's email claim,
--     and not a password or magic-link session of an account that also has Google linked).
--   * Left alone: cb_gate (the launch switch), cb_gate_on and cb_gate_check (the v0.46 game still asks for the password;
--     a release later can drop the password check). Launch is still: update public.cb_gate set gate_on = false where id = 1;
--
-- It refuses to run unless 20261125180000_codeblack_round11 is applied, and refuses to run over a newer Code Black migration.
-- Safe to run twice. ASCII only, with no backslash-u escapes, so pasting or a tool can't change it.

begin;
set local lock_timeout = '10s';

do $$ declare n bigint := 0; begin
  if to_regclass('codeblack.migrations') is null then raise exception 'Apply 20261125180000_codeblack_round11 first.'; end if;
  execute 'select count(*) from codeblack.migrations where name = ''20261125180000_codeblack_round11''' into n;
  if n = 0 then raise exception 'Apply 20261125180000_codeblack_round11 first.'; end if;
  execute 'select count(*) from codeblack.migrations where name > ''20261202120000_codeblack_google_gate''' into n;
  if n > 0 then raise exception 'A newer Code Black migration is already applied: running this older one would undo it.'; end if;
end $$;

create table if not exists codeblack.testers (
  email text primary key check (email = lower(email) and length(email) between 3 and 254 and email ~ '^[^@[:space:]]+@[^@[:space:]]+$'),
  owner boolean not null default false,
  added_at timestamptz not null default now()
);
alter table codeblack.testers enable row level security;
revoke all on table codeblack.testers from public, anon, authenticated;

-- The signed-in session's claims (Supabase puts the access token's claims in auth.jwt()). The session itself must come from an
-- OAuth sign-in (its amr lists "oauth"), and the tester list is matched against the account's Google identity (auth.identities:
-- the address Google vouches for), never against the session's email claim, which an account can change, or the list of linked
-- providers, which a password or magic-link session of the same account also carries (round 16, R3.16-01). For the owner's
-- account, an authenticator code on this session (aal2).
create or replace function public.cb_tester_check()
 returns jsonb language plpgsql stable security definer set search_path to pg_catalog, pg_temp set timezone to 'UTC'
as $$
declare c jsonb; v_uid uuid; v_owner boolean; v_oauth boolean;
begin
  if not coalesce((select g.gate_on from public.cb_gate g where g.id = 1), false) then return jsonb_build_object('ok', true); end if;
  c := coalesce(auth.jwt(), '{}'::jsonb);
  if coalesce(c->>'role', '') <> 'authenticated' or coalesce(c->>'sub', '') !~ '^[0-9a-fA-F-]{36}$' then return jsonb_build_object('error', 'signed_out'); end if;
  v_uid := (c->>'sub')::uuid;
  v_oauth := jsonb_typeof(c->'amr') = 'array' and exists (select 1 from jsonb_array_elements(c->'amr') a where a->>'method' = 'oauth');
  if not v_oauth then return jsonb_build_object('error', 'not_tester'); end if;
  select bool_or(t.owner) into v_owner
    from auth.identities i join codeblack.testers t on t.email = lower(i.identity_data->>'email')
   where i.user_id = v_uid and i.provider = 'google';
  if v_owner is null then return jsonb_build_object('error', 'not_tester'); end if;
  if v_owner and coalesce(c->>'aal', '') <> 'aal2' then return jsonb_build_object('error', 'mfa'); end if;
  return jsonb_build_object('ok', true);
end $$;
revoke all on function public.cb_tester_check() from public;
grant execute on function public.cb_tester_check() to anon, authenticated;

insert into codeblack.migrations (name) values ('20261202120000_codeblack_google_gate') on conflict (name) do nothing;

commit;
