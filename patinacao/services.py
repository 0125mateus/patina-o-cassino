import hashlib
import re
from datetime import date, datetime, timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone

from .constants import (
    CAPACIDADE_PADRAO,
    HORARIOS_FIXOS,
    NOME_ATIVIDADE,
    TAMANHOS_PATINS,
)
from .estoque import (
    estoque_por_tamanho_no_slot,
    reservar_patins_unidade,
    slot_tem_vaga,
    total_patins_ativos,
)
from .exceptions import AgendamentoError
from .models import (
    Agendamento,
    Atividade,
    HorarioSlot,
    Participante,
    TermoAceite,
    TermoTemplate,
)


def only_digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def calcular_idade(nascimento: date) -> int:
    hoje = date.today()
    idade = hoje.year - nascimento.year
    if (hoje.month, hoje.day) < (nascimento.month, nascimento.day):
        idade -= 1
    return idade


def validar_participante(data: dict[str, Any]) -> dict[str, Any]:
    nome = (data.get("nome") or "").strip()
    cpf = only_digits(data.get("cpf", ""))
    telefone = (data.get("telefone") or "").strip()
    apartamento = (data.get("apartamento") or "").strip()
    nascimento_raw = data.get("nascimento")

    if not nome:
        raise AgendamentoError("Informe o nome do participante.")
    if len(cpf) != 11:
        raise AgendamentoError("CPF inválido. Informe 11 dígitos.")
    if not telefone:
        raise AgendamentoError("Telefone é obrigatório.")
    if not apartamento:
        raise AgendamentoError("Informe o apartamento.")
    if not nascimento_raw:
        raise AgendamentoError("Informe a data de nascimento.")

    tamanho_patins = (data.get("tamanho_patins") or "").strip()
    if not tamanho_patins:
        raise AgendamentoError("Selecione o tamanho do patins.")
    if tamanho_patins not in TAMANHOS_PATINS:
        raise AgendamentoError("Tamanho de patins inválido.")

    nascimento = date.fromisoformat(nascimento_raw)
    idade = calcular_idade(nascimento)

    resp_nome = (data.get("resp_nome") or "").strip()
    resp_cpf = only_digits(data.get("resp_cpf", ""))

    if idade < 18:
        if not resp_nome:
            raise AgendamentoError("Informe o nome do responsável legal.")
        if len(resp_cpf) != 11:
            raise AgendamentoError("CPF do responsável inválido (11 dígitos).")

    def parse_date_optional(val):
        if not val:
            return None
        if isinstance(val, date):
            return val
        return date.fromisoformat(str(val))

    return {
        "nome": nome,
        "cpf": cpf,
        "telefone": telefone,
        "nascimento": nascimento,
        "apartamento": apartamento,
        "tamanho_patins": tamanho_patins,
        "experiencia": bool(data.get("experiencia")),
        "resp_nome": resp_nome,
        "resp_cpf": resp_cpf,
        "hospedagem_entrada": parse_date_optional(data.get("hospedagem_entrada")),
        "hospedagem_saida": parse_date_optional(data.get("hospedagem_saida")),
        "menor_idade": idade < 18,
    }


def get_or_create_atividade() -> Atividade:
    atividade, _ = Atividade.objects.get_or_create(
        nome=NOME_ATIVIDADE,
        defaults={"capacidade_padrao": CAPACIDADE_PADRAO, "ativa": True},
    )
    return atividade


def gerar_slots_para_data(data_ref: date, atividade: Atividade | None = None) -> int:
    """Cria slots do dia se ainda não existirem. Retorna quantidade criada."""
    atividade = atividade or get_or_create_atividade()
    criados = 0
    for inicio, fim in HORARIOS_FIXOS:
        hi = datetime.strptime(inicio, "%H:%M").time()
        hf = datetime.strptime(fim, "%H:%M").time()
        _, created = HorarioSlot.objects.get_or_create(
            atividade=atividade,
            data=data_ref,
            hora_inicio=hi,
            defaults={
                "hora_fim": hf,
                "capacidade": total_patins_ativos() or CAPACIDADE_PADRAO,
            },
        )
        if created:
            criados += 1
    return criados


def gerar_slots_periodo(dias: int = 30, data_inicio: date | None = None) -> int:
    inicio = data_inicio or date.today()
    total = 0
    for offset in range(dias):
        total += gerar_slots_para_data(inicio + timedelta(days=offset))
    return total


def slot_para_dict(slot: HorarioSlot, incluir_estoque: bool = True) -> dict:
    data = {
        "id": slot.id,
        "data": slot.data.isoformat(),
        "hora_inicio": slot.hora_inicio.strftime("%H:%M"),
        "hora_fim": slot.hora_fim.strftime("%H:%M"),
        "capacidade": slot.capacidade,
        "vagas_ocupadas": slot.vagas_ocupadas,
        "vagas_restantes": slot.vagas_restantes,
        "disponivel": slot.disponivel,
        "bloqueado_manual": slot.bloqueado_manual,
    }
    if incluir_estoque:
        data["estoque_por_tamanho"] = estoque_por_tamanho_no_slot(slot)
    return data


def agendamento_para_dict(ag: Agendamento) -> dict:
    p = ag.participante
    s = ag.slot
    return {
        "id": ag.id,
        "status": ag.status,
        "criado_em": ag.criado_em.isoformat(),
        "slot": slot_para_dict(s),
        "participante": {
            "nome": p.nome,
            "cpf": p.cpf,
            "telefone": p.telefone,
            "nascimento": p.nascimento.isoformat(),
            "apartamento": p.apartamento,
            "tamanho_patins": p.tamanho_patins,
            "experiencia": p.experiencia,
            "resp_nome": p.resp_nome,
            "resp_cpf": p.resp_cpf,
        },
        "patins": {
            "etiqueta": ag.patins_unidade.etiqueta if ag.patins_unidade else None,
            "tamanho": ag.patins_unidade.tamanho if ag.patins_unidade else None,
            "numero": ag.patins_unidade.numero if ag.patins_unidade else None,
        },
    }


def render_termo_html(template: TermoTemplate, participante: Participante, assinatura: str) -> str:
    exp = "Sim" if participante.experiencia else "Não"
    periodo = "—"
    if participante.hospedagem_entrada and participante.hospedagem_saida:
        periodo = (
            f"{participante.hospedagem_entrada.strftime('%d/%m/%Y')} — "
            f"{participante.hospedagem_saida.strftime('%d/%m/%Y')}"
        )
    local_data = (
        f"CASSINO RESORT POÇOS DE CALDAS — "
        f"{timezone.localtime().strftime('%d/%m/%Y %H:%M')}"
    )
    replacements = {
        "{{nome}}": participante.nome,
        "{{cpf}}": participante.cpf,
        "{{telefone}}": participante.telefone,
        "{{nascimento}}": participante.nascimento.strftime("%d/%m/%Y"),
        "{{apartamento}}": participante.apartamento,
        "{{tamanho_patins}}": participante.tamanho_patins or "—",
        "{{periodo}}": periodo,
        "{{experiencia}}": exp,
        "{{resp_nome}}": participante.resp_nome or "—",
        "{{resp_cpf}}": participante.resp_cpf or "—",
        "{{assinatura}}": assinatura,
        "{{local_data}}": local_data,
        "{{guardian_display}}": "block" if participante.menor_idade else "none",
    }
    html = template.conteudo_html
    for key, val in replacements.items():
        html = html.replace(key, val)
    return html


@transaction.atomic
def criar_agendamento(
    slot_id: int,
    participante_data: dict[str, Any],
    termo_data: dict[str, Any],
    request_meta: dict | None = None,
) -> Agendamento:
    if not termo_data.get("aceito"):
        raise AgendamentoError("É necessário aceitar o termo de responsabilidade.")

    validado = validar_participante(participante_data)
    assinatura = (termo_data.get("assinatura_nome") or "").strip()
    if not assinatura:
        assinatura = validado["resp_nome"] if validado["menor_idade"] else validado["nome"]

    slot = HorarioSlot.objects.select_for_update().get(pk=slot_id)
    if slot.bloqueado_manual:
        raise AgendamentoError("Este horário está bloqueado.")
    if not slot_tem_vaga(slot):
        raise AgendamentoError("Este horário está lotado.")

    patins_unidade = reservar_patins_unidade(slot, validado["tamanho_patins"])

    template = TermoTemplate.objects.filter(ativo=True).order_by("-versao").first()
    if not template:
        raise AgendamentoError("Termo de responsabilidade não configurado.")

    participante = Participante.objects.create(
        nome=validado["nome"],
        cpf=validado["cpf"],
        telefone=validado["telefone"],
        nascimento=validado["nascimento"],
        apartamento=validado["apartamento"],
        tamanho_patins=validado["tamanho_patins"],
        experiencia=validado["experiencia"],
        resp_nome=validado["resp_nome"],
        resp_cpf=validado["resp_cpf"],
        hospedagem_entrada=validado["hospedagem_entrada"],
        hospedagem_saida=validado["hospedagem_saida"],
    )

    agendamento = Agendamento.objects.create(
        slot=slot,
        participante=participante,
        patins_unidade=patins_unidade,
        status=Agendamento.Status.CONFIRMADO,
    )

    html_preenchido = render_termo_html(template, participante, assinatura)
    hash_conteudo = hashlib.sha256(html_preenchido.encode("utf-8")).hexdigest()

    ip = None
    if request_meta:
        ip = request_meta.get("REMOTE_ADDR")

    TermoAceite.objects.create(
        agendamento=agendamento,
        template=template,
        assinatura_nome=assinatura,
        menor_idade=validado["menor_idade"],
        ip=ip,
        hash_conteudo=hash_conteudo,
    )

    return agendamento
