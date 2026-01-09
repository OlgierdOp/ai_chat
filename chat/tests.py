from unittest.mock import Mock, patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from chat.elevenlabs_service import ElevenLabsService
from chat.function_registry import FunctionRegistry
from chat.models import Conversation, Message
from chat.openai_service import OpenAIService
from todos.models import Task, Todo


class BaseTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='testuser',
            password='testpass'
        )
        cls.other_user = User.objects.create_user(
            username='otheruser',
            password='otherpass'
        )

    def setUp(self):
        self.function_registry = FunctionRegistry()

    def create_authenticated_client(self):
        self.client.login(username='testuser', password='testpass')
        return self.client


class TestFunctionRegistry(BaseTestCase):

    def setUp(self):
        super().setUp()
        self.todo = Todo.objects.create(user=self.user, name='zakupy')
        Task.objects.create(todo=self.todo, content='mleko')
        Task.objects.create(todo=self.todo, content='chleb')
        Task.objects.create(todo=self.todo, content='maslo')

    def test_create_todo(self):
        result = self.function_registry.create_todo({'name': 'nowa_lista'}, self.user)

        self.assertTrue(result['success'])
        self.assertEqual(result['name'], 'nowa_lista')
        self.assertTrue(Todo.objects.filter(user=self.user, name='nowa_lista').exists())

    def test_add_task(self):
        result = self.function_registry.add_task({
            'todo_name': 'zakupy',
            'task_content': 'jajka'
        }, self.user)

        self.assertTrue(result['success'])
        self.assertEqual(result['content'], 'jajka')
        self.assertTrue(Task.objects.filter(todo=self.todo, content='jajka').exists())

    def test_add_tasks_batch(self):
        result = self.function_registry.add_tasks_batch({
            'todo_name': 'zakupy',
            'tasks': ['jajka', 'ser', 'mleko_kokosowe']
        }, self.user)

        self.assertTrue(result['success'])
        self.assertEqual(result['tasks_added'], 3)
        self.assertTrue(Task.objects.filter(todo=self.todo, content='jajka').exists())
        self.assertTrue(Task.objects.filter(todo=self.todo, content='ser').exists())

    def test_delete_task(self):
        result = self.function_registry.delete_task({'task_content': 'mleko'}, self.user)

        self.assertTrue(result['success'])
        self.assertFalse(Task.objects.filter(todo=self.todo, content='mleko').exists())

    def test_delete_tasks_batch(self):
        tasks = Task.objects.filter(todo=self.todo)
        task_ids = [tasks[0].id, tasks[1].id]

        result = self.function_registry.delete_tasks_batch({'task_ids': task_ids}, self.user)

        self.assertTrue(result['success'])
        self.assertEqual(result['tasks_deleted'], 2)
        self.assertEqual(Task.objects.filter(todo=self.todo).count(), 1)

    def test_complete_task(self):
        result = self.function_registry.complete_task({'task_content': 'mleko'}, self.user)

        self.assertTrue(result['success'])
        task = Task.objects.get(todo=self.todo, content='mleko')
        self.assertTrue(task.completed)

    def test_complete_tasks_batch(self):
        tasks = Task.objects.filter(todo=self.todo)
        task_ids = [tasks[0].id, tasks[1].id]

        result = self.function_registry.complete_tasks_batch({'task_ids': task_ids}, self.user)

        self.assertTrue(result['success'])
        self.assertEqual(result['tasks_completed'], 2)
        completed_tasks = Task.objects.filter(todo=self.todo, completed=True)
        self.assertEqual(completed_tasks.count(), 2)

    def test_edit_todo(self):
        result = self.function_registry.edit_todo({
            'old_name': 'zakupy',
            'new_name': 'shopping'
        }, self.user)

        self.assertTrue(result['success'])
        self.assertEqual(result['new_name'], 'shopping')
        self.assertTrue(Todo.objects.filter(user=self.user, name='shopping').exists())

    def test_edit_task(self):
        result = self.function_registry.edit_task({
            'old_content': 'mleko',
            'new_content': 'mleko migdalowe'
        }, self.user)

        self.assertTrue(result['success'])
        self.assertEqual(result['new_content'], 'mleko migdalowe')
        self.assertTrue(Task.objects.filter(todo=self.todo, content='mleko migdalowe').exists())

    def test_delete_todo(self):
        result = self.function_registry.delete_todo({'todo_name': 'zakupy'}, self.user)

        self.assertTrue(result['success'])
        self.assertFalse(Todo.objects.filter(user=self.user, name='zakupy').exists())

    def test_list_todos(self):
        result = self.function_registry.list_todos({}, self.user)

        self.assertIn('todos', result)
        self.assertEqual(len(result['todos']), 1)
        self.assertEqual(result['todos'][0]['name'], 'zakupy')
        self.assertEqual(len(result['todos'][0]['tasks']), 3)

    def test_user_cannot_access_other_user_todos(self):
        other_todo = Todo.objects.create(user=self.other_user, name='other_todo')
        Task.objects.create(todo=other_todo, content='other_task')

        result = self.function_registry.list_todos({}, self.user)
        todo_names = [t['name'] for t in result['todos']]
        self.assertNotIn('other_todo', todo_names)

    def test_user_cannot_delete_other_user_task(self):
        other_todo = Todo.objects.create(user=self.other_user, name='other_todo')
        other_task = Task.objects.create(todo=other_todo, content='other_task')

        result = self.function_registry.delete_task({'task_content': 'other_task'}, self.user)
        self.assertEqual(result['error'], 'Task not found')
        self.assertTrue(Task.objects.filter(id=other_task.id).exists())

    def test_user_cannot_complete_other_user_task(self):
        other_todo = Todo.objects.create(user=self.other_user, name='other_todo')
        other_task = Task.objects.create(todo=other_todo, content='other_task')

        result = self.function_registry.complete_task({'task_content': 'other_task'}, self.user)
        self.assertEqual(result['error'], 'Task not found')
        other_task.refresh_from_db()
        self.assertFalse(other_task.completed)

    def test_user_cannot_delete_other_user_todo(self):
        other_todo = Todo.objects.create(user=self.other_user, name='other_todo')

        result = self.function_registry.delete_todo({'todo_name': 'other_todo'}, self.user)
        self.assertEqual(result['error'], 'Todo list not found')
        self.assertTrue(Todo.objects.filter(id=other_todo.id).exists())

    def test_add_task_to_nonexistent_todo(self):
        result = self.function_registry.add_task({
            'todo_name': 'nonexistent',
            'task_content': 'test task'
        }, self.user)
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'Todo list not found')

    def test_delete_nonexistent_task(self):
        result = self.function_registry.delete_task({'task_content': 'nonexistent'}, self.user)
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'Task not found')

    def test_complete_nonexistent_task(self):
        result = self.function_registry.complete_task({'task_content': 'nonexistent'}, self.user)
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'Task not found')

    def test_edit_nonexistent_task(self):
        result = self.function_registry.edit_task({
            'old_content': 'nonexistent',
            'new_content': 'new content'
        }, self.user)
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'Task not found')

    def test_edit_nonexistent_todo(self):
        result = self.function_registry.edit_todo({
            'old_name': 'nonexistent',
            'new_name': 'new name'
        }, self.user)
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'Todo list not found')

    def test_delete_nonexistent_todo(self):
        result = self.function_registry.delete_todo({'todo_name': 'nonexistent'}, self.user)
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'Todo list not found')

    def test_add_tasks_batch_to_nonexistent_todo(self):
        result = self.function_registry.add_tasks_batch({
            'todo_name': 'nonexistent',
            'tasks': ['task1', 'task2']
        }, self.user)
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'Todo list not found')

    def test_add_tasks_batch_with_empty_list(self):
        result = self.function_registry.add_tasks_batch({
            'todo_name': 'zakupy',
            'tasks': []
        }, self.user)
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'No tasks provided')

    def test_delete_tasks_batch_with_empty_list(self):
        result = self.function_registry.delete_tasks_batch({'task_ids': []}, self.user)
        self.assertFalse(result['success'])
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'No task IDs provided')

    def test_complete_tasks_batch_with_empty_list(self):
        result = self.function_registry.complete_tasks_batch({'task_ids': []}, self.user)
        self.assertFalse(result['success'])
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'No task IDs provided')

    def test_delete_tasks_batch_with_nonexistent_ids(self):
        result = self.function_registry.delete_tasks_batch({'task_ids': [99999, 88888]}, self.user)
        self.assertFalse(result['success'])
        self.assertEqual(result['tasks_deleted'], 0)

    def test_complete_tasks_batch_with_nonexistent_ids(self):
        result = self.function_registry.complete_tasks_batch({'task_ids': [99999, 88888]}, self.user)
        self.assertFalse(result['success'])
        self.assertEqual(result['tasks_completed'], 0)


class TestChatView(BaseTestCase):

    def setUp(self):
        super().setUp()
        self.conversation = Conversation.objects.create(user=self.user, title='Test Chat')

    def test_chat_view_requires_login(self):
        chat_url = reverse('chat:index')
        response = self.client.get(chat_url)
        self.assertEqual(response.status_code, 302)

    def test_chat_view_loads(self):
        self.create_authenticated_client()
        chat_url = reverse('chat:index')
        response = self.client.get(chat_url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('chat/index.html', [t.name for t in response.templates])

    def test_chat_view_creates_conversation(self):
        self.create_authenticated_client()
        Conversation.objects.filter(user=self.user).delete()
        chat_url = reverse('chat:index')
        response = self.client.get(chat_url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Conversation.objects.filter(user=self.user).exists())

    def test_chat_view_with_conversation_id(self):
        self.create_authenticated_client()
        chat_url = reverse('chat:index')
        response = self.client.get(f"{chat_url}?c={self.conversation.id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['active_conversation'], self.conversation)

    def test_clear_chat(self):
        self.create_authenticated_client()
        Message.objects.create(conversation=self.conversation, role='user', content='test')
        clear_url = reverse('chat:clear_chat', args=[self.conversation.id])
        response = self.client.post(clear_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_chat_view_cannot_access_other_user_conversation(self):
        self.create_authenticated_client()
        other_conversation = Conversation.objects.create(user=self.other_user, title='Other Chat')
        chat_url = reverse('chat:index')

        response = self.client.get(f"{chat_url}?c={other_conversation.id}")
        self.assertEqual(response.status_code, 404)

    def test_clear_chat_cannot_clear_other_user_conversation(self):
        self.create_authenticated_client()
        other_conversation = Conversation.objects.create(user=self.other_user)
        Message.objects.create(conversation=other_conversation, role='user', content='test')
        clear_url = reverse('chat:clear_chat', args=[other_conversation.id])

        response = self.client.post(clear_url)
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Message.objects.filter(conversation=other_conversation).exists())

    @patch('chat.views.OpenAIService')
    def test_chat_stream_endpoint(self, mock_service_class):
        self.create_authenticated_client()
        mock_service = Mock()
        mock_service_class.return_value = mock_service
        mock_service.stream_chat_completion.return_value = [
            {'type': 'content', 'content': 'Hello '},
            {'type': 'content', 'content': 'World'}
        ]

        stream_url = reverse('chat:stream', args=[self.conversation.id])
        response = self.client.get(f"{stream_url}?message=test")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/event-stream')

        list(response.streaming_content)

        self.assertTrue(Message.objects.filter(
            conversation=self.conversation,
            role='user',
            content='test'
        ).exists())

        self.assertTrue(Message.objects.filter(
            conversation=self.conversation,
            role='assistant'
        ).exists())

    @patch('chat.views.OpenAIService')
    def test_chat_stream_requires_login(self, mock_service_class):
        stream_url = reverse('chat:stream', args=[self.conversation.id])
        response = self.client.get(f"{stream_url}?message=test")
        self.assertEqual(response.status_code, 302)

    def test_chat_stream_cannot_access_other_user_conversation(self):
        self.create_authenticated_client()
        other_conversation = Conversation.objects.create(user=self.other_user)
        stream_url = reverse('chat:stream', args=[other_conversation.id])

        response = self.client.get(f"{stream_url}?message=test")
        self.assertEqual(response.status_code, 404)


class TestOpenAIService(BaseTestCase):

    def test_get_conversation_messages(self):
        conversation = Conversation.objects.create(user=self.user)
        Message.objects.create(conversation=conversation, role='user', content='Hello')
        Message.objects.create(conversation=conversation, role='assistant', content='Hi')

        with patch('chat.openai_service.OpenAI'):
            service = OpenAIService()
            messages = service.get_conversation_messages(conversation)

        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]['role'], 'user')
        self.assertEqual(messages[1]['role'], 'assistant')

    @patch('chat.openai_service.OpenAI')
    def test_stream_chat_completion(self, mock_openai):
        conversation = Conversation.objects.create(user=self.user)

        mock_client = Mock()
        mock_openai.return_value = mock_client

        mock_chunk = Mock()
        mock_chunk.choices = [Mock()]
        mock_chunk.choices[0].delta = Mock()
        mock_chunk.choices[0].delta.content = 'test'
        mock_chunk.choices[0].delta.tool_calls = None

        mock_client.chat.completions.create.return_value = [mock_chunk]

        service = OpenAIService()
        function_registry = FunctionRegistry()

        chunks = list(service.stream_chat_completion(
            conversation,
            'test message',
            function_registry,
            self.user
        ))

        self.assertGreater(len(chunks), 0)
        call_args = mock_client.chat.completions.create.call_args
        messages = call_args.kwargs['messages']
        self.assertEqual(messages[0]['role'], 'system')
        self.assertIn('todo list assistant', messages[0]['content'])
        self.assertIn('CURRENT STATE', messages[0]['content'])

    @patch('chat.openai_service.OpenAI')
    def test_stream_chat_completion_with_tool_calls(self, mock_openai):
        conversation = Conversation.objects.create(user=self.user)
        Todo.objects.create(user=self.user, name='Shopping')

        mock_client = Mock()
        mock_openai.return_value = mock_client

        mock_tool_call_chunk = Mock()
        mock_tool_call_chunk.choices = [Mock()]
        mock_tool_call_chunk.choices[0].delta = Mock()
        mock_tool_call_chunk.choices[0].delta.content = None
        mock_tool_call_chunk.choices[0].delta.tool_calls = [Mock()]
        mock_tool_call_chunk.choices[0].delta.tool_calls[0].index = 0
        mock_tool_call_chunk.choices[0].delta.tool_calls[0].id = 'call_123'
        mock_tool_call_chunk.choices[0].delta.tool_calls[0].function = Mock()
        mock_tool_call_chunk.choices[0].delta.tool_calls[0].function.name = 'add_task'
        mock_tool_call_chunk.choices[0].delta.tool_calls[0].function.arguments = '{"todo_name":"Shopping","task_content":"milk"}'

        mock_response_chunk = Mock()
        mock_response_chunk.choices = [Mock()]
        mock_response_chunk.choices[0].delta = Mock()
        mock_response_chunk.choices[0].delta.content = 'Task added'
        mock_response_chunk.choices[0].delta.tool_calls = None

        mock_client.chat.completions.create.side_effect = [
            [mock_tool_call_chunk],
            [mock_response_chunk]
        ]

        service = OpenAIService()
        function_registry = FunctionRegistry()

        chunks = list(service.stream_chat_completion(
            conversation,
            'add milk to shopping',
            function_registry,
            self.user
        ))

        chunk_types = [chunk['type'] for chunk in chunks]
        self.assertIn('tool_calls', chunk_types)
        self.assertIn('tool_result', chunk_types)
        self.assertIn('content', chunk_types)
        self.assertEqual(mock_client.chat.completions.create.call_count, 2)


class TestElevenLabsService(TestCase):

    @patch('chat.elevenlabs_service.ElevenLabs')
    def test_transcribe_audio(self, mock_elevenlabs):
        mock_client = Mock()
        mock_elevenlabs.return_value = mock_client

        mock_transcription = Mock()
        mock_transcription.text = 'transcribed text'
        mock_client.speech_to_text.convert.return_value = mock_transcription

        service = ElevenLabsService()

        audio_file = SimpleUploadedFile(
            'test.webm',
            b'fake audio content',
            content_type='audio/webm'
        )

        result = service.transcribe_audio(audio_file)
        self.assertEqual(result, 'transcribed text')

    @patch('chat.elevenlabs_service.ElevenLabs')
    def test_transcribe_audio_handles_errors(self, mock_elevenlabs):
        mock_client = Mock()
        mock_elevenlabs.return_value = mock_client
        mock_client.speech_to_text.convert.side_effect = Exception('API Error')

        service = ElevenLabsService()
        audio_file = SimpleUploadedFile('test.webm', b'fake audio')

        with self.assertRaises(Exception):
            service.transcribe_audio(audio_file)


class TestTranscribeAudioView(BaseTestCase):

    def test_transcribe_requires_login(self):
        transcribe_url = reverse('chat:transcribe')
        response = self.client.post(transcribe_url)
        self.assertEqual(response.status_code, 302)

    def test_transcribe_requires_post(self):
        self.create_authenticated_client()
        transcribe_url = reverse('chat:transcribe')
        response = self.client.get(transcribe_url)
        self.assertEqual(response.status_code, 405)

    @patch('chat.views.ElevenLabsService')
    def test_transcribe_success(self, mock_service_class):
        self.create_authenticated_client()
        mock_service = Mock()
        mock_service_class.return_value = mock_service
        mock_service.transcribe_audio.return_value = 'test transcription'

        audio_file = SimpleUploadedFile('test.webm', b'fake audio')
        transcribe_url = reverse('chat:transcribe')
        response = self.client.post(transcribe_url, {'audio': audio_file})

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['transcription'], 'test transcription')

    def test_transcribe_no_file(self):
        self.create_authenticated_client()
        transcribe_url = reverse('chat:transcribe')
        response = self.client.post(transcribe_url)
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
