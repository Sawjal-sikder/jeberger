from django.urls import path #type: ignore
from .views import *
from .chunk_video_view import ChunkedUploadView, ChunkedUploadCompleteView, UploadPageView, VideoListView

urlpatterns = [
    path('report/<int:report_id>/', generate_player_pdf_view, name='player_report_pdf'),
    path('report/send-mail/<int:report_id>/', sent_mail_player_pdf_view, name='send-player-pdf-email'),
    path('list/', PlayerContextListCreateView.as_view(), name='player-list'),
    path('user-list/', PlayerUserList.as_view(), name='player-user-list'),
    path('report-list/', PlayerReportListCreateView.as_view(), name='player-report-list'),
    path('report-detail/<int:pk>/', PlayerReportDetailView.as_view(), name='player-report-detail'),
    path('create/', PlayerCreateView.as_view(), name='player-create'),
    
    # player report generation endpoint status
    path('report-status/', TaskStatusView.as_view(), name='player-report-status'),

    path("web/", UploadPageView.as_view(), name="upload_page"),
    path("upload/", ChunkedUploadView.as_view(), name="chunked_upload"),
    path("upload/complete/", ChunkedUploadCompleteView.as_view(), name="chunked_upload_complete"),
    path("videos/", VideoListView.as_view(), name="video_list"),
]