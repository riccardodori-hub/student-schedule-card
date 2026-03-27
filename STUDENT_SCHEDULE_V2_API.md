# Student Schedule Card 2.0 - API + Installazione (Home Assistant)

## 1. Panorama generale
Questa guida crea:
- database MariaDB per schedule (già fatto in `student_schedule_schema.sql`)
- backend API in Home Assistant (custom component + REST endpoints)
- scheduler notifiche con Node-RED e/o HA automation
- frontend Lovelace app-like per visione e gestione

> Nota: non modificare l’attuale file JavaScript esistente; questa versione sarà una soluzione separata (nome `student_schedule_v2`).

---

## 2. Requisiti minimi
- Home Assistant installato (core 2025+)
- MariaDB add-on attivo e con database `student_schedule`
- Node-RED add-on (opzionale ma raccomandato)
- Accesso editor file (`config` folder) o Samba/SSH

---

## 3. Creare l’integrazione custom API
### 3.1. Struttura cartelle
Nel folder `config/custom_components`, crea:
```
config/custom_components/student_schedule_v2/
  __init__.py
  manifest.json
  strings.json
  api.py
  services.yaml
```

### 3.2. `manifest.json`
```json
{
  "domain": "student_schedule_v2",
  "name": "Student Schedule v2",
  "version": "1.0.0",
  "documentation": "",
  "requirements": ["aiomysql==0.1.0"],
  "dependencies": ["http"],
  "codeowners": []
}
```

### 3.3. `__init__.py`
```python
from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client
from .api import async_setup_api

DOMAIN = "student_schedule_v2"

async def async_setup(hass: HomeAssistant, config: dict):
    hass.data[DOMAIN] = {}

    # Setup simple config (da /config/configuration.yaml, example sotto)
    conf = config.get(DOMAIN, {})
    hass.data[DOMAIN]["db_config"] = {
        "host": conf.get("db_host", "localhost"),
        "port": conf.get("db_port", 3306),
        "user": conf.get("db_user", "homeassistant"),
        "password": conf.get("db_password", ""),
        "db": conf.get("db_name", "student_schedule"),
    }

    # registra API endpoint
    await async_setup_api(hass)

    return True
```

### 3.4. `api.py`
```python
import json
from aiohttp import web
import aiomysql
from homeassistant.core import HomeAssistant
from homeassistant.components.http import HomeAssistantView
from . import DOMAIN

async def get_db_pool(hass: HomeAssistant):
    cfg = hass.data[DOMAIN]["db_config"]
    return await aiomysql.create_pool(
        host=cfg["host"], port=cfg["port"], user=cfg["user"],
        password=cfg["password"], db=cfg["db"], autocommit=True
    )

class ScheduleEventsView(HomeAssistantView):
    url = "/api/student_schedule_v2/events"
    name = "api:student_schedule_v2:events"
    requires_auth = True

    async def get(self, request):
        hass = request.app["hass"]
        pool = await get_db_pool(hass)
        payload = []

        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute("SELECT e.*, u.name as user_name FROM schedule_events e JOIN schedule_users u ON u.id = e.user_id WHERE e.is_active = 1 ORDER BY e.start_at")
                events = await cur.fetchall()
                payload = [dict(row) for row in events]

        return web.json_response(payload)

class ScheduleUsersView(HomeAssistantView):
    url = "/api/student_schedule_v2/users"
    name = "api:student_schedule_v2:users"
    requires_auth = True

    async def get(self, request):
        hass = request.app["hass"]
        pool = await get_db_pool(hass)

        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute("SELECT * FROM schedule_users WHERE is_active = 1")
                users = await cur.fetchall()

        return web.json_response([dict(row) for row in users])

async def async_setup_api(hass: HomeAssistant):
    hass.http.register_view(ScheduleEventsView())
    hass.http.register_view(ScheduleUsersView())
```

### 3.5. `services.yaml` (opzionale per chiamate service)
```yaml
create_event:
  description: "Crea un evento nel calendario"
  fields:
    title:
      description: "Titolo dell'evento"
      example: "Lezione di inglese"
    user_id:
      description: "ID utente"
      example: 1
```

---

## 4. Configurazione `configuration.yaml`
Aggiungi (o sostituisci) con i tuoi parametri DB:
```yaml
student_schedule_v2:
  db_host: localhost
  db_port: 3306
  db_name: student_schedule
  db_user: homeassistant
  db_password: YOUR_DB_PASSWORD
```

Poi riavvia Home Assistant.

---

## 5. Verifica API
Dopo riavvio:
- `GET /api/student_schedule_v2/users`
- `GET /api/student_schedule_v2/events`

Esempio curl (da comando in rete locale):
```bash
curl -k -X GET -H "Authorization: Bearer YOUR_LONG_LIVED_ACCESS_TOKEN" http://<HA_HOST>:8123/api/student_schedule_v2/events
```

---

## 6. Scheduler notifiche (Node-RED)
### 6.1. In Node-RED installare:
- node-red-contrib-mysql
- node-red-node-watson (opzionale / TTS)
- node-red-dashboard (opzionale)

### 6.2. Flusso base
1) `inject` ogni minuto
2) `mysql` (SELECT eventi imminenti):
```sql
SELECT e.id, e.title, e.start_at, e.notify_before, u.notify_service, u.tts_media_player
FROM schedule_events e
JOIN schedule_users u ON u.id = e.user_id
WHERE e.is_active=1
  AND e.start_at BETWEEN NOW() AND DATE_ADD(NOW(), INTERVAL 30 MINUTE)
  AND NOT EXISTS (
      SELECT 1 FROM schedule_notifications n WHERE n.event_id=e.id AND n.status='sent' AND n.channel='mobile'
  )
```
3) `function` (crea payload, separa canali)
4) `call-service` Home Assistant per `notify`, `tts`, `persistent_notification`
5) `mysql` INSERT in `schedule_notifications`

### 6.3. Esempio function script Node-RED
```js
msg.payload.forEach(event => {
    const notification = {
        event_id: event.id,
        user_id: event.user_id,
        scheduled_at: new Date().toISOString().slice(0,19).replace('T',' '),
        status: 'sent',
        channel: 'mobile',
        payload: JSON.stringify(event)
    };
    // generare più messaggi su differenti canali
});
return [msg];
```

---

## 7. Frontend “pagina dedicata” (Lovelace separata)
### 7.1. Crea nuova dashboard + scheda `iframe`
- Template HTML `/local/student_schedule_v2/index.html`
- Chiamate AJAX a API endpoint.

### 7.2. Struttura minima `index.html`
```html
<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Student Schedule 2.0</title>
  <style>
    body { font-family: sans-serif; margin: 0; padding: 0; }
    table { width: 100%; border-collapse: collapse; }
    th, td { border: 1px solid #ccc; padding: 8px; }
    .now { background: #e0ffe0; }
  </style>
</head>
<body>
  <h1>Student Schedule 2.0</h1>
  <div id="filters">
    <label>Utente: <select id="userFilter"></select></label>
    <label>Giorno: <input type="date" id="dateFilter"/></label>
  </div>
  <div id="tableContainer"></div>

  <script>
    const token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJmNDY4ZDMxMDZhYzE0NmI1YmNiY2M0Y2QxYzkxMDFlNCIsImlhdCI6MTc3NDYwODE1MSwiZXhwIjoyMDg5OTY4MTUxfQ.a0xa_oDlGkhMxjWgFsPuTTRQNBelNC0ATJJRQLLpsYM';

    async function fetchJSON(url) {
      const res = await fetch(url, { headers: { 'Authorization': 'Bearer ' + token } });
      return res.json();
    }

    async function render() {
      const users = await fetchJSON('/api/student_schedule_v2/users');
      const events = await fetchJSON('/api/student_schedule_v2/events');
      const userFilter = document.getElementById('userFilter').value;
      const dateFilter = document.getElementById('dateFilter').value;

      let filtered = events;
      if (userFilter) filtered = filtered.filter(e => e.user_id == userFilter);
      if (dateFilter) filtered = filtered.filter(e => e.start_at.startsWith(dateFilter));

      const table = document.createElement('table');
      table.innerHTML = '<tr><th>Utente</th><th>Evento</th><th>Inizio</th><th>Fine</th><th>Stato</th></tr>';
      filtered.forEach(e => {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${e.user_name}</td><td>${e.title}</td><td>${e.start_at}</td><td>${e.end_at}</td><td>${e.status}</td>`;
        table.appendChild(tr);
      });
      document.getElementById('tableContainer').innerHTML = '';
      document.getElementById('tableContainer').append(table);
    }

    async function init() {
      const users = await fetchJSON('/api/student_schedule_v2/users');
      const select = document.getElementById('userFilter');
      select.innerHTML = '<option value="">Tutti</option>' + users.map(u => `<option value="${u.id}">${u.name}</option>`).join('');

      document.getElementById('userFilter').onchange = render;
      document.getElementById('dateFilter').onchange = render;
      await render();
      setInterval(render, 60000);
    }

    init();
  </script>
</body>
</html>
```

### 7.3. Pubblica su Lovelace (scheda `iframe`)
```yaml
type: iframe
url: /local/student_schedule_v2/index.html
title: Student Schedule 2.0
aspect_ratio: 50%

# Oppure con custom: "iframe" + token pass
```

---

## 8. Spiegazioni e buon uso
- L’API usa autenticazione Home Assistant (Long-Lived Token)
- Tutte le scritture CRUD in DB via Node-RED / HA Service: da creare su richiesta
- Il frontend è separato, aggiornabile con fetch su endpoint REST
- Le notifiche sono indipendenti dallo stato della pagina

---

## 9. Avanzate: CRUD + update nel backend
-  `/api/student_schedule_v2/events` (GET, POST)
-  `/api/student_schedule_v2/events/{id}` (PUT, DELETE)
-  `schedule_notifications` per tracking

### Note di sicurezza
- proteggi con `ssl` (HTTPS)
- controlla i permessi utenti in Home Assistant
- filtri input da validare bene lato server e Node-RED

---

## 10. Ulteriori passi consigliati
1. provare la query per riempire il flusso Node-RED e test call-service (`notify.mobile_app_*`)
2. generare reminder multiple: 1h-30min-10min
3. aggiungere stato evento completato con `schedule_events.status`
4. estendere UI con CRUD e dettagli modal

## 11. Ricorda
Questo setup è progettato per:
- funzionare anche se non è aperta la pagina UI (notify server-driven)
- usare DB persistente MariaDB
- consentire espansioni voce (TTS), SMS/email, sesso

Buon lavoro, appena vuoi ti preparo la seconda fase: webhook di creazione eventi e gestione notifiche multiple (batteria + geofencing).