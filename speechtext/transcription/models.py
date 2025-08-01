from django.db import models
import uuid

class Transcription(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    original_text = models.TextField(blank=True)
    transcribed_text = models.TextField(blank=True)
    audio_file = models.FileField(upload_to='audio/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Transcription {self.id} - {self.created_at}"
    
    class Meta:
        ordering = ['-created_at']