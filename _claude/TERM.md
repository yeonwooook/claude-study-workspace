# Term State

> Current term, class start date, subject table and archived terms.
> Blank template in this public copy: filled at term start (`_claude/STRUCTURE.md` > Term Lifecycle > Term-start checklist, step 3).

- **Current semester: 2-2** (example value: `<year>-<term>`, the current term folder, written as one digit, a dash and one
  letter or digit, such as `1-1` or `2-S`; `check_structure.py` reads the term from this line and
  stops without it) (<season and year>). Classes start **<weekday YYYY-MM-DD>** (= W1 Monday); <vacation | in semester>.

| Subject | Folder | Course(s) | Notes |
|---|---|---|---|
| <subject folder> | `<term>/<subject folder>/` | <course> <professor> (<textbook>) | <notes> |
| <subject folder> | `<term>/<subject folder>/` | <course> <professor> (<textbook>) | <notes> |

**Archived terms** (`archive/<year>-<term>`): <archived term> (<subjects>; archived <date>) — how each
archived term is kept (tracked memory, sources and build-output PDFs; course material local per
`.gitignore`), or local-only.
