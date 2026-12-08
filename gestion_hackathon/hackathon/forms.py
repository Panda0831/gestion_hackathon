from django import forms
from django.contrib.auth.models import User

from .models import (
    EpreuveCTF,
    Equipe,
    Hackathon,
    Profile,
    ProgrammeItem,
    RepasPlanifie,
    SessionAppel,
)


class RegisterForm(forms.Form):
    first_name = forms.CharField(label="Prénom", max_length=100)
    last_name = forms.CharField(label="Nom", max_length=100)
    username = forms.CharField(label="Nom d'utilisateur", max_length=80)
    email = forms.EmailField(label="Adresse e-mail")
    password = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)
    password2 = forms.CharField(
        label="Confirmer le mot de passe", widget=forms.PasswordInput
    )
    nie = forms.CharField(label="NIE étudiant (ex: SE20240134)", max_length=30)
    parcours = forms.CharField(label="Parcours", max_length=50, initial="SIO")
    niveau = forms.ChoiceField(
        label="Niveau", choices=Profile.NIVEAU_CHOICES, initial="L3"
    )
    date_naissance = forms.DateField(
        label="Date de naissance", required=False
    )
    est_mineur_force = forms.BooleanField(
        label="Je suis mineur(e) (< 18 ans)", required=False
    )
    regime_alimentaire = forms.ChoiceField(
        label="Régime alimentaire", choices=Profile.REGIME_CHOICES, initial="Standard"
    )
    telephone = forms.CharField(label="Téléphone", max_length=30, required=False)
    nom_tuteur = forms.CharField(
        label="Nom du parent / tuteur (si mineur)", max_length=120, required=False
    )
    telephone_tuteur = forms.CharField(
        label="Téléphone du tuteur", max_length=30, required=False
    )

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Ce nom d'utilisateur est déjà utilisé.")
        return username

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        password2 = cleaned.get("password2")
        if password and password2 and password != password2:
            self.add_error("password2", "Les deux mots de passe ne correspondent pas.")
        return cleaned


class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(label="Prénom", max_length=100)
    last_name = forms.CharField(label="Nom", max_length=100)
    email = forms.EmailField(label="E-mail")

    class Meta:
        model = Profile
        fields = [
            "nie",
            "parcours",
            "niveau",
            "date_naissance",
            "est_mineur_force",
            "telephone",
            "regime_alimentaire",
            "nom_tuteur",
            "telephone_tuteur",
        ]


class HackathonForm(forms.ModelForm):
    class Meta:
        model = Hackathon
        fields = [
            "titre",
            "theme",
            "description",
            "date_debut",
            "date_fin",
            "date_limite_inscription",
            "lieu",
            "statut",
            "taille_equipe_min",
            "taille_equipe_max",
            "capacite_max",
            "regles",
            "criteres_evaluation",
            "infos_pratiques",
            "budget_repas_par_personne",
            "budget_logistique_fixe",
            "autorisation_parentale_requise",
            "ctf_actif",
        ]
        widgets = {
            "date_debut": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "date_fin": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "date_limite_inscription": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "description": forms.Textarea(attrs={"rows": 3}),
            "regles": forms.Textarea(attrs={"rows": 3}),
            "criteres_evaluation": forms.Textarea(attrs={"rows": 3}),
            "infos_pratiques": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ("date_debut", "date_fin", "date_limite_inscription"):
            self.fields[field_name].input_formats = [
                "%Y-%m-%dT%H:%M",
                "%Y-%m-%d %H:%M:%S",
            ]


class ProgrammeItemForm(forms.ModelForm):
    class Meta:
        model = ProgrammeItem
        fields = [
            "jour",
            "heure_debut",
            "heure_fin",
            "titre",
            "lieu",
            "description",
            "ordre",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2}),
        }


class EquipeCreateForm(forms.ModelForm):
    role_equipe = forms.CharField(
        label="Votre rôle dans l’équipe", max_length=80, initial="Chef d'équipe"
    )

    class Meta:
        model = Equipe
        fields = ["nom", "projet_titre"]
        labels = {
            "nom": "Nom de l'équipe",
            "projet_titre": "Idée / Titre du projet (optionnel)",
        }


class EquipeJoinForm(forms.Form):
    code_invitation = forms.CharField(
        label="Code d'invitation de l'équipe",
        max_length=20,
        help_text="Ex: ESMIA-1234",
    )
    role_equipe = forms.CharField(
        label="Votre rôle dans l’équipe", max_length=80, initial="Développeur"
    )


class AddMemberDirectForm(forms.Form):
    equipe_id = forms.IntegerField(widget=forms.HiddenInput)
    nie_ou_username = forms.CharField(
        label="NIE ou nom d'utilisateur du coéquipier",
        max_length=80,
        help_text="Ex: SE20240134 ou ryan",
    )
    role_equipe = forms.CharField(
        label="Rôle dans l’équipe", max_length=80, initial="Membre"
    )


class EpreuveCTFForm(forms.ModelForm):
    class Meta:
        model = EpreuveCTF
        fields = [
            "titre",
            "categorie",
            "difficulte",
            "points",
            "enonce",
            "indice",
            "flag_secret",
            "est_active",
        ]
        widgets = {
            "enonce": forms.Textarea(attrs={"rows": 3}),
        }


class SoumissionFlagForm(forms.Form):
    flag = forms.CharField(
        label="Flag",
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "ESMIA{...}"}),
    )


class RepasForm(forms.ModelForm):
    class Meta:
        model = RepasPlanifie
        fields = ["type_repas", "titre", "date_heure", "cout_unitaire", "menu_details"]
        widgets = {
            "date_heure": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "menu_details": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["date_heure"].input_formats = [
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%d %H:%M:%S",
        ]


class SessionAppelForm(forms.ModelForm):
    class Meta:
        model = SessionAppel
        fields = ["titre", "date_heure"]
        widgets = {
            "date_heure": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["date_heure"].input_formats = [
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%d %H:%M:%S",
        ]
