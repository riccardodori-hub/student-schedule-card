# STUDENT SCHEDULE CARD 2.0 - Specifica Funzionale e Tecnica

## 1. Obiettivo
Evolvere il progetto “student schedule card” v1.0 (attuale card Home Assistant in JavaScript/LitElement) in una soluzione 2.0 più solida:
- architettura server-side eseguita in Home Assistant
- persistente su MariaDB già presente in HA
- logiche flessibili con Node-RED (opzionale ma consigliato)
- invio di notifiche anche se la interfaccia non è aperta
- integrazione con notifiche vocali (media player / TTS), push mobile (notify), e testo
- supporto multi-utente (bambini + adulti, ruoli e calendari separati)
- interfaccia tabellare aggiornabile automatica

## 2. Requisiti funzionali

### 2.1. Gestione utenti e responsabilità
- utenti: configurable per famiglia (es. figlio1, figlio2, papa, mamma)
- attributi per utente:
  - nome, ruolo (student/adult), colore, contatto (notify_service, device ID), preferenze notifiche
  - presenza di enti (persona, device, media_player)
- raggruppamento per categoria (scuola, sport, extra)

### 2.2. Gestione eventi/attività
- ogni evento: id, user_id, titolo, descrizione, categoria, start, end, luogo, tipo-notifica, ripetizione
- campi opzionali:
  - priorità (high/normal/low)
  - active flag
  - allow notifications when screen off
  - note 

### 2.3. Visualizzazione
- tabella completa con:
  - giorno/ora (time slot)
  - evento
  - persona assegnata
  - stato (scheduled/ongoing/completed)
- filtri:
  - per utente, categoria, giorno, settimana
- evidenziazione 'adesso' (es. barra colore)
- compatibilità mobile + desktop (responsive)

### 2.4. Notifiche
- pianificazione dinamica in modalità server, indipendente dalla card frontend
- canali:
  - notify mobile_app_* (push)
  - media_player con TTS (vocale)/riproduzione audio (es. notifica voce speaker)
  - persistent notifiche Home Assistant
  - notifica email / SMS via provider (se integrato)
- caratteristiche:
  - lead time globale e per evento
  - reminder multipli (es. 1h e 10min prima)
  - conferma / snooze (se possibile con input_boolean / script)

### 2.5. Integrazione con MariaDB
- tavole raccomandate:
  - `schedule_users`, `schedule_events`, `schedule_notifications`, `schedule_templates`
- operazioni CRUD via SQL di base all’interno HA (es. recorder / MariaDB, add-on core)
- mantenimento storico notifiche per report

### 2.6. Integrazione con Node-RED
- flussi / blueprint per:
  - inserire/aggiornare eventi attraverso API (webhook / local API)
  - trigger notifica (timer basato su DB + `events` cron scheduler)
  - trasformare evento in payload per notify e TTS
  - log/error handling

### 2.7. Persistenza e stato offline
- se HA riavvia, persistenza su DB mantiene schedule e notifiche non inviate
- scheduler ri-carica job allo startup

## 3. Architettura proposta

### 3.1. Componenti principali
1. Frontend: card custom (v2) per dashboard Lovelace
2. Backend: script / custom component in Home Assistant per logica + API
3. DB layer: MariaDB (accesso con `recorder` o custom SQL) 
4. Engine notifiche: Node-RED flow e/o python_script/automations

### 3.2. Flusso dati
1. UI card carica JSON via REST endpoint interno (es. `/api/student-schedule`)
2. Backend interroga DB e ritorna eventi filtrati per utente/giorno
3. Node-RED/Automation periodico (es. ogi 1 minuto) esegue query degli eventi imminenti
4. Se evento in finestra di notifica, genera output su `notify`, `tts`, `persistent_notification` e scrive in `schedule_notifications`
5. Feedback di stato su UI (sent/not_sent/failed)

### 3.3. Storage schema proposto (MariaDB)
- `schedule_users`:
  - id INT PK, name VARCHAR, role VARCHAR, notify_service VARCHAR, media_player VARCHAR, active BOOL
- `schedule_events`:
  - id INT PK, user_id FK, title VARCHAR, type VARCHAR, start DATETIME, end DATETIME, repeat VARCHAR, interval INT, active BOOL, notify_before INT, notify_channels JSON, data JSON
- `schedule_notif`: 
  - id INT PK, event_id FK, user_id FK, scheduled_at DATETIME, sent_at DATETIME NULL, status ENUM(pending,sent,failed), channel VARCHAR, response TEXT

## 4. Scenari d’uso
1. Creazione evento scuola per figlio e ricezione notifica 20 min prima su cellulare
2. Piazza evento infrasettimanale sport per adulto con TTS su speaker media_player
3. Modifica orario evento e propagazione automatica notifica
4. Regole intelligenti: se bambino è a scuola (sensor), pianifica un reminder solo su completamento compiti
5. Evento ricorrente con Cancellazione singola data

## 5. Requisiti non funzionali
- manutenzione minima e compatibilità con HA 2025+
- sicurezza: API provate con auth Home Assistant; limiti di permessi
- performance: query indicizzate, batch notifica efficiente
- fallback: se DB non disponibile, utilizzare in-memory temporaneo con alert su HA

## 6. Implementazione step-by-step
1. definire modelli DB e migrazioni manuali (SQL CREATE)
2. creare e testare script Python / AppDaemon / custom_component per DB interactions
3. creare flusso Node-RED proof-of-concept notifiche con scheduler e payload
4. adattare card frontend per leggere API JSON e render tabella filtrabile
5. aggiungere editor in-card o Hub per CRUD eventi
6. implementare routine di ri-schedulazione allo startup e “on configuration change”
7. test end-to-end (alert, reminder, TTS, multi-user)

## 7. Roadmap / Priorità
- MVP 1: ottieni DB + card read-only + base notifications push
- MVP 2: CRUD via UI + ripetizione + conferme
- MVP 3: integrazione TTS + voice reminder + multi-channel (notifica e media)
- MVP 4: ottimizzazione UX / log switch / report mensile

## 8. Conclusione
Questa architettura permette di mantenere la tua card come frontend elegante, ma spostare la logica di elaborazione eventi e notifiche in un layer sicuro e affidabile, con supporto persistente DB e flessibile elaborazione Node-RED. Da qui si prosegue creando componenti incrementali, iniziando dall’API/DB e dalla pipeline di notifica, poi portando la UI dentro Home Assistant con Lovelace.