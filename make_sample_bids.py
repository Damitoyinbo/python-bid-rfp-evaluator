"""
Generates 3 synthetic bid proposal PDFs for the sample procurement:
"Supply & Installation of Solar-Powered Irrigation Pumps — RAAMP Project, Kebbi State"

These are SAMPLE/SYNTHETIC inputs used to demonstrate evaluator.py. They mirror the
same sample procurement used in the QCBS Excel workbook project, for a consistent
portfolio narrative.
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

styles = getSampleStyleSheet()
h1 = ParagraphStyle('h1', parent=styles['Heading1'], textColor=colors.HexColor('#1F3864'))
h2 = ParagraphStyle('h2', parent=styles['Heading2'], textColor=colors.HexColor('#1F3864'), fontSize=12)
body = styles['BodyText']

BIDS = {
    "Sahel_Solar_Systems_Ltd_Bid.pdf": {
        "vendor": "Sahel Solar Systems Ltd",
        "experience": "Sahel Solar Systems Ltd has completed 11 solar-powered irrigation installations across "
                       "Northern Nigeria in the past 6 years, including 2 World Bank-financed contracts under the "
                       "FADAMA III programme. The firm has direct experience with borehole-fed pumping systems "
                       "similar in scale to this RAAMP requirement.",
        "methodology": "We propose a phased installation approach: site survey and hydrogeological assessment "
                        "(Week 1-2), procurement and delivery of solar arrays and submersible pumps (Week 3-6), "
                        "installation and commissioning (Week 7-10), and a 6-month post-installation maintenance "
                        "warranty with quarterly site visits.",
        "personnel": "Team includes 1 Registered Engineer (COREN, 9 years solar/water experience), 2 Solar "
                      "Installation Technicians (certified), and 1 Community Liaison Officer for stakeholder "
                      "engagement with local farmer cooperatives.",
        "knowledge_transfer": "Proposes a 3-day training workshop for 6 local government water officials on system "
                               "operation and basic maintenance.",
        "national_participation": "85% of installation labor to be sourced locally from Kebbi State; steel "
                                    "mounting structures fabricated by a Kebbi-based workshop.",
        "financial": "NGN 58,500,000 (inclusive of 2-year parts warranty)",
    },
    "AquaTech_Engineering_Nigeria_Bid.pdf": {
        "vendor": "AquaTech Engineering Nigeria",
        "experience": "AquaTech Engineering Nigeria has 4 years operating history with 5 completed water-supply "
                       "equipment contracts, primarily private-sector agricultural clients. This would be the "
                       "firm's second World Bank-financed public sector contract.",
        "methodology": "Standard turnkey delivery: equipment procurement and delivery within 4 weeks of award, "
                        "installation within 3 weeks thereafter, and a 1-year standard manufacturer warranty. "
                        "Commissioning tests to be conducted with LGA water department representatives present.",
        "personnel": "Team includes 1 Mechanical Engineer (5 years experience) and 2 field technicians.",
        "knowledge_transfer": "Operating manual to be provided in English and Hausa; no structured training "
                               "workshop proposed.",
        "national_participation": "60% local labor sourcing; solar panels and pumps imported, locally assembled.",
        "financial": "NGN 52,000,000",
    },
    "Delta_Water_Power_Ltd_Bid.pdf": {
        "vendor": "Delta Water & Power Ltd",
        "experience": "Delta Water & Power Ltd has 9 years of experience and has delivered 18 solar and hybrid "
                       "water infrastructure contracts nationally, including 4 World Bank-financed contracts under "
                       "TRIMING and FADAMA, two of which involved multi-state rollouts comparable to RAAMP's scale.",
        "methodology": "Comprehensive approach including independent hydrogeological survey, solar yield "
                        "modeling calibrated to Kebbi's irradiance data, phased procurement with quality "
                        "certification at point of manufacture, installation with third-party commissioning audit, "
                        "and a 3-year full-system warranty with an agreed spare-parts stocking plan at the LGA "
                        "level to minimize future downtime.",
        "personnel": "Team includes 1 Senior Registered Engineer (COREN, 14 years), 1 Solar Systems Specialist "
                      "(certified NABCEP-equivalent), 3 Installation Technicians, and 1 M&E Officer for post-"
                      "installation performance tracking against contracted output benchmarks.",
        "knowledge_transfer": "Proposes a structured 5-day training-of-trainers programme for LGA water officials, "
                               "plus a printed and video-based maintenance guide in English, Hausa, and Fulfulde.",
        "national_participation": "90% local labor sourcing; establishing a local spare-parts depot in Kebbi "
                                    "State staffed by 2 newly trained local technicians.",
        "financial": "NGN 68,000,000 (inclusive of 3-year full-system warranty and local spares depot)",
    },
}

SECTION_MAP = [
    ("1. Specific Experience Relevant to the Assignment", "experience"),
    ("2. Proposed Methodology and Work Plan", "methodology"),
    ("3. Key Personnel Qualifications", "personnel"),
    ("4. Approach to Knowledge Transfer", "knowledge_transfer"),
    ("5. Participation by Nationals / Local Content", "national_participation"),
    ("6. Financial Proposal", "financial"),
]

for fname, d in BIDS.items():
    doc = SimpleDocTemplate(fname, pagesize=A4,
                             leftMargin=2*cm, rightMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    story = [
        Paragraph("Technical & Financial Proposal", h1),
        Paragraph("Supply &amp; Installation of Solar-Powered Irrigation Pumps &mdash; RAAMP Project, Kebbi State", body),
        Paragraph(f"<b>Bidder:</b> {d['vendor']}", body),
        Spacer(1, 0.6*cm),
    ]
    for title, key in SECTION_MAP:
        story.append(Paragraph(title, h2))
        story.append(Paragraph(d[key], body))
        story.append(Spacer(1, 0.4*cm))
    doc.build(story)
    print("wrote", fname)
