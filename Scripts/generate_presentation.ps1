$baseDir = "D:\TaxiDataSystem"
$outputDir = Join-Path $baseDir "output"
$pptPath = Join-Path $outputDir "TaxiDataSystem_Presentation.pptx"
$chartPath = Join-Path $outputDir "feature_comparison.png"

$hourlyTrips = Import-Csv (Join-Path $outputDir "hourly_trips.csv")
$priceSummary = Import-Csv (Join-Path $outputDir "price_level_summary.csv")
$hourlyBusiness = Import-Csv (Join-Path $outputDir "hourly_location_demand_business.csv")
$explainable = Get-Content (Join-Path $outputDir "explainable_results.md")

$busiestHour = $hourlyTrips | Sort-Object {[int]$_.trip_count} -Descending | Select-Object -First 1
$topDemand = $hourlyBusiness | Sort-Object {[int]$_.trip_count} -Descending | Select-Object -First 1
$lowestPrice = $hourlyBusiness | Sort-Object {[double]$_.avg_total_amount} | Select-Object -First 1
$highestPricePeriod = $priceSummary | Sort-Object {[double]$_.avg_total_amount} -Descending | Select-Object -First 1
$highestDemandPeriod = $priceSummary | Sort-Object {[double]$_.avg_trip_count} -Descending | Select-Object -First 1

$ppLayoutBlank = 12
$msoTrue = -1
$msoFalse = 0
$ppSaveAsOpenXMLPresentation = 24

function Set-SlideBackground($slide, $r, $g, $b) {
    $slide.FollowMasterBackground = $msoFalse
    $slide.Background.Fill.Visible = $msoTrue
    $slide.Background.Fill.ForeColor.RGB = ($b -shl 16) -bor ($g -shl 8) -bor $r
    $slide.Background.Fill.Solid()
}

function Add-AccentBar($slide, $left, $top, $width, $height, $r, $g, $b) {
    $shape = $slide.Shapes.AddShape(1, $left, $top, $width, $height)
    $shape.Fill.ForeColor.RGB = ($b -shl 16) -bor ($g -shl 8) -bor $r
    $shape.Fill.Solid()
    $shape.Line.Visible = $msoFalse
    return $shape
}

function Add-Text($slide, $left, $top, $width, $height, $text, $fontSize, $bold, $r, $g, $b, $name = $null) {
    $shape = $slide.Shapes.AddTextbox(1, $left, $top, $width, $height)
    if ($name) { $shape.Name = $name }
    $shape.TextFrame.TextRange.Text = $text
    $shape.TextFrame.TextRange.Font.Size = $fontSize
    $shape.TextFrame.TextRange.Font.Bold = $(if ($bold) { $msoTrue } else { $msoFalse })
    $shape.TextFrame.TextRange.Font.Name = "Aptos"
    $shape.TextFrame.TextRange.Font.Color.RGB = ($b -shl 16) -bor ($g -shl 8) -bor $r
    $shape.TextFrame.AutoSize = 1
    $shape.Line.Visible = $msoFalse
    return $shape
}

function Add-Card($slide, $left, $top, $width, $height, $title, $value, $bgR, $bgG, $bgB, $valueR = 15, $valueG = 23, $valueB = 42) {
    $card = $slide.Shapes.AddShape(1, $left, $top, $width, $height)
    $card.Fill.ForeColor.RGB = ($bgB -shl 16) -bor ($bgG -shl 8) -bor $bgR
    $card.Fill.Solid()
    $card.Line.Visible = $msoFalse

    $titleBox = Add-Text $slide ($left + 16) ($top + 14) ($width - 32) 20 $title 13 $true 71 85 105
    $valueBox = Add-Text $slide ($left + 16) ($top + 42) ($width - 32) 40 $value 24 $true $valueR $valueG $valueB
    return @($card, $titleBox, $valueBox)
}

function Add-BulletBlock($slide, $left, $top, $width, $height, $title, $bullets) {
    Add-Text $slide $left $top $width 24 $title 20 $true 15 23 42 | Out-Null
    $bulletText = ($bullets | ForEach-Object { [char]0x2022 + " " + $_ }) -join "`r`n"
    $box = Add-Text $slide $left ($top + 34) $width $height $bulletText 18 $false 51 65 85
    $box.TextFrame.TextRange.ParagraphFormat.SpaceAfter = 8
}

$powerPoint = New-Object -ComObject PowerPoint.Application
$powerPoint.Visible = $msoFalse
$powerPoint.DisplayAlerts = 0
$presentation = $powerPoint.Presentations.Add()

try {
    $presentation.PageSetup.SlideWidth = 1280
    $presentation.PageSetup.SlideHeight = 720

    # Slide 1
    $slide = $presentation.Slides.Add(1, $ppLayoutBlank)
    Set-SlideBackground $slide 246 248 251
    Add-AccentBar $slide 40 40 360 8 42 157 143 | Out-Null
    Add-Text $slide 60 80 720 70 "TaxiDataSystem" 28 $true 15 23 42 | Out-Null
    Add-Text $slide 60 150 860 90 "Business Presentation: Demand, Location, and Price Intelligence from NYC Taxi Data" 30 $true 15 23 42 | Out-Null
    Add-Text $slide 60 260 900 120 "A Spark-based analytics pipeline that converts large taxi trip records into explainable business insights for demand planning, hotspot monitoring, and price interpretation." 22 $false 71 85 105 | Out-Null
    Add-Card $slide 60 420 250 110 "Busiest Hour" "$($busiestHour.hour):00" 230 242 255 | Out-Null
    Add-Card $slide 340 420 280 110 "Top Demand Area" $topDemand.area_name 235 247 240 | Out-Null
    Add-Card $slide 650 420 280 110 "Highest Price Period" $highestPricePeriod.time_period 255 244 214 | Out-Null

    # Slide 2
    $slide = $presentation.Slides.Add(2, $ppLayoutBlank)
    Set-SlideBackground $slide 255 255 255
    Add-AccentBar $slide 50 50 260 6 233 196 106 | Out-Null
    Add-Text $slide 60 70 500 40 "Why This Project Exists" 28 $true 15 23 42 | Out-Null
    Add-BulletBlock $slide 70 140 530 230 "Problem Statement" @(
        "Raw taxi CSV files are too large and too technical for direct business use."
        "Operators need to know where demand happens, when it shifts, and whether price patterns change in those zones."
        "Without this view, fleet allocation and monitoring stay reactive instead of planned."
    )
    Add-BulletBlock $slide 650 140 530 230 "Business Importance" @(
        "Supports dispatch planning and vehicle positioning."
        "Helps identify sustained demand windows rather than isolated spikes."
        "Turns data into operational evidence for managers and non-technical teams."
    )
    Add-Text $slide 70 440 1080 110 "In short: the project solves the gap between raw trip data and decisions about where taxis should be, when service pressure is highest, and how price behaves in top-demand locations." 22 $false 71 85 105 | Out-Null

    # Slide 3
    $slide = $presentation.Slides.Add(3, $ppLayoutBlank)
    Set-SlideBackground $slide 248 250 252
    Add-AccentBar $slide 50 50 250 6 42 157 143 | Out-Null
    Add-Text $slide 60 70 500 40 "How It Is Accomplished" 28 $true 15 23 42 | Out-Null
    Add-BulletBlock $slide 70 150 520 260 "Stage 1: Spark Analytics" @(
        "Load monthly NYC yellow taxi trip data."
        "Convert timestamps and remove null or invalid trip records."
        "Create pickup location bins and time-of-day groups."
        "Compute hourly demand, hotspots, and hourly location-level price metrics."
    )
    Add-BulletBlock $slide 650 150 520 260 "Stage 2: Post-Analysis" @(
        "Map technical coordinates into readable area names."
        "Create business-ready hourly demand and price tables."
        "Generate explainable findings, HTML summary, PNG charts, and Word report."
        "Translate numerical outputs into evidence plus business meaning."
    )
    Add-Text $slide 70 470 1080 90 "Methodologically, the project separates scalable computation from stakeholder communication: Spark does the heavy aggregation, and post-analysis makes the results understandable." 20 $false 71 85 105 | Out-Null

    # Slide 4
    $slide = $presentation.Slides.Add(4, $ppLayoutBlank)
    Set-SlideBackground $slide 255 255 255
    Add-AccentBar $slide 50 50 280 6 231 111 81 | Out-Null
    Add-Text $slide 60 70 560 40 "Experimental Setup and Resources" 28 $true 15 23 42 | Out-Null
    Add-BulletBlock $slide 70 150 500 260 "Setup" @(
        "Local file-based analytics workflow."
        "Python plus PySpark for the main computation layer."
        "CSV outputs used by a reporting and visualization layer."
        "No GPU requirement; CPU, memory, and storage are the main constraints."
    )
    Add-BulletBlock $slide 650 150 500 260 "Resource Needs" @(
        "Large monthly CSV input: February 2016 file is about 1.78 GB."
        "Several additional monthly files are also stored in the dataset directory."
        "At least 8 GB RAM is practical; 16 GB RAM is safer for smoother Spark execution."
        "Several GB of free disk are needed for raw data plus generated outputs."
    )
    Add-Text $slide 70 470 1080 100 "This is a lightweight big-data experiment: large enough to require distributed-style processing with Spark, but still designed to run locally for coursework and business prototyping." 20 $false 71 85 105 | Out-Null

    # Slide 5
    $slide = $presentation.Slides.Add(5, $ppLayoutBlank)
    Set-SlideBackground $slide 246 248 251
    Add-AccentBar $slide 50 50 230 6 42 157 143 | Out-Null
    Add-Text $slide 60 70 480 40 "Key Results" 28 $true 15 23 42 | Out-Null
    Add-Card $slide 70 150 240 120 "Busiest City Hour" "$($busiestHour.hour):00`n$('{0:N0}' -f [int]$busiestHour.trip_count) trips" 230 242 255 | Out-Null
    Add-Card $slide 340 150 260 120 "Top Demand Location" "$($topDemand.area_name)`n$($topDemand.hour_label)" 235 247 240 | Out-Null
    Add-Card $slide 630 150 240 120 "Lowest Top-Hour Price" "$$('{0:N2}' -f [double]$lowestPrice.avg_total_amount)" 255 244 214 | Out-Null
    Add-Card $slide 900 150 260 120 "Most Sustained Demand Period" $highestDemandPeriod.time_period 255 234 230 | Out-Null
    Add-BulletBlock $slide 70 330 1080 250 "What the Results Say" @(
        "Demand is strongly concentrated in Manhattan-centered zones, especially Midtown Manhattan."
        "Evening is the most sustained high-volume demand period."
        "Night has the highest average total payment, but that is mainly explained by longer trips."
        "Top-demand areas mostly stay in a Standard price band instead of shifting sharply into premium pricing."
    )

    # Slide 6
    $slide = $presentation.Slides.Add(6, $ppLayoutBlank)
    Set-SlideBackground $slide 255 255 255
    Add-AccentBar $slide 50 50 280 6 233 196 106 | Out-Null
    Add-Text $slide 60 70 560 40 "Explainable Results" 28 $true 15 23 42 | Out-Null
    Add-BulletBlock $slide 70 140 520 360 "Evidence-Based Insights" @(
        "Peak demand is concentrated in the evening commute window."
        "Midtown Manhattan is the dominant recurring demand center."
        "Higher nighttime payment is explained more by longer trips than by premium pricing."
        "Evening volume is sustained across multiple hours, making it the most operationally important period."
    )
    if (Test-Path $chartPath) {
        $slide.Shapes.AddPicture($chartPath, $msoFalse, $msoTrue, 640, 150, 520, 420) | Out-Null
    }
    Add-Text $slide 70 540 1080 80 "This slide matters because it links each finding to business meaning, not just raw numbers. The chart supports the story, but the explanation makes it actionable." 18 $false 71 85 105 | Out-Null

    # Slide 7
    $slide = $presentation.Slides.Add(7, $ppLayoutBlank)
    Set-SlideBackground $slide 248 250 252
    Add-AccentBar $slide 50 50 300 6 231 111 81 | Out-Null
    Add-Text $slide 60 70 600 40 "Business Recommendations" 28 $true 15 23 42 | Out-Null
    Add-BulletBlock $slide 70 150 520 280 "Operational Actions" @(
        "Prioritize fleet availability in Manhattan, especially Midtown, during afternoon and evening windows."
        "Use 18:00 to 21:00 as the core high-alert period for demand management."
        "Treat nighttime higher payments as a distance effect rather than immediate evidence of abnormal price pressure."
        "Use explainable outputs in management reporting, not just technical CSV tables."
    )
    Add-BulletBlock $slide 650 150 500 280 "Future Business Value" @(
        "Extend to seasonal and multi-month comparisons."
        "Add true geospatial mapping and borough-specific dashboards."
        "Move from descriptive analytics into demand forecasting."
        "Automate recurring report generation for planning teams."
    )
    Add-Text $slide 70 490 1080 100 "The project already gives enough evidence for smarter planning. Its next business step is turning this descriptive intelligence into predictive operational support." 20 $false 71 85 105 | Out-Null

    $presentation.SaveAs($pptPath, $ppSaveAsOpenXMLPresentation)
}
finally {
    if ($presentation) { $presentation.Close() }
    if ($powerPoint) { $powerPoint.Quit() }
}

Write-Output "Created presentation: $pptPath"
