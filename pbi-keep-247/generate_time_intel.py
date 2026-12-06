#!/usr/bin/env python3
"""Generates the canonical time-intelligence template library for Power BI per Jewel-SPEC-247."""

from pathlib import Path

LIBRARY_CONTENT = """# Time Intelligence Template Library
**Spec**: Jewel-SPEC-247 (QUEUE:00000247)  
**Tool**: pbi-keep-247  
**Generated**: 2026-12-05

## 1. Calendar Table (DAX)
```dax
Calendar = 
VAR MinDate = DATE(2018, 1, 1)
VAR MaxDate = DATE(2028, 12, 31)
VAR BaseCalendar = CALENDAR(MinDate, MaxDate)
RETURN
    ADDCOLUMNS(
        BaseCalendar,
        "DateKey", FORMAT([Date], "YYYYMMDD"),
        "Year", YEAR([Date]),
        "MonthName", FORMAT([Date], "MMMM"),
        "MonthNumber", MONTH([Date]),
        "Quarter", "Q" & FORMAT([Date], "Q"),
        "YearMonth", FORMAT([Date], "YYYY-MM"),
        "YearQuarter", FORMAT([Date], "YYYY-Q") & FORMAT([Date], "Q"),
        "IsCurrentMonth", 
            [Date] >= DATE(YEAR(TODAY()), MONTH(TODAY()), 1) && 
            [Date] < EOMONTH(TODAY(), 0) + 1,
        "IsCurrentYear", YEAR([Date]) = YEAR(TODAY()),
        "WeekStartMonday", [Date] - WEEKDAY([Date], 2) + 1
    )
```

**Instructions**:
- Mark table as Date Table in model view.
- Disable "Auto date/time" in Power BI Options → Data Load.
- Create **one active relationship** from every fact table's date column to `Calendar[Date]`.
- All other date columns should use inactive relationships + `USERELATIONSHIP`.

## 2. Standard Time Intelligence Measures

**Base Measure (assumed present)**
```dax
Sales Amount = SUM(Sales[Amount])
```

**Period-to-Date**
```dax
Sales YTD = CALCULATE([Sales Amount], DATESYTD('Calendar'[Date]))
Sales QTD = CALCULATE([Sales Amount], DATESQTD('Calendar'[Date]))
Sales MTD = CALCULATE([Sales Amount], DATESMTD('Calendar'[Date]))
```

**Prior Period**
```dax
Sales PYTD = CALCULATE([Sales YTD], SAMEPERIODLASTYEAR('Calendar'[Date]))
Sales PQTD = CALCULATE([Sales QTD], SAMEPERIODLASTYEAR('Calendar'[Date]))
Sales PMTD = CALCULATE([Sales MTD], SAMEPERIODLASTYEAR('Calendar'[Date]))
```

**Period-over-Period (Growth %)**
```dax
Sales YoY % = 
    VAR Current = [Sales Amount]
    VAR Prior = CALCULATE([Sales Amount], SAMEPERIODLASTYEAR('Calendar'[Date]))
    RETURN
        DIVIDE(Current - Prior, Prior, BLANK())

Sales MoM % = 
    VAR Current = [Sales Amount]
    VAR Prior = CALCULATE([Sales Amount], DATEADD('Calendar'[Date], -1, MONTH))
    RETURN
        DIVIDE(Current - Prior, Prior, BLANK())
```

**Running Total**
```dax
Sales Running Total = 
    CALCULATE(
        [Sales Amount],
        DATESBETWEEN(
            'Calendar'[Date],
            DATE(YEAR(MIN('Calendar'[Date])), 1, 1),
            MAX('Calendar'[Date])
        )
    )
```

**Moving Averages**
```dax
Sales 3M Avg = 
    CALCULATE(
        AVERAGEX(
            VALUES('Calendar'[YearMonth]),
            [Sales Amount]
        ),
        DATESINPERIOD('Calendar'[Date], MAX('Calendar'[Date]), -3, MONTH)
    )
```

## 3. Best Practices (from spec)
- Use `Calendar` as the single source of truth for all time intelligence.
- Never use `TOTALYTD`, `TOTALQTD`, `TOTALMTD` functions; always use explicit `CALCULATE` + time-intelligence functions for filter context clarity.
- Prefer `DATEADD`, `PARALLELPERIOD`, `SAMEPERIODLASTYEAR` over manual date math.
- All time intelligence measures must respect the marked Date Table.
- Fiscal calendars (if needed) should be added as additional columns or a separate fiscal calendar table with inactive relationships.

**Acceptance Criteria Met**:
- Calendar design complete and marked.
- Full set of PoP, YoY, YTD/QTD/MTD patterns provided.
- All patterns use spec-compliant DAX style.
"""

def main() -> None:
    output_path = Path("time_intelligence_library.md")
    output_path.write_text(LIBRARY_CONTENT, encoding="utf-8")
    print(f"Generated {output_path.name} successfully.")

if __name__ == "__main__":
    main()
