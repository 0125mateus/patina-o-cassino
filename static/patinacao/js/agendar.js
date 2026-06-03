const lista = document.getElementById("listaHorarios");
const dataInput = document.getElementById("dataSelecionada");
const msgErro = document.getElementById("msgErro");
const termoModal = document.getElementById("termoModal");
const participantModal = document.getElementById("participantModal");
const termoPreview = document.getElementById("termoPreview");
const selectTamanho = document.getElementById("pTamanho");

let pendingSlotId = null;
let pendingSlotEstoque = null;
let slotsCache = [];
let termoTemplateHtml = "";

function getCookie(name) {
  const m = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
  return m ? decodeURIComponent(m[2]) : "";
}

function csrfHeaders() {
  const token = window.PATINACAO_CSRF || getCookie("csrftoken");
  return {
    "Content-Type": "application/json",
    "X-CSRFToken": token,
  };
}

function showError(msg) {
  msgErro.textContent = msg;
  msgErro.classList.remove("hidden");
}

function clearError() {
  msgErro.classList.add("hidden");
}

function onlyDigits(v) {
  return (v || "").replace(/\D/g, "");
}

function formatCPF(value) {
  const d = onlyDigits(value).slice(0, 11);
  if (d.length <= 3) return d;
  if (d.length <= 6) return d.replace(/(\d{3})(\d+)/, "$1.$2");
  if (d.length <= 9) return d.replace(/(\d{3})(\d{3})(\d+)/, "$1.$2.$3");
  return d.replace(/(\d{3})(\d{3})(\d{3})(\d{2})/, "$1.$2.$3-$4");
}

function attachCPFMask(id) {
  const el = document.getElementById(id);
  if (!el) return;
  el.addEventListener("input", () => {
    el.value = formatCPF(el.value);
  });
}

const ERR_FIELD_MAP = {
  pNome: "errPNome",
  pCpf: "errPCpf",
  pTel: "errPTel",
  pNasc: "errPNasc",
  pApto: "errPApto",
  pTamanho: "errPTamanho",
  pRespNome: "errPRespNome",
  pRespCpf: "errPRespCpf",
};

function setFieldError(fieldId, message) {
  const err = document.getElementById(ERR_FIELD_MAP[fieldId] || "");
  const input = document.getElementById(fieldId);
  if (err) err.textContent = message || "";
  if (input) input.classList.toggle("input-error", Boolean(message));
}

function clearFormErrors() {
  ["pNome", "pCpf", "pTel", "pNasc", "pApto", "pTamanho", "pRespNome", "pRespCpf"].forEach(
    (id) => setFieldError(id, "")
  );
  const modalErr = document.getElementById("modalFormErro");
  if (modalErr) {
    modalErr.classList.add("hidden");
    modalErr.textContent = "";
  }
}

function showModalError(msg) {
  const modalErr = document.getElementById("modalFormErro");
  if (modalErr) {
    modalErr.textContent = msg;
    modalErr.classList.remove("hidden");
  }
  showError(msg);
}

function calcularIdade(nascIso) {
  const born = new Date(nascIso + "T12:00:00");
  const today = new Date();
  let age = today.getFullYear() - born.getFullYear();
  const m = today.getMonth() - born.getMonth();
  if (m < 0 || (m === 0 && today.getDate() < born.getDate())) age--;
  return age;
}

function validarFormularioParticipante() {
  clearFormErrors();
  let firstFocus = null;

  const nome = document.getElementById("pNome")?.value.trim();
  if (!nome) {
    setFieldError("pNome", "Informe o nome.");
    firstFocus = firstFocus || "pNome";
  }

  const cpf = onlyDigits(document.getElementById("pCpf")?.value);
  if (cpf.length !== 11) {
    setFieldError("pCpf", "CPF inválido — informe 11 dígitos.");
    firstFocus = firstFocus || "pCpf";
  }

  const tel = document.getElementById("pTel")?.value.trim();
  if (onlyDigits(tel).length < 10) {
    setFieldError("pTel", "Telefone inválido.");
    firstFocus = firstFocus || "pTel";
  }

  const nasc = document.getElementById("pNasc")?.value;
  if (!nasc) {
    setFieldError("pNasc", "Informe a data de nascimento.");
    firstFocus = firstFocus || "pNasc";
  }

  const apto = document.getElementById("pApto")?.value.trim();
  if (!apto) {
    setFieldError("pApto", "Informe o apartamento.");
    firstFocus = firstFocus || "pApto";
  }

  const tamanho = selectTamanho?.value || "";
  if (!tamanho) {
    setFieldError("pTamanho", "Selecione o tamanho do patins.");
    firstFocus = firstFocus || "pTamanho";
  } else {
    const info = pendingSlotEstoque?.[tamanho];
    if (info && info.disponiveis <= 0) {
      setFieldError("pTamanho", "Tamanho esgotado neste horário.");
      firstFocus = firstFocus || "pTamanho";
    }
  }

  let menor = false;
  if (nasc) {
    menor = calcularIdade(nasc) < 18;
    if (menor) {
      const respNome = document.getElementById("pRespNome")?.value.trim();
      const respCpf = onlyDigits(document.getElementById("pRespCpf")?.value);
      if (!respNome) {
        setFieldError("pRespNome", "Nome do responsável obrigatório.");
        firstFocus = firstFocus || "pRespNome";
      }
      if (respCpf.length !== 11) {
        setFieldError("pRespCpf", "CPF do responsável — 11 dígitos.");
        firstFocus = firstFocus || "pRespCpf";
      }
    }
  }

  if (firstFocus) {
    showModalError("Corrija os campos destacados antes de continuar.");
    document.getElementById(firstFocus)?.focus();
    return null;
  }

  clearError();
  return {
    nome,
    cpf,
    telefone: tel,
    nascimento: nasc,
    apartamento: apto,
    tamanho_patins: tamanho,
    experiencia:
      document.querySelector('input[name="experiencia"]:checked')?.value === "sim",
    resp_nome: menor ? document.getElementById("pRespNome")?.value.trim() : "",
    resp_cpf: menor ? onlyDigits(document.getElementById("pRespCpf")?.value) : "",
    hospedagem_entrada: sessionStorage.getItem("resEntrada"),
    hospedagem_saida: sessionStorage.getItem("resSaida"),
    menor,
    assinatura_nome: menor
      ? document.getElementById("pRespNome")?.value.trim()
      : nome,
  };
}

function preencherHospedeInfo() {
  const el = document.getElementById("hospedeInfo");
  const nome = sessionStorage.getItem("hospedeNome");
  const apto = sessionStorage.getItem("hospedeApto");
  if (!nome) {
    window.location.href = "/";
    return;
  }
  el.textContent = `${nome} — Apto ${apto}`;
  document.getElementById("pNome").value = nome;
  document.getElementById("pTel").value = sessionStorage.getItem("hospedeTel") || "";
  document.getElementById("pApto").value = apto || "";
}

function badgesEstoque(estoque) {
  if (!estoque) return "";
  return Object.entries(estoque)
    .map(([tam, info]) => {
      const cls = info.disponiveis > 0 ? "" : " esgotado";
      return `<span class="estoque-badge${cls}">${tam}: ${info.disponiveis}/${info.total}</span>`;
    })
    .join("");
}

function atualizarSelectTamanhos(estoque) {
  if (!selectTamanho) return;
  Array.from(selectTamanho.options).forEach((opt, i) => {
    if (i === 0) return;
    const info = estoque?.[opt.value];
    if (!info) return;
    if (info.disponiveis <= 0) {
      opt.disabled = true;
      opt.textContent = `${opt.value} (esgotado neste horário)`;
    } else {
      opt.disabled = false;
      opt.textContent = `${opt.value} (${info.disponiveis} disponível${info.disponiveis > 1 ? "eis" : ""})`;
    }
  });
  selectTamanho.value = "";
}

async function carregarTermoTemplate() {
  const res = await fetch("/api/termo/");
  if (!res.ok) return;
  const data = await res.json();
  termoTemplateHtml = data.conteudo_html;
}

async function carregarHorarios() {
  clearError();
  lista.innerHTML = "<p class='hint'>Carregando horários...</p>";
  const data = dataInput.value;
  if (!data) {
    lista.innerHTML = "";
    return;
  }
  const res = await fetch(`/api/slots/?data=${data}`);
  const payload = await res.json();
  if (!res.ok) {
    showError(payload.erro || "Erro ao carregar horários.");
    lista.innerHTML = "";
    return;
  }
  slotsCache = payload.slots;
  lista.innerHTML = "";
  for (const slot of payload.slots) {
    const card = document.createElement("div");
    card.className =
      "horario-card " + (slot.disponivel ? "disponivel" : "lotado");
    card.innerHTML = `
      <div class="faixa">${slot.hora_inicio} — ${slot.hora_fim}</div>
      <div class="card-body">
        <p><strong>Vagas na pista:</strong> ${slot.vagas_restantes} de ${slot.capacidade}</p>
        <div class="estoque-mini">${badgesEstoque(slot.estoque_por_tamanho)}</div>
        ${
          slot.disponivel
            ? "<button type='button' class='btn-primary'>Agendar</button>"
            : "<p class='hint'>Horário lotado ou bloqueado</p>"
        }
      </div>
    `;
    if (slot.disponivel) {
      card.querySelector("button").onclick = () =>
        abrirParticipante(slot.id, slot.estoque_por_tamanho);
    }
    lista.appendChild(card);
  }
}

async function abrirParticipante(slotId, estoqueFromList) {
  pendingSlotId = slotId;
  pendingSlotEstoque = estoqueFromList;

  const res = await fetch(`/api/slots/${slotId}/estoque/`);
  if (res.ok) {
    const data = await res.json();
    pendingSlotEstoque = data.estoque_por_tamanho;
  }

  atualizarSelectTamanhos(pendingSlotEstoque);
  participantModal.classList.remove("hidden");
}

function fecharParticipante() {
  participantModal.classList.add("hidden");
  pendingSlotId = null;
  pendingSlotEstoque = null;
}

function atualizarGuardian() {
  const nasc = document.getElementById("pNasc").value;
  const section = document.getElementById("guardianSection");
  if (!nasc) {
    section.classList.add("hidden");
    return;
  }
  const born = new Date(nasc + "T12:00:00");
  const today = new Date();
  let age = today.getFullYear() - born.getFullYear();
  const m = today.getMonth() - born.getMonth();
  if (m < 0 || (m === 0 && today.getDate() < born.getDate())) age--;
  if (age < 18) {
    section.classList.remove("hidden");
    document.getElementById("pRespNome")?.setAttribute("required", "required");
    document.getElementById("pRespCpf")?.setAttribute("required", "required");
  } else {
    section.classList.add("hidden");
    const rn = document.getElementById("pRespNome");
    const rc = document.getElementById("pRespCpf");
    if (rn) {
      rn.value = "";
      rn.removeAttribute("required");
    }
    if (rc) {
      rc.value = "";
      rc.removeAttribute("required");
    }
  }
}

function preencherTermoPreview(participante) {
  let html = termoTemplateHtml;
  const exp = participante.experiencia ? "Sim" : "Não";
  const periodo =
    participante.hospedagem_entrada && participante.hospedagem_saida
      ? `${participante.hospedagem_entrada} — ${participante.hospedagem_saida}`
      : "—";
  const map = {
    "{{nome}}": participante.nome,
    "{{cpf}}": formatCPF(participante.cpf),
    "{{telefone}}": participante.telefone,
    "{{nascimento}}": participante.nascimento,
    "{{apartamento}}": participante.apartamento,
    "{{tamanho_patins}}": participante.tamanho_patins || "—",
    "{{periodo}}": periodo,
    "{{experiencia}}": exp,
    "{{resp_nome}}": participante.resp_nome || "—",
    "{{resp_cpf}}": participante.resp_cpf ? formatCPF(participante.resp_cpf) : "—",
    "{{assinatura}}": participante.assinatura_nome,
    "{{local_data}}": "CASSINO RESORT POÇOS DE CALDAS",
    "{{guardian_display}}": participante.menor ? "block" : "none",
  };
  for (const [k, v] of Object.entries(map)) {
    html = html.split(k).join(v);
  }
  termoPreview.innerHTML = html;
}

document.getElementById("pNasc")?.addEventListener("change", atualizarGuardian);

document.getElementById("cancelParticipant")?.addEventListener("click", fecharParticipante);

document.getElementById("btnCancelarTermo")?.addEventListener("click", () => {
  termoModal.classList.add("hidden");
});

document.getElementById("participantForm")?.addEventListener("submit", (ev) => {
  ev.preventDefault();
  const participante = validarFormularioParticipante();
  if (!participante) return;

  sessionStorage.setItem("pendingParticipant", JSON.stringify(participante));
  preencherTermoPreview(participante);
  participantModal.classList.add("hidden");
  termoModal.classList.remove("hidden");
});

document.getElementById("btnAceitarTermo")?.addEventListener("click", async () => {
  const raw = sessionStorage.getItem("pendingParticipant");
  if (!raw || !pendingSlotId) return;
  const participante = JSON.parse(raw);

  const body = {
    slot_id: pendingSlotId,
    participante: {
      nome: participante.nome,
      cpf: participante.cpf,
      telefone: participante.telefone,
      nascimento: participante.nascimento,
      apartamento: participante.apartamento,
      tamanho_patins: participante.tamanho_patins,
      experiencia: participante.experiencia,
      resp_nome: participante.resp_nome,
      resp_cpf: participante.resp_cpf,
      hospedagem_entrada: participante.hospedagem_entrada,
      hospedagem_saida: participante.hospedagem_saida,
    },
    termo: {
      aceito: true,
      assinatura_nome: participante.assinatura_nome,
    },
  };

  const res = await fetch("/api/agendamentos/", {
    method: "POST",
    headers: csrfHeaders(),
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) {
    const msg = data.erro || "Não foi possível confirmar o agendamento.";
    showError(msg);
    showModalError(msg);
    termoModal.classList.add("hidden");
    participantModal.classList.remove("hidden");
    return;
  }
  window.location.href = data.redirect;
});

dataInput.addEventListener("change", carregarHorarios);

window.addEventListener("DOMContentLoaded", async () => {
  attachCPFMask("pCpf");
  attachCPFMask("pRespCpf");
  preencherHospedeInfo();
  await carregarTermoTemplate();
  const hoje = new Date().toISOString().slice(0, 10);
  dataInput.value = hoje;
  dataInput.min = hoje;
  carregarHorarios();
});
