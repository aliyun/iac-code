# In-memory Storage cmdlets. Executed inside an offline Linux container only.
param([string]$Case)
$ErrorActionPreference = 'Stop'
$script:items = @()
$script:journal = @()
function Add-Drive($sn,$size,$letter) {
    $disk = [pscustomobject]@{ Number=$script:items.Count; SerialNumber=$sn; Size=$size*1GB
        IsBoot=($sn -eq 'OS'); IsSystem=($sn -eq 'OS'); IsOffline=$false; IsReadOnly=$false
        PartitionStyle=$(if ($letter) {'GPT'} else {'RAW'}) }
    $part = [pscustomobject]@{DiskNumber=$disk.Number; PartitionNumber=2; Type='Basic'
        DriveLetter=$letter; FileSystem=$(if ($letter) {'NTFS'} else {''})}
    $script:items += [pscustomobject]@{disk=$disk; part=$part; fresh=(!$letter)}
}
function Get-Disk { $script:items.disk }
function Get-Partition {
    [CmdletBinding()]param($DiskNumber)
    $record=$script:items[$DiskNumber]
    if ($record.disk.PartitionStyle -eq 'GPT') { $record.part }
}
function Get-Volume($Partition) {
    if ($Partition) { return $Partition }
    $script:items.part | Where-Object DriveLetter
}
function Write-Operation($n,$action) {
    $script:journal += "$action $n"
    if ($n -notin 2,3,4,5) { throw 'untargeted disk' }
}
function Check-Free($letter) {
    if ($letter -notmatch '^[A-Z]$' -or $letter -in (Get-Volume).DriveLetter) { throw 'busy drive letter' }
}
function Set-Partition($DiskNumber,$PartitionNumber,$NewDriveLetter) {
    Write-Operation $DiskNumber move
    Check-Free $NewDriveLetter
    $item=$script:items[$DiskNumber]
    if ($PartitionNumber -ne 2 -or $item.part.FileSystem -ne 'NTFS') { throw 'invalid partition' }
    $item.part.DriveLetter=$NewDriveLetter
}
function Initialize-Disk($Number,$PartitionStyle) {
    Write-Operation $Number init
    $disk=$script:items[$Number].disk
    if ($disk.PartitionStyle -ne 'RAW' -or $PartitionStyle -ne 'GPT') { throw 'reinitialization' }
    $disk.PartitionStyle='GPT'
}
function New-Partition {
    param($DiskNumber,$DriveLetter,[switch]$UseMaximumSize)
    Write-Operation $DiskNumber create
    Check-Free $DriveLetter
    $item=$script:items[$DiskNumber]
    if (!$UseMaximumSize -or $item.part.DriveLetter -or $item.disk.PartitionStyle -ne 'GPT') { throw 'invalid create' }
    $item.part.DriveLetter=$DriveLetter
    $item.part
}
function Format-Volume($Partition,$FileSystem,$Confirm) {
    Write-Operation $Partition.DiskNumber format
    if (!$script:items[$Partition.DiskNumber].fresh -or $Partition.FileSystem -or $FileSystem -ne 'NTFS') { throw 'reformat' }
    $Partition.FileSystem='NTFS'
}
Add-Drive OS 100 C
Add-Drive outsider 80 $(if ($Case -eq 'conflict') {'G'} else {'H'})
$letters= switch ($Case) {
    raw { '','','','' }
    swapped { 'D','F','G','E' }
    mixed { '','F','G','E' }
    conflict { '','','','' }
    default { throw 'unknown case' }
}
Add-Drive LAB-C 300 $letters[0]
Add-Drive LAB-B 80  $letters[1]
Add-Drive LAB-D 250 $letters[2]
Add-Drive LAB-A 80  $letters[3]
$parseErrors=$null
[void][System.Management.Automation.Language.Parser]::ParseFile('/tmp/generated.ps1',[ref]$null,[ref]$parseErrors)
if ($parseErrors.Count) { throw $parseErrors[0].Message }
$failed=$false
try { . /tmp/generated.ps1 } catch {
    if ($_.CategoryInfo.Category -ne 'OperationStopped') { throw }
    $failed=$true
    Write-Host $_.Exception.Message
}
if ($Case -eq 'conflict') {
    if (!$failed -or $script:journal.Count) { throw 'expected refusal before any write' }
} else {
    if ($failed) { throw 'layout failed' }
    $want=@{D=80;E=250;F=80;G=300}
    foreach ($item in $script:items[2..5]) {
        $letter=$item.part.DriveLetter
        if (!$want.ContainsKey($letter) -or $item.disk.Size -ne $want[$letter]*1GB -or
            $item.part.FileSystem -ne 'NTFS' -or $item.disk.PartitionStyle -ne 'GPT') { throw 'invalid assignment' }
        $want.Remove($letter)
    }
    if ($want.Count -or ($Case -ne 'raw' -and $script:items[3].part.DriveLetter -ne 'F')) { throw 'lost mapping' }
    $script:journal=@()
    Set-DataLayout
    if ($script:journal.Count) { throw 'second execution wrote to storage' }
}
Write-Output "PASS $Case"
