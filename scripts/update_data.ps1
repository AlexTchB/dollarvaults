# Fetches live stablecoin yield pools from DefiLlama (free public endpoint),
# filters to curated DeFi protocols, calculates transparent Risk Grades (A/B/C),
# and writes data/yields.json + data/yields.js (for direct file:// opening) + data/history.json

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$DataDir = Join-Path $RootDir "data"
if (-not (Test-Path $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
}

Write-Host "Fetching live yield pools from DefiLlama..." -ForegroundColor Cyan
$Response = Invoke-RestMethod -Uri "https://yields.llama.fi/pools" -Method Get -TimeoutSec 45 -Headers @{ "User-Agent" = "DollarVaults/0.2" }
$Pools = $Response.data

if (-not $Pools -or $Pools.Count -eq 0) {
    throw "No pool data returned from DefiLlama."
}

$AllowedProjects = @{
    "aave-v3"       = @{ name = "Aave v3";       tier = "A"; url = "https://app.aave.com/";          desc = "Largest battle-tested decentralized lending protocol." }
    "aave-v4"       = @{ name = "Aave v4";       tier = "B"; url = "https://app.aave.com/";          desc = "Newest Aave architecture; verify individual hub/spoke risk." }
    "compound-v3"   = @{ name = "Compound v3";   tier = "A"; url = "https://app.compound.finance/";  desc = "Single-collateral lending markets with long security track record." }
    "sparklend"     = @{ name = "SparkLend";     tier = "A"; url = "https://app.spark.fi/";          desc = "Sky (MakerDAO) ecosystem lending protocol." }
    "spark-savings" = @{ name = "Spark Savings"; tier = "A"; url = "https://app.spark.fi/";          desc = "Sky ecosystem savings vaults for USDS/USDC." }
    "sky-lending"   = @{ name = "Sky Savings";   tier = "A"; url = "https://app.sky.money/";         desc = "Official Sky (MakerDAO) USDS/DAI savings rate." }
    "fluid-lending" = @{ name = "Fluid";         tier = "B"; url = "https://fluid.io/";              desc = "Capital-efficient lending protocol by Instadapp." }
    "kamino-lend"   = @{ name = "Kamino";        tier = "B"; url = "https://app.kamino.finance/";    desc = "Leading Solana lending protocol with curated vaults." }
    "morpho-blue"   = @{ name = "Morpho";        tier = "B"; url = "https://app.morpho.org/";        desc = "Isolated lending markets; risk depends on chosen vault curator." }
    "euler-v2"      = @{ name = "Euler v2";      tier = "B"; url = "https://app.euler.finance/";     desc = "Modular lending vaults with customizable risk parameters." }
    "yearn-finance" = @{ name = "Yearn";         tier = "B"; url = "https://yearn.fi/";              desc = "Automated yield aggregator vaults across DeFi strategies." }
    "pendle-v2"     = @{ name = "Pendle";        tier = "B"; url = "https://app.pendle.finance/";    desc = "Fixed-yield and yield-tokenization markets; check maturity date." }
    "maple"         = @{ name = "Maple";         tier = "C"; url = "https://app.maple.finance/";     desc = "Institutional credit lending pools; carries borrower credit risk." }
    "ethena-usde"   = @{ name = "Ethena";        tier = "C"; url = "https://app.ethena.fi/";         desc = "Synthetic dollar backed by delta-neutral hedging; funding-rate risk." }
}

$AllowedChains = @("Ethereum", "Base", "Arbitrum", "Optimism", "Polygon", "Solana")
$AllowedSymbols = @("USDC", "USDT", "USDS", "DAI", "SUSDS", "SDAI", "USDC.E", "USDE", "SUSDE", "SYRUPUSDC", "SYRUPUSDT")

function Get-RiskAssessment($pool, $meta) {
    $score = 100
    $reasons = New-Object System.Collections.Generic.List[string]

    if ($meta.tier -eq "A") {
        $reasons.Add("Established blue-chip protocol")
    } elseif ($meta.tier -eq "B") {
        $score -= 18
        $reasons.Add("Curated vault / newer architecture — verify specific market risk")
    } else {
        $score -= 32
        $reasons.Add("Higher structural risk (credit pool or synthetic/funding-rate strategy)")
    }

    $tvl = [double]($pool.tvlUsd)
    if ($tvl -ge 100000000) {
        $reasons.Add("Very deep liquidity (TVL >= `$100M)")
    } elseif ($tvl -ge 20000000) {
        $score -= 5
        $reasons.Add("Solid liquidity (TVL `$20M–`$100M)")
    } else {
        $score -= 16
        $reasons.Add("Moderate liquidity (TVL < `$20M)")
    }

    $apyTotal = [double]($pool.apy)
    $apyReward = if ($null -ne $pool.apyReward) { [double]($pool.apyReward) } else { 0.0 }

    if ($apyTotal -gt 0 -and ($apyReward / $apyTotal) -gt 0.5) {
        $score -= 22
        $reasons.Add("More than 50% of APY relies on temporary token rewards")
    } elseif ($apyTotal -gt 0 -and ($apyReward / $apyTotal) -gt 0.2) {
        $score -= 10
        $reasons.Add("Part of APY comes from bonus token incentives")
    } else {
        $reasons.Add("Mostly organic yield from real borrowing/savings fees")
    }

    if ($apyTotal -gt 20) {
        $score -= 20
        $reasons.Add("Abnormally high APY (>20%) — may be short-lived or higher risk")
    } elseif ($apyTotal -gt 10) {
        $score -= 8
        $reasons.Add("Elevated APY (10–20%) — monitor rate sustainability")
    }

    if ($pool.ilRisk -eq "yes") {
        $score -= 20
        $reasons.Add("Carries impermanent loss risk")
    }

    if ($score -lt 0) { $score = 0 }
    if ($score -gt 100) { $score = 100 }

    $grade = if ($score -ge 80) { "A" } elseif ($score -ge 60) { "B" } else { "C" }
    return @{
        grade   = $grade
        score   = $score
        reasons = $reasons
    }
}

$Filtered = New-Object System.Collections.Generic.List[object]

foreach ($p in $Pools) {
    if (-not $p.project) { continue }
    $projKey = $p.project.ToLower()
    if (-not $AllowedProjects.ContainsKey($projKey)) { continue }
    if ($AllowedChains -notcontains $p.chain) { continue }
    if ($p.stablecoin -ne $true) { continue }

    $symUpper = if ($p.symbol) { $p.symbol.ToUpper() } else { "" }
    if ($symUpper.Contains("-") -or $symUpper.Contains("/")) { continue }
    if ($AllowedSymbols -notcontains $symUpper) { continue }

    $tvl = if ($null -ne $p.tvlUsd) { [double]$p.tvlUsd } else { 0 }
    $apy = if ($null -ne $p.apy) { [double]$p.apy } else { 0 }
    if ($tvl -lt 5000000 -or $apy -le 0.5 -or $apy -gt 100) { continue }

    $apyBase = if ($null -ne $p.apyBase) { [Math]::Round([double]$p.apyBase, 2) } else { [Math]::Round($apy, 2) }
    $apyReward = if ($null -ne $p.apyReward) { [Math]::Round([double]$p.apyReward, 2) } else { 0 }
    $apyMean30d = if ($null -ne $p.apyMean30d) { [Math]::Round([double]$p.apyMean30d, 2) } else { $null }
    $apyPct7d = if ($null -ne $p.apyPct7D) { [Math]::Round([double]$p.apyPct7D, 2) } else { $null }

    $meta = $AllowedProjects[$projKey]
    $risk = Get-RiskAssessment $p $meta

    $normSymbol = $symUpper
    if ($symUpper -eq "USDC.E" -or $symUpper -eq "SYRUPUSDC") { $normSymbol = "USDC" }
    if ($symUpper -eq "SYRUPUSDT") { $normSymbol = "USDT" }

    $Filtered.Add([ordered]@{
        id           = $p.pool
        protocol     = $meta.name
        protocolKey  = $projKey
        protocolUrl  = $meta.url
        protocolDesc = $meta.desc
        chain        = $p.chain
        symbol       = $normSymbol
        rawSymbol    = $symUpper
        poolMeta     = if ($p.poolMeta) { $p.poolMeta } else { "" }
        apy          = [Math]::Round($apy, 2)
        apyBase      = $apyBase
        apyReward    = $apyReward
        apyMean30d   = $apyMean30d
        apyPct7d     = $apyPct7d
        tvlUsd       = [Math]::Round($tvl, 0)
        riskGrade    = $risk.grade
        riskScore    = $risk.score
        riskReasons  = $risk.reasons
    })
}

# Pick a balanced curated set: top 25 Grade A + top 25 Grade B + top 15 Grade C by APY
$TopA = $Filtered | Where-Object { $_.riskGrade -eq "A" } | Sort-Object { $_.apy } -Descending | Select-Object -First 25
$TopB = $Filtered | Where-Object { $_.riskGrade -eq "B" } | Sort-Object { $_.apy } -Descending | Select-Object -First 25
$TopC = $Filtered | Where-Object { $_.riskGrade -eq "C" } | Sort-Object { $_.apy } -Descending | Select-Object -First 15

$Sorted = @($TopA) + @($TopB) + @($TopC)

$NowUtc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
$Today = (Get-Date).ToUniversalTime().ToString("yyyy-MM-dd")

$Output = [ordered]@{
    updatedAt  = $NowUtc
    source     = "DefiLlama Yields API (public snapshot)"
    poolCount  = @($Sorted).Count
    pools      = @($Sorted)
}

$Json = $Output | ConvertTo-Json -Depth 6
$JsonPath = Join-Path $DataDir "yields.json"
$JsPath = Join-Path $DataDir "yields.js"

[System.IO.File]::WriteAllText($JsonPath, $Json, (New-Object System.Text.UTF8Encoding($false)))
[System.IO.File]::WriteAllText($JsPath, "window.YIELD_DATA = $Json;`n", (New-Object System.Text.UTF8Encoding($false)))

# Append compact daily snapshot to data/history.json
$HistoryPath = Join-Path $DataDir "history.json"
$History = @{}
if (Test-Path $HistoryPath) {
    try {
        $existing = Get-Content $HistoryPath -Raw | ConvertFrom-Json
        foreach ($prop in $existing.PSObject.Properties) {
            $History[$prop.Name] = $prop.Value
        }
    } catch {
        $History = @{}
    }
}

$DaySnapshot = [ordered]@{}
foreach ($item in $Sorted) {
    $DaySnapshot[$item.id] = [ordered]@{
        apy = $item.apy
        tvl = $item.tvlUsd
    }
}
$History[$Today] = $DaySnapshot
$HistoryJson = $History | ConvertTo-Json -Depth 5
[System.IO.File]::WriteAllText($HistoryPath, $HistoryJson, (New-Object System.Text.UTF8Encoding($false)))

$CountA = @($TopA).Count
$CountB = @($TopB).Count
$CountC = @($TopC).Count
Write-Host "Done! Saved $(@($Sorted).Count) curated pools (A: $CountA, B: $CountB, C: $CountC)." -ForegroundColor Green
