from celery import shared_task #type: ignore
import json, re, logging
from .models import PlayerReport, Player
from .utils import generate_report #type: ignore
from django.contrib.auth import get_user_model #type: ignore
User = get_user_model()

from django.core.mail import EmailMessage #type: ignore
from django.conf import settings #type: ignore
from .playerpdf import generate_report_pdf
from io import BytesIO

logger = logging.getLogger(__name__)



@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def async_generate_report(self,
                          player_name=None, 
                          video_source=None, 
                          jersey_number=None,
                          jersey_color="Unknown", 
                          height=None, 
                          gender=None, 
                          opponent_team=None,
                          is_team_report=False):
    try:
        report_text = generate_report(
            video_source=video_source,
            player_name=player_name,
            jersey_number=jersey_number,
            jersey_color=jersey_color,
            height=height,
            is_team_report=is_team_report,
            gender=gender,
            opponent_team=opponent_team
        )

        if not report_text:
            raise ValueError(f"Report generation failed for {player_name} - no report data received")

        cleaned = re.sub(r"^```(?:json)?|```$", "", report_text.strip(), flags=re.MULTILINE).strip()
        report_data = json.loads(cleaned)

        report = PlayerReport.objects.create(
            player_name=player_name,
            report_title=f"Scouting Report for {player_name}",
            overview=report_data.get("overview", ""),
            strengths=report_data.get("strengths", []),
            weaknesses=report_data.get("weaknesses", []),
            projection=report_data.get("projection", ""),
            field_goal_percentage=report_data.get("stats", {}).get("fg_percentage", 0.0),
            rebounds=report_data.get("stats", {}).get("rebounds", 0),
            assists=report_data.get("stats", {}).get("assists", 0),
            steals_and_blocks=report_data.get("stats", {}).get("steals_blocks", 0),
        )

        logger.info(f"Report created for Player: {player_name}, report_id: {report.id}")

        return {
            'status': 'COMPLETED',
            'player_name': player_name,
            'report_id': report.id,
        }

    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        raise  # Let Celery handle it naturally

    except Exception as e:
        logger.exception("Unexpected error during report generation")
        raise  # Let Celery handle it naturally
    
    


@shared_task(bind=True)
def async_sent_mail_player_pdf_view(self, report_id):
    try:
        report = PlayerReport.objects.get(id=report_id)
    except PlayerReport.DoesNotExist:
        return f"Report with ID {report_id} does not exist."

    # Generate PDF
    pdf_buffer = generate_report_pdf(report, report_type='player')
    pdf_buffer.seek(0)

    file_name = f"{report.player_name}_report.pdf"

    # Compose Email
    email = EmailMessage(
        subject=f"Player Report - {report.player_name}",
        body=f"Hi {report.player_name},\n\nPlease find your player report attached.",
        from_email=settings.EMAIL_HOST_USER,
        to=[report.player_name.email],
    )

    # Attach PDF
    email.attach(file_name, pdf_buffer.read(), 'application/pdf')

    try:
        email.send(fail_silently=False)
        return "Email sent successfully."
    except Exception as e:
        return f"Failed to send email: {str(e)}"