from django.contrib import admin

from .models import (
    Agendamento,
    Atividade,
    HorarioSlot,
    Participante,
    PatinsUnidade,
    TermoAceite,
    TermoTemplate,
)


@admin.register(PatinsUnidade)
class PatinsUnidadeAdmin(admin.ModelAdmin):
    list_display = ("tamanho", "numero", "ativo")
    list_filter = ("tamanho", "ativo")
    search_fields = ("tamanho",)


@admin.register(Atividade)
class AtividadeAdmin(admin.ModelAdmin):
    list_display = ("nome", "capacidade_padrao", "ativa")


@admin.register(HorarioSlot)
class HorarioSlotAdmin(admin.ModelAdmin):
    list_display = (
        "data",
        "hora_inicio",
        "hora_fim",
        "capacidade",
        "bloqueado_manual",
        "atividade",
    )
    list_filter = ("data", "bloqueado_manual")
    date_hierarchy = "data"


@admin.register(Participante)
class ParticipanteAdmin(admin.ModelAdmin):
    list_display = (
        "nome",
        "tamanho_patins",
        "cpf",
        "apartamento",
        "telefone",
        "criado_em",
    )
    search_fields = ("nome", "cpf", "apartamento")


@admin.register(TermoTemplate)
class TermoTemplateAdmin(admin.ModelAdmin):
    list_display = ("versao", "titulo", "ativo", "criado_em")


class TermoAceiteInline(admin.StackedInline):
    model = TermoAceite
    extra = 0
    readonly_fields = ("aceito_em", "hash_conteudo", "ip")


@admin.register(Agendamento)
class AgendamentoAdmin(admin.ModelAdmin):
    list_display = ("id", "participante", "patins_unidade", "slot", "status", "criado_em")
    list_filter = ("status", "slot__data")
    search_fields = ("participante__nome", "participante__cpf")
    inlines = [TermoAceiteInline]
