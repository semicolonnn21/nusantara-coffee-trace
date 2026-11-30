create table if not exists public.auth_users (
  wallet_address text primary key,
  display_name text not null check (char_length(display_name) between 1 and 80),
  role text not null check (role in ('Farmer', 'Processor', 'Warehouse', 'Retailer', 'Admin')),
  status text not null check (status in ('pending', 'approved', 'rejected', 'revoked')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  approved_at timestamptz,
  approved_by text
);

create index if not exists auth_users_status_idx on public.auth_users (status);
alter table public.auth_users enable row level security;

-- The Streamlit server uses the Supabase service key. No browser client should
-- access this table directly.
