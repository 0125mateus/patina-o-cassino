from django.core.management.base import BaseCommand

from patinacao.constants import ESTOQUE_PATINS
from patinacao.estoque import sincronizar_capacidade_slots
from patinacao.models import PatinsUnidade


class Command(BaseCommand):
    help = "Cadastra o estoque físico de patins (planilha do resort)."

    def handle(self, *args, **options):
        criados = 0
        for tamanho, numeros in ESTOQUE_PATINS.items():
            for numero in numeros:
                _, created = PatinsUnidade.objects.get_or_create(
                    tamanho=tamanho,
                    numero=numero,
                    defaults={"ativo": True},
                )
                if created:
                    criados += 1

        total = PatinsUnidade.objects.filter(ativo=True).count()
        atualizados = sincronizar_capacidade_slots()
        self.stdout.write(
            self.style.SUCCESS(
                f"Estoque: {criados} unidade(s) nova(s). Total ativo: {total}. "
                f"Slots com capacidade atualizada: {atualizados}."
            )
        )
