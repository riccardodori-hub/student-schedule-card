# Test Webhook Student Schedule v2.0

## Test Manuale Webhook

### Comando cURL
```bash
curl -X POST http://localhost:8123/api/student_schedule_v2/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "title": "Test Evento da Webhook",
    "description": "Questo evento è stato creato automaticamente via webhook",
    "start_at": "2024-01-15 14:00:00",
    "end_at": "2024-01-15 15:30:00",
    "category": "extra",
    "notify_before": 30,
    "notify_channels": ["mobile"],
    "status": "scheduled"
  }'
```

### Risposta Attesa
```json
{
  "success": true,
  "event_id": 123
}
```

## Test con PowerShell

```powershell
# Test webhook creation
$body = @{
    user_id = 1
    title = "Test PowerShell Webhook"
    description = "Evento creato da PowerShell"
    start_at = "2024-01-15 16:00:00"
    end_at = "2024-01-15 17:00:00"
    category = "general"
    notify_before = 15
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8123/api/student_schedule_v2/webhook" `
    -Method POST `
    -Body $body `
    -ContentType "application/json"
```

## Test con Python

```python
import requests
import json

# Test webhook
webhook_data = {
    "user_id": 1,
    "title": "Test Python Webhook",
    "description": "Evento creato da Python script",
    "start_at": "2024-01-15 18:00:00",
    "end_at": "2024-01-15 19:00:00",
    "category": "school",
    "notify_before": 60
}

response = requests.post(
    "http://localhost:8123/api/student_schedule_v2/webhook",
    json=webhook_data
)

print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
```

## Test Notifiche

### Test Notifica Manuale
```bash
curl -X POST http://localhost:8123/api/student_schedule_v2/notify \
  -H "Authorization: Bearer TUO_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "title": "Test Notifica",
    "message": "Questa è una notifica di test dal sistema Student Schedule"
  }'
```

## Verifica Database

### Controlla Eventi Creati
```sql
SELECT * FROM schedule_events
WHERE title LIKE '%webhook%'
ORDER BY created_at DESC;
```

### Controlla Notifiche
```sql
SELECT * FROM schedule_notifications
ORDER BY sent_at DESC
LIMIT 10;
```

## Debug

### Controlla Logs HA
```bash
tail -f /config/home-assistant.log | grep student_schedule
```

### Test Health Check
```bash
curl http://localhost:8123/api/student_schedule_v2/health
```

### Verifica Token JWT
Il token JWT è valido fino al 2089. Se necessario, rigenerarlo:

```python
import jwt
import datetime

# Genera nuovo token
payload = {
    'iss': 'f468d3106ac14615bc2cc4cd1c9101e4',
    'iat': datetime.datetime.utcnow(),
    'exp': datetime.datetime.utcnow() + datetime.timedelta(days=365*65)  # 65 anni
}

new_token = jwt.encode(payload, 'your-secret-key', algorithm='HS256')
print(new_token)
```</content>
<parameter name="filePath">c:\Users\ricca\Development\student-schedule-card\WEBHOOK_TEST_EXAMPLES.ps1