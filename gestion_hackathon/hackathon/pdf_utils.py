from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_parental_auth_pdf(participant):
    """Génère un PDF officiel d'autorisation parentale pré-rempli pour un participant."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=6,
        alignment=1,
    )
    subtitle_style = ParagraphStyle(
        "CustomSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#4f46e5"),
        spaceAfter=14,
        alignment=1,
    )
    section_style = ParagraphStyle(
        "SectionTitle",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=15,
        textColor=colors.HexColor("#334155"),
    )
    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#64748b"),
    )

    etudiant = participant.etudiant
    hackathon = participant.hackathon
    equipe = participant.equipe

    elements = []

    elements.append(Paragraph("ESMIA INNOVATION — PARCOURS SIO", subtitle_style))
    elements.append(Paragraph("AUTORISATION PARENTALE DE PARTICIPATION", title_style))
    elements.append(Paragraph(f"Événement : <b>{hackathon.titre}</b>", subtitle_style))
    elements.append(Spacer(1, 0.3 * cm))

    # Infos événement
    elements.append(Paragraph("1. Informations sur l'événement", section_style))
    event_data = [
        ["Événement :", hackathon.titre],
        ["Thème :", hackathon.theme],
        [
            "Dates & Horaires :",
            f"Du {hackathon.date_debut.strftime('%d/%m/%Y à %H:%M')} au {hackathon.date_fin.strftime('%d/%m/%Y à %H:%M')}",
        ],
        ["Lieu :", hackathon.lieu],
        ["Organisateur :", "M. Tojo Harimamy RANDRIAPARAZATO — Responsable SIO"],
    ]
    event_table = Table(event_data, colWidths=[4.5 * cm, 12.2 * cm])
    event_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1e293b")),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(event_table)
    elements.append(Spacer(1, 0.4 * cm))

    # Infos étudiant
    elements.append(Paragraph("2. Identification de l'étudiant(e)", section_style))
    student_data = [
        ["Nom et Prénoms :", etudiant.full_name],
        ["NIE Étudiant :", etudiant.nie or "Non renseigné"],
        ["Parcours / Niveau :", f"{etudiant.parcours} — {etudiant.niveau}"],
        [
            "Âge / Statut :",
            f"{etudiant.age} ans ({'Mineur(e)' if etudiant.est_mineur else 'Majeur(e)'})",
        ],
        ["Équipe inscrite :", f"{equipe.nom} ({equipe.code_invitation})"],
        ["Régime alimentaire :", etudiant.regime_alimentaire],
    ]
    student_table = Table(student_data, colWidths=[4.5 * cm, 12.2 * cm])
    student_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2ff")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1e293b")),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c7d2fe")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(student_table)
    elements.append(Spacer(1, 0.5 * cm))

    # Déclaration
    elements.append(
        Paragraph("3. Déclaration du parent ou tuteur légal", section_style)
    )
    tuteur_nom = etudiant.nom_tuteur or "________________________________________"
    tuteur_tel = etudiant.telephone_tuteur or "________________________"

    declaration = (
        f"Je soussigné(e), M./Mme <b>{tuteur_nom}</b>, parent ou tuteur légal de "
        f"l'étudiant(e) <b>{etudiant.full_name}</b> (NIE : <b>{etudiant.nie or '—'}</b>), "
        f"déclare l'autoriser à participer au hackathon interne <b>{hackathon.titre}</b> "
        f"organisé par l'ESMIA Innovation aux dates et horaires indiqués ci-dessus, y compris "
        f"aux épreuves techniques et à la restauration encadrée sur le campus."
    )
    elements.append(Paragraph(declaration, body_style))
    elements.append(Spacer(1, 0.3 * cm))
    elements.append(
        Paragraph(
            f"Téléphone d'urgence du parent / tuteur : <b>{tuteur_tel}</b>",
            body_style,
        )
    )
    elements.append(Spacer(1, 0.8 * cm))

    # Signatures
    sig_data = [
        [
            Paragraph(
                "<b>Fait à Antananarivo, le ____ / ____ / 2026</b><br/><br/>Signature du Parent / Tuteur :<br/><i>(Précédée de la mention « Lu et approuvé »)</i><br/><br/><br/><br/>",
                body_style,
            ),
            Paragraph(
                "<b>Visa de l'Organisation ESMIA Innovation</b><br/><br/>M. Tojo Harimamy RANDRIAPARAZATO<br/>Responsable SIO<br/><br/><br/><br/>",
                body_style,
            ),
        ]
    ]
    sig_table = Table(sig_data, colWidths=[8.35 * cm, 8.35 * cm])
    sig_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#94a3b8")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    elements.append(sig_table)
    elements.append(Spacer(1, 0.5 * cm))
    elements.append(
        Paragraph(
            "Document généré automatiquement par la plateforme Prototype Gestion Hackathon — ESMIA Innovation.",
            small_style,
        )
    )

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
