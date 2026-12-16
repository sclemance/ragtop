#!/bin/bash
# keyboard-helper.py's own Wayland client, which stands in for pywayland so
# that the keyboard needs no package Omarchy doesn't ship. Each test runs the
# helper's Keyboard against a fake compositor on a socket in the sandbox and
# checks the requests that arrive, byte for byte where it matters: the
# registry binds, the keymap with its fd, keys and modifiers, the syncs and
# the reuse of ids the compositor has freed.
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

make_sandbox "$old_omarchy"

# A fake compositor in a thread, `log` the requests it has read, as
# (object kind, request, arguments), and `kb` the helper's Keyboard on it,
# with the US layout and no hyprctl.
read -r -d '' prelude <<'PY'
import array, importlib.util, os, socket, struct, sys, threading
spec = importlib.util.spec_from_file_location("helper", sys.argv[1])
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
h.hyprland_layout = lambda: ({"rules": "", "model": "", "layout": "us", "variant": "", "options": ""}, 0)

path = os.path.join(os.environ["XDG_RUNTIME_DIR"], "wayland-test")
os.environ["WAYLAND_DISPLAY"] = "wayland-test"
if os.path.exists(path):
    os.unlink(path)  # the previous test's
server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
server.bind(path)
server.listen(1)
log = []
FAIL_ON = os.environ.get("FAIL_ON", "")
GLOBALS = [(1, "wl_output", 4), (2, "wl_seat", 7), (3, "zwp_virtual_keyboard_manager_v1", 1)]

def string(s):
    b = s.encode() + b"\0"
    return struct.pack("=I", len(b)) + b + b"\0" * (-len(b) % 4)

def compositor():
    conn, _ = server.accept()
    kinds = {1: "display"}
    buf, fds = b"", []
    def send(oid, opcode, body=b""):
        conn.sendall(struct.pack("=II", oid, (8 + len(body)) << 16 | opcode) + body)
    while True:
        got = array.array("i")
        data, anc, _, _ = conn.recvmsg(65536, socket.CMSG_SPACE(64))
        for _, _, extra in anc:
            got.frombytes(extra[:len(extra) - len(extra) % 4])
        fds.extend(got)
        if not data:
            return
        buf += data
        while len(buf) >= 8:
            oid, word = struct.unpack_from("=II", buf)
            size, op = word >> 16, word & 0xFFFF
            if len(buf) < size:
                break
            p, buf = buf[8:size], buf[size:]
            kind = kinds.get(oid)
            if kind == "display" and op == 1:
                (new,) = struct.unpack("=I", p)
                kinds[new] = "registry"
                for name, iface, version in GLOBALS:
                    send(new, 0, struct.pack("=I", name) + string(iface) + struct.pack("=I", version))
                log.append(("display", "get_registry", new))
            elif kind == "display" and op == 0:
                (new,) = struct.unpack("=I", p)
                send(new, 0, struct.pack("=I", 0))
                send(1, 1, struct.pack("=I", new))
                log.append(("display", "sync", new))
            elif kind == "registry":
                name, length = struct.unpack_from("=II", p)
                iface = p[8:8 + length - 1].decode()
                version, new = struct.unpack_from("=II", p, 8 + length + (-length % 4))
                kinds[new] = iface
                log.append(("registry", "bind", (name, iface, version, new)))
            elif kind == "zwp_virtual_keyboard_manager_v1":
                seat, new = struct.unpack("=II", p)
                kinds[new] = "vk"
                log.append(("manager", "create", (kinds.get(seat), new)))
            elif kind == "vk":
                args = struct.unpack("=%dI" % (len(p) // 4), p)
                if op == 0:
                    fd = fds.pop(0)
                    text = os.pread(fd, args[1], 0)
                    os.close(fd)
                    log.append(("vk", "keymap", (args[0], args[1], text[:10], text[-1:])))
                elif op == 1:
                    log.append(("vk", "key", args[1:]))
                elif op == 2:
                    log.append(("vk", "modifiers", args))
                elif op == 3:
                    log.append(("vk", "destroy", oid))
                    kinds.pop(oid)
                    send(1, 1, struct.pack("=I", oid))
                if FAIL_ON == "key" and op == 1:
                    send(1, 0, struct.pack("=II", oid, 2) + string("bad key"))
            else:
                log.append((kind, op, p))

threading.Thread(target=compositor, daemon=True).start()
kb = h.Keyboard()
PY

# wayland <python>: runs the snippet after the prelude. Leaves stdout in $out,
# less the labels line the helper prints for the keyboard.
wayland() {
  out=$(sandboxed "$@" /usr/bin/python3 -c "$prelude
$WL" "$tests_dir/../keyboard-helper.py" 2>&1 | grep -v '^labels ')
}

# The binds go out while the registry's first sync (3) is answered, and the
# keyboard takes id 3 once the compositor has freed it.
binds_the_seat_and_the_manager() {
  WL='
print([e for e in log if e[1] in ("get_registry", "bind", "create")])' wayland
  assert_equal "$out" "[('display', 'get_registry', 2), ('registry', 'bind', (2, 'wl_seat', 1, 4)), ('registry', 'bind', (3, 'zwp_virtual_keyboard_manager_v1', 1, 5)), ('manager', 'create', ('wl_seat', 3))]"
}

sends_the_keymap_through_an_fd() {
  WL='
fmt, size, head, last = next(e[2] for e in log if e[1] == "keymap")
print(fmt, size > 1000, head, last)' wayland
  assert_equal "$out" "1 True b'xkb_keymap' b'\\x00'"
}

types_keys_with_modifiers() {
  WL='
del log[:]
kb.handle("key a shift")
print([e[1:] for e in log if e[1] in ("key", "modifiers")])' wayland
  assert_equal "$out" "[('key', (42, 1)), ('modifiers', (1, 0, 0, 0)), ('key', (30, 1)), ('key', (30, 0)), ('key', (42, 0)), ('modifiers', (0, 0, 0, 0))]"
}

# Every command ends with a sync, so ids the compositor frees have to be
# used again, or its table of this client's objects grows with each key.
reuses_freed_ids() {
  WL='
for _ in range(500):
    kb.handle("hold shift")
kb.handle("reload")
ids = [e[2] for e in log if e[1] == "sync"] + [e[2][1] for e in log if e[1] == "create"]
print(len(ids) > 500, max(ids) <= 8)' wayland
  assert_equal "$out" "True True"
}

# A protocol error is the compositor's last word: it ends the helper rather
# than leave it typing into a connection that is closing.
a_protocol_error_is_raised() {
  WL='
try:
    kb.handle("key a")
    print("no error")
except h.WaylandError as e:
    print(e)' wayland FAIL_ON=key
  assert_equal "$out" "protocol error 2 on object 3: bad key"
}

run_test "wayland client: binds the seat and the virtual keyboard manager" binds_the_seat_and_the_manager
run_test "wayland client: sends the keymap through an fd, whole and NUL-terminated" sends_the_keymap_through_an_fd
run_test "wayland client: presses keys and modifiers as pywayland did" types_keys_with_modifiers
run_test "wayland client: reuses the ids the compositor frees" reuses_freed_ids
run_test "wayland client: a protocol error from the compositor is raised" a_protocol_error_is_raised
finish
