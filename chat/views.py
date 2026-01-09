import json
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView

from .elevenlabs_service import ElevenLabsService
from .function_registry import FunctionRegistry
from .models import Conversation, Message
from .openai_service import OpenAIService


class ChatView(LoginRequiredMixin, TemplateView):
    template_name = 'chat/index.html'
    login_url = '/auth/login/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['conversations'] = Conversation.objects.filter(user=self.request.user)

        conversation_id = self.request.GET.get('c')
        if conversation_id:
            try:
                context['active_conversation'] = Conversation.objects.get(
                    id=conversation_id, user=self.request.user
                )
            except Conversation.DoesNotExist:
                raise Http404("Conversation not found")
        elif context['conversations'].exists():
            context['active_conversation'] = context['conversations'].first()
        else:
            context['active_conversation'] = Conversation.objects.create(
                user=self.request.user,
                title='New Chat'
            )

        return context


@login_required
def chat_stream(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id, user=request.user)
    user_message = request.GET.get('message', '')

    Message.objects.create(
        conversation=conversation,
        role='user',
        content=user_message
    )

    def event_stream():
        openai_service = OpenAIService()
        function_registry = FunctionRegistry()

        full_response = ''
        tool_calls_list = []

        for chunk in openai_service.stream_chat_completion(
            conversation, user_message, function_registry, request.user
        ):
            yield f"data: {json.dumps(chunk)}\n\n"

            if chunk['type'] == 'content':
                full_response += chunk['content']
            elif chunk['type'] == 'tool_calls':
                tool_calls_list = chunk['tool_calls']

        Message.objects.create(
            conversation=conversation,
            role='assistant',
            content=full_response,
            tool_calls=tool_calls_list if tool_calls_list else None
        )

    return StreamingHttpResponse(event_stream(), content_type='text/event-stream')


@login_required
def clear_chat(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id, user=request.user)
    conversation.messages.all().delete()
    return JsonResponse({'success': True})


@login_required
def transcribe_audio(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    audio_file = request.FILES.get('audio')
    if not audio_file:
        return JsonResponse({'error': 'No audio file provided'}, status=400)

    try:
        elevenlabs_service = ElevenLabsService()
        transcription = elevenlabs_service.transcribe_audio(audio_file)
        return JsonResponse({'transcription': transcription})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
