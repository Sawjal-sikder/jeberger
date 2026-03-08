from django.db import models #type: ignore
from django.conf import settings #type: ignore
from django.contrib.auth import get_user_model #type: ignore
User = get_user_model()

# Create your models here.
GENDER_CHOICES = [
    ('Male', 'Male'),
    ('Female', 'Female'),
]
GENDER_LABELS = dict(GENDER_CHOICES)

class TeamInformation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="teams", help_text="Owner of the team information")
    opponent_team_name = models.CharField(max_length=100)
    jersey_color = models.CharField(max_length=100)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    circuit_or_level = models.CharField(max_length=100)
    game_date = models.DateField()
    performance_note = models.TextField(blank=True)
    game_video = models.FileField(upload_to='game_videos/team/', blank=True, null=True)
    # uploaded_video = models.FileField(upload_to='game_videos/', blank=True, null=True)

    def __str__(self):
        return f"{self.opponent_team_name}"
    

class TeamScouting(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="team_scoutings", help_text="Owner of the scouting report")
    team_name = models.CharField(max_length=100, help_text="Name of the team being scouted")
    report_title = models.CharField(max_length=200, help_text="Title of the scouting report")
    overview = models.TextField()
    strengths = models.JSONField(default=list, help_text="List of strengths")
    weaknesses = models.JSONField(default=list, help_text="List of weaknesses")
    key_players = models.TextField(blank=True, help_text="Key players in the team")
    tendencies = models.TextField(blank=True, help_text="Team tendencies")
    create_at = models.DateTimeField(auto_now_add=True, help_text="Report creation date and time")
    update_at = models.DateTimeField(auto_now=True, help_text="Report last updated date and time")

    def __str__(self):
        return self.report_title

    class Meta:
        verbose_name = "Team Scouting Report"
        verbose_name_plural = "Team Scouting Reports"
        ordering = ['-create_at']
