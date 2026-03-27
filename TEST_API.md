# Test API Student Schedule v2

## Accesso a HA
- URL: http://localhost:9123/
- Port: 9123 (non 8123)

## Step 1: Ottieni il token Long-Lived
1. Vai su http://localhost:9123/profile
2. Scorri in fondo a "Long-Lived Access Tokens"
3. Clicca "Create Token" e copia il token generato

## Step 2: Test via PowerShell
```powershell
# Apri PowerShell e naviga a questa cartella
cd c:\Users\ricca\Development\student-schedule-card

# Edita test_api.ps1 e sostituisci YOUR_LONG_LIVED_ACCESS_TOKEN con il token vero
# Poi esegui:
.\test_api.ps1
```

## Step 3: Test via curl (alternativa)
```powershell
# Users endpoint
curl -k -X GET `
  -H "Authorization: Bearer YOUR_TOKEN" `
  http://localhost:9123/api/student_schedule_v2/users

# Events endpoint
curl -k -X GET `
  -H "Authorization: Bearer YOUR_TOKEN" `
  http://localhost:9123/api/student_schedule_v2/events
```

## Risultato atteso
Se tutto è ok, dovresti ricevere JSON con:
- Array di utenti (users)
- Array di eventi (events) con campi: id, user_id, title, start_at, end_at, status, ecc.

## Se errore 404
- Verifica che la custom component `student_schedule_v2` sia caricata
- Controlla i log di HA: Settings > System > Logs
- Cerca "student_schedule_v2" negli errori

## Se errore 401
- Token non valido o scaduto
- Ricreane uno nuovo da /profile

Buon test! 🚀
