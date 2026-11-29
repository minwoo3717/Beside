<#
.SYNOPSIS
  시연 APK 를 batchmode 로 빌드한다(unity/Assets/Beside/Editor/BesideBuild.cs 의 BuildDemoApk).

.DESCRIPTION
  씬 파일(SampleScene.unity)의 JobManager baseUrl 은 그대로 두고, 빌드되는 씬 사본에만 시연 서버 주소를 넣는다.
  결과는 unity/Builds/BesideApp-demo-<git 짧은 sha>.apk, 로그는 scripts/out/unity-build-<시각>.log.
  Unity 에디터가 이 프로젝트를 열고 있으면 batchmode 가 실패한다. 에디터를 닫고 돌린다.
  Unity 의 종료 코드를 그대로 돌려준다(성공 0).

.EXAMPLE
  .\scripts\build_demo_apk.ps1
  .\scripts\build_demo_apk.ps1 -BaseUrl https://example.trycloudflare.com
#>
param(
    [string]$UnityPath = "",
    [string]$BaseUrl = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root "unity"

if (-not $UnityPath) {
    $versionFile = Join-Path $project "ProjectSettings\ProjectVersion.txt"
    $line = Select-String -Path $versionFile -Pattern '^m_EditorVersion:\s*(\S+)' | Select-Object -First 1
    if (-not $line) { Write-Host "ProjectVersion.txt 에서 Unity 버전을 읽지 못했다: $versionFile"; exit 1 }
    $version = $line.Matches[0].Groups[1].Value
    $UnityPath = "C:\Program Files\Unity\Hub\Editor\$version\Editor\Unity.exe"
}
if (-not (Test-Path $UnityPath)) {
    Write-Host "Unity 가 없다: $UnityPath (-UnityPath 로 지정)"
    exit 1
}

$androidPlayer = Join-Path (Split-Path -Parent $UnityPath) "Data\PlaybackEngines\AndroidPlayer"
if (-not (Test-Path $androidPlayer)) {
    Write-Host "Android 모듈 없음: $androidPlayer"
    Write-Host "Unity Hub > Installs > 이 버전 > Add modules > Android Build Support(OpenJDK, Android SDK & NDK Tools) 를 설치한 뒤 다시 돌린다."
    exit 1
}

$outDir = Join-Path $root "scripts\out"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$log = Join-Path $outDir ("unity-build-{0}.log" -f (Get-Date -Format "yyyyMMdd-HHmmss"))

$argLine = "-batchmode -nographics -quit -buildTarget Android -projectPath `"$project`" -executeMethod Beside.EditorTools.BesideBuild.BuildDemoApk -logFile `"$log`""

# BESIDE_BASE_URL 은 이 프로세스와 Unity 자식 프로세스에만 둔다.
$oldBaseUrl = $env:BESIDE_BASE_URL
if ($BaseUrl) { $env:BESIDE_BASE_URL = $BaseUrl }
try {
    Write-Host "Unity: $UnityPath"
    Write-Host "로그: $log"
    $p = Start-Process -FilePath $UnityPath -ArgumentList $argLine -Wait -PassThru -NoNewWindow
    $code = $p.ExitCode
}
finally {
    $env:BESIDE_BASE_URL = $oldBaseUrl
}

if (Test-Path $log) {
    Select-String -Path $log -Pattern '\[BesideBuild\]' | ForEach-Object { Write-Host $_.Line }
}
Write-Host "Unity 종료 코드: $code"
exit $code
