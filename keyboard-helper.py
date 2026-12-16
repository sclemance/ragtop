#!/usr/bin/python3
"""Sends keys for Ragtop's own on-screen keyboard (Keyboard.qml), as a Wayland
virtual keyboard. QML can't be one itself, so the service runs this and
writes commands to it.

Uploads the same keymap Hyprland builds for the physical keyboard, so keys
mean what they mean there and Hyprland's keybindings match them, then reads
commands on stdin, one per line:

  type <text>                 type text in the active layout; characters the
                              layout lacks go through extra keys added to the
                              keymap on first use
  key <keysym> [mod ...]      press a key once with modifiers (one-shot); a
                              single character works too, e.g. "key - ctrl"
  down <keysym> [mod ...]     press and keep holding (the app repeats it)
  up <keysym>                 release a held key and its modifiers
  hold <mod> / release <mod>  sticky modifiers, applied to later keys
  reload                      re-read Hyprland's layouts, e.g. after a switch
  route fcitx | wayland       where keys go: see FcitxRoute
  forget                      drop which characters have been looked up and
                              any spare keys bound to them, after a password
  quit

At startup and after each reload it also prints "labels <json>": the active
layout's name, the characters on its letter keys, row by row, as
[normal, shifted, altgr, shift+altgr], the symbols its keys carry, and any
letters of its own that those rows don't reach, for the keyboard to draw. The
two AltGr levels are empty strings where the layout has nothing there. It also
reports what else sits on the key that types each digit, so a hold on the
number row offers that layout's own symbols, the punctuation the layout
carries, for the hold on the period, and every printed key by its xkb name
with all four of its levels, which is what the real keyboard layouts draw. Finally it names every layout Hyprland
has configured, and which of them is active.

where mod is shift, ctrl, alt, super or altgr. Prints "ok" or "error: ..."
for each command.
"""

import array
import ctypes
import ctypes.util
import gettext
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import traceback
import unicodedata


# The Wayland client: just enough of the wire protocol to be a virtual
# keyboard, in the standard library, so the keyboard needs no package that
# Omarchy doesn't ship. Requests and events are spelled out in wayland.xml
# and protocols/virtual-keyboard-unstable-v1.xml; the opcodes below are their
# order there. Each message is the object's id, then its size (header
# included) in the high 16 bits and its opcode in the low 16, then its
# arguments, 32 bits each in the machine's byte order. A string is its length
# with the NUL, then its bytes padded to 32 bits; an fd travels beside the
# bytes, as SCM_RIGHTS.

class WaylandError(Exception):
    pass


class Proxy:
    """One object on the connection, its requests sent by opcode."""

    def __init__(self, display, oid):
        self.display, self.id = display, oid

    def request(self, opcode, *args, fds=()):
        self.display.send(self.id, opcode, args, fds)


class Registry(Proxy):
    BIND = 0
    GLOBAL = 0

    def bind(self, name, interface, version, cls):
        new = cls(self.display, self.display.new_id())
        self.request(self.BIND, name, interface, version, new.id)
        return new


class Seat(Proxy):
    pass


class VirtualKeyboardManager(Proxy):
    def create_virtual_keyboard(self, seat):
        vk = VirtualKeyboard(self.display, self.display.new_id())
        self.request(0, seat.id, vk.id)
        return vk


class VirtualKeyboard(Proxy):
    def keymap(self, fmt, fd, size):
        self.request(0, fmt, size, fds=(fd,))

    def key(self, time_ms, key, state):
        self.request(1, time_ms, key, state)

    def modifiers(self, depressed, latched, locked, group):
        self.request(2, depressed, latched, locked, group)

    def destroy(self):
        self.request(3)


class Display:
    """The connection, and wl_display, object 1."""

    SYNC, GET_REGISTRY = 0, 1
    ERROR, DELETE_ID = 0, 1

    def __init__(self):
        self.sock = None
        # 1 is wl_display. A new id must be one the compositor has freed
        # (it says so with delete_id) or the next one up: no gaps. Freed ones
        # go first, as libwayland's do, or the compositor's table of this
        # client's objects would grow with every keystroke's sync.
        self.next_id = 2
        self.free_ids = []
        self.handlers = {}  # object id -> f(opcode, payload)
        self.buffer = b""

    def connect(self):
        inherited = os.environ.pop("WAYLAND_SOCKET", "")
        if inherited:
            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM, fileno=int(inherited))
            return
        name = os.environ.get("WAYLAND_DISPLAY", "wayland-0")
        if not name.startswith("/"):
            runtime = os.environ.get("XDG_RUNTIME_DIR")
            if not runtime:
                raise WaylandError("XDG_RUNTIME_DIR is not set")
            name = os.path.join(runtime, name)
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM | socket.SOCK_CLOEXEC)
        self.sock.connect(name)

    def new_id(self):
        if self.free_ids:
            return self.free_ids.pop()
        oid, self.next_id = self.next_id, self.next_id + 1
        return oid

    def send(self, oid, opcode, args, fds=()):
        body = b""
        for a in args:
            if isinstance(a, str):
                s = a.encode() + b"\0"
                body += struct.pack("=I", len(s)) + s + b"\0" * (-len(s) % 4)
            else:
                body += struct.pack("=I", a)
        data = struct.pack("=II", oid, (8 + len(body)) << 16 | opcode) + body
        if fds:
            sent = self.sock.sendmsg([data], [(socket.SOL_SOCKET, socket.SCM_RIGHTS,
                                               array.array("i", fds))])
            data = data[sent:]
        if data:
            self.sock.sendall(data)

    def get_registry(self):
        registry = Registry(self, self.new_id())
        self.send(1, self.GET_REGISTRY, (registry.id,))
        return registry

    def _read(self):
        """Read what the compositor has sent, and handle every whole message."""
        fds = array.array("i")
        data, anc, _, _ = self.sock.recvmsg(4096, socket.CMSG_SPACE(16 * fds.itemsize))
        for level, kind, extra in anc:
            if level == socket.SOL_SOCKET and kind == socket.SCM_RIGHTS:
                fds.frombytes(extra[:len(extra) - len(extra) % fds.itemsize])
        for fd in fds:
            os.close(fd)  # none of the events this client handles carries one
        if not data:
            raise WaylandError("the compositor closed the connection")
        self.buffer += data
        while len(self.buffer) >= 8:
            oid, word = struct.unpack_from("=II", self.buffer)
            size, opcode = word >> 16, word & 0xFFFF
            if size < 8:
                raise WaylandError("malformed message from the compositor")
            if len(self.buffer) < size:
                break
            payload, self.buffer = self.buffer[8:size], self.buffer[size:]
            if oid == 1 and opcode == self.ERROR:
                obj, code = struct.unpack_from("=II", payload)
                raise WaylandError(f"protocol error {code} on object {obj}: {_string(payload, 8)}")
            if oid == 1 and opcode == self.DELETE_ID:
                self.free_ids.append(struct.unpack_from("=I", payload)[0])
                continue
            handler = self.handlers.get(oid)
            if handler:
                handler(opcode, payload)

    def roundtrip(self):
        """Wait until the compositor has handled every request sent so far."""
        callback = self.new_id()
        done = []
        self.handlers[callback] = lambda opcode, payload: done.append(True)
        self.send(1, self.SYNC, (callback,))
        try:
            while not done:
                self._read()
        finally:
            del self.handlers[callback]


def _string(payload, offset):
    (length,) = struct.unpack_from("=I", payload, offset)
    return payload[offset + 4:offset + 4 + max(length - 1, 0)].decode(errors="replace")

XKB = "/usr/lib/xkbcommon"
# Real modifiers in an xkb keymap, by bit: Shift, Lock, Control, Mod1 (Alt),
# Mod4 (Super), Mod5 (AltGr, xkb's LevelThree).
MOD_BITS = {"shift": 1 << 0, "lock": 1 << 1, "ctrl": 1 << 2, "alt": 1 << 3,
            "super": 1 << 6, "altgr": 1 << 7}
MOD_KEYSYMS = {"shift": "Shift_L", "ctrl": "Control_L", "alt": "Alt_L",
               "super": "Super_L", "altgr": "ISO_Level3_Shift"}
# The modifiers a level needs, by the names libxkbcommon gives them.
HOW_TO_TYPE_MODS = {"Shift": "shift", "Mod5": "altgr", "LevelThree": None, "Lock": "lock"}
KEYMAP_FORMAT_XKB_V1 = 1
PRESSED, RELEASED = 1, 0
# Characters the layout lacks are typed through keys the keymap names but
# gives no symbols to, least recently used first when they run out. Keycodes
# above 255 would be plentiful, but clients don't receive them.
MAX_KEYCODE = 255
PRINTABLE_ASCII = [chr(c) for c in range(0x20, 0x7f)]


def localized_layout_name(name):
    """The layout's name in the user's language, out of xkeyboard-config's own
    catalog, the same translations the rest of the desktop reads, so nothing
    here has to be translated or kept up to date. With an English locale, or
    no catalog installed, it returns what it was given.

    Display only: this is the label on the space bar. Nothing reads it back."""
    if not name:
        return name
    try:
        catalog = gettext.translation("xkeyboard-config", "/usr/share/locale", fallback=True)
        return catalog.gettext(name)
    except OSError:
        return name


def hyprland_layout():
    """Hyprland's keymap settings and the active layout's index."""
    def option(name):
        out = subprocess.run(["hyprctl", "getoption", f"input:{name}"],
                             capture_output=True, text=True).stdout
        m = re.search(r"str: (.*)", out)
        value = m.group(1).strip() if m else ""
        # Hyprland prints an option nobody has set as this, not as nothing.
        return "" if value == "[[EMPTY]]" else value

    names = {key: option(f"kb_{key}") for key in ("rules", "model", "layout", "variant", "options")}
    active = 0
    devices = json.loads(subprocess.run(["hyprctl", "devices", "-j"], capture_output=True, text=True).stdout)
    real = [k for k in devices["keyboards"]
            if not k["name"].startswith("hl-virtual-keyboard") and k.get("layout")]
    if real:
        active = next((k for k in real if k.get("main")), real[0]).get("active_layout_index", 0)
    return names, active


_xkbcommon = None


def xkbcommon():
    """libxkbcommon, loaded once, with the signatures used here."""
    global _xkbcommon
    if _xkbcommon is not None:
        return _xkbcommon
    u32, ptr = ctypes.c_uint32, ctypes.c_void_p
    lib = ctypes.CDLL(ctypes.util.find_library("xkbcommon"))
    signatures = {
        "xkb_context_new": (ptr, [ctypes.c_int]),
        "xkb_context_unref": (None, [ptr]),
        "xkb_keymap_new_from_string": (ptr, [ptr, ctypes.c_char_p, ctypes.c_int, ctypes.c_int]),
        "xkb_keymap_unref": (None, [ptr]),
        "xkb_keymap_key_by_name": (u32, [ptr, ctypes.c_char_p]),
        "xkb_keymap_key_get_syms_by_level": (ctypes.c_int, [ptr, u32, u32, u32, ctypes.POINTER(ctypes.POINTER(u32))]),
        "xkb_keysym_to_utf32": (u32, [u32]),
        "xkb_keysym_get_name": (ctypes.c_int, [u32, ctypes.c_char_p, ctypes.c_size_t]),
        "xkb_keymap_layout_get_name": (ctypes.c_char_p, [ptr, u32]),
        "xkb_keymap_num_layouts": (u32, [ptr]),
        "xkb_utf32_to_keysym": (u32, [u32]),
        "xkb_keysym_from_name": (u32, [ctypes.c_char_p, ctypes.c_int]),
        "xkb_keymap_min_keycode": (u32, [ptr]),
        "xkb_keymap_max_keycode": (u32, [ptr]),
        "xkb_keymap_key_get_name": (ctypes.c_char_p, [ptr, u32]),
        "xkb_keymap_num_layouts_for_key": (u32, [ptr, u32]),
        "xkb_keymap_num_levels_for_key": (u32, [ptr, u32, u32]),
        "xkb_keymap_key_get_mods_for_level": (ctypes.c_size_t, [ptr, u32, u32, u32, ctypes.POINTER(u32), ctypes.c_size_t]),
        "xkb_keymap_num_mods": (u32, [ptr]),
        "xkb_keymap_mod_get_name": (ctypes.c_char_p, [ptr, u32]),
    }
    # xkb_keymap_mod_get_mask2 came with virtual modifiers that map onto real
    # ones. Without it a modifier is its own bit.
    if hasattr(lib, "xkb_keymap_mod_get_mask2"):
        signatures["xkb_keymap_mod_get_mask2"] = (u32, [ptr, u32])
    for name, (restype, argtypes) in signatures.items():
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = restype, argtypes
    _xkbcommon = lib
    return lib


class XkbLabels:
    """What a keymap's keys type, read with libxkbcommon itself."""

    def __init__(self):
        self.lib = xkbcommon()

    # The letter rows of a physical keyboard, by xkb key name.
    ROWS = (("AD", 12), ("AC", 11), ("AB", 10))
    # Every key that carries a printed character, for the symbols below: the
    # number row and the letter rows, plus the odd ones out around them.
    ALL_KEYS = (("AE", 12), ("AD", 12), ("AC", 11), ("AB", 10),
                ("TLDE", 0), ("BKSL", 0), ("LSGT", 0))
    # A dead key produces no character of its own, so xkb_keysym_to_utf32
    # gives nothing for one and the key would go missing from the board. It
    # is a real key in a real place: French keeps its circumflex on AD11,
    # German on the tilde key, Spanish and Swedish each lose two. Leaving a
    # hole in the middle of a row is worse than any answer about what the key
    # should type, so it is drawn with the mark it applies.
    #
    # Ragtop reaches accented letters by holding the base letter, which is a
    # decision already made and not revisited here. This only fills the slot.
    DEAD = {
        "dead_grave": "`", "dead_acute": "\u00b4", "dead_circumflex": "^",
        "dead_tilde": "~", "dead_macron": "\u00af", "dead_breve": "\u02d8",
        "dead_abovedot": "\u02d9", "dead_diaeresis": "\u00a8",
        "dead_abovering": "\u00b0", "dead_doubleacute": "\u02dd",
        "dead_caron": "\u02c7", "dead_cedilla": "\u00b8", "dead_ogonek": "\u02db",
        "dead_horn": "\u031b", "dead_belowdot": "\u0323", "dead_hook": "\u0309",
        "dead_stroke": "/", "dead_currency": "\u00a4",
    }

    # Currency that says nothing about the layout: on the keyboard's pages
    # already, or a generic placeholder nearly every layout carries.
    COMMON_CURRENCY = "$€£¥¢¤"

    # Every key that prints something, by the xkb name for its position. This
    # is what a real keyboard layout is made of: the 60%, 75% and 80% form
    # factors name these positions and the keyboard fills in what the active
    # layout types at each one, so one description draws every layout.
    #
    # LSGT is the extra key an ISO board has beside the left Shift and an ANSI
    # board does not. It is reported when the layout has it and left out when
    # it does not, the way the AltGr key is, and the form factor gives its
    # width back to Shift.
    PRINTED = (["TLDE"] + [f"AE{i:02d}" for i in range(1, 13)]
               + [f"AD{i:02d}" for i in range(1, 13)] + ["BKSL"]
               + [f"AC{i:02d}" for i in range(1, 12)]
               + ["LSGT"] + [f"AB{i:02d}" for i in range(1, 11)])

    def letter_rows(self, keymap_text, group):
        """{"name": layout name, "rows": [[[normal, shifted, altgr, both], ...],
        ...]}, with the keys that type letters. Punctuation keys are left to
        the keyboard's symbol pages. The two AltGr levels are what a physical
        keycap prints in its corner, and are empty where the layout puts
        nothing at that level."""
        lib = self.lib
        # Native objects, freed here: Python's collector never sees them, and
        # a layout switch or a config reload reads labels each time.
        context = lib.xkb_context_new(0)
        keymap = lib.xkb_keymap_new_from_string(context, keymap_text.encode(), 1, 0)
        lib.xkb_context_unref(context)   # the keymap holds its own reference
        if not keymap:
            return None
        try:
            return self._read(keymap, group)
        finally:
            lib.xkb_keymap_unref(keymap)

    def _read(self, keymap, group):
        lib = self.lib

        def char(code, level):
            syms = ctypes.POINTER(ctypes.c_uint32)()
            if lib.xkb_keymap_key_get_syms_by_level(keymap, code, group, level, ctypes.byref(syms)) < 1:
                return ""
            u = lib.xkb_keysym_to_utf32(syms[0])
            if u:
                return chr(u)
            # No character of its own: a dead key, and it still holds a place
            # on the board (see DEAD).
            buf = ctypes.create_string_buffer(64)
            if lib.xkb_keysym_get_name(syms[0], buf, len(buf)) > 0:
                return self.DEAD.get(buf.value.decode(), "")
            return ""

        def deeper(code, level):
            """A key's AltGr character, or "" when there is nothing a cap can
            print there: no character at all, a dead key (which reports none
            of its own), or a combining mark, which needs a letter to sit on
            and draws as a blob by itself."""
            c = char(code, level)
            if not c or not c.isprintable() or c.isspace() or unicodedata.category(c)[0] == "M":
                return ""
            return c

        rows = []
        for prefix, count in self.ROWS:
            row = []
            for i in range(1, count + 1):
                code = lib.xkb_keymap_key_by_name(keymap, f"{prefix}{i:02d}".encode())
                if code == 0xFFFFFFFF:
                    continue
                normal = char(code, 0)
                if normal.isalpha():
                    row.append([normal, char(code, 1) or normal.upper(),
                                deeper(code, 2), deeper(code, 3)])
            rows.append(row)
        name = lib.xkb_keymap_layout_get_name(keymap, group)
        symbols = self._symbols(keymap, group, char)
        letters = self._stray_letters(keymap, char, rows)
        digits = self._digits(keymap, deeper)
        punctuation = self._punctuation(keymap, deeper)
        keys = self._grid(keymap, char, deeper)
        # Every layout Hyprland has configured, in its order, so the keyboard
        # can offer the others. One entry means there is nothing to switch to.
        layouts = []
        for g in range(lib.xkb_keymap_num_layouts(keymap)):
            other = lib.xkb_keymap_layout_get_name(keymap, g)
            layouts.append(localized_layout_name(other.decode() if other else ""))
        return {"name": localized_layout_name(name.decode() if name else ""),
                "rows": rows, "symbols": symbols, "letters": letters,
                "digits": digits, "punctuation": punctuation, "keys": keys,
                "layouts": layouts, "active": group}

    def _stray_letters(self, keymap, char, rows):
        """Letters this layout types that its three letter rows don't carry:
        AZERTY keeps é, è, ç and à on the number row, a German keyboard ß.
        The keyboard puts them behind the letter they belong to, where a
        long press reaches them."""
        lib = self.lib
        on_rows = {c.lower() for row in rows for pair in row for c in pair[:2]}
        out = []
        for prefix, count in self.ALL_KEYS:
            names = [prefix] if count == 0 else [f"{prefix}{i:02d}" for i in range(1, count + 1)]
            for name in names:
                code = lib.xkb_keymap_key_by_name(keymap, name.encode())
                if code == 0xFFFFFFFF:
                    continue
                for level in range(2):
                    c = char(code, level)
                    if not c or not c.isalpha():
                        continue
                    c = c.lower()
                    if c not in on_rows and c not in out:
                        out.append(c)
        return out[:12]

    def _grid(self, keymap, char, deeper):
        """What the active layout types at each printed key position:
        {"AE04": ["4", "$", "", ""], ...}, as [plain, shift, altgr, both].

        The letter rows above are a projection of this, letters only and in
        three rows, which is what the mobile layout draws. A real layout draws
        the board itself, so it needs the positions as they are, including the
        ones no phone keyboard has: the number row with its own symbols, the
        punctuation keys around the letters, and the backslash.

        Shift comes from the keymap and not from upper casing, because a
        number row's shifted level is not the upper case of anything. The two
        deeper levels are what a cap prints in its corner, empty where the
        layout puts nothing there, and a key missing from the layout is left
        out entirely rather than reported blank."""
        lib = self.lib
        out = {}
        for name in self.PRINTED:
            code = lib.xkb_keymap_key_by_name(keymap, name.encode())
            if code == 0xFFFFFFFF:
                continue
            plain = char(code, 0)
            if not plain or not plain.isprintable() or plain.isspace():
                continue
            out[name] = [plain, char(code, 1) or plain, deeper(code, 2), deeper(code, 3)]
        return out

    def _digits(self, keymap, deeper):
        """What else sits on the key that types each digit: {"4": ["$"]} on a
        US layout, {"4": ["'", "{"]} on a French one, where the digit is the
        shifted level and the symbol is the plain one. The keyboard's number
        row is the same ten characters in every layout, so this is the only
        way a hold on one of them can offer what that layout really has
        there."""
        lib = self.lib
        out = {}
        for i in range(1, 13):
            code = lib.xkb_keymap_key_by_name(keymap, f"AE{i:02d}".encode())
            if code == 0xFFFFFFFF:
                continue
            # The first three levels only. What a physical cap prints is the
            # first two, plus the AltGr level, which French and German
            # keyboards do print on the number row ({ [ ] } € and the rest).
            # Above that is the same generic run on every layout (⅛ ⅜ ™ ±)
            # and belongs to no layout in particular.
            levels = [deeper(code, level) for level in range(3)]
            digit = next((c for c in levels if c.isdigit()), "")
            if not digit or digit in out:
                continue
            rest = []
            for c in levels:
                if c and c != digit and not c.isdigit() and c not in rest:
                    rest.append(c)
            if rest:
                out[digit] = rest
        return out

    # The punctuation a hold on the period offers. Brackets are left out (Ps
    # and Pe): they are a pair, they live on the #+= page, and a card of them
    # would crowd out the marks a sentence is actually made of.
    PUNCTUATION_CATEGORIES = ("Po", "Pd", "Pi", "Pf", "Pc")

    def _punctuation(self, keymap, deeper):
        """The punctuation this layout carries, in keyboard order: ¡ and ¿ on
        a Spanish one, « » on a French one, ، ؛ ؟ on an Arabic one, nothing
        a US layout doesn't already have. Punctuation is close to universal
        but not quite, and a layout's own marks are the ones its user cannot
        reach any other way, so the keyboard puts them first (Keyboard.qml,
        punctuationFor)."""
        lib = self.lib
        out = []
        for prefix, count in self.ALL_KEYS:
            names = [prefix] if count == 0 else [f"{prefix}{i:02d}" for i in range(1, count + 1)]
            for name in names:
                code = lib.xkb_keymap_key_by_name(keymap, name.encode())
                if code == 0xFFFFFFFF:
                    continue
                for level in range(4):
                    c = deeper(code, level)
                    if not c or c in out:
                        continue
                    if unicodedata.category(c) in self.PUNCTUATION_CATEGORIES:
                        out.append(c)
        return out[:24]

    def _symbols(self, keymap, group, char):
        """The symbols this layout puts on its keys, in keyboard order: what
        a user of it would look for and not find on a US keyboard. Only the
        first two levels, which is what's printed on the keycaps. The ones
        above that are much the same on every layout (¹ ² ½ ™ ← →) and say
        nothing about it. A national currency is the exception: it sits
        deeper, and it's exactly what that layout's user wants."""
        lib = self.lib
        found, currency = [], []
        for prefix, count in self.ALL_KEYS:
            names = [prefix] if count == 0 else [f"{prefix}{i:02d}" for i in range(1, count + 1)]
            for name in names:
                code = lib.xkb_keymap_key_by_name(keymap, name.encode())
                if code == 0xFFFFFFFF:
                    continue
                for level in range(4):
                    c = char(code, level)
                    if not c or c.isspace() or c.isalpha() or not c.isprintable():
                        continue
                    kind = unicodedata.category(c)
                    # Not digits (the keyboard has its own row of those, and a
                    # script's own digits among the punctuation only confuse
                    # it) and not combining marks, which need a letter to sit
                    # on and draw as a stray blob alone on a key.
                    if kind[0] == "M" or kind == "Nd":
                        continue
                    if level < 2 and c not in found:
                        found.append(c)
                    elif (unicodedata.category(c) == "Sc" and c not in self.COMMON_CURRENCY
                          and c not in currency):
                        currency.append(c)
        # The keyboard picks what it can use. This is only what the layout
        # has, bounded so a strange keymap can't flood the line.
        return (found + [c for c in currency if c not in found])[:48]


def xkb_args(names):
    return [arg for key, value in names.items() if value for arg in (f"--{key}", value)]


class Keymap:
    """The keymap text plus lookups of which key types what."""

    def __init__(self, names, group):
        self.names = names
        self.group = group
        self.base = subprocess.run([f"{XKB}/xkbcli-compile-keymap", *xkb_args(names)],
                                   capture_output=True, text=True, timeout=10, check=True).stdout
        self.extras = {}      # keysym name -> key name, oldest use first
        self.lookups = {}
        self.lock = threading.Lock()
        # Held while the compiled keymap is read, and while it is freed: the
        # warming thread may still be reading it when a reload replaces it.
        self.native = threading.Lock()
        self.compiled = None
        keycodes = self._section("xkb_keycodes")
        codes = {m.group(1): int(m.group(2)) for m in re.finditer(r"<([^>]+)>\s*=\s*(\d+);", keycodes)}
        aliases = {m.group(1): m.group(2) for m in re.finditer(r"alias\s*<([^>]+)>\s*=\s*<([^>]+)>;", keycodes)}
        with_symbols = {aliases.get(m.group(1), m.group(1))
                        for m in re.finditer(r"key\s*<([^>]+)>", self._section("xkb_symbols"))}
        # Spare keys as (name, evdev keycode). Evdev codes are xkb's minus 8.
        self.spare = sorted(((name, code - 8) for name, code in codes.items()
                             if code <= MAX_KEYCODE and name not in with_symbols), key=lambda k: k[1])
        self.spare_codes = dict(self.spare)
        self._index_levels()

    def _index_levels(self):
        """Every level that types exactly one keysym, by that keysym, read
        from the keymap in this process. Asking a tool instead put each
        character on its command line, which any local user can read, and a
        password typed on this keyboard goes through here."""
        lib = self.xkb = xkbcommon()
        context = lib.xkb_context_new(0)
        keymap = lib.xkb_keymap_new_from_string(context, self.base.encode(), 1, 0)
        lib.xkb_context_unref(context)   # the keymap holds its own reference
        if not keymap:
            raise RuntimeError("libxkbcommon could not read the keymap")
        self.compiled = keymap
        get_mask = getattr(lib, "xkb_keymap_mod_get_mask2", None)
        self.mod_masks = []
        for mod in range(lib.xkb_keymap_num_mods(keymap)):
            name = lib.xkb_keymap_mod_get_name(keymap, mod)
            mask = get_mask(keymap, mod) if get_mask else 1 << mod
            self.mod_masks.append(((name or b"").decode(), mask))
        self.levels = {}
        syms = ctypes.POINTER(ctypes.c_uint32)()
        for code in range(lib.xkb_keymap_min_keycode(keymap), lib.xkb_keymap_max_keycode(keymap) + 1):
            if not lib.xkb_keymap_key_get_name(keymap, code):
                continue
            for layout in range(lib.xkb_keymap_num_layouts_for_key(keymap, code)):
                for level in range(lib.xkb_keymap_num_levels_for_key(keymap, code, layout)):
                    if lib.xkb_keymap_key_get_syms_by_level(keymap, code, layout, level, ctypes.byref(syms)) == 1:
                        self.levels.setdefault(syms[0], []).append((code, layout, level))

    def _keysym(self, target, keysym):
        """The keysym for a character, or for a keysym name, read the way
        xkbcli-how-to-type reads its argument. 0 for none."""
        lib = self.xkb
        if not keysym:
            codepoint = None
            if len(target) == 1:
                codepoint = ord(target)
            else:
                raw, bases = (target[2:], (16,)) if target.startswith("U+") else (target, (10, 16))
                for base in bases:
                    try:
                        codepoint = int(raw, base)
                        break
                    except ValueError:
                        pass
                if codepoint is not None and not 0 <= codepoint <= 0x10FFFF:
                    codepoint = None
            if codepoint is not None:
                return lib.xkb_utf32_to_keysym(codepoint)
        sym = lib.xkb_keysym_from_name(target.encode(), 0)
        if not sym and target.isdigit():
            sym = int(target)
        return sym

    def _positions(self, sym):
        """(xkb keycode, layout index, level, modifier names) for each way to
        type a keysym, one per modifier combination that reaches its level."""
        lib, keymap = self.xkb, self.compiled
        masks = (ctypes.c_uint32 * 100)()
        for code, layout, level in self.levels.get(sym, ()):
            count = lib.xkb_keymap_key_get_mods_for_level(keymap, code, layout, level, masks, len(masks))
            for i in range(count):
                mask = masks[i]
                yield code, layout, level, [name for name, m in self.mod_masks if mask & m == m]

    def _types_here(self, code, level, sym):
        """Whether `code` at `level` types `sym` in the active layout too."""
        syms = ctypes.POINTER(ctypes.c_uint32)()
        n = self.xkb.xkb_keymap_key_get_syms_by_level(self.compiled, code, self.group, level, ctypes.byref(syms))
        return n == 1 and syms[0] == sym

    def _section(self, name):
        start = self.base.index(name)
        return self.base[start:self.base.index("\n};", start)]

    def text(self):
        """The keymap, with a key for each extra keysym."""
        if not self.extras:
            return self.base
        syms = "".join(f"\tkey <{name}> {{ [ {sym} ] }};\n" for sym, name in self.extras.items())
        return self._insert(self.base, "xkb_symbols", syms)

    @staticmethod
    def _insert(text, section, lines):
        start = text.index(section)
        end = text.index("\n};", start)
        return text[:end + 1] + lines + text[end + 1:]

    def lookup(self, target, keysym=False):
        """(evdev keycode, modifiers) typing a character or keysym in the
        active layout, or None."""
        key = (target, keysym)
        with self.lock:
            if key in self.lookups:
                return self.lookups[key]
        with self.native:
            if self.compiled is None:
                return None     # closed: replaced by a reload
            best = self._find(target, keysym)
        with self.lock:
            self.lookups[key] = best
        return best

    def close(self):
        """Free the compiled keymap, once nothing is reading it."""
        with self.native:
            if self.compiled:
                self.xkb.xkb_keymap_unref(self.compiled)
                self.compiled = None

    def _find(self, target, keysym):
        best = fallback = None
        # A named key like BackSpace, Return or space is the same key in every
        # layout, and how-to-type says so once, under the first one. Asking
        # only for lines from the active group therefore finds nothing for
        # them as soon as the active layout is not the first configured one,
        # which left every one of those keys dead on a second layout. Those
        # may take a line from any group. A character never may: the same
        # keycode types something else in each group.
        #
        # The same goes for any key, named or not, that types the same thing
        # in the active layout as in the one it is listed under: space is a
        # character to "type", and on a second layout it was not found, so
        # it went through a spare key and replaced the virtual keyboard in
        # the middle of a word.
        shared = keysym and len(target) > 1
        sym = self._keysym(target, keysym)
        for code, layout, level, names in self._positions(sym):
            mods = {HOW_TO_TYPE_MODS.get(x, x.lower()) for x in names} - {None}
            if "lock" in mods:
                continue  # Caps Lock levels duplicate Shift ones
            # A modifier the helper cannot press, such as the fifth level
            # Ergo-L keeps its accents behind, makes this way of typing it
            # no way at all. Pressing it raised a KeyError, not the
            # ValueError the helper catches, and killed it mid-word. With no
            # other way, the character goes through a spare key instead.
            if mods - set(MOD_KEYSYMS):
                continue
            candidate = (code - 8, mods)
            if layout == self.group:
                if best is None or len(mods) < len(best[1]):
                    best = candidate
            elif (shared or self._types_here(code, level, sym)) \
                    and (fallback is None or len(mods) < len(fallback[1])):
                fallback = candidate
        return best if best is not None else fallback

    def extra_key(self, char):
        """(evdev keycode, keymap changed) for a spare key typing `char`; the
        caller re-uploads the keymap if it changed."""
        sym = f"U{ord(char):04X}"
        if sym in self.extras:
            self.extras[sym] = self.extras.pop(sym)  # now the most recent
            return self.spare_codes[self.extras[sym]], False
        if not self.spare:
            raise ValueError(f"can't type {char!r}: this keymap has no spare keys")
        if len(self.extras) < len(self.spare):
            name = self.spare[len(self.extras)][0]
        else:
            name = self.extras.pop(next(iter(self.extras)))  # reuse the oldest
        self.extras[sym] = name
        return self.spare_codes[name], True

    def warm(self):
        """Look up the common characters ahead of first use."""
        for ch in PRINTABLE_ASCII:
            self.lookup(ch)


class FcitxRoute:
    """Keys sent through fcitx5's on-screen keyboard interface rather than
    as a Wayland keyboard.

    While a composing input method is on, Mozc or Pinyin, fcitx5 hands its
    candidates to the on-screen keyboard only as long as it is in on-screen
    keyboard mode, and the first key it sees from any keyboard device ends
    that mode. Keys that come through here are the on-screen keyboard's own,
    so the mode holds and the candidates keep coming (fcitx-osk-bridge.py).
    A key fcitx5 does not use is passed on to the application by fcitx5
    itself, through its own virtual keyboard, which is why the real keycode
    goes with it.

    Shortcuts never come this way: a key with Ctrl, Alt or Super goes as a
    Wayland key, so Hyprland's bindings see it as they always have."""

    SHORTCUT = {"ctrl", "alt", "super"}

    def __init__(self):
        from gi.repository import Gio  # only needed once a route is asked for
        self.gio = Gio
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)

    def key(self, keysym, keycode, mods, release):
        """Send one press or release. False when fcitx5 could not take it,
        so the caller sends it the other way instead of losing it."""
        from gi.repository import GLib
        state = 0
        for m in mods:
            state |= MOD_BITS[m]
        try:
            self.bus.call_sync("org.fcitx.Fcitx5", "/virtualkeyboard",
                               "org.fcitx.Fcitx5.VirtualKeyboardBackend1", "ProcessKeyEvent",
                               GLib.Variant("(uuubu)", (keysym, keycode, state, release, 0)),
                               None, self.gio.DBusCallFlags.NO_AUTO_START, 500, None)
        except GLib.Error:
            return False
        return True


class Keyboard:
    def __init__(self):
        self.display = Display()
        self.display.connect()
        registry = self.display.get_registry()
        self.seat = None
        self.manager = None
        self.display.handlers[registry.id] = (
            lambda opcode, payload: self._global(registry, opcode, payload))
        self.display.roundtrip()
        if not self.seat or not self.manager:
            sys.exit("the compositor has no virtual keyboard support")
        self.vk = None
        self.start = time.monotonic()
        self.held = set()     # sticky modifiers
        self.down = {}        # keysym -> (keycode, modifiers) for held keys
        self.fcitx = None     # a FcitxRoute while keys go through fcitx5
        self.fcitx_down = {}  # keysym -> (keysym value, keycode, modifiers)
        self.reload()

    def _global(self, registry, opcode, payload):
        if opcode != Registry.GLOBAL:
            return  # global_remove: Hyprland keeps its seat and the manager for the session
        (name,) = struct.unpack_from("=I", payload)
        interface = _string(payload, 4)
        if interface == "wl_seat" and not self.seat:
            self.seat = registry.bind(name, interface, 1, Seat)
        elif interface == "zwp_virtual_keyboard_manager_v1" and not self.manager:
            self.manager = registry.bind(name, interface, 1, VirtualKeyboardManager)

    def reload(self):
        names, group = hyprland_layout()
        old, self.keymap = getattr(self, "keymap", None), Keymap(names, group)
        if old:
            old.close()
        self._new_device()
        threading.Thread(target=self.keymap.warm, daemon=True).start()
        try:
            labels = XkbLabels().letter_rows(self.keymap.base, group)
        except OSError:
            labels = None  # no libxkbcommon to read: the keyboard keeps its US labels
        if labels:
            # The layout's xkb name, "us" or "gb", for what depends on the
            # language rather than on the keys: the name above is translated.
            codes = names.get("layout", "").split(",")
            labels["code"] = codes[group].strip() if group < len(codes) else ""
            # And its variant, which can change the language: ca is French
            # Canadian and ca(eng) is English.
            variants = names.get("variant", "").split(",")
            labels["variant"] = variants[group].strip() if group < len(variants) else ""
            print("labels " + json.dumps(labels, ensure_ascii=False), flush=True)

    def _new_device(self):
        """Replace the virtual keyboard with one carrying the current keymap.
        A new device rather than a new keymap on the old one, because fcitx5,
        which every key passes through on Omarchy, only reads a keyboard's
        keymap when it first sees the keyboard."""
        for keysym in list(self.down):
            self.key_up(keysym)
        if self.vk is not None:
            self.vk.destroy()
        self.vk = self.manager.create_virtual_keyboard(self.seat)
        self._upload()

    def _upload(self):
        text = self.keymap.text().encode() + b"\0"
        fd = os.memfd_create("ragtop-keymap", os.MFD_CLOEXEC)
        os.write(fd, text)
        self.vk.keymap(KEYMAP_FORMAT_XKB_V1, fd, len(text))
        os.close(fd)
        self._send_mods()
        self.display.roundtrip()

    def _time(self):
        return int((time.monotonic() - self.start) * 1000)

    def _send_mods(self, extra=()):
        mask = 0
        for m in set(self.held) | set(extra):
            mask |= MOD_BITS[m]
        for _, mods in self.down.values():
            for m in mods:
                mask |= MOD_BITS[m]
        # The active layout goes in as the locked group.
        self.vk.modifiers(mask, 0, 0, self.keymap.group)

    def _mod_codes(self, mods):
        codes = []
        for m in sorted(mods):
            found = self.keymap.lookup(MOD_KEYSYMS[m], keysym=True)
            if found:
                codes.append(found[0])
        return codes

    def _press(self, code, mods):
        # Press the modifier keys too, like a physical keyboard, as well as
        # sending the modifier state, which the protocol leaves to clients.
        for c in self._mod_codes(mods):
            self.vk.key(self._time(), c, PRESSED)
        self._send_mods(mods)
        self.vk.key(self._time(), code, PRESSED)

    def _release(self, code, mods):
        self.vk.key(self._time(), code, RELEASED)
        for c in reversed(self._mod_codes(mods)):
            self.vk.key(self._time(), c, RELEASED)
        self._send_mods()

    def _find(self, target, keysym):
        found = self.keymap.lookup(target, keysym=keysym)
        if not found and keysym and len(target) == 1:
            # A plain character given where a key name was expected, e.g. "-"
            # in a Ctrl combo: the key that types it.
            found = self.keymap.lookup(target)
        if found:
            return found
        if keysym:
            raise ValueError(f"no key for {target} in this layout")
        code, changed = self.keymap.extra_key(target)
        if changed:
            self._new_device()
        return code, set()

    def _fcitx_press(self, target, keysym, found, mods, release=True):
        """Press (and by default release) a key through fcitx5, when that is
        the route and the key is not a shortcut. False when it went nowhere
        and is still to be sent."""
        if self.fcitx is None or not found or (mods | self.held) & FcitxRoute.SHORTCUT:
            return False
        sym = self.keymap._keysym(target, keysym)
        code = found[0] + 8  # fcitx5 counts in xkb keycodes, evdev's plus 8
        mods = mods | self.held
        if not self.fcitx.key(sym, code, mods, False):
            return False
        if release:
            self.fcitx.key(sym, code, mods, True)
        else:
            self.fcitx_down[target] = (sym, code, mods)
        return True

    def type(self, text):
        for ch in text:
            found = self.keymap.lookup(ch)
            if found and self._fcitx_press(ch, False, found, set(found[1]) - self.held):
                continue
            code, mods = self._find(ch, keysym=False)
            mods = set(mods) - self.held
            self._press(code, mods)
            self._release(code, mods)

    def key(self, keysym, mods):
        code, needed = self._find(keysym, keysym=True)
        mods = set(mods) | needed
        if self._fcitx_press(keysym, True, (code, needed), mods):
            return
        self._press(code, mods)
        self._release(code, mods)

    def key_down(self, keysym, mods):
        if keysym in self.down or keysym in self.fcitx_down:
            return
        code, needed = self._find(keysym, keysym=True)
        mods = set(mods) | needed
        if self._fcitx_press(keysym, True, (code, needed), mods, release=False):
            return
        self.down[keysym] = (code, mods)
        self._press(code, mods)

    def key_up(self, keysym):
        if keysym in self.fcitx_down:
            sym, code, mods = self.fcitx_down.pop(keysym)
            self.fcitx.key(sym, code, mods, True)
            return
        if keysym not in self.down:
            raise ValueError(f"{keysym} isn't held")
        code, mods = self.down.pop(keysym)
        self._release(code, mods)

    def release_all(self):
        for keysym in list(self.fcitx_down) + list(self.down):
            self.key_up(keysym)
        self.held.clear()
        self._send_mods()

    def handle(self, line):
        cmd, _, rest = line.partition(" ")
        parts = rest.split()
        if cmd == "type":
            self.type(rest)
        elif cmd in ("key", "down"):
            bad = [m for m in parts[1:] if m not in MOD_KEYSYMS]
            if not parts or bad:
                raise ValueError(f"usage: {cmd} <keysym> [shift|ctrl|alt|super|altgr ...]")
            (self.key if cmd == "key" else self.key_down)(parts[0], parts[1:])
        elif cmd == "up" and len(parts) == 1:
            self.key_up(parts[0])
        elif cmd in ("hold", "release") and rest in MOD_KEYSYMS:
            (self.held.add if cmd == "hold" else self.held.discard)(rest)
            self._send_mods()
        elif cmd == "route" and rest in ("fcitx", "wayland"):
            # A key held down goes up the way it went down.
            for keysym in list(self.fcitx_down):
                self.key_up(keysym)
            try:
                self.fcitx = FcitxRoute() if rest == "fcitx" else None
            except Exception as e:
                self.fcitx = None
                raise ValueError(f"can't reach fcitx5: {type(e).__name__}")
        elif cmd == "forget":
            # Which characters were looked up, and which have spare keys,
            # says which were typed, a password's among them, if not in what
            # order. The keyboard holds the device until a key is up again.
            self.keymap.lookups.clear()
            threading.Thread(target=self.keymap.warm, daemon=True).start()
            if self.keymap.extras and not self.down and not self.fcitx_down:
                self.keymap.extras.clear()
                self._new_device()
        elif cmd == "reload":
            self.release_all()
            self.reload()
        elif cmd == "quit":
            return False
        else:
            raise ValueError(f"unknown command: {line}")
        self.display.roundtrip()
        return True


def dry_run(log):
    """--dry-run <file>: log each command with when it arrived, and send nothing."""
    print("ready", flush=True)
    with open(log, "a", buffering=1) as out:
        for line in sys.stdin:
            out.write(f"{time.time():.3f} {line}")
            print("ok", flush=True)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--dry-run":
        return dry_run(sys.argv[2])
    # Bindings an older Ragtop generated here for pywayland, no longer used.
    shutil.rmtree(os.path.expanduser("~/.local/state/ragtop/protocol-bindings"),
                  ignore_errors=True)
    kb = None
    status = 0
    ready = False
    try:
        # Starting up is in here too. A keyboard that fails to start has
        # already connected, so it has to leave by the same door.
        kb = Keyboard()
        print("ready", flush=True)
        ready = True
        for line in sys.stdin:
            line = line.rstrip("\n")
            if not line:
                continue
            try:
                if not kb.handle(line):
                    break
                print("ok", flush=True)
            except ValueError as e:
                print(f"error: {e}", flush=True)
    except BaseException as e:
        status = 1
        try:
            if isinstance(e, SystemExit):
                if e.code not in (None, 0):
                    print(e.code, file=sys.stderr, flush=True)
                else:
                    status = 0
            elif not isinstance(e, KeyboardInterrupt):
                if ready:
                    # Only where, never the message: past "ready" it can
                    # carry what was being typed, which may be a password,
                    # and stderr ends up in the journal.
                    where = traceback.extract_tb(e.__traceback__)[-1]
                    print(f"{type(e).__name__} at line {where.lineno}, in {where.name}",
                          file=sys.stderr, flush=True)
                else:
                    traceback.print_exc()
        except Exception:
            pass
    finally:
        try:
            # Never leave a key or modifier stuck down.
            if kb is not None:
                kb.release_all()
                kb.vk.destroy()
                kb.display.roundtrip()
            sys.stdout.flush()
        except Exception:
            pass  # e.g. BrokenPipeError: the shell that read us has exited
        # Leave at once with the status worked out above, without Python's
        # own teardown. The compositor cleans up after the socket.
        os._exit(status)


if __name__ == "__main__":
    main()
