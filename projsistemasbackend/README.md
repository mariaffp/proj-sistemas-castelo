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

1. **User:** `id`, `nome`, `email`, `cpf`, `senha_hash`, `role` (`ADMIN`, `VENDEDOR`, etc.), `perfil_enum`.
2. **Evento:** `id`, `titulo`, `descricao`, `data_evento`, `local`, `idade_minima`, `capacidade_total`.
3. **Lote:** `id`, `evento_id`, `nome` (ex: 1º Lote), `preco` (float, reais), `quantidade_total`, `quantidade_disponivel`, `genero`.
4. **Venda:** `id`, `evento_id`, `lote_id`, `vendedor_id`, `comprador_id`, `quantidade`, `preco_total` (float, congelado), `status` (`PENDENTE`, `APROVADA`, `CANCELADA`).
5. **Ingresso:** `id`, `venda_id`, `lote_id`, `qr_hash`, `status_acesso` (`DISPONIVEL`, `UTILIZADO`, `CANCELADO`), `data_checkin`.

---

## 🚀 Como Executar o Projeto Localmente

Pré-requisitos: Python 3.10+ e um projeto no Supabase (gratuito).

```bash
# 1. Entrar na pasta do projeto
cd "C:\TI-3 MODULO NOITE\Projetao"

# 2. Criar e ativar o ambiente virtual
python -m venv .venv
.venv\Scripts\activate

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Criar as tabelas: abra o SQL Editor do Supabase e rode o arquivo
#    projsistemasbackend/schema.sql (1 vez só)

# 5. Configurar o .env na raiz (veja .env.example):
#    SUPABASE_URL=...  SUPABASE_KEY=...  QR_SECRET=...

# 6. Iniciar o backend Flask (serve a API + o frontend)
python projsistemasbackend\api.py
```

Abra http://127.0.0.1:5000 no navegador (não abra o HTML como arquivo).

Demo offline das classes (sem banco): `cd projsistemasbackend` + `python main.py`.

---

## 🗄️ Guia Rápido: Criando o Banco no Supabase

Passo a passo para sair das listas em memória e persistir de verdade.

**1. Criar o projeto:** em [supabase.com](https://supabase.com) → New Project → anote a senha do banco → aguarde provisionar.

**2. Criar as tabelas:** o schema oficial mora em `projsistemasbackend/schema.sql` — abra o **SQL Editor**, cole o conteúdo dele e rode:

```sql
-- Schema completo em projsistemasbackend/schema.sql (fonte oficial, não duplique aqui).
-- Tabelas: users (+perfil_enum), eventos, lotes (preco float8 em reais, +genero),
-- vendas (preco_total float8 congelado), comprovantes (valor_total float8), ingressos.
```

**3. Segurança:** o backend acessa com a chave secreta (`SUPABASE_KEY`, só no servidor, **nunca** no frontend). Ative RLS nas tabelas se for expor via `anon key`.

**4. Conectar o Python:** em Project Settings → API, copie a URL e a chave secreta para o `.env` (veja `.env.example`):

```bash
SUPABASE_URL=https://<projeto>.supabase.co
SUPABASE_KEY=<service_role-ou-secret>
QR_SECRET=<segredo-aleatorio-p/ HMAC>
```

Dependências: `pip install -r requirements.txt` (Flask + cliente Supabase).

**5. Tabelas:** o SQL acima já está pronto em `projsistemasbackend/schema.sql` — é só colar no SQL Editor e rodar (sem Alembic; fora do escopo atual).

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

---

## Revisões humanas(eu):

Adiministrador seria UMA PESSOA SÓ, O MEU LOGIN pois eu que ajudo os vendedores a ter o controle de seus perfis no site. Nao faz sentido adiministrador ser dos eventos e da produtora. 

Quero ter formas de login e rotas protegidas por perfil

tem um tipo de perfil que acho que foi descontinuado, o do "porteiro" que valida os qr codes de ingressos na entrada

Vendedor pode sim cadastrar e editar os eventos que ele fez, ou então da equipe da empresa dele

## 🧾 Contexto: Simplificação Flask + Supabase (11/11/2026)

**Decisão:** voltar ao escopo pedido pelo professor — backend Python com **Flask**, frontend **HTML + CSS + um pouco de JS**, persistência no **Supabase**. Saíram do plano: FastAPI/uvicorn, JWT, SQLAlchemy/Alembic, parser de WhatsApp e envio de e-mail (ideias registradas, não implementadas).

**O que mudou:**
* `projsistemasbackend/api.py` virou a API Flask de verdade: serve o frontend (`projfrontend/`) + endpoints `/api/*` com as regras de negócio (preço congelado, Pix único, QR com HMAC, anti duplo check-in, baixa de estoque otimista).
* `projfrontend/index.html` completado (estava truncado) + `app.js` (lista eventos, compra, comprovante, meus ingressos, aprovar, check-in) + estilos novos no `style.css`. Caminho da imagem corrigido para relativo.
* Novos: `requirements.txt`, `.env.example`, `projsistemasbackend/schema.sql` (tabelas prontas p/ o SQL Editor).
* Bugs corrigidos nas classes (valem p/ a demo `main.py`): preço congelado na venda, devolução de estoque idempotente, comissão zerada se cancelada, quantidade ≤ 0 rejeitada. Os demais TODOs das classes seguem documentados (a API nova já trata os 7 itens via banco).
* Login simplificado (`POST /api/auth/login`, sem JWT): confere e-mail + senha (hash `werkzeug`) e devolve o perfil.
* Adaptação ao schema real do Supabase: dinheiro em float8 (reais) — `lotes.preco`, `vendas.preco_total` (congelado), `comprovantes.valor_total` — com comparação por tolerância; novas colunas `lotes.genero` e `users.perfil_enum`; inserts com `id`/`created_at` explícitos (funcionam com ou sem defaults no banco); teste focado em `test_api_helpers.py`.
* Frontend 100% do aluno: `app.js` removido a pedido (página estática, sem JS); o Flask segue servindo o HTML + a API.
* Frontend simplificado: classes CSS renomeadas para português, seção da API só com `<p>` (sem `ul`/`li`/`code`), estilos sem uso removidos.
* README raiz criado com contexto, "não fazer" e daily (atualizado a cada conversa).
* Seção da API removida do frontend a pedido (página só com layout; endpoints seguem documentados aqui).

**Endpoints:** `GET /api/health`, `GET/POST /api/eventos`, `PUT /api/eventos/<id>`, `POST /api/vendas`, `GET /api/vendas`, `POST /api/vendas/<id>/comprovante`, `POST /api/vendas/<id>/aprovar`, `POST /api/vendas/<id>/cancelar`, `GET /api/ingressos?email=`, `POST /api/checkin`, `POST /api/auth/login` (devolve token), `GET/POST /api/admin/usuarios`, `PATCH /api/admin/usuarios/<id>`, `POST /api/admin/usuarios/<id>/senha`. Rotas protegidas exigem `Authorization: Bearer <token>` (VENDEDOR: eventos/vendas/aprovar/cancelar; VALIDADOR: check-in; ADMIN: gerenciar usuários).

**Gerar hash de senha p/ seed de admin/vendedor:**
`python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('sua-senha'))"`

---

## 🧾 Contexto: Papéis e rotas protegidas (17/11/2026)

**Decisões da dona (seção "Revisões humanas" acima) implementadas:**

* **ADMIN é uma pessoa só** (seu login): cuida dos perfis dos vendedores (criar, bloquear/desbloquear, comissão, redefinir senha), não de eventos. O schema impede um segundo ADMIN (`users_single_admin`).
* **Vendedor resolve as vendas dele**: aprova/reprova/cancela as vendas dos próprios eventos; cria e edita eventos dele ou da equipe (mesma `empresa` em `users`).
* **Porteiro de volta**: perfil `VALIDADOR`, só faz check-in (`POST /api/checkin`).
* **Login com token + rotas por perfil** (sem JWT): `POST /api/auth/login` devolve `token` (assinado, válido 12h); rotas protegidas exigem `Authorization: Bearer <token>`. Compra, comprovante, vitrine de eventos e "meus ingressos" seguem abertos (comprador não tem login).
* Demo offline acompanhou: `adm.py` gerencia vendedores, `vendedor.py` aprova vendas e edita eventos, novo `porteiro.py`, `main.py` com o fluxo novo, testes em `test_perfis.py` (`python -m unittest test_perfis -v`).

**Migração (para quem já rodou o schema antigo):** no SQL Editor do Supabase:

```sql
alter table users add column if not exists empresa text;
create unique index if not exists users_single_admin on users (role)
  where (role = 'ADMIN');
```

# Para rodar(já integrado):

- cd "C:\TI-3 MODULO NOITE\Projetao"
- .venv\Scripts\activate
- python projsistemasbackend\api.py