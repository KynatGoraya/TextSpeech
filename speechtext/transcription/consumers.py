# import json
# import asyncio
# import tempfile
# import os
# from channels.generic.websocket import AsyncWebsocketConsumer
# from channels.db import database_sync_to_async
# from .models import Transcription
# import whisper
# from concurrent.futures import ThreadPoolExecutor

# class TranscriptionConsumer(AsyncWebsocketConsumer):
#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         # Load Whisper model (using small model for faster processing)
#         self.whisper_model = whisper.load_model("base")
#         self.executor = ThreadPoolExecutor(max_workers=2)

#     async def connect(self):
#         # Join room group
#         await self.channel_layer.group_add(
#             "transcription_room",
#             self.channel_name
#         )
#         await self.accept()
        
#         # Send welcome message
#         await self.send(text_data=json.dumps({
#             'type': 'connection',
#             'message': 'Connected! You can now start speaking.'
#         }))

#     async def disconnect(self, close_code):
#         # Leave room group
#         await self.channel_layer.group_discard(
#             "transcription_room",
#             self.channel_name
#         )

#     async def receive(self, text_data=None, bytes_data=None):
#         if bytes_data:
#             # Handle audio data
#             await self.process_audio_data(bytes_data)
#         elif text_data:
#             # Handle text messages (like commands)
#             data = json.loads(text_data)
#             message_type = data.get('type')
            
#             if message_type == 'test':
#                 await self.send(text_data=json.dumps({
#                     'type': 'test_response',
#                     'message': 'WebSocket connection is working!'
#                 }))

#     async def process_audio_data(self, audio_data):
#         try:
#             # Send status update
#             await self.send(text_data=json.dumps({
#                 'type': 'status',
#                 'message': 'Processing audio...'
#             }))
            
#             # Transcribe audio using Whisper
#             transcription = await self.transcribe_audio(audio_data)
            
#             # Save transcription to database
#             transcription_obj = await self.save_transcription(transcription)
            
#             # Send transcription result
#             await self.send(text_data=json.dumps({
#                 'type': 'transcription',
#                 'text': transcription,
#                 'id': str(transcription_obj.id),
#                 'timestamp': transcription_obj.created_at.isoformat()
#             }))
            
#         except Exception as e:
#             await self.send(text_data=json.dumps({
#                 'type': 'error',
#                 'message': f'Error processing audio: {str(e)}'
#             }))

#     async def transcribe_audio(self, audio_data):
#         """Transcribe audio using Whisper model"""
#         loop = asyncio.get_event_loop()
        
#         # Run transcription in thread pool to avoid blocking
#         transcription = await loop.run_in_executor(
#             self.executor,
#             self._transcribe_sync,
#             audio_data
#         )
#         return transcription

#     def _transcribe_sync(self, audio_data):
#         """Synchronous transcription method"""
#         # Create temporary file for audio data
#         with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
#             temp_file.write(audio_data)
#             temp_file_path = temp_file.name

#         try:
#             # Transcribe using Whisper
#             result = self.whisper_model.transcribe(temp_file_path)
#             return result["text"].strip()
#         finally:
#             # Clean up temporary file
#             os.unlink(temp_file_path)

#     @database_sync_to_async
#     def save_transcription(self, transcribed_text):
#         """Save transcription to database"""
#         transcription = Transcription.objects.create(
#             transcribed_text=transcribed_text
#         )
#         return transcription

import json
import asyncio
import tempfile
import os
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Transcription
import whisper
from concurrent.futures import ThreadPoolExecutor

class TranscriptionConsumer(AsyncWebsocketConsumer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.whisper_model = whisper.load_model("base")
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.audio_chunks = []

    async def connect(self):
        await self.channel_layer.group_add("transcription_room", self.channel_name)
        await self.accept()
        await self.send(text_data=json.dumps({
            'type': 'connection',
            'message': 'Connected! Live transcription ready.'
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("transcription_room", self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if bytes_data:
            self.audio_chunks.append(bytes_data)
            if len(self.audio_chunks) >= 5:  # Process every 5 chunks (~1-2s)
                combined_audio = b''.join(self.audio_chunks)
                self.audio_chunks.clear()
                await self.process_audio_data(combined_audio)

        elif text_data:
            data = json.loads(text_data)
            if data.get('type') == 'test':
                await self.send(text_data=json.dumps({
                    'type': 'test_response',
                    'message': 'WebSocket connection is working!'
                }))

    async def process_audio_data(self, audio_data):
        try:
            await self.send(text_data=json.dumps({
                'type': 'status',
                'message': 'Transcribing...'
            }))
            transcription = await self.transcribe_audio(audio_data)
            print(f"Transcription: {transcription}")
            transcription_obj = await self.save_transcription(transcription)
            await self.send(text_data=json.dumps({
                'type': 'transcription',
                'text': transcription,
                'id': str(transcription_obj.id),
                'timestamp': transcription_obj.created_at.isoformat()
            }))
        except Exception as e:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': f'Error: {str(e)}'
            }))

    async def transcribe_audio(self, audio_data):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.executor, self._transcribe_sync, audio_data)

    def _transcribe_sync(self, audio_data):
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as temp_file:
            temp_file.write(audio_data)
            temp_path = temp_file.name
        try:
            result = self.whisper_model.transcribe(temp_path)
            return result["text"].strip()
        finally:
            os.remove(temp_path)

    @database_sync_to_async
    def save_transcription(self, transcribed_text):
        return Transcription.objects.create(transcribed_text=transcribed_text)
