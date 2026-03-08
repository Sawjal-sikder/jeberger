from celery import shared_task #type: ignore
import json, re, logging
from .models import TeamInformation, TeamScouting
from player.utils import generate_report

logger = logging.getLogger(__name__)

@shared_task(bind=True)
def async_generate_team_report(self, 
                          team_id=None,
                          jersey_color="Unknown",
                          gender=None,
                          game_video=None,
                         ):
    try:
        # Get team instance
        team_instance = TeamInformation.objects.get(id=team_id)

        # Generate report using OpenAI or logic
        report_text = generate_report(
            opponent_team=team_instance.opponent_team_name,
            jersey_color=jersey_color,
            gender=gender,
            video_source=game_video,
            is_team_report=True
        )

        if report_text is None:
            raise ValueError("Failed to generate report. Please check the input data.")

        # Clean and parse JSON
        cleaned = re.sub(r"^```(?:json)?|```$", "", report_text.strip(), flags=re.MULTILINE).strip()
        report_data = json.loads(cleaned)

        # Save the report
        report = TeamScouting.objects.create(
            user=team_instance.user,
            team_name=team_instance.opponent_team_name,
            report_title=f"Scouting Report for {team_instance.opponent_team_name}",
            overview=report_data.get("overview", ""),
            strengths=report_data.get("strengths", []),
            weaknesses=report_data.get("weaknesses", []),
            key_players=report_data.get("key_player", ""),
            tendencies=report_data.get("tendencies", "")
        )

        return {
            'status': 'COMPLETED',
            'report_id': report.id,
        }

    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        self.update_state(state='FAILURE', meta={'error': str(e)})
        raise

    except Exception as e:
        logger.exception("Unexpected error during report generation")
        self.update_state(state='FAILURE', meta={'error': str(e)})
        raise

