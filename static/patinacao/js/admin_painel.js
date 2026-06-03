const adminData = document.getElementById("adminData");
const listaAgendamentos = document.getElementById("listaAgendamentos");
const slotsResumo = document.getElementById("slotsResumo");
const estoquePainel = document.getElementById("estoquePainel");
const estoqueGrid = document.getElementById("estoqueGrid");
const estoqueHorarioLabel = document.getElementById("estoqueHorarioLabel");

const STATUS_OPCOES = [
  "pendente",
  "confirmado",
  "presente",
  "cancelado",
  "nao_compareceu",
];

let slotSelecionadoId = null;

function getCookie(name) {
  const m = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
  return m ? decodeURIComponent(m[2]) : "";
}

function csrfHeaders() {
  return {
    "Content-Type": "application/json",
    "X-CSRFToken": window.PATINACAO_CSRF || getCookie("csrftoken"),
  };
}

function renderEstoqueGrid(estoque, horaLabel) {
  if (!estoque || !estoqueGrid) return;
  estoqueHorarioLabel.textContent = horaLabel || "";
  estoqueGrid.innerHTML = "";
  for (const [tam, info] of Object.entries(estoque)) {
    const cell = document.createElement("div");
    cell.className =
      "estoque-cell" + (info.disponiveis <= 0 ? " esgotado" : "");
    cell.innerHTML = `
      <div class="tam">${tam}</div>
      <div class="nums">${info.disponiveis} livre(s)<br>${info.ocupados}/${info.total} em uso</div>
    `;
    estoqueGrid.appendChild(cell);
  }
  estoquePainel.classList.remove("hidden");
}

function renderSlots(slots) {
  slotsResumo.innerHTML = "";
  for (const s of slots) {
    const chip = document.createElement("div");
    chip.className = "slot-chip" + (s.bloqueado_manual ? " bloqueado" : "");
    const ativo = slotSelecionadoId === s.id;
    chip.innerHTML = `
      <strong>${s.hora_inicio}</strong>
      ${s.vagas_ocupadas}/${s.capacidade} na pista<br>
      <button type="button" class="btn-sm btn-secondary" data-ver="${s.id}">Ver estoque</button>
      <button type="button" class="btn-sm btn-secondary" data-slot-id="${s.id}">
        ${s.bloqueado_manual ? "Desbloquear" : "Bloquear"}
      </button>
    `;
    if (ativo) chip.style.outline = "2px solid var(--cassino-green)";
    chip.querySelector("[data-ver]").onclick = () => {
      slotSelecionadoId = s.id;
      renderEstoqueGrid(
        s.estoque_por_tamanho,
        `${s.hora_inicio} — ${s.hora_fim}`
      );
      renderSlots(slots);
    };
    chip.querySelector("[data-slot-id]").onclick = () => toggleBloqueio(s.id);
    slotsResumo.appendChild(chip);
  }
}

function renderAgendamentos(items) {
  if (!items.length) {
    listaAgendamentos.innerHTML =
      "<p class='hint'>Nenhum agendamento nesta data.</p>";
    return;
  }
  listaAgendamentos.innerHTML = "";
  for (const ag of items) {
    const div = document.createElement("div");
    div.className = "reserva-item";
    const p = ag.participante;
    const slot = ag.slot;
    const patins =
      ag.patins?.etiqueta ||
      (p.tamanho_patins ? `Tam. ${p.tamanho_patins}` : "—");
    div.innerHTML = `
      <div>
        <strong>${p.nome}</strong> — Apto ${p.apartamento}
        <span class="patins-tag">${patins}</span><br>
        <span class="meta">${slot.hora_inicio} — ${slot.hora_fim} · ${p.telefone}</span>
      </div>
      <div class="reserva-actions">
        <select data-id="${ag.id}">
          ${STATUS_OPCOES.map(
            (s) =>
              `<option value="${s}" ${s === ag.status ? "selected" : ""}>${s}</option>`
          ).join("")}
        </select>
      </div>
    `;
    div.querySelector("select").addEventListener("change", (e) => {
      atualizarStatus(ag.id, e.target.value);
    });
    listaAgendamentos.appendChild(div);
  }
}

let lastSlots = [];

async function carregar() {
  const data = adminData.value;
  const res = await fetch(`/api/admin/agendamentos/?data=${data}`);
  if (!res.ok) {
    listaAgendamentos.innerHTML = "<p class='msg-erro'>Erro ao carregar.</p>";
    return;
  }
  const payload = await res.json();
  lastSlots = payload.slots;
  renderSlots(payload.slots);
  renderAgendamentos(payload.agendamentos);

  if (slotSelecionadoId) {
    const s = payload.slots.find((x) => x.id === slotSelecionadoId);
    if (s) {
      renderEstoqueGrid(
        s.estoque_por_tamanho,
        `${s.hora_inicio} — ${s.hora_fim}`
      );
    }
  }
}

async function atualizarStatus(id, status) {
  await fetch(`/api/admin/agendamentos/${id}/status/`, {
    method: "PATCH",
    headers: csrfHeaders(),
    body: JSON.stringify({ status }),
  });
  carregar();
}

async function toggleBloqueio(slotId) {
  await fetch(`/api/admin/slots/${slotId}/bloquear/`, {
    method: "PATCH",
    headers: csrfHeaders(),
  });
  carregar();
}

adminData.addEventListener("change", () => {
  slotSelecionadoId = null;
  estoquePainel?.classList.add("hidden");
  carregar();
});

window.addEventListener("DOMContentLoaded", () => {
  adminData.value = new Date().toISOString().slice(0, 10);
  carregar();
  setInterval(carregar, 5000);
});
