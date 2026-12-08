import csv
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    AddMemberDirectForm,
    EpreuveCTFForm,
    EquipeCreateForm,
    EquipeJoinForm,
    HackathonForm,
    ProgrammeItemForm,
    RegisterForm,
    RepasForm,
    SessionAppelForm,
)
from .models import (
    EpreuveCTF,
    Equipe,
    Hackathon,
    Notification,
    ParticipantHackathon,
    Presence,
    Profile,
    ProgrammeItem,
    RepasPlanifie,
    SessionAppel,
    SoumissionCTF,
)
from .pdf_utils import generate_parental_auth_pdf

DEMO_USERNAMES = ["tojo", "lauren", "kanto", "ryan", "mullane", "daniella"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_profile(user):
    profile, _ = Profile.objects.get_or_create(
        user=user,
        defaults={"role": "organizer" if user.is_superuser else "student"},
    )
    return profile


def organizer_required(view):
    @wraps(view)
    @login_required
    def wrapped(request, *args, **kwargs):
        profile = get_profile(request.user)
        if not (profile.is_organizer or request.user.is_superuser):
            messages.error(request, "Cette page est réservée aux organisateurs.")
            return redirect("dashboard")
        return view(request, *args, **kwargs)

    return wrapped


def student_required(view):
    @wraps(view)
    @login_required
    def wrapped(request, *args, **kwargs):
        profile = get_profile(request.user)
        if profile.is_organizer and not request.user.is_superuser:
            messages.info(
                request,
                "Cette page est réservée aux étudiants participants. "
                "Utilisez l'espace organisation.",
            )
            return redirect("dashboard")
        return view(request, *args, **kwargs)

    return wrapped


def notify(user, titre, message, type_notif="info", hackathon=None, lien=""):
    Notification.objects.create(
        destinataire=user,
        titre=titre,
        message=message,
        type_notif=type_notif,
        hackathon=hackathon,
        lien=lien,
    )


def notify_team(equipe, titre, message, type_notif="inscription", lien=""):
    for membre in equipe.membres.select_related("etudiant__user"):
        notify(
            membre.etudiant.user,
            titre,
            message,
            type_notif=type_notif,
            hackathon=equipe.hackathon,
            lien=lien,
        )


def can_access_hackathon(profile, hackathon):
    """Un étudiant doit être inscrit pour accéder aux contenus privés."""
    if profile.is_organizer:
        return True
    return ParticipantHackathon.objects.filter(
        hackathon=hackathon, etudiant=profile
    ).exists()


def scoreboard_for(hackathon):
    """Classement CTF : somme des points des soumissions valides par équipe."""
    return (
        Equipe.objects.filter(hackathon=hackathon)
        .annotate(
            points=Coalesce(
                Sum(
                    "soumissions_ctf__points_gagnes",
                    filter=Q(soumissions_ctf__est_valide=True),
                ),
                0,
            )
        )
        .order_by("-points")
    )


# ---------------------------------------------------------------------------
# Public
# ---------------------------------------------------------------------------
def home(request):
    base = Hackathon.objects.exclude(statut="brouillon")
    upcoming = list(base.filter(date_debut__gte=timezone.now()).order_by("date_debut")[:3])
    hackathons = upcoming or list(base.order_by("-date_debut")[:3])
    context = {
        "hackathons": hackathons,
        "nb_hackathons": Hackathon.objects.exclude(statut="brouillon").count(),
        "nb_etudiants": Profile.objects.filter(role="student").count(),
        "nb_equipes": Equipe.objects.count(),
    }
    return render(request, "home.html", context)


def hackathon_list(request):
    hackathons = Hackathon.objects.exclude(statut="brouillon")
    statut = request.GET.get("statut")
    if statut in dict(Hackathon.STATUT_CHOICES):
        hackathons = hackathons.filter(statut=statut)
    return render(
        request,
        "hackathons/list.html",
        {"hackathons": hackathons, "statut_actif": statut},
    )


def hackathon_detail(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    profile = get_profile(request.user) if request.user.is_authenticated else None
    participation = None
    if profile and not profile.is_organizer:
        participation = ParticipantHackathon.objects.filter(
            hackathon=hackathon, etudiant=profile
        ).first()

    epreuves = hackathon.epreuves_ctf.filter(est_active=True) if hackathon.ctf_actif else []
    scoreboard = scoreboard_for(hackathon)[:5]

    context = {
        "hackathon": hackathon,
        "programme": hackathon.programme.all(),
        "epreuves": epreuves,
        "repas": hackathon.repas.all(),
        "participation": participation,
        "scoreboard": scoreboard,
        "inscriptions_ouvertes": (
            hackathon.statut == "ouvert"
            and timezone.now() <= hackathon.date_limite_inscription
            and hackathon.places_restantes > 0
        ),
    }
    return render(request, "hackathons/detail.html", context)


# ---------------------------------------------------------------------------
# Authentification
# ---------------------------------------------------------------------------
def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        user = User.objects.create_user(
            username=data["username"],
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
        )
        Profile.objects.create(
            user=user,
            role="student",
            nie=data["nie"],
            parcours=data["parcours"],
            niveau=data["niveau"],
            date_naissance=data["date_naissance"],
            est_mineur_force=data["est_mineur_force"],
            regime_alimentaire=data["regime_alimentaire"],
            telephone=data["telephone"],
            nom_tuteur=data["nom_tuteur"],
            telephone_tuteur=data["telephone_tuteur"],
        )
        login(request, user)
        messages.success(
            request, f"Bienvenue {user.first_name} ! Votre compte étudiant est créé."
        )
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})


def demo_login(request, username):
    if username not in DEMO_USERNAMES:
        raise Http404("Compte de démonstration inconnu.")
    user = User.objects.filter(username=username).first()
    if not user:
        messages.error(
            request,
            "Les comptes de démonstration ne sont pas encore initialisés. "
            "Lancez « python manage.py seed_demo ».",
        )
        return redirect("login")
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    messages.info(request, f"Connexion de démonstration : {user.get_full_name() or username}.")
    return redirect("dashboard")


# ---------------------------------------------------------------------------
# Espace commun
# ---------------------------------------------------------------------------
@login_required
def dashboard(request):
    profile = get_profile(request.user)
    if profile.is_organizer or request.user.is_superuser:
        return organizer_dashboard(request, profile)
    return _student_dashboard(request, profile)


def _student_dashboard(request, profile):
    participations = (
        ParticipantHackathon.objects.filter(etudiant=profile)
        .select_related("hackathon", "equipe")
        .order_by("-hackathon__date_debut")
    )
    inscriptions_ids = {p.hackathon_id for p in participations}
    suggestions = [
        h
        for h in Hackathon.objects.filter(statut="ouvert")
        if h.id not in inscriptions_ids
    ]
    context = {
        "profile": profile,
        "participations": participations,
        "suggestions": suggestions[:4],
        "auth_pending": [
            p
            for p in participations
            if p.autorisation_statut in ("a_telecharger", "generee")
        ],
        "recent_notifications": Notification.objects.filter(
            destinataire=request.user
        )[:6],
    }
    return render(request, "dashboard_student.html", context)


@login_required
def profile_edit(request):
    profile = get_profile(request.user)
    from .forms import ProfileUpdateForm

    form = ProfileUpdateForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        request.user.first_name = form.cleaned_data["first_name"]
        request.user.last_name = form.cleaned_data["last_name"]
        request.user.email = form.cleaned_data["email"]
        request.user.save()
        form.save()
        messages.success(request, "Votre profil a été mis à jour.")
        return redirect("profile")
    return render(request, "profile.html", {"form": form, "profile": profile})


@login_required
def notifications(request):
    notifs = Notification.objects.filter(destinataire=request.user)
    if request.method == "POST":
        notifs.filter(lue=False).update(lue=True)
        return redirect("notifications")
    return render(request, "notifications.html", {"notifications": notifs})


@login_required
@require_POST
def notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, destinataire=request.user)
    notif.lue = True
    notif.save(update_fields=["lue"])
    if notif.lien:
        return redirect(notif.lien)
    return redirect("notifications")


# ---------------------------------------------------------------------------
# Étudiant : inscription & équipe
# ---------------------------------------------------------------------------
@student_required
def inscription(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    profile = get_profile(request.user)

    already = ParticipantHackathon.objects.filter(
        hackathon=hackathon, etudiant=profile
    ).first()
    if already:
        messages.info(request, "Vous êtes déjà inscrit(e) à cet événement.")
        return redirect("my_team", pk=hackathon.pk)

    if hackathon.statut != "ouvert" or timezone.now() > hackathon.date_limite_inscription:
        messages.error(
            request, "Les inscriptions à cet événement ne sont pas (ou plus) ouvertes."
        )
        return redirect("hackathon_detail", pk=hackathon.pk)
    if hackathon.places_restantes <= 0:
        messages.error(request, "L'événement est complet.")
        return redirect("hackathon_detail", pk=hackathon.pk)

    create_form = EquipeCreateForm()
    join_form = EquipeJoinForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            create_form = EquipeCreateForm(request.POST)
            if create_form.is_valid():
                equipe = create_form.save(commit=False)
                equipe.hackathon = hackathon
                equipe.chef_equipe = profile
                equipe.save()
                ParticipantHackathon.objects.create(
                    hackathon=hackathon,
                    equipe=equipe,
                    etudiant=profile,
                    role_equipe=create_form.cleaned_data["role_equipe"],
                )
                notify(
                    request.user,
                    f"Équipe « {equipe.nom} » créée",
                    "Votre équipe est en attente de validation par l'organisation. "
                    f"Partagez le code {equipe.code_invitation} avec vos coéquipiers.",
                    type_notif="inscription",
                    hackathon=hackathon,
                    lien=reverse("my_team", args=[hackathon.pk]),
                )
                messages.success(
                    request,
                    f"Équipe créée ! Code d'invitation : {equipe.code_invitation}",
                )
                return redirect("my_team", pk=hackathon.pk)

        elif action == "join":
            join_form = EquipeJoinForm(request.POST)
            if join_form.is_valid():
                code = join_form.cleaned_data["code_invitation"].strip().upper()
                equipe = Equipe.objects.filter(
                    hackathon=hackathon, code_invitation__iexact=code
                ).first()
                if not equipe:
                    messages.error(request, "Aucune équipe ne correspond à ce code.")
                elif equipe.statut_inscription == "refusee":
                    messages.error(
                        request,
                        "Cette équipe a été refusée. Contactez l'organisation.",
                    )
                elif equipe.membres.count() >= hackathon.taille_equipe_max:
                    messages.error(
                        request,
                        f"Cette équipe est complète (maximum "
                        f"{hackathon.taille_equipe_max} membres).",
                    )
                elif hackathon.nb_participants >= hackathon.capacite_max:
                    messages.error(request, "L'événement est complet.")
                else:
                    ParticipantHackathon.objects.create(
                        hackathon=hackathon,
                        equipe=equipe,
                        etudiant=profile,
                        role_equipe=join_form.cleaned_data["role_equipe"],
                    )
                    notify_team(
                        equipe,
                        f"Nouveau membre dans « {equipe.nom} »",
                        f"{profile.full_name} a rejoint l'équipe.",
                        lien=reverse("my_team", args=[hackathon.pk]),
                    )
                    messages.success(
                        request, f"Vous avez rejoint l'équipe « {equipe.nom} »."
                    )
                    return redirect("my_team", pk=hackathon.pk)

    return render(
        request,
        "hackathons/inscription.html",
        {
            "hackathon": hackathon,
            "create_form": create_form,
            "join_form": join_form,
        },
    )


@student_required
def my_team(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    profile = get_profile(request.user)
    participation = get_object_or_404(
        ParticipantHackathon, hackathon=hackathon, etudiant=profile
    )
    equipe = participation.equipe
    is_chef = equipe.chef_equipe_id == profile.id
    add_form = AddMemberDirectForm(initial={"equipe_id": equipe.id})

    if request.method == "POST" and request.POST.get("action") == "add_member":
        if not is_chef:
            messages.error(
                request, "Seul le chef d'équipe peut ajouter des membres."
            )
            return redirect("my_team", pk=hackathon.pk)
        add_form = AddMemberDirectForm(request.POST)
        if add_form.is_valid():
            key = add_form.cleaned_data["nie_ou_username"].strip()
            target = (
                User.objects.filter(profile__nie__iexact=key).first()
                or User.objects.filter(username__iexact=key).first()
            )
            if not target or not hasattr(target, "profile"):
                messages.error(request, "Aucun étudiant trouvé avec cet identifiant.")
            elif target.profile.role != "student":
                messages.error(request, "Cet utilisateur n'est pas un étudiant.")
            elif ParticipantHackathon.objects.filter(
                hackathon=hackathon, etudiant=target.profile
            ).exists():
                messages.error(
                    request,
                    f"{target.first_name} est déjà inscrit(e) à cet événement.",
                )
            elif equipe.membres.count() >= hackathon.taille_equipe_max:
                messages.error(
                    request,
                    f"L'équipe est complète (max {hackathon.taille_equipe_max} membres).",
                )
            elif hackathon.nb_participants >= hackathon.capacite_max:
                messages.error(request, "L'événement est complet.")
            else:
                ParticipantHackathon.objects.create(
                    hackathon=hackathon,
                    equipe=equipe,
                    etudiant=target.profile,
                    role_equipe=add_form.cleaned_data["role_equipe"],
                )
                notify(
                    target,
                    f"Ajouté(e) à l'équipe « {equipe.nom} »",
                    f"{profile.full_name} vous a ajouté(e) à son équipe pour "
                    f"« {hackathon.titre} ».",
                    type_notif="inscription",
                    hackathon=hackathon,
                    lien=reverse("my_team", args=[hackathon.pk]),
                )
                notify_team(
                    equipe,
                    "Nouveau membre",
                    f"{target.get_full_name() or target.username} a rejoint l'équipe.",
                    lien=reverse("my_team", args=[hackathon.pk]),
                )
                messages.success(
                    request,
                    f"{target.get_full_name() or target.username} a été ajouté(e) à l'équipe.",
                )
                return redirect("my_team", pk=hackathon.pk)

    context = {
        "hackathon": hackathon,
        "participation": participation,
        "equipe": equipe,
        "membres": equipe.membres.select_related("etudiant__user").order_by(
            "date_inscription"
        ),
        "is_chef": is_chef,
        "add_form": add_form,
        "missing_members": max(0, hackathon.taille_equipe_min - equipe.membres.count()),
        "scoreboard": scoreboard_for(hackathon),
    }
    return render(request, "student/my_team.html", context)


@login_required
def authorization_pdf(request, participant_id):
    participant = get_object_or_404(
        ParticipantHackathon.objects.select_related("etudiant__user", "hackathon", "equipe"),
        pk=participant_id,
    )
    profile = get_profile(request.user)
    if not (
        profile.is_organizer
        or request.user.is_superuser
        or participant.etudiant_id == profile.id
        or participant.equipe.chef_equipe_id == profile.id
    ):
        raise Http404("Accès non autorisé.")
    pdf = generate_parental_auth_pdf(participant)
    response = HttpResponse(pdf, content_type="application/pdf")
    safe_name = participant.etudiant.full_name.replace(" ", "_")
    response["Content-Disposition"] = (
        f'inline; filename="autorisation_{safe_name}.pdf"'
    )
    return response


# ---------------------------------------------------------------------------
# CTF (étudiant)
# ---------------------------------------------------------------------------
@student_required
def ctf(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    if not hackathon.ctf_actif:
        messages.info(request, "Cet événement ne comporte pas de compétition CTF.")
        return redirect("hackathon_detail", pk=hackathon.pk)
    profile = get_profile(request.user)
    participation = ParticipantHackathon.objects.filter(
        hackathon=hackathon, etudiant=profile
    ).first()
    solved_ids = set()
    if participation:
        solved_ids = set(
            SoumissionCTF.objects.filter(
                equipe=participation.equipe, est_valide=True
            ).values_list("epreuve_id", flat=True)
        )
    epreuves = hackathon.epreuves_ctf.filter(est_active=True)
    scoreboard = scoreboard_for(hackathon)
    context = {
        "hackathon": hackathon,
        "epreuves": epreuves,
        "participation": participation,
        "solved_ids": solved_ids,
        "scoreboard": scoreboard,
    }
    return render(request, "student/ctf.html", context)


@student_required
@require_POST
def submit_flag(request, pk, epreuve_id):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    epreuve = get_object_or_404(EpreuveCTF, pk=epreuve_id, hackathon=hackathon)
    profile = get_profile(request.user)
    participation = ParticipantHackathon.objects.filter(
        hackathon=hackathon, etudiant=profile
    ).first()
    if not participation:
        messages.error(request, "Inscrivez-vous à l'événement pour jouer au CTF.")
        return redirect("hackathon_detail", pk=hackathon.pk)
    equipe = participation.equipe

    if SoumissionCTF.objects.filter(
        epreuve=epreuve, equipe=equipe, est_valide=True
    ).exists():
        messages.info(request, "Votre équipe a déjà validé cette épreuve.")
        return redirect("ctf", pk=hackathon.pk)

    flag = request.POST.get("flag", "").strip()
    if not flag:
        messages.error(request, "Veuillez saisir un flag.")
        return redirect("ctf", pk=hackathon.pk)

    est_valide = flag == epreuve.flag_secret
    SoumissionCTF.objects.create(
        epreuve=epreuve,
        equipe=equipe,
        soumis_par=profile,
        flag_soumis=flag,
        est_valide=est_valide,
        points_gagnes=epreuve.points if est_valide else 0,
    )
    if est_valide:
        messages.success(
            request,
            f"Flag correct ! +{epreuve.points} points pour « {equipe.nom} ».",
        )
    else:
        messages.error(request, "Flag incorrect. Réessayez !")
    return redirect("ctf", pk=hackathon.pk)


# ---------------------------------------------------------------------------
# Espace organisateur
# ---------------------------------------------------------------------------
@login_required
def organizer_dashboard(request, profile=None):
    profile = profile or get_profile(request.user)
    if not (profile.is_organizer or request.user.is_superuser):
        return redirect("dashboard")

    hackathons = Hackathon.objects.all().prefetch_related("equipes", "participants")
    pending_teams = (
        Equipe.objects.filter(statut_inscription="en_attente")
        .select_related("hackathon", "chef_equipe__user")
        .prefetch_related("membres")[:8]
    )
    participants = ParticipantHackathon.objects.select_related("etudiant__user")
    context = {
        "profile": profile,
        "hackathons": hackathons,
        "pending_teams": pending_teams,
        "nb_hackathons": hackathons.count(),
        "nb_participants": participants.count(),
        "nb_equipes": Equipe.objects.count(),
        "nb_auth_pending": participants.filter(
            autorisation_statut__in=["a_telecharger", "generee"]
        ).count(),
        "budget_total": sum(h.budget_total_estime for h in hackathons),
    }
    return render(request, "organizer/dashboard.html", context)


@organizer_required
def hackathon_create(request):
    form = HackathonForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        hackathon = form.save(commit=False)
        hackathon.created_by = request.user
        hackathon.save()
        if hackathon.statut == "ouvert":
            for profile in Profile.objects.filter(role="student").select_related("user"):
                notify(
                    profile.user,
                    f"Nouvel événement : {hackathon.titre}",
                    f"Un nouveau hackathon « {hackathon.titre} » est ouvert aux "
                    f"inscriptions jusqu'au "
                    f"{hackathon.date_limite_inscription.strftime('%d/%m/%Y %H:%M')}.",
                    type_notif="nouvel_evenement",
                    hackathon=hackathon,
                    lien=reverse("hackathon_detail", args=[hackathon.pk]),
                )
        messages.success(request, "L'événement a été créé.")
        return redirect("hackathon_manage", pk=hackathon.pk)
    return render(
        request,
        "organizer/hackathon_form.html",
        {"form": form, "titre": "Créer un hackathon"},
    )


@organizer_required
def hackathon_edit(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    form = HackathonForm(request.POST or None, instance=hackathon)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "L'événement a été mis à jour.")
        return redirect("hackathon_manage", pk=hackathon.pk)
    return render(
        request,
        "organizer/hackathon_form.html",
        {"form": form, "titre": f"Modifier — {hackathon.titre}", "hackathon": hackathon},
    )


@organizer_required
def hackathon_manage(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    equipes = (
        Equipe.objects.filter(hackathon=hackathon)
        .select_related("chef_equipe__user")
        .prefetch_related("membres__etudiant__user")
    )
    participants = (
        ParticipantHackathon.objects.filter(hackathon=hackathon)
        .select_related("etudiant__user", "equipe")
        .order_by("equipe__nom", "etudiant__user__last_name")
    )
    regimes = (
        participants.values("etudiant__regime_alimentaire")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    scoreboard = scoreboard_for(hackathon)
    context = {
        "hackathon": hackathon,
        "equipes": equipes,
        "participants": participants,
        "regimes": regimes,
        "scoreboard": scoreboard,
        "sessions": hackathon.sessions_appel.all()[:10],
        "programme_form": ProgrammeItemForm(),
        "repas_form": RepasForm(),
        "ctf_form": EpreuveCTFForm(),
        "appel_form": SessionAppelForm(),
        "nb_auth_pending": participants.filter(
            autorisation_statut__in=["a_telecharger", "generee"]
        ).count(),
    }
    return render(request, "organizer/hackathon_manage.html", context)


@organizer_required
@require_POST
def team_validate(request, team_id):
    equipe = get_object_or_404(Equipe, pk=team_id)
    action = request.POST.get("action")
    commentaire = request.POST.get("commentaire", "").strip()
    if action == "valider":
        equipe.statut_inscription = "validee"
        titre = f"Équipe « {equipe.nom} » validée"
        message = (
            "Votre inscription est confirmée. Consultez le programme et les "
            "informations pratiques sur la page de l'événement."
        )
        messages.success(request, f"L'équipe « {equipe.nom} » est validée.")
    elif action == "refuser":
        equipe.statut_inscription = "refusee"
        titre = f"Équipe « {equipe.nom} » incomplète"
        message = (
            "Votre inscription doit être complétée ou corrigée. "
            + (f"Motif : {commentaire}" if commentaire else "Contactez l'organisation.")
        )
        messages.warning(request, f"L'équipe « {equipe.nom} » est refusée.")
    elif action == "attente":
        equipe.statut_inscription = "en_attente"
        titre = f"Équipe « {equipe.nom} » remise en attente"
        message = "L'organisation réexamine votre inscription."
        messages.info(request, "L'équipe est remise en attente.")
    else:
        messages.error(request, "Action inconnue.")
        return redirect("hackathon_manage", pk=equipe.hackathon_id)

    equipe.commentaire_organisateur = commentaire
    equipe.save()
    notify_team(
        equipe,
        titre,
        message,
        type_notif="inscription",
        lien=reverse("my_team", args=[equipe.hackathon_id]),
    )
    return redirect("hackathon_manage", pk=equipe.hackathon_id)


@organizer_required
@require_POST
def meal_add(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    form = RepasForm(request.POST)
    if form.is_valid():
        repas = form.save(commit=False)
        repas.hackathon = hackathon
        repas.save()
        messages.success(request, "Le repas a été ajouté au plan de restauration.")
    else:
        messages.error(request, "Le formulaire de repas est incomplet.")
    return redirect("hackathon_manage", pk=pk)


@organizer_required
@require_POST
def ctf_add(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    form = EpreuveCTFForm(request.POST)
    if form.is_valid():
        epreuve = form.save(commit=False)
        epreuve.hackathon = hackathon
        epreuve.save()
        messages.success(request, f"L'épreuve « {epreuve.titre} » a été ajoutée.")
    else:
        messages.error(request, "Le formulaire d'épreuve est incomplet.")
    return redirect("hackathon_manage", pk=pk)


@organizer_required
@require_POST
def programme_add(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    form = ProgrammeItemForm(request.POST)
    if form.is_valid():
        item = form.save(commit=False)
        item.hackathon = hackathon
        item.save()
        messages.success(request, "L'activité a été ajoutée au programme.")
    else:
        messages.error(request, "Le formulaire de programme est incomplet.")
    return redirect("hackathon_manage", pk=pk)


@organizer_required
@require_POST
def attendance_create(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    form = SessionAppelForm(request.POST)
    if form.is_valid():
        session = form.save(commit=False)
        session.hackathon = hackathon
        session.created_by = request.user
        session.save()
        for participant in hackathon.participants.all():
            Presence.objects.create(
                session=session, participant=participant, statut="present"
            )
        messages.success(
            request,
            f"Feuille d'appel « {session.titre} » créée avec "
            f"{hackathon.nb_participants} participant(s).",
        )
        return redirect("attendance_session", session_id=session.pk)
    messages.error(request, "Le formulaire d'appel est incomplet.")
    return redirect("hackathon_manage", pk=pk)


@organizer_required
def attendance_session(request, session_id):
    session = get_object_or_404(SessionAppel, pk=session_id)
    presences = session.presences.select_related(
        "participant__etudiant__user", "participant__equipe"
    ).order_by("participant__equipe__nom", "participant__etudiant__user__last_name")

    if request.method == "POST":
        statuts_valides = dict(Presence.STATUT_CHOICES)
        for presence in presences:
            valeur = request.POST.get(f"statut_{presence.id}")
            if valeur in statuts_valides:
                presence.statut = valeur
                presence.remarque = request.POST.get(
                    f"remarque_{presence.id}", ""
                ).strip()[:200]
                presence.save()
        messages.success(request, "L'appel a été enregistré.")
        return redirect("attendance_session", session_id=session.pk)

    context = {
        "session": session,
        "hackathon": session.hackathon,
        "presences": presences,
    }
    return render(request, "organizer/attendance.html", context)


@organizer_required
@require_POST
def mark_auth_received(request, participant_id):
    participant = get_object_or_404(ParticipantHackathon, pk=participant_id)
    participant.autorisation_statut = "signee_recue"
    participant.save(update_fields=["autorisation_statut"])
    notify(
        participant.etudiant.user,
        "Autorisation parentale reçue",
        f"L'autorisation parentale de {participant.etudiant.full_name} a bien été "
        f"enregistrée pour « {participant.hackathon.titre} ».",
        type_notif="autorisation",
        hackathon=participant.hackathon,
        lien=reverse("my_team", args=[participant.hackathon_id]),
    )
    messages.success(request, "Autorisation marquée comme reçue.")
    return redirect("hackathon_manage", pk=participant.hackathon_id)


@organizer_required
@require_POST
def notify_participants(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    titre = request.POST.get("titre", "").strip()
    message = request.POST.get("message", "").strip()
    type_notif = request.POST.get("type_notif", "info")
    if not titre or not message:
        messages.error(request, "Le titre et le message sont obligatoires.")
    else:
        destinataires = {p.etudiant.user for p in hackathon.participants.select_related("etudiant__user")}
        for user in destinataires:
            notify(
                user,
                titre,
                message,
                type_notif=type_notif,
                hackathon=hackathon,
                lien=reverse("hackathon_detail", args=[hackathon.pk]),
            )
        messages.success(
            request, f"Notification envoyée à {len(destinataires)} participant(s)."
        )
    return redirect("hackathon_manage", pk=pk)


@organizer_required
def export_participants(request, pk):
    hackathon = get_object_or_404(Hackathon, pk=pk)
    participants = (
        ParticipantHackathon.objects.filter(hackathon=hackathon)
        .select_related("etudiant__user", "equipe")
        .order_by("equipe__nom", "etudiant__user__last_name")
    )
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="participants_{hackathon.pk}.csv"'
    )
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")
    writer.writerow(
        [
            "Équipe",
            "Nom et prénoms",
            "NIE",
            "Niveau",
            "Rôle",
            "Régime alimentaire",
            "Téléphone",
            "Autorisation parentale",
            "Statut inscription",
        ]
    )
    for p in participants:
        writer.writerow(
            [
                p.equipe.nom,
                p.etudiant.full_name,
                p.etudiant.nie,
                p.etudiant.niveau,
                p.role_equipe,
                p.etudiant.regime_alimentaire,
                p.etudiant.telephone,
                p.get_autorisation_statut_display(),
                p.equipe.get_statut_inscription_display(),
            ]
        )
    return response
