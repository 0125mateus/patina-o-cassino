from datetime import date

from django.core.management.base import BaseCommand

from patinacao.services import gerar_slots_periodo


class Command(BaseCommand):
    help = "Gera horários da pista de patinação para os próximos N dias."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dias",
            type=int,
            default=30,
            help="Quantidade de dias a partir de hoje (padrão: 30)",
        )
        parser.add_argument(
            "--inicio",
            type=str,
            default=None,
            help="Data inicial YYYY-MM-DD (padrão: hoje)",
        )

    def handle(self, *args, **options):
        dias = options["dias"]
        inicio = date.today()
        if options["inicio"]:
            inicio = date.fromisoformat(options["inicio"])
        total = gerar_slots_periodo(dias=dias, data_inicio=inicio)
        self.stdout.write(
            self.style.SUCCESS(f"Slots criados: {total} (período de {dias} dia(s)).")
        )
