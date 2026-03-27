# Script di test API Student Schedule v2 su Home Assistant
# Porta: 9123

# Configura i tuoi parametri qui
$HA_HOST = "localhost"
$HA_PORT = "9123"
$TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJmNDY4ZDMxMDZhYzE0NmI1YmNiY2M0Y2QxYzkxMDFlNCIsImlhdCI6MTc3NDYwODE1MSwiZXhwIjoyMDg5OTY4MTUxfQ.a0xa_oDlGkhMxjWgFsPuTTRQNBelNC0ATJJRQLLpsYM"  # Sostituisci con il tuo token
$BASE_URL = "http://$HA_HOST`:$HA_PORT"

Write-Host "=== Test API Student Schedule v2 ===" -ForegroundColor Cyan
Write-Host "Target: $BASE_URL" -ForegroundColor Yellow

# Test 1: GET /api/student_schedule_v2/users
Write-Host "`n[TEST 1] Fetch Users..." -ForegroundColor Green
try {
    $response = Invoke-RestMethod -Uri "$BASE_URL/api/student_schedule_v2/users" `
        -Headers @{"Authorization" = "Bearer $TOKEN"} `
        -Method Get
    Write-Host "✓ Users fetched:" -ForegroundColor Green
    $response | ConvertTo-Json | Write-Host
} catch {
    Write-Host "✗ Error: $_" -ForegroundColor Red
}

# Test 2: GET /api/student_schedule_v2/events
Write-Host "`n[TEST 2] Fetch Events..." -ForegroundColor Green
try {
    $response = Invoke-RestMethod -Uri "$BASE_URL/api/student_schedule_v2/events" `
        -Headers @{"Authorization" = "Bearer $TOKEN"} `
        -Method Get
    Write-Host "✓ Events fetched:" -ForegroundColor Green
    $response | ConvertTo-Json | Write-Host
} catch {
    Write-Host "✗ Error: $_" -ForegroundColor Red
}

Write-Host "`n=== Test completato ===" -ForegroundColor Cyan
