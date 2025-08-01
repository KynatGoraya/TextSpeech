from django.shortcuts import render
from django.http import JsonResponse
from .models import Transcription

def index(request):
    """Main page with transcription interface"""
    recent_transcriptions = Transcription.objects.all()[:10]
    return render(request, 'transcription/index.html', {
        'recent_transcriptions': recent_transcriptions
    })

def get_transcriptions(request):
    """API endpoint to get recent transcriptions"""
    transcriptions = Transcription.objects.all()[:20]
    data = [{
        'id': str(t.id),
        'text': t.transcribed_text,
        'created_at': t.created_at.isoformat()
    } for t in transcriptions]
    
    return JsonResponse({'transcriptions': data})