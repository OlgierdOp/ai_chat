from django.urls import path
from . import views

app_name = 'todos'

urlpatterns = [
    path('', views.list_todos_api, name='list'),
]
