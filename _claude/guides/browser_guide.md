# Claude in Chrome connection and downloads

> All modes and skills: read before using Claude in Chrome to connect, browse or download.
> The LMS skill (institution-specific, not included in this public copy) consumes this guide and
> owns the launch flags.
> This guide records the owner's own setup, where the extension is already installed: a new user
> installs the Claude in Chrome extension first and fills in the Host browser section.

## Host browser

The extension runs in the **host browser**, the default browser (a Chromium-based browser).
Record here what was checked on this machine, with the date:
- the executable, the name `Start-Process` finds it by, the process name, and how a window's
  title ends;
- the profile where the extension is installed;
- downloads land in `<task dir>` (the profile's download setting).

Files that run the browser name its executable or process, such as the launch command in the LMS
skill (not included in this public copy). A change of browser updates this section and every file
a repository search for that name finds.

## Connection

The claude-in-chrome MCP sees the extension only through a live connection from a **running**
browser. Zero connections (`list_connected_browsers` empty) ≠ extension not installed — it IS
installed; the browser is just not running. **Never tell the user to install the extension.**
Launch the browser (PowerShell; the command and its flags live in the LMS skill, not included in
this public copy — single home), wait a few seconds for the handshake, retry `list_connected_browsers`. As the default
browser it is often running and connected already; a browser that command did not start runs
without the flags, since a launch flag takes effect only when it starts the browser.

The extension opens its tab group in the browser's existing window, behind that window's active
tab (checked 2026-10-03), so a new tool tab starts hidden. A page that must render, such as a
download click or a video, needs the tab brought forward first.

## Downloads

**Downloads need a rendered window**: a minimized/unrendered browser window (blank white tab;
`screenshot` fails with "0 width") silently ignores extension clicks on download links —
activate/maximize it (or ask the user to) before clicking. Files land in the download folder
above.
