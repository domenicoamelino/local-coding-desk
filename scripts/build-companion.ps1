param([Parameter(Mandatory=$true)][string]$BuildDirectory)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/..").Path
$dir=[IO.Path]::GetFullPath($BuildDirectory)
$python=Join-Path $dir 'Scripts/python.exe'
if(!(Test-Path $python)){python -m venv $dir}
& $python -m pip install --only-binary=:all: pyinstaller==6.16.0 pystray==0.19.5 pillow==12.2.0
if($LASTEXITCODE){throw 'Build dependencies failed'}
& $python -m PyInstaller --clean --noconfirm --onefile --windowed --name DeskSetup --hidden-import pystray._win32 --paths "$root/apps/server" --distpath "$dir/dist" --workpath "$dir/work" --specpath $dir "$root/scripts/desk_setup.py"
if($LASTEXITCODE){throw 'Packaging failed'}
Get-FileHash "$dir/dist/DeskSetup.exe"
