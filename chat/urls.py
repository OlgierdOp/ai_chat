from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.ChatView.as_view(), name='index'),
    path('stream/<int:conversation_id>/', views.chat_stream, name='stream'),
    path('clear-chat/<int:conversation_id>/', views.clear_chat, name='clear_chat'),
    path('transcribe/', views.transcribe_audio, name='transcribe'),
]
