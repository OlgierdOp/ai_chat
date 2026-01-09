async function loadTodos() {
    try {
        const response = await fetch('/api/todos/');
        const data = await response.json();

        const container = document.getElementById('todos-container');
        container.innerHTML = '';

        if (data.todos && data.todos.length > 0) {
            data.todos.forEach(todo => {
                const todoEl = document.createElement('div');
                todoEl.className = 'todo-item';

                const nameEl = document.createElement('div');
                nameEl.className = 'todo-name';
                nameEl.textContent = todo.name;
                todoEl.appendChild(nameEl);

                if (todo.tasks && todo.tasks.length > 0) {
                    todo.tasks.forEach(task => {
                        const taskEl = document.createElement('div');
                        taskEl.className = 'task-item';
                        if (task.completed) {
                            taskEl.classList.add('task-completed');
                        }
                        taskEl.textContent = task.completed ? `✓ ${task.content}` : `○ ${task.content}`;
                        todoEl.appendChild(taskEl);
                    });
                }

                container.appendChild(todoEl);
            });
        } else {
            container.innerHTML = '<div>No todos yet</div>';
        }
    } catch (error) {
        console.error('Error loading todos:', error);
    }
}

loadTodos();
