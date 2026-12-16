# Architecture

What Ragtop is made of and how the pieces reach the machine. README.md says
what it does and how to use it. This says how it works.

Originally written against Omarchy 4.0.4, Hyprland 0.56.2 and Quickshell
0.3.1. The overlay fixtures now also cover Omarchy 4.5.0. Historical
measurements below describe their stated environment.

## Where it runs

Ragtop is an Omarchy plugin, which means it is QML loaded into Omarchy's own
Quickshell process. Its UI has no separate process, but the service starts
helper processes described below. `manifest.json` declares two entry points:

- `service` is `Service.qml`, loaded once at shell start and never visible.
  It owns every piece of state and every child process.
- `barWidget` is `BarWidget.qml`, the tile on the Omarchy bar.

Everything on screen is a Wayland layer surface created by the service. The
bar widget is a button, not a window.

Because it lives in the shell's process, a QML error in Ragtop can take the
whole shell down. That is not theoretical. Naming an `id` `layer`, or
shadowing a final property like `left`, fails at load with a message that
names neither the file nor Ragtop. Always check `ragtop health` after a
reload rather than trusting that the screen still looks right.

Code changes do not take effect through the file watcher, because the plugin
directory is a symlink into the repo and the watcher does not follow it.
`omarchy-shell shell rescanPlugins` can keep stale compiled QML. Use
`omarchy-restart-shell`. The tell that a restart really happened is the
`raises` counter in `ragtop health` going back to zero.

## The pieces

| File | What it is |
| --- | --- |
| `Service.qml` | The whole service. State, child processes, every layer surface, the IPC socket. |
| `BarWidget.qml` | The bar tile: the keyboard's mode and screen rotation. |
| `Keyboard.qml` | The on-screen keyboard: layouts, pages, which key a touch means. |
| `KeyboardKey.qml` | How one key is drawn. Nothing else. |
| `KeyboardTheme.qml` | Reads the look settings and resolves them into colours, sizes and corners. |
| `SuggestionStrip.qml` | The band above the keys with an input method's choices. Draws, and says which item a touch means. |
| `KeyIcon.qml` | Icons Ragtop draws itself as paths rather than taking from a font. |
| `LockKeyboard.qml` | A standalone password keyboard embedded in the lock screen and polkit prompt. See below for why it is separate. |
| `LockKeyIcon.qml` | The same idea for the lock screen. |
| `Tour.qml` | The guided tour, drawn on the overlay layer. Shows, never changes. |
| `ToolsPanel.qml` | The settings panel that comes up over the keyboard. |
| `PickerNav.qml` | A navigation strip for Omarchy's image picker. |
| `SetupWizard.qml` | First-run setup, in the shell rather than the terminal. |
| `keyboard-helper.py` | Types characters. A Wayland virtual keyboard. |
| `fcitx-osk-bridge.py` | Ragtop's side of fcitx5: "an app wants text input", which input method is on, and its choices. |
| `predictor.py` | Word suggestions and swipe decoding, against installed word lists. |
| `terminal-helper.py` | Terminal completions, isolated from word and swipe requests. |
| `words/NOTICE.md` | The word list's credits and licence, copied beside it on download. |
| `tablet-switch.py` | Watches the fold switch. |
| `find-tablet-switch.py` | Finds which device that is. |
| `ragtop` | The command line tool. Settings, themes, overlays, diagnostics. |
| `install.sh` | Installs the parts that live outside the plugin folder. |
| `overlay-clones.sh` | Clones and patches Omarchy's full screen overlays. |
| `udev-rule.sh` | The rule that makes the fold switch readable. |
| `menu-block.sh` | Ragtop's rows in the Omarchy menu. |
| `setup-check.sh`, `setup-apply.sh` | What the wizard reads and what it writes. |

## Surfaces on screen

Every surface is a Quickshell `PanelWindow`, which is a Wayland layer
surface. There are seven.

| Namespace | Layer | Exclusion | What it is |
| --- | --- | --- | --- |
| `ragtop-keyboard` | Top | Normal | The keyboard. Reserves its visible height (below). |
| `ragtop-keyboard-handle` | Top | Auto | The grab handle when the keyboard is down. |
| `ragtop-tools` | Overlay | Normal | The settings panel. |
| `ragtop-picker-nav` | Top | Auto | The image picker strip. |
| `ragtop-overlay` | Top | Ignore | Full screen and above the keys: the dim behind the controls, and the tour. Takes no touches unless one of those is up. |
| `ragtop-screensaver-catcher` | Overlay | Ignore | Swallows the first tap that dismisses the screensaver. |
| `ragtop-setup` | Overlay | Ignore | The setup wizard. |

Two things decide what a touch hits.

**Stacking** is set by Hyprland layer rules, applied once at startup by
`hyprctl eval`:

```
ragtop-tools            order  1
ragtop-keyboard-handle  order -1
ragtop-picker-nav       order -2
ragtop-keyboard         order -3
ragtop-overlay          order -4
```

Within a layer, order is also drawing order, the lowest on top. The overlay
was first ordered 2 and drew under the keys, which the controls' dim never
showed, since it leaves a hole for the keyboard. The tour dims the keys
themselves, so it has to be over them.

**Input masks** decide where a surface takes touches at all. A
`mask: Region { item: ... }` limits input to the referenced item.
Outside that region touches fall through to whatever is underneath. This is
why the overlay can cover the whole screen and still take nothing at all
while neither the controls nor the tour is up.

The keyboard's surface keeps one height while a suggestion strip comes and
goes, its room kept clear when hidden, and reserves only what can be seen
(`exclusiveZone: root.oskVisible ? keyboard.reservedHeight : 0`). The
reservation settles between touches, so a changing strip does not resize
the workspace during a swipe. Hyprland places a resized layer
surface a frame late, which made the keys bounce; changing only the
reservation moves the windows above and leaves the keyboard still. Its
contents are laid out from the bottom for the same reason. And the surface
stays mapped for as long as there is a keyboard, hidden by drawing nothing,
masking every touch out and reserving nothing: Hyprland puts a newly mapped
layer at the screen's edge before its layer rule orders it, so mapping it at
each show pushed the handle up above it for a tenth of a second.

The desktop `Keyboard` item also stays visible while its opacity fades to
zero. Toggling the item's visibility left its keys blank on a reported HP
setup. `enabled: opacity > 0` cancels held touches and their repeat timer
when the fade finishes. The behavioral test covers input cancellation and
reopening, not the compositor-specific rendering fault.

There is no background behind the keys, on the keyboard or the picker strip:
an opinionated change in 0.48.0, in line with Omarchy's design, since the
keyboard reserves its room and what is behind it is the wallpaper. Blur, when
a theme asks, is a Hyprland layer rule with `ignore_alpha`, so it blurs only
behind what is at least partly opaque: the keys. The handle follows the bar.

The tour (`Tour.qml`) shows rather than changes. A theme is shown by
`ragtop theme show`, which runs the same checks as applying one and prints
the result instead of writing it; the service lays that over the settings as
`previewSettings`, and a board as `previewLayout`. Cards, modifiers and the
swipe trail are the keyboard's own, set by its `demo` functions with a touch
point id no finger has. The overlay takes every touch while the tour runs, so
none of it can type, and ending it clears all of it. The keyboard drops every
card when its surface changes size, which it does a moment after a board
changes, so the hold steps open theirs again on the next beat.

`ExclusionMode.Auto` means the surface reserves its height and Hyprland
moves tiled windows out of the way. `Ignore` means it floats over them.
That difference matters more than it looks: when the keyboard's exclusive
zone changes, every window relayouts, and **Hyprland emits no event for it**.

## Talking to Hyprland

Two directions, two mechanisms.

**Out** is `hyprctl`. Hyprland 0.56 refuses `hyprctl keyword` with
"keyword can't work with non-legacy parsers", and it fails quietly, so
everything goes through the Lua dispatch API:

```
hyprctl eval 'hl.monitor({ output = "eDP-1", transform = 1 })'
hyprctl eval 'hl.config({ input = { kb_layout = "de" } })'
```

`hyprctl eval` returns `ok` whatever the Lua did, and swallows anything the
Lua prints. **`hyprctl repl` does not**, and returns what the Lua returns:

```
hyprctl repl 'return 1+1'          -> 2
hyprctl eval  'return 1+1'         -> ok
```

Worth knowing, because "you cannot read a value back out of Lua" is true of
one of them and false of the tool sitting next to it, and believing it of
both leads to working around a problem that is not there.

Reading state is `hyprctl -j clients`, `-j monitors`, `-j activewindow`,
`getoption`. The Lua API has its own getters that Ragtop does not use,
including `get_windows`, `get_workspace_windows`, `get_monitors`,
`get_layers` and `is_key_down`. The JSON is well understood and works, so
there is no reason to move, but the second route exists.

Anything that reaches a dispatch is a name Ragtop looked up or checked
first, never a string passed through, because it is being interpolated into
a Lua expression.

**In** is Quickshell's `Hyprland` singleton and its `onRawEvent`. Ragtop
listens for monitors being added, removed or laid out again, for the
keyboard layout changing (`activelayout`), the focused window
(`activewindow`) and `configreloaded`.

Two traps worth knowing. `hyprctl` prints addresses as `0x589cf9091790` and
Hyprland's **events** print them as `589cf9091790` with no prefix, so one
side has to be normalised or nothing ever matches. And a Hyprland config
reload drops the runtime monitor transform, so rotation has to reapply
itself on `configreloaded`.

## The fold switch

A convertible reports being folded as an evdev switch event, `EV_SW` code
`SW_TABLET_MODE`. `tablet-switch.py` opens the device, reads its current
state with an ioctl so it is right from the first moment rather than from
the first change, then blocks reading events and prints a line per change.

`find-tablet-switch.py` picks the device during setup. The service's
`findSwitchDevice` uses the same selection order: the first tablet switch
without key capabilities, or the first combined device if none qualifies.
Shared fixtures check both implementations. The bar widget also takes an
explicit `tabletSwitchDevice` path for machines where detection is wrong.

If the selected device is not already readable, setup offers the udev rule
that `udev-rule.sh` installs:

```
SUBSYSTEM=="input", KERNEL=="event*", ENV{ID_INPUT_SWITCH}=="1", ENV{ID_INPUT_KEY}!="1", TAG+="uaccess"
```

`uaccess` makes logind grant the seat's active user an ACL on the device.
The alternative is putting the user in the `input` group, which grants every
input device including keyboards, so the rule is deliberately narrower. It
excludes devices that also report keys, so it does not hand out a keyboard.

Tablet mode is also written to `$XDG_RUNTIME_DIR/ragtop-mode`, which is how
the patched overlay clones know to behave differently without talking to
Ragtop.

## The accelerometer

Rotation reads `monitor-sensor --accel` from iio-sensor-proxy and applies
the transform itself:

| Orientation | Transform |
| --- | --- |
| normal | 0 |
| left-up | 1 |
| bottom-up | 2 |
| right-up | 3 |

Before applying a transform, the service checks the session lock. Only a
successful probe answering `false` permits rotation. A locked session,
missing or malformed answer, failed command or three-second timeout defers
rotation and retries after two seconds.

`monitor-sensor` asks iio-sensor-proxy to claim the accelerometer over
D-Bus. That call can hang. When it does, `monitor-sensor` gives up and
exits, and an eager restart makes it worse rather than better: measured on a
Lenovo 300w Yoga, a fresh process every 23 seconds all day with rotation
dead the whole time, and the same claim answering in 0.23 seconds after 40
seconds of quiet. Ragtop's own retry was what kept it dead.

So the sensor has a backoff of 3s, 30s, 2m, 5m, held as a deadline rather
than an armed timer, and it says once what stopped working.

A claim that never lands has two causes and only one of them is a fault. The
daemon can be wedged, which a restart clears, or the machine can have no
accelerometer at all, which a restart cannot help and which is the normal
state of a kiosk or a desk touchscreen. Ragtop used to treat them as one
thing, because the only question it asked was whether `monitor-sensor` is
installed, and it told both of them to run
`systemctl restart iio-sensor-proxy`.

It asks instead. `net.hadess.SensorProxy.HasAccelerometer` is a boolean on
the daemon's own D-Bus interface, read with `busctl get-property`, and it is
the authority on whether there is hardware. Absence has to be proved: only a
definite false suppresses the fault, so a daemon too broken to answer its own
property is still reported, which it should be. The answer decides three
things, the notification, the `sensor` line in Diagnostics, and whether the
bar carries a rotation button at all.

## Typing

`keyboard-helper.py` is a Wayland client in its own right. It speaks the
wire protocol itself, in the standard library (the `Display` class and its
proxies), so the keyboard needs no package Omarchy doesn't ship. It binds
`wl_seat` and `zwp_virtual_keyboard_manager_v1`, whose requests are spelled
out in `protocols/virtual-keyboard-unstable-v1.xml`, and becomes a keyboard.
It handles only what it needs: the registry's globals, sync callbacks,
`delete_id` (freed ids are used again, or the compositor's table of the
client's objects would grow with every keystroke) and `wl_display.error`,
which it raises. `tests/wayland-client-test.sh` checks the requests against a
fake compositor.

It does not send the key that sits where a letter is printed. It sends the
character. The layout is compiled with `xkbcli compile-keymap` from
Hyprland's own `kb_*` options, and characters are looked up in it. Anything
the layout cannot type is bound temporarily to a spare keycode at or below
255 that carries no symbol, reused least recently first.

The service talks to it over stdin, one line per command: `type`, `key`,
`down`, `up`, `hold`, `release`, `route`, `reload`, `quit`. The helper prints back a `labels` line of JSON describing
the active layout, its rows, the levels each key carries and the extra
symbols it has. That is what the on-screen keyboard draws, which is why the
keyboard shows the letters your layout actually types.

Constraints found the hard way and worth not rediscovering:

- Build the keymap from Hyprland's config, not from the Wayland keymap dump.
  The dump returns whichever keyboard typed last.
- fcitx5 reads a device's keymap only when it first sees the device, so a
  changed keymap needs a **new** virtual keyboard rather than a re-upload.
- Keycodes above 255 never reach clients.
- The helper exits with `os._exit`, wrapped, because on shell restart stdout
  is a broken pipe and a raised flush would skip it. (It also once avoided
  pywayland's segfault during interpreter teardown.)

## Raising the keyboard by itself

Ragtop does not watch for focused text fields. fcitx5 already does, because
every keystroke passes through it and it implements text-input-v3 under
waylandim.

`fcitx-osk-bridge.py` claims the D-Bus name
`org.fcitx.Fcitx5.VirtualKeyboard` and implements the interface fcitx5 calls
when an application wants text input. When that call arrives the bridge
prints `show` and the service raises the keyboard.

The bridge watches for fcitx5 appearing on the bus with
`Gio.bus_watch_name_on_connection`. Without that, a fcitx5 restart left the
bridge registered but never called again, and the keyboard silently stopped
raising itself until the shell restarted.

`ragtop health` reports a `raises` counter, which is the honest way to tell
whether this path is alive.

The bridge is also how input methods reach the keyboard (below), so it runs
while either auto-show or input methods are on.

## Input methods

Chinese, Japanese and Korean are typed through fcitx5's composing engines,
Mozc, Pinyin, Hangul and the like. fcitx5 shows an engine's choices in a
popup by the text, and on a touch screen that popup is no use: tested on the
Yoga, it vanishes when touched. So Ragtop shows them itself, in
`SuggestionStrip.qml` above the keys.

fcitx5 hands them over through its virtual keyboard addon, the same
D-Bus interface the bridge already claims for auto-show. It calls the
holder of `org.fcitx.Fcitx5.VirtualKeyboard` with:

| Call | Signature | Means |
| --- | --- | --- |
| `NotifyIMActivated` | `s` | this engine is now on in the focused field, or that field gained focus |
| `NotifyIMDeactivated` | `s` | it is off, or the field lost focus |
| `NotifyIMListChanged` | | the user's group changed |
| `UpdateCandidateArea` | `as b b i i` | the choices, has a previous page, has a next page, page, highlighted one |
| `UpdatePreeditArea`, `UpdatePreeditCaret` | `s`, `i` | the word being written. Unused: the application draws it in the field |

and the keyboard answers through `/virtualkeyboard`,
`org.fcitx.Fcitx5.VirtualKeyboardBackend1`: `SelectCandidate(i)`,
`PrevPage`, `NextPage` and `ProcessKeyEvent(uuubu)`.

**The catch, and why the keys change route.** fcitx5 sends the choices only
while it is in on-screen keyboard mode, and any key from a keyboard device
ends that mode, the on-screen keyboard's own Wayland keys included. That is
the "hide" the bridge has always had to re-arm after. Measured: with keys
going the Wayland way, the first key sends `HideVirtualKeyboard` and not one
`UpdateCandidateArea` follows. Keys sent through `ProcessKeyEvent` are the
on-screen keyboard's by definition, so the mode holds.

So the helper has two routes. `route fcitx` sends each key through
`ProcessKeyEvent`, with its real keysym, xkb keycode (evdev's plus 8) and
modifier state. A key fcitx5 does not use, it passes on to the application
itself through its own virtual keyboard, which is why the keycode matters.
`route wayland` is the helper as it always was. The service picks the route:
fcitx while the focused field has a composing engine on and input methods
are enabled, Wayland otherwise. A plain layout never changes route.

Three things stay on the Wayland route whatever it is:

- **Shortcuts.** A key with Ctrl, Alt or Super goes as a Wayland key, so
  Hyprland's bindings see it exactly as before.
- **A character the layout cannot type.** It needs the helper's spare-key
  trick, which only exists on the Wayland side.
- **Anything fcitx5 refuses.** A failed call falls back rather than losing
  the key.

**Knowing which engine is on.** fcitx5 says so on focus, by
`NotifyIMActivated`, and keeps the choice per application, so focus moving to
a terminal reports its plain layout. It does not say so after an arm,
though, and an arm follows every Wayland-route key. So after each arm the
bridge asks, with `Controller1.CurrentInputMethod`. Measured on a private
fcitx5: focus out sends `NotifyIMDeactivated` then `Hide`, focus in sends
`NotifyIMActivated` then `Show`, a second application gaining focus sends
its own engine.

**Never auto-start fcitx5.** Every call to `org.fcitx.Fcitx5` from the
bridge, the helper and the tests carries `NO_AUTO_START`. D-Bus starts a
fcitx5 for a call to the name when nobody holds it, and one started that way
runs outside Omarchy's `omarchy-fcitx5` service. Found the hard way: a call
during a restart of the service left a second fcitx5 holding the name and
the service crash-looping behind it.

**The strip** belongs to no input method. `Service.qml` holds `suggestions`,
`{ source, items: [{ text, note }], prev, next, cursor }`, and answers
`chooseSuggestion` and `pageSuggestions` by asking whichever source filled
it. fcitx5 is the only source today. Word prediction or swipe would be
others. The strip keeps its place while an engine is on, items or not, so
the keyboard is one height through a sentence. Touches on it go through the
keyboard's one touch layer like every key's: a finger that moves scrolls,
one that lifts where it landed chooses.

The space bar names the engine while one is on ("あ Mozc"), and the card a
hold on it opens lists fcitx5's engines after Hyprland's layouts.
`ragtop input-methods disable` turns all of it off, and keys go the Wayland
way with fcitx5 drawing its own popup, as before.

## Word suggestions and swipe

`predictor.py` is a child process like the helper, run while suggestions
are on. It reads wordfreq's `small_<lang>.msgpack.gz` lists as wordfreq
publishes them, from `~/.local/share/ragtop/words/<lang>/`, one language at
a time (`lang fr`), answering `missing fr` for one not fetched. The data is CC-BY-SA 4.0 and its author asks that it not be converted
into a plain list that sheds the attribution, so it is never converted: a
forty-line reader for the subset of MessagePack the file uses reads it in
place, and `ragtop words install` fetches it from the v3.2 tag, checks a
pinned SHA-256, and puts `words/NOTICE.md` beside it. Nothing of wordfreq's
is in the repository, and the tests build their own small list in the same
format.

**Where the word comes from.** Ragtop has no view of the text being edited,
only of the keys it sends, so `Service.qml` follows the word in `sendKeys`,
the one place every key passes. A letter extends it, BackSpace shortens it,
anything else starts again, and so do a focus change (the bridge's `show`)
and the keyboard going away. A tap in the text moves the cursor without a
key, which is the case this cannot see; starting again at the next non-letter
keeps the damage to one word. Taking a suggestion sends one BackSpace per
letter and then the word and a space, which works in any application, input
method support or not.

**Five rules found on the Yoga, each a bug before it was a rule:**

- *An empty list clears only its own source.* The bridge reports "no
  candidates" after every key on a plain layout, and that wiped the word
  suggestions a moment after each appeared.
- *Answers are matched to their question.* Replies come back a moment after
  each key, in order. One that arrives after the word has changed (a quick
  space) is dropped; taking it deleted nothing and glued the word on, "a" +
  "test" as "atest". A suggestion is not taken with no word in progress.
- *A swipe after tapped letters puts a space first.* "a" can only be tapped.
- *An automatic space moves past punctuation.* The space a swipe or a
  suggestion adds goes after a `. , ! ? ; :` typed straight after it, so
  "test, " and not "test ,". A space typed by hand is never moved.
- *Another keyboard's key finishes the word.* After a swipe, a physical
  keyboard typing on left the strip armed: tapping a runner-up, or Ragtop's
  BackSpace, took back eight characters of someone else's text. fcitx5
  reports a key from any keyboard device with a hide, which the bridge now
  passes on, and Ragtop's own keys cause one within moments of being sent,
  so a hide more than 250 ms after Ragtop last sent a key (`writeKeys`, the
  one place keys leave) finishes the word: nothing in progress, nothing to
  take back, the strip cleared. So does leaving tablet mode. This needs the
  bridge, which runs while auto-show or input methods are on.

**Completion and correction.** Words starting with what was typed, ranked by
wordfreq's centibel bucket. From three letters, words one edit away too, at a
penalty, and a changed letter is only a slip when the two keys are neighbours
on the active layout's rows, which the service sends (`rows`). A shorter
correction waits until nothing completes the word: otherwise "hel" offered
"he", which is so common it beat every real completion.

**Swipes** follow SHARK2. Keyboard.qml sends each letter key's centre in its
own coordinates (`keys`) and, when a finger has drawn across the letters,
the path (`swipe`). Candidates are the words whose first and last keys are
near where the path began and ended and every one of whose keys the path
passes near. Each is scored on five things: the mean distance between the
path and the word's ideal path, both resampled to 32 points (location); the
same after both are centred and scaled (shape); the difference in their
lengths; how far the path's ends are from the word's first and last keys;
and how common the word is. The weights came from a simulation, every one of
160 common words drawn through its key centres with a random wobble of up to
half a key: 95 to 98 percent come first and all of them come in the first
three, at about 20 ms each. The misses are mostly pairs no path can tell
apart, to and too, its and it's, which is what the runners-up in the strip
are for. The simulation is not a hand, so the weights are a start rather than
an answer.

Speed is decided by points, not by words. The simulation drew six points
between keys, and a real finger reports far more: on the Yoga, a slower
swipe of a longer word took 400 to 600 ms to settle. How near the path
comes to each key is the same for every candidate, so it is worked out once
per swipe, and the keyboard keeps a point only once the finger has moved a
tenth of a key. A 120-point path went from 330 ms at worst to 45, with the
same words chosen. While a finger draws, the strip shows the guess so far
(`peek`, answered as `peeked` so it is never taken for a finished word),
one guess at a time, each taking the path as it is when the last returns.
BackSpace straight after a swipe takes the word and its space back in one,
keeping a space the swipe put in front.

**Languages.** The CLI's `words_table` is the one list of languages Ragtop
offers, each with its size and pinned SHA-256; the service reads it through
`ragtop words languages`. The service maps the layout's xkb name and variant
to a language (`languageOfLayout`), and a language the table has and the
machine has not is offered in the strip: Add runs `ragtop words install`,
Not now `ragtop words decline`, and that tap is the only thing that fetches
a list. A language joins the table only once it works: French needed two
things English did not.

- *Accents.* Every word is indexed by its folded letters (été as ete, œuvre
  as oeuvre), so the keys' letters reach it and a swipe through e, t, e
  finds été. A word whose accents differ from what was typed ranks a little
  worse, much worse when the typing has an accent the word lacks. wordfreq
  also counts the unaccented misspellings (ete, garcon, étre), so a spelling
  goes when another with the same letters and at least as many accents is
  ten times commoner; never one beaten by fewer accents, since la and là, a
  and à, are both words and the commoner has none. The distances overlap,
  the direction does not.
- *Elisions.* wordfreq splits l'été into l and été. The halves are never
  offered, and after one and an apostrophe the rest is completed alone and
  offered with it.

Spanish needed two more.

- *ñ is a letter.* Spain's and Latin America's boards have an ñ key after l,
  and a swipe through it does not pass n. Typed, ñ folds like an accent, so
  "ano" still reaches año; but on a board with the key, a word's swipe path
  goes through it (OWN_KEYS, key_letters). Measured on the 400 commonest ñ
  words swiped through ñ: right first 8% → 85%, in the first three 15% →
  98%. The misspelling filter keeps ñ too (Predictor.spellings), on every
  board: campana is a word beside campaña, though wordfreq ranks it 116
  rarer, and with ñ folded it went even from a perfect swipe (found by
  Codex's review). Acute accents still decide: of 34,693 words it drops 399,
  nearly all unaccented misspellings (tambien, despues, informacion); publico
  still loses to público, the documented trade-off French makes too.
- *¿ and ¡.* An opening mark keeps a sentence's start (typed-record.js), so
  ¿qué capitalises, and is no word for the next-word context: after "Hola,
  ¿" the word before is hola (contextNow, which also reads through « »).

Portuguese is the same again with ç, after l on Portugal's board and
Brazil's ABNT2: OWN_KEYS pt. Folded, a swipe through ç was right first 10.5%
of the time for the 400 commonest ç words; as its own key, 92.8% (99.5% in
the first three). The filter keeps faca and faça, forca and força apart, and
drops 227 of 33,075 words, nearly all unaccented misspellings (nao, voce,
tambem); ira and the verb forms publica, publico and pratica go too. One
wordfreq list serves both Portugal and Brazil; both layouts map to it.
Measured on held-out Tatoeba sentences: keystrokes saved 23 → 34% with
pairs; swipe right first 93.9 → 95.0% typical, 88.1 → 90.5% sloppy.
Gutenberg's Portuguese novels are all in the spelling before the 1911 and
1990 reforms (Dom Casmurro, vae, titulo), so that measure (coverage 87%) is
the weaker one here.

Italian's board has keys for accented letters: è after p, ò and à after l.
They join OWN_KEYS for the swipe path, which for the commonest words with
each takes right first from 0% to 95% (à), 2% to 94% (ò) and 0% to 94% (è).
They are accents, not letters of their own, so they stay out of
SPELLED_APART: citta is the misspelling of città it looks like, and the
filter drops 78 such words (piu, perche, citta; pero, the pear, too).
Elisions as in French (dell'anno, quest'anno, c'è), and ELIDED for the words
that are also elided but are words as they are (un'altra beside un amico).
The pairs keep un' apart from un, and after un' only what they saw after
un' is offered: un'altra and un'amica, never un'altro or un'cane (found by
Codex's review). APOCOPES (po', mo', be', words only cut short) keep their
apostrophe in the pairs too, and are never offered as next words, which
would type them without it or without their space; typed, po is completed
as any word. The imperatives da', fa', sta', va' and di' are left out: they
are words without the apostrophe too, and taking them apart would hand da's
pairs to da' (Codex's review again). The pairs tokenizer
takes a trailing apostrophe only for those, so English, French, Spanish and
Portuguese pairs build byte-identical to their pins. Held-out Tatoeba:
keystrokes saved 24 → 38% with pairs; swipe right first 92.8 → 94.4%
typical, 87.5 → 90.3% sloppy. Manzoni's I promessi sposi: coverage 88%.

German brought two things the others did not. wordfreq casefolds, so its
list has strasse, fuss and gross for Straße, Fuß and groß, and every noun in
lower case. The pairs read both back from the sentences: German's are
matched casefolded (CASEFOLDED), the capitals line carries its nouns (Haus,
Frau, not ich or schön), and a new written line holds each list word's
spellings in the sentences, with the capital each has mid-sentence, every
one used at least a tenth of the time (WRITTEN: strasse:Straße,
masse:Maße,Masse, floss:floss,Floß). One list word can be two German
words, so the predictor offers the spelling the typing is on its way to, or
else the commonest (Predictor.form): maße gives Maße, masse Masse, and a
word's accents and its ranking against the typing follow that form, so fuß
typed is Fuß. ß folds to ss (LIGATURES), so either spelling reaches it, and
the word before is looked up casefolded, so weiß finds weiss's pairs. The
written line is only in a file that has entries, so every other language's
pairs build as before. Swiss German writes ss for ß: the service tells the
predictor the layout's region ("region ch", wordRegion) and it writes ss
there. Codex's review found all three (DE001 to DE003).

ü after p, ö and ä after l join OWN_KEYS: right first for the commonest
words with each, ü 6.5% → 96%, ö 45% → 94%, ä 2% → 97%. They stay out of
SPELLED_APART: schon and schön, musste and müsste survive anyway, never
beaten by fewer accents, and the 46 words the filter drops are unumlauted
misspellings (fur, uber, konnen, munchen). Not done: Neo's ß key, on its
letter rows, is not on the swipe path, since the list word has ss.
Held-out Tatoeba: keystrokes saved 26 → 35% with pairs; swipe right first
94.3 → 95.3% typical, 89.3 → 91.6% sloppy. Fontane's Effi Briest: coverage
89%, keystrokes saved 22%.

Spanish's numbers, on Galdós's Marianela (1878) and held-out Tatoeba
sentences: coverage 92%; keystrokes saved 18% on the novel, 21 → 32% with
pairs on the sentences; swipe right first 92.1 → 93.0% at typical wobble and
87.4 → 89.2% sloppy, about French's.

**Password fields.** fcitx5 knows what kind of field has focus, since
applications say so through text-input (and GTK, Qt and X11 through their
modules), and keeps it as capability flags. It does not tell an on-screen
keyboard, but its Controller's `DebugInfo` lists every input context with
its flags and which has focus, and the bridge reads that on every focus and
reports `field {password, terminal, noCapitals}`. `Password` (0x8) and
`Sensitive` (1 << 36) make `secretField`, as does Omarchy's polkit prompt,
and while it holds, nothing typed is recorded: `trackWord`, `noteTyped` and
`setFinished` return before keeping anything, what was held is cleared, and
on leaving the helper is told to `forget` its cache of looked-up characters
and the spare keys bound to them, which would say which were typed if not in
what order. `Terminal` (1 << 32) joins the window-class check for the
assists, and `NoAutoUpperCase`, `Email` and `Url` turn capitals off.
DebugInfo is written for people, not programs, so it is read defensively:
exactly one context marked `focus:1`, with a `cap:` field, or "null", which
leaves things as they were before this. A context in no group, which is
every one in the tests' display-less fcitx5, is listed without flags, so the
tests check the parsing on the report's real shape instead (Brave's login
form, tried by hand: password, then nocapitals for the e-mail field).

**Terminals.** At a shell's prompt the strip offers commands, then files
(`terminal-helper.py`, reusing `predictor.py`'s `Terminal`: PATH plus the shell's built-ins, notes from
`apropos -l`, files from the folder `omarchy-cmd-terminal-cwd` gives, the
line split as the shell splits it, and each suggestion carrying how many
characters it replaces). "At the prompt" is the kernel's answer, not a
guess: the terminal's shell's foreground process group (`/proc/<shell>/stat`
field 8) is the shell itself, read again every 1.5 s while the keyboard is up
in a terminal, since starting or leaving a program changes it with no focus
change. Anything else in front, Claude Code, vim, gets English. The line is
`typedTail` from its last Enter, which now has a cursor: ← → Home End move
it, typing and deleting happen at it, and ↑ ↓, Tab and shortcuts make it
unknown. Held keys are repeated by the keyboard (`keyRepeat`), at Hyprland's
`repeat_delay` and `repeat_rate`, rather than by the application, so each
repeat passes through the record; with the application repeating, a held
BackSpace lost the line. A terminal newly focused at its prompt is taken to
be at an empty line (`termJustFocused`, set on every focus event, since two
terminals share a class).

**Typing assists.** Capitals and double-space full stops decide from
`typedTail`, everything Ragtop typed in the field (up to 400 characters),
kept in `writeKeys` with `typedFromStart`, whether it reaches back to the
start of the field. A field's focus (the bridge's `show`) starts it; an
arrow, Tab, a shortcut, a held BackSpace, another keyboard or another window
make it unknown, and unknown never capitalises. Found on the Yoga, each a
bug first: the last four characters were not enough, since BackSpace
uncovers what is before them; the window's focus event, arriving just after
the field's, undid the fresh start, and so did the hide fcitx5 sends as
focus settles, so neither counts within half a second of a `show`; a space
straight after punctuation Ragtop already spaced is swallowed; and the
keyboard latches Shift with `Qt.callLater`, after the key that made the
capital due, since that key's own `afterKey` lets go of a latched Shift.
Off in a terminal: a list of classes, plus whatever `omarchy-default-terminal`
names.

**The word just finished.** A word typed and spaced, taken from the strip,
or swiped is kept as `finished`, with what followed it, and a second without
typing offers its forms in the strip (a swipe's runners-up first); a tap
swaps it in place, keeping the space. Anything typed lets it go.

**Word forms.** A hold on a word in the strip sends `forms <word>`, and the
answer opens a card below the strip. The forms come from rules, not from a
list of every form: English's inflections run both ways, sum to summed and
summed back to sum, and the result is kept only where the word list has it,
so a rule may make words nobody writes and nothing comes of them. Three
guards keep the families clean: -er and -est count only as a pair, which an
adjective has (summer is not more sum); a word comes from its commonest root
(tried from try, not tri); and beside an irregular family, from a table of
about 150, a rule-made form far rarer than the root is dropped (childs). The
rules and table are about 6 KB, and other languages are expected at 10 to 25
KB each, French's conjugations the largest.

**What turns them off.** Word suggestions require a supported layout
language and an installed word list, unless `all` selects English on any
layout. The setting is `predictions=off|layout|all`. Legacy `on` and
`english` values are read as `layout`, and `predictions-on` remembers which
mode a toggle restores. A composing CJK engine, a sensitive or unidentified
field, and Typing Memory set to Nothing disable word prediction. At a
recognized terminal prompt, terminal completions take its place. Swipe is
only active with word suggestions (`swipeActive` requires `predicting`),
and its own setting survives them being off.

## The overlay clones

Omarchy's full screen overlays take keyboard focus exclusively. Hyprland
routes every touch to a layer surface with exclusive focus before hit
testing anything above it, so with a stock overlay a tap on the on-screen
keyboard lands on the overlay and closes it.

`overlay-clones.sh` supports six clones. The menu and three pickers use
on-demand focus and respect reserved space while the Keyboard setting enables
the desktop keyboard. The focus approach comes from Gimbal (MIT).

The polkit prompt keeps exclusive focus. Like the lock screen, it embeds
`LockKeyboard.qml` inside its own surface. A small adapter edits only the
polkit password field and calls its original submission handler, guarded by
whether the prompt is still requesting input. No password tap goes through
Wayland's virtual keyboard or the desktop suggestion helpers. The desktop
service tracks polkit's namespace independently of cooperative overlays,
hides its own keyboard and blocks outgoing input while the prompt is open.
Revision 7 migrates unedited older clones through the normal sync path.

A clone stops receiving Omarchy's updates, so `sync` re-clones and re-patches
any whose built-in has changed, and `install` registers it as an Omarchy
post-update hook.

Omarchy has no removal hook, and its Remove deletes a marketplace checkout
outright, but the clones are plugins of their own and outlive it. So while
any overlay is on, `install_hook` keeps a copy of `overlay-clones.sh`,
`overlay-publish.py` and the catalogs in `~/.local/share/ragtop/keeper`, and
`overlay-clones.sh orphaned` runs from there once `sclemance.ragtop` is gone.
Three things trigger it: the service's `Component.onDestruction`, through
`systemd-run` and waiting up to ten seconds for the folder to go; a
`post-boot` hook; and the `post-update` hook. It removes only clones that
`clone_is_ours`, through the same `apply_selection` as Setup, and then the
hooks and the copy. Startup sync rewrites the hooks and refreshes the copy,
so an existing install picks this up without a reinstall. Keeper refresh
stages a complete replacement, then uses the same atomic directory exchange
as clone publication. Interruption leaves a complete old or new helper at
the hooks' path. The copy is `go=` throughout, and all three triggers run
it only if `keeper_ok` passes: the script, `keeper/` and `ragtop/` are not
symlinks, and those and the data folder above them are owned by the user and
not group- or other-writable. Otherwise another account could change what
runs as the user. The hooks get `keeper_ok_fn` from `overlay-clones.sh`;
`Service.qml` carries the same function in `keeperCheck`. The polkit and
lock clones keep their authentication capability because Omarchy stamps a
clone with its source's capabilities via `clonedFrom`.

Omarchy has written the overlays two ways. On 4.0.4 each is a `PanelWindow`
in its entry file. At `7cc6a55` the menu and the three pickers are instances
of `OverlayWindow`, a component in `qs.Ui`. Either way the surface maps when
the overlay opens and unmaps when it closes, which is what the service's
`openlayer` and `closelayer` handling goes by. The patcher tells the two
apart by the entry file and refuses anything that is neither.

For the second kind the clone gets `RagtopOverlayWindow.qml`, a copy of the
shared component with the patch in it, and the entry file is changed only to
name that type and pass it tablet mode. `.ragtop-base` gains a third line,
the hash of the `OverlayWindow.qml` the copy was made from. That hash is
what makes the copy part of the clone: `sync` compares it with Omarchy's
file, and a clone only counts as Ragtop's own if taking the patch back out
of the copy leaves exactly the file that was hashed.

The copy differs from the per-window patch in two ways:

- **Focus.** Hyprland gives an on-demand layer the keyboard when it maps and
  not when an already mapped one starts asking, and the image picker maps
  before its images have loaded and only then asks. So in tablet mode the
  copy asks exclusively for 75 ms each time it starts wanting the keyboard,
  then drops to on demand, as Omarchy's `KeyboardPanel` does.
- **Being seen.** `OverlayWindow` keeps its content transparent until the
  surface is the size of the whole screen and has the screen's scale. Out of
  reserved space the surface is never that size, so in tablet mode the copy
  waits for the scale alone. Without this the overlay would open invisible.

The copy adds an `onBackingWindowVisibleChanged` handler, so a source that
already has one is refused rather than copied into a window with two.

**The lock screen is different.** A session lock hides every other surface,
the keyboard included, so there is no way to put Ragtop's keyboard over it.
The lock clone instead loads `LockKeyboard.qml` directly. That is why there
is a second keyboard implementation rather than a shared one: it runs inside
the lock screen's own QML, not in the shell.

That duplication is a real cost. `LockKeyboard.qml` carries its own copy of
the key drawing, and a change to how keys look has to be made twice. When
the two drifted, the lock screen quietly kept the old behaviour.

## Settings, themes and the CLI

Settings are flat `key=value` lines in `~/.config/ragtop/settings.conf`.
The service reads the file and the `ragtop` CLI writes it.

A theme is a directory under `themes/` holding a `ragtop.toml`. Applying one
is a whitelist copy, not a merge: the CLI validates each key against a table
of allowed values, writes what survives, and **clears every look key the
theme did not name**. A theme is a whole look rather than a patch, so
switching themes cannot leave part of the last one behind.

The Python reader inside `ragtop` validates theme fields before writing
them. `Service.qml` checks the saved settings again when constructing the
desktop theme. Those two sets of allowed values must agree.

The CLI drops unknown keys silently and on purpose, so a value the CLI has
not been taught never reaches QML and the keyboard renders the fallback with
no error anywhere explaining why. A new desktop theme field has to
be added to both readers. The CLI derives the keys an apply clears from its
validation tables, plus `corners`.

`LockKeyboard.qml` does not read desktop theme fields. It uses the flat
Omarchy appearance in lock colours and independently validates only the
user's `sizeNudge` from the runtime style file.

The CLI also carries `ragtop diagnostics`, which gathers what a bug report
needs and deliberately leaves out home directory paths, the host name and
the user name, since it is meant to be pasted into a public issue.

## Background processes

The persistent background workers include:

- `keyboard-helper.py`
- `fcitx-osk-bridge.py`
- `tablet-switch.py`
- `monitor-sensor`
- `predictor.py`
- `terminal-helper.py`

The key sender, focus bridge and switch watcher share a retry policy:
backoff of 3s, 15s, 60s, 5m, a run of ten
seconds counts as good and resets the count, and the user is told once at
the second consecutive failure rather than every time. The sensor has its
own longer backoff for the reason above. Prediction and terminal workers
have their own demand and retry handling. See Completion scheduling below.

`ragtop health` exists because of this. It returns the state of each of
them, and it is the only honest answer to "is it working".

## IPC

`IpcHandler` with target `ragtop`, reachable as
`omarchy-shell ragtop <function>`. Every function takes **no arguments**, so
nothing on the socket can be handed a value to act on:

```
showKeyboard  hideKeyboard  toggleKeyboard  keyboardVisible
openControls  toggleControls  growKeyboard  shrinkKeyboard
cycleRotation  rotationState  cycleKeyboardMode  keyboardModeState
startTour  openSetup  openOverlays  closeSetup  health
keyboardState  pickerState  touchTraceOn  touchTraceOff  touchTraceLog
```

These functions change UI state or return diagnostics. None sends a key.
Test touch handling through the isolated Qt harness or a real touch on the
keyboard. Do not expose key injection through the IPC interface.

## Dependencies

`install.sh` refuses to run without `omarchy`, `omarchy-shell`, `hyprctl`
and `gdbus`, since there is no Ragtop without Omarchy 4 and Hyprland. It
then checks three packages and names the packages rather than the commands,
because "monitor-sensor is missing" is not something anybody can act on:

| Package | For |
| --- | --- |
| `iio-sensor-proxy` | `monitor-sensor`, which is rotation |
| `python-gobject` | the fcitx5 bridge's D-Bus |
| `git` | cloning the overlays |

Not checked, because they come with the system it needs anyway:

- `xkbcli-compile-keymap` and `xkbcli-how-to-type`, taken from
  `/usr/lib/xkbcommon` by path rather than from `PATH`.
- fcitx5 under waylandim, for raising the keyboard on focus. Ragtop works
  without it, minus auto-show.

Rotation, auto-show and the fold switch each degrade on their own. A missing
piece disables that feature and reports itself in `health`, rather than
stopping the rest.

## Tests

```
tests/run                    # everything
tests/run overlay-clones     # one file: tests/overlay-clones-test.sh
```

Needs `bash`, `python3`, `jq` and `quickshell`. The tests cover overlay
clones, keyboard input and rendering contracts, prediction, settings,
installation and cleanup. Some integration tests need additional packages
and report a skip when those are missing.

Nothing in them touches the machine they run on. Each test gets a throwaway
`HOME` and `XDG_RUNTIME_DIR` and an environment built from nothing, so there
is no `WAYLAND_DISPLAY` or Hyprland socket to find. `omarchy plugin clone`
and `remove` are stood in for by `tests/stub-bin/omarchy`, which does to the
filesystem what the real ones do and leaves out the running shell.

| File | What it runs |
| --- | --- |
| `overlay-clones-test.sh` | The real `overlay-clones.sh` against four Omarchy trees in `tests/fixtures`: 4.0.4, `7cc6a55`, 4.5.0-rc1 and 4.5.0. Install, status, sync, remove, edited clones, failed patches, upgrades and shapes it must refuse. |
| `input-methods-test.sh` | The real bridge and the helper's fcitx route against a private fcitx5 with Mozc, Pinyin and Hangul, on a bus of its own: 日本語, 你好 and 한글 typed and chosen, shortcuts kept off the route. Skipped where the engines are not installed. |
| `predictor-test.sh` | `predictor.py` against a made-up list in wordfreq's format: ranking, capitals, corrections by neighbouring keys, and swipes drawn through QWERTY with a fixed miss at every key. |
| `suggestion-strip-test.sh` | `SuggestionStrip.qml` loaded offscreen: which item a touch means, at the arrows and scrolled. |
| `overlay-window-test.sh` | The window the patcher generates for a clone, from `7cc6a55`, 4.5.0-rc1 and 4.5.0, loaded by quickshell offscreen: what it asks for closed and open, in laptop and tablet mode, and when it lets its content be seen. |
| `keyboard-visibility-test.sh` | Actual Qt touches and repeat timers offscreen: held Left and Delete cancel after fading, stay stopped while hidden, and accept a fresh tap after reopening. |
| `tablet-switch-test.sh` | Shared device fixtures run through the Python setup selector and the extracted QML service selector, including the HP/Intel ordering and combined-device fallback. |

The QML tests stop where the compositor starts. A `PanelWindow` cannot exist
without one, so the generated window is loaded with `PanelWindow`, the
`WlrLayershell` attached object and the `Hyprland` singleton swapped for
stand-ins that only record what they are told
(`tests/qml/FakePanelWindow.qml`). They prove what a clone asks
Hyprland for. Where focus then goes, and what a touch then hits, still has
to be tried by hand on a tablet.

The fixtures are Omarchy's own files, unmodified, under its MIT licence
(`tests/fixtures/LICENSE.omarchy`). `emojis.json` is left out for its size;
the patcher only ever hashes it. When Omarchy changes an overlay, add the new
tree beside the others rather than replacing one: the old shapes are still
on people's machines. The one exception so far is the tree from `81145eb`,
whose shared window stayed mapped between opens. Omarchy dropped that design
ten days later (#14458) and no release ever carried it, so its fixture and
the code for it are gone.

## Benchmarks

`bench/bench.py` measures prediction speed and quality per language and per
word list, on held-out text (a Project Gutenberg novel per language), so a
change of data or engine is decided by numbers rather than by feel.
`bench/bench.py fetch` puts its data in `~/.cache/ragtop-bench`, outside the
repository, since none of it is ours to commit; `compare <lang> small large`
prints a table. It reports load time and memory, coverage, keystrokes saved,
correction top-1/top-3, swipe top-1/top-3 on wobbled synthetic paths, and
latency medians and 95th percentiles for each. Random choices are seeded.

What it has settled so far (2026-10-24):

- **wordfreq's large lists are not worth it.** Ten times the words gave
  under one point more keystrokes saved, made swipe less accurate (82 → 78%
  first in English, 70 → 55% in French) and everything about ten times
  slower, with 115 MB of memory. Ragtop stays on the small lists.
- **Speed.** Folding and counting accents for the same words on every
  keystroke was nine tenths of a suggestion's cost; they are worked out once
  per list (`Predictor.folds`), for list words only, never typed text.
  Swipe decoding scores candidates on a cheap floor first (frequency, ends,
  length) and stops before shaping words that cannot make the shortlist,
  which gives identical answers (checked on 1,000 swipes). The 95th
  percentile went from 62 to 6 ms a keystroke and from 258 to 72 ms a swipe
  in English, and from 95 to 6 ms and 429 to 77 ms in French, for about
  100 ms more at load and 5 MB more memory.
- **Swipe is judged on words as they are written.** Picking distinct words
  evenly, the first measure, made French look like 70% right first and
  English 82%, but that is mostly rare words; as written, it was 88% and
  94%. Read the other way, weighing frequency less looked like a win. Both
  are reported now, the written one first.
- **Swipe weights were tuned** (2026-10-26) on held-out words, both
  languages, three amounts of wobble: shape 1 → 1.5, frequency 1/300 →
  1/400, length 0.15 → 0.1, ends 0.5 → 0.75. French as written 88 → 91%
  first (99% in the first three), rare words 69 → 76%; English 94 → 96%,
  rare 76 → 83%. The tuner wanted shape at 3; that was left alone because
  the paths are simulated and smoother than a finger. The 95th percentile
  of a swipe rose to about 95 ms, since a lighter frequency term makes the
  floor in decode prune less. What remains in French is mostly words the
  path cannot tell apart, commencé and commence, which needs context.

**The next word** is a bigram model with backoff, no AI: `bench/pairs.py`
counts which words follow which in Tatoeba's sentences (nine tenths for
measuring, all for release), keeps each word's 32 commonest followers seen
twice or more, leaves out names Tatoeba overuses (capitalised mid-sentence
80% of the time and ten times commoner there than in wordfreq: Tom, Mary),
and lists the words always written with a capital (I, Paris), all read from
the data rather than written per language. The predictor holds the word
before ("after"), answers next words, and ranks completions by the share of
that word's followers each one is, in centibels, or by its own frequency 40
centibels worse (CONTEXT_BACKOFF; 0 to 100 measured within 0.2%). Measured on
held-out sentences: keystrokes saved 24 → 37% English, 24 → 36% French; on a
nineteenth-century novel 23 → 30% and 21 → 27%. The service reads the word
before off the typed record (contextNow), so tapped, swiped and taken words
all count. Swipe decoding takes the word before too (Swipes.decode,
before): its frequency term is the same context-aware commonness, so the
floor that prunes candidates stays exact. Measured with every word of
held-out sentences swiped in order (bench/pairs.py, measure_swipe): right
first 94.8 → 95.8% English and 93.1 → 93.8% French at typical wobble, 89.4 →
91.6% and 87.6 → 89.9% sloppy, about a fifth fewer wrong swipes; mostly words
the path cannot tell apart, to and too. A heavier frequency weight did worse
with context or without (1/300, 1/220), so it stays 1/400.

Data layout: `words/en/` is in the repository (wordfreq's list, unmodified,
and the English pairs, about 0.8 MB together) so English needs nothing
fetched; other languages are assets of the `data-v1` release, pinned by hash
in the CLI's `words_table`. The predictor reads a language's files from the
downloads folder first, then `words/`. Pairs builds are reproducible (sorted
keys, gzip with no timestamp); words/NOTICE.md records the Tatoeba export
each was built from.

Hunspell is used when a dictionary is installed, never required
(predictor.py, Spelling dictionaries), through libhunspell by ctypes. Its
validity check answers joins in any language (storeroom yes, alot no) at
about 4 µs; its stemmer gives languages without rules of their own their
word forms, from a stem index of the list's words built in a background
thread with a Hunspell handle of its own (handles are not thread-safe),
closed when done, and cached in `~/.cache/ragtop/stems` keyed on the list
and dictionary. Costs measured: 5 MB and 14 ms to open English's, 11 MB and
39 ms for French's, 1.5 s once to build French's index and 17 ms to read it
back. The English dictionary is too shallow for forms (summed and went are
entries of their own), so English keeps its rules. Completions are not
filtered by it: it rejects lower-case names and newer words the list rightly
has. `RAGTOP_DICTIONARY_DIRS` replaces the search path, empty for none,
which the tests use.

## Tracing touches

`ragtop touch-trace on` keeps the keyboard's last minute of touches in
memory: when, where, what each came to (a kind of key, never the
character), stalls of the shell's thread over 100 ms, and every change in
reserved space. `sudo bench/touch-trace.py` records what the touchscreen
itself reports, from the kernel, and `ragtop touch-trace compare` lays the
two together. It settled two things (2026-10-26). Touches reach Ragtop
within a couple of milliseconds; a "missed" press was the keyboard's frames
being held while the windows above resized, which a strip appearing or
going mid-swipe caused. So the reserved space (Keyboard.qml, reservedHeight)
changes only between touches, and is given back only after a second with
none. And a held finger means a card or a swipe and nothing else, so drift
cancels nothing, and a card left across the letters hands over to a swipe
unless the finger is heading for the card (cardToSwipe, headingFor).

## What shaped the design

Five things that came out of building it, worth holding on to.

**State changes with no event to notice it by.** The keyboard's exclusive
zone relayouts every window and Hyprland says nothing. Screen rotation moves
everything. Several dispatches change geometry silently too: measured on the
event socket, `window.swap` emits no `movewindow` and no `resizewindow`, and
`layout("togglesplit")` emits nothing at all.

The rule that comes out of it: **an action that moves something says so
itself**, rather than waiting for an event that may not come. Where an action
seemed to work, it was usually relying on a side effect.

To find out whether a dispatch is silent, watch `.socket2.sock` through it:

```
socat -U - "UNIX-CONNECT:$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock"
```

Filter for `movewindow` and `resizewindow`. Ignore `windowtitle` and
`activewindow`, which any terminal generates constantly on its own.

Anything reading geometry needs a settle pass, not a single read.

**One rule, one place.** Where a rule was written twice it drifted, and the
drift was always invisible until something specific broke. Three theme
whitelists had to agree
and two of them knew about a new value. A settings key added beside a table
instead of into it was never cleared. Prefer one function both callers use
over two that happen to match today.

**Touches go by the slot, not by what is drawn.** A key's touch area is its
rectangle whatever shape the theme draws in it, so a shape can never make a
key harder to hit.

**Validate before dispatching.** Whatever is interpolated into Lua is
checked first, every time.

**Measure it.** Sign conventions, whether a dispatcher accepts a floating
window, how long a hung D-Bus call takes to recover. Several assumptions in
this file were wrong the first time and were only settled by running the
thing and reading the numbers.

### Completion scheduling

Ordinary word completion and terminal completion each allow one request in
flight and one latest pending request. Intermediate prefixes are replaced
before computation. Word replies are checked against field, language, word
and preceding context; context commands remain ordered before completions.

Terminal completion runs in a separate, lazy process, first started when the
visible keyboard needs suggestions at a known, non-sensitive terminal prompt
with full typing memory. The worker announces readiness before Service sends a request.
Its JSON replies echo an opaque request id. Command names arrive before manual
descriptions, which are read asynchronously with a five-second timeout and an
8 MiB output bound. A later description update is accepted only for the current
request. PATH and directory scans can delay terminal results but cannot occupy
the word/swipe predictor.

Field changes, unknown focus, leaving the prompt and keyboard hiding clear
pending and retained request text, but preserve the worker's command index and
manual descriptions. An outstanding request keeps only its id until acknowledged,
so focus churn cannot queue additional lookups behind it. A reset message drops
the worker's pending description update without discarding command metadata.
An already executing filesystem lookup finishes before the worker reads that reset;
its obsolete reply cannot display. No new typed-text persistence or diagnostics
are introduced.

Disabling suggestions, reducing typing memory below Full, entering a secret field
or making the keyboard unavailable stops the worker and discards its cache. Its
metadata subprocess is reaped on EOF or SIGTERM. A crash retries for a visible,
eligible prompt; otherwise the next eligible request starts it again. A delayed
retry never stops a worker that is already running. The legacy predictor `term`
command remains for direct protocol clients and parser regression tests; Service
uses only the isolated worker. Empty prompts produce no suggestions in either path.
