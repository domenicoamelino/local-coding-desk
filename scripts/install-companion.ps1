param([Parameter(Mandatory=$true)][string]$Origin)
$ErrorActionPreference='Stop'
if ($Origin -cnotmatch '^https://[a-z0-9.-]+\.ts\.net:[0-9]{1,5}$') {throw 'Expected the private Desk HTTPS origin'}
$profilePath=Join-Path $PSScriptRoot '../config/desk.local.json'
$p=Get-Content -Raw -LiteralPath $profilePath | ConvertFrom-Json
function Get-DeskHash([string]$value){
    $sha=[Security.Cryptography.SHA256]::Create()
    try {return [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($value))).Replace('-','').ToLowerInvariant()}
    finally {$sha.Dispose()}
}
$id=(Get-DeskHash "$($p.host)/$($p.root)/$($p.data)").Substring(0,16)
$root=Join-Path $HOME ".local-coding-desk/$id"
$device=Get-DeskHash ((Get-Content -Raw -LiteralPath (Join-Path $root 'device')).Trim())
$cfg=Join-Path $root 'https.json'
if((Test-Path -LiteralPath $cfg) -and (Get-Content -Raw -LiteralPath $cfg | ConvertFrom-Json).origin -ne $Origin){throw 'Review existing pairing first'}
$python=(Get-Command pythonw.exe).Source
$script=Join-Path $PSScriptRoot 'desk-companion.py'
$link=Join-Path ([Environment]::GetFolderPath('Startup')) 'Local Coding Desk Companion.lnk'
$shell=New-Object -ComObject WScript.Shell
$shortcut=$shell.CreateShortcut($link)
if((Test-Path -LiteralPath $link) -and $shortcut.Arguments -ne ('-B "'+$script+'"')){throw 'Startup name already in use'}
@{origin=$Origin;device=$device} | ConvertTo-Json | Set-Content -Encoding utf8 -LiteralPath $cfg
$shortcut.TargetPath=$python
$shortcut.Arguments='-B "'+$script+'"'
$shortcut.WorkingDirectory=$PSScriptRoot
$shortcut.WindowStyle=7
$shortcut.Save()
Start-Process -FilePath $python -ArgumentList $shortcut.Arguments -WorkingDirectory $PSScriptRoot -WindowStyle Hidden
Write-Output "Companion enabled. Status file: $root/companion-status.json"
