-- Habilita UUIDs aleatórios
create extension if not exists "pgcrypto";

create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  nome text not null,
  email text not null unique,
  cpf text not null unique,
  senha_hash text not null,
  role text not null check (role in ('ADMIN','VENDEDOR','COMPRADOR','VALIDADOR')),
  ativo boolean not null default true,
  codigo_vendedor text unique,
  comissao numeric,
  empresa text,
  data_nascimento date,
  created_at timestamptz default now(),
  perfil_enum text
);

create table if not exists eventos (
  id uuid primary key default gen_random_uuid(),
  produtor_id uuid references users(id),
  titulo text not null,
  descricao text,
  data_evento timestamptz not null,
  local text,
  foto_url text,
  idade_minima int not null default 0,
  capacidade_total int,
  created_at timestamptz default now()
);

create table if not exists lotes (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null references eventos(id) on delete cascade,
  nome text not null,
  preco float8 not null check (preco > 0),
  quantidade_total int not null,
  quantidade_disponivel int not null,
  ativo boolean not null default true,
  created_at timestamptz default now(),
  genero text
);

create table if not exists vendas (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null references eventos(id),
  lote_id uuid not null references lotes(id),
  vendedor_id uuid references users(id),
  comprador_id uuid references users(id),
  quantidade int not null check (quantidade > 0),
  preco_total float8 not null,
  status text not null default 'PENDENTE'
    check (status in ('PENDENTE','APROVADA','REPROVADA','CANCELADA')),
  created_at timestamptz default now()
);

create table if not exists comprovantes (
  id uuid primary key default gen_random_uuid(),
  venda_id uuid not null unique references vendas(id) on delete cascade,
  id_pix text not null unique,
  valor_total float8 not null,
  data_pagamento timestamptz not null,
  status text not null default 'PENDENTE'
    check (status in ('PENDENTE','VALIDO','DUPLICADO')),
  created_at timestamptz default now()
);

create table if not exists ingressos (
  id uuid primary key default gen_random_uuid(),
  venda_id uuid not null references vendas(id) on delete cascade,
  lote_id uuid not null references lotes(id),
  nome_titular text not null,
  cpf_titular text not null,
  email_titular text not null,
  qr_hash text not null unique,
  status_acesso text not null default 'DISPONIVEL'
    check (status_acesso in ('DISPONIVEL','UTILIZADO','CANCELADO')),
  data_checkin timestamptz,
  created_at timestamptz default now()
);

create index if not exists idx_ingressos_qr on ingressos(qr_hash);

create unique index if not exists users_single_admin on users (role)
  where (role = 'ADMIN');

create table if not exists duvidas (
  id uuid primary key default gen_random_uuid(),
  pergunta text not null,
  email text not null,
  lida boolean not null default false,
  created_at timestamptz default now()
);
