param(
    [switch]$Loop
)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$KeyFile = Join-Path $ScriptDir "key.txt"
$UserAgent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

function Get-GoldenKey {
    if ($env:FUNPAY_GOLDEN_KEY -and $env:FUNPAY_GOLDEN_KEY.Trim().Length -gt 0) {
        return $env:FUNPAY_GOLDEN_KEY.Trim()
    }
    if (Test-Path $KeyFile) {
        $saved = (Get-Content $KeyFile -Raw).Trim()
        if ($saved.Length -gt 0) {
            return $saved
        }
    }
    $entered = (Read-Host "Введите ваш golden_key от FunPay (сохранится локально в autobump\key.txt)").Trim()
    if ($entered.Length -eq 0) {
        throw "golden_key не может быть пустым."
    }
    Set-Content -Path $KeyFile -Value $entered -Encoding ASCII
    return $entered
}

function Invoke-FunPayBump {
    param([string]$GoldenKey)

    $cj = Join-Path $env:TEMP ("fp_bump_" + [guid]::NewGuid().ToString("N") + ".txt")
    try {
        "funpay.com`tFALSE`t/`tTRUE`t0`tgolden_key`t$GoldenKey" | Set-Content $cj -Encoding ASCII

        $homeHtml = curl.exe -s -b $cj -c $cj -H "User-Agent: $UserAgent" "https://funpay.com/"
        $appMatch = [regex]::Match($homeHtml, 'data-app-data="([^"]+)"')
        if (-not $appMatch.Success) {
            Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Ошибка: не удалось получить данные страницы FunPay." -ForegroundColor Red
            return
        }

        $appJson = [System.Net.WebUtility]::HtmlDecode($appMatch.Groups[1].Value) | ConvertFrom-Json
        $userId = [int]$appJson.userId
        if ($userId -eq 0) {
            Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Ошибка авторизации (userId=0). Проверьте golden_key." -ForegroundColor Red
            return
        }

        $profileHtml = curl.exe -s -b $cj -c $cj -H "User-Agent: $UserAgent" "https://funpay.com/users/$userId/"
        $offerIds = [regex]::Matches($profileHtml, 'https://funpay\.com/lots/offer\?id=(\d+)') |
            ForEach-Object { $_.Groups[1].Value } |
            Select-Object -Unique

        if (-not $offerIds -or $offerIds.Count -eq 0) {
            Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Активных лотов на профиле $userId не найдено." -ForegroundColor Yellow
            return
        }

        $nodeIds = New-Object System.Collections.Generic.HashSet[string]
        foreach ($offerId in $offerIds) {
            $editHtml = curl.exe -s -b $cj -c $cj -H "User-Agent: $UserAgent" "https://funpay.com/lots/offerEdit?offer=$offerId"
            $nodeMatch = [regex]::Match($editHtml, 'name="node_id"\s+value="(\d+)"')
            if ($nodeMatch.Success) {
                [void]$nodeIds.Add($nodeMatch.Groups[1].Value)
            }
            Start-Sleep -Milliseconds 300
        }

        Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Профиль $userId | Активных категорий: $($nodeIds.Count)" -ForegroundColor Cyan

        foreach ($nodeId in $nodeIds) {
            $tradeHtml = curl.exe -s -b $cj -c $cj -H "User-Agent: $UserAgent" "https://funpay.com/lots/$nodeId/trade"
            $csrfMatch = [regex]::Match($tradeHtml, '"csrf-token":"([^"]+)"')
            $gameMatch = [regex]::Match($tradeHtml, 'data-game="(\d+)"')

            $csrf = if ($csrfMatch.Success) { $csrfMatch.Groups[1].Value } else { $appJson.'csrf-token' }
            $gameId = if ($gameMatch.Success) { $gameMatch.Groups[1].Value } else { "" }

            if (-not $gameId) {
                Write-Host "  -> node $nodeId : не найден game_id" -ForegroundColor Yellow
                continue
            }

            $resRaw = curl.exe -s -b $cj -c $cj -X POST "https://funpay.com/lots/raise" `
                -H "User-Agent: $UserAgent" `
                -H "X-Requested-With: XMLHttpRequest" `
                -H "Referer: https://funpay.com/lots/$nodeId/trade" `
                -H "X-CSRF-Token: $csrf" `
                -d "game_id=$gameId&node_id=$nodeId"

            try {
                $resObj = $resRaw | ConvertFrom-Json
                if ($resObj.error) {
                    Write-Host "  -> node $nodeId (game $gameId): $($resObj.msg)" -ForegroundColor Yellow
                } else {
                    Write-Host "  -> node $nodeId (game $gameId): Успешно поднято! ($($resObj.msg))" -ForegroundColor Green
                }
            } catch {
                Write-Host "  -> node $nodeId (game $gameId): $resRaw"
            }

            Start-Sleep -Seconds 1
        }
    } catch {
        Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Ошибка запроса: $_" -ForegroundColor Red
    } finally {
        Remove-Item $cj -Force -ErrorAction SilentlyContinue
    }
}

$goldenKey = Get-GoldenKey

if ($Loop) {
    Write-Host "==============================================" -ForegroundColor Cyan
    Write-Host "  FunPay Auto-Bump запущен (интервал: 4 часа)" -ForegroundColor Cyan
    Write-Host "  Не закрывайте это окно, пока хотите поднимать" -ForegroundColor Cyan
    Write-Host "==============================================" -ForegroundColor Cyan
    while ($true) {
        Invoke-FunPayBump -GoldenKey $goldenKey
        Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Следующая проверка через 4 часа..." -ForegroundColor DarkGray
        Start-Sleep -Seconds 14430
    }
} else {
    Invoke-FunPayBump -GoldenKey $goldenKey
}
