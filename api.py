import json
import logging
from datetime import datetime
from aiohttp import web
from homeassistant.core import HomeAssistant
from homeassistant.components.http import HomeAssistantView

_LOGGER = logging.getLogger(__name__)
DOMAIN = "student_schedule_v2"

def serialize_row(row):
    """Convert datetime objects to ISO strings for JSON serialization"""
    if not row:
        return row
    result = dict(row)
    for key, value in result.items():
        if isinstance(value, datetime):
            result[key] = value.isoformat()
    return result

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

            _LOGGER.info(f"Events fetched: {len(payload)} records")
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

    async def put(self, request):
        try:
            hass = request.app["hass"]
            pool = await get_db_pool(hass)
            event_id = int(request.match_info['event_id'])
            data = await request.json()

            # Verifica che l'evento esista
            async with pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cur:
                    await cur.execute("SELECT id FROM schedule_events WHERE id = %s AND is_active = 1", (event_id,))
                    if not await cur.fetchone():
                        return web.json_response({"error": "Evento non trovato"}, status=404)

                    # Aggiorna l'evento
                    update_fields = []
                    update_values = []
                    allowed_fields = ['title', 'description', 'start_at', 'end_at', 'category', 'status', 'notify_before', 'notify_channels']

                    for field in allowed_fields:
                        if field in data:
                            update_fields.append(f"{field} = %s")
                            update_values.append(data[field] if field != 'notify_channels' else json.dumps(data[field]))

                    if update_fields:
                        update_fields.append("updated_at = NOW()")
                        query = f"UPDATE schedule_events SET {', '.join(update_fields)} WHERE id = %s"
                        update_values.append(event_id)
                        await cur.execute(query, update_values)

            _LOGGER.info(f"Event updated: ID {event_id}")
            return web.json_response({"success": True})
        except Exception as e:
            _LOGGER.error(f"Error updating event: {e}", exc_info=True)
            return web.json_response({"error": str(e)}, status=500)

    async def delete(self, request):
        try:
            hass = request.app["hass"]
            pool = await get_db_pool(hass)
            event_id = int(request.match_info['event_id'])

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

class ScheduleHealthView(HomeAssistantView):
    """Health check endpoint"""
    url = "/api/student_schedule_v2/health"
    name = "api:student_schedule_v2:health"
    requires_auth = False

    async def get(self, request):
        try:
            hass = request.app["hass"]
            db_config = hass.data.get(DOMAIN, {}).get("db_config", {})
            status = {
                "status": "ok",
                "aiomysql_available": HAS_AIOMYSQL,
                "db_configured": bool(db_config),
                "db_host": db_config.get("host", "N/A"),
                "db_name": db_config.get("db", "N/A"),
            }
            return web.json_response(status)
        except Exception as e:
            _LOGGER.error(f"Health check error: {e}")
            return web.json_response({"error": str(e)}, status=500)

async def async_setup_api(hass: HomeAssistant):
    _LOGGER.info("Setting up Student Schedule v2 API")
    hass.http.register_view(ScheduleEventsView())
    hass.http.register_view(ScheduleEventView())
    hass.http.register_view(ScheduleUsersView())
    hass.http.register_view(ScheduleHealthView())
    _LOGGER.info("API endpoints registered")
