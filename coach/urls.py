from django.urls import path #type: ignore
from .views import *

urlpatterns = [
    # path('team/information/', TeamInformationListCreateView.as_view(), name='team-information-list'),
    path('team/information/create/', TeamInformationCreateView.as_view(), name='team-information-list'),
    path('team/scouting/', TeamScoutingListCreateView.as_view(), name='team-scouting-list'),
    path('team/scouting/<int:pk>/', TeamScoutingDetailView.as_view(), name='team-scouting-detail'),
    path('team/scouting/pdf/<int:report_id>/', generate_team_pdf_view, name='generate-player-pdf'),
    path('team/scouting/email/<int:report_id>/', sent_mail_team_pdf_view, name='send-player-report-email'),
    path("task-status/", TaskStatusAPIView.as_view(), name="task-status"),
    ]
