import json
import logging
from datetime import datetime, timedelta
from aiohttp import web
from homeassistant.core import HomeAssistant
from homeassistant.components.http import HomeAssistantView

_LOGGER = logging.getLogger(__name__)
DOMAIN = "student_schedule_v2"

DAY_MAP = {
    'MO': 0, 'TU': 1, 'WE': 2, 'TH': 3, 'FR': 4, 'SA': 5, 'SU': 6
}


def serialize_row(row):
    """Convert datetime objects to ISO strings for JSON serialization"""
    if not row:
        return row
    result = dict(row)
    for key, value in result.items():
        if isinstance(value, datetime):
            result[key] = value.isoformat()
    return result


def parse_repeat_rule(rule):
    props = {}
    for part in rule.split(';'):
        if '=' in part:
            k, v = part.split('=', 1)
            props[k] = v
    return props


def generate_weekly_event_instances(event, days=28):
    if not event.get('repeat_rule'):
        return []

    props = parse_repeat_rule(event['repeat_rule'])
    if props.get('FREQ') != 'WEEKLY' or 'BYDAY' not in props:
        return []

    base_start = datetime.fromisoformat(event['start_at'])
    base_end = datetime.fromisoformat(event['end_at'])
    bydays = props['BYDAY'].split(',')
    interval = int(props.get('INTERVAL', 1))

    occurrences = []
    start_date = base_start.date()
    end_date = start_date + timedelta(days=days)

    for byday in bydays:
        if byday not in DAY_MAP:
            continue
        weekday_target = DAY_MAP[byday]

        current = start_date
        while current <= end_date:
            if current.weekday() == weekday_target:
                occurrence_start = base_start.replace(year=current.year, month=current.month, day=current.day)
                occurrence_end = base_end.replace(year=current.year, month=current.month, day=current.day)

                if occurrence_start >= datetime.now() - timedelta(days=1):
                    occurrences.append({
                        **event,
                        'id': f"{event['id']}-{current.isoformat()}",
                        'start_at': occurrence_start.isoformat(),
                        'end_at': occurrence_end.isoformat(),
                        'is_recurring_instance': True
                    })

            current += timedelta(days=1)

        # passo per intervallo settimanale se >1
        start_date += timedelta(weeks=interval)

    return occurrences


def expand_recurring_events(events, days=28):
    expanded = []
    for ev in events:
        expanded.append(ev)
        if ev.get('repeat_rule'):
            expanded.extend(generate_weekly_event_instances(ev, days))
    # Rimuove duplicati e ordina per data
    expanded_sorted = sorted(expanded, key=lambda x: x.get('start_at', ''))
    return expanded_sorted

# Prova import aiomysql, fallback se non disponibile
try:
    import aiomysql
    HAS_AIOMYSQL = True
except ImportError:
    HAS_AIOMYSQL = False
    _LOGGER.warning("aiomysql not installed. Install via pip or requirements")

_db_pool = None

async def get_db_pool(hass: HomeAssistant):
    """Get or create database pool"""
    global _db_pool
    
    if _db_pool is not None:
        return _db_pool
    
    if not HAS_AIOMYSQL:
        raise RuntimeError("aiomysql module not available")
    
    cfg = hass.data[DOMAIN]["db_config"]
    _LOGGER.info(f"Connecting to DB: {cfg['host']}:{cfg['port']}/{cfg['db']}")
    
    try:
        _db_pool = await aiomysql.create_pool(
            host=cfg["host"],
            port=cfg["port"],
            user=cfg["user"],
            password=cfg["password"],
            db=cfg["db"],
            autocommit=True
        )
        _LOGGER.info("Database pool created successfully")
        return _db_pool
    except Exception as e:
        _LOGGER.error(f"Failed to create DB pool: {e}")
        raise

class ScheduleEventsView(HomeAssistantView):
    url = "/api/student_schedule_v2/events"
    name = "api:student_schedule_v2:events"
    requires_auth = True

    async def get(self, request):
        try:
            hass = request.app["hass"]
            pool = await get_db_pool(hass)
            payload = []

            async with pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cur:
                    await cur.execute(
                        "SELECT e.*, u.name as user_name FROM schedule_events e "
                        "JOIN schedule_users u ON u.id = e.user_id "
                        "WHERE e.is_active = 1 ORDER BY e.start_at"
                    )
                    events = await cur.fetchall()
                    payload = [serialize_row(row) for row in events]
                    payload = expand_recurring_events(payload, days=56)

            _LOGGER.info(f"Events fetched: {len(payload)} records (including recurring instances)")
            return web.json_response(payload)
        except Exception as e:
            _LOGGER.error(f"Error fetching events: {e}", exc_info=True)
            return web.json_response({"error": str(e)}, status=500)

    async def post(self, request):
        try:
            hass = request.app["hass"]
            pool = await get_db_pool(hass)
            data = await request.json()

            # Validazione dati richiesti
            required_fields = ['user_id', 'title', 'start_at', 'end_at']
            for field in required_fields:
                if field not in data:
                    return web.json_response({"error": f"Campo obbligatorio mancante: {field}"}, status=400)

            async with pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(
                        "INSERT INTO schedule_events (user_id, title, description, start_at, end_at, category, notify_before, notify_channels, status, is_active, created_at, updated_at) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())",
                        (
                            data['user_id'],
                            data['title'],
                            data.get('description', ''),
                            data['start_at'],
                            data['end_at'],
                            data.get('category', 'general'),
                            data.get('notify_before', 10),
                            json.dumps(data.get('notify_channels', ['mobile'])),
                            data.get('status', 'scheduled'),
                            data.get('is_active', 1)
                        )
                    )
                    event_id = cur.lastrowid

            _LOGGER.info(f"Event created: ID {event_id}")
            return web.json_response({"success": True, "event_id": event_id}, status=201)
        except Exception as e:
            _LOGGER.error(f"Error creating event: {e}", exc_info=True)
            return web.json_response({"error": str(e)}, status=500)

class ScheduleEventView(HomeAssistantView):
    """View for individual event operations (PUT/DELETE)"""
    url = "/api/student_schedule_v2/events/{event_id}"
    name = "api:student_schedule_v2:event"
    requires_auth = True

    async def put(self, request, event_id):
        try:
            hass = request.app["hass"]
            pool = await get_db_pool(hass)
            event_id = int(event_id)
            data = await request.json()

            _LOGGER.info(f"PUT event {event_id} with data: {data}")

            # Verifica che l'evento esista
            async with pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cur:
                    await cur.execute("SELECT id FROM schedule_events WHERE id = %s AND is_active = 1", (event_id,))
                    existing = await cur.fetchone()
                    if not existing:
                        return web.json_response({"error": "Evento non trovato"}, status=404)

                    _LOGGER.info(f"Event {event_id} exists: {existing}")

                    # Aggiorna l'evento
                    update_fields = []
                    update_values = []
                    allowed_fields = ['title', 'description', 'start_at', 'end_at', 'category', 'status', 'notify_before', 'notify_channels']

                    for field in allowed_fields:
                        if field in data:
                            if field == 'notify_before' and data[field] is None:
                                # Se notify_before è null, non aggiornarlo (lascia il valore esistente)
                                continue
                            update_fields.append(f"{field} = %s")
                            update_values.append(data[field] if field != 'notify_channels' else json.dumps(data[field]))

                    _LOGGER.info(f"Update fields: {update_fields}, values: {update_values}")

                    if update_fields:
                        query = f"UPDATE schedule_events SET {', '.join(update_fields)} WHERE id = %s"
                        update_values.append(event_id)
                        _LOGGER.info(f"Executing query: {query} with {update_values}")
                        try:
                            await cur.execute(query, update_values)
                            _LOGGER.info(f"Query executed successfully")
                        except Exception as db_e:
                            _LOGGER.error(f"Database error: {db_e}", exc_info=True)
                            raise

            _LOGGER.info(f"Event updated: ID {event_id}")
            return web.json_response({"success": True})
        except Exception as e:
            _LOGGER.error(f"Error updating event: {e}", exc_info=True)
            return web.json_response({"error": str(e)}, status=500)

    async def delete(self, request, event_id):
        try:
            hass = request.app["hass"]
            pool = await get_db_pool(hass)
            event_id = int(event_id)

            _LOGGER.info(f"DELETE event {event_id}")

            async with pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute("UPDATE schedule_events SET is_active = 0, updated_at = NOW() WHERE id = %s", (event_id,))

            _LOGGER.info(f"Event deleted (soft): ID {event_id}")
            return web.json_response({"success": True})
        except Exception as e:
            _LOGGER.error(f"Error deleting event: {e}", exc_info=True)
            return web.json_response({"error": str(e)}, status=500)

class ScheduleUsersView(HomeAssistantView):
    url = "/api/student_schedule_v2/users"
    name = "api:student_schedule_v2:users"
    requires_auth = True

    async def get(self, request):
        try:
            hass = request.app["hass"]
            pool = await get_db_pool(hass)

            async with pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cur:
                    await cur.execute("SELECT * FROM schedule_users WHERE is_active = 1")
                    users = await cur.fetchall()

            payload = [serialize_row(row) for row in users]
            _LOGGER.info(f"Users fetched: {len(payload)} records")
            return web.json_response(payload)
        except Exception as e:
            _LOGGER.error(f"Error fetching users: {e}", exc_info=True)
            return web.json_response({"error": str(e)}, status=500)

class ScheduleStatsView(HomeAssistantView):
    """Statistics and reports endpoint"""
    url = "/api/student_schedule_v2/stats"
    name = "api:student_schedule_v2:stats"
    requires_auth = True

    async def get(self, request):
        try:
            hass = request.app["hass"]
            pool = await get_db_pool(hass)

            async with pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cur:
                    # Total events
                    await cur.execute("SELECT COUNT(*) as total FROM schedule_events WHERE is_active = 1")
                    total_result = await cur.fetchone()

                    # Events today
                    await cur.execute("""
                        SELECT COUNT(*) as today FROM schedule_events
                        WHERE DATE(start_at) = CURDATE() AND is_active = 1
                    """)
                    today_result = await cur.fetchone()

                    # Completed events
                    await cur.execute("""
                        SELECT COUNT(*) as completed FROM schedule_events
                        WHERE status = 'completed' AND is_active = 1
                    """)
                    completed_result = await cur.fetchone()

                    # Active users
                    await cur.execute("""
                        SELECT COUNT(DISTINCT user_id) as active_users
                        FROM schedule_events WHERE is_active = 1
                    """)
                    users_result = await cur.fetchone()

                    # Events by category
                    await cur.execute("""
                        SELECT category, COUNT(*) as count
                        FROM schedule_events
                        WHERE is_active = 1
                        GROUP BY category
                    """)
                    category_stats = await cur.fetchall()

                    # Events by user
                    await cur.execute("""
                        SELECT u.name, COUNT(e.id) as event_count
                        FROM schedule_users u
                        LEFT JOIN schedule_events e ON u.id = e.user_id AND e.is_active = 1
                        WHERE u.is_active = 1
                        GROUP BY u.id, u.name
                    """)
                    user_stats = await cur.fetchall()

            stats = {
                "total_events": total_result["total"],
                "today_events": today_result["today"],
                "completed_events": completed_result["completed"],
                "active_users": users_result["active_users"],
                "category_breakdown": {row["category"] or "general": row["count"] for row in category_stats},
                "user_breakdown": {row["name"]: row["event_count"] for row in user_stats},
                "generated_at": datetime.now().isoformat()
            }

            return web.json_response(stats)
        except Exception as e:
            _LOGGER.error(f"Error fetching stats: {e}", exc_info=True)
            return web.json_response({"error": str(e)}, status=500)

class ScheduleNotificationsView(HomeAssistantView):
    """Send notifications through HA"""
    url = "/api/student_schedule_v2/notify"
    name = "api:student_schedule_v2:notify"
    requires_auth = True

    async def post(self, request):
        try:
            hass = request.app["hass"]
            data = await request.json()

            _LOGGER.info(f"Notify request: {data}")

            # Validate required fields
            if not all(k in data for k in ["user_id", "title", "message"]):
                return web.json_response({"error": "Campi obbligatori: user_id, title, message"}, status=400)

            # Get user info
            pool = await get_db_pool(hass)
            async with pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cur:
                    await cur.execute("SELECT name, notify_service FROM schedule_users WHERE id = %s AND is_active = 1", (data["user_id"],))
                    user = await cur.fetchone()

            if not user:
                return web.json_response({"error": "Utente non trovato"}, status=404)

            _LOGGER.info(f"User found: {user}")

            # Determine notification service
            notify_service = user["notify_service"] if user["notify_service"] else None
            if not notify_service:
                _LOGGER.warning(f"No notify_service configured for user {user['name']}, using fallback")
                notify_service = "mobile_app"
            
            if notify_service.startswith("notify."):
                service_name = notify_service.replace("notify.", "")
            else:
                service_name = notify_service

            _LOGGER.info(f"Sending notification via service: notify.{service_name}")

            # Send notification via HA
            notification_sent = False
            try:
                await hass.services.async_call(
                    "notify",
                    service_name,
                    {
                        "title": f"📅 {data['title']}",
                        "message": data["message"],
                        "data": {
                            "channel": "Student Schedule",
                            "importance": "high"
                        }
                    }
                )
                notification_sent = True
                _LOGGER.info(f"Notification sent successfully via {service_name}")
            except Exception as e:
                _LOGGER.warning(f"Failed to send via {service_name}: {e}")
                # Fallback to persistent notification if service fails
                try:
                    await hass.services.async_call(
                        "persistent_notification",
                        "create",
                        {
                            "title": f"📅 {data['title']}",
                            "message": data["message"]
                        }
                    )
                    notification_sent = True
                    _LOGGER.info("Fallback to persistent_notification succeeded")
                except Exception as fallback_e:
                    _LOGGER.error(f"Fallback also failed: {fallback_e}")

            # Log notification always (regardless of whether it was sent)
            _LOGGER.info(f"Attempting to log notification in database. Sent: {notification_sent}")
            async with pool.acquire() as conn:
                async with conn.cursor() as cur:
                    payload_json = json.dumps({
                        "title": data["title"],
                        "message": data["message"]
                    })

                    try:
                        await cur.execute(
                            "INSERT INTO schedule_notifications (user_id, event_id, scheduled_at, status, channel, payload) "
                            "VALUES (%s, %s, NOW(), %s, %s, %s)",
                            (
                                data["user_id"],
                                data.get("event_id"),
                                "sent" if notification_sent else "failed",
                                data.get("channel", "mobile"),
                                payload_json
                            )
                        )
                        _LOGGER.info("Notification logged in database with payload schema")
                    except aiomysql.OperationalError as db_err:
                        _LOGGER.warning(f"Database error on insert (trying fallback schema): {db_err}")
                        # Backward compatibilità con vecchi schema che avevano title/message
                        if "Unknown column 'payload'" in str(db_err) or "Unknown column 'scheduled_at'" in str(db_err):
                            try:
                                await cur.execute(
                                    "INSERT INTO schedule_notifications (user_id, event_id, title, message, channel, sent_at) "
                                    "VALUES (%s, %s, %s, %s, %s, NOW())",
                                    (
                                        data["user_id"],
                                        data.get("event_id"),
                                        data["title"],
                                        data["message"],
                                        data.get("channel", "mobile")
                                    )
                                )
                                _LOGGER.info("Notification logged in database with fallback schema")
                            except Exception as retry_err:
                                _LOGGER.error(f"Fallback insert also failed: {retry_err}", exc_info=True)
                        else:
                            _LOGGER.error(f"Database error: {db_err}", exc_info=True)

            _LOGGER.info(f"Notification handled for user {user['name']}: {data['title']}")
            return web.json_response({"success": True, "user": user["name"]})
        except Exception as e:
            _LOGGER.error(f"Error in notify endpoint: {e}", exc_info=True)
            return web.json_response({"error": str(e)}, status=500)

class ScheduleWebhookView(HomeAssistantView):
    """Webhook endpoint for external event creation (no auth required)"""
    url = "/api/student_schedule_v2/webhook"
    name = "api:student_schedule_v2:webhook"
    requires_auth = False

    async def post(self, request):
        try:
            hass = request.app["hass"]
            data = await request.json()

            # Validate webhook data
            if not all(k in data for k in ["user_id", "title", "start_at", "end_at"]):
                return web.json_response({"error": "Campi obbligatori mancanti"}, status=400)

            pool = await get_db_pool(hass)
            async with pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(
                        "INSERT INTO schedule_events (user_id, title, description, start_at, end_at, category, notify_before, notify_channels, status, is_active, created_at, updated_at) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())",
                        (
                            data['user_id'],
                            data['title'],
                            data.get('description', ''),
                            data['start_at'],
                            data['end_at'],
                            data.get('category', 'general'),
                            data.get('notify_before', 10),
                            json.dumps(data.get('notify_channels', ['mobile'])),
                            data.get('status', 'scheduled'),
                            1
                        )
                    )
                    event_id = cur.lastrowid

            # Send confirmation notification (optional - skip if fails)
            try:
                await hass.services.async_call(
                    "notify",
                    "mobile_app",
                    {
                        "title": "📅 Nuovo Evento da Webhook",
                        "message": f"Evento '{data['title']}' creato automaticamente",
                        "data": {"channel": "Student Schedule"}
                    }
                )
            except Exception as notify_err:
                _LOGGER.warning(f"Failed to send webhook confirmation notification: {notify_err}")

            _LOGGER.info(f"Webhook event created: ID {event_id}")
            return web.json_response({"success": True, "event_id": event_id})
        except Exception as e:
            _LOGGER.error(f"Webhook error: {e}", exc_info=True)
            return web.json_response({"error": str(e)}, status=500)

async def async_setup_api(hass: HomeAssistant):
    _LOGGER.info("Setting up Student Schedule v2 API")
    hass.http.register_view(ScheduleEventsView())
    hass.http.register_view(ScheduleEventView())
    hass.http.register_view(ScheduleUsersView())
    hass.http.register_view(ScheduleStatsView())
    hass.http.register_view(ScheduleNotificationsView())
    hass.http.register_view(ScheduleWebhookView())
    _LOGGER.info("API endpoints registered")
