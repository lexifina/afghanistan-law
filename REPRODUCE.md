# How this repository was made (Afghanistan)

This file is written by the build on 2026-10-29, the day the source data was retrieved.

## Sources

| Source | Address | Retrieved | Licence |
| --- | --- | --- | --- |
| Ministry of Justice of Afghanistan, "Enforced Constitution of Afghanistan" | <https://moj.gov.af/en/enforced-constitution-afghanistan> | 2026-10-29 | No licence statement on the page; official publication of the ministry. |
| nezamat.ir, web transcription of the Civil Code of 1977 and its three amending decrees (secondary copy; the Official Gazette text itself was not available) | <https://nezamat.ir/قانون-مدنی-افغانستان/> | 2026-11-30 | No licence statement; the page asks for its source to be cited. |

Every word of law in this repository comes from these sources. Lexifina reads them and records each act's dated versions, and the laws that made each change, in one corpus file. This repository is built from that file.

## What is in it

| Act | Title | Versions | Span |
| --- | --- | ---: | --- |
| `constitution` | Constitution of Afghanistan (2004) | 1 | 2004-01-03 to 2004-01-03 |

The build made 1 commits:

| Commits | Kind |
| ---: | --- |
| 1 | first version of an act |
| 0 | one law on its in-force day |
| 0 | changes no amendment note explains, credited to the publisher |

Other counts:
- 0 commits on the branch `future`: laws not yet in force on 2026-10-29.
- 0 commits dated 1 January 1970: in force before 1970, with the real day in their `In-force` trailer.
- 0 laws in the record.
- 1 tags.

## Dates

Each commit is dated at noon (Asia/Kabul) on the day the change took effect. The other dates, enacted and published, are trailers.

When a law gives no date of its own, the default rule applies: Article 162 of the Constitution: it is enforced from the date of approval by the Loya Jirga, which its preamble gives as 3 January 2004. https://moj.gov.af/en/enforced-constitution-afghanistan

## How the history is built

`tools/build.py` turns the corpus into this history in one pass: one commit per law, on the day it took effect. The same corpus always gives the same commit hashes. `tools/check_repo.py` reads every version back from git and compares it with the corpus. `tools/on.py` shows the law as it stood on any date. The corpus format is described in `tools/SCHEMA.md`.

- Corpus: sha256 `586c861adfd9a0a0b3f9a800e6bf8fb0406400a25d2d0f0a7ac4cb3cef594d26` (86789 bytes).
- Builder blob hashes (`git hash-object`): `build.py` `6229396f41c9d7f1d6f405becfbe4097b35b82da`, `check.py` `5e112e6a33b7e93d00112e55f01fbb4fb3fdd8da`, `on.py` `644a6c0857fbcc72562032b58d57aa113fee0641`.
- Python 3.12.10; git version 2.46.0.windows.1.

## Checks

Not yet run for this build.

No second build of this corpus has been compared yet.

## Decisions made by hand

- Oldest version available: the ministry page shows one text and no history, so it is one version credited to the publisher, dated 3 January 2004, the Loya Jirga date given in the preamble and the date from which article 162 makes the Constitution enforced.
- The page heads article 53 "Articles 53"; it is read as Article 53.
- Typographic quotes and dashes were normalised; the wording is unchanged, including the page's typos.
- This is the text the ministry labels "Enforced". Whether and how it is applied today is a question of fact this record does not answer.

## What AI did and did not do

The scripts that read the sources and build this repository were written by Claude Code running Claude Opus 5.5 (`claude-opus-5-5`) under Lexifina's direction.

No model wrote, translated or corrected legal text. No model runs at build time. Every word of law in this repository comes from the official sources above.

The commit messages are written by `build.py` from the source data.

Model use at data-build time:
- Claude Code wrote the deterministic parser; no model wrote or altered any legal text.

## Gazette instruments (runner, from 2026-11-27)

The Dari instruments are added by a runner that appends commits to this history (it does not rebuild it):

1. `af_fetch.py` walks the ministry's law database list (http://laws.moj.gov.af/ShowLawPersian.aspx, an ASP.NET
   list that pages only forward), records every row (title, gazette number, publication date, status), and
   downloads each gazette PDF from No. 780 on once, one request at a time, at least a second apart.
2. `af_parse.py` reads each PDF's own text layer with PyMuPDF; nothing is OCRed. Columns are told apart as Dari
   or Pashto by their function words; columns set in legacy fonts, whose text layer is not real text, are
   dropped and the gazette held. The layer is normalised mechanically (NFKC, tatweel removed, Arabic-Indic digit
   runs and mirrored brackets stored in visual order put back in reading order, a line's leading punctuation
   moved to its end). Article headings (`مادۀ <ordinal>:`) are read, ordinals in words turned into numbers.
3. `af_build.py` matches each listed instrument to the run of articles under its title in the gazette, takes
   it only when the run is numbered 1..N without a gap, reads its commencement article for the in-force day,
   and writes one commit per instrument. Held items and their reasons are kept in the runner's `state.json`.

Legacy-font conversion (`af_legacy.py`): gazettes set in Pashto Aryob whose embedded ToUnicode table is shifted get
each glyph's character from the code the embedded font gives it (presentation forms by their Unicode decomposition;
private-use Pashto codes by majority of correct subsets), and lines are rebuilt from glyph positions
(`af_parse.rtl_lines`). Validation on 27 November 2026 (`af_validate.py`): on font subsets whose own table is
correct, the conversion gives the same character for every glyph (99/99 in gazette 1498, 96/96 and 105/105 in
gazette 1314); the article titles of the converted body text match the gazette's own table of contents, printed
with a correct table, at 99.4% of characters (gazette 1498, 26 titles) and 99.6% (gazette 1314, 32 titles), the
remaining differences being wording differences between contents page and body. No Unicode copy of the Penal Code
from another publisher was found to compare with; it converts to 916 articles numbered without a gap.

So far: 288 instruments (9,757 articles) from 634 gazettes read; 742 items held.
The scripts were written by Claude Code (Claude Opus 5.5); no model wrote, translated or corrected legal text.
