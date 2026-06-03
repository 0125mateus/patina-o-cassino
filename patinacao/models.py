from django.db import models
from django.core.validators import MinValueValidator


class Atividade(models.Model):
    nome = models.CharField(max_length=120, default="Patinação em pista de madeira")
    capacidade_padrao = models.PositiveSmallIntegerField(default=10)
    ativa = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Atividade"
        verbose_name_plural = "Atividades"

    def __str__(self):
        return self.nome


class PatinsUnidade(models.Model):
    """Par físico de patins (tamanho + número de etiqueta)."""

    tamanho = models.CharField(max_length=10)
    numero = models.PositiveSmallIntegerField()
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["tamanho", "numero"]
        unique_together = ("tamanho", "numero")
        verbose_name = "Patins (unidade)"
        verbose_name_plural = "Patins (estoque)"

    def __str__(self):
        return f"Patins {self.tamanho} #{self.numero}"

    @property
    def etiqueta(self):
        return f"{self.tamanho} · #{self.numero}"


class HorarioSlot(models.Model):
    atividade = models.ForeignKey(
        Atividade, on_delete=models.CASCADE, related_name="slots"
    )
    data = models.DateField()
    hora_inicio = models.TimeField()
    hora_fim = models.TimeField()
    capacidade = models.PositiveSmallIntegerField(
        default=10, validators=[MinValueValidator(1)]
    )
    bloqueado_manual = models.BooleanField(default=False)

    class Meta:
        ordering = ["data", "hora_inicio"]
        unique_together = ("atividade", "data", "hora_inicio")
        verbose_name = "Horário"
        verbose_name_plural = "Horários"

    def __str__(self):
        return f"{self.data} {self.hora_inicio.strftime('%H:%M')}"

    @property
    def vagas_ocupadas(self):
        from .estoque import STATUS_OCUPAM_PATINS

        return self.agendamentos.filter(status__in=STATUS_OCUPAM_PATINS).count()

    @property
    def vagas_restantes(self):
        return max(self.capacidade - self.vagas_ocupadas, 0)

    @property
    def disponivel(self):
        from .estoque import slot_tem_vaga

        return slot_tem_vaga(self)


class Participante(models.Model):
    nome = models.CharField(max_length=200)
    cpf = models.CharField(max_length=11)
    telefone = models.CharField(max_length=20)
    nascimento = models.DateField()
    apartamento = models.CharField(max_length=50)
    tamanho_patins = models.CharField(
        max_length=10,
        blank=True,
        help_text="Numeração do patins (ex.: 37-38)",
    )
    experiencia = models.BooleanField(default=False)
    resp_nome = models.CharField(max_length=200, blank=True)
    resp_cpf = models.CharField(max_length=11, blank=True)
    hospedagem_entrada = models.DateField(null=True, blank=True)
    hospedagem_saida = models.DateField(null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Participante"
        verbose_name_plural = "Participantes"

    def __str__(self):
        return self.nome

    @property
    def menor_idade(self):
        from datetime import date

        hoje = date.today()
        idade = hoje.year - self.nascimento.year
        if (hoje.month, hoje.day) < (self.nascimento.month, self.nascimento.day):
            idade -= 1
        return idade < 18


class TermoTemplate(models.Model):
    versao = models.PositiveIntegerField(unique=True)
    titulo = models.CharField(max_length=200, default="Termo de Responsabilidade")
    conteudo_html = models.TextField()
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-versao"]
        verbose_name = "Modelo de termo"
        verbose_name_plural = "Modelos de termo"

    def __str__(self):
        return f"Termo v{self.versao}"


class Agendamento(models.Model):
    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        CONFIRMADO = "confirmado", "Confirmado"
        PRESENTE = "presente", "Presente"
        CANCELADO = "cancelado", "Cancelado"
        NAO_COMPARECEU = "nao_compareceu", "Não compareceu"

    slot = models.ForeignKey(
        HorarioSlot, on_delete=models.PROTECT, related_name="agendamentos"
    )
    participante = models.ForeignKey(
        Participante, on_delete=models.PROTECT, related_name="agendamentos"
    )
    patins_unidade = models.ForeignKey(
        PatinsUnidade,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agendamentos",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMADO,
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Agendamento"
        verbose_name_plural = "Agendamentos"

    def __str__(self):
        return f"{self.participante.nome} — {self.slot}"


class TermoAceite(models.Model):
    agendamento = models.OneToOneField(
        Agendamento, on_delete=models.CASCADE, related_name="termo"
    )
    template = models.ForeignKey(TermoTemplate, on_delete=models.PROTECT)
    aceito_em = models.DateTimeField(auto_now_add=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    assinatura_nome = models.CharField(max_length=200)
    menor_idade = models.BooleanField(default=False)
    hash_conteudo = models.CharField(max_length=64, blank=True)

    class Meta:
        verbose_name = "Aceite de termo"
        verbose_name_plural = "Aceites de termo"

    def __str__(self):
        return f"Termo — {self.agendamento}"
