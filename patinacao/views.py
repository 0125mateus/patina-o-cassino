import json
from datetime import date

from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_http_methods

from .models import HorarioSlot, TermoTemplate
from .constants import TAMANHOS_PATINS
from .estoque import estoque_por_tamanho_no_slot, liberar_patins_agendamento
from .exceptions import AgendamentoError
from .models import Agendamento
from .services import (
    agendamento_para_dict,
    criar_agendamento,
    gerar_slots_para_data,
    slot_para_dict,
)


def staff_required(user):
    return user.is_authenticated and user.is_staff


# ——— Páginas HTML ———

def hospede_index(request):
    return render(request, "patinacao/hospede_index.html")


def hospede_agendar(request):
    return render(
        request,
        "patinacao/hospede_agendar.html",
        {"tamanhos_patins": TAMANHOS_PATINS},
    )


def hospede_sucesso(request, agendamento_id):
    ag = get_object_or_404(
        Agendamento.objects.select_related("participante", "slot", "patins_unidade"),
        pk=agendamento_id,
    )
    return render(request, "patinacao/hospede_sucesso.html", {"agendamento": ag})


@login_required
@user_passes_test(staff_required, login_url="/recreacao/login/")
def admin_painel(request):
    return render(request, "patinacao/admin_painel.html")


@login_required
@user_passes_test(staff_required, login_url="/recreacao/login/")
def admin_login_redirect(request):
    return admin_painel(request)


# ——— API JSON ———

@require_GET
def api_slots(request):
    data_str = request.GET.get("data")
    if not data_str:
        return JsonResponse({"erro": "Parâmetro 'data' obrigatório (YYYY-MM-DD)."}, status=400)
    try:
        data_ref = date.fromisoformat(data_str)
    except ValueError:
        return JsonResponse({"erro": "Data inválida."}, status=400)

    gerar_slots_para_data(data_ref)
    slots = HorarioSlot.objects.filter(data=data_ref).order_by("hora_inicio")
    return JsonResponse({"data": data_str, "slots": [slot_para_dict(s) for s in slots]})


@require_GET
def api_tamanhos_patins(request):
    return JsonResponse({"tamanhos": TAMANHOS_PATINS})


@require_GET
def api_slot_estoque(request, slot_id):
    slot = get_object_or_404(HorarioSlot, pk=slot_id)
    return JsonResponse(
        {
            "slot": slot_para_dict(slot, incluir_estoque=True),
            "estoque_por_tamanho": estoque_por_tamanho_no_slot(slot),
        }
    )


@require_GET
def api_termo_ativo(request):
    template = TermoTemplate.objects.filter(ativo=True).order_by("-versao").first()
    if not template:
        return JsonResponse({"erro": "Termo não configurado."}, status=404)
    return JsonResponse(
        {
            "versao": template.versao,
            "titulo": template.titulo,
            "conteudo_html": template.conteudo_html,
        }
    )


@require_http_methods(["POST"])
def api_criar_agendamento(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"erro": "JSON inválido."}, status=400)

    slot_id = payload.get("slot_id")
    if not slot_id:
        return JsonResponse({"erro": "slot_id obrigatório."}, status=400)

    try:
        ag = criar_agendamento(
            slot_id=int(slot_id),
            participante_data=payload.get("participante") or {},
            termo_data=payload.get("termo") or {},
            request_meta=request.META,
        )
    except HorarioSlot.DoesNotExist:
        return JsonResponse({"erro": "Horário não encontrado."}, status=404)
    except AgendamentoError as e:
        return JsonResponse({"erro": str(e)}, status=400)

    return JsonResponse(
        {
            "mensagem": "Agendamento confirmado.",
            "agendamento": agendamento_para_dict(ag),
            "redirect": f"/sucesso/{ag.id}/",
        },
        status=201,
    )


@login_required
@user_passes_test(staff_required)
@require_GET
def api_agendamentos_admin(request):
    data_str = request.GET.get("data") or date.today().isoformat()
    try:
        data_ref = date.fromisoformat(data_str)
    except ValueError:
        return JsonResponse({"erro": "Data inválida."}, status=400)

    gerar_slots_para_data(data_ref)
    qs = (
        Agendamento.objects.filter(slot__data=data_ref)
        .select_related("participante", "slot", "patins_unidade")
        .order_by("-criado_em")
    )
    slots = HorarioSlot.objects.filter(data=data_ref).order_by("hora_inicio")
    return JsonResponse(
        {
            "data": data_str,
            "agendamentos": [agendamento_para_dict(a) for a in qs],
            "slots": [slot_para_dict(s) for s in slots],
        }
    )


@login_required
@user_passes_test(staff_required)
@require_http_methods(["PATCH", "POST"])
def api_atualizar_status(request, agendamento_id):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"erro": "JSON inválido."}, status=400)

    novo_status = payload.get("status")
    validos = {c.value for c in Agendamento.Status}
    if novo_status not in validos:
        return JsonResponse({"erro": f"Status inválido. Use: {', '.join(validos)}"}, status=400)

    ag = get_object_or_404(
        Agendamento.objects.select_related("participante", "slot", "patins_unidade"),
        pk=agendamento_id,
    )
    ag.status = novo_status
    ag.save(update_fields=["status", "atualizado_em"])
    if novo_status in (Agendamento.Status.CANCELADO, Agendamento.Status.NAO_COMPARECEU):
        liberar_patins_agendamento(ag)
    return JsonResponse({"agendamento": agendamento_para_dict(ag)})


@login_required
@user_passes_test(staff_required)
@require_http_methods(["PATCH", "POST"])
def api_bloquear_slot(request, slot_id):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        payload = {}

    slot = get_object_or_404(HorarioSlot, pk=slot_id)
    if "bloqueado" in payload:
        slot.bloqueado_manual = bool(payload["bloqueado"])
    else:
        slot.bloqueado_manual = not slot.bloqueado_manual
    slot.save(update_fields=["bloqueado_manual"])
    return JsonResponse({"slot": slot_para_dict(slot)})
