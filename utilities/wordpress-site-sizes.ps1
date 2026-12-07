<#
.SYNOPSIS
  How big are the WordPress sites on this Windows machine?

.DESCRIPTION
  For someone deciding whether this platform fits the sites they host today.
  It finds each WordPress install under a folder by its wp-config.php, adds up
  its files, and says how much of that is uploads.  It reads sizes and names
  only.  It opens no file, changes nothing, and sends nothing anywhere.

  It writes one line per site to a CSV file and prints a summary.

  Written for Windows PowerShell 5.1 and later.  Not yet run by the people who
  wrote it: they had no Windows machine to hand.  Read it before you run it,
  and say so if it is wrong.

.PARAMETER Root
  The folder the sites live under, D:\sites for example.

.PARAMETER Depth
  How many folders below Root to look for wp-config.php.  3 unless you say.

.PARAMETER Out
  The CSV file to write.  wordpress-site-sizes.csv in the current folder
  unless you say.

.EXAMPLE
  .\wordpress-site-sizes.ps1 -Root D:\sites

.NOTES
  A site whose wp-config.php was moved above its web folder is measured from
  where that file is.  A WordPress inside another WordPress's folder is
  counted twice: once alone, once as part of the outer one.

  The CSV names each site's folder.  If you share the numbers, the names can
  stay with you.
#>
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [int]$Depth = 3,
    [string]$Out = 'wordpress-site-sizes.csv'
)

$rows = @(
    Get-ChildItem -LiteralPath $Root -Filter 'wp-config.php' -File -Recurse -Depth $Depth -ErrorAction SilentlyContinue |
    ForEach-Object {
        $site = $_.Directory.FullName
        $prefix = (Join-Path $site 'wp-content\uploads').TrimEnd('\') + '\'
        $all = @(Get-ChildItem -LiteralPath $site -Recurse -File -Force -ErrorAction SilentlyContinue)
        $uploads = @($all | Where-Object { $_.FullName.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase) })
        $biggest = $uploads | Sort-Object Length -Descending | Select-Object -First 1
        $biggestMB = 0
        if ($biggest) { $biggestMB = [math]::Round($biggest.Length / 1MB) }
        [pscustomobject]@{
            Site      = $_.Directory.Name
            TotalMB   = [math]::Round((($all | Measure-Object -Property Length -Sum).Sum) / 1MB)
            UploadsMB = [math]::Round((($uploads | Measure-Object -Property Length -Sum).Sum) / 1MB)
            Files     = $all.Count
            Over64MB  = @($uploads | Where-Object { $_.Length -gt 64MB }).Count
            BiggestMB = $biggestMB
        }
    }
)

if ($rows.Count -eq 0) {
    Write-Warning "No wp-config.php found under $Root within $Depth folders.  Try a larger -Depth."
    return
}

$rows | Sort-Object TotalMB -Descending | Export-Csv -LiteralPath $Out -NoTypeInformation

$sorted = @($rows | Sort-Object TotalMB)
$n = $sorted.Count
$median = $sorted[[int][math]::Floor(($n - 1) / 2)].TotalMB
$ninety = $sorted[[int][math]::Ceiling(0.9 * $n) - 1].TotalMB

"{0} sites, {1} MB in all, {2} MB of it uploads." -f $n,
    ($rows | Measure-Object -Property TotalMB -Sum).Sum,
    ($rows | Measure-Object -Property UploadsMB -Sum).Sum
"Half are at or under {0} MB.  Nine in ten are at or under {1} MB.  The largest is {2} MB." -f $median, $ninety, $sorted[$n - 1].TotalMB
"Over 1 GB: {0}.  Over 2 GB: {1}.  With an upload over 64 MB: {2}." -f @($rows | Where-Object { $_.TotalMB -gt 1024 }).Count,
    @($rows | Where-Object { $_.TotalMB -gt 2048 }).Count,
    @($rows | Where-Object { $_.Over64MB -gt 0 }).Count
"One line per site is in $Out."
