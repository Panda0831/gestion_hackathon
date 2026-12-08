from django.contrib import admin

from .models import (
    AttributionRepas,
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


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "role", "nie", "parcours", "niveau", "est_mineur")
    list_filter = ("role", "parcours", "niveau")
    search_fields = ("user__username", "user__first_name", "user__last_name", "nie")


@admin.register(Hackathon)
class HackathonAdmin(admin.ModelAdmin):
    list_display = ("titre", "statut", "date_debut", "date_fin", "lieu", "capacite_max")
    list_filter = ("statut", "ctf_actif", "autorisation_parentale_requise")
    search_fields = ("titre", "theme", "description")


@admin.register(Equipe)
class EquipeAdmin(admin.ModelAdmin):
    list_display = ("nom", "hackathon", "chef_equipe", "statut_inscription", "date_inscription")
    list_filter = ("statut_inscription", "hackathon")
    search_fields = ("nom", "code_invitation", "chef_equipe__user__username")


@admin.register(ParticipantHackathon)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ("etudiant", "equipe", "hackathon", "role_equipe", "autorisation_statut")
    list_filter = ("autorisation_statut", "hackathon")
    search_fields = ("etudiant__user__first_name", "etudiant__user__last_name", "etudiant__nie")


admin.site.register(ProgrammeItem)
admin.site.register(SessionAppel)
admin.site.register(Presence)
admin.site.register(RepasPlanifie)
admin.site.register(AttributionRepas)
admin.site.register(EpreuveCTF)
admin.site.register(SoumissionCTF)
admin.site.register(Notification)
