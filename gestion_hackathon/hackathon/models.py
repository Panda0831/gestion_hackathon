import random
import string
from datetime import date

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


def generate_team_code():
    return "ESMIA-" + "".join(random.choices(string.digits, k=4))


class Profile(models.Model):
    ROLE_CHOICES = [
        ("organizer", "Organisateur / Responsable"),
        ("student", "Étudiant(e)"),
    ]
    REGIME_CHOICES = [
        ("Standard", "Standard"),
        ("Végétarien", "Végétarien"),
        ("Halal", "Halal"),
        ("Sans porc", "Sans porc"),
        ("Allergie / Autre", "Allergie / Autre"),
    ]
    NIVEAU_CHOICES = [
        ("L1", "Licence 1"),
        ("L2", "Licence 2"),
        ("L3", "Licence 3"),
        ("M1", "Master 1"),
        ("M2", "Master 2"),
        ("Staff", "Encadrement / Staff"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="student")
    nie = models.CharField("NIE Étudiant / Matricule", max_length=30, blank=True)
    parcours = models.CharField(max_length=50, default="SIO")
    niveau = models.CharField(max_length=20, choices=NIVEAU_CHOICES, default="L3")
    date_naissance = models.DateField(null=True, blank=True)
    est_mineur_force = models.BooleanField("Mineur (< 18 ans)", default=False)
    telephone = models.CharField(max_length=30, blank=True)
    regime_alimentaire = models.CharField(
        max_length=30, choices=REGIME_CHOICES, default="Standard"
    )
    nom_tuteur = models.CharField("Nom du parent / tuteur", max_length=120, blank=True)
    telephone_tuteur = models.CharField(
        "Téléphone du tuteur", max_length=30, blank=True
    )

    @property
    def is_organizer(self):
        return self.role == "organizer"

    @property
    def est_mineur(self):
        if self.est_mineur_force:
            return True
        if self.date_naissance:
            today = date.today()
            age = (
                today.year
                - self.date_naissance.year
                - (
                    (today.month, today.day)
                    < (self.date_naissance.month, self.date_naissance.day)
                )
            )
            return age < 18
        return False

    @property
    def age(self):
        if not self.date_naissance:
            return 17 if self.est_mineur_force else 20
        today = date.today()
        return (
            today.year
            - self.date_naissance.year
            - (
                (today.month, today.day)
                < (self.date_naissance.month, self.date_naissance.day)
            )
        )

    @property
    def full_name(self):
        name = self.user.get_full_name().strip()
        return name if name else self.user.username

    def __str__(self):
        return f"{self.full_name} ({self.get_role_display()})"


class Hackathon(models.Model):
    STATUT_CHOICES = [
        ("brouillon", "Brouillon"),
        ("ouvert", "Inscriptions ouvertes"),
        ("en_cours", "En cours"),
        ("termine", "Terminé"),
    ]

    titre = models.CharField(max_length=200)
    theme = models.CharField(max_length=200)
    description = models.TextField()
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField()
    date_limite_inscription = models.DateTimeField()
    lieu = models.CharField(max_length=200, default="Campus ESMIA Innovation")
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default="ouvert")
    taille_equipe_min = models.PositiveIntegerField(default=2)
    taille_equipe_max = models.PositiveIntegerField(default=4)
    capacite_max = models.PositiveIntegerField(default=60)
    regles = models.TextField(blank=True)
    criteres_evaluation = models.TextField(blank=True)
    infos_pratiques = models.TextField(
        "Infos pratiques (Wi-Fi, repos, commodités)",
        blank=True,
        default="Wi-Fi dédié ESMIA-HACK, salle de repos équipée, fontaines à eau et douches disponibles au RDC.",
    )
    budget_repas_par_personne = models.PositiveIntegerField(
        "Coût repas estimé / participant (Ar)", default=25000
    )
    budget_logistique_fixe = models.PositiveIntegerField(
        "Budget logistique & prix fixe (Ar)", default=450000
    )
    autorisation_parentale_requise = models.BooleanField(
        "Autorisation parentale requise pour les mineurs", default=True
    )
    ctf_actif = models.BooleanField("Inclut une compétition CTF", default=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="hackathons_crees"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_debut"]

    def __str__(self):
        return self.titre

    @property
    def nb_participants(self):
        return self.participants.count()

    @property
    def nb_participants_valides(self):
        return self.participants.filter(equipe__statut_inscription="validee").count()

    @property
    def nb_equipes(self):
        return self.equipes.count()

    @property
    def nb_equipes_validees(self):
        return self.equipes.filter(statut_inscription="validee").count()

    @property
    def budget_repas_estime(self):
        repas_total = sum(r.cout_unitaire for r in self.repas.all())
        if repas_total > 0:
            return self.nb_participants * repas_total
        return self.nb_participants * self.budget_repas_par_personne

    @property
    def budget_total_estime(self):
        return self.budget_logistique_fixe + self.budget_repas_estime

    @property
    def places_restantes(self):
        return max(0, self.capacite_max - self.nb_participants)

    @property
    def taux_remplissage(self):
        if self.capacite_max == 0:
            return 0
        return min(100, int((self.nb_participants / self.capacite_max) * 100))


class ProgrammeItem(models.Model):
    hackathon = models.ForeignKey(
        Hackathon, on_delete=models.CASCADE, related_name="programme"
    )
    jour = models.CharField(max_length=80, default="Jour 1")
    heure_debut = models.CharField(max_length=20)
    heure_fin = models.CharField(max_length=20, blank=True)
    titre = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    lieu = models.CharField(max_length=120, blank=True)
    ordre = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["ordre", "heure_debut"]

    def __str__(self):
        return f"{self.jour} {self.heure_debut} — {self.titre}"


class Equipe(models.Model):
    STATUT_CHOICES = [
        ("en_attente", "En attente de validation"),
        ("validee", "Inscription validée"),
        ("refusee", "Refusée / Incomplète"),
    ]

    hackathon = models.ForeignKey(
        Hackathon, on_delete=models.CASCADE, related_name="equipes"
    )
    nom = models.CharField(max_length=120)
    projet_titre = models.CharField(max_length=200, blank=True)
    code_invitation = models.CharField(
        max_length=20, default=generate_team_code, unique=True
    )
    chef_equipe = models.ForeignKey(
        Profile, on_delete=models.CASCADE, related_name="equipes_dirigees"
    )
    statut_inscription = models.CharField(
        max_length=20, choices=STATUT_CHOICES, default="en_attente"
    )
    commentaire_organisateur = models.TextField(blank=True)
    date_inscription = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("hackathon", "nom")
        ordering = ["-date_inscription"]

    def __str__(self):
        return f"{self.nom} ({self.hackathon.titre})"

    @property
    def score_ctf(self):
        return sum(
            s.points_gagnes for s in self.soumissions_ctf.filter(est_valide=True)
        )

    @property
    def nb_epreuves_resolues(self):
        return self.soumissions_ctf.filter(est_valide=True).count()


class ParticipantHackathon(models.Model):
    AUTH_STATUT_CHOICES = [
        ("non_requise", "Non requise (majeur)"),
        ("a_telecharger", "À télécharger & signer"),
        ("generee", "Générée — En attente signature"),
        ("signee_recue", "Signée & remise"),
    ]

    hackathon = models.ForeignKey(
        Hackathon, on_delete=models.CASCADE, related_name="participants"
    )
    equipe = models.ForeignKey(Equipe, on_delete=models.CASCADE, related_name="membres")
    etudiant = models.ForeignKey(
        Profile, on_delete=models.CASCADE, related_name="participations"
    )
    role_equipe = models.CharField(max_length=80, default="Membre")
    autorisation_statut = models.CharField(
        max_length=20, choices=AUTH_STATUT_CHOICES, default="non_requise"
    )
    date_inscription = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("hackathon", "etudiant")
        ordering = ["equipe__nom", "etudiant__user__last_name"]

    def save(self, *args, **kwargs):
        if not self.pk:
            if (
                self.hackathon.autorisation_parentale_requise
                and self.etudiant.est_mineur
            ):
                self.autorisation_statut = "a_telecharger"
            else:
                self.autorisation_statut = "non_requise"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.etudiant.full_name} — {self.equipe.nom}"


class SessionAppel(models.Model):
    hackathon = models.ForeignKey(
        Hackathon, on_delete=models.CASCADE, related_name="sessions_appel"
    )
    titre = models.CharField(max_length=150)
    date_heure = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ["-date_heure"]

    def __str__(self):
        return f"{self.titre} ({self.hackathon.titre})"

    @property
    def nb_presents(self):
        return self.presences.filter(statut="present").count()

    @property
    def nb_absents(self):
        return self.presences.filter(statut="absent").count()

    @property
    def nb_retards(self):
        return self.presences.filter(statut="retard").count()


class Presence(models.Model):
    STATUT_CHOICES = [
        ("present", "Présent(e)"),
        ("absent", "Absent(e)"),
        ("retard", "En retard"),
    ]

    session = models.ForeignKey(
        SessionAppel, on_delete=models.CASCADE, related_name="presences"
    )
    participant = models.ForeignKey(
        ParticipantHackathon, on_delete=models.CASCADE, related_name="presences"
    )
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default="present")
    remarque = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ("session", "participant")

    def __str__(self):
        return f"{self.participant.etudiant.full_name}: {self.get_statut_display()}"


class RepasPlanifie(models.Model):
    TYPE_CHOICES = [
        ("petit_dejeuner", "Petit-déjeuner"),
        ("dejeuner", "Déjeuner"),
        ("diner", "Dîner"),
        ("collation", "Collation / Pause café"),
    ]

    hackathon = models.ForeignKey(
        Hackathon, on_delete=models.CASCADE, related_name="repas"
    )
    type_repas = models.CharField(
        max_length=30, choices=TYPE_CHOICES, default="dejeuner"
    )
    titre = models.CharField(max_length=160)
    date_heure = models.DateTimeField()
    menu_details = models.TextField(blank=True)
    cout_unitaire = models.PositiveIntegerField("Coût unitaire (Ar)", default=8000)

    class Meta:
        ordering = ["date_heure"]

    def __str__(self):
        return f"{self.titre} — {self.hackathon.titre}"

    @property
    def portions_necessaires(self):
        return self.hackathon.nb_participants

    @property
    def cout_total_estime(self):
        return self.portions_necessaires * self.cout_unitaire

    @property
    def nb_servis(self):
        return self.attributions.filter(servi=True).count()


class AttributionRepas(models.Model):
    repas = models.ForeignKey(
        RepasPlanifie, on_delete=models.CASCADE, related_name="attributions"
    )
    participant = models.ForeignKey(
        ParticipantHackathon, on_delete=models.CASCADE, related_name="repas_recus"
    )
    servi = models.BooleanField(default=False)
    servi_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("repas", "participant")


class EpreuveCTF(models.Model):
    CATEGORIE_CHOICES = [
        ("Web", "Web"),
        ("Crypto", "Cryptographie"),
        ("Forensics", "Forensics"),
        ("OSINT", "OSINT"),
        ("Réseau", "Réseau"),
        ("Logique", "Logique / Algo"),
    ]
    DIFFICULTE_CHOICES = [
        ("Facile", "Facile"),
        ("Moyen", "Moyen"),
        ("Difficile", "Difficile"),
    ]

    hackathon = models.ForeignKey(
        Hackathon, on_delete=models.CASCADE, related_name="epreuves_ctf"
    )
    titre = models.CharField(max_length=150)
    categorie = models.CharField(
        max_length=30, choices=CATEGORIE_CHOICES, default="Web"
    )
    difficulte = models.CharField(
        max_length=20, choices=DIFFICULTE_CHOICES, default="Facile"
    )
    points = models.PositiveIntegerField(default=100)
    enonce = models.TextField()
    indice = models.CharField(max_length=255, blank=True)
    flag_secret = models.CharField(max_length=150, help_text="Ex: ESMIA{flag_exemple}")
    est_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["points", "titre"]

    def __str__(self):
        return f"[{self.categorie}] {self.titre} ({self.points} pts)"


class SoumissionCTF(models.Model):
    epreuve = models.ForeignKey(
        EpreuveCTF, on_delete=models.CASCADE, related_name="soumissions"
    )
    equipe = models.ForeignKey(
        Equipe, on_delete=models.CASCADE, related_name="soumissions_ctf"
    )
    soumis_par = models.ForeignKey(Profile, on_delete=models.CASCADE)
    flag_soumis = models.CharField(max_length=150)
    est_valide = models.BooleanField(default=False)
    points_gagnes = models.PositiveIntegerField(default=0)
    soumis_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-soumis_at"]


class Notification(models.Model):
    TYPE_CHOICES = [
        ("nouvel_evenement", "Nouvel événement"),
        ("inscription", "Inscription & Équipe"),
        ("ctf", "Compétition CTF"),
        ("repas", "Restauration"),
        ("autorisation", "Autorisation parentale"),
        ("info", "Information"),
    ]

    destinataire = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="notifications"
    )
    hackathon = models.ForeignKey(
        Hackathon, on_delete=models.CASCADE, null=True, blank=True
    )
    type_notif = models.CharField(max_length=30, choices=TYPE_CHOICES, default="info")
    titre = models.CharField(max_length=180)
    message = models.TextField()
    lien = models.CharField(max_length=200, blank=True)
    lue = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.destinataire.username}: {self.titre}"
