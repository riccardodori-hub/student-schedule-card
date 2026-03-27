# Test Completo Student Schedule v2.0

Write-Host "🧪 Test Suite Student Schedule v2.0" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan

$baseUrl = "http://localhost:8123"
$token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJmNDY4ZDMxMDZhYzE0NmI1YmNiY2M0Y2QxYzkxMDFlNCIsImlhdCI6MTc3NDYwODE1MSwiZXhwIjoyMDg5OTY4MTUxfQ.a0xa_oDlGkhMxjWgFsPuTTRQNBelNC0ATJJRQLLpsYM"

$headers = @{
    "Authorization" = "Bearer $token"
    "Content-Type" = "application/json"
}

# Test 1: Health Check
Write-Host "`n1. Testing Health Check..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$baseUrl/api/student_schedule_v2/health" -Method GET
    if ($response.status -eq "ok") {
        Write-Host "✅ Health Check: OK" -ForegroundColor Green
    } else {
        Write-Host "❌ Health Check: FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ Health Check: ERROR - $($_.Exception.Message)" -ForegroundColor Red
}

# Test 2: Get Users
Write-Host "`n2. Testing Get Users..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$baseUrl/api/student_schedule_v2/users" -Method GET -Headers $headers
    Write-Host "✅ Users API: OK ($($response.Count) users found)" -ForegroundColor Green
} catch {
    Write-Host "❌ Users API: ERROR - $($_.Exception.Message)" -ForegroundColor Red
}

# Test 3: Get Events
Write-Host "`n3. Testing Get Events..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$baseUrl/api/student_schedule_v2/events" -Method GET -Headers $headers
    Write-Host "✅ Events API: OK ($($response.Count) events found)" -ForegroundColor Green
} catch {
    Write-Host "❌ Events API: ERROR - $($_.Exception.Message)" -ForegroundColor Red
}

# Test 4: Get Stats
Write-Host "`n4. Testing Get Stats..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$baseUrl/api/student_schedule_v2/stats" -Method GET -Headers $headers
    Write-Host "✅ Stats API: OK" -ForegroundColor Green
    Write-Host "   - Total Events: $($response.total_events)" -ForegroundColor Gray
    Write-Host "   - Today Events: $($response.today_events)" -ForegroundColor Gray
    Write-Host "   - Completed: $($response.completed_events)" -ForegroundColor Gray
} catch {
    Write-Host "❌ Stats API: ERROR - $($_.Exception.Message)" -ForegroundColor Red
}

# Test 5: Create Event via POST
Write-Host "`n5. Testing Create Event..." -ForegroundColor Yellow
$testEvent = @{
    user_id = 1
    title = "Test Event - $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
    description = "Evento creato automaticamente dal test script"
    start_at = (Get-Date).AddHours(2).ToString("yyyy-MM-dd HH:mm:ss")
    end_at = (Get-Date).AddHours(3).ToString("yyyy-MM-dd HH:mm:ss")
    category = "extra"
    notify_before = 30
    status = "scheduled"
} | ConvertTo-Json

try {
    $response = Invoke-RestMethod -Uri "$baseUrl/api/student_schedule_v2/events" -Method POST -Headers $headers -Body $testEvent
    if ($response.success) {
        Write-Host "✅ Create Event: OK (ID: $($response.event_id))" -ForegroundColor Green
        $createdEventId = $response.event_id
    } else {
        Write-Host "❌ Create Event: FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ Create Event: ERROR - $($_.Exception.Message)" -ForegroundColor Red
}

# Test 6: Test Notification
Write-Host "`n6. Testing Send Notification..." -ForegroundColor Yellow
$notification = @{
    user_id = 1
    title = "Test Notifica"
    message = "Questa è una notifica di test inviata automaticamente"
} | ConvertTo-Json

try {
    $response = Invoke-RestMethod -Uri "$baseUrl/api/student_schedule_v2/notify" -Method POST -Headers $headers -Body $notification
    if ($response.success) {
        Write-Host "✅ Send Notification: OK" -ForegroundColor Green
    } else {
        Write-Host "❌ Send Notification: FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ Send Notification: ERROR - $($_.Exception.Message)" -ForegroundColor Red
}

# Test 7: Test Webhook (no auth required)
Write-Host "`n7. Testing Webhook..." -ForegroundColor Yellow
$webhookData = @{
    user_id = 1
    title = "Test Webhook Event"
    description = "Evento creato via webhook esterno"
    start_at = (Get-Date).AddHours(4).ToString("yyyy-MM-dd HH:mm:ss")
    end_at = (Get-Date).AddHours(5).ToString("yyyy-MM-dd HH:mm:ss")
    category = "general"
    notify_before = 15
} | ConvertTo-Json

try {
    $response = Invoke-RestMethod -Uri "$baseUrl/api/student_schedule_v2/webhook" -Method POST -Body $webhookData -ContentType "application/json"
    if ($response.success) {
        Write-Host "✅ Webhook: OK (ID: $($response.event_id))" -ForegroundColor Green
    } else {
        Write-Host "❌ Webhook: FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ Webhook: ERROR - $($_.Exception.Message)" -ForegroundColor Red
}

# Test 8: Update Event (if we created one)
if ($createdEventId) {
    Write-Host "`n8. Testing Update Event..." -ForegroundColor Yellow
    $updateData = @{
        status = "completed"
        description = "Evento completato dal test script"
    } | ConvertTo-Json

    try {
        $response = Invoke-RestMethod -Uri "$baseUrl/api/student_schedule_v2/events/$createdEventId" -Method PUT -Headers $headers -Body $updateData
        if ($response.success) {
            Write-Host "✅ Update Event: OK" -ForegroundColor Green
        } else {
            Write-Host "❌ Update Event: FAILED" -ForegroundColor Red
        }
    } catch {
        Write-Host "❌ Update Event: ERROR - $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Test 9: Frontend Accessibility
Write-Host "`n9. Testing Frontend Access..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "$baseUrl/local/student-schedule-card/index.html" -Method GET
    if ($response.StatusCode -eq 200) {
        Write-Host "✅ Frontend: ACCESSIBLE" -ForegroundColor Green
    } else {
        Write-Host "❌ Frontend: NOT ACCESSIBLE (Status: $($response.StatusCode))" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ Frontend: ERROR - $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`n🎉 Test Suite Completato!" -ForegroundColor Cyan
Write-Host "Controlla i risultati sopra e verifica i log di Home Assistant per dettagli aggiuntivi." -ForegroundColor Cyan</content>
<parameter name="filePath">c:\Users\ricca\Development\student-schedule-card\test_complete_system.ps1