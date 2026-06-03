from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    # Hóspede
    path("", views.hospede_index, name="hospede_index"),
    path("agendar/", views.hospede_agendar, name="hospede_agendar"),
    path("sucesso/<int:agendamento_id>/", views.hospede_sucesso, name="hospede_sucesso"),
    # Admin recreação
    path(
        "recreacao/login/",
        auth_views.LoginView.as_view(
            template_name="patinacao/admin_login.html",
            redirect_authenticated_user=True,
            next_page="/recreacao/patinacao/",
        ),
        name="admin_login",
    ),
    path(
        "recreacao/logout/",
        auth_views.LogoutView.as_view(next_page="/recreacao/login/"),
        name="admin_logout",
    ),
    path("recreacao/patinacao/", views.admin_painel, name="admin_painel"),
    # API
    path("api/slots/", views.api_slots, name="api_slots"),
    path("api/slots/<int:slot_id>/estoque/", views.api_slot_estoque, name="api_slot_estoque"),
    path("api/tamanhos-patins/", views.api_tamanhos_patins, name="api_tamanhos_patins"),
    path("api/termo/", views.api_termo_ativo, name="api_termo"),
    path("api/agendamentos/", views.api_criar_agendamento, name="api_criar_agendamento"),
    path(
        "api/admin/agendamentos/",
        views.api_agendamentos_admin,
        name="api_agendamentos_admin",
    ),
    path(
        "api/admin/agendamentos/<int:agendamento_id>/status/",
        views.api_atualizar_status,
        name="api_atualizar_status",
    ),
    path(
        "api/admin/slots/<int:slot_id>/bloquear/",
        views.api_bloquear_slot,
        name="api_bloquear_slot",
    ),
]
