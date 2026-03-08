from django.shortcuts import get_object_or_404 #type: ignore
from rest_framework.response import Response #type: ignore
from rest_framework import generics, status #type: ignore
from .serializers import *
from .models import *
from player.utils import generate_report
from django.http import HttpResponse, FileResponse, Http404 #type: ignore
from django.core.mail import EmailMessage #type: ignore
from player.playerpdf import generate_report_pdf
from django.conf import settings #type: ignore
from player.utils import *
from rest_framework.exceptions import NotFound #type: ignore
import re
import json
from .tasks import async_generate_team_report
from rest_framework.views import APIView #type: ignore
from celery.result import AsyncResult #type: ignore
from player.models import ChunkedUpload

logger = logging.getLogger(__name__)



class TeamInformationCreateView(generics.CreateAPIView):
    serializer_class = TeamInformationSerializer

    def get_queryset(self):
        user = self.request.user        
        return TeamInformation.objects.filter(user=user)

    def post(self, request):

        try:
            video_id = request.data.get('video_id')
            if not video_id:
                return Response({'message': 'Game video is required.'}, status=status.HTTP_400_BAD_REQUEST)

            team_info_serializer = self.get_serializer(data=request.data)
            team_info_serializer.is_valid(raise_exception=True)
            team_info_serializer.save(user=self.request.user)
            team_instance = team_info_serializer.instance

            try:
                game_video = ChunkedUpload.objects.get(id=video_id)
            except ChunkedUpload.DoesNotExist:
                return Response({'message': 'Game video not found.'}, status=status.HTTP_404_NOT_FOUND)

            video_path = game_video.file.path

            # Fire Celery task
            task = async_generate_team_report.delay(
                team_id=team_instance.id,
                jersey_color=team_instance.jersey_color,
                gender=team_instance.gender,
                game_video=video_path,
            )

            return Response({
                'team': team_info_serializer.data,
                'message': 'Scouting report generation started.',
                'task_id': task.id
            }, status=status.HTTP_202_ACCEPTED)

        except Exception as e:
            logger.exception("Error in team report creation")
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        
        


class TaskStatusAPIView(APIView):

    def get(self, request):
        task_id = request.query_params.get('task_id')
        
        if not task_id:
            return Response({'error': 'task_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        task_result = AsyncResult(task_id)
        data = {
            "task_id": task_id,
            "task_status": task_result.status,
            "task_result": task_result.result if task_result.successful() else None,
        }
        return Response(data, status=status.HTTP_200_OK)



class TeamScoutingListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamScoutingSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or getattr(user, 'is_coach', False):
            return TeamScouting.objects.all()
        return TeamScouting.objects.all()
    
class TeamScoutingDetailView(generics.RetrieveAPIView):
    serializer_class = TeamScoutingSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or getattr(user, 'is_coach', False):
            return TeamScouting.objects.all()
        return TeamScouting.objects.none()

    def get_object(self):
        queryset = self.get_queryset()
        obj = get_object_or_404(queryset, pk=self.kwargs['pk'])
        return obj
    
    
    
    

def generate_team_pdf_view(_, report_id):
    try:
        report = TeamScouting.objects.get(id=report_id)
    except TeamScouting.DoesNotExist:
        raise Http404("Report not found.")

    pdf_buffer = generate_report_pdf(report, report_type='team')
    pdf_buffer.seek(0)
    file_name = f"{report.report_title}_report.pdf"
    return FileResponse(pdf_buffer, as_attachment=True, filename=file_name)


def sent_mail_team_pdf_view(request, report_id):
    try:
        report = TeamScouting.objects.get(id=report_id)
    except TeamScouting.DoesNotExist:
        raise Http404("Report not found.")

    # Generate PDF
    pdf_buffer = generate_report_pdf(report, report_type='team')
    pdf_buffer.seek(0)

    # File name
    file_name = f"Team_report.pdf"
    user = request.user
    email = user.email if user.is_authenticated else request.GET.get('email', None)

    # Compose email
    email = EmailMessage(
        subject=f"team Report",
        body=f"Please find your player report attached.",
        from_email= settings.EMAIL_HOST_USER,
        to=[email] if email else [settings.DEFAULT_FROM_EMAIL],       
    )

    # Attach PDF
    email.attach(file_name, pdf_buffer.read(), 'application/pdf')
    email.send(fail_silently=False)

    # Return file as download as well (optional)
    # pdf_buffer.seek(0)
    # return FileResponse(pdf_buffer, as_attachment=True, filename=file_name)
    return HttpResponse("Email with PDF sent successfully.")
