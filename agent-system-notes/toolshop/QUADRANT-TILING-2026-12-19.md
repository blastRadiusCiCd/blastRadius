# Quadrant tiling for web-seat windows — 2026-12-19

Robb's direction (22:21 CST, while sick of seat windows popping over his
work during the Claude and Cohere sign-ins): the four seat windows live as
four quadrants of one screen — one tiled arrangement, nothing pops over
anything else, every seat visible and clickable.

## What places windows on that desktop

- ymfm is WSL2 on Robb's Windows laptop. Headed Chromium runs under WSLg
  (Weston compositor + XWayland) on DISPLAY :0; each Linux window becomes
  a Windows window. No X11 window tools exist on the box (no wmctrl,
  xdotool, ydotool, xwininfo, xrandr) — nothing external can move a
  window after launch.
- Display, measured by a headed Chromium probe in the coordinate space
  the windows obey: 1280x720 (screen.width/height via JS on :0).
- Measured launch behaviour (probes /tmp/probe_screen.py, probe2, probe3
  on ymfm, 2026-12-19 ~22:24 CST):
  - Default launch: window lands at (16,37) at 1288x805 — bigger than the
    screen. This is the pop-over Robb lived with.
  - `--window-position=X,Y` at launch IS honored, but the window lands
    offset (+6, +27) from the request, and requests for the top/left
    floor clamp at (6,27). Negative requests misplace the window
    (y=-27 landed at y=790). Bottom/right requests land exact after
    pre-offsetting: request (634,333) landed (640,360).
  - `--window-size` at launch is IGNORED (window kept its own size,
    1288x851 in the persistent-context probe).
  - CDP `Browser.setWindowBounds` after launch sets SIZE exactly
    (640x360 proven) but cannot MOVE the window (left/top unchanged).
- Mechanism, therefore: position is a launch flag (request pre-offset so
  the window lands on the quadrant origin); size is applied by CDP
  immediately after launch. Top-row windows give up the 27px offset in
  height and left-column windows the 6px in width, so the four landed
  rectangles tile with no overlap.

## Slot map

Landed rectangles on the 1280x720 display (x, y, w, h):

| Slot | Seat | Landed rect |
|---|---|---|
| Q1 top-left | opus-web | (6, 27) 634x333 |
| Q2 top-right | gpt-web | (640, 27) 640x333 |
| Q3 bottom-left | tom-web | (6, 360) 634x360 |
| Q4 bottom-right | pilot-web | (640, 360) 640x360 |

Overflow headed seats borrow a host's slot, only while the host has no
live window (checked by scanning /proc for a chromium running the host's
profile): duck-web hosts on gpt-web's Q2, mistral-web on tom-web's Q3,
kimi-web on pilot-web's Q4. If the host is live, the borrower takes the
first primary slot whose owner has no live window; if all four owners
are live, it takes its host slot anyway (the one documented overlap
edge).

## Implementation

All in ~/workspace/toolshop/web-seat-runner/ on ymfm (backups
*.bak-20261219-quadrant on every touched file):

- runner.py: QUADRANT_SLOTS / QUADRANT_HOST maps, quadrant_slot(),
  quadrant_position_args(), apply_quadrant() (the CDP sizing),
  _seat_window_live(), _screen_size(). _launch_kwargs() takes the seat
  and appends the position flag for headed launches; open_context()
  calls apply_quadrant() after page creation in both branches
  (persistent profile and storage_state).
- bootstrap_opus.py, bootstrap_gpt.py, bootstrap_tom.py,
  bootstrap_kimi.py, bootstrap_mistral.py: launch args extended with
  R.quadrant_position_args(SEAT) and R.apply_quadrant(ctx, page, SEAT)
  right after launch — every human sign-in window lands tiled too.
- screen_geometry.json: the measured 1280x720. probe_screen.py beside
  the runner re-measures and rewrites it if the display ever changes;
  without the file the code falls back to 1280x720.
- The seat-feed loop stays STOPPED (Robb's order, earlier tonight).
  Tiling changes placement only; when the feed is restarted, its
  windows land in their quadrants instead of popping.

## Battery evidence

Driver battery through runner.open_context (the real runner path),
geometry read back from each live window (JS screenX/screenY/
outerWidth/outerHeight):

- gpt-web, primary Q2: expected (640,27,640,333), got (640,27,640,333) PASS
- mistral-web, overflow borrowing host tom-web's Q3 (host not live):
  expected (6,360,634,360), got (6,360,634,360) PASS
- Occupancy fallback, logic proven live: with gpt-web (host) and
  opus-web both live, quadrant_slot("duck-web") returned Q3 (first free
  owner slot) and quadrant_position_args("duck-web") returned
  --window-position=0,333, exactly the designed fallback.
- duck-web's own geometry case could not run: duck's profile was busy
  with a live cast (the Duck re-drive) at battery time — profile
  contention, not a tiling failure.
- Bootstrap path: patched bootstrap_gpt.py ran a full cycle at 22:28
  (classified READY, BOOTSTRAPPED marker written, clean close).
  Patched bootstrap_opus.py is live now (unit opus-bootstrap-quad2,
  started ~23:03 CST, polling the claude.ai login page at 23:07) — the
  Q1 sign-in window Robb needs, launched by the patched code whose
  launch args carry --window-position=0,0 with apply_quadrant sizing
  it 634x333. A bootstrap-owned window's geometry cannot be read back
  from outside its process (no debug port, no X tools); the identical
  helper path is the one geometry-proven above through the runner.

## What remains

- Two overflow seats launching in the same instant can both borrow the
  same free slot (the free-slot scan sees slot owners, not borrowers).
  Rare and self-limiting; the four primaries are always exact.
- battery_runner.py (the test harness) launches its own windows
  un-tiled. Out of scope tonight; named here so it is not a surprise.
- The (+6,+27) WSLg offsets are measured on this laptop/display and
  live in runner.py as commented constants (_FRAME_DX/_FRAME_DY). A
  display or scaling change needs probe_screen.py re-run and, if the
  offsets move, those two constants re-measured.
- Seats beyond the seven web seats have no slot; headless seats are
  unaffected by all of this.