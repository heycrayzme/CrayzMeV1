$ErrorActionPreference = "Continue"
$outDir = "D:\crayzme_v1\frontend\public\images\experiences\photos"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$manifestPath = "D:\crayzme_v1\backend\scripts\wikimedia_photo_manifest.json"

$queries = @(
    # Specific Bengaluru Landmarks
    @{ key = "nandi-hills"; q = "Nandi Hills Karnataka sunrise" },
    @{ key = "lalbagh"; q = "Lalbagh Glass House Bangalore" },
    @{ key = "cubbon-park"; q = "Cubbon Park Bangalore" },
    @{ key = "bangalore-palace"; q = "Bangalore Palace Karnataka" },
    @{ key = "tipu-palace"; q = "Tipu Sultan Summer Palace Bangalore" },
    @{ key = "vidhana-soudha"; q = "Vidhana Soudha Bangalore" },
    @{ key = "iskcon-bangalore"; q = "ISKCON Temple Bangalore" },
    @{ key = "bull-temple"; q = "Bull Temple Basavanagudi Bangalore" },
    @{ key = "chinnaswamy-stadium"; q = "M. Chinnaswamy Stadium Bangalore" },
    @{ key = "kanteerava-stadium"; q = "Sree Kanteerava Stadium Bangalore" },
    @{ key = "ulsoor-lake"; q = "Ulsoor Lake Bangalore" },
    @{ key = "hebbal-lake"; q = "Hebbal Lake Bangalore" },
    @{ key = "sankey-tank"; q = "Sankey Tank Bangalore" },
    @{ key = "visvesvaraya-museum"; q = "Visvesvaraya Industrial and Technological Museum" },
    @{ key = "hal-aerospace"; q = "HAL Heritage Centre Aerospace Museum Bangalore" },
    @{ key = "planetarium"; q = "Jawaharlal Nehru Planetarium Bangalore" },
    @{ key = "ngma-bangalore"; q = "National Gallery of Modern Art Bangalore" },
    @{ key = "bhoga-nandeeshwara"; q = "Bhoga Nandeeshwara Temple Nandi" },
    @{ key = "devanahalli-fort"; q = "Devanahalli Fort" },
    @{ key = "savandurga"; q = "Savandurga hill Karnataka" },
    @{ key = "skandagiri"; q = "Skandagiri Karnataka" },
    @{ key = "shivagange"; q = "Shivagange Karnataka" },
    @{ key = "bannerghatta"; q = "Bannerghatta National Park" },
    @{ key = "wonderla"; q = "Wonderla Bangalore" },
    @{ key = "dodda-alada-mara"; q = "Big Banyan Tree Bangalore" },
    @{ key = "adiyogi-chikkaballapura"; q = "Adiyogi statue Chikkaballapur" },
    @{ key = "nrityagram"; q = "Odissi classical dance India" },
    @{ key = "channapatna-toys"; q = "Channapatna toys Karnataka" },
    @{ key = "janapada-loka"; q = "Janapada Loka Ramanagara" },
    @{ key = "pyramid-valley"; q = "Pyramid Valley International Bangalore" },

    # Activity & Venue Themes
    @{ key = "pottery"; q = "pottery wheel ceramic hands" },
    @{ key = "painting-art"; q = "acrylic painting canvas art studio" },
    @{ key = "stand-up-comedy"; q = "stand up comedy microphone stage" },
    @{ key = "theatre-stage"; q = "theatre stage auditorium performance" },
    @{ key = "private-cinema"; q = "home cinema movie screening room" },
    @{ key = "football-turf"; q = "artificial turf football pitch floodlights" },
    @{ key = "badminton"; q = "badminton indoor court shuttlecock" },
    @{ key = "pickleball"; q = "pickleball court paddle" },
    @{ key = "cricket"; q = "cricket match stadium pitch" },
    @{ key = "basketball"; q = "basketball court indoor" },
    @{ key = "tennis"; q = "tennis court match" },
    @{ key = "swimming"; q = "swimming pool lanes" },
    @{ key = "go-karting"; q = "go karting race track" },
    @{ key = "kayaking"; q = "kayaking lake outdoor" },
    @{ key = "rock-climbing"; q = "indoor rock climbing bouldering" },
    @{ key = "cycling"; q = "bicycle trail cycling morning" },
    @{ key = "horse-riding"; q = "horse riding equestrian" },
    @{ key = "vineyard"; q = "vineyard grapes winery" },
    @{ key = "farmstay"; q = "organic farm garden India" },
    @{ key = "escape-room"; q = "puzzle escape room game" },
    @{ key = "board-games"; q = "board game cafe tabletop" },
    @{ key = "yoga-meditation"; q = "yoga meditation garden peaceful" },
    @{ key = "temple"; q = "Hoysala temple stone architecture Karnataka" },
    @{ key = "lake-birdwatching"; q = "lake wetland birds morning India" },
    @{ key = "park-garden"; q = "botanical garden trees walking path" },
    @{ key = "trekking-hills"; q = "hill trekking sunrise Karnataka" },
    @{ key = "museum-science"; q = "science museum exhibition" },
    @{ key = "coffee-food"; q = "South Indian filter coffee dosa" },
    @{ key = "live-music"; q = "live acoustic band concert stage" },
    @{ key = "turf-club"; q = "horse racing turf track" }
)

$allowedLicenses = @("CC0", "Public domain", "CC BY", "CC BY-SA")
$headers = @{ "User-Agent" = "CRAYZME-PhotoFetcher/1.0 (https://crayzme.in)" }
$manifest = @()

foreach ($item in $queries) {
    $key = $item.key
    $dest = Join-Path $outDir "$key.jpg"
    $encoded = [System.Uri]::EscapeDataString($item.q)
    $apiUrl = "https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrsearch=$encoded&gsrlimit=6&prop=imageinfo&iiprop=url|extmetadata|mime&iiurlwidth=900"

    try {
        $resp = Invoke-RestMethod -Uri $apiUrl -Headers $headers -TimeoutSec 20
        $pages = $resp.query.pages
        if (-not $pages) { continue }

        $picked = $null
        foreach ($prop in $pages.PSObject.Properties) {
            $ii = $prop.Value.imageinfo[0]
            if (-not $ii -or -not $ii.thumburl) { continue }
            $mime = $ii.mime
            if ($mime -ne "image/jpeg" -and $mime -ne "image/png") { continue }
            $lic = $ii.extmetadata.LicenseShortName.value
            if (-not $lic) { continue }
            $isOk = $false
            foreach ($prefix in $allowedLicenses) {
                if ($lic -like "$prefix*") { $isOk = $true; break }
            }
            if ($isOk) {
                $picked = @{
                    thumburl = $ii.thumburl
                    license  = $lic
                    artist   = ($ii.extmetadata.Artist.value -replace "<[^>]+>", "").Trim()
                    title    = $prop.Value.title
                }
                break
            }
        }

        if ($picked) {
            if (-not (Test-Path $dest) -or (Get-Item $dest).Length -lt 5000) {
                Invoke-WebRequest -Uri $picked.thumburl -OutFile $dest -Headers $headers -TimeoutSec 25
            }
            if ((Test-Path $dest) -and (Get-Item $dest).Length -ge 5000) {
                $artistShort = if ($picked.artist.Length -gt 80) { $picked.artist.Substring(0, 80) } else { $picked.artist }
                if (-not $artistShort) { $artistShort = "Wikimedia Commons contributor" }
                $manifest += [PSCustomObject]@{
                    key              = $key
                    url              = "/images/experiences/photos/$key.jpg"
                    license_name     = $picked.license
                    attribution_text = "$artistShort via Wikimedia Commons"
                    source_title     = $picked.title
                }
                Write-Output "OK: $key ($($picked.license))"
            }
        } else {
            Write-Output "SKIP (no open-license JPEG): $key"
        }
    } catch {
        Write-Output "ERR: $key -> $($_.Exception.Message)"
    }
}

$manifest | ConvertTo-Json -Depth 4 | Set-Content -Path $manifestPath -Encoding UTF8
Write-Output "TOTAL_DOWNLOADED: $($manifest.Count)"
