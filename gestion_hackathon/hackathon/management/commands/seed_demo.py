"""Jeu de données de démonstration pour le prototype ESMIA HackHub.

Usage :
    python manage.py seed_demo

Le script est idempotent : le relancer ne crée pas de doublons.
"""
from datetime import datetime, time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from hackathon.models import (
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

PASSWORD = "esmia2026"


class Command(BaseCommand):
    help = "Crée les comptes, hackathons et données de démonstration."

    def handle(self, *args, **options):
        now = timezone.localtime()
        tz = timezone.get_current_timezone()

        def at(days, hour=8, minute=0):
            day = timezone.localdate() + timedelta(days=days)
            return timezone.make_aware(
                datetime.combine(day, time(hour, minute)), tz
            )

        # ------------------------------------------------------------------
        # Comptes
        # ------------------------------------------------------------------
        users_data = [
            {
                "username": "tojo",
                "first_name": "Tojo Harimamy",
                "last_name": "RANDRIAPARAZATO",
                "email": "tojo@esmia-innovation.mg",
                "role": "organizer",
                "nie": "STAFF-SIO-01",
                "niveau": "Staff",
                "date_naissance": datetime(1985, 4, 12),
                "telephone": "034 00 000 01",
                "is_staff": True,
                "is_superuser": True,
            },
            {
                "username": "lauren",
                "first_name": "Oelatina Francia Lauren",
                "last_name": "ANDRIAMASINORO",
                "email": "lauren@esmia-innovation.mg",
                "role": "student",
                "nie": "SE20240301",
                "niveau": "L3",
                "date_naissance": datetime(2004, 9, 21),
                "telephone": "034 11 111 11",
                "regime_alimentaire": "Standard",
            },
            {
                "username": "kanto",
                "first_name": "Kanto",
                "last_name": "RAKOTOMALALA",
                "email": "kanto@esmia-innovation.mg",
                "role": "student",
                "nie": "SE20240112",
                "niveau": "L2",
                "date_naissance": datetime(2009, 5, 12),
                "est_mineur_force": True,
                "telephone": "034 22 222 22",
                "regime_alimentaire": "Sans porc",
                "nom_tuteur": "Mme RAKOTOMALALA Voahangy",
                "telephone_tuteur": "033 22 222 22",
            },
            {
                "username": "ryan",
                "first_name": "Avotra Ryan",
                "last_name": "RAMAROSON RAKOTONIRAINY",
                "email": "ryan@esmia-innovation.mg",
                "role": "student",
                "nie": "SE20240134",
                "niveau": "L3",
                "date_naissance": datetime(2003, 2, 8),
                "telephone": "034 33 333 33",
                "regime_alimentaire": "Standard",
            },
            {
                "username": "mullane",
                "first_name": "Diavolantsoa Mullane",
                "last_name": "RAKOTOMALALA",
                "email": "mullane@esmia-innovation.mg",
                "role": "student",
                "nie": "SE20240029",
                "niveau": "L2",
                "date_naissance": datetime(2004, 12, 2),
                "telephone": "034 44 444 44",
                "regime_alimentaire": "Végétarien",
            },
            {
                "username": "daniella",
                "first_name": "Malalatina Daniella",
                "last_name": "RANDRIANARITSIMBA",
                "email": "daniella@esmia-innovation.mg",
                "role": "student",
                "nie": "SE20240313",
                "niveau": "L3",
                "date_naissance": datetime(2003, 7, 30),
                "telephone": "034 55 555 55",
                "regime_alimentaire": "Halal",
            },
            {
                "username": "fanamby",
                "first_name": "Fanamby Manjaka",
                "last_name": "RAFANOMEZANTSOA",
                "email": "fanamby@esmia-innovation.mg",
                "role": "student",
                "nie": "SE20240215",
                "niveau": "L3",
                "date_naissance": datetime(2004, 3, 14),
                "telephone": "034 66 666 66",
                "regime_alimentaire": "Standard",
            },
        ]

        profiles = {}
        for data in users_data:
            user, created = User.objects.get_or_create(
                username=data["username"],
                defaults={
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "email": data["email"],
                    "is_staff": data.get("is_staff", False),
                    "is_superuser": data.get("is_superuser", False),
                },
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
            else:
                changed = False
                for field in ("first_name", "last_name", "email"):
                    if getattr(user, field) != data[field]:
                        setattr(user, field, data[field])
                        changed = True
                if data.get("is_staff") and not user.is_staff:
                    user.is_staff = True
                    changed = True
                if data.get("is_superuser") and not user.is_superuser:
                    user.is_superuser = True
                    changed = True
                if changed:
                    user.save()

            profile, _ = Profile.objects.get_or_create(
                user=user,
                defaults={
                    "role": data["role"],
                    "nie": data["nie"],
                    "parcours": "SIO",
                    "niveau": data.get("niveau", "L3"),
                    "date_naissance": data.get("date_naissance"),
                    "est_mineur_force": data.get("est_mineur_force", False),
                    "telephone": data.get("telephone", ""),
                    "regime_alimentaire": data.get("regime_alimentaire", "Standard"),
                    "nom_tuteur": data.get("nom_tuteur", ""),
                    "telephone_tuteur": data.get("telephone_tuteur", ""),
                },
            )
            # On met à jour les champs utiles même si le profil existait déjà.
            profile.role = data["role"]
            profile.nie = data["nie"]
            profile.niveau = data.get("niveau", "L3")
            profile.date_naissance = data.get("date_naissance")
            profile.est_mineur_force = data.get("est_mineur_force", False)
            profile.telephone = data.get("telephone", "")
            profile.regime_alimentaire = data.get("regime_alimentaire", "Standard")
            profile.nom_tuteur = data.get("nom_tuteur", "")
            profile.telephone_tuteur = data.get("telephone_tuteur", "")
            profile.save()
            profiles[data["username"]] = profile

        tojo = profiles["tojo"]

        # ------------------------------------------------------------------
        # Hackathon 1 — événement principal (ouvert)
        # ------------------------------------------------------------------
        h1, _ = Hackathon.objects.get_or_create(
            titre="Hackathon Interne ESMIA 2026 — IA & Impact Social",
            defaults={
                "theme": "L'intelligence artificielle au service de l'éducation à Madagascar",
                "description": (
                    "Trois jours pour concevoir, prototyper et présenter une solution "
                    "numérique qui améliore concrètement la vie étudiante ou l'accès au "
                    "savoir. Les équipes travaillent en autonomie, encadrées par les "
                    "enseignants du parcours SIO, et défendent leur projet devant un jury."
                ),
                "date_debut": at(14, 8),
                "date_fin": at(16, 18),
                "date_limite_inscription": at(9, 23, 59),
                "statut": "ouvert",
                "capacite_max": 60,
                "taille_equipe_min": 2,
                "taille_equipe_max": 4,
                "regles": (
                    "Chaque équipe doit être composée de 2 à 4 étudiants inscrits au "
                    "parcours SIO. Le code source et la présentation doivent être "
                    "originaux. Les mineurs doivent remettre une autorisation parentale "
                    "signée avant le début de l'événement."
                ),
                "criteres_evaluation": (
                    "Pertinence du problème (25 %), qualité de la solution (30 %), "
                    "démonstration technique (25 %), présentation et impact (20 %)."
                ),
                "infos_pratiques": (
                    "Wi-Fi dédié ESMIA-HACK, salle de repos équipée, fontaines à eau et "
                    "douches disponibles au RDC. Repas servis sur place."
                ),
                "budget_repas_par_personne": 25000,
                "budget_logistique_fixe": 450000,
                "created_by": tojo.user,
            },
        )

        # ------------------------------------------------------------------
        # Hackathon 2 — nuit du CTF (ouvert)
        # ------------------------------------------------------------------
        h2, _ = Hackathon.objects.get_or_create(
            titre="CTF SIO — La Nuit du Flag",
            defaults={
                "theme": "Sécurité offensive et défensive : capturez les flags",
                "description": (
                    "Une soirée de compétition CTF par équipes : web, cryptographie, "
                    "forensics et réseau. Des épreuves progressives pour débuter comme "
                    "pour se dépasser, avec un classement en temps réel."
                ),
                "date_debut": at(3, 18),
                "date_fin": at(4, 2),
                "date_limite_inscription": at(2, 23, 59),
                "statut": "ouvert",
                "capacite_max": 40,
                "taille_equipe_min": 1,
                "taille_equipe_max": 4,
                "ctf_actif": True,
                "autorisation_parentale_requise": False,
                "budget_repas_par_personne": 15000,
                "budget_logistique_fixe": 200000,
                "regles": "Aucune attaque réelle contre l'infrastructure de l'école. Le fair-play est obligatoire.",
                "criteres_evaluation": "Nombre de flags valides et rapidité de résolution.",
                "created_by": tojo.user,
            },
        )

        # ------------------------------------------------------------------
        # Hackathon 3 — édition passée (terminée)
        # ------------------------------------------------------------------
        h3, _ = Hackathon.objects.get_or_create(
            titre="Hackathon ESMIA 2025 — Climat & Data",
            defaults={
                "theme": "Exploiter les données pour agir face au changement climatique",
                "description": "Édition précédente du hackathon interne, désormais terminée.",
                "date_debut": at(-120, 8),
                "date_fin": at(-118, 18),
                "date_limite_inscription": at(-125, 23, 59),
                "statut": "termine",
                "capacite_max": 40,
                "created_by": tojo.user,
            },
        )

        # ------------------------------------------------------------------
        # Programme du hackathon 1
        # ------------------------------------------------------------------
        programme_h1 = [
            ("Jour 1", "08:00", "09:00", "Accueil et petit-déjeuner", "Hall principal", 1),
            ("Jour 1", "09:00", "10:00", "Cérémonie d'ouverture & présentation du thème", "Amphi A", 2),
            ("Jour 1", "10:00", "18:00", "Ateliers, idéation et développement", "Salles SIO", 3),
            ("Jour 1", "19:00", "21:00", "Dîner et travail en équipe", "Cafétéria", 4),
            ("Jour 2", "08:00", "10:00", "Pitching devant le jury", "Amphi A", 5),
            ("Jour 2", "10:00", "11:00", "Délibération & remise des prix", "Amphi A", 6),
        ]
        for jour, debut, fin, titre, lieu, ordre in programme_h1:
            ProgrammeItem.objects.get_or_create(
                hackathon=h1,
                titre=titre,
                defaults={
                    "jour": jour,
                    "heure_debut": debut,
                    "heure_fin": fin,
                    "lieu": lieu,
                    "ordre": ordre,
                },
            )

        programme_h2 = [
            ("Soirée", "18:00", "18:30", "Briefing et règles du CTF", "Labo réseau", 1),
            ("Soirée", "18:30", "23:30", "Résolution des épreuves", "Labo réseau", 2),
            ("Soirée", "23:30", "00:00", "Débriefing et classement final", "Labo réseau", 3),
        ]
        for jour, debut, fin, titre, lieu, ordre in programme_h2:
            ProgrammeItem.objects.get_or_create(
                hackathon=h2,
                titre=titre,
                defaults={
                    "jour": jour,
                    "heure_debut": debut,
                    "heure_fin": fin,
                    "lieu": lieu,
                    "ordre": ordre,
                },
            )

        # ------------------------------------------------------------------
        # Repas du hackathon 1
        # ------------------------------------------------------------------
        repas_h1 = [
            ("petit_dejeuner", "Petit-déjeuner du Jour 1", at(14, 7, 30), "Café, pain, fruits", 6000),
            ("dejeuner", "Déjeuner du Jour 1", at(14, 12), "Riz, poulet, légumes", 15000),
            ("diner", "Dîner du Jour 1", at(14, 19), "Riz, poisson, légumes", 12000),
            ("collation", "Pause café", at(15, 15), "Boissons et viennoiseries", 5000),
        ]
        for type_repas, titre, date_heure, menu, cout in repas_h1:
            RepasPlanifie.objects.get_or_create(
                hackathon=h1,
                titre=titre,
                defaults={
                    "type_repas": type_repas,
                    "date_heure": date_heure,
                    "menu_details": menu,
                    "cout_unitaire": cout,
                },
            )

        # ------------------------------------------------------------------
        # Épreuves CTF
        # ------------------------------------------------------------------
        epreuves_h1 = [
            ("Bienvenue au CTF", "Web", "Facile", 50,
             "Un flag est caché dans le code source de la page d'accueil. Saurez-vous le retrouver ?",
             "Inspectez le HTML, pas seulement ce qui s'affiche.", "ESMIA{welcome_2026}"),
            ("Le message caché", "Forensics", "Moyen", 100,
             "Une image contient des métadonnées bien bavardes. Analysez-la.",
             "Les métadonnées EXIF sont vos amies.", "ESMIA{metadata_esmia}"),
            ("Chiffrement classique", "Crypto", "Facile", 75,
             "Ce message a été décalé de 13 lettres : ESMIA{pynffvp_13} ? Non… presque !",
             "César adorait les décalages.", "ESMIA{classic_13}"),
            ("Trace réseau", "Réseau", "Difficile", 200,
             "Un fichier de capture réseau contient une conversation suspecte. Retrouvez le flag.",
             "Filtrez le trafic HTTP.", "ESMIA{pcap_master}"),
        ]
        for titre, cat, diff, points, enonce, indice, flag in epreuves_h1:
            EpreuveCTF.objects.get_or_create(
                hackathon=h1,
                titre=titre,
                defaults={
                    "categorie": cat,
                    "difficulte": diff,
                    "points": points,
                    "enonce": enonce,
                    "indice": indice,
                    "flag_secret": flag,
                },
            )

        epreuves_h2 = [
            ("Porte d'entrée", "Web", "Facile", 50, "Trouvez le panneau d'administration oublié.", "robots.txt", "ESMIA{robots_txt}"),
            ("Base64 en cascade", "Crypto", "Moyen", 100, "Décodez ce message encodé plusieurs fois.", "Trois couches.", "ESMIA{layers_layers}"),
            ("Paquet perdu", "Réseau", "Moyen", 125, "Analysez le trafic pour identifier l'intrus.", "Cherchez les requêtes DNS.", "ESMIA{dns_intruder}"),
        ]
        for titre, cat, diff, points, enonce, indice, flag in epreuves_h2:
            EpreuveCTF.objects.get_or_create(
                hackathon=h2,
                titre=titre,
                defaults={
                    "categorie": cat,
                    "difficulte": diff,
                    "points": points,
                    "enonce": enonce,
                    "indice": indice,
                    "flag_secret": flag,
                },
            )

        # ------------------------------------------------------------------
        # Équipes et participants
        # ------------------------------------------------------------------
        def make_team(hackathon, nom, chef, membres, statut, projet=""):
            equipe, _ = Equipe.objects.get_or_create(
                hackathon=hackathon,
                nom=nom,
                defaults={
                    "chef_equipe": chef,
                    "statut_inscription": statut,
                    "projet_titre": projet,
                },
            )
            equipe.chef_equipe = chef
            equipe.statut_inscription = statut
            equipe.projet_titre = projet
            equipe.save()
            for index, (profil, role) in enumerate(membres):
                ParticipantHackathon.objects.get_or_create(
                    hackathon=hackathon,
                    etudiant=profil,
                    defaults={
                        "equipe": equipe,
                        "role_equipe": role,
                    },
                )
            return equipe

        team_a = make_team(
            h1,
            "Les ByteMe",
            profiles["lauren"],
            [
                (profiles["lauren"], "Cheffe d'équipe"),
                (profiles["ryan"], "Développeur"),
                (profiles["mullane"], "Designer UI/UX"),
            ],
            "validee",
            "EduMada IA — tuteur intelligent hors-ligne",
        )
        make_team(
            h1,
            "Code & Cacao",
            profiles["kanto"],
            [
                (profiles["kanto"], "Chef d'équipe"),
                (profiles["daniella"], "Développeuse"),
            ],
            "en_attente",
            "Suivi des cultures par SMS",
        )
        make_team(
            h1,
            "Data Mada",
            profiles["fanamby"],
            [(profiles["fanamby"], "Chef d'équipe")],
            "en_attente",
            "Tableau de bord des bourses",
        )
        make_team(
            h2,
            "Les ByteMe",
            profiles["lauren"],
            [
                (profiles["lauren"], "Cheffe d'équipe"),
                (profiles["ryan"], "CTF player"),
                (profiles["mullane"], "CTF player"),
            ],
            "validee",
        )
        make_team(
            h2,
            "Night Owls",
            profiles["daniella"],
            [
                (profiles["daniella"], "Cheffe d'équipe"),
                (profiles["fanamby"], "CTF player"),
            ],
            "en_attente",
        )
        make_team(
            h3,
            "Pixels & Pixels",
            profiles["lauren"],
            [
                (profiles["lauren"], "Cheffe d'équipe"),
                (profiles["ryan"], "Développeur"),
            ],
            "validee",
            "Carte interactive de la qualité de l'air",
        )

        # ------------------------------------------------------------------
        # Soumission CTF de démonstration
        # ------------------------------------------------------------------
        epreuve_bienvenue = EpreuveCTF.objects.filter(
            hackathon=h1, titre="Bienvenue au CTF"
        ).first()
        if epreuve_bienvenue:
            SoumissionCTF.objects.get_or_create(
                epreuve=epreuve_bienvenue,
                equipe=team_a,
                defaults={
                    "soumis_par": profiles["ryan"],
                    "flag_soumis": epreuve_bienvenue.flag_secret,
                    "est_valide": True,
                    "points_gagnes": epreuve_bienvenue.points,
                },
            )

        # ------------------------------------------------------------------
        # Appel de démonstration
        # ------------------------------------------------------------------
        session, created = SessionAppel.objects.get_or_create(
            hackathon=h1,
            titre="Appel — Jour 1 (08h00)",
            defaults={"date_heure": at(14, 8), "created_by": tojo.user},
        )
        if created:
            for participant in h1.participants.select_related("etudiant"):
                statut = "absent" if participant.etudiant.user.username == "kanto" else "present"
                Presence.objects.create(
                    session=session, participant=participant, statut=statut
                )

        # ------------------------------------------------------------------
        # Notifications de démonstration
        # ------------------------------------------------------------------
        def notif(username, titre, message, type_notif, hackathon, lien=""):
            Notification.objects.get_or_create(
                destinataire=profiles[username].user,
                titre=titre,
                defaults={
                    "message": message,
                    "type_notif": type_notif,
                    "hackathon": hackathon,
                    "lien": lien,
                },
            )

        notif(
            "lauren",
            "Nouvel événement : Hackathon Interne ESMIA 2026",
            "Un nouveau hackathon est ouvert aux inscriptions. Formez votre équipe avant "
            "la date limite.",
            "nouvel_evenement",
            h1,
            f"/hackathons/{h1.pk}/",
        )
        notif(
            "lauren",
            "Votre équipe « Les ByteMe » est validée",
            "Votre inscription au Hackathon Interne ESMIA 2026 est confirmée. Consultez le programme.",
            "inscription",
            h1,
            f"/hackathons/{h1.pk}/mon-equipe/",
        )
        notif(
            "kanto",
            "Autorisation parentale à fournir",
            "Vous êtes mineur(e) : téléchargez l'autorisation parentale, faites-la signer et remettez-la à l'organisation.",
            "autorisation",
            h1,
            f"/hackathons/{h1.pk}/mon-equipe/",
        )
        notif(
            "lauren",
            "La Nuit du Flag approche",
            "Le CTF SIO aura lieu dans quelques jours. Échauffez-vous sur les épreuves de la plateforme.",
            "ctf",
            h2,
            f"/hackathons/{h2.pk}/ctf/",
        )

        self.stdout.write(self.style.SUCCESS("Données de démonstration prêtes."))
        self.stdout.write(
            "Comptes : tojo / lauren / kanto / ryan / mullane / daniella / fanamby"
        )
        self.stdout.write(f"Mot de passe commun : {PASSWORD}")
