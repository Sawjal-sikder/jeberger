from rest_framework import serializers #type: ignore
from .models import Player, PlayerReport
from .models import ChunkedUpload
from django.contrib.auth import get_user_model #type: ignore

User = get_user_model()


class PlayerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Player
        fields = '__all__'


class PlayerUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'full_name']
        read_only_fields = ['full_name']
    

class PlayerReportSerializer(serializers.ModelSerializer):

    class Meta:
        model = PlayerReport
        fields = '__all__'
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['player_name'] = PlayerUserSerializer(instance.player_name).data
        return representation






class ChunkedUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChunkedUpload
        fields = ["id", "upload_id", "file", "filename", "offset", "status", "created_at", "completed_at"]
