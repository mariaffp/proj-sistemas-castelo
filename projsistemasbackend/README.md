# Backend - Flima (Flask + Supabase)

API do site: cuida de eventos, lotes, vendas no Pix, ingressos com QR e check-in na portaria. O Flask serve o frontend (pasta projfrontend) e os endpoints /api/*.

## O que tem aqui

- `api.py` - a API (serve o site + as rotas /api/*)
- `schema.sql` - tabelas pra rodar no SQL Editor do Supabase
- `usuario.py`, `adm.py`, `vendedor.py`, `comprador.py`, `porteiro.py`, `evento.py`, `lote.py`, `venda.py`, `ingresso.py`, `comprovante.py` - classes da demo offline
- `main.py` - demo offline (roda sem banco)
- `test_api_helpers.py`, `test_perfis.py` - testes sem banco

## Perfis

- ADMIN - uma pessoa só (eu), gerencia os vendedores
- VENDEDOR - cria os eventos dele e aprova as vendas
- VALIDADOR - portaria, só valida QR
- COMPRADOR - compra, pode até sem login mas dá as informações(não tão seguro mas ok)

Quem tem login recebe um token (vale 12h) e manda nas rotas protegidas no cabeçalho `Authorization: Bearer <token>`.

## Endpoints

Abertos (sem login):

- `GET /api/health` - ver se a API tá de pé
- `GET /api/eventos` - vitrine
- `POST /api/vendas` - criar venda
- `POST /api/vendas/<id>/comprovante` - anexar comprovante do Pix
- `GET /api/ingressos?email=` - meus ingressos
- `POST /api/duvidas` - mandar dúvida pelo site
- `POST /api/auth/login` - entrar
- `POST /api/auth/cadastro` - criar conta

De quem tá logado:

- `GET /api/auth/eu` - meus dados
- `POST /api/auth/senha` - trocar senha

Do VENDEDOR:

- `GET /api/eventos/mine` - meus eventos
- `POST /api/eventos` - criar evento (+ lotes)
- `PUT /api/eventos/<id>` - editar evento
- `POST /api/eventos/<id>/lotes` - adicionar lote
- `PUT /api/lotes/<id>` - editar lote
- `DELETE /api/lotes/<id>` - remover lote (só se não tem venda nele)
- `GET /api/vendas` - vendas pra aprovar
- `POST /api/vendas/<id>/aprovar` - aprova e gera os ingressos
- `POST /api/vendas/<id>/cancelar` - cancela e devolve o estoque

Da portaria (VALIDADOR):

- `POST /api/checkin` - validar QR (barrado se já foi usado)

Do ADMIN:

- `GET /api/admin/usuarios?role=` - listar vendedores/portaria
- `POST /api/admin/usuarios` - cadastrar vendedor ou portaria
- `PATCH /api/admin/usuarios/<id>` - bloquear/desbloquear, comissão
- `POST /api/admin/usuarios/<id>/senha` - redefinir senha
- `GET /api/admin/duvidas` - dúvidas que chegaram
- `PATCH /api/admin/duvidas/<id>` - marcar como lida

## Como rodar

(no castelo, windows):

```powershell
cd "C:\TI-3 MODULO NOITE\Projetao"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python projsistemasbackend\api.py
```

(em casa, no WSL):

```bash
source .venv/bin/activate
python projsistemasbackend/api.py
```

Daí abre http://127.0.0.1:5000 (não abre o html como arquivo).

Se primeira vez:

1. Roda o `schema.sql` no SQL Editor do Supabase (colar tudo e Run, 1 vez só)
2. Cria o `.env` na raiz com `SUPABASE_URL`, `SUPABASE_KEY` e `QR_SECRET` (tem o `.env.example` de modelo)
3. Cria o admin com o insert abaixo

## Banco

Tabelas: `users`, `eventos`, `lotes`, `vendas`, `comprovantes`, `ingressos`, `duvidas`. Dinheiro em reais (float8). O schema tá em `schema.sql`.

Criar o admin (só existe um, o banco não deixa ter dois):

```powershell
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('sua-senha'))"
```

```sql
insert into users (nome, email, cpf, senha_hash, role, perfil_enum)
values ('Admin', 'admin@ticket.com', '000.000.000-00', 'HASH_AQUI', 'ADMIN', 'ADMIN');
```

Se já tinha rodado o schema antigo:

```sql
alter table users add column if not exists empresa text;
create unique index if not exists users_single_admin on users (role)
  where (role = 'ADMIN');
```

## Testes

```powershell
cd projsistemasbackend
python -m unittest test_api_helpers -v
python -m unittest test_perfis -v
python main.py
```

## Considerações:

Adiministrador seria UMA PESSOA SÓ, O MEU LOGIN pois eu que ajudo os vendedores a ter o controle de seus perfis no site. Nao faz sentido adiministrador ser dos eventos e da produtora. 
Há rotas protegidas por perfil
Há um tipo de perfil "Porteiro" que apenas valida os ingressos na porta do evento, essa foi a única coisa que não foi tão testada
Vendedor pode sim cadastrar e editar os eventos que ele fez

# Para rodar(já integrado):

- cd "C:\TI-3 MODULO NOITE\Projetao"
- .venv\Scripts\activate
- python projsistemasbackend\api.py
