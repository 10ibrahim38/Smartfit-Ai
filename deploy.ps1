# Deploys SmartFit AI to Google Cloud with one command (Windows PowerShell). Safe to run again: finished steps are
# skipped or updated. See DEPLOY.md.
#
#   .\deploy.ps1 -ProjectId your-project-id            first deployment, or a full re-run
#   .\deploy.ps1 -ProjectId your-project-id -CodeOnly  only rebuild and redeploy the code
#
# What it creates: a PostgreSQL database (Cloud SQL), a private measurement service and the public app (Cloud Run).
# The database password is generated here, stored only in Google Secret Manager, and never shown.
param(
    [Parameter(Mandatory = $true)][ValidatePattern('^[a-z][a-z0-9-]{4,28}[a-z0-9]$')][string]$ProjectId,
    [string]$Region = "asia-south1",          # Mumbai
    # Leave these empty: the script reads them from Firebase. Fill them in only if that step fails.
    [string]$FirebaseApiKey = "",
    [string]$FirebaseAppId = "",
    [string]$FirebaseAuthDomain = "",
    [switch]$CodeOnly
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = "SilentlyContinue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Db = "smartfit-db"
$Secret = "smartfit-database-url"
$Repo = "$Region-docker.pkg.dev/$ProjectId/smartfit"
$Tag = Get-Date -Format "yyyyMMdd-HHmmss"
$AppImage = "$Repo/app:$Tag"
$MeasureImage = "$Repo/measurement:$Tag"
$AppSa = "smartfit-app@$ProjectId.iam.gserviceaccount.com"
$MeasureSa = "smartfit-measure@$ProjectId.iam.gserviceaccount.com"
$Clock = [Diagnostics.Stopwatch]::StartNew()

function Write-Step([string]$Text) { Write-Host ("`n[{0:mm\:ss}] {1}" -f $Clock.Elapsed, $Text) -ForegroundColor Cyan }
function Stop-Deploy([string]$Text) { Write-Host "`nSTOPPED: $Text" -ForegroundColor Red; exit 1 }

# Runs gcloud and returns its output; stops the script when it fails.
function Invoke-Gcloud {
    $out = & $Gcloud @args --project=$ProjectId --quiet
    if ($LASTEXITCODE -ne 0) { Stop-Deploy "this step failed: gcloud $($args[0..2] -join ' '). The reason is printed above." }
    return $out
}
# True when a resource already exists. Its "not found" message is hidden.
function Test-Gcloud {
    $ErrorActionPreference = "Continue"
    & $Gcloud @args --project=$ProjectId --quiet 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}
# New service accounts can take a few seconds to become visible, so permission changes are retried.
function Add-Role {
    for ($i = 1; $i -le 6; $i++) {
        if (Test-Gcloud @args) { return }
        Start-Sleep -Seconds 5
    }
    Invoke-Gcloud @args | Out-Null
}
function Invoke-GoogleApi([string]$Method, [string]$Url, $Body) {
    $token = (& $Gcloud auth print-access-token --quiet | Select-Object -First 1)
    $p = @{ Method = $Method; Uri = $Url; Headers = @{ Authorization = "Bearer $token"; "x-goog-user-project" = $ProjectId } }
    if ($null -ne $Body) { $p.Body = ($Body | ConvertTo-Json -Depth 6); $p.ContentType = "application/json" }
    # A service that was only just turned on can answer 403 for a short while.
    for ($i = 1; ; $i++) {
        try { return Invoke-RestMethod @p }
        catch {
            $status = 0; if ($_.Exception.Response) { $status = [int]$_.Exception.Response.StatusCode }
            if ($status -ne 403 -or $i -ge 5) { throw }
            Start-Sleep -Seconds 8
        }
    }
}
# Waits for a Cloud Build started with --async.
function Wait-Build([string]$Id, [string]$Name) {
    while ($true) {
        $s = Invoke-Gcloud builds describe $Id "--format=value(status)"
        if ($s -eq "SUCCESS") { Write-Host "  $Name image built"; return }
        if ($s -notin @("QUEUED", "PENDING", "WORKING")) {
            Stop-Deploy "building the $Name image ended with $s. Log: https://console.cloud.google.com/cloud-build/builds/${Id}?project=$ProjectId"
        }
        Start-Sleep -Seconds 8
    }
}

# ---------------------------------------------------------------- 1. checks before anything is created
Write-Step "Checking this PC and the Google Cloud project"
# gcloud.cmd, not gcloud: Windows may block the gcloud.ps1 script. The extra folders cover a terminal opened before the install.
$Gcloud = @((Get-Command gcloud.cmd -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source),
    "$env:LOCALAPPDATA\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd",
    "${env:ProgramFiles(x86)}\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd",
    "$env:ProgramFiles\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd") |
    Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $Gcloud) { Stop-Deploy "Google Cloud CLI is not installed. Run: winget install Google.CloudSDK" }
$account = & $Gcloud auth list "--filter=status:ACTIVE" "--format=value(account)"
if (-not $account) { Stop-Deploy "you are not signed in. Run: gcloud.cmd auth login" }
if (-not (Test-Gcloud projects describe $ProjectId)) { Stop-Deploy "project '$ProjectId' was not found for the account you signed in with." }
$billing = & $Gcloud billing projects describe $ProjectId "--format=value(billingEnabled)" --quiet
if ($billing -ne "True") { Stop-Deploy "billing is not turned on for '$ProjectId': https://console.cloud.google.com/billing/linkedaccount?project=$ProjectId" }
$number = Invoke-Gcloud projects describe $ProjectId "--format=value(projectNumber)"
Write-Host "  Project and billing are ready"

if (-not $CodeOnly) {
    Write-Step "Turning on the Google services"
    Invoke-Gcloud services enable run.googleapis.com sqladmin.googleapis.com cloudbuild.googleapis.com `
        artifactregistry.googleapis.com secretmanager.googleapis.com iam.googleapis.com compute.googleapis.com `
        firebase.googleapis.com identitytoolkit.googleapis.com | Out-Null

    # Firebase is checked before the database is created, so a missing setting costs nothing.
    Write-Step "Reading the Firebase settings"
    if (-not ($FirebaseApiKey -and $FirebaseAppId)) {
        $fb = "https://firebase.googleapis.com/v1beta1/projects/$ProjectId"
        try { $apps = @((Invoke-GoogleApi GET "$fb/webApps").apps | Where-Object { $_ }) }
        catch { Stop-Deploy "Firebase is not set up on this project yet (DEPLOY.md, step 2). $($_.Exception.Message)" }
        if ($apps.Count -eq 0) { Stop-Deploy "Firebase has no web app yet. Add one (DEPLOY.md, step 2), then run this again." }
        $web = Invoke-GoogleApi GET "$fb/webApps/$($apps[0].appId)/config"
        $FirebaseApiKey = $web.apiKey; $FirebaseAppId = $web.appId; $FirebaseAuthDomain = $web.authDomain
    }
    if (-not $FirebaseAuthDomain) { $FirebaseAuthDomain = "$ProjectId.firebaseapp.com" }
    try { $auth = Invoke-GoogleApi GET "https://identitytoolkit.googleapis.com/admin/v2/projects/$ProjectId/config" }
    catch { Stop-Deploy "Firebase Authentication is not started. Open it, choose Get started and enable Email/Password (DEPLOY.md, step 2)." }
    if (-not $auth.signIn.email.enabled) { Stop-Deploy "Email/Password sign-in is off in Firebase Authentication. Turn it on (DEPLOY.md, step 2)." }
    Write-Host "  Firebase is ready"

    Write-Step "Preparing accounts and permissions"
    if (-not (Test-Gcloud artifacts repositories describe smartfit --location=$Region)) {
        Invoke-Gcloud artifacts repositories create smartfit --repository-format=docker --location=$Region | Out-Null
    }
    foreach ($sa in @(@($AppSa, "smartfit-app"), @($MeasureSa, "smartfit-measure"))) {
        if (-not (Test-Gcloud iam service-accounts describe $sa[0])) { Invoke-Gcloud iam service-accounts create $sa[1] | Out-Null }
    }
    Add-Role projects add-iam-policy-binding $ProjectId "--member=serviceAccount:$AppSa" --role=roles/cloudsql.client --condition=None
    # New projects build with this account, which starts without build permissions.
    Add-Role projects add-iam-policy-binding $ProjectId "--member=serviceAccount:$number-compute@developer.gserviceaccount.com" --role=roles/cloudbuild.builds.builder --condition=None

    Write-Step "Starting the database (Google takes several minutes the first time; the builds run meanwhile)"
    if (Test-Gcloud sql instances describe $Db) { Write-Host "  The database already exists" }
    else {
        Invoke-Gcloud sql instances create $Db --database-version=POSTGRES_16 --edition=ENTERPRISE --tier=db-f1-micro `
            --region=$Region --storage-size=10 --storage-auto-increase --async | Out-Null
    }
}

# ---------------------------------------------------------------- 2. build both containers at the same time
Write-Step "Uploading the code and building both containers"
$appBuild = Invoke-Gcloud builds submit $Root --tag=$AppImage --timeout=1800 --async "--format=value(id)" | Select-Object -Last 1
$measureBuild = Invoke-Gcloud builds submit "$Root\services\measurement" --tag=$MeasureImage --timeout=1800 --async "--format=value(id)" | Select-Object -Last 1

if (-not $CodeOnly) {
    Write-Step "Waiting for the database"
    while ((Invoke-Gcloud sql instances describe $Db "--format=value(state)") -ne "RUNNABLE") { Start-Sleep -Seconds 10 }
    Write-Host "  The database is running"
    if (-not (Test-Gcloud sql databases describe smartfit --instance=$Db)) {
        Invoke-Gcloud sql databases create smartfit --instance=$Db | Out-Null
    }
    if (-not (Test-Gcloud secrets versions describe latest --secret=$Secret)) {
        # Letters and digits only, so it can sit inside the connection address.
        $bytes = New-Object byte[] 24
        [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
        $pw = -join ($bytes | ForEach-Object { $_.ToString("x2") })
        $tmp = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString("N"))
        try {
            # Passed in a temporary file, not on the command line, and deleted straight after.
            [IO.File]::WriteAllText($tmp, "--password: `"$pw`"`n")
            if (Test-Gcloud sql users describe smartfit --instance=$Db) {
                Invoke-Gcloud sql users set-password smartfit --instance=$Db "--flags-file=$tmp" | Out-Null
            } else {
                Invoke-Gcloud sql users create smartfit --instance=$Db "--flags-file=$tmp" | Out-Null
            }
            [IO.File]::WriteAllText($tmp, "postgresql+psycopg2://smartfit:$pw@/smartfit?host=/cloudsql/${ProjectId}:${Region}:$Db")
            if (-not (Test-Gcloud secrets describe $Secret)) {
                Invoke-Gcloud secrets create $Secret --replication-policy=automatic | Out-Null
            }
            Invoke-Gcloud secrets versions add $Secret "--data-file=$tmp" | Out-Null
        } finally { Remove-Item $tmp -Force -ErrorAction SilentlyContinue; $pw = $null }
    }
    Add-Role secrets add-iam-policy-binding $Secret "--member=serviceAccount:$AppSa" --role=roles/secretmanager.secretAccessor
}

Write-Step "Waiting for the builds"
Wait-Build $measureBuild "measurement"
Wait-Build $appBuild "app"

# ---------------------------------------------------------------- 3. deploy
Write-Step "Deploying the measurement service (private: only the app can call it)"
Invoke-Gcloud run deploy smartfit-measurement --image=$MeasureImage --region=$Region --no-allow-unauthenticated `
    --service-account=$MeasureSa --memory=1Gi --cpu=1 --cpu-boost --concurrency=4 --max-instances=2 --timeout=60 | Out-Null
$MeasureUrl = Invoke-Gcloud run services describe smartfit-measurement --region=$Region "--format=value(status.url)"
Add-Role run services add-iam-policy-binding smartfit-measurement --region=$Region "--member=serviceAccount:$AppSa" --role=roles/run.invoker

Write-Step "Deploying the app"
$deploy = @("run", "deploy", "smartfit-ai", "--image=$AppImage", "--region=$Region")
if (-not $CodeOnly) {
    # One instance: the smallest database allows few connections. The longer time limits cover the measurement
    # service starting up after a quiet period.
    $vars = @("AUTH_MODE=firebase", "FIREBASE_PROJECT_ID=$ProjectId", "FIREBASE_API_KEY=$FirebaseApiKey",
        "FIREBASE_AUTH_DOMAIN=$FirebaseAuthDomain", "FIREBASE_APP_ID=$FirebaseAppId", "MEASUREMENT_URL=$MeasureUrl",
        "MEASUREMENT_AUTH=gcp", "MEASUREMENT_TIMEOUT_S=40", "MEASUREMENT_PHOTO_TIMEOUT_S=55") -join ","
    $deploy += @("--allow-unauthenticated", "--service-account=$AppSa", "--memory=1Gi", "--cpu=1", "--cpu-boost",
        "--max-instances=1", "--add-cloudsql-instances=${ProjectId}:${Region}:$Db",
        "--set-secrets=DATABASE_URL=${Secret}:latest", "--set-env-vars=$vars")
}
Invoke-Gcloud @deploy | Out-Null
$Url = Invoke-Gcloud run services describe smartfit-ai --region=$Region "--format=value(status.url)"
$AppHost = ([Uri]$Url).Host

if (-not $CodeOnly) {
    Write-Step "Allowing the new address in Firebase"
    try {
        $cfg = "https://identitytoolkit.googleapis.com/admin/v2/projects/$ProjectId/config"
        $domains = @((Invoke-GoogleApi GET $cfg).authorizedDomains | Where-Object { $_ })
        if ($domains -notcontains $AppHost) {
            Invoke-GoogleApi PATCH "${cfg}?updateMask=authorizedDomains" @{ authorizedDomains = @($domains + $AppHost) } | Out-Null
        }
        Write-Host "  $AppHost is allowed"
    } catch {
        Write-Host "  Do this by hand: Firebase > Authentication > Settings > Authorized domains > add $AppHost" -ForegroundColor Yellow
    }
}

# ---------------------------------------------------------------- 4. check the live site
Write-Step "Checking the live site"
$bad = 0
foreach ($path in @("/health", "/", "/signin/", "/demo/", "/widget.js", "/widget-camera.js", "/v1/public-config")) {
    try { $code = [int](Invoke-WebRequest "$Url$path" -UseBasicParsing -TimeoutSec 60).StatusCode } catch { $code = 0 }
    if ($code -ne 200) { $bad++ }
    Write-Host ("  {0,-20} {1}" -f $path, $(if ($code -eq 200) { "OK" } else { "FAILED" }))
}
$status = 200
try { Invoke-WebRequest "$MeasureUrl/health" -UseBasicParsing -TimeoutSec 60 | Out-Null }
catch { $status = 0; if ($_.Exception.Response) { $status = [int]$_.Exception.Response.StatusCode } }
if ($status -in 401, 403) { Write-Host "  measurement service  private, OK" }
else { $bad++; Write-Host "  measurement service should refuse the public but answered $status" }
if ($bad -gt 0) { Stop-Deploy "$bad check(s) failed on $Url. Logs: gcloud.cmd run services logs read smartfit-ai --region $Region --project $ProjectId --limit 50" }

Write-Host ("`nLIVE in {0:mm\:ss}: {1}" -f $Clock.Elapsed, $Url) -ForegroundColor Green
Write-Host "Next: create an account there, connect a store, make a Test key and add $Url to Allowed domains."
