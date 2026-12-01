from __future__ import annotations

import hashlib
import hmac
import os
import re
import sys
import uuid
from datetime import date, datetime, timezone
from functools import wraps
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    sys.exit("Falta o pacote python-dotenv. Rode: pip install -r requirements.txt")

try:
    from supabase import create_client
except ImportError:
    sys.exit("Falta o pacote supabase. Rode: pip install -r requirements.txt")

from flask import Flask, g, jsonify, request, send_from_directory
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
FRONT_DIR = BASE_DIR.parent / "projfrontend"

load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()
QR_SECRET = os.getenv("QR_SECRET", "").strip()

if not SUPABASE_URL or not SUPABASE_KEY:
    sys.exit("Configure SUPABASE_URL e SUPABASE_KEY no .env (veja o .env.example).")
if not QR_SECRET:
    sys.exit("Configure QR_SECRET no .env (veja o .env.example).")

AUTH_SECRET = os.getenv("AUTH_SECRET", "").strip() or QR_SECRET
AUTH_MAX_IDADE = 12 * 3600
serial = URLSafeTimedSerializer(AUTH_SECRET, salt="ticketsimples-login")

sb = create_client(SUPABASE_URL, SUPABASE_KEY)

app = Flask(__name__, static_folder=str(FRONT_DIR), static_url_path="")

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")


def erro(msg, status=400):
    return jsonify({"erro": msg}), status


def agora_iso():
    return datetime.now(timezone.utc).isoformat()


def validar_dinheiro(valor) -> float:
    try:
        arredondado = round(float(valor), 2)
    except (TypeError, ValueError):
        raise ValueError("valor monetário inválido")
    if arredondado <= 0:
        raise ValueError("valor precisa ser maior que zero")
    return arredondado


def valores_iguais(a, b, tolerancia=0.005) -> bool:
    return abs(float(a) - float(b)) <= tolerancia


def exigir(body, *nomes):
    faltando = [n for n in nomes if body.get(n) in (None, "")]
    if faltando:
        raise ValueError("campos obrigatórios faltando: " + ", ".join(faltando))


def email_valido(email) -> bool:
    return bool(EMAIL_RE.match(email or ""))


def idade_em(data_nasc, data_ref=None) -> int:
    nasc = date.fromisoformat(data_nasc)
    ref = data_ref or date.today()
    return ref.year - nasc.year - ((ref.month, ref.day) < (nasc.month, nasc.day))


def gerar_qr(venda_id, numero, total) -> str:
    payload = f"venda={venda_id}|ing={numero}/{total}"
    return hmac.new(QR_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()


UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def primeira(tabela, coluna, valor):
    if coluna == "id" or coluna.endswith("_id"):
        if not UUID_RE.match(str(valor or "")):
            return None
    res = sb.table(tabela).select("*").eq(coluna, valor).limit(1).execute()
    return res.data[0] if res.data else None


def buscar_comprador_ou_criar(nome, cpf, email, data_nascimento):
    if not email_valido(email):
        raise ValueError("e-mail inválido")
    try:
        idade_em(data_nascimento)
    except (TypeError, ValueError):
        raise ValueError("data_nascimento inválida (use AAAA-MM-DD)")
    user = primeira("users", "cpf", cpf.strip())
    if user is None:
        user = primeira("users", "email", email.strip().lower())
    if user is None:
        res = sb.table("users").insert({
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "nome": nome.strip(),
            "email": email.strip().lower(),
            "cpf": cpf.strip(),
            "senha_hash": generate_password_hash(os.urandom(16).hex()),
            "role": "COMPRADOR",
            "perfil_enum": "COMPRADOR",
            "ativo": True,
            "data_nascimento": data_nascimento,
        }).execute()
        if not res.data:
            raise ValueError("não foi possível cadastrar o comprador")
        user = res.data[0]
    return user


def gerar_token(user) -> str:
    return serial.dumps({"id": user["id"], "role": user["role"]})


def exigir_login(*roles):
    def deco(fn):
        @wraps(fn)
        def wrap(*args, **kwargs):
            auth = request.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                return erro("login necessário", 401)
            try:
                dados = serial.loads(auth[7:], max_age=AUTH_MAX_IDADE)
            except (BadSignature, SignatureExpired):
                return erro("sessão inválida ou expirada", 401)
            user = primeira("users", "id", dados.get("id"))
            if user is None or not user.get("ativo", True):
                return erro("usuário inválido ou bloqueado", 401)
            if roles and user["role"] not in roles:
                return erro("sem permissão para este perfil", 403)
            g.usuario = user
            return fn(*args, **kwargs)
        return wrap
    return deco


def mesma_empresa(a, b) -> bool:
    ea = (a.get("empresa") or "").strip().lower()
    eb = (b.get("empresa") or "").strip().lower()
    return bool(ea) and ea == eb


def pode_gerenciar_evento(user, evento) -> bool:
    prod_id = evento.get("produtor_id")
    if prod_id is None:
        return True
    if prod_id == user["id"]:
        return True
    prod = primeira("users", "id", prod_id)
    return prod is not None and mesma_empresa(user, prod)


def pode_gerenciar_venda(user, venda) -> bool:
    if venda.get("vendedor_id") == user["id"]:
        return True
    lote = primeira("lotes", "id", venda["lote_id"])
    if lote is None:
        return False
    evento = primeira("eventos", "id", lote["evento_id"])
    if evento is None:
        return False
    return pode_gerenciar_evento(user, evento)


def publico(user) -> dict:
    return {k: v for k, v in user.items() if k != "senha_hash"}


@app.route("/")
def inicio():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/health")
def health():
    try:
        sb.table("eventos").select("id").limit(1).execute()
        return jsonify({"ok": True, "supabase": True})
    except Exception as exc:
        return jsonify({"ok": False, "supabase": False,
                        "detalhe": str(exc)[:300]}), 500


@app.route("/api/eventos")
def listar_eventos():
    try:
        eventos = sb.table("eventos").select("*").execute().data or []
        lotes = sb.table("lotes").select("*").execute().data or []
    except Exception as exc:
        return erro(f"falha ao consultar o banco: {exc}"[:300], 500)
    por_evento: dict = {}
    for lote in lotes:
        por_evento.setdefault(lote["evento_id"], []).append(lote)
    for evento in eventos:
        evento["lotes"] = por_evento.get(evento["id"], [])
    return jsonify(eventos)


@app.route("/api/eventos/mine")
@exigir_login("VENDEDOR")
def meus_eventos():
    try:
        eventos = sb.table("eventos").select("*").execute().data or []
        lotes = sb.table("lotes").select("*").execute().data or []
    except Exception as exc:
        return erro(f"falha ao consultar o banco: {exc}"[:300], 500)
    por_evento: dict = {}
    for lote in lotes:
        por_evento.setdefault(lote["evento_id"], []).append(lote)
    meus = []
    for evento in eventos:
        if not pode_gerenciar_evento(g.usuario, evento):
            continue
        evento["lotes"] = por_evento.get(evento["id"], [])
        meus.append(evento)
    return jsonify(meus)


@app.route("/api/eventos", methods=["POST"])
@exigir_login("VENDEDOR")
def criar_evento():
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "titulo", "data_evento")
        try:
            datetime.fromisoformat(str(body["data_evento"]).replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("data_evento inválida (use ISO, ex: 2026-12-15T20:00)")
        lotes_body = body.get("lotes") or []
        if not isinstance(lotes_body, list):
            raise ValueError("lotes precisa ser uma lista")
        lotes_ok = []
        for lote in lotes_body:
            if not isinstance(lote, dict):
                continue
            nome = str(lote.get("nome") or "").strip()
            try:
                qtd = int(lote.get("quantidade", 0))
            except (TypeError, ValueError):
                continue
            if not nome or qtd <= 0:
                continue
            lotes_ok.append({"nome": nome, "quantidade": qtd,
                             "preco": validar_dinheiro(lote.get("preco")),
                             "genero": str(lote.get("genero") or "").strip() or None})
        cap = body.get("capacidade_total")
        evento = {
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "titulo": str(body["titulo"]).strip(),
            "descricao": str(body.get("descricao") or "").strip() or None,
            "data_evento": body["data_evento"],
            "local": str(body.get("local") or "").strip() or None,
            "foto_url": str(body.get("foto_url") or "").strip() or None,
            "idade_minima": max(0, int(body.get("idade_minima", 0))),
            "capacidade_total": int(cap) if cap not in (None, "") else None,
        }
        evento["produtor_id"] = g.usuario["id"]
        res = sb.table("eventos").insert(evento).execute()
        if not res.data:
            return erro("não foi possível criar o evento", 500)
        novo = res.data[0]
        lotes_criados = []
        for lote in lotes_ok:
            payload = {
                "id": str(uuid.uuid4()),
                "created_at": agora_iso(),
                "evento_id": novo["id"],
                "nome": lote["nome"],
                "preco": lote["preco"],
                "quantidade_total": lote["quantidade"],
                "quantidade_disponivel": lote["quantidade"],
                "ativo": True,
            }
            if lote["genero"]:
                payload["genero"] = lote["genero"]
            r = sb.table("lotes").insert(payload).execute()
            if r.data:
                lotes_criados.append(r.data[0])
        novo["lotes"] = lotes_criados
        return jsonify(novo), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao criar evento: {exc}"[:300], 500)


@app.route("/api/eventos/<evento_id>", methods=["PUT"])
@exigir_login("VENDEDOR")
def editar_evento(evento_id):
    body = request.get_json(silent=True) or {}
    try:
        evento = primeira("eventos", "id", evento_id)
        if evento is None:
            return erro("evento não encontrado", 404)
        if not pode_gerenciar_evento(g.usuario, evento):
            return erro("só o dono ou a equipe pode editar este evento", 403)
        mud = {}
        for campo in ("titulo", "descricao", "data_evento", "local",
                      "foto_url", "idade_minima", "capacidade_total"):
            if campo in body:
                mud[campo] = body[campo]
        desconhecidos = [c for c in body if c not in mud]
        if desconhecidos:
            return erro("campos não editáveis: " + ", ".join(desconhecidos))
        if "titulo" in mud:
            mud["titulo"] = str(mud["titulo"]).strip()
            if not mud["titulo"]:
                raise ValueError("titulo não pode ficar vazio")
        if "data_evento" in mud:
            try:
                datetime.fromisoformat(str(mud["data_evento"]).replace("Z", "+00:00"))
            except ValueError:
                raise ValueError("data_evento inválida (use ISO, ex: 2026-12-15T20:00)")
        if "idade_minima" in mud:
            mud["idade_minima"] = max(0, int(mud["idade_minima"]))
        if "capacidade_total" in mud:
            cap = mud["capacidade_total"]
            mud["capacidade_total"] = int(cap) if cap not in (None, "") else None
        for campo in ("descricao", "local", "foto_url"):
            if campo in mud:
                mud[campo] = str(mud[campo] or "").strip() or None
        if evento.get("produtor_id") is None:
            mud["produtor_id"] = g.usuario["id"]
        if not mud:
            return erro("nada para atualizar", 400)
        res = sb.table("eventos").update(mud).eq("id", evento["id"]).execute()
        if not res.data:
            return erro("não foi possível atualizar o evento", 500)
        return jsonify(res.data[0])
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao editar evento: {exc}"[:300], 500)


@app.route("/api/eventos/<evento_id>/lotes", methods=["POST"])
@exigir_login("VENDEDOR")
def criar_lote(evento_id):
    body = request.get_json(silent=True) or {}
    try:
        evento = primeira("eventos", "id", evento_id)
        if evento is None:
            return erro("evento não encontrado", 404)
        if not pode_gerenciar_evento(g.usuario, evento):
            return erro("só o dono ou a equipe pode mexer nos lotes deste evento", 403)
        exigir(body, "nome", "quantidade", "preco")
        nome = str(body["nome"]).strip()
        if not nome:
            raise ValueError("nome do lote não pode ficar vazio")
        try:
            qtd = int(body["quantidade"])
        except (TypeError, ValueError):
            raise ValueError("quantidade inválida")
        if qtd <= 0:
            raise ValueError("quantidade precisa ser maior que zero")
        payload = {
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "evento_id": evento["id"],
            "nome": nome,
            "preco": validar_dinheiro(body["preco"]),
            "quantidade_total": qtd,
            "quantidade_disponivel": qtd,
            "ativo": True,
        }
        genero = str(body.get("genero") or "").strip()
        if genero:
            payload["genero"] = genero
        res = sb.table("lotes").insert(payload).execute()
        if not res.data:
            return erro("não foi possível criar o lote", 500)
        return jsonify(res.data[0]), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao criar lote: {exc}"[:300], 500)


@app.route("/api/lotes/<lote_id>", methods=["PUT"])
@exigir_login("VENDEDOR")
def editar_lote(lote_id):
    body = request.get_json(silent=True) or {}
    try:
        lote = primeira("lotes", "id", lote_id)
        if lote is None:
            return erro("lote não encontrado", 404)
        evento = primeira("eventos", "id", lote["evento_id"])
        if evento is None or not pode_gerenciar_evento(g.usuario, evento):
            return erro("só o dono ou a equipe pode mexer nos lotes deste evento", 403)
        mud = {}
        for campo in ("nome", "preco", "genero", "ativo", "quantidade_total"):
            if campo in body:
                mud[campo] = body[campo]
        desconhecidos = [c for c in body if c not in mud]
        if desconhecidos:
            return erro("campos não editáveis: " + ", ".join(desconhecidos))
        if "nome" in mud:
            mud["nome"] = str(mud["nome"]).strip()
            if not mud["nome"]:
                raise ValueError("nome do lote não pode ficar vazio")
        if "preco" in mud:
            mud["preco"] = validar_dinheiro(mud["preco"])
        if "genero" in mud:
            mud["genero"] = str(mud["genero"] or "").strip() or None
        if "ativo" in mud:
            mud["ativo"] = bool(mud["ativo"])
        if "quantidade_total" in mud:
            try:
                novo_total = int(mud["quantidade_total"])
            except (TypeError, ValueError):
                raise ValueError("quantidade_total inválida")
            if novo_total <= 0:
                raise ValueError("quantidade_total precisa ser maior que zero")
            vendidos = (lote["quantidade_total"] or 0) - (lote["quantidade_disponivel"] or 0)
            if novo_total < vendidos:
                return erro(f"não dá para reduzir abaixo do já vendido ({vendidos})", 409)
            mud["quantidade_total"] = novo_total
            mud["quantidade_disponivel"] = novo_total - vendidos
        if not mud:
            return erro("nada para atualizar", 400)
        res = sb.table("lotes").update(mud).eq("id", lote["id"]).execute()
        if not res.data:
            return erro("não foi possível atualizar o lote", 500)
        return jsonify(res.data[0])
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao editar lote: {exc}"[:300], 500)


@app.route("/api/lotes/<lote_id>", methods=["DELETE"])
@exigir_login("VENDEDOR")
def remover_lote(lote_id):
    try:
        lote = primeira("lotes", "id", lote_id)
        if lote is None:
            return erro("lote não encontrado", 404)
        evento = primeira("eventos", "id", lote["evento_id"])
        if evento is None or not pode_gerenciar_evento(g.usuario, evento):
            return erro("só o dono ou a equipe pode mexer nos lotes deste evento", 403)
        vendas = sb.table("vendas").select("id").eq("lote_id", lote["id"]).limit(1).execute()
        if vendas.data:
            return erro("este lote já tem vendas e não pode ser removido (desative-o)", 409)
        sb.table("lotes").delete().eq("id", lote["id"]).execute()
        return jsonify({"ok": True})
    except Exception as exc:
        return erro(f"falha ao remover lote: {exc}"[:300], 500)


@app.route("/api/vendas", methods=["POST"])
def criar_venda():
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "lote_id", "quantidade", "nome", "cpf",
              "email", "data_nascimento")
        qtd = int(body["quantidade"])
        if qtd <= 0:
            raise ValueError("quantidade precisa ser maior que zero")
        lote = primeira("lotes", "id", body["lote_id"])
        if lote is None:
            return erro("lote não encontrado", 404)
        if not lote["ativo"]:
            return erro("lote inativo", 409)
        evento = primeira("eventos", "id", lote["evento_id"])
        if evento is None:
            return erro("evento do lote não encontrado", 404)
        comprador = buscar_comprador_ou_criar(
            body["nome"], body["cpf"], body["email"], body["data_nascimento"])
        if not comprador.get("ativo", True):
            return erro("comprador bloqueado", 403)
        if comprador.get("data_nascimento") is None:
            return erro("comprador sem data de nascimento cadastrada", 400)
        if idade_em(comprador["data_nascimento"]) < (evento.get("idade_minima") or 0):
            return erro("idade abaixo da classificação do evento", 403)
        vendedor_id = None
        codigo = (body.get("codigo_vendedor") or "").strip()
        if codigo:
            vend = primeira("users", "codigo_vendedor", codigo)
            if vend is None or vend.get("role") != "VENDEDOR":
                return erro("código de vendedor inválido", 404)
            vendedor_id = vend["id"]
        atual = lote["quantidade_disponivel"]
        if qtd > atual:
            return erro("estoque insuficiente", 409)
        baixa = sb.table("lotes").update(
            {"quantidade_disponivel": atual - qtd}
        ).eq("id", lote["id"]).eq("quantidade_disponivel", atual).execute()
        if not baixa.data:
            return erro("estoque mudou durante a compra, tente de novo", 409)
        try:
            preco_lote = float(lote["preco"])
        except (TypeError, ValueError):
            return erro("lote com preço inválido no banco", 500)
        preco_total = round(qtd * preco_lote, 2)
        res = sb.table("vendas").insert({
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "evento_id": evento["id"],
            "lote_id": lote["id"],
            "vendedor_id": vendedor_id,
            "comprador_id": comprador["id"],
            "quantidade": qtd,
            "preco_total": preco_total,
            "status": "PENDENTE",
        }).execute()
        if not res.data:
            return erro("não foi possível registrar a venda", 500)
        venda = res.data[0]
        return jsonify(venda), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao criar venda: {exc}"[:300], 500)


@app.route("/api/vendas/<venda_id>/comprovante", methods=["POST"])
def anexar_comprovante(venda_id):
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "id_pix", "valor")
        venda = primeira("vendas", "id", venda_id)
        if venda is None:
            return erro("venda não encontrada", 404)
        if venda["status"] != "PENDENTE":
            return erro("só vendas PENDENTES recebem comprovante", 409)
        try:
            total = round(float(venda["preco_total"]), 2)
        except (TypeError, ValueError):
            return erro("venda com total inválido no banco", 500)
        if not valores_iguais(validar_dinheiro(body["valor"]), total):
            return erro("valor do comprovante difere do total da venda", 400)
        id_pix = str(body["id_pix"]).strip()
        if primeira("comprovantes", "id_pix", id_pix) is not None:
            return erro("este Pix já foi usado em outra venda", 409)
        res = sb.table("comprovantes").insert({
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "venda_id": venda["id"],
            "id_pix": id_pix,
            "valor_total": total,
            "data_pagamento": agora_iso(),
            "status": "VALIDO",
        }).execute()
        if not res.data:
            return erro("não foi possível anexar o comprovante", 500)
        return jsonify(res.data[0]), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        msg = str(exc).lower()
        if "duplicate" in msg or "unique" in msg:
            return erro("este Pix já foi usado em outra venda", 409)
        return erro(f"falha ao anexar comprovante: {exc}"[:300], 500)


@app.route("/api/vendas/<venda_id>/aprovar", methods=["POST"])
@exigir_login("VENDEDOR")
def aprovar_venda(venda_id):
    try:
        venda = primeira("vendas", "id", venda_id)
        if venda is None:
            return erro("venda não encontrada", 404)
        if not pode_gerenciar_venda(g.usuario, venda):
            return erro("só o vendedor ou a equipe do evento pode aprovar", 403)
        if venda["status"] != "PENDENTE":
            return erro("só vendas PENDENTES podem ser aprovadas", 409)
        if primeira("comprovantes", "venda_id", venda["id"]) is None:
            return erro("venda sem comprovante anexado", 409)
        if primeira("ingressos", "venda_id", venda["id"]) is not None:
            return erro("ingressos desta venda já foram emitidos", 409)
        comprador = primeira("users", "id", venda["comprador_id"])
        if comprador is None:
            return erro("comprador da venda não encontrado", 404)
        ingressos = []
        for i in range(venda["quantidade"]):
            r = sb.table("ingressos").insert({
                "id": str(uuid.uuid4()),
                "created_at": agora_iso(),
                "venda_id": venda["id"],
                "lote_id": venda["lote_id"],
                "nome_titular": comprador["nome"],
                "cpf_titular": comprador["cpf"],
                "email_titular": comprador["email"],
                "qr_hash": gerar_qr(venda["id"], i + 1, venda["quantidade"]),
                "status_acesso": "DISPONIVEL",
            }).execute()
            if not r.data:
                return erro("falha ao emitir ingressos", 500)
            ingressos.append(r.data[0])
        sb.table("vendas").update({"status": "APROVADA"}).eq("id", venda["id"]).execute()
        venda["status"] = "APROVADA"
        return jsonify({"venda": venda, "ingressos": ingressos})
    except Exception as exc:
        return erro(f"falha ao aprovar venda: {exc}"[:300], 500)


@app.route("/api/vendas/<venda_id>/cancelar", methods=["POST"])
@exigir_login("VENDEDOR")
def cancelar_venda(venda_id):
    try:
        venda = primeira("vendas", "id", venda_id)
        if venda is None:
            return erro("venda não encontrada", 404)
        if not pode_gerenciar_venda(g.usuario, venda):
            return erro("só o vendedor ou a equipe do evento pode cancelar", 403)
        if venda["status"] in ("CANCELADA", "REPROVADA"):
            return erro("venda já finalizada", 409)
        lote = primeira("lotes", "id", venda["lote_id"])
        upd = sb.table("vendas").update({"status": "CANCELADA"}
            ).eq("id", venda["id"]).eq("status", venda["status"]).execute()
        if not upd.data:
            return erro("venda já finalizada", 409)
        if lote is not None:
            sb.table("lotes").update(
                {"quantidade_disponivel":
                 lote["quantidade_disponivel"] + venda["quantidade"]}
            ).eq("id", lote["id"]).execute()
        sb.table("ingressos").update(
            {"status_acesso": "CANCELADO"}).eq("venda_id", venda["id"]).execute()
        venda["status"] = "CANCELADA"
        return jsonify(venda)
    except Exception as exc:
        return erro(f"falha ao cancelar venda: {exc}"[:300], 500)


@app.route("/api/vendas")
@exigir_login("VENDEDOR")
def listar_vendas():
    status = (request.args.get("status") or "").strip().upper()
    evento_id = (request.args.get("evento_id") or "").strip()
    if status and status not in ("PENDENTE", "APROVADA", "REPROVADA", "CANCELADA"):
        return erro("status inválido (?status=PENDENTE|APROVADA|REPROVADA|CANCELADA)")
    if evento_id and not UUID_RE.match(evento_id):
        return erro("evento_id inválido")
    try:
        q = sb.table("vendas").select("*")
        if status:
            q = q.eq("status", status)
        if evento_id:
            q = q.eq("evento_id", evento_id)
        vendas = q.execute().data or []
        saida = []
        for venda in vendas:
            if not pode_gerenciar_venda(g.usuario, venda):
                continue
            lote = primeira("lotes", "id", venda["lote_id"])
            evento = primeira("eventos", "id", venda["evento_id"])
            comprador = primeira("users", "id", venda["comprador_id"])
            comp = primeira("comprovantes", "venda_id", venda["id"])
            item = dict(venda)
            item["evento_titulo"] = (evento or {}).get("titulo")
            item["lote_nome"] = (lote or {}).get("nome")
            item["comprador_nome"] = (comprador or {}).get("nome")
            item["comprador_email"] = (comprador or {}).get("email")
            item["comprovante"] = None if comp is None else {
                "id_pix": comp["id_pix"],
                "valor_total": comp["valor_total"],
                "data_pagamento": comp["data_pagamento"],
                "status": comp["status"],
            }
            saida.append(item)
        return jsonify(saida)
    except Exception as exc:
        return erro(f"falha ao listar vendas: {exc}"[:300], 500)


@app.route("/api/ingressos")
def meus_ingressos():
    email = (request.args.get("email") or "").strip().lower()
    if not email_valido(email):
        return erro("informe um e-mail válido (?email=...)")
    try:
        res = sb.table("ingressos").select("*").eq("email_titular", email).execute()
        return jsonify(res.data or [])
    except Exception as exc:
        return erro(f"falha ao consultar ingressos: {exc}"[:300], 500)


@app.route("/api/duvidas", methods=["POST"])
def criar_duvida():
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "pergunta", "email")
        pergunta = str(body["pergunta"]).strip()
        email = body["email"].strip().lower()
        if not pergunta:
            raise ValueError("escreva sua dúvida")
        if not email_valido(email):
            raise ValueError("e-mail inválido")
        res = sb.table("duvidas").insert({
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "pergunta": pergunta,
            "email": email,
            "lida": False,
        }).execute()
        if not res.data:
            return erro("não foi possível enviar sua dúvida", 500)
        return jsonify({"ok": True}), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao enviar dúvida: {exc}"[:300], 500)


@app.route("/api/checkin", methods=["POST"])
@exigir_login("VALIDADOR")
def checkin():
    body = request.get_json(silent=True) or {}
    qr = (body.get("qr_hash") or "").strip()
    if not qr:
        return erro("informe o qr_hash")
    try:
        ing = primeira("ingressos", "qr_hash", qr)
        if ing is None:
            return erro("ingresso não encontrado", 404)
        if ing["status_acesso"] != "DISPONIVEL":
            return erro("ingresso já utilizado ou cancelado", 409)
        ok = sb.table("ingressos").update(
            {"status_acesso": "UTILIZADO", "data_checkin": agora_iso()}
        ).eq("id", ing["id"]).eq("status_acesso", "DISPONIVEL").execute()
        if not ok.data:
            return erro("ingresso já utilizado ou cancelado", 409)
        return jsonify(ok.data[0])
    except Exception as exc:
        return erro(f"falha no check-in: {exc}"[:300], 500)


@app.route("/api/auth/login", methods=["POST"])
def login():
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "email", "senha")
        user = primeira("users", "email", body["email"].strip().lower())
        if user is None or not user.get("ativo", True):
            return erro("e-mail ou senha inválidos", 401)
        if not check_password_hash(user["senha_hash"], body["senha"]):
            return erro("e-mail ou senha inválidos", 401)
        return jsonify({"token": gerar_token(user), "id": user["id"],
                        "nome": user["nome"], "email": user["email"],
                        "role": user["role"]})
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha no login: {exc}"[:300], 500)


@app.route("/api/auth/senha", methods=["POST"])
@exigir_login()
def trocar_senha():
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "senha_atual", "senha_nova")
        if len(body["senha_nova"]) < 4:
            raise ValueError("a nova senha precisa de ao menos 4 caracteres")
        if not check_password_hash(g.usuario["senha_hash"], body["senha_atual"]):
            return erro("senha atual incorreta", 401)
        res = sb.table("users").update(
            {"senha_hash": generate_password_hash(body["senha_nova"])}
        ).eq("id", g.usuario["id"]).execute()
        if not res.data:
            return erro("não foi possível trocar a senha", 500)
        return jsonify({"ok": True})
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao trocar senha: {exc}"[:300], 500)


@app.route("/api/auth/cadastro", methods=["POST"])
def cadastro_comprador():
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "nome", "email", "cpf", "data_nascimento", "senha")
        nome = str(body["nome"]).strip()
        email = body["email"].strip().lower()
        cpf = body["cpf"].strip()
        if not nome:
            raise ValueError("informe seu nome")
        if not email_valido(email):
            raise ValueError("e-mail inválido")
        if len(body["senha"]) < 8:
            raise ValueError("a senha precisa de ao menos 8 caracteres")
        try:
            nasc = date.fromisoformat(body["data_nascimento"])
        except (TypeError, ValueError):
            raise ValueError("data_nascimento inválida (use AAAA-MM-DD)")
        if nasc > date.today():
            raise ValueError("data de nascimento no futuro")
        if primeira("users", "email", email) is not None:
            return erro("este e-mail já tem cadastro", 409)
        if primeira("users", "cpf", cpf) is not None:
            return erro("este CPF já tem cadastro", 409)
        res = sb.table("users").insert({
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "nome": nome,
            "email": email,
            "cpf": cpf,
            "senha_hash": generate_password_hash(body["senha"]),
            "role": "COMPRADOR",
            "perfil_enum": "COMPRADOR",
            "ativo": True,
            "data_nascimento": body["data_nascimento"],
        }).execute()
        if not res.data:
            return erro("não foi possível criar sua conta", 500)
        user = res.data[0]
        return jsonify({"token": gerar_token(user), "id": user["id"],
                        "nome": user["nome"], "email": user["email"],
                        "role": user["role"]}), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        msg = str(exc).lower()
        if "duplicate" in msg or "unique" in msg:
            return erro("e-mail ou CPF já cadastrado", 409)
        return erro(f"falha no cadastro: {exc}"[:300], 500)


@app.route("/api/auth/eu")
@exigir_login()
def meu_perfil():
    return jsonify(publico(g.usuario))


@app.route("/api/admin/usuarios", methods=["POST"])
@exigir_login("ADMIN")
def admin_criar_usuario():
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "nome", "email", "cpf", "senha")
        role = str(body.get("role") or "VENDEDOR").strip().upper()
        if role not in ("VENDEDOR", "VALIDADOR"):
            return erro("role precisa ser VENDEDOR ou VALIDADOR")
        email = body["email"].strip().lower()
        cpf = body["cpf"].strip()
        if not email_valido(email):
            raise ValueError("e-mail inválido")
        if len(body["senha"]) < 4:
            raise ValueError("senha precisa de ao menos 4 caracteres")
        if primeira("users", "email", email) is not None:
            return erro("e-mail já cadastrado", 409)
        if primeira("users", "cpf", cpf) is not None:
            return erro("CPF já cadastrado", 409)
        novo = {
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "nome": str(body["nome"]).strip(),
            "email": email,
            "cpf": cpf,
            "senha_hash": generate_password_hash(body["senha"]),
            "role": role,
            "perfil_enum": role,
            "ativo": True,
        }
        if role == "VENDEDOR":
            exigir(body, "codigo_vendedor")
            codigo = str(body["codigo_vendedor"]).strip()
            if primeira("users", "codigo_vendedor", codigo) is not None:
                return erro("código de vendedor já cadastrado", 409)
            try:
                comissao = float(body.get("comissao", 0.10))
            except (TypeError, ValueError):
                raise ValueError("comissao inválida (use 0 a 1)")
            if not 0 <= comissao <= 1:
                raise ValueError("comissao precisa estar entre 0 e 1")
            novo["codigo_vendedor"] = codigo
            novo["comissao"] = comissao
            empresa = str(body.get("empresa") or "").strip()
            if empresa:
                novo["empresa"] = empresa
        res = sb.table("users").insert(novo).execute()
        if not res.data:
            return erro("não foi possível criar o usuário", 500)
        return jsonify(publico(res.data[0])), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        msg = str(exc).lower()
        if "duplicate" in msg or "unique" in msg:
            return erro("e-mail, CPF ou código já cadastrado", 409)
        return erro(f"falha ao criar usuário: {exc}"[:300], 500)


@app.route("/api/admin/duvidas")
@exigir_login("ADMIN")
def admin_listar_duvidas():
    try:
        q = sb.table("duvidas").select("*").order("created_at", desc=True)
        return jsonify(q.execute().data or [])
    except Exception as exc:
        return erro(f"falha ao listar dúvidas: {exc}"[:300], 500)


@app.route("/api/admin/duvidas/<did>", methods=["PATCH"])
@exigir_login("ADMIN")
def admin_marcar_duvida(did):
    body = request.get_json(silent=True) or {}
    try:
        if "lida" not in body:
            raise ValueError("informe lida (true/false)")
        alvo = primeira("duvidas", "id", did)
        if alvo is None:
            return erro("mensagem não encontrada", 404)
        res = sb.table("duvidas").update(
            {"lida": bool(body["lida"])}
        ).eq("id", alvo["id"]).execute()
        if not res.data:
            return erro("não foi possível atualizar", 500)
        return jsonify(res.data[0])
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao atualizar dúvida: {exc}"[:300], 500)


@app.route("/api/admin/usuarios")
@exigir_login("ADMIN")
def admin_listar_usuarios():
    role = (request.args.get("role") or "").strip().upper()
    if role and role not in ("ADMIN", "VENDEDOR", "COMPRADOR", "VALIDADOR"):
        return erro("role inválida (?role=ADMIN|VENDEDOR|COMPRADOR|VALIDADOR)")
    try:
        q = sb.table("users").select(
            "id,nome,email,cpf,role,ativo,codigo_vendedor,comissao,"
            "empresa,data_nascimento,created_at")
        if role:
            q = q.eq("role", role)
        return jsonify(q.execute().data or [])
    except Exception as exc:
        return erro(f"falha ao listar usuários: {exc}"[:300], 500)


@app.route("/api/admin/usuarios/<uid>", methods=["PATCH"])
@exigir_login("ADMIN")
def admin_editar_usuario(uid):
    body = request.get_json(silent=True) or {}
    try:
        alvo = primeira("users", "id", uid)
        if alvo is None:
            return erro("usuário não encontrado", 404)
        if alvo["role"] == "ADMIN":
            return erro("o ADMIN só muda pelo banco (é login único)", 403)
        mud = {}
        for campo in ("nome", "codigo_vendedor", "comissao", "empresa", "ativo"):
            if campo in body:
                mud[campo] = body[campo]
        desconhecidos = [c for c in body if c not in mud]
        if desconhecidos:
            return erro("campos não editáveis: " + ", ".join(desconhecidos))
        if "nome" in mud:
            mud["nome"] = str(mud["nome"]).strip()
            if not mud["nome"]:
                raise ValueError("nome não pode ficar vazio")
        if "codigo_vendedor" in mud:
            mud["codigo_vendedor"] = str(mud["codigo_vendedor"]).strip()
            if not mud["codigo_vendedor"]:
                raise ValueError("codigo_vendedor não pode ficar vazio")
        if "comissao" in mud:
            try:
                mud["comissao"] = float(mud["comissao"])
            except (TypeError, ValueError):
                raise ValueError("comissao inválida (use 0 a 1)")
            if not 0 <= mud["comissao"] <= 1:
                raise ValueError("comissao precisa estar entre 0 e 1")
        if "empresa" in mud:
            mud["empresa"] = str(mud["empresa"] or "").strip() or None
        if "ativo" in mud:
            if not isinstance(mud["ativo"], bool):
                raise ValueError("ativo precisa ser true ou false")
        if not mud:
            return erro("nada para atualizar", 400)
        res = sb.table("users").update(mud).eq("id", alvo["id"]).execute()
        if not res.data:
            return erro("não foi possível atualizar o usuário", 500)
        return jsonify(publico(res.data[0]))
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        msg = str(exc).lower()
        if "duplicate" in msg or "unique" in msg:
            return erro("código de vendedor já cadastrado", 409)
        return erro(f"falha ao editar usuário: {exc}"[:300], 500)


@app.route("/api/admin/usuarios/<uid>/senha", methods=["POST"])
@exigir_login("ADMIN")
def admin_reset_senha(uid):
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "senha")
        if len(body["senha"]) < 4:
            raise ValueError("senha precisa de ao menos 4 caracteres")
        alvo = primeira("users", "id", uid)
        if alvo is None:
            return erro("usuário não encontrado", 404)
        if alvo["role"] == "ADMIN":
            return erro("o ADMIN só muda pelo banco (é login único)", 403)
        res = sb.table("users").update(
            {"senha_hash": generate_password_hash(body["senha"])}
        ).eq("id", alvo["id"]).execute()
        if not res.data:
            return erro("não foi possível redefinir a senha", 500)
        return jsonify(publico(res.data[0]))
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao redefinir senha: {exc}"[:300], 500)


if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(host="127.0.0.1", port=5000, debug=debug)
