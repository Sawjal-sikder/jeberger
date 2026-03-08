from celery.result import AsyncResult #type: ignore
from django.shortcuts import render, get_object_or_404 #type: ignore
from rest_framework.response import Response #type: ignore
from django.http import HttpResponse,  FileResponse, Http404   #type: ignore
from .playerpdf import generate_report_pdf
from rest_framework import generics, permissions, status #type: ignore
from django.core.mail import EmailMessage #type: ignore
from .tasks import async_generate_report
from django.conf import settings  #type: ignore
from .models import *
from .serializers import *
from .utils import *
from rest_framework.views import APIView #type: ignore
import logging
from .tasks import async_sent_mail_player_pdf_view
from .models import ChunkedUpload




def generate_player_pdf_view(request, report_id):
    try:
        report = PlayerReport.objects.get(id=report_id)
    except PlayerReport.DoesNotExist:
        raise Http404("Report not found.")

    pdf_buffer = generate_report_pdf(report, report_type='player')
    pdf_buffer.seek(0) 
    file_name = f"{report.player_name}_report.pdf"
    return FileResponse(pdf_buffer, as_attachment=True, filename=file_name)




def sent_mail_player_pdf_view(request, report_id):
    try:
        report = PlayerReport.objects.get(id=report_id)
    except PlayerReport.DoesNotExist:
        raise Http404("Report not found.")

    # Trigger async task
    async_sent_mail_player_pdf_view.delay(report_id)

    return HttpResponse("PDF email is being sent asynchronously via Celery.")


logger = logging.getLogger(__name__)

GENDER_LABELS = {
    'M': 'Male',
    'F': 'Female',
}





class PlayerCreateView(generics.CreateAPIView):
    queryset = Player.objects.all()
    serializer_class = PlayerSerializer

    def post(self, request, *args, **kwargs):
        try:
            player_name = request.data.get('player_name')
            jersey_number = request.data.get('jersey_number', 30)
            height = request.data.get('height', 6.2)
            jersey_color = request.data.get('jersey_color', 'blue').lower()
            gender = request.data.get('gender', 'M').upper()
            opponent_team_name = request.data.get('opponent_team_name', 'Unknown')
            video_id = request.data.get('video_id')

            if not player_name:
                return Response({'message': 'Player name is required.'}, status=status.HTTP_400_BAD_REQUEST)
            if not jersey_number:
                return Response({'message': 'Jersey number is required.'}, status=status.HTTP_400_BAD_REQUEST)
            if not height:
                return Response({'message': 'Height is required.'}, status=status.HTTP_400_BAD_REQUEST)
            if not jersey_color:
                return Response({'message': 'Jersey color is required.'}, status=status.HTTP_400_BAD_REQUEST)
            if not opponent_team_name:
                return Response({'message': 'Opponent team name is required.'}, status=status.HTTP_400_BAD_REQUEST)
            if not video_id:
                return Response({'message': 'Game video is required.'}, status=status.HTTP_400_BAD_REQUEST)


            # Gender label fallback
            gender_code = request.data.get('gender', 'M').upper()
            gender_label = GENDER_LABELS.get(gender_code, 'Male')

            # Create Player instance synchronously
            player_serializer = self.get_serializer(data=request.data)
            player_serializer.is_valid(raise_exception=True)
            self.perform_create(player_serializer)
            player_instance = player_serializer.instance

            # Get the saved file path to pass to Celery task
            try:
                game_video = ChunkedUpload.objects.get(id=video_id)
            except ChunkedUpload.DoesNotExist:
                return Response({'message': 'Game video not found.'}, status=status.HTTP_404_NOT_FOUND)
            
            video_file_path = game_video.file.path

            # Trigger async Celery task to generate report and save it
            task = async_generate_report.delay(
                player_name=player_name,
                video_source=video_file_path,
                jersey_number=jersey_number,
                jersey_color=jersey_color,
                height=height,
                gender=gender_label,
                opponent_team=opponent_team_name,
                is_team_report=False
            )


            return Response({
                'player': player_serializer.data,
                'task_id': task.id,
                'message': 'Report generation started. Use the task_id to check status.'
            }, status=status.HTTP_202_ACCEPTED)

        except Exception as e:
            logger.exception("Error during player creation or report generation.")
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)



class TaskStatusView(APIView):
    def get(self, request, *args, **kwargs):
        task_id = request.GET.get('task_id')  # or however you get it
        task_result = AsyncResult(task_id)
        
        try:
            status = task_result.status
            result = task_result.result if status == 'SUCCESS' else None
        except (ValueError, KeyError) as e:
            # Corrupted task result - treat as failed
            status = 'FAILURE'
            result = None
        
        return Response({
            "status": status,
            "result": result,
        })


class PlayerContextListCreateView(generics.ListCreateAPIView):
    serializer_class = PlayerSerializer
    # permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Player.objects.all()
        return Player.objects.all()
        return Player.objects.filter(players__player_name=user).distinct()

    def perform_create(self, serializer):
        serializer.save()
        
        



class PlayerUserList(generics.ListAPIView):
    serializer_class = PlayerUserSerializer
    queryset = User.objects.filter(is_player=True)




class PlayerReportListCreateView(generics.ListCreateAPIView):
    serializer_class = PlayerReportSerializer
    # permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return PlayerReport.objects.all()
        

    def perform_create(self, serializer):
        serializer.save()



class PlayerReportDetailView(generics.RetrieveAPIView):
    serializer_class = PlayerReportSerializer
    lookup_field = 'pk'
    
    def get_queryset(self):
        return PlayerReport.objects.all()
        