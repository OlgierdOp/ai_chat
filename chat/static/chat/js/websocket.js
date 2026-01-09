const messagesDiv = document.getElementById('messages');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');

let currentMessage = null;
let eventSource = null;

function sendMessage() {
    const message = messageInput.value.trim();
    if (!message) return;

    const userMessage = document.createElement('div');
    userMessage.className = 'message message-user';
    userMessage.innerHTML = `<div class="message-content">${message}</div>`;
    messagesDiv.appendChild(userMessage);

    messageInput.value = '';
    currentMessage = null;
    messagesDiv.scrollTop = messagesDiv.scrollHeight;

    if (eventSource) {
        eventSource.close();
    }

    eventSource = new EventSource(`/stream/${CONVERSATION_ID}/?message=${encodeURIComponent(message)}`);

    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);

        if (data.type === 'content') {
            if (!currentMessage) {
                currentMessage = document.createElement('div');
                currentMessage.className = 'message message-assistant';
                currentMessage.innerHTML = '<div class="message-content"></div>';
                messagesDiv.appendChild(currentMessage);
            }

            const contentDiv = currentMessage.querySelector('.message-content');
            contentDiv.textContent += data.content;
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        else if (data.type === 'tool_calls') {
            const toolIndicator = document.createElement('div');
            toolIndicator.className = 'tool-indicator';
            toolIndicator.textContent = `Executing: ${data.tool_calls[0].function.name}`;
            messagesDiv.appendChild(toolIndicator);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        else if (data.type === 'tool_result') {
            loadTodos();
            currentMessage = null;
        }
    };

    eventSource.onerror = () => {
        eventSource.close();
        currentMessage = null;
    };
}

sendBtn.addEventListener('click', sendMessage);

messageInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

document.getElementById('clear-chat-btn').addEventListener('click', () => {
    if (confirm('Are you sure you want to clear all messages?')) {
        fetch(`/clear-chat/${CONVERSATION_ID}/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]')?.value || ''
            }
        }).then(() => {
            messagesDiv.innerHTML = '';
        });
    }
});
