from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import Todo
from .services import TodoService
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


@login_required
def list_todos_api(request):

    try:
        todo_service = TodoService(request.user)
        todos = todo_service.list_todos()

        result = [
            {
                'id': todo.id,
                'name': todo.name,
                'tasks': list(todo.tasks.values('id', 'content', 'completed')) 
            }
            for todo in todos
        ]
    except Exception as e:
        logger.error(e)
        return JsonResponse({'error': str(e)}, status=500)

    return JsonResponse({'todos': result})
