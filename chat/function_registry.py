from todos.models import Todo, Task
from django.db.models import Q


class FunctionRegistry:
    def __init__(self):
        self.functions = {
            'create_todo': self.create_todo,
            'edit_todo': self.edit_todo,
            'delete_todo': self.delete_todo,
            'add_task': self.add_task,
            'add_tasks_batch': self.add_tasks_batch,
            'edit_task': self.edit_task,
            'delete_task': self.delete_task,
            'delete_tasks_batch': self.delete_tasks_batch,
            'complete_task': self.complete_task,
            'complete_tasks_batch': self.complete_tasks_batch,
            'list_todos': self.list_todos,
        }

    def get_tools(self):
        return [
            {
                'type': 'function',
                'function': {
                    'name': 'create_todo',
                    'description': 'Create a new todo list',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'name': {
                                'type': 'string',
                                'description': 'Name of the todo list'
                            }
                        },
                        'required': ['name']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'edit_todo',
                    'description': 'Edit todo list name',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'old_name': {
                                'type': 'string',
                                'description': 'Current todo list name'
                            },
                            'new_name': {
                                'type': 'string',
                                'description': 'New todo list name'
                            }
                        },
                        'required': ['old_name', 'new_name']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'delete_todo',
                    'description': 'Delete an entire todo list with all its tasks',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'todo_name': {
                                'type': 'string',
                                'description': 'Name of the todo list to delete'
                            }
                        },
                        'required': ['todo_name']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'add_task',
                    'description': 'Add a task to a todo list',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'todo_name': {
                                'type': 'string',
                                'description': 'Name of the todo list to add the task to'
                            },
                            'task_content': {
                                'type': 'string',
                                'description': 'Content of the task'
                            }
                        },
                        'required': ['todo_name', 'task_content']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'add_tasks_batch',
                    'description': 'Add multiple tasks to a todo list at once',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'todo_name': {
                                'type': 'string',
                                'description': 'Name of the todo list to add the tasks to'
                            },
                            'tasks': {
                                'type': 'array',
                                'description': 'Array of task contents to add',
                                'items': {
                                    'type': 'string'
                                }
                            }
                        },
                        'required': ['todo_name', 'tasks']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'edit_task',
                    'description': 'Edit task content',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'old_content': {
                                'type': 'string',
                                'description': 'Current task content'
                            },
                            'new_content': {
                                'type': 'string',
                                'description': 'New task content'
                            }
                        },
                        'required': ['old_content', 'new_content']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'delete_task',
                    'description': 'Delete a specific task from a todo list',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'task_content': {
                                'type': 'string',
                                'description': 'Content of the task to delete'
                            }
                        },
                        'required': ['task_content']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'delete_tasks_batch',
                    'description': 'Delete multiple tasks at once by their IDs',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'task_ids': {
                                'type': 'array',
                                'description': 'Array of task IDs to delete',
                                'items': {
                                    'type': 'integer'
                                }
                            }
                        },
                        'required': ['task_ids']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'complete_task',
                    'description': 'Mark a task as completed',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'task_content': {
                                'type': 'string',
                                'description': 'Content of the task to complete'
                            }
                        },
                        'required': ['task_content']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'complete_tasks_batch',
                    'description': 'Mark multiple tasks as completed by their IDs',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'task_ids': {
                                'type': 'array',
                                'description': 'Array of task IDs to mark as completed',
                                'items': {
                                    'type': 'integer'
                                }
                            }
                        },
                        'required': ['task_ids']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'list_todos',
                    'description': 'List all todo lists with their tasks',
                    'parameters': {
                        'type': 'object',
                        'properties': {}
                    }
                }
            }
        ]

    def execute_function(self, function_name, arguments, user):
        if function_name in self.functions:
            return self.functions[function_name](arguments, user)
        return {'error': 'Function not found'}

    def create_todo(self, args, user):
        try:
            todo = Todo.objects.create(user=user, name=args['name'])
            return {'success': True, 'todo_id': todo.id, 'name': todo.name}
        except Exception as e:
            return {'error': str(e)}

    def edit_todo(self, args, user):
        try:
            todo = Todo.objects.filter(user=user, name__icontains=args['old_name']).first()
            if not todo:
                return {'error': 'Todo list not found'}
            todo.name = args['new_name']
            todo.save(update_fields=['name'])
            return {'success': True, 'todo_id': todo.id, 'new_name': todo.name}
        except Exception as e:
            return {'error': str(e)}

    def delete_todo(self, args, user):
        try:
            todo = Todo.objects.filter(user=user, name__icontains=args['todo_name']).first()
            if not todo:
                return {'error': 'Todo list not found'}
            name = todo.name
            todo.delete()
            return {'success': True, 'deleted_todo': name}
        except Exception as e:
            return {'error': str(e)}

    def add_task(self, args, user):
        try:
            todo = Todo.objects.get(user=user, name__icontains=args['todo_name'])
            task = Task.objects.create(todo=todo, content=args['task_content'])
            return {'success': True, 'task_id': task.id, 'content': task.content}
        except Todo.DoesNotExist:
            return {'error': 'Todo list not found'}
        except Exception as e:
            return {'error': str(e)}

    def add_tasks_batch(self, args, user):
        try:
            todo = Todo.objects.get(user=user, name__icontains=args['todo_name'])
            tasks = args.get('tasks', [])

            if not tasks:
                return {'error': 'No tasks provided'}

            task_objects = [Task(todo=todo, content=task_content) for task_content in tasks]
            created = Task.objects.bulk_create(task_objects)

            return {
                'success': True,
                'todo_name': todo.name,
                'tasks_added': len(created),
                'tasks': [{'id': task.id, 'content': task.content} for task in created]
            }
        except Todo.DoesNotExist:
            return {'error': 'Todo list not found'}
        except Exception as e:
            return {'error': str(e)}

    def edit_task(self, args, user):
        try:
            task = Task.objects.filter(todo__user=user, content__icontains=args['old_content']).first()
            if not task:
                return {'error': 'Task not found'}
            task.content = args['new_content']
            task.save(update_fields=['content'])
            return {'success': True, 'task_id': task.id, 'new_content': task.content}
        except Exception as e:
            return {'error': str(e)}

    def delete_task(self, args, user):
        try:
            task = Task.objects.filter(todo__user=user, content__icontains=args['task_content']).first()
            if not task:
                return {'error': 'Task not found'}
            task.delete()
            return {'success': True}
        except Exception as e:
            return {'error': str(e)}

    def delete_tasks_batch(self, args, user):
        try:
            task_ids = args.get('task_ids', [])

            if not task_ids:
                return {'error': 'No task IDs provided', 'success': False}

            deleted_count, _ = Task.objects.filter(id__in=task_ids, todo__user=user).delete()

            if deleted_count == 0:
                return {
                    'success': False,
                    'error': f'No tasks deleted. Tasks with IDs {task_ids} not found or not owned by you.',
                    'tasks_deleted': 0
                }

            return {
                'success': True,
                'tasks_deleted': deleted_count,
                'message': f'Successfully deleted {deleted_count} tasks'
            }
        except Exception as e:
            return {'error': str(e), 'success': False}

    def complete_task(self, args, user):
        try:
            task = Task.objects.filter(todo__user=user, content__icontains=args['task_content']).first()
            if not task:
                return {'error': 'Task not found'}
            task.completed = True
            task.save(update_fields=['completed'])
            return {'success': True, 'task_id': task.id}
        except Exception as e:
            return {'error': str(e)}

    def complete_tasks_batch(self, args, user):
        try:
            task_ids = args.get('task_ids', [])

            if not task_ids:
                return {'error': 'No task IDs provided', 'success': False}

            updated_count = Task.objects.filter(id__in=task_ids, todo__user=user).update(completed=True)

            if updated_count == 0:
                return {
                    'success': False,
                    'error': f'No tasks completed. Tasks with IDs {task_ids} not found or not owned by you.',
                    'tasks_completed': 0
                }

            return {
                'success': True,
                'tasks_completed': updated_count,
                'message': f'Successfully completed {updated_count} tasks'
            }
        except Exception as e:
            return {'error': str(e), 'success': False}

    def list_todos(self, args, user):
        try:
            todos = Todo.objects.filter(user=user).prefetch_related('tasks')
            result = []
            for todo in todos:
                tasks = [
                    {'id': task.id, 'content': task.content, 'completed': task.completed}
                    for task in todo.tasks.all()
                ]
                result.append({'id': todo.id, 'name': todo.name, 'tasks': tasks})
            return {'todos': result}
        except Exception as e:
            return {'error': str(e)}
