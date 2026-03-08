    
import uuid
import os
from datetime import datetime

from django.conf import settings #type: ignore
from django.db import models #type: ignore
from django.core.validators import MinValueValidator, MaxValueValidator #type: ignore

# Gender choices
GENDER_CHOICES = [
    ('M', 'Male'),
    ('F', 'Female'),
]
GENDER_LABELS = dict(GENDER_CHOICES)

class Player(models.Model):    
    player_name = models.CharField(max_length=255)
    jersey_number = models.PositiveIntegerField()
    height = models.FloatField(help_text="Height in cm or inches")
    position = models.CharField(max_length=50)
    class_year = models.CharField(max_length=10)
    game_context = models.CharField(max_length=100)
    team = models.CharField(max_length=100)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    opponent_team_name = models.CharField(max_length=100)
    image = models.ImageField(upload_to='player_images/', blank=True, null=True, help_text="Upload player image")
    performance_note = models.TextField(blank=True)

    tournament_name = models.CharField(max_length=255)
    game_result = models.CharField(max_length=50)
    opponent_faced = models.CharField(max_length=255)
    score_or_margin = models.CharField(max_length=50)
    game_flow_details = models.TextField()
    game_video = models.FileField(upload_to='game_videos/', blank=True, null=True, help_text="Upload the game video file")
    create_at = models.DateTimeField(auto_now_add=True, help_text="Scouting Context creation date and time")
    update_at = models.DateTimeField(auto_now=True, help_text="Scouting Context last updated date and time")

    def __str__(self):
        return f"{self.player_name} - #{self.jersey_number}"


class PlayerReport(models.Model):
    report_title = models.CharField(max_length=255, help_text="Title of the player report")
    player_name = models.CharField(max_length=255)
    overview = models.TextField()
    strengths = models.JSONField(default=list, help_text="List of strengths")
    weaknesses = models.JSONField(default=list, help_text="List of weaknesses")
    projection = models.TextField()
    field_goal_percentage = models.FloatField(validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],help_text="Field Goal Percentage")
    rebounds = models.IntegerField(validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],help_text="Rebounds")
    assists = models.IntegerField(validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],help_text="Assists")
    steals_and_blocks = models.IntegerField(validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],help_text="Steals & Blocks")
    create_at = models.DateTimeField(auto_now_add=True, help_text="Report creation date and time")
    update_at = models.DateTimeField(auto_now=True, help_text="Report last updated date and time")

    def __str__(self):
        return f"{self.player_name}'s Report"
    
    
    


def chunked_upload_to(instance, filename):
    path = getattr(settings, "CHUNKED_UPLOAD_PATH", "chunked_uploads/%Y/%m/%d")
    return os.path.join(datetime.now().strftime(path), filename)


class ChunkedUpload(models.Model):
    UPLOADING = 1
    COMPLETE = 2
    STATUS_CHOICES = [
        (UPLOADING, "Uploading"),
        (COMPLETE, "Complete"),
    ]

    upload_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    file = models.FileField(upload_to=chunked_upload_to)
    filename = models.CharField(max_length=255)
    offset = models.BigIntegerField(default=0)
    status = models.PositiveSmallIntegerField(choices=STATUS_CHOICES, default=UPLOADING)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.filename} [{self.get_status_display()}]"

    def append_chunk(self, chunk):
        self.file.open(mode="ab")
        for subchunk in chunk.chunks():
            self.file.write(subchunk)
        self.offset = self.file.size
        self.file.close()
        self.save()
