from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Task, Todo
from .services import TodoService


class BaseTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='testuser',
            password='testpass'
        )

    def create_authenticated_client(self):
        self.client.login(username='testuser', password='testpass')
        return self.client


class TestTodoService(BaseTestCase):

    def setUp(self):
        self.todo_service = TodoService(self.user)

    def test_create_todo(self):
        todo = self.todo_service.create_todo({'name': 'Shopping'})

        self.assertIsNotNone(todo)
        self.assertEqual(todo.name, 'Shopping')
        self.assertEqual(todo.user, self.user)

    def test_create_todo_with_tasks(self):
        todo = self.todo_service.create_todo({
            'name': 'Shopping',
            'tasks': ['milk', 'bread']
        })

        self.assertEqual(todo.tasks.count(), 2)
        self.assertTrue(todo.tasks.filter(content='milk').exists())

    def test_add_task(self):
        todo = Todo.objects.create(user=self.user, name='Work')

        task = self.todo_service.add_task({
            'todo_name': 'Work',
            'task_content': 'Review PR'
        })

        self.assertEqual(task.todo, todo)
        self.assertEqual(task.content, 'Review PR')

    def test_complete_task(self):
        todo = Todo.objects.create(user=self.user, name='Work')
        task = Task.objects.create(todo=todo, content='Review PR')

        self.todo_service.complete_task({'task_content': 'Review PR'})

        task.refresh_from_db()
        self.assertTrue(task.completed)
        self.assertIsNotNone(task.completed_at)

    def test_delete_task(self):
        todo = Todo.objects.create(user=self.user, name='Work')
        Task.objects.create(todo=todo, content='Review PR')

        self.todo_service.delete_task({'task_content': 'Review PR'})

        self.assertFalse(Task.objects.filter(content='Review PR').exists())

    def test_delete_todo(self):
        Todo.objects.create(user=self.user, name='Work')

        result = self.todo_service.delete_todo({'todo_name': 'Work'})

        self.assertIsNotNone(result)
        self.assertFalse(Todo.objects.filter(name='Work').exists())

    def test_list_todos(self):
        Todo.objects.create(user=self.user, name='Work')
        Todo.objects.create(user=self.user, name='Home')

        todos = self.todo_service.list_todos()

        self.assertEqual(todos.count(), 2)

    def test_add_multiple_tasks(self):
        todo = Todo.objects.create(user=self.user, name='Shopping')

        tasks = self.todo_service.add_multiple_tasks('Shopping', ['milk', 'bread', 'eggs'])

        self.assertEqual(len(tasks), 3)
        self.assertEqual(todo.tasks.count(), 3)

    def test_edit_task(self):
        todo = Todo.objects.create(user=self.user, name='Work')
        task = Task.objects.create(todo=todo, content='Old content')

        self.todo_service.edit_task('Old content', 'New content')

        task.refresh_from_db()
        self.assertEqual(task.content, 'New content')

    def test_delete_multiple_tasks(self):
        todo = Todo.objects.create(user=self.user, name='Shopping')
        Task.objects.create(todo=todo, content='milk')
        Task.objects.create(todo=todo, content='bread')

        count = self.todo_service.delete_multiple_tasks(['milk', 'bread'])

        self.assertEqual(count, 2)
        self.assertEqual(todo.tasks.count(), 0)

    def test_create_multiple_todos(self):
        todos_data = [
            {'name': 'Shopping', 'tasks': ['milk', 'bread']},
            {'name': 'Work', 'tasks': ['review PR']},
            {'name': 'Home'}
        ]

        todos = self.todo_service.create_multiple_todos(todos_data)

        self.assertEqual(len(todos), 3)
        self.assertEqual(Todo.objects.filter(user=self.user).count(), 3)

        shopping = Todo.objects.get(user=self.user, name='Shopping')
        self.assertEqual(shopping.tasks.count(), 2)

        home = Todo.objects.get(user=self.user, name='Home')
        self.assertEqual(home.tasks.count(), 0)

    def test_delete_multiple_todos(self):
        Todo.objects.create(user=self.user, name='Shopping')
        Todo.objects.create(user=self.user, name='Work')
        Todo.objects.create(user=self.user, name='Home')

        count = self.todo_service.delete_multiple_todos(['Shopping', 'Work'])

        self.assertEqual(count, 2)
        self.assertEqual(Todo.objects.filter(user=self.user).count(), 1)
        self.assertTrue(Todo.objects.filter(user=self.user, name='Home').exists())


class TestTodoView(BaseTestCase):

    def test_list_todos_requires_login(self):
        list_url = reverse('todos:list')
        response = self.client.get(list_url)
        self.assertEqual(response.status_code, 302)

    def test_list_todos_success(self):
        self.create_authenticated_client()
        todo = Todo.objects.create(user=self.user, name='Work')
        Task.objects.create(todo=todo, content='Task 1')

        list_url = reverse('todos:list')
        response = self.client.get(list_url)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('todos', data)
        self.assertEqual(len(data['todos']), 1)
        self.assertEqual(data['todos'][0]['name'], 'Work')

    def test_list_todos_empty(self):
        self.create_authenticated_client()

        list_url = reverse('todos:list')
        response = self.client.get(list_url)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data['todos']), 0)
