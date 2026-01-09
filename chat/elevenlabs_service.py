import logging
import os
import tempfile

from django.conf import settings
from elevenlabs import ElevenLabs
from elevenlabs.core import ApiError

logger = logging.getLogger(__name__)


class ElevenLabsService:
    def __init__(self):
        self.client = ElevenLabs(api_key=settings.ELEVENLABS_API_KEY)

    def transcribe_audio(self, audio_file):
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as temp_file:
                temp_path = temp_file.name
                for chunk in audio_file.chunks():
                    temp_file.write(chunk)

            with open(temp_path, 'rb') as f:
                transcription = self.client.speech_to_text.convert(
                    file=f,
                    model_id="scribe_v1",
                    language_code="pol",
                )

            logger.debug("Transcription result: %s", transcription.text)
            return transcription.text

        except ApiError as e:
            logger.error("Eleven Labs API error: %s", e)
            raise Exception(f"Failed to transcribe audio: {str(e)}")
        except Exception as e:
            logger.error("Transcription error: %s", e)
            raise Exception(f"Failed to transcribe audio: {str(e)}")
        finally:
            if temp_path and os.path.exists(temp_path):
                os.unlink(temp_path)
