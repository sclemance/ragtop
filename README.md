<h1 align="center">
  <img src="preview.png" width="100%" alt="Ragtop: Made for Convertibles. Great for Tablets. Built for Omarchy. Glass keyboard in the 75% layout.">
</h1>

Fold the screen back, like a
[ragtop's](https://en.wikipedia.org/wiki/Convertible) roof, or take the keyboard off, which
the hardware reports the same way, and Ragtop switches your
[Omarchy 4](https://github.com/omacom/omarchy) desktop into a touch-friendly
mode: the screen rotates with the device, an on-screen keyboard themed like
the rest of Omarchy is one tap away, in a phone layout or a real one, and the
things that normally need a keyboard shortcut or a mouse work by touch. The
Omarchy menu can be typed into. Put it back and everything returns to normal.

> [!TIP]
> **Ragtop is in beta, and your machine is the test.** Install it, fold the
> screen back and enjoy it, then tell us how it went, whether it worked or
> not. Our own touchscreen testing covers two machines. Community hardware
> reports are listed below, and every report counts.
>
> **[What we'd most like to hear](#tested-hardware-feedback-wanted)** &middot;
> **[Send a hardware report](https://github.com/sclemance/ragtop/issues/new?template=hardware-report.yml)** &middot;
> **[Report a bug or share an idea](https://github.com/sclemance/ragtop/issues/new/choose)**

## Quick start

```bash
omarchy pkg add iio-sensor-proxy
omarchy plugin add https://github.com/sclemance/ragtop.git --enable
```

Setup opens in the shell by itself. Follow it, then fold the screen back or
take the keyboard off. The rest of this page is the detail:
[Install](#install) covers the options and the terminal installer.

Two more documents sit beside this one. **[THEMING.md](THEMING.md)** is every
field a keyboard theme may set. **[ARCHITECTURE.md](ARCHITECTURE.md)** is how
Ragtop works underneath: the layer surfaces, the hardware it reads, and how
it types.

**Jump to:** [Quick start](#quick-start) &middot; [How it looks](#how-it-looks) &middot;
[Will it work on mine?](#which-tablets) &middot; [Features](#features) &middot;
[Install](#install) &middot; [The keyboard](#the-keyboard) &middot;
[Settings](#settings) &middot;
[Troubleshooting](#troubleshooting) &middot;
[Feedback](#tested-hardware-feedback-wanted)

## How it looks

The keyboard takes its colours from your Omarchy theme and its letters from
your Hyprland layout, so it matches whatever you already run. The look is
yours to change (see [Themes](#themes)).

| | | |
| --- | --- | --- |
| ![Soft theme on Everforest, a 60% board](screenshots/soft-everforest.webp) | ![Typewriter theme on Catppuccin Latte, a 75% board](screenshots/typewriter-catppuccin-latte.webp) | ![Spaceship theme on Osaka Jade, a tenkeyless board](screenshots/spaceship-osaka-jade-tkl.webp) |
| **Soft** on Everforest, 60% | **Typewriter** on Catppuccin Latte, 75% | **Spaceship** on Osaka Jade, tenkeyless |

**A Ragtop theme sets the shape of a key and your Omarchy theme sets its
colour**, which is why any Ragtop theme looks right on any Omarchy one. **It
is not one keyboard** either: Ragtop draws whichever board the screen can
carry, from a tenkeyless down to the phone style, and changes its mind when
the screen turns. More of it further down, beside what it shows:
[the boards](#which-board), [themes](#themes),
[accents](#what-every-board-has), [the pickers](#the-theme-and-background-pickers)
and [the lock screen](#the-lock-screen).

## Which tablets?

A convertible is a convertible whether its keyboard folds away or comes off.
Both report the same thing, a kernel tablet-mode switch, and Ragtop follows
either without knowing which it is looking at. Our own touchscreen testing
covers a hinge that folds and a slate that detaches.

| Kind | How it goes | |
| --- | --- | --- |
| **Convertible, hinged**, the screen folds back (Lenovo Yoga, HP x360, Dell 2-in-1) | Folding it past the point of no return flips the switch, and Ragtop follows. | Tested: Lenovo 300w Yoga Gen 4 |
| **Convertible, detachable**, the keyboard comes off (Surface-style, ThinkPad X12) | Detaching flips the same switch, so it behaves exactly as a hinge does. Ragtop keeps looking while no switch is there, so attaching a keyboard later is picked up too. | Tested: Surface Book 2 |
| **Slate**, no keyboard at all | Nothing to switch, and nothing needed: set **Tablet Mode › Always On** once and Ragtop stays in tablet mode for good. Setup saying it found no switch is the right answer here, not a fault. | Untested: reports welcome |

The only thing any of this decides is *how Ragtop learns it is in tablet
mode*. Everything after that, rotation, the keyboard, the handle, the
overlays and the lock screen, follows the same rules on all three. Each
feature still needs the hardware and packages listed below.

### What it costs to have less

Nothing here is all-or-nothing. Each missing piece takes away exactly one
thing:

| Missing | What stops | What still works |
| --- | --- | --- |
| A tablet-mode switch, or read access to one | Tablet mode switching by itself | Everything, once **Tablet Mode › Always On** is set: the keyboard, rotation, the handle, the overlays |
| An accelerometer, or `iio-sensor-proxy` | The screen following the device, and with no accelerometer the bar's rotation button goes with it. Set rotation to Locked and turn it a quarter turn at a time from the controls panel instead, which is Hyprland and needs no sensor | The keyboard, the handle, tablet mode, the overlays |
| `python-gobject` or fcitx5 | The keyboard coming up on its own at a text field | Bringing it up from the handle, and everything else |
| A touchscreen | Touch, obviously, but the keys, the handle and the panels all take a mouse | Rotation and tablet-mode switching, which is most of what a non-touch convertible wants |

A plain laptop with none of the above is not a failure case either. The
keyboard mode button stays in the bar, and rotation controls depend on the
sensor. With the default Follow Sensor setting, the keyboard reserves no
space until tablet mode turns on. Always On can enable it without a switch.

## Features

- **Follows the hardware.** Ragtop reads the tablet-mode switch, so tablet
  features appear when you fold the screen back, or when you take the
  keyboard off, which a detachable reports the same way. The switch is
  auto-detected whichever driver provides it.
- **Auto-rotation with a lock.** Screen and touch input rotate with the device
  (via `iio-sensor-proxy`). A bar button cycles Automatic, Locked and
  Unlocked, the choice is remembered, and while it is Locked there are two
  buttons to turn the screen a quarter turn by hand.
- **An on-screen keyboard that fits Omarchy.** Drawn by the Omarchy shell in
  your theme's colours and font, and restyled the moment you switch themes. No
  panel behind it: the keys sit on your wallpaper, as Omarchy's own windows
  do.
- **Four boards, and it picks one.** Mobile is the phone style, three letter
  rows with the symbols behind `?123`. 60%, 75% and 80% are the real thing,
  with every symbol where your fingers already know it is, a function row and
  a nav cluster on the larger two, and an **Fn** layer on the 60% that reaches
  what it has no room for. Automatic draws the widest board the screen can
  carry and changes its mind when you turn it, so folding into portrait steps
  down a board instead of shrinking the keys. Pick one by name and it is kept.
  See [Which board](#which-board).
- **The keys a desktop needs.** Esc, Tab, Ctrl, Alt, Super, the arrows and
  the function keys, in their own places on a real board and on a slim extra
  row on the mobile one. Modifiers are one-shot: tap Ctrl, then C, for Ctrl+C,
  and tap one twice to lock it on. Your Hyprland SUPER shortcuts work from it:
  tap Super, then Return, to open a terminal.
- **Your layout, any character.** The letter keys and the symbol pages follow
  your active Hyprland layout (QWERTZ, AZERTY, Cyrillic, Dvorak…), accents
  are a long press away, and characters your layout can't type (é on a US
  layout, emoji) still arrive.
- **Settings one hold away.** Hold the Super key, next to the space bar, and
  Ragtop's controls come up over the keyboard: the theme, which board, key
  size, rotation, and which monitor Ragtop lives on where you have more than
  one. The keyboard stays drawn underneath, so you see what you changed.
- **Type into Omarchy's overlays by touch, if you want to.** The Omarchy menu,
  emoji picker, clipboard picker and polkit password prompt normally close when
  you tap the on-screen keyboard. Ragtop can fix that whenever its keyboard is enabled, bring
  the keyboard up with them, and keep them clear of it. It's off until you turn
  it on, one overlay at a time (see [Omarchy's overlays](#omarchys-overlays)).
- **Unlock without putting it back together, if you want to.** The lock screen
  hides every other window, the on-screen keyboard included, so Ragtop can
  give it a keyboard of its own in tablet mode. Also off until you turn it on.
- **Settings in the Omarchy menu,** under Setup › Tablet.

## Requirements

Only one thing is actually required: **Omarchy 4** (Hyprland 0.56+, the
Omarchy shell). Everything else buys a piece of Ragtop, and Ragtop runs
without any of it. It just does less, and the setup steps say which less.

| For | You need | Without it |
| --- | --- | --- |
| Rotation following the device | `iio-sensor-proxy` (official repositories), and an accelerometer | The screen stays where it is until you turn it by hand from the controls panel |
| The keyboard coming up on text fields | `python-gobject`, and fcitx5 (which Omarchy ships) | Bring it up yourself with the handle |
| **Automatic** tablet mode | A kernel driver that reports a tablet-mode switch (`lenovo-ymc`, `intel-vbtn`, `intel-hid`, `asus-wmi`, `hp-wmi`, `thinkpad_acpi`…), and read access to it | Set **Tablet Mode › Always On** and Ragtop stays in tablet mode, which is the right answer on a slate anyway |
| Touch typing in Omarchy's overlays | `git`, to copy them | They behave as they ship |

Read access to the switch is a udev rule the setup offers to install, with
your password, through Omarchy's own prompt (see
[Tablet-mode detection](#tablet-mode-detection)). It is worth having on a
convertible and pointless on a slate.

## Tested hardware, feedback wanted

Our own touchscreen testing has covered these devices. These are historical
results, not a claim that every release or feature has been retested on both:

| Device | Shape | Status |
| --- | --- | --- |
| Lenovo 300w Yoga Gen 4 | Convertible | Works. Folding switches modes, rotation follows the device |
| Microsoft Surface Book 2 | Detachable | Tablet mode and rotation work: **detaching the slate turns the keyboard on exactly as folding a hinge does**, reattaching turns it off, and rotation is correct. Touch typing works once the linux-surface kernel is installed. See below |

Community reports add the **HP EliteBook x360 1030 G8**. Hristov reported a
blank landscape keyboard and selection of the wrong tablet switch, and
contributed [PR #4](https://github.com/sclemance/ragtop/pull/4) and
[PR #5](https://github.com/sclemance/ragtop/pull/5). Both are included in
0.49.1, with a separate correction to cancel held input after fading. We do
not have an HP tablet, so confirmation of the combined release on that
hardware is still welcome. The contributor's switch testing also included
a separate watcher-startup change that is not part of those PRs.

Nothing in Ragtop is written for these models: the tablet-mode switch is
auto-detected, and rotation comes from the standard accelerometer stack.

**On our Surface Book 2, touch required linux-surface.** Touch typing worked
after installing the
[linux-surface](https://github.com/linux-surface/linux-surface) kernel and
firmware. The stock kernel on that test setup supported detaching and
rotation but did not provide a working touchscreen. Other Surface models
and kernel versions can differ.
Worth knowing before you conclude the plugin is broken: check whether a touch
device exists at all with `hyprctl devices | grep -i touch`. **If you have a
machine we haven't listed, please try it and open an issue**, whether it works
or not. Hardware coverage is still limited. There is a [hardware report
form](https://github.com/sclemance/ragtop/issues/new?template=hardware-report.yml)
that asks for exactly this.

What is most useful to hear about, roughly in order:

1. **Tablet mode.** Does folding or detaching turn it on, and does undoing
   that turn it off? Include what setup printed under "Looking for a
   tablet-mode switch", and say so if it found none, because a machine with
   no switch is a useful data point too.
2. **Rotation.** Does the screen follow the device, the right way round, and
   do taps land where things are drawn? Getting the picture right but the
   touch rotated is a distinct and interesting failure.
3. **Everything else, in real use.** The keyboard coming up on a text field,
   SUPER shortcuts from it, the handle, the window shortcuts, the lock
   screen, the overlays if you turned any on. Tell us what you were doing,
   not only what broke.

Plus your device model, and anything that didn't work along with what you
expected instead.

Reports for detachables (tablets with a keyboard cover) are especially
welcome, since some signal the keyboard being detached differently.

## Install

```bash
omarchy plugin add https://github.com/sclemance/ragtop.git --enable
```

That is the whole of it: Ragtop notices it hasn't been set up and opens its
setup in the shell, which is where the rest happens.

The keyboard itself needs nothing more. Rotation needs `iio-sensor-proxy`,
which comes from Arch's own repositories, and Ragtop can't install it for
you. The setup names it, and this is the line:

```bash
omarchy pkg add iio-sensor-proxy
```

If you'd rather do it in a terminal, or you're working on a checkout of your
own, `./install.sh` does the same things and links the checkout into Omarchy's
plugin folder. It takes `--yes`, `--no-restart`, `--overlays` and
`--no-overlays` for unattended runs.

### Setup without a terminal

The first time Ragtop runs on a machine nothing has been set up on, it opens
**setup in the shell** instead: a short series of steps that says what it is
about to touch, checks the packages it needs, offers the switch access rule
through Omarchy's own password prompt, and lets you pick which of Omarchy's
overlays to patch, each with a switch, and one that turns them all on.

It writes exactly what `install.sh` writes, through the same scripts, so a
machine set up either way ends up the same. Re-open it any time from
**Setup › Tablet › Run Setup**, or with `./ragtop setup`. It reflects what is
already on the machine, so you can use it to turn overlays on and off later.

The one thing it cannot do is install packages: it names what is missing, says
what each is for, and hands you the one-line `omarchy pkg add`. If something
Ragtop set up goes missing later, a "Ragtop needs setup" notification says
what, and opens the same steps.

The installer can be re-run safely. Options:

| Option | Effect |
| --- | --- |
| `--no-restart` | Don't restart the Omarchy shell at the end. |
| `--yes` | Don't ask anything, take the offer. Touch typing in Omarchy's overlays is the exception. It replaces part of Omarchy, so it stays off unless you ask for it. |
| `--no-udev` | Leave the switch access rule alone, installing or removing. |
| `--overlays` | Turn touch typing on in all of [Omarchy's overlays](#omarchys-overlays), without asking. |
| `--no-overlays` | Leave it off, without asking. |

### What the installer changes

Ragtop keeps as much as possible inside its own folder, but a few things
have to live elsewhere. The installer:

1. Links the plugin into `~/.config/omarchy/plugins/` and adds it to the bar.
2. Adds Ragtop's settings to the Omarchy menu, as a marked block at the
   top of `~/.config/omarchy/extensions/omarchy-menu.jsonc`.
3. Only if you can't read the tablet-mode switch, and only after asking:
   installs a udev rule, asking for your password through Omarchy's polkit
   prompt (see [Tablet-mode detection](#tablet-mode-detection)). The rule and
   everything that runs as root live in `udev-rule.sh`.
4. Offers, once and answering No by default, to turn on touch typing in all of
   [Omarchy's overlays](#omarchys-overlays), its menu, pickers, password
   prompt and lock screen. Say no and nothing of Omarchy's is replaced, and you
   can turn them on one at a time later.

Each of these is undone by the uninstaller, which removes the overlay clones
whether the installer or the menu turned them on. While running, Ragtop keeps
generated files in `~/.local/state/ragtop` and its settings in
`~/.config/ragtop`.

## Privacy and security

Ragtop types. It does not upload or deliberately log what you type,
and it keeps in memory only as much as **Typing Memory** allows, for only as
long as the field has focus.

| | |
| --- | --- |
| **Keystrokes** | The keyboard sends keys to whatever window has focus, through Wayland's virtual-keyboard protocol, or through fcitx5 while a Chinese, Japanese or Korean engine is on. It writes no log. The key sender remembers which characters it had to look up in your layout, not in what order or how often, and forgets them when a password field is left. |
| **Typing memory** | **Setup › Tablet › Typing Memory**, or `ragtop typing-memory set`. **Full**, the default, keeps the text Ragtop typed into the field that has focus, up to 400 characters, so that deleting words can name them, BackSpace back into a word brings its suggestions back, and the next word is chosen by the one before. **Current Word Only** keeps the word being typed and lets it go once it is finished; a swiped word is held until the next key, so that another of the swipe's guesses can take its place. Suggestions and swipe still work, those three do not. **Nothing** keeps no typed characters at all, so there are no suggestions and no swipe either. In every mode, capitals, double-space full stops and hyphen joins still work. In Current Word Only and Nothing, what came before the word is kept only as the last three kinds of thing typed: a word, the end of a sentence (. ! ?), other punctuation (, ; :), a hyphen, a space, a new line, or any other mark. Never a letter, never which word, and never which mark within a kind. |
| **When it is let go** | In every mode, when focus leaves the field, whether for another field, another window or none, and when a field takes focus, until fcitx5 has said which field it is. Ragtop asks fcitx5 which field has focus after every change it hears of, by the field's own id, so two fields that look alike are still two. When a field first takes focus, nothing is recorded until it is identified. After an ambiguous hide event, Full and Current Word Only may retain input temporarily while confirming whether the same field still has focus, for at most one second. That queue is discarded if focus changed or the check times out; Nothing does not queue typed characters. |
| **Word suggestions and swipe** | Off unless you turn them on. The suggester is a separate Ragtop process. It is asked about the word being typed and, in Full, the word before it. It holds that word before until the next one replaces it or the field is left, and nothing else of what you typed once it has answered. Nothing is learned from what you type: its word lists are the bundled or downloaded ones, never your own writing. |
| **Network** | Ragtop fetches language data only when you choose Add or run `ragtop words install`: the word list and pairs come from its `data-v1` release on GitHub and are checked against fixed SHA-256 hashes. English is bundled. Check for updates, or `ragtop update check`, fetches the repository manifest from GitHub. Choosing to install or update the plugin also uses Omarchy's GitHub download path. These requests do not include what you type. |
| **What it reads** | The selected tablet-switch device. The watcher handles only tablet-mode changes and discards unrelated events if a combined device is selected. The accelerometer, through `iio-sensor-proxy`. Whether the focused window wants text, through fcitx5. Window and layout events, from Hyprland's own socket. |
| **Root** | Normal setup offers one udev rule through Omarchy's polkit prompt, using `udev-rule.sh`. The running keyboard and its helpers are unprivileged. The optional developer tool `sudo bench/touch-trace.py` separately opens the touchscreen device with elevated access, then drops to the invoking user before opening its log. See [Tracing touches](ARCHITECTURE.md#tracing-touches). |
| **Its socket** | `omarchy-shell ragtop <function>` toggles the keyboard, the controls, the size and rotation, and reports what they are doing. Not one of those functions takes an argument, so nothing reaching the socket can be handed a value to act on or a key to send. |
| **Diagnostics** | **Setup › Tablet › Copy Diagnostics** copies versions, hardware and settings. No paths under your home directory, no host name, no user name, and nothing you typed. |
| **The overlay clones** | A clone is Omarchy's own code living in your config, where anything running as you can rewrite it. The password prompt and the lock screen are on that list. They stay off until you choose them in System Overlays and press Apply. See [Omarchy's overlays](#omarchys-overlays). |
| **The lock screen keyboard** | A separate file that shares no code with the desktop keyboard and sends no key events. What it learns about your layout is data, rechecked by its own rules. See [The lock screen](#the-lock-screen). |

What it cannot do anything about is the room. Keys light up when tapped, the
way they do on every on-screen keyboard, so a password typed on a tablet is
readable over a shoulder.

**Password and sensitive fields keep nothing.** An application tells the
input method which of its fields hold passwords, or anything else it marks
sensitive, and fcitx5 passes that on: browsers do, KeePassXC does, and so do
most GTK and Qt applications. In such a field, and in Omarchy's own password
prompt, Ragtop keeps nothing typed, whatever Typing Memory says: no word in
progress, no record of the text for capitals, no swipe, and nothing is
suggested, capitalised or sent to the word suggester. That is the
application's own say, and Ragtop never overrides it. The lock screen's
keyboard is a separate one: it puts what you tap straight into the lock
screen's own password field and sends no keys.

What Ragtop cannot know about is a field that does not say it is a password
or sensitive. GTK, for one, has a "private" hint that asks an input method
not to learn from a field, and does not pass it on under Wayland, so an
application that set it looks like any other field. If an application of
yours has a password field that shows suggestions, that application is not
saying so; `ragtop typing-memory set none` is the way round it.

**What memory can and cannot promise.** What Ragtop lets go it stops holding
on to; it cannot scrub the bytes, which the shell's JavaScript and Python
leave to their own memory management. Keys and text pass through the Omarchy
shell and key sender before reaching the application. When suggestions are
enabled, the relevant word or terminal helper also receives the text needed
for its requests. Typing Memory set to Nothing disables those requests.
Anything that runs inside the Omarchy shell shares its memory, and swap or a
crash report of the shell, can copy whatever is in memory at that moment to
disk. Typing Memory decides how much is there to copy, not whether a program
you have installed can watch you type.

## Using it

Ragtop puts a keyboard button and, when an accelerometer is available, a
rotation button in the bar. The keyboard button stays accessible even when
the keyboard is off:

| Button | Does | There |
| --- | --- | --- |
| Keyboard | Cycles whether there is an on-screen keyboard at all: Follow Sensor, Always On, Always Off. Takes the accent while it is not following the sensor, and the key is struck through while it is off | always |
| Screen rotation | Cycles Auto-rotate, Locked and Unlocked. Takes the accent for anything but Auto-rotate, the arrow is struck through while rotation is held, and it goes urgent only when an accelerometer that exists has stopped answering | unless the machine has no accelerometer |

A slim handle, coloured like the bar, runs along the bottom of the screen in
tablet mode. Tap it to show the keyboard (it shows a wide ^) and tap it again
to hide it (a wide v). It reserves its own space, so windows never sit under
it. With the bar at the bottom, the handle sits just above the bar. While the
handle follows the bar, solid or transparent, whether the keyboard is open
or not: it is part of the screen's frame, as the bar is.

The keyboard also comes up on its own when you tap into a text field, or
switch to a window that takes typing, like a terminal. Ragtop learns about
this from fcitx5, the input method Omarchy already runs, by registering as its
on-screen keyboard while in tablet mode. It doesn't hide the keyboard when you
leave a text field: fcitx5's "hide" also fires on every keystroke from the
on-screen keyboard, so the two can't be told apart. Use the handle.
Apps that don't talk to an input method (some Electron and Chromium apps)
won't bring it up. To turn this off, tap **Setup › Tablet › Auto Keyboard** in
the Omarchy menu.

If you've turned on touch typing for them, the keyboard also comes up on its own
when you open the Omarchy menu or the emoji or clipboard picker, and goes
away when you close it. The polkit password prompt uses an embedded password
keyboard instead, with the prompt retaining exclusive focus.

**Tapping the screen ends the screensaver.** Omarchy's screensaver is a
fullscreen terminal that quits when it reads a key, which a touchscreen never
sends it, so folded up there was no way to dismiss it but to open the laptop
and press a key. Ragtop covers it with a transparent catcher and turns a tap
into that key press. This one isn't limited to tablet mode. A touchscreen is
a touchscreen whichever way the hinge is, and reaching for the screen of an
open laptop should work too. It's specific to Omarchy's own screensaver (the
`org.omarchy.screensaver` window).

## The keyboard

Ragtop's keyboard is drawn by the Omarchy shell, so it follows your theme's
colours and font, and the Transparency setting, without restarting.

### Which board

There is more than one, and they are the boards those names mean.

<p align="center">
  <img src="screenshots/portrait-75-spaceship-osaka-jade.webp" width="260" alt="A 75% board in portrait, Spaceship theme on Osaka Jade">
  &nbsp;
  <img src="screenshots/portrait-mobile-typewriter-gruvbox.webp" width="260" alt="The mobile board in portrait, Typewriter theme on Gruvbox">
  <br>
  <sub>The same screen turned upright: <b>75%</b> with Spaceship on Osaka Jade, and <b>Mobile</b> with Typewriter on Gruvbox</sub>
</p>

**Mobile** is the three letter rows with symbol pages behind a `?123` key,
which is what a phone keyboard is and what Ragtop drew for its whole life
until now.

**60%** is five rows and fifteen units across, every symbol on the board
where your fingers already know it is, and no function row, no nav cluster
and no arrows. An **Fn** key sits where a full board keeps its right Super
and reaches all of it.

**75%** is the compressed one: a function row on top and one more column hard
against the right of the main block, no gap, which is the whole idea. Sixteen
units. Arrows in the bottom row, Del, Home, PgUp, PgDn and End down the right.
It has no room for a Menu key, so the gear key holds it. Right of the space
bar are three keys of one unit, right Alt, **Fn** and the gear, as on a
physical 75%.

The function row on both of these is drawn shorter than a row of letters, the
way the mobile board's extra row is, because it is the same class of key: one
you reach for rather than type on. That is not only tidier. A six row board
is stopped by the height cap long before it runs out of width, so the short
row is what buys the other five their place.

**80%** is a tenkeyless: the function row grouped in fours and the full three
wide nav cluster past a gap, with the arrows in an inverted T below it.
Eighteen and a quarter units, and the only board with room for a Menu key of
its own.

**Automatic**, the default, draws the widest board the screen can carry and
changes its mind when the screen turns. A key may not go below 48 pixels,
which is Material's minimum touch target, and that minimum scales with Key
Size, because Key Size is exactly how big keys need to be for your fingers:
asking for larger keys asks for a simpler board sooner. A board may also not
take more than half the height, so the window underneath keeps the other
half.

Pick one by name and it is taken at its word on height, since asking for it
is asking for the height it needs. It still gives way on width, because a
board too wide for the screen cannot be drawn at all.

Measured on a 1366 by 768 machine, Automatic works out as:

| Key Size | landscape | portrait |
| --- | --- | --- |
| Smaller | 80% | 75%, since 80% wants 787px of width |
| Regular | 80% | 60% |
| Larger | Mobile | Mobile |

Landscape is decided by height and portrait by width, which is worth knowing
when one of them surprises you. At Regular there is width to spare for a
tenkeyless either way round, and in portrait it still falls to the 60%
because 768 pixels will not carry eighteen units of board at that key size.
At Larger nothing with six rows fits the height cap at all, and even the 60%
is over, so both orientations land on the mobile board.

Every row of a real board is built as the fifteen unit main block and then
whatever clusters that form factor puts to the right of it, so the block ends
in the same place on every row and the clusters line up down the edge. If your
layout turns out not to have some key, the block stretches back to fifteen
units by its own ends rather than handing the width to a nav key.

**On all three, digits and punctuation print their shifted character in the corner of the
key**, `!` on the `1`, `+` on the `=`, `<` on the `,` and `:` on the `;`, and
holding the key types it without a trip down to Shift. With Shift on it is
the other way round, and the corner gives the plain one back. Letters keep
their corner for AltGr, since a letter's other level is only its capital.

The 60% board is drawn ANSI shaped whatever your layout. An ISO board's tall
Enter is a keycap shape and nothing on a screen you tap is better for
reproducing it. What an ISO layout does get is its extra key beside the left
Shift, and only where that key reaches something the rest of the board
cannot: measured across layouts, a US or Dvorak one only repeats what `,` `.`
and `\` already type, while German, French, Spanish, Italian and Swedish
reach `<` and `>`, British `\` and `|`, and Russian `|`.

**Esc sits where the tilde key would**, as it does on a real 60%, and holding
it gives you `` ` `` and `~`. A desktop with no Escape is worse off than one
that reaches a backtick by holding.

**The right Alt is AltGr only where your layout has a third level to reach**,
and a plain Alt where it has not, which is what that key is on a US board. It
is the same call the mobile board makes by leaving its AltGr key out
altogether: a key that reaches nothing is worse than no key.

**There is one Super, and an Fn key where the second one would be**, which
is what a 60% does with that key and the reason it can reach anything at all.
A second Super exists so a touch typist can hit one without leaving home
position, and nobody touch types on this. Holding the Super opens Ragtop's
controls, as it does on the mobile board.

**Fn is a layer, and it latches like the other modifiers**: tap it for the
next key, tap it again to lock it on. Holding a physical Fn is easy and
holding one corner of a screen while tapping another is not. While it is on,
the caps change to say what they do, so there is nothing to memorise:

```
        F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12  Del
                          PgUp  Up   PgDn  PrtSc ScrLk Pause
                    Home  Left  Down Right  End   Ins
                                         gear -> Menu
```

PrtSc, ScrLk and Pause are on `P`, `[` and `]` and Insert is on `'`, which is
where a Poker keeps them and the nearest thing a 60% has to a convention.

The arrows are an inverted T rather than a row of four, because a finger aims
by shape even when the key says what it is.

The 75% has an Fn as well, and a much smaller layer, because it already has
its function row and its arrows. It reaches only what that board still lacks,
down the column on the right edge where a physical 75% keeps it:

```
Del -> Ins    Home -> PrtSc    PgUp -> ScrLk    PgDn -> Pause    gear -> Menu
```

**The gear key opens Ragtop's controls on every board**, in the place a full
keyboard keeps its right Super, for the same reason Fn takes that key on the
60%. The context menu is behind it: hold the gear for Menu, or on the 60%
reach it with Fn. A screen has no right click, so Menu is worth having at
all, but the controls are reached for far more often, and Menu does nothing
whatever in a terminal. The 80% has the room to keep a Menu key as
well, and does.

### What every board has

- **An extra row**, on the mobile board, of Esc, Tab, Ctrl, Alt and the arrow
  keys. Held arrows and Backspace repeat. A real board has those keys in
  their own places instead.
- **One-shot modifiers:** tap Ctrl, then C, for Ctrl+C, and the Ctrl turns
  off by itself. Tap a modifier a second time to lock it on until you tap it
  again, however long you take over it. **Shift is the exception on a board
  that has a Caps key**, where it only ever latches: locking is what Caps is
  for, and one keyboard offering two ways to do one thing is one too many.
  Caps capitalises letters and nothing else, as it does on a physical board:
  digits stay digits, shortcuts go out without a Shift on them, and Shift
  under Caps types a small letter.
- **Your layout's letters:** the letter keys follow the active Hyprland
  layout, and the space bar shows its name. **Hold the space bar** to switch
  to another of the layouts you have configured in Hyprland, if you have
  more than one. It is Hyprland's own switch, so everything follows it.
- **AltGr, where your layout has one.** A German q carries `@`, a French a
  carries `æ`, and every cap prints its AltGr character small in the corner
  the way a real keycap does. Tap AltGr and the caps switch to it, the way
  Shift switches them to capitals. The key only appears on a layout that has
  a third level, so a plain US keyboard is not given one that does nothing.
- **Hold a letter for its accents:** e gives é è ê ë, c gives ç, s gives ß.
  Slide onto the one you want and let go. Let go where you started for the
  plain letter, or slide off the popup to take nothing. The letters your own
  layout carries come first. On AZERTY, which keeps é, è, ç and à on its
  number row where the letter rows can't reach them, this is the only way to
  type them.
- **Your layout's symbols:** the two symbol pages carry the same punctuation
  whatever you type in, and pick up what your layout adds on top, § and ° on
  a German keyboard, ¡ and ¿ on a Spanish one, № and ₽ on a Russian one, ₹ on
  an Indian one. Up to four go in the free slots on the pages' third rows. A
  US layout adds nothing, so its pages look exactly as they always did.
- **Hold a letter for the digit and symbol above it:** the letter rows carry
  what the symbol pages draw in the same place, so on a US layout holding r
  gives `4` and `$`, the way the key on your desk prints both. Which symbols a
  letter carries comes from your layout, so holding 4 on the `?123` page gives
  `$` on a US keyboard and `'` and `{` on a French one, where the digit is the
  shifted level and the symbol is the plain one.
- **Hold the period for punctuation:** `,` `?` `!` `:` `;` `"` `'` `-`, with
  your layout's own marks first, ¡ and ¿ on a Spanish keyboard, « » on a
  French one, ، and ؛ on an Arabic one. Punctuation is nearly universal and
  not quite, so the ones that are yours alone come first.
- **Any character** your layout can't type still arrives, and every key types
  what it shows whatever your Hyprland layout is.
- **Super beside the space bar**, carrying Omarchy's own mark, where the key
  every Omarchy binding is written around sits on the keyboard you just folded
  away. **Hold it** for Ragtop's own controls, which come up over the keyboard
  so the keys stay in view while you change them. A small gear in the corner
  of the key says so, the way a cap prints what AltGr types on it. See below.

<p align="center">
  <img src="screenshots/accents-french-ergol.webp" width="640" alt="Holding a letter for its accents on a French Ergo-L layout">
  <br>
  <sub>Holding a letter for its accents. The letters are the active layout's own, here French Ergo-L, which is why the home row is not QWERTY</sub>
</p>

`keyboard-helper.py` sends the keys: it registers a Wayland virtual keyboard
with the same keymap as your physical keyboard, which is also why your SUPER
shortcuts work from it. For keybindings or scripts:

```bash
omarchy-shell ragtop toggleKeyboard    # also showKeyboard, hideKeyboard
```

### The controls

The gear key opens a small panel that sits below Omarchy's bar and holds
what you reach for while actually holding the machine. It is never taller
than half the screen, which is where Automatic stops the keyboard growing, so
the two cannot meet, and anything that does not fit scrolls. The keyboard stays
drawn underneath, so changing the theme or the key size shows you the result
as you do it. Tap anywhere on the keyboard to put it away.

Super is plain Super. It used to open this panel on a hold, while the panel
had no key of its own; the gear key is that key now, and it is lit while the
panel is up.

**Check for updates** is at the top of the panel. Ragtop never checks by
itself: only a tap asks GitHub which version is on Ragtop's main branch,
which is what an update installs. With a newer one, the button becomes
**Update to** it, and opens Omarchy's own updater in a terminal, which shows
the changes, asks, checks the result and rolls back if it fails. A copy of
Ragtop linked in from a working tree, or not on main, says so and offers
nothing: git updates those.

**Take the tour**, beside it, demonstrates the keyboard: the
handle that lowers and raises it, where Super and the gear are, a few themes and boards, holding a letter for its
accents and Space for your layouts, how Shift and the other modifiers stick
and lock, Fn and AltGr, the suggestion strip and its forms, and swipe. Each
step lights one part of the keyboard, dims the rest, and shows it working.
The suggestions demonstration starts empty, then slides and fades its example
words into place; the keys and reserved screen space stay steady.
It shows and never changes anything: the themes and boards are previews that
go away when it ends, suggestions and swipe are shown whether you have them
on or not, and nothing you touch during it types. The first time the
keyboard comes up, a card offers it once; **No thanks** and it is not offered
again, and it stays here for whenever.

It is built from Omarchy's own panel components, so it is one of Omarchy's
popup menus rather than a panel of Ragtop's: square cornered where your
windows are square, rounded where they are rounded, and in the popup palette
rather than in the keyboard's theme. It is also only as tall as its contents
and never wider than the screen, which on a portrait display it used not to
be. It now draws over a notification that was already up when you opened it.
One that arrives while it is open still lands on top, because Omarchy maps
its notification surface when a notification appears and the newer surface
wins.

| Control | What it does |
| --- | --- |
| Theme | Steps through your themes, redrawing the keyboard behind each one |
| Keyboard Layout | Auto-select, Mobile, 60%, 75% or 80%, the same choice as Setup › Tablet › Layout |
| Screen Rotation | Locked, Unlocked, or Auto-rotate, which turns while in tablet mode and holds still in laptop mode. Locked adds **Rotate left** and **Rotate right**, each with a curved arrow showing which way it goes, since with the sensor held off there is nothing to undo a turn by hand. They are Hyprland and not the sensor, so they work on a machine that has no accelerometer at all |
| Keyboard Size | A slider against whatever size the theme asks for, with an **Auto-resize** that asks the screen instead. It reads how many pixels the display has to the millimetre and aims for a key about a centimetre and a half wide, which is a keycap. It is a preference rather than a promise: a board already filling the width cannot grow into it |
| Auto-expand keyboard on text fields | Whether the keyboard comes up by itself |
| Settings | Opens Setup › Tablet for everything else |

Tablet Mode is deliberately not here. Turning it off takes the keyboard away
with it, and the way back would be the menu this panel exists to save you
from. It stays in Setup › Tablet, where you can reach it without a keyboard.
The keyboard's own On / Off / Follow Sensor is not here either, for the same
reason: turning it off would take away the panel you turned it off from. It is
the bar button, which is always there whether or not there is a keyboard.

**Screen rotation** is also in the bar and the button there cycles the same
three states. Rotation follows the sensor whether or not the machine is in
tablet mode, so the screen can start turning while it is still a laptop, which
is why Unlocked and Auto-rotate are different things.

What the button draws is the setting, and one fault. The accent says you have
picked something other than Auto-rotate. A line through the arrow says the
screen is not going to turn. The urgent colour is kept for exactly one thing,
an accelerometer that is there and has stopped answering, which is the only
state on this button worth an alarm and the only one with something to do
about it. Absence is never an alarm.

**On a machine with no accelerometer the button is not there at all.** A
touchscreen with no sensor, a kiosk or a desk panel, can do nothing with two
of the three states, and a button that cycles three where one matters is worse
than no button. Nothing is lost: Locked and the two Rotate buttons stay in the
controls panel, which is where you want them anyway, since you watch the
screen turn as you tap. Ragtop asks `iio-sensor-proxy` whether there is an
accelerometer rather than inferring it from a sensor that never answers, so a
machine that simply has not got one is never told something is broken.

**The keyboard button** sits beside it, also always visible, and cycles
whether there is an on-screen keyboard at all: **Follow Sensor**, which is
tablet mode as before, **Always On**, which offers it in laptop mode too, and
**Always Off**. It takes the accent for anything but Follow Sensor, and the
key is struck through while it is off. Turning it
off restores stock focus in the patched overlays; rotation rules still
follow tablet mode. Always On also enables touch-friendly overlay focus and
the picker navigation strip in laptop mode. The same three are in
Setup › Tablet › Keyboard, and `omarchy-shell ragtop cycleKeyboardMode` binds
to a key.

### Word suggestions and swipe

**Omarchy** is included as a proper name for typed completions, corrections
and swipe, across prediction languages. It is offered when the letters or
swipe fit, never as a context-free starting guess.

**Beta, in English, French, Spanish, Portuguese, Italian and German, and off until you turn them on**, in Setup ›
Tablet › **Word Suggestions (beta)**, or with the switches on the keyboard's
controls panel.

**On, in Your Layout's Language** follows the layout you are typing on:
English words on a US or UK layout, French on a French or Canadian one,
Spanish on a Spanish or Latin American one, Portuguese on a Portuguese or
Brazilian one, Italian on an Italian one, German on a German, Austrian or
Swiss German one,
switching as you switch layouts. Ragtop decides by the layout's name and
variant (Canadian English is English, Swiss French is French). **English, on
Any Layout** is the way round that decision, for writing English on another
layout, a German keyboard writing English. Switching suggestions off and on
again brings back whichever you chose.

**Each language's word list is offered where its words would go.** The first
time you type on a layout whose list Ragtop has but you do not, the strip
says, for example, *Add French word suggestions (495 KB)* and *Not now*. Add fetches it
(see [Privacy and security](#privacy-and-security)) and suggestions start at
once; Not now is remembered. The controls panel offers Add again, and
`ragtop words install fr` (or `es`, `pt`, `it`, `de`) fetches it any
time. Nothing is downloaded without that tap.

**Hold a word in the strip for its other forms.** The word that is almost
right is the common annoyance: sum when you wanted summed. Hold a suggestion,
or the word a swipe typed, and a card below the strip offers summed and sums;
slide onto one and lift, and it takes the word's place. Irregular forms are
there too: hold went for go, going, goes, gone. English only so far.

**A pause after a word offers its forms too.** Type sum and a space, or
swipe it, and wait a second: the strip shows sums and summed, and a tap puts
one in its place, keeping the space. Typing on lets it go.

**Two words that should have been one are offered joined.** Type or swipe
*inter active* and pause, and the strip leads with **interactive**; a tap
takes both words and the space between them back and puts the one word in.
It only ever offers. Most pairs that make a word are right both ways, every
day and everyday, may be and maybe, and only the sentence knows which, so
the joined word leads only when one piece is rare enough that the space was
probably a slip (*inter*, *wh*). Otherwise it waits at the end of the forms
the strip was offering anyway, and never brings a strip up by itself.
Spellings people write but should not, *alot* and *atleast*, are never
offered. English only so far, and only for two words typed straight one
after the other; hyphens are not offered at all yet.

**The strip comes up as a swipe starts**, so the guess so far has somewhere
to show while your finger is still drawing.

**A spelling dictionary, if you install one, makes suggestions know more.**
Nothing needs one, and nothing changes without one. With one, a joined word
is checked against it rather than against the short frequency list, so
*store room* offers **storeroom** and *sluggish ly* **sluggishly**, while
*alot* is never offered; and languages Ragtop has no rules for get word
forms from it: hold *mangeais* for *manger, mange, mangé, mangent*. English
keeps its own rules for forms, which its dictionary does less well. They are
the Hunspell dictionaries LibreOffice and Firefox spell-check with:

```
sudo pacman -S hunspell-en_us hunspell-fr-comprehensive
```

Ragtop finds one for the language you are typing in, your locale's region
first (en_CA before en_US), in `/usr/share/hunspell`, or in
`~/.local/share/hunspell` if you would rather not install system-wide.
Diagnostics says which is in use. It needs nothing from the network: the
dictionary is a package you installed, and the index of word forms Ragtop
builds from it, from the word list's own words and nothing you type, is kept
in `~/.cache/ragtop/stems`.

**In a terminal, at the shell's prompt, the strip offers the command line
instead of English**: the commands on your PATH at the start of a command
(after `sudo`, a `|` or `&&` too), each with what it is for from its manual
(`grep`, print lines that match patterns), and then the files and folders of
the terminal's folder, a folder filled in with its `/` and no space so you
can go on into it, and only folders after `cd`. Names with spaces come
escaped. Ragtop asks the kernel which program has the terminal, so with
Claude Code, vim or less in front it is English and swipe as anywhere else.
It knows only a line it typed all of: after ↑ recalls one, or Tab
completes one, it says nothing until the next Enter. A terminal you switch
to is taken to be at an empty prompt. Bash, zsh and fish; not nushell,
whose quoting differs. Flags after a `-` are not offered yet.

Command names can appear before their manual descriptions finish loading.
Terminal lookups run separately from word prediction and swipe decoding, so
a slow directory or manual lookup does not hold those up.

Held arrows are repeated by the keyboard itself at Hyprland's repeat speed,
so Ragtop knows what each did, and corrections with them keep the line rather
than losing it. BackSpace held deletes words instead (below).

**Deleting whole words.** Hold BackSpace and a label over it names the word
before the cursor; slide left and it names more, one for every stretch;
slide back past where you started and it names none. Lift to delete what it
names. Sliding left works straight away, without the hold. A tap deletes one
letter, when your finger lifts. Words Ragtop typed go by exact BackSpaces,
and the label can name them; further back it uses the application's own
delete-a-word (Ctrl+BackSpace, or Ctrl+W in a terminal) and counts them
instead. And BackSpace into a word you
finished, typed, swiped or taken from the strip, makes it the word being
typed again, with its suggestions back.

**Capitals and full stops.** Shift lights up by itself at the start of a
text field and after a full stop, question or exclamation mark and a space,
and two spaces after a word make a full stop. A tap on that Shift puts it
away. A space after punctuation the keyboard already spaced is not doubled.
None of this happens in a terminal, where "ls" does not start a sentence:
Ragtop knows Omarchy's default terminal and the common others by their
window. Ragtop sees only what it typed itself, so after a tap elsewhere in
the text, an arrow key, or the physical keyboard, it does nothing until it
knows again; and it cannot see what a field already holds, so returning to a
half-written one gives a capital you may need to tap away. Off with
`ragtop assists disable`, or Setup › Tablet › Capitals and Full Stops.

Accents need not be typed: `ete` offers été, and a swipe through e, t, e
finds it, though an accent you do type is kept to. In French, after l', d',
j', qu' and the rest, the word after the apostrophe is completed with the
elision kept: `l'ét` offers l'été.

**Swipe Typing** is offered once suggestions are on, and goes off with
them: it uses the same words, and the same strip for its runners-up. It
follows the same layout rule.

**Word suggestions** fill the strip above the keys with what the word you are
typing could be: `hel` offers help, held, hello. A slip of the finger is
corrected, judged by which keys are really next to each other on your
layout, so `hwlp` offers help. Tap one and it replaces what you typed, with a
space after it. Suggestions follow your capitals: `Hel` offers Help.

**Swipe typing** lets you draw a word: put a finger on its first letter,
slide through the others without lifting, and lift on the last. While you
draw, the strip shows its guess so far. The word is typed with a space after
it, and the strip offers the runners-up, to tap if the first guess was
wrong. BackSpace straight after a swipe takes the whole word back. Words that draw the same path, such as to and
too, or its and it's, can only be told apart there. A tap still types a
letter, and a hold still opens the accents: a swipe begins only once the
finger has left its key by most of a key's width and reached another letter.
Shift before a swipe capitalises the word. A swipe after letters you
tapped puts a space between, since a one-letter word like "a" can only be
tapped: tap a, swipe test, and you get "a test". The space a swipe or a
suggestion adds after its word moves past punctuation typed straight after
it, so a comma then is "test, " rather than "test ,". A hyphen typed then
takes the space's place and joins the next word on, "super-speed", unless
the next thing typed is a space, which makes it a dash between words,
"super - speed". A space you typed yourself is never moved.

Both use [wordfreq](https://github.com/rspeer/wordfreq)'s list of about
29,000 English words, ranked by how common they are, and both are off for
Omarchy's password prompt and while a Chinese, Japanese or Korean engine is
on. Neither learns from your typing.

**The next word.** After a space the strip offers the words likeliest to
come next: *thank* and then *you*, *going* and then *to*. A tap types the
word and its space. While a word is being typed, its completions are ranked by
the word before it, so after *going* a *t* offers *to* first rather than
*the*. Words always written with a capital come with it, *I* and *Paris*,
and at the start of a sentence every word does. After a swipe its other
guesses keep the strip instead, so a wrong swipe stays one tap from mended.

It is counting, not AI: which words follow which, counted from the sentences
of [Tatoeba](https://tatoeba.org), each word's 32 commonest followers, and the
plain word frequencies for anything else. Measured on sentences it was not
built from, it saves about 36% of keystrokes in English and French where
completions alone save 24%, and about 30% even on a nineteenth-century novel.
English's counts come with Ragtop; another language's come with its word
list. Nothing is learned from what you type.

### Keybindings

Ragtop writes no keybindings of its own. If you want them, these are the ones
worth having, in `~/.config/hypr/bindings.lua`:

```lua
-- The keyboard, whatever the tablet switch thinks
bind("SUPER SHIFT", "K", "exec", "omarchy-shell ragtop toggleKeyboard")
-- The panel the gear key opens
bind("SUPER SHIFT", "T", "exec", "omarchy-shell ragtop toggleControls")
-- Locked, unlocked, automatic, round again
bind("SUPER SHIFT", "R", "exec", "omarchy-shell ragtop cycleRotation")
-- Bigger and smaller keys
bind("SUPER SHIFT", "equal", "exec", "omarchy-shell ragtop growKeyboard")
bind("SUPER SHIFT", "minus", "exec", "omarchy-shell ragtop shrinkKeyboard")
```

Check them against Omarchy's own bindings before you add them, since nothing
here reserves a chord.

Everything on that socket takes no argument, deliberately: `showKeyboard`,
`hideKeyboard`, `toggleKeyboard`, `keyboardVisible`, `openSetup`,
`closeSetup`, `toggleControls`, `cycleRotation`, `growKeyboard`,
`shrinkKeyboard`, `rotationState`, `keyboardState` and `pickerState`. None of
them can be handed a value to type, which is the point.

### The keyboard's look

Ragtop follows your Omarchy theme: colours, type scale, spacing and borders
all come from the theme's own tokens, so switching themes restyles the
keyboard with it. The settings only say *how* to use them, and each one is a
row in the Omarchy menu under **Setup › Tablet**:

| Row | Choices |
| --- | --- |
| Tablet Mode | Automatic (follow the hardware switch), Always On, or Always Off |
| Keyboard | Follow Sensor, Always On, or Always Off: whether there is an on-screen keyboard at all |
| Layout | Automatic, Mobile, 60%, 75% or 80% (TKL): which board it draws |
| Auto Keyboard | Whether the keyboard comes up by itself on a text field |
| Theme | The keyboard's whole look, from a theme file |
| Key Size | Automatic, or Smallest, Smaller, Regular, Larger, Largest against whatever size the theme asks for, and the labels scale with the keys |
| System Overlays | Touch typing in Omarchy's overlays, chosen together and applied at once |
| Run Setup | Opens setup in the shell |
| Copy Diagnostics | Copies everything a bug report needs to the clipboard |

Theme, Layout, Key Size, rotation and the keyboard's own auto-expand are also
on the panel the gear key opens, which is the quicker way to them while you
are holding the machine.

What a key looks like, its shape, relief, fill, how see-through it is and
whether what is behind it is blurred, belongs to the theme, so it is set in
a theme file and not row by row. What stays here is the one thing no theme
author can know: how big the keys have to be on your screen for your eyes.
Key Size is a nudge against whatever the theme asked for, and it is yours, so
applying a theme never resets it.

**There is no background behind the keys, and no setting for one.** This
is an opinionated change, made in 0.48.0, in line with Omarchy's own
design: no panel where none is needed. The keyboard reserves its own room,
so windows move out of its way and what is behind it is your wallpaper; a
panel over that only hid it. Keys can still be partly see-through, and a
theme can ask for what is behind them to be blurred, which Hyprland then does
behind the keys alone. Suggestions use flat Omarchy-style keys, as do held-key choices, so they
remain readable without the main keyboard's glow or raised effects. A fully see-through
keyboard is yours to make in a theme of your own; none ships with Ragtop.

Whatever a key looks like, a touch goes to the nearest key, so no shape
makes keys harder to hit.

### Themes

A Ragtop theme is a small TOML file, never code. It sets the keyboard's
**form**. Its colours follow your Omarchy palette. Backlit styles are
designed primarily for dark Omarchy themes.

Nine ship: Omarchy, Soft, Chiclet, Focus, Mechanical, Typewriter, Glass,
Industrial and Spaceship. Mechanical has a
Sculpted keycap profile with Plain, Pudding, Frosted or Translucent materials.
Its gear controls offer backlighting, shine-through glyphs and lighting effects;
disabled choices are remembered. Apply
one from the menu or with `./ragtop theme apply <name>`. Yours go in
`~/.config/ragtop/themes/<name>/ragtop.toml` and win where the names match.

| | |
| --- | --- |
| ![Glass theme on Tokyo Night](screenshots/glass-tokyo-night.webp) | ![Industrial theme on Matte Black, the mobile board](screenshots/industrial-matte-black-mobile.webp) |
| **Glass** on Tokyo Night, see-through keys over the wallpaper | **Industrial** on Matte Black, the mobile board in landscape |

Applying one **writes its values into your settings**, so afterwards every
menu row shows what the keyboard is actually doing. A theme is a starting
point, not a layer that overrides you. It is also a whole look rather than a
patch: every field a theme does not name goes back to its default instead of
keeping whatever the last theme left behind.

**[THEMING.md](THEMING.md) is the full reference**: every field, its values
and its default, the corner system, and the shipped themes read back as
worked examples.

**Blur** is Hyprland's, and Omarchy ships with it turned off. A theme with
`blur = true` turns it on at runtime, for Ragtop's keyboard and its handle
only: Hyprland is told to leave every window unblurred, so your see-through
terminals stay as they are. Turning blur off again restores it, and nothing
is written to your Hyprland config, so `hyprctl reload` clears it either
way. If you have blur on yourself, Ragtop leaves your setup alone and just
blurs behind its keyboard.

The lock screen's keyboard always uses the flat Omarchy appearance in the
lock screen's own colours. Only your key-size adjustment carries over.

## Omarchy's overlays

Omarchy's menu, pickers and polkit prompt are full-screen surfaces that take
*exclusive* keyboard focus, and Hyprland sends every touch to such a surface
before checking anything stacked above it. So a tap on the on-screen keyboard
lands on the overlay and closes it. This can't be fixed from the keyboard's
side.

The theme and background pickers (both Omarchy's image picker) have the same
problem and one of their own: see [The theme and background
pickers](#the-theme-and-background-pickers).

Ragtop can replace the menu and pickers with clones (made with Omarchy's own
`omarchy plugin clone`) that cooperate whenever the Keyboard setting enables
the keyboard: Always On in either device mode, or Follow Sensor in tablet
mode. They
take focus *on demand*, which still gets focus when they open and still
receives typed keys, and they respect the keyboard's reserved space so they
sit above it. Always Off, or Follow Sensor in laptop mode, restores stock
focus and reserved-space behavior. On-demand focus can let a window under
the mouse on another monitor take focus away.
The menu's clone carries one more change, for a reason that has nothing to do
with touch: see [The menu's Apps list](#the-menus-apps-list).

The **Password Prompt** clone keeps exclusive focus and embeds the same flat
password keyboard used on the lock screen. Its taps edit only the prompt's
own password field, and Enter calls the prompt's original submit handler.
It sends no virtual key events. While a polkit prompt is open, Ragtop hides
the desktop keyboard and blocks its outgoing input, including delayed
suggestion results. The embedded keyboard follows the Keyboard setting.

Replacing part of Omarchy is your call, so each clone is off until you turn it
on. The installer offers all of them once, with the trade-off below and No as
the default answer. Afterwards, in the Omarchy menu, go to
**Setup › Tablet › System Overlays**. It opens a window with the overlays
that are on already ticked. Tick and untick as many as you like: nothing
changes until you press Apply, which makes every change at once and restarts
the shell once to load them. Cancel leaves everything as it was. From a
terminal:

```bash
./ragtop overlays                   # the same window
./ragtop overlay toggle menu        # one at a time, restarting each time; or
                                    # enable, disable; menu, emojis, clipboard,
                                    # polkit, image-picker, lock
./ragtop overlay status             # which are on, and in sync with Omarchy?
./ragtop overlay sync               # re-clone any that Omarchy or Ragtop moved on from
```

What turning one on means:

- **It stops getting Omarchy's fixes directly.** A clone is a copy, so once it's
  on, Omarchy's updates to the original don't reach it by themselves. A hook
  refreshes it after every `omarchy update`, but refuses to replace a clone
  you've edited yourself, and tells you so. Refreshes prepare and validate
  all eligible replacements in a hidden staging directory, then exchange
  the completed directories in one short batch. Enabled states and bar
  placement stay intact; the shell coalesces the changes into a reload.
  Previous copies remain in the reported hidden backup directory. Initial
  installation and removal still use Omarchy's per-plugin commands.
- **The menu and picker clones do not hold focus exclusively with the keyboard enabled.**
  Another window could take keyboard focus while the overlay
  is open, for example one under the mouse on a second monitor, and receive
  what you type.
- **The password prompt matters most.** Its clone keeps its authentication role
  (Omarchy passes a clone its original's capabilities), but its code then lives
  in your user-writable config instead of the root-owned system folder. Its
  embedded keyboard edits that prompt directly. The on-demand focus trade-off
  above does not apply to authentication. The user-writable clone still needs
  the same trust as other code running in your session.

### Overlays that share a window

Omarchy 4.0.4 draws each overlay in a window of its own. Later Omarchy
(checked at commit `7cc6a55`) draws the menu and the emoji, clipboard and
image pickers in one shared kind of window. The password prompt and the lock
screen are as they were.

Ragtop patches both. For the four that changed, the lines it needs are no
longer in the overlay but in the shared window, which every other overlay in
Omarchy uses too, so Ragtop leaves it alone. The clone gets a patched copy of
that window to itself, `RagtopOverlayWindow.qml` inside the clone's folder,
and Omarchy's file is never written to. Three things follow from that:

- **The copy counts as part of the clone.** If you edit it, the clone is
  yours and Ragtop won't replace or remove it, the same as any other edit.
  If Omarchy changes its shared window, the clone is re-cloned, the same as
  when the overlay itself changes.
- **An opening overlay holds the keyboard for a moment.** With the keyboard enabled each
  open asks for the keyboard exclusively for 75 milliseconds and then lets
  go, so that a tap can reach the on-screen keyboard. That is what Omarchy's
  own bar panels do, and where the number is from.
- **It appears as soon as the screen's scale is known.** Omarchy holds an
  overlay back until it fills the whole screen. Above the keyboard it never
  does, so with the keyboard enabled the clone doesn't wait for that.

Ragtop only patches what it recognises. If Omarchy rewrites an overlay or the
shared window in a way it hasn't seen, the clone is removed, Omarchy's own
overlay stays in use, and `./ragtop overlay status` shows it as not installed.

Selections are prepared and validated in a hidden staging directory. All
requested additions and removals are then published together with one shell
configuration update, allowing Omarchy's watcher to reload once. A failed
preparation leaves the selection unchanged; a caught publication error rolls
back the completed operations. This is not a power-loss transaction across
the filesystem. Refreshes similarly exchange all prepared approved clones
in a short batch. Mutation commands share a per-user lock, so concurrent
setup, refresh and removal jobs cannot interleave. Edited clones are kept.

### The menu's Apps list

Omarchy 4 (checked on 4.0.4) doesn't give a third-party menu plugin its
application library. The plugin's manifest reaches the shell's plugin API
through an `Instantiator`, and after that round trip
`Array.isArray(manifest.kinds)` is false, so the shell decides the plugin
isn't a menu and builds it without one. Omarchy's own menu is unaffected,
because it gets the shell itself. Any cloned menu, Ragtop's or anyone's, comes
up with **Apps** empty.

So the menu clone carries a third change: when the shell hands it no
application library, it loads Omarchy's own `AppLibrary.qml`, the same file
the shell uses, which stands on its own, and goes back to the one the shell
provides the moment there is one. Apps, its icons and launching all work the
way they do in Omarchy's menu. The only cost while the fallback is in use is
one extra icon scan.

### The theme and background pickers

Both are Omarchy's image picker (**Image Picker** in the same menu), and it
isn't a keyboard problem: it shows a carousel of previews, and the keyboard
covers the very preview you're choosing by. So Ragtop keeps the keyboard off
it and, with the clone on, puts the four keys the carousel actually listens
to in a strip along the bottom instead:

```
   [ ◀ ]   [ Select ]   [ ▶ ]      [ Cancel ]
```

◀ and ▶ step through the images and repeat if you hold them. Select applies
the one in the middle, and Cancel closes without changing anything. The strip is
drawn from the keyboard's own theme and reserves its space, so the carousel
sits above it. The keyboard handle stays, so you can still bring the keyboard
up to type a filter where the picker takes one.

<p align="center">
  <img src="screenshots/picker-nav.webp" width="560" alt="The background picker with Ragtop's strip along the bottom">
</p>

Without the clone Ragtop can only get out of the way: a stock picker takes
every touch on the screen, so the strip's own taps would never reach it, and
even a tap on the keyboard would land on the picker and throw it away. So
whether or not you turn the clone on, while a picker is open the keyboard
stays down and the handle goes with it, leaving the carousel's own slices to
tap: tap one to select it, tap the middle one again to apply.

One cost specific to this clone: Omarchy warms the picker's thumbnails
through an IPC call that names the built-in plugin directly, so with any
clone in place that warm-up does nothing and the first open is slower. The
picker itself opens, works and closes normally.

### The lock screen

The lock screen is different: while it's up, Hyprland shows nothing else at
all, so no on-screen keyboard can appear over it. Its clone (**Lock Screen**
in the same menu) keeps Omarchy's lock screen as it is and adds a keyboard of
its own along the bottom. It follows Ragtop's **Keyboard** setting: **Always
On** shows it in either device mode, **Never** hides it, and **Automatic**
shows it in tablet mode. It offers your layout's letters with
Shift (tap twice for Caps), and two pages of digits and symbols, which pick
up your layout's own symbols the same way the desktop keyboard's do. Holding
a letter offers its accents there too. A password is typed in characters,
and on some layouts é or ß is only reachable that way. Its popup sits on a card of
its own, opaque so the letter you are picking stays legible against the keys it covers. The keys edit
the password the same way typing does, and Omarchy checks it as usual. The
keyboard itself is `LockKeyboard.qml` in Ragtop's folder, which the clone
loads.

When the space below the password field can fit another full-height row,
the letter page gains **1–0** across the top. Shorter screens keep the compact
four-row layout; keys are never squeezed to make the extra row fit. Number
keys show the active layout's first alternative in the corner; hold for its
symbols and accents (for example, `$` on US 4, or `'` and `{` on French 4).
Hold menus contain alternatives only, never the character a tap already
types. Holding a digit still selects its printed alternative when the card
can open beside or directly above it. Letter accents require a slide onto
the card; holding still and releasing types the ordinary letter. Sliding
away cancels. All character keys type on release, including keys without
alternatives. Punctuation holds also offer the layout's extra marks.

Digits still type digits with Shift or Caps active. Backspace and Enter keep
the same touch targets and positions across letter and symbol pages.

<p align="center">
  <img src="screenshots/lock-screen-nord.webp" width="560" alt="The lock screen's own keyboard on Nord">
</p>

It always uses Ragtop's flat **Omarchy** appearance in the lock screen's own
colours. Desktop keyboard themes, backlighting, materials and effects do not
apply. Your key-size adjustment is retained against a fixed 100% base;
a desktop theme's size does not change the lock keyboard. It is deliberately
a separate file: it shares no
code with the desktop keyboard, sends no key events and has no Ctrl, Alt or
Super, so nothing added to the desktop keyboard reaches the lock screen by
accident, and there's one short file to review. It learns your layout's letters
and symbols from `$XDG_RUNTIME_DIR/ragtop-layout.json`, which Ragtop's service
writes, and falls back to US if that's missing or malformed. What it takes
from there is data, never code, and it re-checks all of it by its own rules:
a symbol has to be one printable character or it's dropped.

The screen doesn't rotate while it's locked, with or without this: Omarchy's
lock screen isn't redrawn for a rotated display, although touches would be
rotated, so taps would land in the wrong place. The lock screen keeps the
orientation it was locked in, and the screen catches up when you unlock.

The same points apply as for the password prompt, since this is where you type
your login password: the clone and the keyboard live in your user-writable
config. Keys light up when tapped, as on any on-screen keyboard, so mind who's
watching. Try it the first time in laptop mode with Tablet Mode set to
Always On, so the physical keyboard is there if anything goes wrong.

## Settings

Ragtop's settings are in the Omarchy menu under **Setup › Tablet**, which
the **More Settings** button on the keyboard's own panel opens directly:

| Setting | Default | Where |
| --- | --- | --- |
| Tablet mode: Automatic (follow the hardware, folding or detaching), Always On or Always Off | Automatic | Setup › Tablet › Tablet Mode |
| Which board the keyboard draws: Automatic, Mobile, 60%, 75% or 80% | Automatic | Setup › Tablet › Layout |
| Which monitor Ragtop uses: Auto-detect, or a monitor by name | Auto-detect | the controls panel, where there is more than one |
| Turn the screen a quarter turn by hand | n/a | the controls panel, while Screen Rotation is Locked |
| On-screen keyboard: Follow Sensor (on in tablet mode), Always On or Always Off | Follow Sensor | Setup › Tablet › Keyboard, or the keyboard button in the bar |
| Keyboard comes up on text fields | on | Setup › Tablet › Auto Keyboard |
| Chinese, Japanese and Korean choices in a strip on the keyboard (see [Chinese, Japanese and Korean](#chinese-japanese-and-korean)) | on | Setup › Tablet › CJK Choices on Keyboard |
| Word suggestions in the strip: Off, On in Your Layout's Language, or English on Any Layout (see [Word suggestions and swipe](#word-suggestions-and-swipe)) | Off | Setup › Tablet › Word Suggestions (beta), or the controls panel |
| Capitals at the start of sentences and fields, and a full stop for a double space (never in a terminal) | on | Setup › Tablet › Capitals and Full Stops, or the controls panel |
| Swipe typing, while suggestions are on | off | Setup › Tablet › Swipe Typing (beta), or the controls panel |
| A saved look, which writes the rows below (see [Themes](#themes)) | Omarchy | Setup › Tablet › Theme |
| Key size against the theme's: Automatic, a percentage from 60 to 160, or one of five names | Automatic where you have not set one | the controls panel's slider, or Setup › Tablet › Key Size |
| Key shape, relief, fill, transparency and blur | set by the theme | `themes/<name>/ragtop.toml` |
| Touch typing in each overlay, the picker nav strip, and the lock screen's keyboard | off | Setup › Tablet › System Overlays (see [Omarchy's overlays](#omarchys-overlays)) |

The handle along the bottom follows the bar, Style › Bar › Transparency,
which a double tap on the bar toggles. The keyboard itself has no background
to follow it.

From a terminal, `./ragtop <setting> ...` does the same as the menu rows:
`tablet-mode set auto|on|off`, `keyboard set sensor|on|off`,
`keyboard-layout set auto|mobile|60|75|80`, `display set auto|<monitor>`,
`auto-show toggle` (or `enable`, `disable`),
`input-methods toggle` (or `enable`, `disable`), `update check` and `update run`,
`tour reset` (offer the tour again the next time the keyboard comes up),
`assists toggle` (or `enable`, `disable`), `predictions set off|layout|all` (or `toggle`, `enable`, `disable`), `swipe toggle`
(or `enable`, `disable`), `words languages|status|install <lang>|decline <lang>|remove <lang>`,
`size-adjust set auto|<60-160>|smallest|smaller|regular|larger|largest`,
`rotation set locked|unlocked|auto`, and
`theme apply <name>` (`theme list` shows them, `theme show <name>` prints
what one would set without setting it). Settings other than the
overlays are kept in `~/.config/ragtop/settings.conf`, and changes apply
straight away. The rest of the look has no verb, because it is the theme's
to set.

One more lives in Ragtop's bar entry in `~/.config/omarchy/shell.json`:

| Setting | Default | Meaning |
| --- | --- | --- |
| `tabletSwitchDevice` | blank | Input device to read the tablet-mode switch from. Blank means auto-detect. |

The rotation button writes `rotation` to `settings.conf` like every other
setting, so an old `rotationLocked` or `rotationMode` left in `shell.json` is
read by nothing and can go.

## Tablet-mode detection

Ragtop picks the input device that advertises the standard tablet-mode
switch (`SW_TABLET_MODE`) and watches it, so a fold registers immediately.
If several devices report the switch, Ragtop prefers the first one without
key capabilities, which can use the switch-only access rule below. If none
qualifies, it falls back to the first combined device. Set
`tabletSwitchDevice` explicitly if your machine needs a different choice.
If none exists yet, it
keeps looking every 10 seconds, which covers keyboards that attach later.

If your device has no usable switch, or you want the touch controls with the
keyboard attached, set **Setup › Tablet › Tablet Mode** to **Always On**.
Always On and Always Off stop Ragtop reading the switch at all.

If tablet mode is never detected:

- Check the installer's "Looking for a tablet-mode switch" output. No device
  means your driver doesn't report the switch. Setting `tabletSwitchDevice`
  won't help then.
- A device that isn't readable is usually owned by the `input` group. Rather
  than joining that group, which would let any program you run read every
  keyboard, the installer offers to install
  `/etc/udev/rules.d/70-ragtop-tablet-switch.rules`:

  ```
  SUBSYSTEM=="input", KERNEL=="event*", ENV{ID_INPUT_SWITCH}=="1", ENV{ID_INPUT_KEY}!="1", TAG+="uaccess"
  ```

  It gives the user logged in at the machine read access to switch devices
  only (tablet mode, lid, headphone jack), never keyboards, and takes effect
  without logging out. The uninstaller removes it. If access is still unavailable,
  setup offers **Tablet Mode › Always On** instead. It does not recommend
  joining the input-device group.
- Rotation is separate: it needs `iio-sensor-proxy` to see your accelerometer
  with the right orientation, which is handled by your distribution's hardware
  database, not Ragtop.

## Known limitations

True today, and worth saying if you want them gone:

- **Word suggestions and swipe are in beta for English, French, Spanish,
  Portuguese, Italian and German.** Other prediction languages are not yet
  included. See
  [Word suggestions and swipe](#word-suggestions-and-swipe).
- **Chinese, Japanese and Korean are in beta.** They work through
  fcitx5's engines, with their choices in a strip above the keys, and have
  been tested against fixed expectations rather than by anyone who writes
  them. See [Chinese, Japanese and Korean](#chinese-japanese-and-korean).
- **No dead keys, on purpose.** Accents come from holding a letter rather
  than from a dead key followed by one. A real board still *draws* the dead
  keys your layout has, in their own places and showing the mark they apply,
  because a keyboard with a hole in the middle of a row is worse than either
  answer. Tapping one types the mark itself. Ragtop types by character rather than
  by key position, so it reaches the composed letter directly and the two
  step route buys nothing on a screen you tap. What it would cost is a key
  that shows nothing, an armed state to display, and a second way to do what
  a long press already does. If your layout reaches something no long press
  offers, say so in an issue. That is the thing worth knowing, and enough of
  them is what would change this.
- **One layout at a time, and it is the system's.** Ragtop follows Hyprland's
  layout instead of keeping one of its own. Holding the space bar switches
  between the layouts you set there, and there is no picker of Ragtop's.
- **Automatic tablet mode needs a kernel switch.** A machine that reports none
  still works, set to **Always On**, and setup says so rather than failing
  quietly. See [Tablet-mode detection](#tablet-mode-detection).
- **Rotation needs `iio-sensor-proxy`.** Without it the screen holds still,
  and turning it by hand from the controls panel is the only way round. That
  half works with no sensor at all, since it is Hyprland rather than the
  accelerometer.
- **A touchscreen with no accelerometer gets no rotation button**, which is
  the right answer for a kiosk or a desk panel: two of the three rotation
  states cannot do anything there. Set rotation to Locked once, from the
  controls panel, and the two Rotate buttons turn the screen by hand. Ragtop
  asks `iio-sensor-proxy` whether an accelerometer exists rather than
  concluding it from claims that never land, so such a machine is never told
  that rotation is broken when there was never anything to break.
- **The keys take every tap among them.** There is no gap between keys to
  reach what is underneath; beside the keys, taps pass through.
- **Monitors are named by their maker, not their connector.** DP-1 is a
  socket rather than a screen, so the controls panel says LG or Samsung where
  the monitor reports something a person would recognise, and Built-in for the
  panel in the lid. It falls back to the connector where a monitor reports
  nothing useful, and keeps the connector alongside where two screens share a
  maker. Your laptop panel almost certainly reports its panel vendor and a hex
  model, which is why it is not called that.
- **Ragtop lives on one monitor.** The keyboard, its handle and the controls
  all go to the same screen: the one the compositor binds your touchscreen to
  if you have bound one, otherwise the built-in panel, and you can name a
  monitor yourself. Two screens of keyboard is not a thing anyone asked for.
  Rotation is the exception and stays with the built-in panel, because
  that is the screen that physically turns.
- **The screen does not rotate while locked.** Omarchy's lock screen is not
  redrawn for a rotated display, so it keeps the orientation it was locked in
  and catches up when you unlock.
- **A cloned menu's Apps list is empty** on Omarchy 4 (checked on 4.0.4),
  which is an Omarchy bug rather than Ragtop's. Ragtop works around it and the
  workaround undoes itself once upstream lands a fix. See [The menu's Apps
  list](#the-menus-apps-list).

## What might come next

Not built, not promised, and written down so the thinking isn't done twice.
Each of these is here because it has a shape already, not because it is next.
What used to head this list, function keys and second meanings for the arrows,
is built: the larger boards have those keys in their own places and the 60%
reaches them through [Fn](#which-board).

- **A number row of its own, on the mobile board.** The real boards have one
  already. On the mobile board the digits a hold on a letter reaches come from
  where the two rows sit, which only lines up when a layout puts ten letters
  on its top row. Hebrew puts eight there and Dvorak seven, so on those the
  digits no longer sit under the letters that print them. None is out of
  reach, since the leftovers go on the nearest letter's card, two to a card,
  but a row of digits you can turn on, the way a phone keyboard offers one,
  is the honest fix.
- **Better next words.** The pairs come from Tatoeba alone, which is
  conversation, and help less on other writing (30% of keystrokes saved on a
  novel against 36%). A mix with modern prose, weighed by what the benchmark
  says, would close some of that. Learning pairs from your own typing would
  mean keeping what you type, so that could only be opt-in, kept on the
  machine, and never fed from a password field or a terminal.
- **More languages** for suggestions and swipe, beyond the six already
  included. Each needs its accents, apostrophes and capitals checked, and
  benchmark results that justify adding its data.
- **Whether a folded machine silences its own keyboard.** On a Lenovo Yoga the
  built-in keyboard and touchpad appear to stop reporting when the screen is
  folded back, which would mean Ragtop has nothing to do. Whether that is the
  hardware, the firmware or the kernel, and whether other convertibles do it
  at all, is unknown. If yours types into things while folded, please say so in
  an issue with the model: that is the report that would turn this into work.

## Troubleshooting

- **Changes to Ragtop's code don't take effect.** Run
  `omarchy-restart-shell`. Omarchy's plugin reload (`omarchy-shell shell
  rescanPlugins`) can keep running previously compiled code.
- **The bar icons are missing.** Look for a load error:
  `quickshell log -r '*=true' /run/user/$UID/quickshell/by-pid/$(pgrep -f 'quickshell.*omarchy/shell')/log.qslog | grep 'sclemance.ragtop failed'`
- **The keyboard doesn't type.** Copy the diagnostics from **Setup › Tablet ›
  Copy Diagnostics**: its Background line says whether the key sender is
  running.
- **Something stops working and nothing says why.** Four things run in the
  background: the key sender, the watcher that notices text fields, the
  tablet-mode switch watcher and the rotation sensor. Any of them can die
  while everything on screen still looks right. Ragtop now says so once, in
  the words of what you lost rather than the name of a process, and
  Diagnostics has a **Background** line that names whichever is failing and
  how many tries it has had. A process that keeps dying is restarted more
  slowly each time, up to once every five minutes, instead of every three
  seconds forever.
- **The screen stops following the device.** Ragtop says so, once, when an
  accelerometer that exists has failed to answer twice. It asks
  `iio-sensor-proxy` whether there is one first, so a machine that has none is
  never sent this, and Diagnostics says `no accelerometer on this machine`
  rather than blaming the daemon. `iio-sensor-proxy` can get into a state
  where claiming the accelerometer never returns, and
  `systemctl restart iio-sensor-proxy` clears it. Diagnostics says
  `sensor not answering` while that is true. Backing off matters more here
  than elsewhere: asking every three seconds is what keeps the daemon from
  recovering in the first place.
- **Reporting any of it.** Tap **Setup › Tablet › Copy Diagnostics**. It puts the
  machine, the four versions, the screen and its scale, the tablet-mode switch
  and its read access, the keyboard layout, which of Ragtop's surfaces are up,
  the packages, the overlays and every setting on your clipboard, ready to
  paste into an issue.
  From a terminal it is `ragtop diagnostics`, and `ragtop diagnostics copy`
  does the same as the menu row.

  It also says where the code came from, because a linked working copy can
  hold edits that are in no commit and a folder copied in by hand never takes
  an update. It carries no paths under your home directory, no host name and
  no user name.

## Uninstall

Run this before removing Ragtop through Omarchy's plugin manager. Omarchy's
standard Remove action does not run Ragtop's cleanup, so menu entries, the
switch access rule and settings remain behind.

The overlay clones are the exception. While any overlay is on, Ragtop keeps
a small copy of its overlay script in `~/.local/share/ragtop/keeper`, outside
its own folder. If Ragtop's folder disappears, that copy removes every clone
that is still exactly Omarchy's built-in plus Ragtop's patches, puts
Omarchy's own overlays back, and then removes itself and its hooks. It runs
moments after Omarchy's Remove unloads Ragtop, at the next boot, and after
the next Omarchy update. A clone you have edited is kept and named in a
notification. While the session is locked nothing changes, and the next
check tries again. The copy is readable only by you, and it runs only while
it and the folders above it, up to `~/.local/share`, belong to you and no
one else can write to them.

```bash
./install.sh uninstall
```

This removes any overlay clones you turned on, Ragtop's rows in the Omarchy
menu, the switch access rule, Ragtop's settings and generated files, and the
plugin's configuration. A linked checkout is unlinked; an ordinary plugin
folder is left for Omarchy's Remove action after cleanup. Edited overlay
clones are preserved and reported for you to inspect. If any overlay cleanup
fails, uninstall stops before removing Ragtop's code, settings or runtime
layout files. Resolve the reported edits and retry. The switch access rule
may already have been removed: its password prompt must run while the
current polkit agent is still available.

If you removed the plugin with a version older than 0.48, nothing was kept
outside it. Restore the same trusted Ragtop version and run its uninstaller,
then remove it through Omarchy. This restores the cleanup code without
asking you to delete authentication clones blindly.

Your own themes are kept. Anything in `~/.config/ragtop/themes` (and
`~/.config/ragtop/presets`, from before 0.39) stays where it is, and the
uninstaller says so. Delete `~/.config/ragtop` yourself if you don't want them.

## Language

Ragtop follows Omarchy's selected interface language, with English as the
fallback. It includes catalogs for English, German, French, Italian,
Portuguese, Brazilian Portuguese and Mexican Spanish. Translations still
benefit from fluent-speaker review. [LOCALIZATION.md](LOCALIZATION.md)
explains the catalogs and how to contribute. Keyboard layouts and prediction
languages are separate from the interface language.

The keyboard itself is mostly language-agnostic already. Its letters, symbols
and accents come from your active Hyprland layout, and its key glyphs are
drawn rather than written.

### Chinese, Japanese and Korean

**Beta.** Typing these goes through fcitx5, the input method Omarchy
already runs, with one of its engines: Mozc for Japanese, Pinyin (in
`fcitx5-chinese-addons`) or Chewing for Chinese, Hangul for Korean. Install
the engine, add it in fcitx5's configuration, and Ragtop takes it from there:

```
sudo pacman -S fcitx5-mozc            # or fcitx5-chinese-addons, fcitx5-hangul
```

While an engine is on in the field you are typing into, the space bar says
so, for example **あ Mozc** in place of the layout's name, and a strip opens
above the keys with the engine's choices for what you have typed. Tap one to
take it. Drag along the strip to see more, and where the engine has pages,
the arrows at the ends turn them. The strip keeps its place while the engine
is on, so the keyboard does not change height at every word.

Each engine works its own way, and Ragtop leaves it to:

- **Japanese (Mozc):** type romaji. `nihongo` shows にほんご, and the strip
  offers 日本語 among others. Tapping a choice settles it and **Return**
  commits it. **Space** converts too, and Space again moves to the next
  choice.
- **Chinese (Pinyin):** type pinyin. `nihao` offers 你好, and tapping a
  choice commits it at once.
- **Korean (Hangul):** type on the two-set layout. Syllables build up as you
  type and commit by themselves, so the strip stays empty. `gksrmf` is 한글.

The word being written appears underlined in the field itself, as with a
physical keyboard. That needs the application to support input methods.
Most GTK and Qt applications and terminals do. Chromium does only when it is
started with `--enable-wayland-ime`, which Omarchy does not set: add it to
`~/.config/chromium-flags.conf`.

To switch, hold the space bar: the card that lists your keyboard layouts also
lists the engines in your fcitx5 group. Choosing a layout there leaves the
engine. fcitx5's own Ctrl+Space works too, from Ragtop's Ctrl and Space.
fcitx5 keeps the choice per application, so a terminal can stay in English
while a browser writes Japanese.

The characters need a font that has them. On Arch that is `noto-fonts-cjk`.

**Turning it off.** `ragtop input-methods disable`, or Setup › Tablet ›
CJK Choices on Keyboard. The keys then go to fcitx5 the way a physical
keyboard's do, as they did before this existed, and fcitx5 shows its own
list of choices beside the text. That list pops up where the text is, and
it disappears when touched, which is why the strip exists.

How it works, for the curious: fcitx5 gives its choices to an on-screen
keyboard only while that keyboard's keys go through fcitx5's own interface
for one, and a key from any other keyboard ends it. So while an engine is
on, Ragtop sends its keys that way, and shortcuts with Ctrl, Alt or Super
still go as ordinary keys so Hyprland's bindings see them. See
[ARCHITECTURE.md](ARCHITECTURE.md#input-methods).

This was built and tested by someone who does not read these languages,
against fixed expectations (`nihongo` is 日本語) rather than a feel for
what is right. If you write Chinese, Japanese or Korean and something is
wrong or awkward, please say so in an issue. That is the feedback that
would make it good.

## Upgrading from an older Ragtop

0.39 renamed presets to themes and moved them from `presets/<name>.json` to
`themes/<name>/ragtop.toml`, turned key size and the two transparencies from
words into numbers, and changed which rows live in the menu. A machine that
upgrades in place is brought up to date the first time the shell starts
afterwards, and told so once:

- **Settings** keep their meaning. `transparency=high` becomes `50`,
  `size=large` becomes `115`, `preset=` becomes `theme=`, and the modifier
  mode setting is dropped, since one-shot now locks on a second tap.
- **Your own presets** in `~/.config/ragtop/presets/` become themes in
  `~/.config/ragtop/themes/<name>/ragtop.toml`, converted as above. The
  originals are left where they are, and a theme you already have of the same
  name is never overwritten.
- **The menu** is rewritten, because the old rows call commands this version
  no longer answers.

None of it runs twice. If you would rather do it by hand, `./ragtop migrate`
is the same thing.

## Versioning and updates

`omarchy plugin update sclemance.ragtop` fast-forwards this checkout to the
default branch: it shows you the diff first, validates the manifest
afterwards, and rolls back if that fails. There are no release channels.
Whatever is on the branch is what you get, so the branch is kept shippable
and every push is, in effect, a release.

The marketplace listing has a separate approval process. It publishes an
exact verified commit snapshot, which can lag behind `main`. A successful
update from the repository does not mean that commit has marketplace
approval. See the marketplace's
[verification process](https://github.com/omacom/omarchy-plugin-marketplace/blob/main/VERIFICATION.md).

The version in `manifest.json` is required, since `omarchy plugin validate`
refuses a manifest without one, but Omarchy itself never shows it: not in
`omarchy plugin list`, not in its JSON. So it is here for people, in the
release tags and in bug reports.

**Ragtop is in beta, and the version is 0.x while that is true.** Bugs,
hardware reports and feedback about awkward behavior are the point of this
stage.
Features will change and be added meanwhile, because usability is not
something you finish before shipping and then stop doing. What 0.x says
honestly is that the settings file, the `ragtop` command and the rest are
still moving.

1.0.0 is simply the first release that is not beta, tagged like the rest,
and from there on:

| | |
| --- | --- |
| **patch** | a fix |
| **minor** | a new capability, or a changed default |
| **major** | a break in something you can build a habit or a script on: the keys and values in `settings.conf`, the `ragtop` verbs, the `setup.tablet.*` menu ids, the layer namespaces, the `ragtop` IPC target and its functions, the files in `$XDG_RUNTIME_DIR`, and the installer's flags |

Everything else, the QML, how a key is drawn and what the helper prints to
itself, is Ragtop's own business and can change in a patch.

## Credits and licensing

- The on-demand focus fix for Omarchy's overlays follows
  [Gimbal](https://github.com/mechanicsunlocked/gimbal) (MIT), a tablet mode
  for the Framework Laptop 12.
- `protocols/virtual-keyboard-unstable-v1.xml` is the Wayland virtual keyboard
  protocol (MIT), kept as the reference for the few requests the keyboard
  helper sends.
- Clones of Omarchy's overlays are made on your machine from Omarchy's
  MIT-licensed source.
- Word suggestions, swipe and next words read language data that is not
  under Ragtop's MIT licence but CC BY-SA 4.0: [wordfreq](https://github.com/rspeer/wordfreq)'s
  word lists by Robyn Speer, unmodified, which include data from the SUBTLEX
  word lists by Marc Brysbaert et al., freely available; and Ragtop's counts
  of which words follow which, from the sentences of
  [Tatoeba](https://tatoeba.org) (CC BY 2.0 FR). English's are in
  `words/en`; the others are published with Ragtop's `data-v1` release. The
  full credits are in [words/NOTICE.md](words/NOTICE.md), and a copy is kept
  beside every download.
- The swipe decoder follows SHARK2 (Kristensson and Zhai, 2004), as
  FlorisBoard's glide typing does.
- Ragtop itself is released under the [MIT License](LICENSE).

### Settings recovery in 0.48.0

The controls panel queues rapid preference taps. Theme stepping and bar mode
cycling use the last saved value, so repeated taps advance in order.
Typing Memory is shown beside suggestions and swipe; choosing Nothing leaves
their preferences saved but disables both. A missing word list can be added
from the panel even after choosing Not now in the strip. Select its keyboard
language first (with suggestions enabled).

Display changes in the controls panel are previews: press Keep display within
15 seconds or the keyboard and controls return to their previous screen.
Key Size's Custom / Adjust entry opens the slider; numeric sizes matching the
named presets are checked correctly. Copy Diagnostics names what it does.
