function guardarSessao(token, perfil) {
    sessionStorage.setItem("flima_token", token);
    sessionStorage.setItem("flima_perfil", JSON.stringify(perfil));
}

function pegarToken() {
    return sessionStorage.getItem("flima_token") || "";
}

function pegarPerfil() {
    try {
        return JSON.parse(sessionStorage.getItem("flima_perfil") || "null");
    } catch (e) {
        return null;
    }
}

function sair() {
    sessionStorage.removeItem("flima_token");
    sessionStorage.removeItem("flima_perfil");
}


function esc(texto) {
    return String(texto === null || texto === undefined ? "" : texto)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function moeda(valor) {
    return Number(valor).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function formatarDia(iso) {
    if (!iso) return "-";
    const data = new Date(iso);
    if (isNaN(data)) return String(iso);
    return data.toLocaleDateString("pt-BR");
}

function formatarDataHora(iso) {
    if (!iso) return "-";
    const data = new Date(iso);
    if (isNaN(data)) return String(iso);
    return data.toLocaleString("pt-BR", {
        day: "2-digit", month: "2-digit", year: "numeric",
        hour: "2-digit", minute: "2-digit"
    });
}

function lerParam(nome) {
    return new URLSearchParams(window.location.search).get(nome) || "";
}

function dizer(id, mensagem, ok) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = mensagem;
    el.style.display = mensagem ? "block" : "none";
    el.style.background = "#ffffff";
    el.style.color = ok ? "#0a5c2f" : "#8b0020";
    el.style.fontWeight = "bold";
    el.style.padding = "8px";
    el.style.borderRadius = "8px";
    el.style.marginTop = "10px";
}

async function chamarApi(caminho, opcoes) {
    const cfg = opcoes || {};
    const cabecalhos = { "Content-Type": "application/json" };
    const comToken = cfg.comToken || false;
    if (comToken) {
        const token = pegarToken();
        if (!token) throw new Error("Entre com seu login primeiro.");
        cabecalhos["Authorization"] = "Bearer " + token;
    }
    let resposta;
    try {
        resposta = await fetch(caminho, {
            method: cfg.metodo || "GET",
            headers: cabecalhos,
            body: cfg.corpo ? JSON.stringify(cfg.corpo) : undefined
        });
    } catch (e) {
        throw new Error("Não consegui falar com o servidor. Rode a API e abra via http://127.0.0.1:5000 (não abra o HTML como arquivo).");
    }
    let dados = null;
    try {
        dados = await resposta.json();
    } catch (e) {
        dados = null;
    }
    if (!resposta.ok) {
        if (resposta.status === 401 && comToken) sair();
        const msg = (dados && dados.erro) || ("Falha " + resposta.status);
        throw new Error(msg);
    }
    return dados;
}

async function listarEventos() {
    return await chamarApi("/api/eventos");
}

async function mapaLotes() {
    const eventos = await listarEventos();
    const mapa = {};
    eventos.forEach(function (ev) {
        (ev.lotes || []).forEach(function (lote) {
            mapa[lote.id] = { evento: ev, lote: lote };
        });
    });
    return { eventos: eventos, mapa: mapa };
}


// A API nao guarda foto do evento, entao os cartoes revezam as imagens locais.
const IMAGENS_EVENTO = ["assets/teatro.JPG", "assets/show2.JPG"];

function cartaoHtml(ev, i) {
    const img = IMAGENS_EVENTO[i % IMAGENS_EVENTO.length];
    const link = "evento.html?id=" + encodeURIComponent(ev.id);
    return '<div class="cartao"><div class="cartao-giro">' +
        '<div class="cartao-frente">' +
        '<img src="' + img + '" alt="' + esc(ev.titulo) + '">' +
        "<h3>" + esc(ev.titulo) + "</h3>" +
        "<p>" + esc(formatarDia(ev.data_evento)) + "</p>" +
        '<a href="' + link + '" class="botao">Ver detalhes</a>' +
        "</div>" +
        '<div class="cartao-tras">' +
        "<p>" + esc(ev.local || "-") + ". Idade minima: " +
        esc(ev.idade_minima || 0) + " anos.</p>" +
        '<a href="' + link + '" class="botao">Abrir evento</a>' +
        "</div></div></div>";
}

async function initIndex() {
    const formAjuda = document.getElementById("form-ajuda");
    if (formAjuda) {
        formAjuda.addEventListener("submit", function (e) {
            e.preventDefault();
            dizer("retorno-ajuda", "O envio de perguntas ainda nao esta ligado ao servidor.", false);
        });
    }
    try {
        const eventos = await listarEventos();
        if (!eventos.length) {
            dizer("retorno-eventos", "Nenhum evento publicado ainda.", false);
            return;
        }
        document.getElementById("lista-eventos").innerHTML =
            eventos.map(cartaoHtml).join("");
    } catch (e) {
        dizer("retorno-eventos", "Nao deu para carregar os eventos: " + e.message, false);
    }
}


async function initEvento() {
    try {
        const eventos = await listarEventos();
        const id = lerParam("id");
        let escolhido = null;
        eventos.forEach(function (ev) {
            if (ev.id === id) escolhido = ev;
        });
        if (!escolhido && !id && eventos.length) escolhido = eventos[0];
        if (!escolhido) {
            dizer("retorno-evento", "Evento nao encontrado. Volte e escolha um evento na pagina inicial.", false);
            return;
        }
        document.getElementById("titulo-evento").textContent = escolhido.titulo;
        document.getElementById("data-evento").textContent = formatarDataHora(escolhido.data_evento);
        document.getElementById("local-evento").textContent = escolhido.local || "-";
        document.getElementById("descricao-evento").textContent = escolhido.descricao || "-";
        document.getElementById("idade-evento").textContent = (escolhido.idade_minima || 0) + " anos";
        const corpo = document.getElementById("corpo-lotes");
        const lotes = escolhido.lotes || [];
        if (!lotes.length) {
            corpo.innerHTML = '<tr><td colspan="4">Sem lotes publicados.</td></tr>';
            return;
        }
        corpo.innerHTML = lotes.map(function (lote) {
            const disp = lote.quantidade_disponivel || 0;
            const pode = lote.ativo && disp > 0;
            const acao = pode
                ? '<a href="compra.html?evento=' + encodeURIComponent(escolhido.id) +
                  "&lote=" + encodeURIComponent(lote.id) + '" class="botao">Comprar</a>'
                : "Esgotado";
            return "<tr><td>" + esc(lote.nome) + "</td><td>" + esc(moeda(lote.preco)) +
                "</td><td>" + esc(disp) + "</td><td>" + acao + "</td></tr>";
        }).join("");
    } catch (e) {
        dizer("retorno-evento", "Nao deu para carregar o evento: " + e.message, false);
    }
}


async function initCompra() {
    const idEvento = lerParam("evento");
    const idLote = lerParam("lote");
    try {
        const dados = await mapaLotes();
        const eventos = dados.eventos;
        let escolhido = null;
        eventos.forEach(function (ev) {
            if (ev.id === idEvento) escolhido = ev;
        });
        if (!escolhido && idLote && dados.mapa[idLote]) escolhido = dados.mapa[idLote].evento;
        if (!escolhido) {
            dizer("retorno-compra", "Escolha um evento na pagina inicial primeiro.", false);
            return;
        }
        document.getElementById("resumo-compra").textContent =
            "Evento: " + escolhido.titulo + " — " + formatarDia(escolhido.data_evento);
        const sel = document.getElementById("selecao-lote");
        sel.innerHTML = (escolhido.lotes || []).map(function (lote) {
            const disp = lote.quantidade_disponivel || 0;
            const rotulo = lote.nome + " — " + moeda(lote.preco) + " (" + disp + " disp.)";
            const travado = (!lote.ativo || disp <= 0) ? " disabled" : "";
            const marcado = (lote.id === idLote) ? " selected" : "";
            return '<option value="' + esc(lote.id) + '"' + travado + marcado + ">" +
                esc(rotulo) + "</option>";
        }).join("");
    } catch (e) {
        dizer("retorno-compra", "Nao deu para carregar o evento: " + e.message, false);
    }
    document.getElementById("form-compra").addEventListener("submit", async function (e) {
        e.preventDefault();
        const corpo = {
            lote_id: document.getElementById("selecao-lote").value,
            quantidade: Number(document.getElementById("campo-quantidade").value),
            nome: document.getElementById("campo-nome").value.trim(),
            cpf: document.getElementById("campo-cpf").value.trim(),
            email: document.getElementById("campo-email").value.trim(),
            data_nascimento: document.getElementById("campo-nascimento").value,
            codigo_vendedor: document.getElementById("campo-codigo").value.trim()
        };
        try {
            const venda = await chamarApi("/api/vendas", { metodo: "POST", corpo: corpo });
            document.getElementById("passo-comprovante").style.display = "block";
            document.getElementById("resumo-venda").textContent =
                "Venda " + venda.id + " criada (PENDENTE). Total: " + moeda(venda.preco_total) + ".";
            document.getElementById("campo-valor").value = Number(venda.preco_total).toFixed(2);
            document.getElementById("form-compra").style.display = "none";
            document.getElementById("form-comprovante").setAttribute("data-venda", venda.id);
            dizer("retorno-compra", "Venda criada! Agora anexe o comprovante Pix.", true);
        } catch (err) {
            dizer("retorno-compra", err.message, false);
        }
    });
    document.getElementById("form-comprovante").addEventListener("submit", async function (e) {
        e.preventDefault();
        const vendaId = e.target.getAttribute("data-venda") || "";
        try {
            await chamarApi("/api/vendas/" + encodeURIComponent(vendaId) + "/comprovante", {
                metodo: "POST",
                corpo: {
                    id_pix: document.getElementById("campo-pix").value.trim(),
                    valor: Number(document.getElementById("campo-valor").value)
                }
            });
            dizer("retorno-compra", "Comprovante anexado! Aguarde a aprovacao do vendedor.", true);
            document.getElementById("form-comprovante").style.display = "none";
        } catch (err) {
            dizer("retorno-compra", err.message, false);
        }
    });
}


function mostrarAreasLogadas() {
    const perfil = pegarPerfil();
    const logado = !!pegarToken() && !!perfil;
    document.getElementById("form-login").style.display = logado ? "none" : "block";
    document.getElementById("area-logada").style.display = logado ? "block" : "none";
    const botoes = document.getElementById("botoes-perfil");
    const secaoVendedor = document.getElementById("secao-vendedor");
    if (secaoVendedor) secaoVendedor.style.display = "none";
    if (!logado) {
        botoes.innerHTML = "";
        return;
    }
    document.getElementById("ola-usuario").textContent =
        "Ola, " + perfil.nome + " (" + perfil.role + ")";
    let html = "";
    if (perfil.role === "ADMIN") html += '<p><a href="admin.html" class="botao">Abrir administracao</a></p>';
    if (perfil.role === "VALIDADOR") html += '<p><a href="portaria.html" class="botao">Abrir portaria</a></p>';
    botoes.innerHTML = html;
    if (perfil.role === "VENDEDOR" && secaoVendedor) {
        secaoVendedor.style.display = "block";
        carregarVendas();
    }
}

async function carregarVendas() {
    try {
        const vendas = await chamarApi("/api/vendas?status=PENDENTE", { comToken: true });
        const corpo = document.getElementById("corpo-vendas");
        if (!vendas.length) {
            corpo.innerHTML = '<tr><td colspan="6">Nenhuma venda pendente.</td></tr>';
            return;
        }
        corpo.innerHTML = vendas.map(function (v) {
            const comp = v.comprovante ? ("Sim (" + v.comprovante.id_pix + ")") : "Nao";
            return "<tr><td>" + esc(v.evento_titulo || "-") + "</td>" +
                "<td>" + esc(v.lote_nome || "-") + "</td>" +
                "<td>" + esc(v.quantidade) + "</td>" +
                "<td>" + esc(moeda(v.preco_total)) + "</td>" +
                "<td>" + esc(v.comprador_nome || "-") + "<br>" + esc(comp) + "</td>" +
                '<td><button type="button" class="botao" data-acao="aprovar" data-id="' +
                esc(v.id) + '">Aprovar</button> ' +
                '<button type="button" class="botao" data-acao="cancelar" data-id="' +
                esc(v.id) + '">Cancelar</button></td></tr>';
        }).join("");
    } catch (err) {
        dizer("retorno-vendedor", err.message, false);
    }
}

async function initConta() {
    mostrarAreasLogadas();
    document.getElementById("form-login").addEventListener("submit", async function (e) {
        e.preventDefault();
        try {
            const dados = await chamarApi("/api/auth/login", {
                metodo: "POST",
                corpo: {
                    email: document.getElementById("login-email").value.trim(),
                    senha: document.getElementById("login-senha").value
                }
            });
            guardarSessao(dados.token, {
                id: dados.id, nome: dados.nome, email: dados.email, role: dados.role
            });
            dizer("retorno-login", "Bem-vindo, " + dados.nome + "!", true);
            mostrarAreasLogadas();
        } catch (err) {
            dizer("retorno-login", err.message, false);
        }
    });
    document.getElementById("botao-sair").addEventListener("click", function () {
        sair();
        mostrarAreasLogadas();
        dizer("retorno-login", "Voce saiu.", true);
    });
    document.getElementById("form-ingressos").addEventListener("submit", async function (e) {
        e.preventDefault();
        const email = document.getElementById("busca-email").value.trim();
        try {
            const ingressos = await chamarApi("/api/ingressos?email=" + encodeURIComponent(email));
            let mapa = {};
            try {
                mapa = (await mapaLotes()).mapa;
            } catch (e2) {
                mapa = {};
            }
            const lista = document.getElementById("lista-ingressos");
            if (!ingressos.length) {
                lista.innerHTML = "";
                dizer("retorno-ingressos", "Nenhum ingresso para este e-mail.", false);
                return;
            }
            const primeiro = ingressos[0];
            document.getElementById("perfil-conteudo").textContent =
                "Titular: " + primeiro.nome_titular + " — " + primeiro.email_titular;
            lista.innerHTML = ingressos.map(function (ing) {
                const ref = mapa[ing.lote_id] || {};
                const titulo = ref.evento ? ref.evento.titulo : "Evento";
                const lote = ref.lote ? ref.lote.nome : "-";
                return '<div class="ingresso"><p><b>' + esc(titulo) + "</b> - " +
                    esc(lote) + "</p>" +
                    '<div class="qr">' + esc(ing.qr_hash) + "</div>" +
                    "<p>Status: " + esc(ing.status_acesso) + "</p></div>";
            }).join("");
            dizer("retorno-ingressos", ingressos.length + " ingresso(s) encontrado(s).", true);
        } catch (err) {
            dizer("retorno-ingressos", err.message, false);
        }
    });
    document.getElementById("corpo-vendas").addEventListener("click", async function (e) {
        const botao = e.target.closest ? e.target.closest("button[data-acao]") : null;
        if (!botao) return;
        const id = botao.getAttribute("data-id");
        const acao = botao.getAttribute("data-acao");
        try {
            await chamarApi("/api/vendas/" + encodeURIComponent(id) + "/" + acao, {
                metodo: "POST", comToken: true
            });
            dizer("retorno-vendedor", "Venda " + acao + " com sucesso!", true);
            carregarVendas();
        } catch (err) {
            dizer("retorno-vendedor", err.message, false);
        }
    });
}


async function carregarUsuarios() {
    const role = document.getElementById("filtro-role").value;
    try {
        const usuarios = await chamarApi("/api/admin/usuarios?role=" + encodeURIComponent(role), {
            comToken: true
        });
        const corpo = document.getElementById("corpo-usuarios");
        if (!usuarios.length) {
            corpo.innerHTML = '<tr><td colspan="7">Nenhum usuario.</td></tr>';
        } else {
            corpo.innerHTML = usuarios.map(function (u) {
                const acao = u.ativo ? "bloquear" : "desbloquear";
                const rotulo = u.ativo ? "Bloquear" : "Desbloquear";
                const comissao = (u.comissao === null || u.comissao === undefined) ? "-" : u.comissao;
                return "<tr><td>" + esc(u.nome) + "</td><td>" + esc(u.email) + "</td>" +
                    "<td>" + esc(u.codigo_vendedor || "-") + "</td>" +
                    "<td>" + esc(comissao) + "</td>" +
                    "<td>" + esc(u.empresa || "-") + "</td>" +
                    "<td>" + (u.ativo ? "Sim" : "Nao") + "</td>" +
                    '<td><button type="button" class="botao" data-acao="' + acao +
                    '" data-id="' + esc(u.id) + '">' + rotulo + "</button></td></tr>";
            }).join("");
        }
        const opcoes = usuarios.map(function (u) {
            return '<option value="' + esc(u.id) + '">' + esc(u.nome) +
                " (" + esc(u.role) + ")</option>";
        }).join("");
        document.getElementById("selecao-comissao").innerHTML = opcoes;
        document.getElementById("selecao-senha").innerHTML = opcoes;
    } catch (err) {
        dizer("retorno-admin", err.message, false);
    }
}

async function initAdmin() {
    const perfil = pegarPerfil();
    if (!pegarToken() || !perfil || perfil.role !== "ADMIN") {
        document.getElementById("conteudo-admin").style.display = "none";
        dizer("aviso-admin", "Acesso restrito. Entre como ADMIN na pagina Minha Conta.", false);
        return;
    }
    dizer("aviso-admin", "Logado como " + perfil.nome + ".", true);
    await carregarUsuarios();
    document.getElementById("filtro-role").addEventListener("change", carregarUsuarios);
    document.getElementById("corpo-usuarios").addEventListener("click", async function (e) {
        const botao = e.target.closest ? e.target.closest("button[data-acao]") : null;
        if (!botao) return;
        const id = botao.getAttribute("data-id");
        const ativo = botao.getAttribute("data-acao") === "desbloquear";
        try {
            await chamarApi("/api/admin/usuarios/" + encodeURIComponent(id), {
                metodo: "PATCH", comToken: true, corpo: { ativo: ativo }
            });
            dizer("retorno-admin", ativo ? "Usuario desbloqueado!" : "Usuario bloqueado!", true);
            carregarUsuarios();
        } catch (err) {
            dizer("retorno-admin", err.message, false);
        }
    });
    document.getElementById("form-criar").addEventListener("submit", async function (e) {
        e.preventDefault();
        const corpo = {
            nome: document.getElementById("novo-nome").value.trim(),
            email: document.getElementById("novo-email").value.trim(),
            cpf: document.getElementById("novo-cpf").value.trim(),
            senha: document.getElementById("nova-senha").value,
            role: document.getElementById("novo-role").value,
            codigo_vendedor: document.getElementById("novo-codigo").value.trim(),
            empresa: document.getElementById("nova-empresa").value.trim()
        };
        const comissao = document.getElementById("nova-comissao").value;
        if (comissao !== "") corpo.comissao = Number(comissao);
        try {
            await chamarApi("/api/admin/usuarios", { metodo: "POST", comToken: true, corpo: corpo });
            dizer("retorno-admin", "Usuario criado!", true);
            e.target.reset();
            carregarUsuarios();
        } catch (err) {
            dizer("retorno-admin", err.message, false);
        }
    });
    document.getElementById("form-comissao").addEventListener("submit", async function (e) {
        e.preventDefault();
        const id = document.getElementById("selecao-comissao").value;
        try {
            await chamarApi("/api/admin/usuarios/" + encodeURIComponent(id), {
                metodo: "PATCH", comToken: true,
                corpo: { comissao: Number(document.getElementById("valor-comissao").value) }
            });
            dizer("retorno-admin", "Comissao atualizada!", true);
            carregarUsuarios();
        } catch (err) {
            dizer("retorno-admin", err.message, false);
        }
    });
    document.getElementById("form-senha").addEventListener("submit", async function (e) {
        e.preventDefault();
        const id = document.getElementById("selecao-senha").value;
        try {
            await chamarApi("/api/admin/usuarios/" + encodeURIComponent(id) + "/senha", {
                metodo: "POST", comToken: true,
                corpo: { senha: document.getElementById("valor-senha").value }
            });
            dizer("retorno-admin", "Senha redefinida!", true);
            e.target.reset();
            carregarUsuarios();
        } catch (err) {
            dizer("retorno-admin", err.message, false);
        }
    });
}


async function initPortaria() {
    const perfil = pegarPerfil();
    if (!pegarToken() || !perfil || perfil.role !== "VALIDADOR") {
        document.getElementById("conteudo-portaria").style.display = "none";
        dizer("aviso-portaria", "Acesso restrito. Entre como portaria na pagina Minha Conta.", false);
        return;
    }
    dizer("aviso-portaria", "Logado como " + perfil.nome + ".", true);
    document.getElementById("form-checkin").addEventListener("submit", async function (e) {
        e.preventDefault();
        const qr = document.getElementById("campo-qr").value.trim();
        try {
            const ing = await chamarApi("/api/checkin", {
                metodo: "POST", comToken: true, corpo: { qr_hash: qr }
            });
            let extra = "";
            try {
                const dados = await mapaLotes();
                const ref = dados.mapa[ing.lote_id] || {};
                if (ref.evento) extra = " (" + ref.evento.titulo + " — " +
                    (ref.lote ? ref.lote.nome : "") + ")";
            } catch (e2) {
                extra = "";
            }
            document.getElementById("resultado-checkin").textContent =
                "ENTRADA LIBERADA: " + ing.nome_titular + extra + ".";
            dizer("retorno-portaria", "Check-in registrado as " +
                formatarDataHora(ing.data_checkin) + ".", true);
            document.getElementById("campo-qr").value = "";
        } catch (err) {
            document.getElementById("resultado-checkin").textContent = "";
            dizer("retorno-portaria", err.message, false);
        }
    });
}


document.addEventListener("DOMContentLoaded", function () {
    const pagina = (document.body.getAttribute("data-pagina") || "").toLowerCase();
    if (pagina === "index") initIndex();
    else if (pagina === "evento") initEvento();
    else if (pagina === "compra") initCompra();
    else if (pagina === "conta") initConta();
    else if (pagina === "admin") initAdmin();
    else if (pagina === "portaria") initPortaria();
});
