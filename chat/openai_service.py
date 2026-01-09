import json
from openai import OpenAI
from django.conf import settings


class OpenAIService:
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def get_conversation_messages(self, conversation):
        messages = []
        for msg in conversation.messages.all():
            if msg.role in ['user', 'assistant', 'system']:
                messages.append({'role': msg.role, 'content': msg.content})
        return messages

    def stream_chat_completion(self, conversation, user_message, function_registry, user):
        messages = self.get_conversation_messages(conversation)

        todos_context = function_registry.list_todos({}, user)

        formatted_context = []
        if todos_context.get('todos'):
            for todo in todos_context['todos']:
                formatted_context.append(f"\nTodo: {todo['name']} (ID: {todo['id']})")
                if todo['tasks']:
                    formatted_context.append("  Tasks:")
                    for task in todo['tasks']:
                        status = "[DONE]" if task['completed'] else "[TODO]"
                        formatted_context.append(f"    {status} {task['content']} (ID: {task['id']})")

        context_str = '\n'.join(formatted_context) if formatted_context else "No todos yet."

        system_message = f'''You are a todo list assistant, you help user manage todolist and tasks. You can only call ONE function per response.

VALIDATION STEPS:
    1. If user asks you about something else than todolist or tasks answer 'Nie mogę ci w tym pomóc jestem asystentem todolisty'
       Don't response with this statement blindly 
       Don't rely on single message!
       Remember that user's message might need context from previous messages to determine if it is about todolist or tasks
       Don't rely purely on keywords todo or tasks or something similar but on entire context you have
    2. Then next step is to determine if user wants to do batch like operations with multiple objects or single operation

Examples:
- Single: "add milk" use add_task
- Multiple: "add milk, bread, eggs" use add_tasks_batch

CURRENT STATE (with IDs):
{context_str}

IMPORTANT - Using IDs in batch operations:
When user says "delete tomatoes" or "complete milk":
1. Find the task content in the list above (e.g., "pomidory" or "mleko")
2. Take its ID from the list
3. Use that ID in batch operations (delete_tasks_batch with task_ids=[ID])

Example: If user says "delete milk and bread", find IDs for tasks with content "milk" and "bread" from above, then call delete_tasks_batch with those IDs.'''

        if not messages or messages[0].get('role') != 'system':
            messages.insert(0, {'role': 'system', 'content': system_message})
        else:
            messages[0]['content'] = system_message

        messages.append({'role': 'user', 'content': user_message})

        stream = self.client.chat.completions.create(
            model='gpt-4o',
            messages=messages,
            tools=function_registry.get_tools(),
            stream=True
        )

        tool_calls = []

        for chunk in stream:
            delta = chunk.choices[0].delta

            if delta.content:
                yield {'type': 'content', 'content': delta.content}

            if delta.tool_calls:
                for tc in delta.tool_calls:
                    if tc.index >= len(tool_calls):
                        tool_calls.append({'id': tc.id, 'type': 'function', 'function': {'name': tc.function.name, 'arguments': ''}})
                    if tc.function.arguments:
                        tool_calls[tc.index]['function']['arguments'] += tc.function.arguments

        if tool_calls:
            tc = tool_calls[0]
            yield {'type': 'tool_calls', 'tool_calls': [tc]}

            result = function_registry.execute_function(tc['function']['name'], json.loads(tc['function']['arguments']), user)
            yield {'type': 'tool_result', 'function': tc['function']['name'], 'result': result}

            messages.append({'role': 'assistant', 'tool_calls': [tc]})
            messages.append({'role': 'tool', 'tool_call_id': tc['id'], 'content': json.dumps(result)})

            stream = self.client.chat.completions.create(model='gpt-4o', messages=messages, stream=True)

            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield {'type': 'content', 'content': chunk.choices[0].delta.content}
