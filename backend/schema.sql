-- Apply in the Supabase SQL editor. Keep the service-role key on the server only.
create table if not exists public.users (
    id text primary key,
    name text not null,
    email text unique
);

create table if not exists public.bills (
    id uuid primary key,
    user_id text not null references public.users(id),
    units numeric,
    amount numeric,
    billing_period text,
    previous_reading numeric,
    current_reading numeric,
    tariff numeric,
    file_path text,
    created_at timestamptz not null default now()
);

create table if not exists public.appliances (
    id uuid primary key,
    user_id text not null references public.users(id),
    name text not null,
    watts numeric not null check (watts > 0 and watts <= 30000),
    hours numeric not null check (hours >= 0 and hours <= 24),
    quantity integer not null check (quantity > 0),
    days integer not null default 30 check (days between 1 and 31),
    created_at timestamptz not null default now()
);

create table if not exists public.analyses (
    id uuid primary key,
    user_id text not null references public.users(id),
    bill_id uuid references public.bills(id),
    total_units numeric not null,
    estimated_appliance_units numeric not null,
    estimated_appliance_cost numeric not null,
    created_at timestamptz not null default now()
);

create table if not exists public.recommendations (
    id uuid primary key,
    user_id text not null references public.users(id),
    analysis_id uuid not null references public.analyses(id) on delete cascade,
    appliance text not null,
    action text not null,
    estimated_savings numeric not null,
    reason text
);

create table if not exists public.weekly_plans (
    id uuid primary key,
    user_id text not null references public.users(id),
    analysis_id uuid not null references public.analyses(id) on delete cascade,
    day text not null,
    task text not null,
    completed boolean not null default false
);

alter table public.users enable row level security;
alter table public.bills enable row level security;
alter table public.appliances enable row level security;
alter table public.analyses enable row level security;
alter table public.recommendations enable row level security;
alter table public.weekly_plans enable row level security;

-- Example owner policy for deployments that later use Supabase Auth:
-- create policy "owners access own profile" on public.users
--     for all using (auth.uid()::text = id) with check (auth.uid()::text = id);
-- Apply equivalent auth.uid()::text = user_id policies to the other user-owned tables.
-- The current server-side MVP uses the service-role key and one demo household.

-- Create a private Storage bucket named "bills" in the Supabase dashboard.
-- The backend service key bypasses these policies; use them if clients later access files directly.
-- create policy "owners read own bills" on storage.objects
--     for select to authenticated
--     using (bucket_id = 'bills' and (storage.foldername(name))[1] = auth.uid()::text);
-- create policy "owners upload own bills" on storage.objects
--     for insert to authenticated
--     with check (bucket_id = 'bills' and (storage.foldername(name))[1] = auth.uid()::text);
