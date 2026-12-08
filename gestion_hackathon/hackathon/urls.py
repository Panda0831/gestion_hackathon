from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    # Public
    path("", views.home, name="home"),
    path("hackathons/", views.hackathon_list, name="hackathon_list"),
    path("hackathons/<int:pk>/", views.hackathon_detail, name="hackathon_detail"),
    # Authentification
    path("inscription/", views.register, name="register"),
    path(
        "connexion/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="logout"),
    path("demo/<str:username>/", views.demo_login, name="demo_login"),
    # Espace étudiant
    path("tableau-de-bord/", views.dashboard, name="dashboard"),
    path("hackathons/<int:pk>/inscription/", views.inscription, name="inscription"),
    path("hackathons/<int:pk>/mon-equipe/", views.my_team, name="my_team"),
    path("hackathons/<int:pk>/ctf/", views.ctf, name="ctf"),
    path(
        "hackathons/<int:pk>/ctf/<int:epreuve_id>/soumettre/",
        views.submit_flag,
        name="submit_flag",
    ),
    path("profil/", views.profile_edit, name="profile"),
    path("notifications/", views.notifications, name="notifications"),
    path(
        "notifications/<int:pk>/lue/",
        views.notification_read,
        name="notification_read",
    ),
    path(
        "participants/<int:participant_id>/autorisation/",
        views.authorization_pdf,
        name="authorization_pdf",
    ),
    # Espace organisateur
    path("organisation/", views.organizer_dashboard, name="organizer_dashboard"),
    path(
        "organisation/hackathons/nouveau/",
        views.hackathon_create,
        name="hackathon_create",
    ),
    path(
        "organisation/hackathons/<int:pk>/modifier/",
        views.hackathon_edit,
        name="hackathon_edit",
    ),
    path(
        "organisation/hackathons/<int:pk>/gerer/",
        views.hackathon_manage,
        name="hackathon_manage",
    ),
    path(
        "organisation/equipes/<int:team_id>/valider/",
        views.team_validate,
        name="team_validate",
    ),
    path(
        "organisation/hackathons/<int:pk>/repas/ajouter/",
        views.meal_add,
        name="meal_add",
    ),
    path(
        "organisation/hackathons/<int:pk>/ctf/ajouter/",
        views.ctf_add,
        name="ctf_add",
    ),
    path(
        "organisation/hackathons/<int:pk>/programme/ajouter/",
        views.programme_add,
        name="programme_add",
    ),
    path(
        "organisation/hackathons/<int:pk>/appel/nouveau/",
        views.attendance_create,
        name="attendance_create",
    ),
    path(
        "organisation/appels/<int:session_id>/",
        views.attendance_session,
        name="attendance_session",
    ),
    path(
        "organisation/hackathons/<int:pk>/notifier/",
        views.notify_participants,
        name="notify_participants",
    ),
    path(
        "organisation/hackathons/<int:pk>/participants.csv",
        views.export_participants,
        name="export_participants",
    ),
    path(
        "organisation/participants/<int:participant_id>/autorisation-recue/",
        views.mark_auth_received,
        name="mark_auth_received",
    ),
]
