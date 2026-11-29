<#
.SYNOPSIS
  기기 측정 세션 도구: adb 로 기기 확인·logcat 저장·화면 녹화·metrics.csv 받기, 관리 API 로 올리기.

.DESCRIPTION
  절차는 docs/ops/RUNBOOK.md '기기 측정 세션'. 출력은 scripts/out/device/<세션 시각>/ (gitignore).
  logcat-start 는 폰의 누적 metrics.csv 를 기준 파일 <세션>\metrics.before.csv 로 받아 두고, 요약은 그 jobId 줄을 뺀다(--exclude).
  새 세션 폴더는 logcat-start 가 만들고, 다른 명령은 가장 최근 세션 폴더를 쓴다(-Session 으로 지정).

    check           adb·기기·앱 설치·폰의 metrics.csv 확인(파일을 만들지 않음)
    logcat-start    새 세션 폴더에 logcat(Unity, AndroidRuntime:E)을 백그라운드로 저장
    logcat-stop     logcat 을 멈추고 [BesideMetric]·first_ar_display 줄 수를 보인다
    record          화면 녹화 -Count 번(번마다 180 s, screenrecord 상한), 세션 폴더로 옮기고 폰에서 지운다
    pull-metrics    폰의 metrics.csv 를 세션 폴더로 받는다(배치 뒤 30 s 가 지나야 줄이 생긴다)
    upload-metrics  세션의 metrics.csv 를 POST /api/v1/admin/client-metrics 로 올린다(-BaseUrl -User).
                    비밀번호는 Read-Host 로 받아 curl 표준 입력 설정(-K -)으로만 넘긴다(명령줄·파일에 남지 않음)

  adb 는 -Adb → PATH → %LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe 순서로 찾는다.
  adb·기기가 없으면 안내하고 종료 1.

.EXAMPLE
  .\scripts\device_session.ps1 check
  .\scripts\device_session.ps1 record -Count 2
  .\scripts\device_session.ps1 upload-metrics -BaseUrl https://<서버> -User <관리 계정>
#>
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet("check", "logcat-start", "logcat-stop", "record", "pull-metrics", "upload-metrics")]
    [string]$Command,
    [string]$Adb = "",
    [string]$Serial = "",
    [ValidatePattern('^[0-9A-Za-z_-]+$')]
    [string]$Session = "",
    [ValidateRange(1, 20)]
    [int]$Count = 1,
    [string]$BaseUrl = "",
    [string]$User = "",
    [string]$Package = "com.unity.template.ar_mobile"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$deviceRoot = Join-Path $root "scripts\out\device"
$recordSeconds = 180
$remoteMetrics = "/sdcard/Android/data/$Package/files/metrics/metrics.csv"

function Fail([string]$message) {
    Write-Host $message
    exit 1
}

function Find-Adb {
    if ($Adb) {
        if (Test-Path $Adb) { return (Resolve-Path $Adb).Path }
        Fail "adb 가 없다: $Adb"
    }
    $cmd = Get-Command adb -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $sdk = Join-Path $env:LOCALAPPDATA "Android\Sdk\platform-tools\adb.exe"
    if (Test-Path $sdk) { return $sdk }
    Fail ("adb 를 찾지 못했다(-Adb, PATH, $sdk).`n" +
        "Android SDK platform-tools 를 설치하거나, Unity Android 모듈의 adb 를 -Adb 로 준다" +
        "(예: C:\Program Files\Unity\Hub\Editor\<버전>\Editor\Data\PlaybackEngines\AndroidPlayer\SDK\platform-tools\adb.exe).")
}

function Invoke-Adb {
    $serialArgs = @()
    if ($Serial) { $serialArgs = @("-s", $Serial) }
    & $script:AdbPath @serialArgs @args
}

function Assert-Device {
    $lines = & $script:AdbPath devices
    $ready = @($lines | Where-Object { $_ -match "^\S+\s+device$" } | ForEach-Object { ($_ -split "\s+")[0] })
    $other = @($lines | Where-Object { $_ -match "^\S+\s+(unauthorized|offline)$" })
    if ($Serial) {
        if ($ready -notcontains $Serial) { Fail "기기 $Serial 가 연결돼 있지 않다(adb devices 에 device 로 없음)." }
        return
    }
    if ($ready.Count -eq 0) {
        $hint = ""
        if ($other.Count -gt 0) { $hint = "`n폰 화면의 'USB 디버깅 허용' 을 누른다: $($other -join ', ')" }
        Fail ("연결된 기기가 없다. 데이터 케이블로 연결하고 개발자 옵션의 USB 디버깅을 켠다." + $hint)
    }
    if ($ready.Count -gt 1) { Fail "기기가 여러 대다($($ready -join ', ')). -Serial 로 하나를 고른다." }
}

function Get-SessionDir([bool]$new) {
    if ($Session) {
        $dir = Join-Path $deviceRoot $Session
    }
    else {
        $last = $null
        if (-not $new -and (Test-Path $deviceRoot)) {
            $last = Get-ChildItem $deviceRoot -Directory | Sort-Object Name | Select-Object -Last 1
        }
        if ($last) { $dir = $last.FullName }
        else { $dir = Join-Path $deviceRoot (Get-Date -Format "yyyyMMdd-HHmmss") }
    }
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    return $dir
}

function Get-LogcatProcess([string]$dir) {
    $pidFile = Join-Path $dir "logcat.pid"
    if (-not (Test-Path $pidFile)) { return $null }
    $id = [int](Get-Content $pidFile -TotalCount 1)
    $p = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($p -and $p.ProcessName -eq "adb") { return $p }
    return $null
}

if ($Command -eq "upload-metrics") {
    if (-not $BaseUrl) { Fail "-BaseUrl 이 필요하다(예: https://<서버>)." }
    $base = $BaseUrl.Trim().TrimEnd("/")
    $uri = [Uri]$base
    if ($uri.Scheme -ne "https" -and $uri.Host -notin @("localhost", "127.0.0.1")) {
        Fail "비밀번호를 평문으로 보내지 않도록 https 주소만 받는다(로컬 localhost·127.0.0.1 은 http 허용): $base"
    }
    $dir = Get-SessionDir $false
    $csv = Join-Path $dir "metrics.csv"
    if (-not (Test-Path $csv)) { Fail "세션에 metrics.csv 가 없다: $csv (먼저 pull-metrics)" }

    $config = ""
    if ($User) {
        $secure = Read-Host "관리 비밀번호($User)" -AsSecureString
        $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        try { $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
        $escaped = ("{0}:{1}" -f $User, $plain).Replace('\', '\\').Replace('"', '\"')
        $config = "user = `"$escaped`""
        $plain = $null
    }

    $response = Join-Path $dir "upload-response.json"
    $oldEncoding = $OutputEncoding
    $OutputEncoding = New-Object Text.UTF8Encoding $false
    Push-Location $dir
    try {
        # Relative file names: curl runs in the session folder, so a non-ASCII path never reaches curl.
        $code = $config | & curl.exe -sS -K - -X POST -F "file=@metrics.csv;type=text/csv" -o "upload-response.json" -w "%{http_code}" "$base/api/v1/admin/client-metrics"
        $curlExit = $LASTEXITCODE
    }
    finally {
        Pop-Location
        $OutputEncoding = $oldEncoding
        $config = $null
    }
    if ($curlExit -ne 0) { Fail "curl 실패(종료 $curlExit)." }
    Write-Host "HTTP $code"
    if (Test-Path $response) { Get-Content $response -Encoding UTF8 | Write-Host }
    if ("$code" -ne "200") { exit 1 }
    exit 0
}

$script:AdbPath = Find-Adb
Write-Host "adb: $script:AdbPath"
Assert-Device

switch ($Command) {
    "check" {
        $model = (Invoke-Adb shell getprop ro.product.model | Out-String).Trim()
        $android = (Invoke-Adb shell getprop ro.build.version.release | Out-String).Trim()
        Write-Host "기기: $model (Android $android)"
        $installed = (Invoke-Adb shell pm list packages $Package | Out-String)
        if ($installed -notmatch [Regex]::Escape("package:$Package")) {
            Fail "앱($Package)이 설치돼 있지 않다."
        }
        Write-Host "앱: $Package 설치됨"
        $lineCount = (Invoke-Adb shell "cat $remoteMetrics 2>/dev/null | wc -l" | Out-String).Trim()
        if ($lineCount -match "^\d+$" -and [int]$lineCount -gt 0) {
            Write-Host "폰의 metrics.csv: $lineCount 줄(헤더 포함, 이전 세션 줄도 들어 있다)"
        }
        else {
            Write-Host "폰의 metrics.csv: 아직 없다(배치 뒤 30 s 가 지나야 첫 줄이 써진다)"
        }
    }
    "logcat-start" {
        $dir = Get-SessionDir $true
        $running = Get-LogcatProcess $dir
        if ($running) { Fail "이 세션의 logcat 이 이미 돌고 있다(PID $($running.Id))." }
        # Base file: the phone's metrics.csv only grows, so the summary drops the jobIds already in it.
        $before = Join-Path $dir "metrics.before.csv"
        if (Test-Path $before) {
            Write-Host "기준 파일이 이미 있다(덮어쓰지 않음): $before"
        }
        else {
            $lineCount = (Invoke-Adb shell "cat $remoteMetrics 2>/dev/null | wc -l" | Out-String).Trim()
            if ($lineCount -match "^\d+$" -and [int]$lineCount -gt 0) {
                Invoke-Adb pull $remoteMetrics $before
                if ($LASTEXITCODE -ne 0) { Fail "기준 metrics.csv 를 받지 못했다: $remoteMetrics" }
                $baseRows = @(Get-Content $before -Encoding UTF8 | Where-Object { $_.Trim() }).Count - 1
                Write-Host "기준 파일: $before (데이터 줄 $baseRows, 요약에서 뺀다)"
            }
            else {
                Write-Host "기준 파일 없음(첫 세션)"
            }
        }
        $log = Join-Path $dir "logcat.txt"
        $argLine = "logcat -v threadtime -T 1 -s Unity:V AndroidRuntime:E"
        if ($Serial) { $argLine = "-s $Serial $argLine" }
        $p = Start-Process -FilePath $script:AdbPath -ArgumentList $argLine -RedirectStandardOutput $log `
            -RedirectStandardError (Join-Path $dir "logcat.err.txt") -WindowStyle Hidden -PassThru
        Set-Content -Path (Join-Path $dir "logcat.pid") -Value $p.Id
        Write-Host "logcat 저장 시작: $log (PID $($p.Id))"
        Write-Host "세션 폴더: $dir"
    }
    "logcat-stop" {
        $dir = Get-SessionDir $false
        $p = Get-LogcatProcess $dir
        if (-not $p) { Fail "이 세션($dir)에 돌고 있는 logcat 이 없다." }
        Stop-Process -Id $p.Id
        Remove-Item (Join-Path $dir "logcat.pid")
        $log = Join-Path $dir "logcat.txt"
        $metric = @(Select-String -Path $log -Pattern "[BesideMetric]" -SimpleMatch).Count
        $firstAr = @(Select-String -Path $log -Pattern '"stage":"first_ar_display"' -SimpleMatch).Count
        Write-Host "logcat 멈춤: $log"
        Write-Host "[BesideMetric] $metric 줄, first_ar_display $firstAr 줄"
    }
    "record" {
        $dir = Get-SessionDir $false
        for ($i = 1; $i -le $Count; $i++) {
            $name = "screen-{0}-{1:00}.mp4" -f (Get-Date -Format "HHmmss"), $i
            $remote = "/sdcard/$name"
            Write-Host "녹화 $i/$Count 시작 ($recordSeconds s): $name"
            Invoke-Adb shell screenrecord --time-limit $recordSeconds $remote
            if ($LASTEXITCODE -ne 0) { Fail "screenrecord 실패(종료 $LASTEXITCODE)." }
            Invoke-Adb pull $remote (Join-Path $dir $name)
            if ($LASTEXITCODE -ne 0) { Fail "녹화 파일을 받지 못했다: $remote" }
            Invoke-Adb shell rm -f $remote
        }
        Write-Host "녹화 $Count 개: $dir"
    }
    "pull-metrics" {
        $dir = Get-SessionDir $false
        $local = Join-Path $dir "metrics.csv"
        Invoke-Adb pull $remoteMetrics $local
        if ($LASTEXITCODE -ne 0) {
            Fail "metrics.csv 를 받지 못했다: $remoteMetrics (배치 뒤 30 s 가 지났는지, 패키지 이름 -Package 확인)"
        }
        $rows = @(Get-Content $local -Encoding UTF8 | Where-Object { $_.Trim() }).Count - 1
        Write-Host "받음: $local (데이터 줄 $rows, 이전 세션 줄 포함)"
        $before = Join-Path $dir "metrics.before.csv"
        $exclude = ""
        if (Test-Path $before) { $exclude = " --exclude `"$before`"" }
        else { Write-Host "기준 파일 없음: 폰의 줄을 모두 요약한다(첫 세션이 아니면 이전 세션 줄이 섞인다)" }
        Write-Host "요약(리포 루트에서):"
        Write-Host "  & `"`$env:TEMP\beside-venv\Scripts\python.exe`" -I scripts/metrics_summary.py `"$local`"$exclude --out `"$(Join-Path $dir 'summary.md')`""
    }
}
exit 0
