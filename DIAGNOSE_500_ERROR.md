# Diagnostica errore 500 - Student Schedule v2

## Passo 1: Controlla i log di HA
1. Vai a http://localhost:9123/config/logs
2. Oppure apri Settings > System > Logs (in basso)
3. Scarica il log completo (download icon)
4. Cerca il nome "student_schedule_v2" oppure "aiomysql"

**Cosa cercare:**
- "ImportError" → libreria mancante
- "Connection refused" → DB non raggiungibile
- "Access denied" → credenziali DB sbagliate
- "No such table" → schema DB non caricato

## Passo 2: Test health endpoint (NEW)
```powershell
curl -X GET `
  -H "Authorization: Bearer YOUR_TOKEN" `
  http://localhost:9123/api/student_schedule_v2/health
```

Questo dirà se:
- aiomysql è disponibile
- DB è configurato
- Quali sono i parametri

## Passo 3: Verifica configurazione
Apri Home Assistant → Settings → Devices & Services → Custom integrations
Vedi "Student Schedule v2"? Se sì, tutto è caricato.

## Passo 4: Se aiomysql non è installato
In HA, accedi via SSH/Samba e esegui:
```bash
# Via pip
pip install aiomysql

# Oppure via requirements.txt se HA lo supporta
pip install -r /config/custom_components/student_schedule_v2/requirements.txt
```

## Passo 5: Verifica configuration.yaml
Assicurati che nel file `/config/configuration.yaml` sia presente:
```yaml
student_schedule_v2:
  db_host: localhost
  db_port: 3306
  db_name: student_schedule
  db_user: homeassistant
  db_password: YOUR_DB_PASSWORD
```

Se non è presente, aggiungilo e riavvia HA.

## Passo 6: Dopo aver risolto
Riavvia Home Assistant completamente:
- Settings → System → Restart Home Assistant

Poi esegui di nuovo test_api.ps1

---

## Spiegazione errore 500
L'API è raggiunta (non 404) ma fallisce nell'elaborazione:
- Probabilità: credenziali/connessione DB
- Probabilità: aiomysql non installato
- Probabilità: schema SQL non caricato su MariaDB

Dammi il testo del log e vediamo l'errore vero!
