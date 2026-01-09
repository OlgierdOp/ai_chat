from django.contrib import admin
from .models import Todo, Task


@admin.register(Todo)
class TodoAdmin(admin.ModelAdmin):
    pass


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    pass
