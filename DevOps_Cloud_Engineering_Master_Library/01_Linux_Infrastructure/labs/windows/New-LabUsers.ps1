<#
.SYNOPSIS  Create lab users in Active Directory from a CSV file (GivenName,Surname,Department). Shows the plan first with -WhatIf.
.EXAMPLE   .\New-LabUsers.ps1 -CsvPath users.csv -OU 'OU=Staff,DC=bank,DC=lab' -WhatIf
.NOTES     Illustrative: parsed and checked, but not run against a domain. Isolated lab domain only.
#>
[CmdletBinding(SupportsShouldProcess)]
param([Parameter(Mandatory)][ValidateScript({ Test-Path $_ })][string]$CsvPath, [Parameter(Mandatory)][string]$OU)
Set-StrictMode -Version Latest; $ErrorActionPreference = 'Stop'
Import-Module ActiveDirectory
$password = Read-Host -AsSecureString 'Start password (must be changed at the first login)'
foreach ($u in Import-Csv $CsvPath) {
    $sam = ("$($u.GivenName).$($u.Surname)").ToLowerInvariant() -replace '[^a-z.]', ''
    if (Get-ADUser -Filter "SamAccountName -eq '$sam'") { Write-Output "exists  $sam"; continue }          # idempotent
    if ($PSCmdlet.ShouldProcess($sam, "create in $OU")) {
        New-ADUser -Name "$($u.GivenName) $($u.Surname)" -GivenName $u.GivenName -Surname $u.Surname -SamAccountName $sam -Department $u.Department -Path $OU -AccountPassword $password -ChangePasswordAtLogon $true -Enabled $true
        Write-Output "created $sam"
    }
}
