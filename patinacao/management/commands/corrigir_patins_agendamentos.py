"""Atribui patins a agendamentos antigos que ficaram sem unidade reservada."""

from django.core.management.base import BaseCommand
from django.db import transaction

from patinacao.estoque import reservar_patins_unidade
from patinacao.exceptions import AgendamentoError
from patinacao.models import Agendamento


class Command(BaseCommand):
    help = "Reserva patins para agendamentos confirmados sem patins_unidade."

    @transaction.atomic
    def handle(self, *args, **options):
        qs = Agendamento.objects.filter(
            patins_unidade__isnull=True,
            status__in=["pendente", "confirmado", "presente"],
        ).select_related("slot", "participante")

        ok = 0
        falhas = 0
        for ag in qs:
            tamanho = ag.participante.tamanho_patins
            if not tamanho:
                self.stdout.write(
                    self.style.WARNING(
                        f"Agendamento #{ag.id} sem tamanho_patins — defina no admin."
                    )
                )
                falhas += 1
                continue
            try:
                unidade = reservar_patins_unidade(ag.slot, tamanho)
                ag.patins_unidade = unidade
                ag.save(update_fields=["patins_unidade", "atualizado_em"])
                ok += 1
            except AgendamentoError as e:
                self.stdout.write(
                    self.style.ERROR(f"Agendamento #{ag.id}: {e}")
                )
                falhas += 1

        self.stdout.write(self.style.SUCCESS(f"Corrigidos: {ok}. Falhas: {falhas}."))
