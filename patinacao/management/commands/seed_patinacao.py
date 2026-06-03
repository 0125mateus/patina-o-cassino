from django.core.management.base import BaseCommand

from patinacao.constants import NOME_ATIVIDADE
from patinacao.models import Atividade, TermoTemplate
from django.core.management import call_command
from patinacao.services import gerar_slots_periodo

TERMO_HTML_V1 = """
<div class="termo-doc">
  <h2>TERMO DE RESPONSABILIDADE E RECONHECIMENTO DE RISCO</h2>
  <p><strong>Identificação do Participante:</strong></p>
  <p>• Nome Completo: {{nome}}</p>
  <p>• CPF: {{cpf}} &nbsp; Data de Nascimento: {{nascimento}}</p>
  <p>• Telefone: {{telefone}} &nbsp; Apartamento: {{apartamento}}</p>
  <p>• Tamanho do patins (numeração): <strong>{{tamanho_patins}}</strong> — unidade reservada conforme estoque do horário.</p>
  <p>• Período de Hospedagem: {{periodo}}</p>
  <div style="display:{{guardian_display}};">
    <p><strong>Se menor de idade, identificação do Responsável Legal:</strong></p>
    <p>• Nome Completo: {{resp_nome}}</p>
    <p>• Documento de Identidade (RG/CPF): {{resp_cpf}}</p>
  </div>
  <h3>Atividade:</h3>
  <p>Patinação recreativa em Pista de Patinação (pista de madeira).</p>
  <h3>Declaração de Responsabilidade e Risco:</h3>
  <p>Declaro estar ciente dos riscos inerentes à prática de patinação em pista, incluindo quedas,
  colisões, escoriações, fraturas e outras lesões físicas.</p>
  <h3>Questionário Inicial:</h3>
  <p>Experiência prévia em patinação: <strong>{{experiencia}}</strong></p>
  <p>Caso a resposta seja “Não”, declaro estar ciente de que a falta de experiência aumenta os riscos.</p>
  <h3>Condições e Regras:</h3>
  <p>Concordo em utilizar equipamentos de segurança recomendados e seguir orientações dos responsáveis.</p>
  <p>Declaro estar em condições físicas e de saúde para participar da atividade.</p>
  <h3>Responsabilidade em Caso de Acidentes:</h3>
  <p>Eventuais acidentes são de minha responsabilidade (ou do responsável legal, se menor).</p>
  <p>A administração da pista não se responsabiliza por custos médicos decorrentes de acidentes.</p>
  <h3>Assinatura:</h3>
  <p>Ao aceitar este termo, reconheço que li, compreendi e concordo com todos os termos descritos.</p>
  <p>• Local e Data: {{local_data}}</p>
  <p>• Assinatura: {{assinatura}}</p>
</div>
"""


class Command(BaseCommand):
    help = "Cria atividade, termo v1 e horários iniciais."

    def add_arguments(self, parser):
        parser.add_argument("--dias", type=int, default=30)

    def handle(self, *args, **options):
        atividade, created = Atividade.objects.get_or_create(
            nome=NOME_ATIVIDADE,
            defaults={"capacidade_padrao": 10, "ativa": True},
        )
        self.stdout.write(f"Atividade: {atividade.nome} ({'criada' if created else 'ok'})")

        termo, created = TermoTemplate.objects.get_or_create(
            versao=1,
            defaults={
                "titulo": "Termo de Responsabilidade — Patinação",
                "conteudo_html": TERMO_HTML_V1.strip(),
                "ativo": True,
            },
        )
        if created:
            TermoTemplate.objects.exclude(pk=termo.pk).update(ativo=False)
        elif "{{tamanho_patins}}" not in termo.conteudo_html:
            termo.conteudo_html = TERMO_HTML_V1.strip()
            termo.save(update_fields=["conteudo_html"])
            self.stdout.write("Termo v1 atualizado com campo tamanho do patins.")
        self.stdout.write(f"Termo: v{termo.versao} ({'criado' if created else 'ok'})")

        call_command("seed_estoque_patins")
        total = gerar_slots_periodo(dias=options["dias"])
        self.stdout.write(self.style.SUCCESS(f"Slots gerados: {total}"))
