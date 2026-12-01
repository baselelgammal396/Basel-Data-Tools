# Basel Data Tools

A desktop tool suite that prepares raw lead files for US outbound calling campaigns: cleaning, merging, splitting, exclusion filtering and caller ID planning. Built in Python with an AI coding agent (Claude Code), and used daily by an operations team.

## The problem

Every day the team received lead lists from several data vendors. Each vendor used its own column names and layout: "Owner First Name" in one file, "FirstName" or "Name 1" in another, phone numbers spread across "Cell 0", "Mobile 1" or "Landline 2", and property addresses mixed with mailing addresses.

Preparing these files by hand for the dialer took 2 to 3 hours a day, and mapping mistakes (the wrong address column, a missing phone column) were reaching live campaigns.

## What it does

The suite is ten scripts behind one launcher. The person running it picks a tool, selects the files, checks a preview, and gets dialer-ready output with a summary of what changed.

| Tool | What it does |
|---|---|
| **Basel Data Tools** (launcher) | One window to open every tool. Works from source or as a packaged EXE. |
| **Format & Clean** | Maps any vendor layout to one standard format (First Name, Last Name, Address, City, State, Zip, Phone), cleans phone numbers, removes duplicates, and shows a per-file and per-state summary. Handles single files or batches. |
| **Compile Files** | Combines files from several vendors into one, using the same column mapping. |
| **Split by State** | Splits a file into one file per selected state, with search and multi-select. |
| **Split by City** | Splits a file into one file per city. |
| **Split by List Name** | Splits a file into one file per list name. |
| **Split by Records** | Formats one raw file and splits it into up to ten files of chosen sizes, with a summary per output file. |
| **Area Code Analysis** | Counts leads per area code and maps each area code to its state and main cities, using a built-in database. |
| **DIDs Calculator** | Plans how many caller ID numbers (DIDs) each area code needs: DIDs are shared out to states by their share of total leads, then to area codes within each state. |
| **Advanced Exclusion Tool** | Removes (or extracts) every record in the main files that appears in one or more exclusion files, such as do-not-call or recently contacted lists, matching on the columns the user chooses. |

## How the column recognition works

Vendor files never agree on headers, so the tools decide which column is which in two steps.

1. **Pattern matching.** Each header is matched against patterns for every standard field: `zip|postal|zp` for Zip, `first.*name|name.*first` for First Name, and so on.
2. **Priority scoring.** When several columns match the same field, each one gets a score and the highest wins:
   - An exact header such as "First Name" scores highest.
   - A "Property" address beats a "Mailing" address, because the campaign calls about the property.
   - "Owner" names score above other name columns.
   - Mailing and recipient columns are pushed down.

Phone columns get extra care. Columns with phone-like names are ranked, anything that is really a date, status, disposition or do-not-call flag is skipped, and each candidate is tested on a sample of its values. Only columns where real 10-digit numbers are found are used.

The automatic mapping is always shown in a preview first. The user can accept it, change any field, add custom columns, or skip the file.

## How it was tested

- Run against past vendor files where the correct manual output was already known, and the results compared: row counts, duplicates removed, exclusions applied, and spot checks of individual records.
- Mismatches were fixed in the matching rules and run again until the output matched.
- Every run ends with a summary (original rows, final rows, duplicates removed, records per state) so the person running it can check the result before the file goes to the dialer.
- Startup errors are written to a log file on the Desktop instead of failing silently.

## Result

- Replaced 2 to 4 hours of manual data preparation a day.
- Stopped mapping errors reaching live campaigns.
- Adopted by the team and used every day.

## Running it

Requirements: Python 3.9 or later on Windows.

```
pip install -r requirements.txt
pythonw "Basel Data Tools.pyw"
```

Each tool can also be run on its own, for example `pythonw format_clean.pyw`. The suite can be packaged as a Windows EXE with PyInstaller.

Input files are CSV or Excel. No lead data is stored in this repository.

## Built with

Python, pandas, tkinter, ttkbootstrap. Written with Claude Code as the coding agent: I designed the logic and the rules, reviewed and tested the code on real files, and debugged it until the output matched the manual process.

Version 2.0.0. Basel Hassan.
