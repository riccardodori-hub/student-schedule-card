import json
from datetime import datetime, timedelta

# Mappatura giorni IT -> iCal
DAY_MAP = {
    'Lunedì': 'MO',
    'Martedì': 'TU',
    'Mercoledì': 'WE',
    'Giovedì': 'TH',
    'Venerdì': 'FR',
    'Sabato': 'SA',
    'Domenica': 'SU'
}


def parse_time_to_datetime(date_obj, time_str):
    h, m = [int(x.strip()) for x in time_str.split(':')]
    return datetime.combine(date_obj, datetime.min.time()).replace(hour=h, minute=m)


def _clean(val):
    if isinstance(val, str):
        return val.strip().strip('"').strip("'")
    return val


def _parse_list_block(lines, start_idx):
    result = []
    i = start_idx + 1
    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped.startswith('- '):
            break
        value = _clean(stripped[2:])
        if value:
            result.append(value)
        i += 1
    return result, i - 1


def _parse_subjects(lines, start_idx):
    subjects = {}
    i = start_idx + 1
    current_key = None
    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue

        if stripped.startswith("'") and stripped.endswith(":"):
            current_key = stripped.strip(':').strip("'")
            subjects[current_key] = []
            i += 1
            continue

        if stripped.startswith('- '):
            item = {}
            first_part = stripped[2:]
            if ':' in first_part:
                k,v = [x.strip() for x in first_part.split(':',1)]
                item[k] = _clean(v)

            i += 1
            while i < len(lines) and lines[i].startswith(' ' * 14):
                p = lines[i].strip()
                if ':' in p:
                    k,v = [x.strip() for x in p.split(':',1)]
                    item[k] = _clean(v)
                i += 1

            if current_key is not None:
                subjects[current_key].append(item)
            continue

        if stripped.startswith('extra_events:') or stripped.startswith('notify_service:'):
            break

        i += 1

    return subjects


def _parse_extra_events(lines, start_idx):
    events = []
    i = start_idx + 1
    current = None
    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue

        if stripped.startswith('- name:'):
            if current:
                events.append(current)
            current = {'name': _clean(stripped.split(':',1)[1])}
            i += 1
            continue

        if stripped.startswith('days:') and current is not None:
            day_list = []
            i += 1
            while i < len(lines) and lines[i].strip().startswith('- '):
                day_list.append(int(lines[i].strip()[2:]))
                i += 1
            current['days'] = day_list
            continue

        if ':' in stripped and current is not None:
            k,v = [x.strip() for x in stripped.split(':',1)]
            current[k] = _clean(v)
            i += 1
            continue

        i += 1

    if current:
        events.append(current)
    return events


def generate_sql_from_dashboard(input_yaml='DashboardV1.yaml', output_sql='import_dashboard_schedule.sql', user_id=1):
    with open(input_yaml, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    days = []
    times = []
    subjects = {}
    extra_events = []
    notify_service = None
    lunch_notify_before = 10

    i = 0
    while i < len(lines):
        stripped = lines[i].strip()

        if stripped.startswith('days:') and not days:
            days, i = _parse_list_block(lines, i)
            i += 1
            continue

        if stripped.startswith('times:') and not times:
            times, i = _parse_list_block(lines, i)
            i += 1
            continue

        if stripped.startswith('lunch:'):
            i += 1
            while i < len(lines) and lines[i].startswith(' ' * 10):
                p = lines[i].strip()
                if ':' in p:
                    k,v = [x.strip() for x in p.split(':',1)]
                    if k == 'notify_before':
                        lunch_notify_before = int(_clean(v))
                i += 1
            continue

        if stripped.startswith('subjects:'):
            subjects = _parse_subjects(lines, i)
            i += 1
            continue

        if stripped.startswith('extra_events:'):
            extra_events = _parse_extra_events(lines, i)
            i += 1
            continue

        if stripped.startswith('notify_service:'):
            notify_service = _clean(stripped.split(':',1)[1])
            i += 1
            continue

        i += 1

    sql_lines = ["-- SQL da importare in student_schedule schedule_events", "START TRANSACTION;", ""]
    notify_channels_sql = '["mobile"]'

    today_date = datetime.now().date()

    for idx_day, day_name in enumerate(days, start=1):
        day_code = DAY_MAP.get(day_name)
        if not day_code:
            continue

        row_list = subjects.get(str(idx_day), [])
        for slot_idx, slot_desc in enumerate(times):
            if slot_idx >= len(row_list):
                continue

            cell = row_list[slot_idx]
            if not cell or cell.get('free') in (True, 'true', 'True'):
                continue

            subject = _clean(cell.get('subject', 'Evento'))
            teacher = _clean(cell.get('teacher', 'Docente'))
            title = f"{subject} ({teacher})"

            start_time, end_time = [x.strip() for x in slot_desc.split('-')]
            target = {'MO':0,'TU':1,'WE':2,'TH':3,'FR':4,'SA':5,'SU':6}[day_code]
            delta = (target - today_date.weekday() + 7) % 7
            if delta == 0:
                delta = 7
            event_date = today_date + timedelta(days=delta)

            start_dt = parse_time_to_datetime(event_date, start_time)
            end_dt = parse_time_to_datetime(event_date, end_time)
            repeat_rule = f"FREQ=WEEKLY;BYDAY={day_code}"
            description = f"Ricorrente: {subject} - {teacher}"

            sql_lines.append(
                "INSERT INTO schedule_events (user_id, title, description, start_at, end_at, category, notify_before, notify_channels, status, is_active, repeat_rule, created_at, updated_at) VALUES ("
                f"{user_id}, '{title.replace("'", "''")}', '{description.replace("'", "''")}', '{start_dt.strftime('%Y-%m-%d %H:%M:%S')}', '{end_dt.strftime('%Y-%m-%d %H:%M:%S')}', 'school', {lunch_notify_before}, '{notify_channels_sql}', 'scheduled', 1, '{repeat_rule}', NOW(), NOW());"
            )

    for e in extra_events:
        name = _clean(e.get('name', 'Evento Extra'))
        start_time = _clean(e.get('start', '00:00'))
        end_time = _clean(e.get('end', '23:59'))
        notify_before = int(e.get('notify_before', lunch_notify_before))
        days_list = e.get('days', [])

        for dd in days_list:
            day_index = int(dd)
            if day_index < 1 or day_index > len(days):
                continue
            day_name = days[day_index - 1]
            day_code = DAY_MAP.get(day_name)
            if not day_code:
                continue

            target = {'MO':0,'TU':1,'WE':2,'TH':3,'FR':4,'SA':5,'SU':6}[day_code]
            delta = (target - today_date.weekday() + 7) % 7
            if delta == 0:
                delta = 7
            event_date = today_date + timedelta(days=delta)

            start_dt = parse_time_to_datetime(event_date, start_time)
            end_dt = parse_time_to_datetime(event_date, end_time)
            repeat_rule = f"FREQ=WEEKLY;BYDAY={day_code}"
            description = f"Extra ricorrente: {name}"

            sql_lines.append(
                "INSERT INTO schedule_events (user_id, title, description, start_at, end_at, category, notify_before, notify_channels, status, is_active, repeat_rule, created_at, updated_at) VALUES ("
                f"{user_id}, '{name.replace("'", "''")}', '{description.replace("'", "''")}', '{start_dt.strftime('%Y-%m-%d %H:%M:%S')}', '{end_dt.strftime('%Y-%m-%d %H:%M:%S')}', 'extra', {notify_before}, '{notify_channels_sql}', 'scheduled', 1, '{repeat_rule}', NOW(), NOW());"
            )

    sql_lines.append('')
    sql_lines.append('COMMIT;')

    with open(output_sql, 'w', encoding='utf-8') as f:
        f.write('\n'.join(sql_lines))

    print(f'File SQL generato: {output_sql} (eventi: {len(sql_lines) - 4})')


if __name__ == '__main__':
    generate_sql_from_dashboard()
