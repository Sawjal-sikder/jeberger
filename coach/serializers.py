from rest_framework import serializers #type: ignore
from .models import *

class TeamInformationSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    
    class Meta:
        model = TeamInformation
        fields = '__all__'


class TeamScoutingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamScouting
        fields = '__all__'
