const micBtn = document.getElementById('mic-btn');

let mediaRecorder = null;
let audioChunks = [];
let audioStream = null;
let recordingTimer = null;

async function startRecording() {
    try {
        audioStream = await navigator.mediaDevices.getUserMedia({ audio: true });

        mediaRecorder = new MediaRecorder(audioStream);
        audioChunks = [];

        micBtn.classList.add('recording');
        micBtn.onclick = stopRecording;

        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        };

        mediaRecorder.onstop = async () => {
            audioStream.getTracks().forEach(track => track.stop());

            const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });

            micBtn.classList.remove('recording');
            micBtn.onclick = startRecording;

            if (recordingTimer) {
                clearTimeout(recordingTimer);
                recordingTimer = null;
            }

            audioStream = null;
            mediaRecorder = null;
            audioChunks = [];

            if (audioBlob.size > 0) {
                await sendAudioToBackend(audioBlob);
            }
        };

        mediaRecorder.start(1000);

        recordingTimer = setTimeout(() => {
            stopRecording();
        }, 30000);

    } catch (error) {
        alert('Nie można uruchomić mikrofonu. Sprawdź uprawnienia.');
        micBtn.classList.remove('recording');
    }
}

function stopRecording() {
    if (mediaRecorder && mediaRecorder.state === 'recording') {
        mediaRecorder.requestData();
        mediaRecorder.stop();
    }
}

async function sendAudioToBackend(audioBlob) {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.webm');

    try {
        const response = await fetch('/transcribe/', {
            method: 'POST',
            body: formData,
            headers: {
                'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]')?.value || ''
            }
        });

        if (!response.ok) {
            throw new Error(`HTTP error ${response.status}`);
        }

        const data = await response.json();

        if (data.transcription) {
            const messageInput = document.getElementById('message-input');
            const currentText = messageInput.value;
            messageInput.value = currentText + (currentText ? ' ' : '') + data.transcription;
            messageInput.focus();
        } else if (data.error) {
            alert('Błąd transkrypcji: ' + data.error);
        }

    } catch (error) {
        alert('Nie udało się transkrybować audio. Spróbuj ponownie.');
    }
}

micBtn.onclick = startRecording;
