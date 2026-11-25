const estado = {
  clientes: [],
  contas: [],
  contaSelecionada: null,
};

function fmtMoeda(valor) {
  return Number(valor || 0).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
}

function fmtData(iso) {
  return new Date(iso).toLocaleString("pt-BR");
}

function mostrarToast(mensagem, tipo = "ok") {
  const area = document.getElementById("toast-area");
  const el = document.createElement("div");
  el.className = `toast ${tipo}`;
  el.textContent = mensagem;
  area.appendChild(el);
  setTimeout(() => el.remove(), 5000);
}

async function api(url, options = {}) {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const dados = await resp.json();
  if (!resp.ok) {
    const prefixo = dados.tipo_erro ? `[${dados.tipo_erro}] ` : "";
    throw new Error(`${prefixo}${dados.erro || "Erro na requisição"}`);
  }
  return dados;
}

function gerarCpfValido() {
  const n = Array.from({ length: 9 }, () => Math.floor(Math.random() * 10));
  if (n.every((d) => d === n[0])) n[0] = (n[0] + 1) % 10;
  for (const pos of [9, 10]) {
    let soma = 0;
    for (let i = 0; i < pos; i++) soma += n[i] * (pos + 1 - i);
    const resto = (soma * 10) % 11;
    n[pos] = resto === 10 ? 0 : resto;
  }
  const s = n.join("");
  return `${s.slice(0, 3)}.${s.slice(3, 6)}.${s.slice(6, 9)}-${s.slice(9)}`;
}

async function carregarTudo() {
  const [resumo, cliData, cntData] = await Promise.all([
    api("/api/resumo"),
    api("/api/clientes"),
    api("/api/contas"),
  ]);

  estado.clientes = cliData.clientes;
  estado.contas = cntData.contas;

  document.getElementById("banco-nome").textContent = resumo.nome_banco;
  document.getElementById("kpi-clientes").textContent = resumo.total_clientes;
  document.getElementById("kpi-contas").textContent = `${resumo.contas_ativas} / ${resumo.total_contas}`;
  document.getElementById("kpi-saldo").textContent = fmtMoeda(resumo.saldo_total);
  document.getElementById("kpi-transacoes").textContent = resumo.total_transacoes;

  renderizarSelects();
  renderizarContas();
  renderizarClientes();

  if (!estado.contaSelecionada && estado.contas.length > 0) {
    estado.contaSelecionada = estado.contas[0].numero;
  }
  if (estado.contaSelecionada) {
    await carregarExtrato(estado.contaSelecionada);
  }
}

function renderizarSelects() {
  const opcoesContas = estado.contas
    .map(
      (c) =>
        `<option value="${c.numero}">${c.numero} (${c.tipo_conta}) — ${c.titular_nome} [${fmtMoeda(
          c.saldo
        )}]${c.ativa ? "" : " [ENCERRADA]"}</option>`
    )
    .join("");

  for (const id of ["dep-conta", "saq-conta", "trf-origem", "trf-destino"]) {
    const sel = document.getElementById(id);
    const anterior = sel.value;
    sel.innerHTML = opcoesContas || '<option value="">Nenhuma conta disponível</option>';
    if (anterior && estado.contas.some((c) => c.numero === anterior)) {
      sel.value = anterior;
    } else if (id === "trf-destino" && estado.contas.length > 1) {
      sel.value = estado.contas[1].numero;
    }
  }
  atualizarDicaSaque();

  const selCli = document.getElementById("cnt-cliente");
  const cliAnterior = selCli.value;
  selCli.innerHTML =
    estado.clientes
      .map((c) => `<option value="${c.id}">${c.nome} (${c.cpf_formatado})</option>`)
      .join("") || '<option value="">Cadastre um cliente primeiro</option>';
  if (cliAnterior && estado.clientes.some((c) => c.id === cliAnterior)) {
    selCli.value = cliAnterior;
  }
}

function atualizarDicaSaque() {
  const num = document.getElementById("saq-conta").value;
  const conta = estado.contas.find((c) => c.numero === num);
  const box = document.getElementById("saq-regra-hint");
  if (!conta) {
    box.textContent = "Selecione uma conta para ver as regras da modalidade.";
    return;
  }
  if (conta.tipo_conta === "CORRENTE") {
    box.textContent = `Conta Corrente: saldo ${fmtMoeda(conta.saldo)} + cheque especial ${fmtMoeda(
      conta.regras.limite_cheque_especial
    )} = disponível ${fmtMoeda(conta.saldo_disponivel)}.`;
  } else {
    box.textContent = `Conta Poupança: disponível ${fmtMoeda(
      conta.saldo_disponivel
    )} | saques no mês: ${conta.regras.saques_realizados_mes}/${conta.regras.limite_saques_mensais}.`;
  }
}

function renderizarContas() {
  const wrap = document.getElementById("lista-contas");
  document.getElementById("total-contas-label").textContent = `${estado.contas.length} conta(s)`;
  if (estado.contas.length === 0) {
    wrap.innerHTML = '<p class="muted">Nenhuma conta aberta.</p>';
    return;
  }

  wrap.innerHTML = estado.contas
    .map((c) => {
      const sel = c.numero === estado.contaSelecionada ? "selected" : "";
      const inat = c.ativa ? "" : "inactive";
      const badgeTipo =
        c.tipo_conta === "CORRENTE"
          ? '<span class="badge badge-cc">CORRENTE</span>'
          : '<span class="badge badge-cp">POUPANÇA</span>';
      const badgeStatus = c.ativa ? "" : ' <span class="badge badge-off">ENCERRADA</span>';
      return `
        <div class="account-item ${sel} ${inat}" data-numero="${c.numero}">
          <div class="account-top">
            <span>Ag ${c.agencia} · Conta ${c.numero} ${badgeTipo}${badgeStatus}</span>
            <strong>${fmtMoeda(c.saldo)}</strong>
          </div>
          <div class="account-meta">
            <span>${c.titular_nome}</span>
            <span>Disponível: ${fmtMoeda(c.saldo_disponivel)}</span>
          </div>
        </div>
      `;
    })
    .join("");

  wrap.querySelectorAll(".account-item").forEach((item) => {
    item.addEventListener("click", () => {
      estado.contaSelecionada = item.dataset.numero;
      renderizarContas();
      carregarExtrato(estado.contaSelecionada);
    });
  });
}

function renderizarClientes() {
  const wrap = document.getElementById("lista-clientes");
  if (estado.clientes.length === 0) {
    wrap.innerHTML = '<p class="muted">Nenhum cliente cadastrado.</p>';
    return;
  }
  wrap.innerHTML = estado.clientes
    .map(
      (c) => `
      <div class="client-item">
        <strong>${c.nome}</strong><br>
        <span class="muted">CPF: ${c.cpf_formatado} · ${c.email}${c.telefone ? ` · ${c.telefone}` : ""}</span>
      </div>
    `
    )
    .join("");
}

async function carregarExtrato(numero) {
  const tipo = document.getElementById("filtro-tipo").value;
  const qs = tipo ? `?tipo=${encodeURIComponent(tipo)}` : "";
  const dados = await api(`/api/contas/${encodeURIComponent(numero)}/extrato${qs}`);

  document.getElementById("extrato-numero").textContent = `${dados.numero} (${dados.tipo_conta})`;
  document.getElementById("extrato-titular").textContent = `${dados.titular_nome} · CPF ${dados.titular_cpf}`;
  document.getElementById("extrato-saldo").textContent = fmtMoeda(dados.saldo);
  document.getElementById("extrato-disponivel").textContent = fmtMoeda(dados.saldo_disponivel);

  if (dados.tipo_conta === "CORRENTE") {
    document.getElementById("extrato-regra").textContent = `Cheque esp. ${fmtMoeda(
      dados.regras.limite_cheque_especial
    )} · Tarifa ${fmtMoeda(dados.regras.tarifa_mensal)}`;
  } else {
    document.getElementById("extrato-regra").textContent = `Rend. ${(
      dados.regras.taxa_rendimento * 100
    ).toFixed(2)}% · Saques ${dados.regras.saques_realizados_mes}/${dados.regras.limite_saques_mensais}`;
  }

  document.getElementById("extrato-resumo").style.display = "grid";
  document.getElementById("extrato-filter-wrap").style.display = "flex";
  document.getElementById("extrato-actions").style.display = "flex";
  document.getElementById("btn-exportar-extrato").href = `/api/contas/${encodeURIComponent(
    dados.numero
  )}/extrato.csv`;

  const btnStatus = document.getElementById("btn-toggle-status");
  btnStatus.textContent = dados.ativa ? "Encerrar Conta" : "Reativar Conta";
  btnStatus.className = dados.ativa ? "btn btn-danger btn-sm" : "btn btn-accent btn-sm";
  btnStatus.dataset.ativa = dados.ativa ? "1" : "0";

  const tbody = document.getElementById("extrato-tbody");
  if (dados.transacoes.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty">Nenhuma movimentação encontrada.</td></tr>';
    return;
  }

  tbody.innerHTML = [...dados.transacoes]
    .reverse()
    .map((tx) => {
      const classe = tx.natureza === "CREDITO" ? "credito" : "debito";
      const sinal = tx.natureza === "CREDITO" ? "+" : "-";
      return `
        <tr>
          <td>${fmtData(tx.data_hora)}</td>
          <td>${tx.tipo}</td>
          <td>${tx.descricao}</td>
          <td class="num ${classe}">${sinal} ${fmtMoeda(tx.valor)}</td>
          <td class="num">${fmtMoeda(tx.saldo_apos)}</td>
        </tr>
      `;
    })
    .join("");
}

function inicializarEventos() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });

  document.querySelectorAll(".op-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".op-tab").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".op-form").forEach((f) => f.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`form-${btn.dataset.op}`).classList.add("active");
    });
  });

  document.getElementById("saq-conta").addEventListener("change", atualizarDicaSaque);
  document.getElementById("filtro-tipo").addEventListener("change", () => {
    if (estado.contaSelecionada) carregarExtrato(estado.contaSelecionada);
  });

  document.getElementById("cnt-tipo").addEventListener("change", (e) => {
    const ehCorrente = e.target.value === "CORRENTE";
    document.getElementById("campos-corrente").style.display = ehCorrente ? "flex" : "none";
    document.getElementById("campos-poupanca").style.display = ehCorrente ? "none" : "flex";
  });

  document.getElementById("btn-gerar-cpf").addEventListener("click", () => {
    document.getElementById("cli-cpf").value = gerarCpfValido();
  });

  document.getElementById("form-deposito").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const numero = document.getElementById("dep-conta").value;
      await api("/api/operacoes/deposito", {
        method: "POST",
        body: JSON.stringify({
          numero_conta: numero,
          valor: document.getElementById("dep-valor").value,
          descricao: document.getElementById("dep-desc").value,
        }),
      });
      estado.contaSelecionada = numero;
      e.target.reset();
      await carregarTudo();
      mostrarToast(`Depósito registrado na conta ${numero}.`);
    } catch (err) {
      mostrarToast(err.message, "err");
    }
  });

  document.getElementById("form-saque").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const numero = document.getElementById("saq-conta").value;
      await api("/api/operacoes/saque", {
        method: "POST",
        body: JSON.stringify({
          numero_conta: numero,
          valor: document.getElementById("saq-valor").value,
          descricao: document.getElementById("saq-desc").value,
        }),
      });
      estado.contaSelecionada = numero;
      e.target.reset();
      await carregarTudo();
      mostrarToast(`Saque realizado na conta ${numero}.`);
    } catch (err) {
      mostrarToast(err.message, "err");
    }
  });

  document.getElementById("form-transferencia").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const origem = document.getElementById("trf-origem").value;
      const destino = document.getElementById("trf-destino").value;
      await api("/api/operacoes/transferencia", {
        method: "POST",
        body: JSON.stringify({
          numero_origem: origem,
          numero_destino: destino,
          valor: document.getElementById("trf-valor").value,
          descricao: document.getElementById("trf-desc").value,
        }),
      });
      estado.contaSelecionada = origem;
      e.target.reset();
      await carregarTudo();
      mostrarToast(`Transferência concluída de ${origem} para ${destino}.`);
    } catch (err) {
      mostrarToast(err.message, "err");
    }
  });

  document.getElementById("form-cliente").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/clientes", {
        method: "POST",
        body: JSON.stringify({
          nome: document.getElementById("cli-nome").value,
          cpf: document.getElementById("cli-cpf").value,
          email: document.getElementById("cli-email").value,
          telefone: document.getElementById("cli-telefone").value,
        }),
      });
      e.target.reset();
      await carregarTudo();
      mostrarToast(`Cliente ${res.cliente.nome} cadastrado com sucesso.`);
    } catch (err) {
      mostrarToast(err.message, "err");
    }
  });

  document.getElementById("form-conta").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const tipo = document.getElementById("cnt-tipo").value;
      const payload = {
        cliente_id: document.getElementById("cnt-cliente").value,
        tipo_conta: tipo,
        saldo_inicial: document.getElementById("cnt-saldo").value,
      };
      if (tipo === "CORRENTE") {
        payload.limite_cheque_especial = document.getElementById("cnt-limite").value;
        payload.tarifa_mensal = document.getElementById("cnt-tarifa").value;
      } else {
        payload.taxa_rendimento = document.getElementById("cnt-rendimento").value;
        payload.limite_saques_mensais = Number(document.getElementById("cnt-saques").value);
      }
      const res = await api("/api/contas", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      estado.contaSelecionada = res.conta.numero;
      await carregarTudo();
      mostrarToast(`Conta ${res.conta.numero} (${res.conta.tipo_conta}) aberta.`);
    } catch (err) {
      mostrarToast(err.message, "err");
    }
  });

  document.getElementById("btn-toggle-status").addEventListener("click", async (e) => {
    if (!estado.contaSelecionada) return;
    const estaAtiva = e.target.dataset.ativa === "1";
    const acao = estaAtiva ? "encerrar" : "reativar";
    try {
      await api(`/api/contas/${encodeURIComponent(estado.contaSelecionada)}/${acao}`, {
        method: "POST",
        body: "{}",
      });
      await carregarTudo();
      mostrarToast(
        `Conta ${estado.contaSelecionada} ${estaAtiva ? "encerrada" : "reativada"} com sucesso.`
      );
    } catch (err) {
      mostrarToast(err.message, "err");
    }
  });

  document.getElementById("btn-fechamento").addEventListener("click", async () => {
    try {
      const res = await api("/api/banco/fechamento-mensal", {
        method: "POST",
        body: "{}",
      });
      const totalContas = Object.keys(res.fechamento).length;
      await carregarTudo();
      mostrarToast(`Fechamento mensal polimórfico aplicado em ${totalContas} conta(s) ativa(s).`);
    } catch (err) {
      mostrarToast(err.message, "err");
    }
  });
}

inicializarEventos();
carregarTudo().catch((err) => mostrarToast(err.message, "err"));
