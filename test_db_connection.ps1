# Test connessione MariaDB da HA
# Prova diversi hostname

$hosts_to_try = @(
    @{ host = "localhost"; port = 3306 },
    @{ host = "127.0.0.1"; port = 3306 },
    @{ host = "core-mariadb"; port = 3306 },
    @{ host = "mariadb"; port = 3306 },
    @{ host = "192.168.1.1"; port = 3306 }  # Sostituisci con IP HA
)

Write-Host "=== Test connessione MariaDB ===" -ForegroundColor Cyan

foreach ($config in $hosts_to_try) {
    Write-Host "`nTest: $($config.host):$($config.port)" -ForegroundColor Yellow
    
    # Usa Test-NetConnection (richiede PowerShell 5.0+)
    $result = Test-NetConnection -ComputerName $config.host -Port $config.port -WarningAction SilentlyContinue
    
    if ($result.TcpTestSucceeded) {
        Write-Host "✓ Connessione OK!" -ForegroundColor Green
    } else {
        Write-Host "✗ Porta chiusa o host non raggiungibile" -ForegroundColor Red
    }
}

Write-Host "`n=== Risultati ===" -ForegroundColor Cyan
Write-Host "Se nessuno funziona, controlla:" -ForegroundColor Yellow
Write-Host "1. MariaDB add-on è avviato?"
Write-Host "2. Qual è l'IP/hostname reale di HA?"
Write-Host "3. phpMyAdmin sa collegarsi? (usa lo stesso hostname)"
