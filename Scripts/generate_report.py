from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import csv
import xml.sax.saxutils as saxutils


BASE_DIR = Path("D:/TaxiDataSystem")
OUTPUT_DIR = BASE_DIR / "output"
REPORT_PATH = OUTPUT_DIR / "TaxiDataSystem_Report.docx"


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def project_metrics() -> dict[str, str]:
    hourly_trips = read_csv_rows(OUTPUT_DIR / "hourly_trips.csv")
    price_summary = read_csv_rows(OUTPUT_DIR / "price_level_summary.csv")
    hourly_business = read_csv_rows(OUTPUT_DIR / "hourly_location_demand_business.csv")
    hotspots = read_csv_rows(OUTPUT_DIR / "time_period_hotspots_business.csv")
    store_flag = read_csv_rows(OUTPUT_DIR / "store_flag.csv")

    busiest_hour = max(hourly_trips, key=lambda row: int(row["trip_count"]))
    most_expensive_period = max(price_summary, key=lambda row: float(row["avg_total_amount"]))
    lowest_cost_hour = min(hourly_business, key=lambda row: float(row["avg_total_amount"]))
    strongest_hour_area = max(hourly_business, key=lambda row: int(row["trip_count"]))
    evening_hotspot = next(
        row for row in hotspots if row["time_period"] == "Evening" and row["hotspot_rank"] == "1"
    )
    afternoon_hotspot = next(
        row for row in hotspots if row["time_period"] == "Afternoon" and row["hotspot_rank"] == "1"
    )
    stored_yes = next(row for row in store_flag if row["store_and_fwd_flag"] == "Y")
    stored_no = next(row for row in store_flag if row["store_and_fwd_flag"] == "N")

    return {
        "busiest_hour": busiest_hour["hour"],
        "busiest_hour_trips": f'{int(busiest_hour["trip_count"]):,}',
        "most_expensive_period": most_expensive_period["time_period"],
        "most_expensive_period_amount": f'{float(most_expensive_period["avg_total_amount"]):.2f}',
        "lowest_cost_hour": lowest_cost_hour["hour_label"],
        "lowest_cost_hour_area": lowest_cost_hour["area_name"],
        "lowest_cost_hour_amount": f'{float(lowest_cost_hour["avg_total_amount"]):.2f}',
        "strongest_hour_area": strongest_hour_area["area_name"],
        "strongest_hour_area_hour": strongest_hour_area["hour_label"],
        "strongest_hour_area_trips": f'{int(strongest_hour_area["trip_count"]):,}',
        "evening_hotspot": evening_hotspot["area_name"],
        "evening_hotspot_trips": f'{int(evening_hotspot["trip_count"]):,}',
        "afternoon_hotspot": afternoon_hotspot["area_name"],
        "afternoon_hotspot_trips": f'{int(afternoon_hotspot["trip_count"]):,}',
        "store_yes": f'{int(stored_yes["count"]):,}',
        "store_no": f'{int(stored_no["count"]):,}',
    }


def build_sections(metrics: dict[str, str]) -> list[tuple[str, str]]:
    summary = (
        "TaxiDataSystem is a PySpark-based analytics workflow for NYC yellow taxi trips. "
        "It loads monthly trip records, cleans timestamps and trip distances, identifies time-based "
        "pickup hotspots, measures hourly location demand, and now adds Spark-driven price analysis. "
        "A separate post-analysis layer converts the technical outputs into business-friendly CSV, HTML, "
        "and PNG deliverables for non-technical stakeholders."
    )

    abstract = (
        "This project develops a taxi demand intelligence system using NYC yellow cab trip data. "
        "The system combines distributed preprocessing and aggregation in Spark with business-oriented "
        "post-analysis outputs. The study focuses on spatiotemporal hotspot detection, hourly demand by "
        "pickup area, and price-level interpretation based on average trip payments. The generated results "
        "show that demand is not uniform across the city or across the day. Peak activity concentrates around "
        f"{metrics['strongest_hour_area']} and related Manhattan zones, while the busiest citywide hour is "
        f"{metrics['busiest_hour']}:00 with {metrics['busiest_hour_trips']} trips. The report demonstrates how "
        "raw analytical outputs can be translated into interpretable business insights for operations, resource "
        "planning, and decision support."
    )

    problem_statement = (
        "Urban taxi data is high-volume, high-velocity, and difficult to interpret directly from raw CSV files. "
        "Operators and planners need to know where demand occurs, when it changes, and whether price conditions "
        "rise or remain stable in peak locations. The main problem addressed by this project is how to transform "
        "large taxi trip datasets into decision-ready intelligence that answers practical questions such as: "
        "which locations are in demand in the morning versus the evening, which area is most demanded at each hour, "
        "and how average rider payment behaves in those top-demand zones."
    )

    related_works = (
        "This project is related to three broad streams of prior work. The first is spatiotemporal hotspot mining, "
        "where mobility records are grouped by location and time to reveal activity clusters. The second is taxi demand "
        "forecasting and dispatch support, where hourly or daypart demand patterns are used to improve fleet allocation. "
        "The third is fare and pricing analytics, where trip cost, distance, and route characteristics are studied to "
        "understand revenue behavior. TaxiDataSystem is not a forecasting model yet; instead, it acts as an interpretable "
        "analytics foundation that can support later predictive extensions."
    )

    introduction = (
        "NYC taxi data provides a rich view of how urban movement changes by hour and by place. However, the scale of the "
        "data makes it difficult to inspect manually, and raw outputs often remain inaccessible to non-technical users. "
        "This project was designed to bridge that gap. A Spark pipeline performs scalable aggregation over monthly taxi data, "
        "while a downstream reporting layer translates the results into readable hotspot tables, hourly demand summaries, "
        "price-level views, and visual business artifacts. The goal is to support both technical analysis and stakeholder communication."
    )

    methodology = (
        "The methodology follows two stages. In the first stage, Spark loads the taxi dataset, converts pickup and dropoff "
        "timestamps, removes null values, filters invalid trip distances, and creates pickup location bins from latitude and "
        "longitude. The Spark analyses compute average trip distance by rate code, passenger count versus distance, trips per hour, "
        "store-and-forward frequency, time-period hotspots, hourly top-demand locations, and hourly location-level price metrics. "
        "In the second stage, a post-analysis script reads the Spark outputs, maps coordinate bins to business-friendly area names, "
        "derives price-level categories, creates stakeholder summaries, and produces an HTML dashboard and PNG comparison chart."
    )

    results = (
        f"The system finds clear spatiotemporal concentration in demand. The busiest citywide hour is {metrics['busiest_hour']}:00 "
        f"with {metrics['busiest_hour_trips']} trips. The strongest hourly demand location appears around {metrics['strongest_hour_area']} "
        f"at {metrics['strongest_hour_area_hour']}, with {metrics['strongest_hour_area_trips']} trips in the top area bin. "
        f"Afternoon demand is led by {metrics['afternoon_hotspot']} with {metrics['afternoon_hotspot_trips']} trips in the top hotspot bin, "
        f"while evening demand intensifies around {metrics['evening_hotspot']} with {metrics['evening_hotspot_trips']} trips. "
        f"Price analysis shows that {metrics['most_expensive_period']} has the highest average total payment among top-demand areas at "
        f"${metrics['most_expensive_period_amount']}, whereas the lowest observed top-demand hourly price in the business output occurs at "
        f"{metrics['lowest_cost_hour']} around {metrics['lowest_cost_hour_area']} at ${metrics['lowest_cost_hour_amount']}. "
        f"Operationally, store-and-forward records are rare compared with normal trips, with {metrics['store_yes']} marked Y versus "
        f"{metrics['store_no']} marked N."
    )

    conclusion = (
        "The project successfully transforms large taxi trip records into interpretable demand and pricing intelligence. "
        "Its main contribution is not only the computation of hotspots and hourly demand patterns, but also the conversion of "
        "those technical outputs into forms that managers and non-technical readers can use. The results indicate that demand "
        "is strongly concentrated in specific Manhattan-centered areas and that peak-demand pricing remains mostly in a standard range "
        "rather than shifting dramatically into premium levels for the top hourly zones."
    )

    future_work = (
        "Several improvements can extend the system. Future work could add true geospatial reverse geocoding instead of heuristic area labels, "
        "multi-month and seasonal comparison, predictive demand forecasting, anomaly detection for outlier fares and distances, borough-level and "
        "airport-specific dashboards, and interactive map layers using dedicated geospatial libraries. The reporting workflow could also be extended "
        "to export presentation-ready charts and automatically generated weekly or monthly management reports."
    )

    return [
        ("Project Summary", summary),
        ("Abstract", abstract),
        ("Problem Statement", problem_statement),
        ("Related Works", related_works),
        ("Introduction", introduction),
        ("Methodology", methodology),
        ("Results", results),
        ("Conclusion", conclusion),
        ("Future Works", future_work),
    ]


def make_paragraph(text: str, style: str | None = None) -> str:
    escaped = saxutils.escape(text)
    if style:
        return (
            "<w:p>"
            f"<w:pPr><w:pStyle w:val=\"{style}\"/></w:pPr>"
            f"<w:r><w:t xml:space=\"preserve\">{escaped}</w:t></w:r>"
            "</w:p>"
        )
    return f"<w:p><w:r><w:t xml:space=\"preserve\">{escaped}</w:t></w:r></w:p>"


def document_xml(sections: list[tuple[str, str]]) -> str:
    paragraphs = [
        make_paragraph("TaxiDataSystem Project Report", "Title"),
        make_paragraph(f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}", "Subtitle"),
    ]
    for heading, body in sections:
        paragraphs.append(make_paragraph(heading, "Heading1"))
        paragraphs.append(make_paragraph(body))

    body_xml = "".join(paragraphs)
    return (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<w:document xmlns:wpc=\"http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas\" "
        "xmlns:mc=\"http://schemas.openxmlformats.org/markup-compatibility/2006\" "
        "xmlns:o=\"urn:schemas-microsoft-com:office:office\" "
        "xmlns:r=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships\" "
        "xmlns:m=\"http://schemas.openxmlformats.org/officeDocument/2006/math\" "
        "xmlns:v=\"urn:schemas-microsoft-com:vml\" "
        "xmlns:wp14=\"http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing\" "
        "xmlns:wp=\"http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing\" "
        "xmlns:w10=\"urn:schemas-microsoft-com:office:word\" "
        "xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\" "
        "xmlns:w14=\"http://schemas.microsoft.com/office/word/2010/wordml\" "
        "xmlns:w15=\"http://schemas.microsoft.com/office/word/2012/wordml\" "
        "xmlns:wpg=\"http://schemas.microsoft.com/office/word/2010/wordprocessingGroup\" "
        "xmlns:wpi=\"http://schemas.microsoft.com/office/word/2010/wordprocessingInk\" "
        "xmlns:wne=\"http://schemas.microsoft.com/office/word/2006/wordml\" "
        "xmlns:wps=\"http://schemas.microsoft.com/office/word/2010/wordprocessingShape\" "
        "mc:Ignorable=\"w14 w15 wp14\">"
        f"<w:body>{body_xml}<w:sectPr>"
        "<w:pgSz w:w=\"12240\" w:h=\"15840\"/>"
        "<w:pgMar w:top=\"1440\" w:right=\"1440\" w:bottom=\"1440\" w:left=\"1440\" "
        "w:header=\"720\" w:footer=\"720\" w:gutter=\"0\"/>"
        "</w:sectPr></w:body></w:document>"
    )


def styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
    <w:rPr>
      <w:sz w:val="22"/>
      <w:szCs w:val="22"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:spacing w:after="240"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="36"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Subtitle">
    <w:name w:val="Subtitle"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:spacing w:after="320"/></w:pPr>
    <w:rPr><w:i/><w:color w:val="666666"/><w:sz w:val="22"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:spacing w:before="240" w:after="120"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="28"/></w:rPr>
  </w:style>
</w:styles>
"""


def content_types_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>
"""


def package_rels_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
"""


def document_rels_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>
"""


def core_xml() -> str:
    created = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
  xmlns:dc="http://purl.org/dc/elements/1.1/"
  xmlns:dcterms="http://purl.org/dc/terms/"
  xmlns:dcmitype="http://purl.org/dc/dcmitype/"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>TaxiDataSystem Project Report</dc:title>
  <dc:creator>Codex</dc:creator>
  <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{created}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{created}</dcterms:modified>
</cp:coreProperties>
"""


def app_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
  xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Microsoft Office Word</Application>
</Properties>
"""


def build_docx(sections: list[tuple[str, str]], report_path: Path) -> None:
    xml_files = {
        "[Content_Types].xml": content_types_xml(),
        "_rels/.rels": package_rels_xml(),
        "word/document.xml": document_xml(sections),
        "word/_rels/document.xml.rels": document_rels_xml(),
        "word/styles.xml": styles_xml(),
        "docProps/core.xml": core_xml(),
        "docProps/app.xml": app_xml(),
    }

    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as docx_zip:
        for path, content in xml_files.items():
            docx_zip.writestr(path, content)

    report_path.write_bytes(buffer.getvalue())


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    sections = build_sections(project_metrics())
    build_docx(sections, REPORT_PATH)
    print(f"Created report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
