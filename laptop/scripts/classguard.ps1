# The Windows half of the .bat files.
# Usage: classguard.ps1 start | setup | jetson | pi | public [recordings] | ubuntu ACTION
param([string]$Action = "start", [string]$Ip = "", [string]$Mic = "", [string]$JetsonIp = "")
$Root = Split-Path -Parent $PSScriptRoot
$Settings = Join-Path $Root "classguard-settings.txt"
$Web = if ($env:CG_WEB_PORT) { $env:CG_WEB_PORT } else { "48800" }
$Mqtt = if ($env:CG_MQTT_PORT) { $env:CG_MQTT_PORT } else { "48883" }
$SshFolder = if ($env:CG_SSH_FOLDER) { $env:CG_SSH_FOLDER } else { Join-Path $env:USERPROFILE ".ssh" }
$Key = Join-Path $SshFolder "classguard_laptop"
$Ssh = if ($env:CG_SSH) { $env:CG_SSH } else { "ssh" }
$Scp = if ($env:CG_SCP) { $env:CG_SCP } else { "scp" }
$SshPort = if ($env:CG_SSH_PORT) { [int]$env:CG_SSH_PORT } else { 22 }

function Say($text, $colour = "Gray") { Write-Host "  $text" -ForegroundColor $colour }
function Read-Settings {
    $found = @{}
    if (Test-Path $Settings) {
        foreach ($line in Get-Content $Settings) { if ($line -match '^\s*([A-Z_]+)\s*=\s*(.*?)\s*$') { $found[$Matches[1]] = $Matches[2] } }
    }
    $found
}
function Save-Settings($values) {
    $lines = @("# ClassGuard device settings for this laptop. Made by setup-classguard.bat. Do not put this on GitHub.",
               "# MIC is pi (Raspberry Pi) or jetson (a microphone plugged into the Jetson).",
               "# START_PUBLIC_LINK=on makes start-classguard.bat turn on the public link and open it.",
               "# PUBLIC_LINK is cloudflare or tailscale. See README.md.",
               "# PUBLIC_RECORDINGS=on lets people who sign in through the public link play recordings.",
               "# PUBLIC_PASSWORD_CHECK=off lets accounts with easy passwords use the public demo link. Anyone with the link could guess them.")
    if (-not $values.PUBLIC_LINK) { $values.PUBLIC_LINK = "tailscale" }
    if (-not $values.START_PUBLIC_LINK) { $values.START_PUBLIC_LINK = "off" }
    if (-not $values.PUBLIC_RECORDINGS) { $values.PUBLIC_RECORDINGS = "off" }
    if (-not $values.PUBLIC_PASSWORD_CHECK) { $values.PUBLIC_PASSWORD_CHECK = "on" }
    foreach ($name in "MIC", "JETSON_HOST", "JETSON_USER", "JETSON_IP", "PI_HOST", "PI_USER", "PI_IP", "START_PUBLIC_LINK", "PUBLIC_LINK", "PUBLIC_RECORDINGS", "PUBLIC_PASSWORD_CHECK") { $lines += "$name=$($values[$name])" }
    Set-Content -Path $Settings -Value $lines -Encoding ascii
}
function Test-Ssh($address) {
    $client = New-Object Net.Sockets.TcpClient
    try { $client.ConnectAsync($address, $SshPort).Wait(3000) -and $client.Connected } catch { $false } finally { $client.Close() }
}
# Names keep working when the hotspot gives out new addresses. The last address is the fallback.
function Find-Device($name, $last) {
    $tries = @()
    if ($name) {
        try { $tries += [Net.Dns]::GetHostAddresses($name) | Where-Object { $_.AddressFamily -eq "InterNetwork" } | ForEach-Object { $_.IPAddressToString } } catch { }
    }
    if ($last) { $tries += $last }
    foreach ($address in $tries | Select-Object -Unique) { if (Test-Ssh $address) { return $address } }
    return $null
}
# The alias ties each device to its own identity, so a new address is fine but a different device is refused.
function Get-SshOptions($device) {
    $options = @("-o", "HostKeyAlias=classguard-$device", "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=8",
                 "-o", "ServerAliveInterval=10", "-o", "ServerAliveCountMax=3")
    if (Test-Path $Key) { $options += @("-i", $Key, "-o", "IdentitiesOnly=yes") }
    $options
}
function Test-Web {
    try { $null = Invoke-WebRequest "http://127.0.0.1:$Web/" -UseBasicParsing -TimeoutSec 3; $true } catch { $false }
}
function Invoke-Ubuntu($what, $more) {
    # Lets Ubuntu see these variables, when they are set
    $env:WSLENV = "CG_WEB_PORT:CG_MQTT_PORT:CG_PUBLIC_PORT:CG_STATE:CG_BACKUPS:CG_APP:CG_TOOLS"
    wsl -d Ubuntu --cd $Root -- bash scripts/classguard.sh $what $more
}
function Test-Jetson {
    $text = (Invoke-Ubuntu "devices") -join " "
    ($text -match 'connections=(\d+)') -and ([int]$Matches[1] -ge 2)
}
function Test-Pi($jetson) {
    $options = Get-SshOptions "jetson"
    $text = (& $Ssh @options -o BatchMode=yes "$($config.JETSON_USER)@$jetson" "ss -Htn state established '( sport = :8884 )' | wc -l") -join " "
    ($text -match '(\d+)\s*$') -and ([int]$Matches[1] -ge 1)
}
# True twice in a row, so a connection that comes and goes does not count.
function Wait-For($what, $seconds, [scriptblock]$check, $process) {
    Write-Host "  Waiting for $what" -NoNewline
    $end = (Get-Date).AddSeconds($seconds); $good = 0
    while ((Get-Date) -lt $end) {
        if (& $check) { $good++ } else { $good = 0 }
        if ($good -ge 2) { Write-Host " OK" -ForegroundColor Green; return $true }
        if ($process -and $process.HasExited) { break }
        Write-Host "." -NoNewline; Start-Sleep -Seconds 2
    }
    Write-Host " NOT READY" -ForegroundColor Red; return $false
}
function Get-PublicLink {
    $text = (Invoke-Ubuntu "public-link") -join " "
    if ($text -match 'link=(https://\S+)') { $Matches[1] }
}
function Start-Part($name, $arguments) {
    $file = Join-Path $Root "tools\$name.bat"
    if (-not (Test-Path $file)) { $file = Join-Path $Root "$name.bat" }
    $start = @{ FilePath = $file; WorkingDirectory = $Root; WindowStyle = "Minimized"; PassThru = $true }
    if ($arguments) { $start.ArgumentList = $arguments }
    Start-Process @start
}
function Stop-With($text) { Write-Host ""; Say $text "Red"; exit 1 }
# 255 means that the connection was lost, for example when the Wi-Fi dropped. Anything else is a real stop.
function Invoke-Device($device, $address, [scriptblock]$run) {
    while ($true) {
        & $run
        if ($LASTEXITCODE -ne 255) { return }
        if (-not (Test-Path $Key)) { Say "Could not connect. Check the address and password." "Red"; return }
        Say "Connection to $device ($address) lost. Trying again in 5 seconds. Close this window to stop." "Yellow"
        Start-Sleep -Seconds 5
    }
}

$config = Read-Settings
switch ($Action) {
    "ubuntu" { Invoke-Ubuntu $Ip }   # the first extra word is the action

    "setup" {
        Write-Host "`n  ClassGuard one-time setup`n" -ForegroundColor Cyan
        Say "This lets this laptop start the Jetson and Raspberry Pi without their passwords."
        Say "Anyone who can use your Windows account can then sign in to both devices."
        Say "Turn both devices on first, on the same hotspot as this laptop.`n"
        function Ask($text, $now) { $a = Read-Host "  $text$(if ($now) { " [$now]" })"; if ($a) { $a.Trim() } else { $now } }
        $config.JETSON_HOST = Ask "Jetson name or address" $(if ($config.JETSON_HOST) { $config.JETSON_HOST } else { "ubuntu.local" })
        $config.JETSON_USER = Ask "Jetson username" $config.JETSON_USER
        $config.PI_HOST = Ask "Raspberry Pi name or address (Enter if you have none)" $config.PI_HOST
        if ($config.PI_HOST) { $config.PI_USER = Ask "Raspberry Pi username" $(if ($config.PI_USER) { $config.PI_USER } else { "pi" }) }
        $config.MIC = if ($config.PI_HOST) { "pi" } else { "jetson" }
        if (-not (Test-Path $Key)) {
            New-Item -ItemType Directory -Force $SshFolder | Out-Null
            ssh-keygen -q -t ed25519 -N '""' -C classguard-laptop -f $Key
            if (-not (Test-Path "$Key.pub")) { Stop-With "The key could not be made." }
        }
        $public = (Get-Content "$Key.pub" -Raw).Trim()
        $add = "umask 077; mkdir -p ~/.ssh; touch ~/.ssh/authorized_keys; grep -qxF '$public' ~/.ssh/authorized_keys || printf '\n%s\n' '$public' >> ~/.ssh/authorized_keys; echo name=`$(hostname)"
        foreach ($device in "jetson", "pi") {
            $up = $device.ToUpper(); $name = $config["${up}_HOST"]; $user = $config["${up}_USER"]
            if (-not $name) { continue }
            if (-not $user) { Stop-With "The $device username is needed. Run setup again." }
            $address = Find-Device $name $config["${up}_IP"]
            if (-not $address) { Stop-With "Cannot reach the $device at $name. Check that it is on, then run setup again." }
            Write-Host ""; Say "$device found at $address. Type its password if asked. Nothing shows while you type." "Cyan"
            $options = Get-SshOptions $device
            $reply = (& $Ssh @options "$user@$address" $add) -join " "
            $null = & $Ssh @options -o BatchMode=yes "$user@$address" "true"
            if ($LASTEXITCODE -ne 0) { Stop-With "Signing in to the $device without a password did not work. Run setup again." }
            $config["${up}_IP"] = $address
            # Prefer the device's own name, because its address can change
            if ($name -match '^[\d.]+$' -and $reply -match 'name=([\w-]+)' -and (Find-Device "$($Matches[1]).local" "") -eq $address) { $config["${up}_HOST"] = "$($Matches[1]).local" }
            Say "$device is ready." "Green"
        }
        Save-Settings $config
        Write-Host ""; Say "Setup finished. From now on, double-click start-classguard.bat." "Green"
    }

    "jetson" {
        if (-not $Mic) { $Mic = if ($config.MIC) { $config.MIC } else { "jetson" } }
        if (-not $Ip) { $Ip = Find-Device $config.JETSON_HOST $config.JETSON_IP }
        if (-not $Ip) { $Ip = Read-Host "  Jetson address" }
        if (-not $config.JETSON_USER) { $config.JETSON_USER = Read-Host "  Jetson username" }
        if (-not (Test-Web)) { Stop-With "The dashboard is not running. Start it first." }
        $target = "$($config.JETSON_USER)@$Ip"; $options = Get-SshOptions "jetson"
        $source = if ($Mic -eq "pi") { "node" } else { "pulse" }
        Invoke-Device "the Jetson" $Ip {
            Say "Copying files to the Jetson at $Ip"
            & $Scp @options -q -r (Join-Path $Root "jetson-dashboard-kit") "${target}:~/"
            if ($LASTEXITCODE -eq 0) {
                & $Ssh @options -t -o ExitOnForwardFailure=yes -R "48800:127.0.0.1:$Web" -R "48883:127.0.0.1:$Mqtt" $target "bash ~/jetson-dashboard-kit/start.sh --mic $source"
            } else { $global:LASTEXITCODE = 255 }
        }
    }

    "pi" {
        if (-not $Ip) { $Ip = Find-Device $config.PI_HOST $config.PI_IP }
        if (-not $Ip) { $Ip = Read-Host "  Raspberry Pi address" }
        if (-not $config.PI_USER) { $config.PI_USER = Read-Host "  Raspberry Pi username" }
        if (-not $JetsonIp) { $JetsonIp = Find-Device $config.JETSON_HOST $config.JETSON_IP }
        if (-not $JetsonIp) { $JetsonIp = Read-Host "  Jetson address" }
        $target = "$($config.PI_USER)@$Ip"; $options = Get-SshOptions "pi"
        Invoke-Device "the Raspberry Pi" $Ip {
            Say "Copying files to the Raspberry Pi at $Ip"
            & $Scp @options -q -r (Join-Path $Root "pi-kit") "${target}:~/"
            if ($LASTEXITCODE -eq 0) { & $Ssh @options -t $target "bash ~/pi-kit/start.sh $JetsonIp" } else { $global:LASTEXITCODE = 255 }
        }
    }

    "start" {
        Write-Host "`n  Starting ClassGuard`n" -ForegroundColor Cyan
        if (-not $config.JETSON_USER -or -not (Test-Path $Key)) { Stop-With "Run setup-classguard.bat first. It is needed only once." }
        $jetson = Find-Device $config.JETSON_HOST $config.JETSON_IP
        if (-not $jetson) { Stop-With "Cannot find the Jetson. Check that it is on and on the same hotspot as this laptop." }
        Say "Jetson found at $jetson"
        $pi = $null; $source = $config.MIC
        if ($source -eq "pi") {
            $pi = Find-Device $config.PI_HOST $config.PI_IP
            if ($pi) { Say "Raspberry Pi found at $pi" } else {
                Say "Cannot find the Raspberry Pi." "Yellow"
                if ((Read-Host "  Use a microphone plugged into the Jetson instead? (y/n)") -ne "y") { Stop-With "Check that the Raspberry Pi is on and on the same hotspot, then try again." }
                $source = "jetson"
            }
        }
        $config.JETSON_IP = $jetson; if ($pi) { $config.PI_IP = $pi }
        Save-Settings $config
        Write-Host ""

        if (Test-Web) { Say "The dashboard is already running" } else {
            $window = Start-Part "start-dashboard"
            if (-not (Wait-For "the dashboard" 150 { Test-Web } $window)) { Stop-With "Look at the dashboard window for the reason." }
        }
        if (Test-Jetson) { Say "The Jetson is already connected" } else {
            $window = Start-Part "start-jetson" "-Ip $jetson -Mic $source"
            if (-not (Wait-For "the Jetson (about 30 seconds)" 150 { Test-Jetson } $window)) { Stop-With "Look at the Jetson window for the reason." }
        }
        if ($pi) {
            if (Test-Pi $jetson) { Say "The Raspberry Pi is already connected" } else {
                $window = Start-Part "start-pi" "-Ip $pi -JetsonIp $jetson"
                if (-not (Wait-For "the Raspberry Pi" 90 { Test-Pi $jetson } $window)) { Stop-With "Look at the Raspberry Pi window. If the Jetson was already running with its own microphone, close its window and try again." }
            }
        }
        $site = "http://127.0.0.1:$Web"; $public = $null
        if ($config.START_PUBLIC_LINK -eq "on") {
            $public = Get-PublicLink
            if ($public) { Say "The public link is already on" } else {
                $window = Start-Part "start-public-demo"
                $null = Wait-For "the public link" 120 { Get-PublicLink } $window
                $public = Get-PublicLink
            }
            if (-not $public) { Say "The public link did not start, so the local website opens instead. Look at its window for the reason." "Yellow" }
        }
        Write-Host ""; Say "CLASSGUARD IS RUNNING" "Green"
        if ($public) { Say "Public website: $public" "Green"; Say "On this laptop only: $site" } else { Say "Website: $site" }
        Say "Check that System Health says Live Mode. Then say: please, somebody help me"
        Say "Keep the minimised windows open. To stop, close the public link, Pi, Jetson and dashboard windows, in that order."
        if (-not $env:CG_NO_BROWSER) { Start-Process $(if ($public) { $public } else { $site }) }
    }
    "public" {
        Write-Host "`n  ClassGuard public demo link`n" -ForegroundColor Cyan
        $tunnel = Join-Path $Root "cloudflared.exe"
        $port = if ($env:CG_PUBLIC_PORT) { $env:CG_PUBLIC_PORT } else { "48810" }
        if ($config.PUBLIC_LINK -eq "cloudflare" -and -not (Test-Path $tunnel)) { Stop-With "cloudflared.exe is missing from this folder. See README.md." }
        if (Test-Web) { Say "The dashboard is already running" } else {
            $window = Start-Part "start-dashboard"
            if (-not (Wait-For "the dashboard" 150 { Test-Web } $window)) { Stop-With "Look at the dashboard window for the reason." }
        }
        if ($config.PUBLIC_PASSWORD_CHECK -eq "off") {
            Say "The password check is off. Anyone with the link could guess an easy password." "Yellow"
        } else {
            Say "Checking passwords"
            Invoke-Ubuntu "public-check"
            if ($LASTEXITCODE -ne 0) { Stop-With "The public link was not started." }
        }
        $always = $config.PUBLIC_RECORDINGS -eq "on"
        $mode = if ($always -or $Ip -eq "recordings") { "recordings" } else { "" }   # the first extra word
        if ($always) { Say "Recordings can be played through this link. Change PUBLIC_RECORDINGS to block them." "Yellow" }
        elseif ($mode) {
            Say "RECORDINGS WILL BE PLAYABLE on the public link. Use only your own voices, with approval." "Yellow"
            if ((Read-Host "  Continue? (y/n)") -ne "y") { Stop-With "The public link was not started." }
        }
        Invoke-Ubuntu "public-stop"
        if ($config.PUBLIC_LINK -ne "cloudflare") { Invoke-Ubuntu "public-tailscale" $mode; return }
        $log = Join-Path $env:TEMP "classguard-tunnel-$PID.log"; $link = $null; $line = $null; $door = $null
        try {
            # HTTP/2, because campus Wi-Fi often blocks the default connection type
            $line = Start-Process $tunnel "tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:$port" -NoNewWindow -PassThru -RedirectStandardError $log -RedirectStandardOutput "$log.out"
            Write-Host "  Waiting for a link" -NoNewline
            $ready = $false
            foreach ($try in 1..45) {
                Start-Sleep -Seconds 1; Write-Host "." -NoNewline
                $text = Get-Content $log -Raw -ErrorAction SilentlyContinue
                if ($text -match 'https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com') { $link = $Matches[0] }
                if ($link -and $text -match 'Registered tunnel connection') { $ready = $true; break }
                if ($line.HasExited) { break }
            }
            Write-Host ""
            if (-not $ready) { Stop-With "Could not connect to Cloudflare. Check the internet. Some networks block tunnels, so try a phone hotspot." }
            $door = Start-Process wsl "-d Ubuntu --cd `"$Root`" -- bash scripts/classguard.sh public $link $mode" -NoNewWindow -PassThru
            Write-Host "  Waiting for the link to work" -NoNewline
            Start-Sleep -Seconds 6   # asking too early makes Windows remember that the name does not exist
            $works = $false
            foreach ($try in 1..15) {
                # Asks Cloudflare for the address directly, because this laptop's own lookup can be out of date
                $code = curl.exe -s -m 6 -o NUL -w "%{http_code}" --doh-url https://cloudflare-dns.com/dns-query "$link/"
                if ($code -eq "200") { $works = $true; break }
                if ($door.HasExited -or $line.HasExited) { break }
                Write-Host "." -NoNewline; Start-Sleep -Seconds 2
            }
            Write-Host ""
            if ($door.HasExited) { Stop-With "The front door stopped. The message above says why." }
            if (-not $works) { Stop-With "Cloudflare connected, but the link never started working. Try again, or put this laptop on a phone hotspot." }
            Set-Content (Join-Path $Root "public-link.txt") $link -Encoding ascii
            Write-Host ""; Say "PUBLIC LINK: $link" "Green"
            Say $(if ($mode) { "Recordings: ON" } else { "Recordings: blocked" })
            Say "Anyone with this link can reach the sign-in page. Share it only for the demo."
            Say "Close this window to turn the link off. The normal dashboard keeps running."
            while (-not $door.HasExited -and -not $line.HasExited) { Start-Sleep -Seconds 2 }
            Say "The link has stopped." "Yellow"
        } finally {
            foreach ($part in $line, $door) { if ($part -and -not $part.HasExited) { Stop-Process -Id $part.Id -Force -ErrorAction SilentlyContinue } }
            Invoke-Ubuntu "public-stop"
            Remove-Item $log, "$log.out" -ErrorAction SilentlyContinue
        }
    }
    default { Stop-With "Unknown action: $Action" }
}
