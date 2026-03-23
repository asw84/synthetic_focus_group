# === SFG API Test Script ===
$base = "http://localhost:8000/api"

# 1. Login 
Write-Host "=== 1. LOGIN ===" -ForegroundColor Cyan
$loginBody = @{email="test@sfg.dev"; password="test1234"} | ConvertTo-Json
$loginResp = Invoke-RestMethod -Uri "$base/auth/login" -Method POST -Body $loginBody -ContentType "application/json"
$token = $loginResp.access_token
Write-Host "Token: $($token.Substring(0,50))..." -ForegroundColor Green

$headers = @{Authorization = "Bearer $token"}

# 2. Get current user
Write-Host "`n=== 2. GET /auth/me ===" -ForegroundColor Cyan
$me = Invoke-RestMethod -Uri "$base/auth/me" -Headers $headers
Write-Host "User: $($me.email), ID: $($me.id)" -ForegroundColor Green

# 3. Create project
Write-Host "`n=== 3. CREATE PROJECT ===" -ForegroundColor Cyan
$projBody = @{title="Test Focus Group - Product Launch"} | ConvertTo-Json
$project = Invoke-RestMethod -Uri "$base/projects" -Method POST -Body $projBody -ContentType "application/json" -Headers $headers
Write-Host "Project ID: $($project.id), Title: $($project.title)" -ForegroundColor Green

# 4. Upload document (as text)
Write-Host "`n=== 4. UPLOAD DOCUMENT ===" -ForegroundColor Cyan
$testDoc = @"
Компания "TechVision" запускает новый продукт — умные очки с функцией дополненной реальности для строительных бригад. 

Основные характеристики:
- Отображение чертежей и инструкций прямо на линзах
- Распознавание объектов и измерение расстояний
- Голосовое управление для работы без рук  
- Аккумулятор на 8 часов работы
- Защита IP67 (пыль и влага)
- Цена: 89 000 руб. за комплект

Целевая аудитория: прорабы, инженеры, архитекторы на строительных объектах.
Конкуренты: Microsoft HoloLens (от 350 000 руб.), RealWear Navigator 500 (от 250 000 руб.).

Вопрос для обсуждения: Готов ли российский строительный рынок к внедрению AR-очков? Какова реальная ценность продукта для бригад?
"@

# Create temp file for upload
$tempFile = [System.IO.Path]::GetTempFileName() -replace '\.tmp$', '.txt'
$testDoc | Out-File -FilePath $tempFile -Encoding utf8

try {
    $uploadResp = Invoke-RestMethod -Uri "$base/projects/$($project.id)/upload" -Method POST -Headers $headers -InFile $tempFile -ContentType "multipart/form-data"
    Write-Host "Upload: OK" -ForegroundColor Green
} catch {
    # Try alternative upload method
    $boundary = [System.Guid]::NewGuid().ToString()
    $fileContent = [System.IO.File]::ReadAllBytes($tempFile)
    $fileEnc = [System.Text.Encoding]::UTF8.GetString($fileContent)
    
    $bodyLines = @(
        "--$boundary",
        'Content-Disposition: form-data; name="file"; filename="test_doc.txt"',
        'Content-Type: text/plain',
        '',
        $fileEnc,
        "--$boundary--"
    )
    $body = $bodyLines -join "`r`n"
    
    $uploadResp = Invoke-RestMethod -Uri "$base/projects/$($project.id)/upload" -Method POST -Headers $headers -Body $body -ContentType "multipart/form-data; boundary=$boundary"
    Write-Host "Upload: OK (multipart)" -ForegroundColor Green
}
Remove-Item $tempFile -ErrorAction SilentlyContinue

Write-Host "Document uploaded, text length: $($uploadResp.document_text.Length) chars" -ForegroundColor Green

# 5. Start simulation  
Write-Host "`n=== 5. START SIMULATION ===" -ForegroundColor Cyan
$simConfig = @{max_agents=10; max_rounds=3} | ConvertTo-Json
$sim = Invoke-RestMethod -Uri "$base/projects/$($project.id)/simulate" -Method POST -Body $simConfig -ContentType "application/json" -Headers $headers
Write-Host "Simulation ID: $($sim.id), Status: $($sim.status)" -ForegroundColor Green

# 6. Poll status
Write-Host "`n=== 6. POLLING STATUS ===" -ForegroundColor Cyan
$maxPolls = 60
for ($i = 0; $i -lt $maxPolls; $i++) {
    Start-Sleep 5
    $status = Invoke-RestMethod -Uri "$base/simulations/$($sim.id)/status" -Headers $headers
    Write-Host "[$i] Status: $($status.status)" -ForegroundColor Yellow
    
    if ($status.status -eq "completed" -or $status.status -eq "failed") {
        break
    }
}

if ($status.status -eq "completed") {
    Write-Host "`n=== 7. GET REPORT ===" -ForegroundColor Cyan
    $report = Invoke-RestMethod -Uri "$base/simulations/$($sim.id)/report" -Headers $headers
    Write-Host $report.markdown -ForegroundColor White
    
    Write-Host "`n=== STATS ===" -ForegroundColor Cyan
    Write-Host "Rounds: $($status.total_rounds)" 
    Write-Host "Tokens: $($status.token_usage)"
    Write-Host "Cost: $($status.cost_usd) USD"
} else {
    Write-Host "Simulation failed or timed out!" -ForegroundColor Red
    $simData = Invoke-RestMethod -Uri "$base/simulations/$($sim.id)" -Headers $headers
    Write-Host $simData -ForegroundColor Red
}
