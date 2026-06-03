# Patinação Resort — Agendamento

Sistema de agendamento da pista de patinação com dois perfis:

- **Hóspede**: escolhe data/horário, preenche dados e aceita termo de responsabilidade.
- **Administrador (recreação)**: painel em tempo quase real (atualização a cada 5s).

## Stack

- Django 6 + SQLite (dev) / PostgreSQL (produção)
- HTML, CSS e JavaScript (front estático)
- Sem Firebase — dados no PostgreSQL/SQLite

## Início rápido

```powershell
cd C:\Users\energ\OneDrive\Desktop\patinacao-resort
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_patinacao
python manage.py createsuperuser
python manage.py runserver
```

## URLs

| URL | Descrição |
|-----|-----------|
| http://127.0.0.1:8000/ | Entrada do hóspede |
| http://127.0.0.1:8000/agendar/ | Escolha de horário |
| http://127.0.0.1:8000/recreacao/login/ | Login admin |
| http://127.0.0.1:8000/recreacao/patinacao/ | Painel recreação |
| http://127.0.0.1:8000/django-admin/ | Admin Django |

O usuário do `createsuperuser` deve ter **is_staff** para acessar o painel da recreação.

## Horários fixos (10 vagas cada)

10:30, 11:30, 12:30, 14:00, 15:00, 16:00, 17:00, 18:00, 19:00, 20:30

## Tamanhos e estoque de patins

34 pares cadastrados (planilha do resort), por faixa:

| Tamanho | Qtd | Nºs |
|---------|-----|-----|
| 30-32 | 4 | 1–4 |
| 33-34 | 4 | 5–8 |
| 35-36 | 3 | 9–11 |
| 36-37 | 4 | 12–15 |
| 37-38 | 4 | 16–19 |
| 38-39 | 5 | 20–24 |
| 39-40 | 4 | 25–28 |
| 41-42 | 2 | 29–30 |
| 43 | 2 | 31–32 |
| 44 | 2 | 33–34 |

- Cada agendamento **reserva um par específico** (ex.: `37-38 · #17`) naquele horário.
- Tamanho esgotado no horário aparece como indisponível para o hóspede.
- Cancelar agendamento **libera** o patins para o mesmo horário.

```powershell
python manage.py seed_estoque_patins
```

## Visual

Interface com cores da logo Cassino (verde, vermelho, preto, branco) e logo no topo.

```powershell
python manage.py gerar_slots_patinacao --dias=60
```

## PostgreSQL

Defina no `.env`:

```
DATABASE_URL=postgresql://usuario:senha@localhost:5432/patinacao_resort
```

## Próximos passos

- WebSocket (Django Channels) no lugar do polling de 5s
- Geração de PDF do termo no servidor
- QR code / link WhatsApp de confirmação
