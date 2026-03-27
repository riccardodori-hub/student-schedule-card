# Student Schedule v2.0 - Guida Completa

## 🎯 Panoramica
Sistema avanzato di gestione degli orari scolastici con calendario visuale, notifiche push, statistiche e integrazione webhook.

## 📅 Funzionalità Principali

### 1. Calendario Visuale
- Vista calendario interattiva con FullCalendar
- Eventi colorati per categoria (Scuola, Sport, Extra, Generale)
- Clic sugli eventi per dettagli e azioni
- Navigazione mese/settimana/giorno

### 2. Vista Tabella
- Tabella dettagliata con filtri avanzati
- Ordinamento e ricerca in tempo reale
- Azioni rapide (completa/elimina)
- Evidenziazione eventi attivi

### 3. Statistiche e Report
- Dashboard con metriche chiave
- Eventi totali, di oggi, completati
- Utenti attivi
- Break down per categoria e utente

### 4. Notifiche Push
- Integrazione nativa con Home Assistant
- Notifiche automatiche per eventi
- Test manuale delle notifiche
- Logging delle notifiche inviate

### 5. Webhook Esterni
- Endpoint pubblico per creazione automatica eventi
- Integrazione con sistemi esterni
- Nessuna autenticazione richiesta (per automazione)

### 6. Esportazione Dati
- Esportazione CSV completa
- Report PDF stampabile
- Dati strutturati per analisi

## 🚀 Come Utilizzare

### Installazione
1. Carica lo schema SQL nel database MariaDB di HA
2. Installa il custom component `student_schedule_v2`
3. Configura la connessione al database
4. Riavvia Home Assistant
5. Apri `index.html` nel browser

### Configurazione Database
```sql
-- Host: core-mariadb
-- Database: homeassistant
-- User/Password: come configurato in HA
```

### Endpoint API

#### Eventi
- `GET /api/student_schedule_v2/events` - Lista eventi
- `POST /api/student_schedule_v2/events` - Crea evento
- `PUT /api/student_schedule_v2/events/{id}` - Aggiorna evento
- `DELETE /api/student_schedule_v2/events/{id}` - Elimina evento

#### Utenti
- `GET /api/student_schedule_v2/users` - Lista utenti

#### Statistiche
- `GET /api/student_schedule_v2/stats` - Statistiche complete

#### Notifiche
- `POST /api/student_schedule_v2/notify` - Invia notifica push

#### Webhook
- `POST /api/student_schedule_v2/webhook` - Crea evento esterno

#### Health Check
- `GET /api/student_schedule_v2/health` - Stato sistema

## 🔧 Integrazione Webhook

### Creazione Automatica Eventi
```bash
curl -X POST http://TUO-HA-IP:8123/api/student_schedule_v2/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "title": "Lezione di Matematica",
    "description": "Lezione con il professor Rossi",
    "start_at": "2024-01-15 09:00:00",
    "end_at": "2024-01-15 10:30:00",
    "category": "school",
    "notify_before": 15
  }'
```

### Parametri Webhook
- `user_id` (obbligatorio): ID dell'utente
- `title` (obbligatorio): Titolo dell'evento
- `start_at` (obbligatorio): Data/ora inizio (YYYY-MM-DD HH:MM:SS)
- `end_at` (obbligatorio): Data/ora fine
- `description` (opzionale): Descrizione dettagliata
- `category` (opzionale): school/sport/extra/general
- `notify_before` (opzionale): minuti anticipo notifica
- `notify_channels` (opzionale): canali notifica
- `status` (opzionale): scheduled/completed

## 📊 Esempi di Integrazione

### Node-RED Flow
```json
{
  "nodes": [
    {
      "id": "webhook-in",
      "type": "http in",
      "method": "post",
      "url": "/student-schedule-webhook",
      "name": "Student Schedule Webhook"
    },
    {
      "id": "ha-api",
      "type": "http request",
      "method": "post",
      "url": "http://localhost:8123/api/student_schedule_v2/webhook",
      "headers": {"Content-Type": "application/json"},
      "name": "HA API Call"
    }
  ],
  "connections": [
    {"from": "webhook-in", "to": "ha-api"}
  ]
}
```

### Google Calendar Sync
```javascript
// Esempio integrazione Google Calendar
function syncGoogleCalendar() {
  // Ottieni eventi da Google Calendar API
  // Per ogni evento, chiama il webhook
  fetch('/api/student_schedule_v2/webhook', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      user_id: 1,
      title: gEvent.summary,
      start_at: gEvent.start.dateTime,
      end_at: gEvent.end.dateTime,
      category: 'school'
    })
  });
}
```

## 🎨 Personalizzazione

### Colori Eventi
- **Scuola**: Blu (#007bff)
- **Sport**: Verde (#28a745)
- **Extra**: Giallo (#ffc107)
- **Generale**: Grigio (#6c757d)

### Filtri Disponibili
- Utente specifico
- Categoria (school/sport/extra/general)
- Stato (scheduled/completed)
- Ricerca testuale (titolo/descrizione/utente)

## 🔒 Sicurezza

### Autenticazione
- JWT token per API interne
- Webhook pubblico senza auth (per automazione)
- Validazione input su tutti gli endpoint

### Logging
- Tutte le operazioni loggate
- Errori tracciati con stack trace
- Notifiche inviate registrate

## 📱 Mobile Responsive

- Design adattivo per tutti i dispositivi
- Touch-friendly controlli
- Calendario ottimizzato per mobile
- Modal adattivi

## 🐛 Troubleshooting

### Problemi Comuni

1. **Calendario non si carica**
   - Verifica connessione internet (FullCalendar CDN)
   - Controlla console browser per errori

2. **Notifiche non arrivano**
   - Verifica configurazione mobile app in HA
   - Controlla logs HA per errori notifiche

3. **Webhook non funziona**
   - Verifica URL corretto
   - Controlla formato JSON
   - Verifica user_id esistente

4. **Database connection error**
   - Verifica configurazione in `configuration.yaml`
   - Controlla che MariaDB sia attivo
   - Verifica credenziali database

### Debug
- Usa `/api/student_schedule_v2/health` per controllare lo stato
- Controlla logs HA in `/config/home-assistant.log`
- Usa browser dev tools per debug frontend

## 🚀 Roadmap

### Prossime Funzionalità
- [ ] Vista calendario settimanale avanzata
- [ ] Ricorrenti eventi (settimanali/mensili)
- [ ] Integrazione Google Calendar bidirezionale
- [ ] Dashboard personalizzata per utente
- [ ] API REST completa per terze parti
- [ ] Backup/ripristino configurazione
- [ ] Tema scuro
- [ ] Notifiche email/SMS aggiuntive

---

**Sistema sviluppato per Home Assistant con MariaDB, Node-RED e interfaccia web moderna.**</content>
<parameter name="filePath">c:\Users\ricca\Development\student-schedule-card\STUDENT_SCHEDULE_V2_COMPLETE_GUIDE.md