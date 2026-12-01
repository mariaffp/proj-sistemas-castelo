-- Schema do TicketSimples (Flask + Supabase) — espelha as tabelas reais.
-- Como usar: Supabase → SQL Editor → colar tudo → Run (1 vez só).
-- Dinheiro em float8 (reais): lotes.preco, vendas.preco_total, comprovantes.valor_total.

-- Habilita UUIDs aleatórios
create extension if not exists "pgcrypto";

-- Usuários: UMA tabela com coluna role (sem herança no banco)
create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  nome text not null,
  email text not null unique,
  cpf text not null unique,
  senha_hash text not null,          -- werkzeug (nunca SHA puro)
  role text not null check (role in ('ADMIN','VENDEDOR','COMPRADOR','VALIDADOR')),
  ativo boolean not null default true,
  codigo_vendedor text unique,        -- só p/ VENDEDOR
  comissao numeric,                   -- ex: 0.100 ; só p/ VENDEDOR
  empresa text,                       -- só p/ VENDEDOR (equipe: mesma empresa edita junto)
  data_nascimento date,               -- só p/ COMPRADOR
  created_at timestamptz default now(),
  perfil_enum text                    -- perfil espelhado (a API grava = role)
);

create table if not exists eventos (
  id uuid primary key default gen_random_uuid(),
  produtor_id uuid references users(id),  -- dono: VENDEDOR logado (equipe da mesma empresa também edita)
  titulo text not null,
  descricao text,
  data_evento timestamptz not null,
  local text,
  foto_url text,                       -- link http(s) ou caminho em projfrontend/assets/
  idade_minima int not null default 0,
  capacidade_total int,
  created_at timestamptz default now()
);

create table if not exists lotes (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null references eventos(id) on delete cascade,
  nome text not null,                 -- ex: "1º Lote Pista"
  preco float8 not null check (preco > 0),  -- reais (ex: 80.00)
  quantidade_total int not null,
  quantidade_disponivel int not null,
  ativo boolean not null default true,
  created_at timestamptz default now(),
  genero text                        -- ex: "Pista", "VIP" (opcional)
);

create table if not exists vendas (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null references eventos(id),
  lote_id uuid not null references lotes(id),
  vendedor_id uuid references users(id),
  comprador_id uuid references users(id),
  quantidade int not null check (quantidade > 0),
  preco_total float8 not null,  -- total CONGELADO na venda (não muda se o lote mudar)
  status text not null default 'PENDENTE'
    check (status in ('PENDENTE','APROVADA','REPROVADA','CANCELADA')),
  created_at timestamptz default now()
);

-- 1 comprovante = 1 uso (constraint real, vale entre restarts/deploys)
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

-- 1 ingresso = 1 pessoa; qr_hash único e imutável
create table if not exists ingressos (
  id uuid primary key default gen_random_uuid(),
  venda_id uuid not null references vendas(id) on delete cascade,
  lote_id uuid not null references lotes(id),
  nome_titular text not null,
  cpf_titular text not null,
  email_titular text not null,
  qr_hash text not null unique,       -- HMAC-SHA256(payload, QR_SECRET), gerado ao aprovar
  status_acesso text not null default 'DISPONIVEL'
    check (status_acesso in ('DISPONIVEL','UTILIZADO','CANCELADO')),
  data_checkin timestamptz,           -- preenchida na portaria
  created_at timestamptz default now()
);

create index if not exists idx_ingressos_qr on ingressos(qr_hash);  -- check-in rápido

-- ADMIN é UMA pessoa só (seu login): o banco impede um segundo ADMIN
create unique index if not exists users_single_admin on users (role)
  where (role = 'ADMIN');

-- Dúvidas do formulário público (só o ADMIN lê, em duvidas.html)
create table if not exists duvidas (
  id uuid primary key default gen_random_uuid(),
  pergunta text not null,
  email text not null,
  lida boolean not null default false,
  created_at timestamptz default now()
);

-- Admin de exemplo (troque o hash! gere com):
--   python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('sua-senha'))"
-- insert into users (nome, email, cpf, senha_hash, role, perfil_enum)
-- values ('Admin', 'admin@ticket.com', '000.000.000-00', 'HASH_AQUI', 'ADMIN', 'ADMIN');
