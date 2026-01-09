from .models import Todo, Task
from typing import List, Dict, Any
from django.utils import timezone

class TodoService:
    def __init__(self, user):
        self.user = user

    def create_todo(self, args) -> Todo:
        todo = Todo.objects.create(
            user=self.user,
            name=args['name']
        )
        if 'tasks' in args and args['tasks']:
            for task_content in args['tasks']:
                Task.objects.create(todo=todo, content=task_content)
        return todo

    def add_task(self, args) -> Task:
        todo = Todo.objects.get(user=self.user, name__icontains=args['todo_name'])
        task = Task.objects.create(
            todo=todo,
            content=args['task_content']
        )
        return task
    def complete_task(self, args):

        task = Task.objects.filter(
            todo__user=self.user,
            content__icontains=args['task_content']
        ).first()
        if task:
            task.completed = True
            task.completed_at = timezone.now()
            task.save()
        return task

    def delete_task(self, args):
        task = Task.objects.filter(
            todo__user=self.user,
            content__icontains=args['task_content']
        ).first()
        if task:
            task.delete()
        return task
    def delete_todo(self, args):
        todo = Todo.objects.filter(
            user=self.user,
            name__icontains=args['todo_name']
        ).first()
        if todo:
            todo.delete()
            return todo
        return False

    def list_todos(self):
        todos = Todo.objects.filter(user=self.user).prefetch_related('tasks')
        return todos

    def create_multiple_todos(self, todos_data: List[Dict[str, Any]]) -> List[Todo]:
        todos = []
        for todo_data in todos_data:
            todo = Todo.objects.create(user=self.user, name=todo_data['name'])
            if 'tasks' in todo_data and todo_data['tasks']:
                for task_content in todo_data['tasks']:
                    Task.objects.create(todo=todo, content=task_content)
            todos.append(todo)
        return todos

    def add_multiple_tasks(self, todo_name: str, task_contents: List[str]) -> List[Task]:
        todo = Todo.objects.get(user=self.user, name__icontains=todo_name)
        tasks = []
        for content in task_contents:
            task = Task.objects.create(todo=todo, content=content)
            tasks.append(task)
        return tasks

    def edit_task(self, old_content: str, new_content: str):
        task = Task.objects.filter(
            todo__user=self.user,
            content__icontains=old_content
        ).first()
        if task:
            task.content = new_content
            task.save()
        return task

    def delete_multiple_tasks(self, task_contents: List[str]) -> int:
        count = 0
        for content in task_contents:
            tasks = Task.objects.filter(
                todo__user=self.user,
                content__icontains=content
            )
            deleted = tasks.delete()[0]
            count += deleted
        return count

    def delete_multiple_todos(self, todo_names: List[str]) -> int:
        count = 0
        for name in todo_names:
            todos = Todo.objects.filter(
                user=self.user,
                name__icontains=name
            )
            deleted = todos.delete()[0]
            count += deleted
        return count

