from io import BytesIO
from reportlab.lib.pagesizes import A4 #type: ignore
from reportlab.pdfgen import canvas #type: ignore
import textwrap



def generate_report_pdf(report, report_type='player'):
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    margin_x = 50
    y = height - 60
    line_height = 16
    wrap_chars = 100

    p.setTitle(f"{report_type.capitalize()} Report")

    # Header
    p.setFont("Helvetica-Bold", 18)
    title = report.report_title
    p.drawString(margin_x, y, f"{title}'s {report_type.capitalize()} Report")
    y -= 30

    # Define content sections dynamically
    if report_type == 'player':
        sections = [
            {"label": "Field Goal Percentage", "content": f"{report.field_goal_percentage}%"},
            {"label": "Rebounds", "content": str(report.rebounds)},
            {"label": "Assists", "content": str(report.assists)},
            {"label": "Steals and Blocks", "content": str(report.steals_and_blocks)},
            {"label": "Projection", "content": report.projection},
            {"label": "Overview", "content": report.overview},
            {"label": "Strengths", "content": report.strengths},
            {"label": "Weaknesses", "content": report.weaknesses},
        ]
    elif report_type == 'team':
        sections = [
            {"label": "Team Name", "content": str(report.team_name)},
            {"label": "Overview", "content": report.overview},
            {"label": "Strengths", "content": report.strengths},
            {"label": "Weaknesses", "content": report.weaknesses},
            {"label": "Key Players", "content": report.key_players},
            {"label": "Tendencies", "content": report.tendencies},
        ]
    else:
        raise ValueError("Invalid report_type. Use 'player' or 'team'.")

    # Utility to draw wrapped text
    def draw_wrapped_text(label, content, y):
        nonlocal p

        p.setFont("Helvetica-Bold", 12)
        if y < 60:
            p.showPage()
            y = height - 50
        p.drawString(margin_x, y, f"{label}:")
        y -= line_height

        # List
        if isinstance(content, list):
            p.setFont("Helvetica", 11)
            for item in content:
                lines = textwrap.wrap(f"- {item}", width=wrap_chars)
                for line in lines:
                    if y < 60:
                        p.showPage()
                        y = height - 50
                        p.setFont("Helvetica", 11)
                    p.drawString(margin_x + 15, y, line)
                    y -= line_height
        else:
            # Text
            p.setFont("Helvetica", 11)
            lines = textwrap.wrap(content, width=wrap_chars)
            for line in lines:
                if y < 60:
                    p.showPage()
                    y = height - 50
                    p.setFont("Helvetica", 11)
                p.drawString(margin_x + 10, y, line)
                y -= line_height

        y -= 10
        return y

    # Loop through sections
    for section in sections:
        y = draw_wrapped_text(section["label"], section["content"], y)

    p.save()
    buffer.seek(0)
    return buffer


