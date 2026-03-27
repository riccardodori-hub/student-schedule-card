import sys
sys.path.append('.')
try:
    from api import ScheduleEventsView, ScheduleEventView
    print('✓ API classes imported successfully')
except Exception as e:
    print(f'✗ Import error: {e}')