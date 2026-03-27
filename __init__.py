from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client
from .api import async_setup_api

DOMAIN = "student_schedule_v2"

async def async_setup(hass: HomeAssistant, config: dict):
    hass.data[DOMAIN] = {}

    # Setup simple config (da /config/configuration.yaml)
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
