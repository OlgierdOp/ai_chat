# AI Chat - Todo Assistant

Aplikacja Django z chatbotem AI do zarządzania listami todo. Obsługuje głosowe wiadomości (transkrypcja przez ElevenLabs) i streaming odpowiedzi OpenAI.

## Wymagane klucze API (.env)
```
SECRET_KEY=django-secret-key
OPENAI_API_KEY=sk-...
ELEVENLABS_API_KEY=...
DEBUG=True
```

## Uruchomienie
```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Testy
```bash
python manage.py test
```
