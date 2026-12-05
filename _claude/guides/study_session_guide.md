# Study session: boot, close and skills

> Loaded by the study-session boot (`CLAUDE.md` > Mode Detection, the default row), after the
> subject's memory and its `topics/study-system.md`. The subject's own protocol decides how the
> session itself runs; this guide holds what every subject's session shares.

## Boot

Where the workspace has a tablet-capture watcher, the boot runs its start script (the owner's is a personal automation under the primary checkout's root `scripts/` folder, not included in this public copy), which starts the watcher only when none is running. A start that fails is reported in one line; a successful one is not mentioned.

Where the subject keeps unit files (`topics/units/<unit>.md`), the boot reads the file of each unit the subject's start point names, after the boot-loaded files; a start point that names a range of units and no step loads none of them at boot. A session that enters another unit reads that unit's file before it teaches there, and one that sweeps several units reads each of them. What a unit file holds and why it is not boot-loaded → `_claude/STRUCTURE.md` > Memory Model > State shape — knowledge that accumulates.

## Close

The close writes what the session learned to the home the subject's record layout names (the layout line in its `MEMORY.md` key facts; `_claude/STRUCTURE.md` > Memory Model, same paragraph): what holds in every session goes to the boot-loaded file, dated material to the on-demand record file, and, where the subject uses unit files, an entry of one unit to that unit's file with its name in the unit table and a start point that names its unit or units by the table's names. A close that finds the layout no longer fits the subject (the boot-loaded file growing with entries one unit uses, or a session that kept needing what it had not loaded) changes the layout for that subject and writes the new line and its reason.

Before its final report, the close moves the tablet uploads and the PC screen captures it read during the session (the tablet note app's image exports and the PC's screenshot files in `<task dir>`) to the Recycle Bin without asking, once any upload the session keeps is filed. An upload or capture it did not read (another session's, or one it cannot confirm) stays, as does every other file there. The report gives the count moved and the uploads and captures left.

PowerShell, per file: `Add-Type -AssemblyName Microsoft.VisualBasic`, then `[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile(<path>, 'OnlyErrorDialogs', 'SendToRecycleBin')`.

## Skills inside a session

Skills are tools, not modes. All live at `.claude/skills/{drill,examanalysis}/SKILL.md` and are invoked either by the user typing the command or by Claude on a chat request.

- `/drill <subject> <target>`: drill / sheet production — the subject's protocol governs content and sources, the skill governs the file.
- The LMS skill (institution-specific, not included in this public copy): LMS notice check + file download through the user's logged-in browser; the subject's `sources/lms_<COURSE>.md` is its record.
- `/examanalysis <subject> [exam]`: exam-setting analysis of one exam from the user's recall or a paper on file — every subject; the skill sets the direction and the questions Claude may ask, the subject's exam file and `sources/exams/` are its record.

A chat request to make a drill, check the LMS or analyse how an exam was set first passes `CLAUDE.md` > Rule 0 (subject confirmed or asked at step 0, step-5 conflict check), then Claude calls the skill inside that subject's session.
