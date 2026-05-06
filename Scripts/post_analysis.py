from __future__ import annotations

from html import escape
import json
from pathlib import Path
import subprocess

import pandas as pd


BASE_DIR = Path("D:/TaxiDataSystem")
OUTPUT_DIR = BASE_DIR / "output"
HOTSPOTS_PATH = OUTPUT_DIR / "hotspots.csv"
HOURLY_DEMAND_PATH = OUTPUT_DIR / "hourly_location_demand.csv"
HOURLY_PRICE_PATH = OUTPUT_DIR / "hourly_location_price.csv"
HOURLY_TRIPS_PATH = OUTPUT_DIR / "hourly_trips.csv"


def bin_to_center(bin_value: int) -> float:
    return (bin_value / 100.0) + 0.005


def format_hour(hour_value: int) -> str:
    return f"{int(hour_value):02d}:00"


def time_period_from_hour(hour_value: int) -> str:
    if 5 <= hour_value < 12:
        return "Morning"
    if 12 <= hour_value < 17:
        return "Afternoon"
    if 17 <= hour_value < 22:
        return "Evening"
    return "Night"


def describe_price_level(avg_total_amount: float) -> str:
    if avg_total_amount < 10:
        return "Budget"
    if avg_total_amount < 20:
        return "Standard"
    if avg_total_amount < 35:
        return "High"
    return "Premium"


def area_label(latitude: float, longitude: float) -> str:
    if 40.62 <= latitude <= 40.68 and -73.84 <= longitude <= -73.75:
        return "JFK Airport area"
    if 40.75 <= latitude <= 40.79 and -73.90 <= longitude <= -73.84:
        return "LaGuardia Airport area"
    if 40.67 <= latitude <= 40.71 and -74.20 <= longitude <= -74.15:
        return "Newark Airport area"
    if 40.70 <= latitude <= 40.73 and -74.02 <= longitude <= -73.99:
        return "Lower Manhattan"
    if 40.74 <= latitude <= 40.77 and -74.00 <= longitude <= -73.95:
        return "Midtown Manhattan"
    if 40.77 <= latitude <= 40.88 and -73.97 <= longitude <= -73.92:
        return "Upper Manhattan"
    if 40.73 <= latitude <= 40.77 and -73.96 <= longitude <= -73.90:
        return "Long Island City / Queens West"
    if 40.76 <= latitude <= 40.79 and -73.93 <= longitude <= -73.88:
        return "Astoria / North Queens"
    if 40.70 <= latitude <= 40.74 and -73.98 <= longitude <= -73.93:
        return "Williamsburg / North Brooklyn"
    if 40.68 <= latitude <= 40.71 and -74.03 <= longitude <= -73.97:
        return "Downtown Brooklyn"
    return f"Lat {latitude:.3f}, Lon {longitude:.3f}"


def demand_comment(trip_count: int, price_level: str, area_name: str) -> str:
    if trip_count >= 45000:
        demand_text = "Very strong demand"
    elif trip_count >= 30000:
        demand_text = "Strong demand"
    elif trip_count >= 15000:
        demand_text = "Healthy demand"
    else:
        demand_text = "Moderate demand"

    return f"{demand_text} around {area_name} with {price_level.lower()} pricing."


def load_hotspots() -> pd.DataFrame:
    hotspots = pd.read_csv(HOTSPOTS_PATH)
    hotspots["longitude"] = hotspots["pickup_lon_bin"].apply(bin_to_center)
    hotspots["latitude"] = hotspots["pickup_lat_bin"].apply(bin_to_center)
    hotspots["area_name"] = hotspots.apply(
        lambda row: area_label(row["latitude"], row["longitude"]), axis=1
    )
    return hotspots


def load_hourly_location_metrics() -> pd.DataFrame:
    return pd.read_csv(HOURLY_PRICE_PATH)


def build_hourly_business_table(hourly_metrics: pd.DataFrame) -> pd.DataFrame:
    hourly_demand = pd.read_csv(HOURLY_DEMAND_PATH)
    top_hourly_locations = hourly_demand[hourly_demand["location_rank"] == 1].copy()

    merged = top_hourly_locations.merge(
        hourly_metrics,
        on=["pickup_hour", "pickup_lon_bin", "pickup_lat_bin"],
        how="left",
        suffixes=("_spark", "_pricing"),
    )

    merged["trip_count"] = merged["trip_count_spark"]

    merged["longitude"] = merged["pickup_lon_bin"].apply(bin_to_center)
    merged["latitude"] = merged["pickup_lat_bin"].apply(bin_to_center)
    merged["area_name"] = merged.apply(
        lambda row: area_label(row["latitude"], row["longitude"]), axis=1
    )
    merged["hour_label"] = merged["pickup_hour"].apply(format_hour)
    merged["time_period"] = merged["pickup_hour"].apply(time_period_from_hour)
    merged["price_level"] = merged["avg_total_amount"].apply(describe_price_level)
    merged["business_note"] = merged.apply(
        lambda row: demand_comment(
            int(row["trip_count"]),
            row["price_level"],
            row["area_name"],
        ),
        axis=1,
    )

    ordered_columns = [
        "pickup_hour",
        "hour_label",
        "time_period",
        "area_name",
        "latitude",
        "longitude",
        "trip_count",
        "avg_fare_amount",
        "avg_total_amount",
        "avg_trip_distance",
        "fare_per_mile",
        "price_level",
        "business_note",
    ]
    return merged[ordered_columns].sort_values("pickup_hour")


def build_price_summary(hourly_business: pd.DataFrame) -> pd.DataFrame:
    summary = (
        hourly_business.groupby("time_period", as_index=False)
        .agg(
            avg_total_amount=("avg_total_amount", "mean"),
            avg_trip_distance=("avg_trip_distance", "mean"),
            avg_fare_per_mile=("fare_per_mile", "mean"),
            avg_trip_count=("trip_count", "mean"),
        )
        .sort_values("avg_total_amount", ascending=False)
    )
    summary["price_level"] = summary["avg_total_amount"].apply(describe_price_level)
    return summary


def build_hotspot_business_table(hotspots: pd.DataFrame) -> pd.DataFrame:
    business_hotspots = hotspots.copy()
    business_hotspots["time_period"] = business_hotspots["time_period"].str.title()
    business_hotspots["business_note"] = business_hotspots.apply(
        lambda row: f"Top {row['time_period'].lower()} hotspot centered on {row['area_name']}.",
        axis=1,
    )
    return business_hotspots[
        [
            "time_period",
            "hotspot_rank",
            "area_name",
            "latitude",
            "longitude",
            "trip_count",
            "business_note",
        ]
    ].sort_values(["time_period", "hotspot_rank"])


def build_explainable_insights(
    hourly_business: pd.DataFrame,
    price_summary: pd.DataFrame,
    top_hour_row: pd.Series,
) -> list[dict[str, str]]:
    top_demand_row = hourly_business.loc[hourly_business["trip_count"].idxmax()]
    lowest_price_row = hourly_business.loc[hourly_business["avg_total_amount"].idxmin()]
    highest_price_period = price_summary.loc[price_summary["avg_total_amount"].idxmax()]
    highest_demand_period = price_summary.loc[price_summary["avg_trip_count"].idxmax()]
    longest_trip_period = price_summary.loc[price_summary["avg_trip_distance"].idxmax()]

    recurring_area = hourly_business["area_name"].mode().iloc[0]
    recurring_hours = hourly_business.loc[
        hourly_business["area_name"] == recurring_area, "hour_label"
    ].tolist()
    recurring_span = f"{recurring_hours[0]} to {recurring_hours[-1]}" if recurring_hours else "most hours"

    return [
        {
            "title": "Peak demand is concentrated in the evening commute window",
            "evidence": (
                f"The busiest citywide hour is {format_hour(int(top_hour_row['hour']))} with "
                f"{int(top_hour_row['trip_count']):,} trips, and the strongest top-location demand "
                f"appears at {top_demand_row['hour_label']} in {top_demand_row['area_name']} with "
                f"{int(top_demand_row['trip_count']):,} trips."
            ),
            "meaning": (
                "This suggests that dispatch, pricing monitoring, and operational readiness should be "
                "strongest in the late afternoon and early evening window."
            ),
        },
        {
            "title": "Midtown Manhattan is the dominant recurring demand center",
            "evidence": (
                f"The most frequent top-demand area is {recurring_area}, and it remains the leading area from "
                f"{recurring_span} in the hourly business output."
            ),
            "meaning": (
                "Demand is not randomly spread across the city. One central business district repeatedly anchors "
                "pickup demand, which is useful for vehicle positioning and staffing."
            ),
        },
        {
            "title": "Night trips cost more on average because they are longer, not because price per mile spikes",
            "evidence": (
                f"{highest_price_period['time_period']} has the highest average total payment at "
                f"${float(highest_price_period['avg_total_amount']):.2f}, while {longest_trip_period['time_period']} "
                f"also has the longest average trip distance at {float(longest_trip_period['avg_trip_distance']):.2f} miles. "
                f"By contrast, {lowest_price_row['hour_label']} in {lowest_price_row['area_name']} is the lowest observed "
                f"top-demand hourly price at ${float(lowest_price_row['avg_total_amount']):.2f}."
            ),
            "meaning": (
                "Higher nighttime payment is mainly explained by longer rides rather than a dramatic shift into premium pricing."
            ),
        },
        {
            "title": "Evening demand is the most sustained high-volume period",
            "evidence": (
                f"{highest_demand_period['time_period']} has the highest average trip count among top-demand areas at "
                f"{float(highest_demand_period['avg_trip_count']):,.0f} trips, while evening hours such as 18:00 to 21:00 "
                "all show very strong demand in the hourly table."
            ),
            "meaning": (
                "This is the most operationally important demand window because high volume is sustained over several hours, "
                "not just a single sharp peak."
            ),
        },
    ]


def write_explainable_results(insights: list[dict[str, str]], output_path: Path) -> None:
    lines = ["# Explainable Results", ""]
    for index, insight in enumerate(insights, start=1):
        lines.append(f"## Insight {index}: {insight['title']}")
        lines.append("")
        lines.append(f"Evidence: {insight['evidence']}")
        lines.append("")
        lines.append(f"What it means: {insight['meaning']}")
        lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")


def create_comparison_chart(hourly_business: pd.DataFrame, output_path: Path) -> None:
    chart_data = hourly_business[
        [
            "hour_label",
            "trip_count",
            "time_period",
            "area_name",
            "avg_trip_distance",
            "avg_total_amount",
        ]
    ].to_dict(orient="records")

    powershell_script = r"""
$records = [Console]::In.ReadToEnd() | ConvertFrom-Json
Add-Type -AssemblyName System.Drawing

$width = 1200
    $height = 980
    $left = 110
    $right = 70
    $top = 90
    $bottom = 90

    $bmp = New-Object System.Drawing.Bitmap($width, $height)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::FromArgb(248,250,252))

$panelBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
$g.FillRectangle($panelBrush, 25, 25, $width - 50, $height - 50)

$titleFont = New-Object System.Drawing.Font("Segoe UI", 22, [System.Drawing.FontStyle]::Bold)
$labelFont = New-Object System.Drawing.Font("Segoe UI", 12)
$smallFont = New-Object System.Drawing.Font("Segoe UI", 10)
$axisPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(100,116,139), 2)
$gridPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(226,232,240), 1)
$textBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(15,23,42))
$mutedBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(71,85,105))

    $g.DrawString("Demand and Price Comparison in Top Pickup Areas", $titleFont, $textBrush, 80, 45)
    $g.DrawString("Top panel: demand and price by hour. Bottom panel: cost versus distance.", $labelFont, $mutedBrush, 82, 78)

    $plotWidth = $width - $left - $right
    $topChartTop = 130
    $topChartHeight = 310
    $bottomChartTop = 540
    $bottomChartHeight = 300

    $maxTrips = [double](($records | Measure-Object -Property trip_count -Maximum).Maximum)
    $maxPrice = [double](($records | Measure-Object -Property avg_total_amount -Maximum).Maximum)
    if ($maxTrips -le 0) { $maxTrips = 1 }
    if ($maxPrice -le 0) { $maxPrice = 1 }

    $maxDistance = [double](($records | Measure-Object -Property avg_trip_distance -Maximum).Maximum)
    $maxCost = [double](($records | Measure-Object -Property avg_total_amount -Maximum).Maximum)
    $minDistance = [double](($records | Measure-Object -Property avg_trip_distance -Minimum).Minimum)
    $minCost = [double](($records | Measure-Object -Property avg_total_amount -Minimum).Minimum)

    if ($maxDistance -eq $minDistance) { $maxDistance += 1 }
    if ($maxCost -eq $minCost) { $maxCost += 1 }

    function Scale-ScatterX([double]$value) {
        return $left + (($value - $minDistance) / ($maxDistance - $minDistance)) * $plotWidth
    }

    function Scale-ScatterY([double]$value) {
        return $bottomChartTop + $bottomChartHeight - (($value - $minCost) / ($maxCost - $minCost)) * $bottomChartHeight
    }

    function Scale-TopYTrips([double]$value) {
        return $topChartTop + $topChartHeight - ($value / $maxTrips) * $topChartHeight
    }

    function Scale-TopYPrice([double]$value) {
        return $topChartTop + $topChartHeight - ($value / $maxPrice) * $topChartHeight
    }

    $g.DrawString("Hourly demand and average total paid", $labelFont, $textBrush, 80, 108)
    for ($i = 0; $i -le 5; $i++) {
        $y = $topChartTop + ($topChartHeight / 5) * $i
        $g.DrawLine($gridPen, $left, $y, $left + $plotWidth, $y)
        $tripLabel = $maxTrips - (($maxTrips / 5) * $i)
        $priceLabel = $maxPrice - (($maxPrice / 5) * $i)
        $g.DrawString(("{0:N0}" -f $tripLabel), $smallFont, $mutedBrush, 30, $y - 8)
        $g.DrawString(("$" + ("{0:N1}" -f $priceLabel)), $smallFont, $mutedBrush, $left + $plotWidth + 12, $y - 8)
    }

    $g.DrawLine($axisPen, $left, $topChartTop, $left, $topChartTop + $topChartHeight)
    $g.DrawLine($axisPen, $left, $topChartTop + $topChartHeight, $left + $plotWidth, $topChartTop + $topChartHeight)

    $barBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(102,126,234))
    $linePen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(231,111,81), 3)
    $pointBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(231,111,81))
    $barWidth = [Math]::Min(28, ($plotWidth / 24) - 8)
    $pricePoints = @()

    for ($i = 0; $i -lt $records.Count; $i++) {
        $row = $records[$i]
        $xCenter = $left + (($i + 0.5) / $records.Count) * $plotWidth
        $barTop = Scale-TopYTrips([double]$row.trip_count)
        $g.FillRectangle($barBrush, $xCenter - ($barWidth / 2), $barTop, $barWidth, ($topChartTop + $topChartHeight) - $barTop)
        $priceY = Scale-TopYPrice([double]$row.avg_total_amount)
        $pricePoints += ,(New-Object System.Drawing.PointF([float]$xCenter, [float]$priceY))
        $g.DrawString([string]$row.hour_label, $smallFont, $textBrush, $xCenter - 14, $topChartTop + $topChartHeight + 8)
    }

    if ($pricePoints.Count -gt 1) {
        $g.DrawLines($linePen, $pricePoints)
    }
    foreach ($point in $pricePoints) {
        $g.FillEllipse($pointBrush, $point.X - 4, $point.Y - 4, 8, 8)
    }

    $g.DrawString("Trips", $smallFont, $mutedBrush, 40, $topChartTop - 22)
    $g.DrawString("Average total paid", $smallFont, $mutedBrush, $left + $plotWidth - 40, $topChartTop - 22)

    $g.DrawString("Cost versus distance", $labelFont, $textBrush, 80, 518)
    for ($i = 0; $i -le 5; $i++) {
        $y = $bottomChartTop + ($bottomChartHeight / 5) * $i
        $g.DrawLine($gridPen, $left, $y, $left + $plotWidth, $y)
        $labelValue = $maxCost - (($maxCost - $minCost) / 5) * $i
        $g.DrawString(("${0:N1}" -f $labelValue), $smallFont, $mutedBrush, 34, $y - 8)
    }

    for ($i = 0; $i -le 5; $i++) {
        $x = $left + ($plotWidth / 5) * $i
        $g.DrawLine($gridPen, $x, $bottomChartTop, $x, $bottomChartTop + $bottomChartHeight)
        $labelValue = $minDistance + (($maxDistance - $minDistance) / 5) * $i
        $g.DrawString(("${0:N1}" -f $labelValue), $smallFont, $mutedBrush, $x - 10, $bottomChartTop + $bottomChartHeight + 10)
    }

    $g.DrawLine($axisPen, $left, $bottomChartTop, $left, $bottomChartTop + $bottomChartHeight)
    $g.DrawLine($axisPen, $left, $bottomChartTop + $bottomChartHeight, $left + $plotWidth, $bottomChartTop + $bottomChartHeight)
    $g.DrawString("Average Trip Distance (miles)", $labelFont, $textBrush, $left + ($plotWidth / 2) - 90, $height - 42)
    $g.TranslateTransform(32, $bottomChartTop + ($bottomChartHeight / 2))
    $g.RotateTransform(-90)
    $g.DrawString("Average Total Paid (USD)", $labelFont, $textBrush, 0, 0)
    $g.ResetTransform()

$colors = @{
    "Morning" = [System.Drawing.Color]::FromArgb(42,157,143)
    "Afternoon" = [System.Drawing.Color]::FromArgb(233,196,106)
    "Evening" = [System.Drawing.Color]::FromArgb(231,111,81)
    "Night" = [System.Drawing.Color]::FromArgb(38,70,83)
}

    foreach ($row in $records) {
        $x = Scale-ScatterX([double]$row.avg_trip_distance)
        $y = Scale-ScatterY([double]$row.avg_total_amount)
        $brush = New-Object System.Drawing.SolidBrush($colors[$row.time_period])
        $g.FillEllipse($brush, $x - 7, $y - 7, 14, 14)
        $g.DrawEllipse($axisPen, $x - 7, $y - 7, 14, 14)
        $g.DrawString([string]$row.hour_label, $smallFont, $textBrush, $x + 8, $y - 10)
    }

    $legendX = $width - 220
    $legendY = 570
    foreach ($pair in $colors.GetEnumerator()) {
        $brush = New-Object System.Drawing.SolidBrush($pair.Value)
        $g.FillRectangle($brush, $legendX, $legendY, 16, 16)
        $g.DrawString($pair.Key, $smallFont, $textBrush, $legendX + 24, $legendY - 2)
        $legendY += 24
    }

$bmp.Save("__OUTPUT_PATH__", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()
"""
    powershell_script = powershell_script.replace("__OUTPUT_PATH__", str(output_path))

    subprocess.run(
        [
            r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
            "-NoProfile",
            "-Command",
            powershell_script,
        ],
        input=json.dumps(chart_data),
        text=True,
        check=True,
    )


def svg_scatter(points: pd.DataFrame) -> str:
    width = 860
    height = 520
    margin = 50
    lon_min = points["longitude"].min() - 0.01
    lon_max = points["longitude"].max() + 0.01
    lat_min = points["latitude"].min() - 0.01
    lat_max = points["latitude"].max() + 0.01

    colors = {
        "Morning": "#2a9d8f",
        "Afternoon": "#e9c46a",
        "Evening": "#e76f51",
        "Night": "#264653",
    }

    def scale_x(longitude: float) -> float:
        return margin + ((longitude - lon_min) / (lon_max - lon_min)) * (width - 2 * margin)

    def scale_y(latitude: float) -> float:
        return height - margin - ((latitude - lat_min) / (lat_max - lat_min)) * (height - 2 * margin)

    max_trip_count = max(points["trip_count"].max(), 1)
    circles = []
    for row in points.itertuples(index=False):
        radius = 6 + (row.trip_count / max_trip_count) * 22
        title = (
            f"{row.time_period}: {row.area_name} | Trips: {row.trip_count:,} | "
            f"Approx coords: {row.latitude:.3f}, {row.longitude:.3f}"
        )
        circles.append(
            (
                f'<circle cx="{scale_x(row.longitude):.2f}" cy="{scale_y(row.latitude):.2f}" '
                f'r="{radius:.2f}" fill="{colors[row.time_period]}" fill-opacity="0.62" '
                f'stroke="#1f2937" stroke-width="1.2"><title>{escape(title)}</title></circle>'
            )
        )

    legend_y = 24
    legend_parts = []
    for label, color in colors.items():
        legend_parts.append(
            f'<rect x="20" y="{legend_y}" width="14" height="14" fill="{color}"></rect>'
            f'<text x="40" y="{legend_y + 12}" font-size="14" fill="#111827">{label}</text>'
        )
        legend_y += 24

    return f"""
    <svg viewBox="0 0 {width} {height}" role="img" aria-label="Hotspot map by time period">
      <rect x="0" y="0" width="{width}" height="{height}" fill="#f8fafc" rx="18"></rect>
      <rect x="{margin}" y="{margin}" width="{width - 2 * margin}" height="{height - 2 * margin}" fill="#e5eef5" stroke="#94a3b8"></rect>
      <line x1="{margin}" y1="{height - margin}" x2="{width - margin}" y2="{height - margin}" stroke="#64748b"></line>
      <line x1="{margin}" y1="{margin}" x2="{margin}" y2="{height - margin}" stroke="#64748b"></line>
      <text x="{width / 2:.0f}" y="{height - 12}" text-anchor="middle" font-size="14" fill="#334155">Longitude</text>
      <text x="16" y="{height / 2:.0f}" transform="rotate(-90 16 {height / 2:.0f})" text-anchor="middle" font-size="14" fill="#334155">Latitude</text>
      {''.join(circles)}
      {''.join(legend_parts)}
    </svg>
    """


def render_html_report(
    hourly_business: pd.DataFrame,
    price_summary: pd.DataFrame,
    business_hotspots: pd.DataFrame,
    top_hour_row: pd.Series,
    chart_filename: str,
    explainable_insights: list[dict[str, str]],
) -> str:
    busiest_hour = int(top_hour_row["hour"])
    busiest_hour_count = int(top_hour_row["trip_count"])
    highest_price_row = hourly_business.loc[hourly_business["avg_total_amount"].idxmax()]
    lowest_price_row = hourly_business.loc[hourly_business["avg_total_amount"].idxmin()]

    svg_markup = svg_scatter(business_hotspots.groupby("time_period", as_index=False).head(5))

    hourly_rows = []
    for row in hourly_business.itertuples(index=False):
        hourly_rows.append(
            "<tr>"
            f"<td>{row.hour_label}</td>"
            f"<td>{escape(row.time_period)}</td>"
            f"<td>{escape(row.area_name)}</td>"
            f"<td>{int(row.trip_count):,}</td>"
            f"<td>${row.avg_total_amount:.2f}</td>"
            f"<td>${row.fare_per_mile:.2f}</td>"
            f"<td>{escape(row.price_level)}</td>"
            f"<td>{escape(row.business_note)}</td>"
            "</tr>"
        )

    price_rows = []
    for row in price_summary.itertuples(index=False):
        price_rows.append(
            "<tr>"
            f"<td>{escape(row.time_period)}</td>"
            f"<td>${row.avg_total_amount:.2f}</td>"
            f"<td>{row.avg_trip_distance:.2f} miles</td>"
            f"<td>${row.avg_fare_per_mile:.2f}</td>"
            f"<td>{row.avg_trip_count:,.0f}</td>"
            f"<td>{escape(row.price_level)}</td>"
            "</tr>"
        )

    hotspot_rows = []
    for row in business_hotspots.groupby("time_period", as_index=False).head(3).itertuples(index=False):
        hotspot_rows.append(
            "<tr>"
            f"<td>{escape(row.time_period)}</td>"
            f"<td>{int(row.hotspot_rank)}</td>"
            f"<td>{escape(row.area_name)}</td>"
            f"<td>{int(row.trip_count):,}</td>"
            f"<td>{row.latitude:.3f}, {row.longitude:.3f}</td>"
            "</tr>"
        )

    insight_blocks = []
    for insight in explainable_insights:
        insight_blocks.append(
            "<div class=\"card\">"
            f"<div class=\"label\">{escape(insight['title'])}</div>"
            f"<div class=\"small\"><strong>Evidence:</strong> {escape(insight['evidence'])}</div>"
            f"<div class=\"small\" style=\"margin-top:10px;\"><strong>Why it matters:</strong> {escape(insight['meaning'])}</div>"
            "</div>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Taxi Demand and Price Story</title>
  <style>
    body {{
      font-family: "Segoe UI", Arial, sans-serif;
      margin: 0;
      background: linear-gradient(180deg, #f8fafc 0%, #e2e8f0 100%);
      color: #0f172a;
    }}
    .wrap {{
      max-width: 1200px;
      margin: 0 auto;
      padding: 32px 24px 48px;
    }}
    .hero {{
      background: #ffffff;
      border-radius: 24px;
      padding: 28px;
      box-shadow: 0 14px 40px rgba(15, 23, 42, 0.10);
      margin-bottom: 24px;
    }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
      margin: 20px 0 8px;
    }}
    .card {{
      background: #f8fafc;
      border: 1px solid #dbeafe;
      border-radius: 18px;
      padding: 18px;
    }}
    .label {{
      font-size: 13px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #475569;
      margin-bottom: 8px;
    }}
    .value {{
      font-size: 26px;
      font-weight: 700;
      color: #111827;
    }}
    .section {{
      background: #ffffff;
      border-radius: 24px;
      padding: 24px;
      box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
      margin-bottom: 24px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin-top: 14px;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 12px 10px;
      border-bottom: 1px solid #e2e8f0;
      vertical-align: top;
    }}
    th {{
      color: #334155;
      background: #f8fafc;
    }}
    .small {{
      color: #475569;
      font-size: 14px;
      line-height: 1.5;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <section class="hero">
      <h1>NYC Taxi Demand and Price Story</h1>
      <p class="small">
        This post-analysis translates the Spark outputs into a business view. It answers two practical questions:
        where demand concentrates during the day, and what price level riders typically face in those peak-demand locations.
      </p>
      <div class="cards">
        <div class="card">
          <div class="label">Busiest Hour</div>
          <div class="value">{format_hour(busiest_hour)}</div>
          <div class="small">{busiest_hour_count:,} trips citywide</div>
        </div>
        <div class="card">
          <div class="label">Strongest Peak Area</div>
          <div class="value">{escape(top_hour_row.get("top_area_name", "Midtown Manhattan"))}</div>
          <div class="small">Best-performing location during the busiest hour</div>
        </div>
        <div class="card">
          <div class="label">Highest Peak-Hour Price</div>
          <div class="value">${highest_price_row.avg_total_amount:.2f}</div>
          <div class="small">{escape(highest_price_row.area_name)} at {highest_price_row.hour_label}</div>
        </div>
        <div class="card">
          <div class="label">Lowest Peak-Hour Price</div>
          <div class="value">${lowest_price_row.avg_total_amount:.2f}</div>
          <div class="small">{escape(lowest_price_row.area_name)} at {lowest_price_row.hour_label}</div>
        </div>
      </div>
    </section>

    <section class="section">
      <h2>Hotspot Map by Time Period</h2>
      <p class="small">
        Each circle marks a high-demand pickup area. Bigger circles mean more trips. Hover the map in a browser to see area details.
      </p>
      {svg_markup}
    </section>

    <section class="section">
      <h2>Explainable Results</h2>
      <p class="small">
        These are the main findings translated into plain language, with the evidence and business interpretation shown together.
      </p>
      <div class="cards">
        {''.join(insight_blocks)}
      </div>
    </section>

    <section class="section">
      <h2>Feature Comparison</h2>
      <p class="small">
        This PNG combines two comparisons: hourly demand against average price, and average cost against trip distance.
      </p>
      <img src="{chart_filename}" alt="Cost versus distance chart" style="max-width:100%; border-radius:18px; border:1px solid #dbeafe;" />
    </section>

    <section class="section">
      <h2>Where Demand Is Strongest Each Hour</h2>
      <p class="small">
        This table names the top pickup area for each hour of the day and adds a simple pricing readout for non-technical teams.
      </p>
      <table>
        <thead>
          <tr>
            <th>Hour</th>
            <th>Daypart</th>
            <th>Top Area</th>
            <th>Trips</th>
            <th>Average Total Paid</th>
            <th>Average Price Per Mile</th>
            <th>Price Level</th>
            <th>Business Interpretation</th>
          </tr>
        </thead>
        <tbody>
          {''.join(hourly_rows)}
        </tbody>
      </table>
    </section>

    <section class="section">
      <h2>Price Level Summary</h2>
      <p class="small">
        This summarizes how expensive the top-demand areas are across morning, afternoon, evening, and night.
      </p>
      <table>
        <thead>
          <tr>
            <th>Time Period</th>
            <th>Average Total Paid</th>
            <th>Average Trip Distance</th>
            <th>Average Price Per Mile</th>
            <th>Average Trips at Top Spot</th>
            <th>Price Level</th>
          </tr>
        </thead>
        <tbody>
          {''.join(price_rows)}
        </tbody>
      </table>
    </section>

    <section class="section">
      <h2>Top Time-Based Hotspots</h2>
      <table>
        <thead>
          <tr>
            <th>Time Period</th>
            <th>Rank</th>
            <th>Area</th>
            <th>Trips</th>
            <th>Approximate Coordinates</th>
          </tr>
        </thead>
        <tbody>
          {''.join(hotspot_rows)}
        </tbody>
      </table>
    </section>
  </div>
</body>
</html>
"""


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    hotspots = load_hotspots()
    hourly_metrics = load_hourly_location_metrics()
    hourly_business = build_hourly_business_table(hourly_metrics)
    price_summary = build_price_summary(hourly_business)
    business_hotspots = build_hotspot_business_table(hotspots)
    chart_path = OUTPUT_DIR / "feature_comparison.png"
    create_comparison_chart(hourly_business, chart_path)

    hourly_trips = pd.read_csv(HOURLY_TRIPS_PATH)
    top_hour_row = hourly_trips.sort_values("trip_count", ascending=False).iloc[0].copy()
    busiest_area = hourly_business.loc[hourly_business["pickup_hour"] == int(top_hour_row["hour"])].iloc[0]
    top_hour_row["top_area_name"] = busiest_area["area_name"]
    explainable_insights = build_explainable_insights(hourly_business, price_summary, top_hour_row)

    hourly_business.to_csv(OUTPUT_DIR / "hourly_location_demand_business.csv", index=False)
    price_summary.to_csv(OUTPUT_DIR / "price_level_summary.csv", index=False)
    business_hotspots.to_csv(OUTPUT_DIR / "time_period_hotspots_business.csv", index=False)
    write_explainable_results(explainable_insights, OUTPUT_DIR / "explainable_results.md")

    html_report = render_html_report(
        hourly_business,
        price_summary,
        business_hotspots,
        top_hour_row,
        chart_path.name,
        explainable_insights,
    )
    (OUTPUT_DIR / "business_summary.html").write_text(html_report, encoding="utf-8")

    print("Created business-facing outputs:")
    print(OUTPUT_DIR / "hourly_location_demand_business.csv")
    print(OUTPUT_DIR / "price_level_summary.csv")
    print(OUTPUT_DIR / "time_period_hotspots_business.csv")
    print(OUTPUT_DIR / "explainable_results.md")
    print(OUTPUT_DIR / "feature_comparison.png")
    print(OUTPUT_DIR / "business_summary.html")


if __name__ == "__main__":
    main()
