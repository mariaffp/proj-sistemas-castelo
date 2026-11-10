# 🎟️ Sistema de Gestão, Vendas e Emissão Própria de Ingressos (Backend API)

API RESTful para gestão de eventos, automação de vendas via WhatsApp, emissão própria de ingressos digitais com QR Code e controle de acesso em tempo real para produtoras independentes.

---

## 📌 Contexto & Problema de Negócio

Pequenas e médias produtoras de eventos enfrentam altas taxas administrativas cobradas por grandes plataformas de bilhetagem. Para contornar esse custo, realizam vendas diretas via WhatsApp e Pix, criando gargalos operacionais:
* Falta de controle centralizado de lotes e comissões de promoters.
* Validação manual e lenta de comprovantes.
* Insegurança no acesso (ausência de validação dinâmica por QR Code na entrada).

Este backend provê a infraestrutura centralizada para resolver essas dores de forma automatizada e escalável.

---

## 🛠️ Principais Requisitos Funcionais Implementados

* **RF01 - Autenticação & RBAC:** Autenticação JWT com controle de perfis (`ADMIN`, `VENDEDOR`, `COMPRADOR`, `VALIDADOR`).
* **RF02 & RF03 - Eventos e Lotes:** Gestão completa de eventos (com regras como idade mínima `+18`) e viradas de lote com estoque/preço dinâmicos.
* **RF04 & RF05 - Parser de WhatsApp:** Processamento inteligente de texto de pedidos colados do WhatsApp com fallback para ajuste manual.
* **RF06 & RF07 - Emissão & QR Code:** Transição de status (`PENDENTE` -> `APROVADO` -> `CANCELADO`) e emissão de ingressos com QR Code criptografado (Hash SHA-256).
* **RF08 - Disparo de Ingressos:** Envio automatizado por e-mail e disponibilização de link de download.
* **RF09 - Validação na Portaria (Check-in):** Validação de QR Code em < 5 segundos com trava contra reutilização (duplo check-in).
* **RF11 & RF12 - Relatórios & Comissões:** Cálculo automático de comissões por vendedor e faturamento líquido por lote/evento.

---

## 🔒 Segredos & Requisitos Não-Funcionais (RNF)

* **RNF01:** Tempo de validação de QR Code na portaria $\le 5\text{s}$.
* **RNF02:** QR Codes protegidos por assinatura digital/hash único para prevenir falsificação.
* **RNF04:** Tolerância a falhas na ingestão por IA/Parser sem interromper o fluxo do usuário.
* **RNF05:** Alta disponibilidade ($\ge 95\%$) voltada a picos de acessos na véspera/dia do evento.

---

## 🗄️ Modelo Simplificado de Dados (Entidades)

1. **User:** `id`, `nome`, `email`, `cpf`, `senha_hash`, `role` (`ADMIN`, `VENDEDOR`, etc.).
2. **Evento:** `id`, `titulo`, `descricao`, `data_evento`, `local`, `idade_minima`, `capacidade_total`.
3. **Lote:** `id`, `evento_id`, `nome` (ex: 1º Lote), `preco`, `quantidade_total`, `quantidade_disponivel`.
4. **Venda:** `id`, `evento_id`, `lote_id`, `vendedor_id`, `comprador_id`, `valor_total`, `status` (`PENDENTE`, `APROVADO`, `CANCELADO`), `comprovante_hash`.
5. **Ingresso:** `id`, `venda_id`, `qr_code_hash`, `status_acesso` (`DISPONIVEL`, `UTILIZADO`, `CANCELADO`), `data_checkin`.

---

## 🚀 Como Executar o Projeto Localmente

```bash
# 1. Clonar o repositório
git clone [https://github.com/seu-usuario/sistema-ingressos-backend.git](https://github.com/seu-usuario/sistema-ingressos-backend.git)
cd sistema-ingressos-backend

# 2. Criar ambiente virtual (se Python)
python -m venv venv
source venv/bin/activate  # ou venv\Scripts\activate no Windows

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Configurar variáveis de ambiente
cp .env.example .env

# 5. Executar as migrações do Banco de Dados
alembic upgrade head

# 6. Iniciar a API
uvicorn app.main:app --reload
```

---

## 🗄️ Guia Rápido: Criando o Banco no Supabase

Passo a passo para sair das listas em memória e persistir de verdade.

**1. Criar o projeto:** em [supabase.com](https://supabase.com) → New Project → anote a senha do banco → aguarde provisionar.

**2. Criar as tabelas:** abra o **SQL Editor** no painel e rode (ajuste nomes se preciso):

```sql
-- Habilita UUIDs aleatórios
create extension if not exists "pgcrypto";

-- Usuários: herança do Python vira UMA tabela com coluna role
create table users (
  id uuid primary key default gen_random_uuid(),
  nome text not null,
  email text not null unique,
  cpf text not null unique,
  senha_hash text not null,          -- bcrypt/argon2, nunca SHA puro
  role text not null check (role in ('ADMIN','VENDEDOR','COMPRADOR','VALIDADOR')),
  ativo boolean not null default true,
  codigo_vendedor text unique,        -- só p/ VENDEDOR
  comissao numeric(4,3),              -- ex: 0.100 ; só p/ VENDEDOR
  data_nascimento date,               -- só p/ COMPRADOR
  created_at timestamptz default now()
);

create table eventos (
  id uuid primary key default gen_random_uuid(),
  produtor_id uuid not null references users(id),
  titulo text not null,
  descricao text,
  data_evento timestamptz not null,
  local text,
  idade_minima int not null default 0,
  capacidade_total int,
  created_at timestamptz default now()
);

create table lotes (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null references eventos(id) on delete cascade,
  nome text not null,                 -- ex: "1º Lote Pista"
  preco_centavos int not null check (preco_centavos > 0),  -- dinheiro em centavos!
  quantidade_total int not null,
  quantidade_disponivel int not null,
  ativo boolean not null default true,
  created_at timestamptz default now()
);

create table vendas (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null references eventos(id),
  lote_id uuid not null references lotes(id),
  vendedor_id uuid references users(id),
  comprador_id uuid references users(id),
  quantidade int not null check (quantidade > 0),
  preco_unitario_centavos int not null,  -- preço CONGELADO na venda (não muda se o lote mudar)
  status text not null default 'PENDENTE'
    check (status in ('PENDENTE','APROVADA','REPROVADA','CANCELADA')),
  created_at timestamptz default now()
);

-- 1 comprovante = 1 uso (constraint real, vale entre restarts/deploys)
create table comprovantes (
  id uuid primary key default gen_random_uuid(),
  venda_id uuid not null unique references vendas(id) on delete cascade,
  id_pix text not null unique,
  valor_centavos int not null,
  data_pagamento timestamptz not null,
  status text not null default 'PENDENTE'
    check (status in ('PENDENTE','VALIDO','DUPLICADO')),
  created_at timestamptz default now()
);

-- 1 ingresso = 1 pessoa; qr_hash único e imutável
create table ingressos (
  id uuid primary key default gen_random_uuid(),
  venda_id uuid not null references vendas(id) on delete cascade,
  lote_id uuid not null references lotes(id),
  nome_titular text not null,
  cpf_titular text not null,
  email_titular text not null,
  qr_hash text not null unique,       -- HMAC-SHA256(payload, SECRET), gerado ao aprovar
  status_acesso text not null default 'DISPONIVEL'
    check (status_acesso in ('DISPONIVEL','UTILIZADO','CANCELADO')),
  data_checkin timestamptz,           -- preenchida na portaria
  created_at timestamptz default now()
);

create index idx_ingressos_qr on ingressos(qr_hash);  -- check-in < 5s
```

**3. Segurança (RLS):** o backend acessa com a chave `service_role` (só no servidor, **nunca** no frontend). Se expor via `anon key`, crie policies por tabela/role.

**4. Conectar o Python:** em Project Settings → Database, copie a **connection string** (use o pooler na API) e salve no `.env`:

```bash
DATABASE_URL=postgresql+psycopg2://postgres:<senha>@<host>:6543/postgres
SUPABASE_URL=https://<projeto>.supabase.co
SUPABASE_SERVICE_KEY=<service_role>
QR_SECRET=<segredo-aleatorio-p/ HMAC>
```

Dependências: `pip install sqlalchemy alembic psycopg2-binary`.

**5. Migrations:** aponte o Alembic para `DATABASE_URL` e rode `alembic upgrade head` — o SQL acima vira sua primeira migration.

> 💡 Regras que viram constraints: Pix único (`id_pix unique`), QR único (`qr_hash unique`), cancelamento = só troca `status` (nunca `delete`), comissão de `CANCELADA` = 0 (na query, com `case when`).

---

## 🧾 Contexto: Revisão do Backend (10/11/2026)

**O que foi feito nesta sessão:**

* Revisão completa das 8 classes do backend com comentários inline (`# BUG`, `# TODO`, `# SUGESTÃO`) + docstrings explicando a responsabilidade de cada uma.
* Correções mínimas para o código compilar e rodar: `SyntaxError` no `main.py` (`from __future__` fora de ordem), auto-import em `usuario.py`, classe `adm` renomeada para `Administrador`, imports organizados com `TYPE_CHECKING` (sem ciclos) e contador `_ids` centralizado em `usuario.py` como provisório até o banco.
* Demo validada: `python3 main.py` roda o fluxo venda → Pix → aprovação → 2 QR emitidos → Pix reutilizado barrado. ✅
* `api.py` recebeu um roadmap em comentário (está como placeholder Flask; README citava FastAPI — decisão pendente).

**Bugs graves mapeados (detalhes nos comentários do código):**

1. Preço do lote não é congelado na venda — vendas antigas mudam de valor.
2. `devolver_estoque()` sem idempotência — reprovar + cancelar devolve 2x.
3. QR = uuid aleatório, sem vínculo com a venda — trocar por payload + HMAC.
4. Trava de Pix duplicado é um `set` em memória — some no restart (vira `UNIQUE` no banco).
5. Senha com SHA-256 sem salt — trocar por bcrypt/argon2.
6. Vendedor cadastra evento — deveria ser papel do Admin (RBAC).
7. Comissão de venda cancelada ainda retorna valor cheio — deve zerar.

**Próximos passos sugeridos:** criar o banco (ver guia acima) → models SQLAlchemy → auth JWT → endpoints da API → parser WhatsApp → envio de e-mail → check-in na portaria.