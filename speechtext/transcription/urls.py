from django.urls import path
from . import views

app_name = 'transcription'

urlpatterns = [
    path('', views.index, name='index'),
    path('api/transcriptions/', views.get_transcriptions, name='get_transcriptions'),
]