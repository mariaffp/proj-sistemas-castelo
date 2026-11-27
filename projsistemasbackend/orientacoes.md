# Orientações — projsistemasbackend

> Os comentários explicativos foram removidos de todos os arquivos `.py`
> para a apresentação. Nada foi perdido: o conteúdo deles está resumido
> aqui, por arquivo e por tópico, mais um resumo do que você precisa saber.
> Atualizado em 17/11/2026 com os novos papéis (admin única, vendedor que
> resolve, porteiro) e as rotas protegidas.

## Decisões da dona do projeto (17/11/2026)

- **ADMIN = você, uma pessoa só.** Cuida dos perfis dos vendedores no site
  (criar, bloquear/desbloquear, comissão, redefinir senha). Não é dona de
  eventos nem da produtora; o banco impede um segundo ADMIN.
- **Vendedor cria e edita** os eventos dele ou da equipe (mesma `empresa`),
  e **aprova/reprova/cancela** as vendas dos próprios eventos.
- **Porteiro (`VALIDADOR`) voltou**: só valida QR na entrada (check-in).
- **Login com token + rotas por perfil** (sem JWT): o login devolve um
  token assinado (válido 12h); cada rota exige os perfis certos no
  cabeçalho `Authorization: Bearer <token>`.
- Compra, comprovante, vitrine e "meus ingressos" seguem **abertos**
  (comprador não tem login).

## Como rodar (estava no topo de `api.py`)

```text
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python projsistemasbackend\api.py
abra http://127.0.0.1:5000
```

- O Flask serve o frontend (pasta `projfrontend/`) e os endpoints `/api/*`. O `script.js` (fetch da API) é servido junto, sem rota própria.
- Config vai no `.env` (ao lado do `api.py` ou na raiz): `SUPABASE_URL`,
  `SUPABASE_KEY` e `QR_SECRET`. Opcional: `AUTH_SECRET` (segredo do token;
  sem ele, usa o `QR_SECRET`). Sem os obrigatórios, a API nem sobe.
- Crie seu ADMIN pelo SQL comentado no fim de `schema.sql` (só existe um).
- `FLASK_DEBUG=1` é o padrão (bom para rodar local na apresentação);
  em produção usar `FLASK_DEBUG=0`.
- As classes de domínio valem para a demo offline:
  `python main.py` dentro de `projsistemasbackend/`.
- Testes (sem banco), dentro da pasta: `python -m unittest test_api_helpers -v`
  e `python -m unittest test_perfis -v`.

### Migração (se você já rodou o schema antigo no Supabase)

```sql
alter table users add column if not exists empresa text;
create unique index if not exists users_single_admin on users (role)
  where (role = 'ADMIN');
```

## `api.py` — o que cada parte faz

### Config e base

- `BASE_DIR` = pasta do backend; `FRONT_DIR` = pasta irmã do frontend.
- `.env` pode ficar ao lado do `api.py` ou na raiz do projeto.
- `sb` é o cliente Supabase, usado em todas as consultas.
- E-mail é validado com regex (`EMAIL_RE`).
- `erro(msg, status)` padroniza as respostas de erro: `{"erro": msg}`.
- `agora_iso()` gera data/hora atual em UTC no formato ISO.
- `AUTH_SECRET` + `serial`: assinam os tokens de login (12h de validade).

### Helpers (funções utilitárias)

- `validar_dinheiro`: converte para reais com 2 casas decimais.
  O banco usa `float8` (reais), nunca centavos. Valor precisa ser > 0.
- `valores_iguais`: compara valores com tolerância de 0,005, porque
  comparar float com `==` exato falha por arredondamento.
- `exigir`: confere se os campos obrigatórios vieram no JSON.
- `idade_em`: calcula a idade a partir de `"AAAA-MM-DD"`.
- `gerar_qr`: gera o QR como HMAC-SHA256 de
  `venda=<id>|ing=<numero>/<total>` assinado com o `QR_SECRET`.
  É verificável e único por ingresso.
- `primeira`: busca a primeira linha de uma tabela onde `coluna == valor`.
  Se a coluna é `id` ou termina em `_id`, valida o formato UUID antes —
  id malformado retorna "não achou" sem nem consultar o banco.
- `buscar_comprador_ou_criar`: a compra não exige cadastro prévio.
  Procura o comprador por CPF, depois por e-mail; se não existe, cria um
  usuário `COMPRADOR` com senha aleatória (até ele definir uma).
- `gerar_token`: cria o token do login (id + role, assinado).
- `exigir_login(*roles)`: decorador das rotas protegidas — exige
  `Authorization: Bearer <token>`, recarrega o usuário do banco (barrando
  quem foi bloqueado) e confere o perfil; guarda o usuário em `g.usuario`.
- `mesma_empresa`, `pode_gerenciar_evento`, `pode_gerenciar_venda`: dono
  ou equipe (mesma empresa) pode gerenciar; evento antigo sem dono pode
  ser adotado por qualquer vendedor ao editar.
- `publico`: devolve o usuário sem o `senha_hash`.

### Login e rotas protegidas

- `POST /api/auth/login` com e-mail + senha devolve `token` + perfil.
- Rotas abertas: `/`, `/api/health`, `GET /api/eventos`,
  `POST /api/vendas`, comprovante, `GET /api/ingressos?email=`.
- Rotas `VENDEDOR`: criar/editar eventos, listar vendas, aprovar/cancelar vendas.
- Rota `VALIDADOR` (porteiro): check-in.
- Rotas `ADMIN`: gerenciar usuários (`/api/admin/usuarios`).
- Sem token: 401; perfil errado ou dono diferente: 403.

### Rotas

- `GET /` — serve o `index.html` do frontend.
- `GET /api/health` — testa a conexão com o Supabase e, se falhar,
  devolve o motivo (primeiros 300 caracteres) para facilitar o debug.
- `GET /api/eventos` — aberta (vitrine): lista eventos, cada um com seus
  `lotes` anexados.
- `POST /api/eventos` — **VENDEDOR**. Exige `titulo` e `data_evento`
  (ISO). Valida TUDO antes de criar; lote incompleto/inválido é ignorado
  em vez de cancelar tudo. Estoque do lote nasce `disponivel = total`.
  O dono (`produtor_id`) é sempre o vendedor logado.
- `PUT /api/eventos/<id>` — **VENDEDOR**. Edita título, descrição, data,
  local, idade mínima e capacidade (não edita lotes). Só dono ou equipe;
  evento antigo sem dono é adotado por quem editar primeiro.
- `POST /api/vendas` — aberta. Cria venda `PENDENTE`. Regras: quantidade
  > 0, lote existe e está ativo, comprador ativo e com idade mínima,
  código de vendedor (se informado) precisa ser de um `VENDEDOR`. Baixa
  de estoque otimista (409 se mudou no meio). O `preco_total` é CONGELADO
  na venda — mudança futura no preço do lote não afeta vendas antigas.
- `POST /api/vendas/<id>/comprovante` — aberta. Só em venda `PENDENTE`,
  valor precisa bater com o total, e cada `id_pix` só vale uma vez.
  Cria comprovante `VALIDO`.
- `POST /api/vendas/<id>/aprovar` — **VENDEDOR** (dono ou equipe). Exige
  venda `PENDENTE` com comprovante e sem ingressos emitidos. Cria 1
  ingresso por unidade, nominal, cada um com QR próprio, e marca a venda
  `APROVADA`.
- `POST /api/vendas/<id>/cancelar` — **VENDEDOR** (dono ou equipe). Trava
  otimista no status, devolve o estoque uma única vez e marca os
  ingressos da venda como `CANCELADO`.
- `GET /api/vendas[?status=][?evento_id=]` — **VENDEDOR** (só eventos
  dele ou da equipe). Já vem com título do evento, lote, comprador e
  comprovante para a tela de aprovação.
- `GET /api/ingressos?email=` — aberta. Lista ingressos do titular
  (e-mail válido obrigatório).
- `POST /api/checkin` — **VALIDADOR** (porteiro). Valida pelo `qr_hash`;
  só `DISPONIVEL` passa, com trava anti duplo check-in + `data_checkin`.
- `POST /api/auth/login` — aberta. Confere e-mail + senha (hash) e
  devolve `token` + id, nome, e-mail e role. Erro sempre genérico (401).
- `POST /api/admin/usuarios` — **ADMIN**. Cria `VENDEDOR` (exige
  `codigo_vendedor`; comissão 0–1; empresa opcional) ou `VALIDADOR`.
  E-mail, CPF ou código duplicados dão 409.
- `GET /api/admin/usuarios[?role=]` — **ADMIN**. Lista usuários sem
  mostrar senhas, com filtro opcional por perfil.
- `PATCH /api/admin/usuarios/<id>` — **ADMIN**. Edita nome, código,
  comissão, empresa e `ativo` (bloquear/desbloquear). Não mexe no ADMIN.
- `POST /api/admin/usuarios/<id>/senha` — **ADMIN**. Redefine a senha
  (mínimo 4 caracteres). Não mexe no ADMIN.

## `ingresso.py` — demo offline (classe `Ingresso`)

- Ideia: 1 ingresso = 1 pessoa na portaria, cada um com QR próprio;
  validação precisa ser rápida (< 5s) e anti-reutilização.
- O `import` de `Lote` fica dentro de `TYPE_CHECKING` só para os hints —
  evita import circular em execução.
- `__init__` registra o ingresso dentro de `lote.ingressos` (efeito
  colateral ok em memória; no banco isso vira chave estrangeira,
  sem lista em memória).
- `marcar_como_emitido` exige e-mail válido e gera o `qr_code`.
- `usar_na_portaria` (novo): libera a entrada uma única vez — barra
  ingresso não emitido ou já utilizado.

## Modelos da demo offline (por arquivo)

### `usuario.py` — base `Usuario`

- Guarda os dados de acesso comuns: nome, e-mail, CPF, senha (hash) e
  flag `ativo` (bloqueio/soft delete em vez de apagar o registro).
- `_ids` é um contador em memória que gera os ids (provisório).
- `autenticar` confere a senha; usuário inativo nunca autentica.
- `definir_senha` troca a senha (o admin usa para redefinir).
- As subclasses especializam permissões; no banco, os perfis viram a
  coluna `role` (não herança).

### `comprador.py` — `Comprador`

- Cliente final: vê eventos permitidos para sua idade, compra e consulta
  os próprios ingressos.
- `idade` é calculada da data de nascimento; `ver_eventos` filtra pela
  classificação etária; `ver_ingressos` junta os ingressos de todas as
  suas vendas; `comprar_ingressos` barra idade insuficiente e registra a
  venda no comprador e no vendedor.

### `vendedor.py` — `Vendedor`

- Promoter: `codigo_vendedor`, `comissao`, `empresa` (equipe), mais listas
  de eventos e vendas (em memória).
- `cadastrar_eventos` cria um evento; `editar_evento` edita (tema,
  artistas, data, classificação) se dono ou equipe — outro vendedor
  recebe `PermissionError`; `consultar_vendas` devolve uma cópia da lista.
- Aprova/reprova/cancela as vendas DELE (`_minha_venda` barra venda de
  outro): aprovar exige `PENDENTE` + comprovante; reprovar exige
  `PENDENTE`; cancelar vale até a venda finalizar.
- O método redundante `enviar_venda` foi removido (WhatsApp fora de escopo).

### `adm.py` — `Administrador`

- Você (login único): `cadastrar_vendedor` (valida comissão 0–1),
  `bloquear_vendedor`/`desbloquear_vendedor`, `ajustar_comissao` e
  `redefinir_senha`. Não aprova vendas nem cuida de eventos.

### `evento.py` — `Evento`

- Agrega lotes (1 evento → N lotes) e define a classificação etária;
  o dono é o vendedor que criou (`vendedor`).
- `adicionar_lote` cria um lote e o anexa ao evento.

### `lote.py` — `Lote`

- Faixa de preço/estoque dentro de um evento (ex: 1º lote Pista); é dono
  dos ingressos emitidos dele. Preço em float (reais), igual ao schema.
- `mudar_valor` exige valor positivo; `decrementar_estoque` valida tudo
  antes de mexer no estoque (se falhar, não há efeito colateral).

### `venda.py` — `Venda` (o coração financeiro)

- Ciclo: nasce `PENDENTE` (já reservando o estoque) → `APROVADA` (emite
  ingressos) ou `REPROVADA`/`CANCELADA` (devolve o estoque).
- Status são strings (`PENDENTE`, `APROVADA`, `REPROVADA`, `CANCELADA`).
- Preço unitário CONGELADO na venda; `quantidade` e `valor_total` são
  calculados (derivados), não guardados.
- `calcular_comissao` retorna 0 se cancelada/reprovada; `anexar_comprovante`
  confere valor e duplicidade; `devolver_estoque` é idempotente (mesmo
  chamando 2x, devolve 1x só).

### `comprovante.py` — `Comprovante`

- Pix de uma venda: `id_pix`, `valor` em reais, data do pagamento.
- `validar_duplicidade` garante 1 uso por Pix (marca `VALIDO` ou
  `DUPLICADO`); o controle é um set em memória (`_pix_usados`).

### `porteiro.py` — `Porteiro` (novo)

- Perfil da entrada: `validar_entrada(ingresso)` libera (`True`) uma
  única vez; segunda tentativa ou ingresso não emitido nega (`False`).

### `main.py` — demo manual

- Roteiro novo: admin cadastra o vendedor → vendedor cria e edita o
  evento → Maria compra → Pix → vendedor aprova → porteiro libera a
  entrada (2ª tentativa negada) → Pix reutilizado barrado.
  Rodar com `python main.py` dentro da pasta.

### `test_api_helpers.py` — testes

- Testes `unittest` (só stdlib, sem banco) dos helpers de dinheiro da
  API: `validar_dinheiro` e `valores_iguais`. Rodar dentro da pasta com
  `python -m unittest test_api_helpers -v`.

### `test_perfis.py` — testes (novo)

- Testes `unittest` (sem banco) dos papéis: admin gerencia vendedores,
  dono/equipe editam evento, vendedor aprova/cancela com travas, porteiro
  libera uma vez. Rodar com `python -m unittest test_perfis -v`.

## Sugestões e TODOs preservados (vindos dos comentários)

1. **Status com string solta** (`ingresso.py`): `status_emissao` usa
   `"PENDENTE"`/`"EMITIDO"`, que diverge do README
   (`DISPONIVEL`/`UTILIZADO`/`CANCELADO`). Unificar com `Enum` + coluna
   no banco.
2. **QR inseguro na demo** (`ingresso.py`): `uuid` aleatório não tem vínculo
   com a venda e não é verificável. Gerar `payload` com
   `venda_id + ingresso_id + evento_id` e assinar com HMAC-SHA256 usando o
   SECRET do servidor (`QR = payload + assinatura`). Na `api.py` isso já
   é feito com `gerar_qr`.
3. **Colunas/trava no banco** (`ingresso.py`): `qr_hash` com UNIQUE,
   coluna `data_checkin` e método `usar_na_portaria()` com trava anti
   duplo check-in (`UPDATE ... WHERE status = DISPONIVEL`). Na `api.py`
   o endpoint `/api/checkin` já aplica essa trava.
4. **Produção** (`api.py`): rodar com `FLASK_DEBUG=0` fora da apresentação.
5. **Ids em memória** (`usuario.py`): `_ids` zera a cada restart e não é
   único entre processos → no banco, usar autoincrement (PK) ou UUID.
6. **Senha fraca na demo** (`usuario.py`): SHA-256 puro sem salt é
   inseguro (rainbow table) → trocar por bcrypt/argon2
   (`werkzeug.security`, que a `api.py` já usa).
7. **Sem validação de e-mail/CPF** (`usuario.py`): hoje aceita qualquer
   string → validar formato; `email` e `cpf` com UNIQUE no banco.
8. **Herança vs RBAC** (`usuario.py`, `vendedor.py`, `adm.py`,
   `evento.py`): o código usa herança, mas o README pede UMA tabela
   `users` com coluna `role` (ADMIN/VENDEDOR/COMPRADOR/VALIDADOR) — a
   herança some no banco. O perfil VALIDADOR (portaria) nem existe como
   classe. Detalhes: dono do evento deveria ser o Admin/produtor, não o
   Vendedor; `Vendedor.cadastrar_eventos` deveria ser
   `Administrador.cadastrar_evento`; `nivel_acesso` solto ("padrao"?) vira
   bagunça — preferir `role` + permissões fixas por endpoint.
9. **Data de nascimento** (`comprador.py`): aceita nascimento no futuro →
   validar.
10. **Listas em memória** (`comprador.py`, `vendedor.py`): `vendas`,
    `eventos` somem no restart → no banco viram relacionamentos e queries
    (`comprador_id`, `vendedor_id`); `codigo_vendedor` com UNIQUE.
11. **Comissão sem limite** (`vendedor.py`): validar `0 <= comissao <= 1`
    (hoje aceita 10.0 = 1000%).
12. **Filtros da listagem** (`comprador.py`): `ver_eventos` deveria
    filtrar também data futura + lote ativo (GET /eventos).
13. **Validar antes da venda** (`comprador.py`): checar lote ativo e
    quantidade > 0 ANTES de criar a Venda (o construtor já mexe no
    estoque); no banco, fazer tudo dentro de 1 transação (criar venda +
    reservar estoque).
14. **Parser do WhatsApp** (`vendedor.py`, RF04): `enviar_venda` hoje é
    redundante (a venda já nasce `PENDENTE`) → ali entraria o parser:
    receber o texto colado, extrair qtd/lote/comprador e CRIAR a venda
    pendente. `consultar_vendas` virar `GET /vendedores/{id}/vendas` com
    paginação.
15. **Máquina de estados** (`adm.py`): aprovar/reprovar/cancelar sem
    checar estado (aprova até venda sem comprovante ou já cancelada) →
    exigir `status == PENDENTE` (+ comprovante ok para aprovar); sem isso,
    dá para devolver estoque 2x (hoje protegido pela flag idempotente em
    `venda.py`, mas o correto é barrar na origem).
16. **`setattr` genérico** (`adm.py`): `corrigir_dados_venda` deixa
    sobrescrever `id`, `status`, `ingressos` → usar allowlist
    (ex: `{"nome_titular", "email"}`).
17. **Evento** (`evento.py`): padronizar `codigo_evento` → `id` (as outras
    classes usam `.id`); barrar data no passado; faltam campos do README
    (`local`, `descricao`, `capacidade_total`); impedir 2 lotes ativos do
    mesmo tipo + virada de lote (fecha o atual, abre o próximo).
18. **Lote** (`lote.py`): separar `quantidade_total` de
    `quantidade_disponivel` (relatório de vendidos vs restantes); no
    banco, reserva com UPDATE atômico (`estoque >= qtd`) para não vender o
    mesmo ingresso 2x em picos de acesso.
19. **Status com string** (`venda.py`): trocar por
    `class StatusVenda(str, Enum)` — evita typo e vira CHECK no banco;
    `recalcular_total` é redundante com `valor_total` (pode apagar).
20. **Float com `!=`** (`venda.py`): comparar comprovante com `!=` dá
    problema (0.1+0.2) → a API usa tolerância (`valores_iguais`);
    padronizar exceção vs `False` (Pix duplicado deveria ser exceção, não
    `False` silencioso).
21. **Pix em memória** (`comprovante.py`): o set `_pix_usados` "esquece"
    após restart → coluna `id_pix` UNIQUE no banco (trava real, válida
    entre processos e deploys); normalizar id (strip/upper) + guardar hash
    ("PIX123" e " pix123 " hoje passam como dois Pix); FK `venda_id`
    (o vínculo hoje só existe do lado da Venda); separar `existe()` de
    `registrar_uso()` — hoje valida e registra de uma vez, "queimando" o
    Pix à toa se a venda falhar depois.
22. **Demo → testes** (`main.py`): transformar o roteiro em testes
    (pytest) e aposentar o main demo.

### Baixas de 17/11 (decididas com a dona e implementadas)

- **8. Herança vs RBAC**: vendedor CADASTRA e EDITA sim (dele + equipe);
  admin não é dono de eventos — é o seu login de gestão de vendedores
  (`nivel_acesso`, `enviar_venda` e `corrigir_dados_venda` saíram).
- **11. Comissão**: validada (0–1) na criação e no ajuste pelo admin.
- **14. Parser do WhatsApp**: fora de escopo — `enviar_venda` removido.
- **15. Máquina de estados**: implementada no vendedor (aprovar exige
  `PENDENTE` + comprovante; reprovar/cancelar com travas).
- **3. `usar_na_portaria()`**: criado na demo + perfil `Porteiro`; na API,
  o check-in é exclusivo do `VALIDADOR`.
- Os demais itens seguem abertos para o futuro.

## O que você precisa saber (resumo para apresentar)

- **Papéis**: ADMIN (você, única — gerencia vendedores) · VENDEDOR
  (eventos e vendas dele/da equipe) · COMPRADOR (compra sem login) ·
  VALIDADOR (porteiro, só check-in). Empresa igual = mesma equipe.
- **Login**: `POST /api/auth/login` devolve token (12h); rotas protegidas
  pedem `Authorization: Bearer <token>`. Sem JWT.
- **Arquitetura**: Flask serve o frontend estático + API JSON; dados no
  Supabase (`users`, `eventos`, `lotes`, `vendas`, `comprovantes`,
  `ingressos`). Dinheiro em reais (`float8`), nunca centavos.
- **Fluxo feliz**: vendedor cria evento com lotes → comprador compra (cria
  `PENDENTE` e baixa estoque) → anexa comprovante Pix → vendedor aprova
  (emite ingressos com QR) → porteiro faz check-in. Alternativo: vendedor
  cancela (devolve estoque, cancela ingressos).
- **Regras que os comentários destacavam**: idade mínima do evento, lote
  ativo, estoque com trava otimista, total congelado na venda, Pix único
  por venda, 1 QR por ingresso, check-in único com trava.
- **Se perguntarem da demo offline**: os modelos (`usuario.py`,
  `comprador.py`, `vendedor.py`, `adm.py`, `porteiro.py`, `evento.py`,
  `lote.py`, `venda.py`, `comprovante.py`, `ingresso.py`) são as classes
  em memória exercitadas pelo roteiro `main.py` e pelos testes
  `test_perfis.py`. Os TODOs deles que já estão resolvidos na `api.py`
  estão nas "Baixas de 17/11" acima.
- **Banco**: rode `schema.sql` 1x no Supabase; se já tinha rodado o
  antigo, rode a migração (coluna `empresa` + admin único) lá de cima.
