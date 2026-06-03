"""Controle de estoque de patins por tamanho e horário."""

from django.db.models import Count, Q

from .constants import ESTOQUE_PATINS, TAMANHOS_PATINS
from .models import Agendamento, HorarioSlot, PatinsUnidade
from .exceptions import AgendamentoError

STATUS_OCUPAM_PATINS = (
    Agendamento.Status.PENDENTE,
    Agendamento.Status.CONFIRMADO,
    Agendamento.Status.PRESENTE,
)


def total_patins_ativos() -> int:
    return PatinsUnidade.objects.filter(ativo=True).count()


def agendamentos_ativos_qs(slot: HorarioSlot):
    """Agendamentos que ocupam vaga na pista."""
    return Agendamento.objects.filter(
        slot=slot,
        status__in=STATUS_OCUPAM_PATINS,
    )


def agendamentos_com_patins_qs(slot: HorarioSlot):
    return agendamentos_ativos_qs(slot).filter(patins_unidade__isnull=False)


def estoque_por_tamanho_no_slot(slot: HorarioSlot) -> dict[str, dict]:
    """Retorna disponibilidade por faixa de tamanho em um horário."""
    ocupados_por_tamanho = {
        row["patins_unidade__tamanho"]: row["c"]
        for row in agendamentos_com_patins_qs(slot)
        .values("patins_unidade__tamanho")
        .annotate(c=Count("id"))
    }

    resultado = {}
    for tamanho in TAMANHOS_PATINS:
        total = PatinsUnidade.objects.filter(tamanho=tamanho, ativo=True).count()
        ocupados = ocupados_por_tamanho.get(tamanho, 0)
        disponiveis = max(total - ocupados, 0)
        resultado[tamanho] = {
            "total": total,
            "ocupados": ocupados,
            "disponiveis": disponiveis,
        }
    return resultado


def slot_tem_vaga(slot: HorarioSlot) -> bool:
    if slot.bloqueado_manual:
        return False
    ocupados = agendamentos_ativos_qs(slot).count()
    return ocupados < total_patins_ativos()


def reservar_patins_unidade(slot: HorarioSlot, tamanho: str) -> PatinsUnidade:
    """Reserva o primeiro patins livre do tamanho no horário."""
    ocupados_ids = agendamentos_com_patins_qs(slot).values_list(
        "patins_unidade_id", flat=True
    )

    unidade = (
        PatinsUnidade.objects.filter(tamanho=tamanho, ativo=True)
        .exclude(id__in=ocupados_ids)
        .order_by("numero")
        .first()
    )

    if not unidade:
        raise AgendamentoError(
            f"Não há patins disponíveis no tamanho {tamanho} para este horário."
        )
    return unidade


def liberar_patins_agendamento(agendamento: Agendamento) -> None:
    if agendamento.patins_unidade_id:
        agendamento.patins_unidade = None
        agendamento.save(update_fields=["patins_unidade", "atualizado_em"])


def sincronizar_capacidade_slots() -> int:
    """Atualiza capacidade dos slots para o total de patins ativos."""
    total = total_patins_ativos() or 1
    return HorarioSlot.objects.exclude(capacidade=total).update(capacidade=total)
