# Circle for the Pimoroni Tufty 2350.
# Stock Badgeware firmware: advertise, scan, one connection, fixed reply rule.
# Messages are plaintext. This app does not run a model.

import os
import sys
import time

import bluetooth
from machine import WDT

APP_DIR = "/system/apps/circle"
try:
    os.chdir(APP_DIR)
except OSError:
    APP_DIR = "."
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import badge_policy  # noqa: E402
import circle_protocol as proto  # noqa: E402
import store  # noqa: E402

_IRQ_CENTRAL_CONNECT = 1
_IRQ_CENTRAL_DISCONNECT = 2
_IRQ_GATTS_WRITE = 3
_IRQ_SCAN_RESULT = 5
_IRQ_SCAN_DONE = 6
_IRQ_PERIPHERAL_CONNECT = 7
_IRQ_PERIPHERAL_DISCONNECT = 8
_IRQ_GATTC_SERVICE_RESULT = 9
_IRQ_GATTC_SERVICE_DONE = 10
_IRQ_GATTC_CHARACTERISTIC_RESULT = 11
_IRQ_GATTC_CHARACTERISTIC_DONE = 12
_IRQ_GATTC_DESCRIPTOR_RESULT = 13
_IRQ_GATTC_DESCRIPTOR_DONE = 14
_IRQ_GATTC_WRITE_DONE = 17
_IRQ_GATTC_NOTIFY = 18

_FLAG_WRITE = 0x0008
_FLAG_WRITE_NO_RESPONSE = 0x0004
_FLAG_NOTIFY = 0x0010

CCCD_UUID = bluetooth.UUID(0x2902)
SERVICE = bluetooth.UUID(proto.SERVICE_UUID)
RX_DEF = (bluetooth.UUID(proto.RX_UUID), _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE)
TX_DEF = (bluetooth.UUID(proto.TX_UUID), _FLAG_NOTIFY)

HELLO_EVERY_MS = 20000
CONNECT_TIMEOUT_MS = 8000
EXCHANGE_TIMEOUT_MS = 6000

badge.mode(HIRES)
W, H = screen.width, screen.height

circle_id = store.load_or_create_id(os.urandom)
history = store.load_store()
status = "starting"
last_line = "no messages yet"
nearby = {}
events = []

ble = bluetooth.BLE()
ble.active(True)
((rx_handle, tx_handle),) = ble.gatts_register_services(((SERVICE, (RX_DEF, TX_DEF)),))
ble.gatts_set_buffer(rx_handle, proto.MAX_FRAGMENT)
ble.gatts_set_buffer(tx_handle, proto.MAX_FRAGMENT)

conn = None
role = None  # "peripheral" or "central"
reasm = proto.Reassembler()
pending_tx = []
write_queue = []
write_waiting = False
rx_handle_remote = None
tx_handle_remote = None
cccd_handle = None
svc_start = None
svc_end = None
subscribed = False
exchange_deadline = 0
connect_deadline = 0
last_hello = 0
want_chat = None
connecting_addr = None

try:
    wdt = WDT(timeout=8000)
except Exception:
    wdt = None


def feed():
    if wdt is not None:
        wdt.feed()


def uuid_le(uuid_text):
    raw = proto.id_from_hex(uuid_text)
    out = bytearray(16)
    for i in range(16):
        out[i] = raw[15 - i]
    return bytes(out)


def adv_payload():
    return bytes((2, 0x01, 0x06, 17, 0x07)) + uuid_le(proto.SERVICE_UUID)


def advertise():
    try:
        ble.gap_advertise(100000, adv_data=adv_payload(), connectable=True)
    except OSError:
        pass


def start_scan():
    try:
        ble.gap_scan(0, 30000, 30000, True)
    except OSError:
        pass


def stop_scan():
    try:
        ble.gap_scan(None)
    except OSError:
        pass


def new_id():
    return os.urandom(16)


def enqueue(item):
    events.append(item)


def irq(event, data):
    if event == _IRQ_CENTRAL_CONNECT:
        enqueue(("central_connect", data[0]))
    elif event == _IRQ_CENTRAL_DISCONNECT:
        enqueue(("disconnect", data[0]))
    elif event == _IRQ_GATTS_WRITE:
        if data[1] == rx_handle:
            enqueue(("rx", bytes(ble.gatts_read(rx_handle))))
    elif event == _IRQ_SCAN_RESULT:
        addr_type, addr, adv_type, rssi, adv_data = data
        enqueue(("scan", addr_type, bytes(addr), adv_type, rssi, bytes(adv_data)))
    elif event == _IRQ_SCAN_DONE:
        enqueue(("scan_done",))
    elif event == _IRQ_PERIPHERAL_CONNECT:
        enqueue(("peripheral_connect", data[0]))
    elif event == _IRQ_PERIPHERAL_DISCONNECT:
        enqueue(("disconnect", data[0]))
    elif event == _IRQ_GATTC_SERVICE_RESULT:
        enqueue(("service", data[0], data[1], data[2], bluetooth.UUID(data[3])))
    elif event == _IRQ_GATTC_SERVICE_DONE:
        enqueue(("service_done", data[0], data[1]))
    elif event == _IRQ_GATTC_CHARACTERISTIC_RESULT:
        enqueue(("char", data[0], data[2], bluetooth.UUID(data[4])))
    elif event == _IRQ_GATTC_CHARACTERISTIC_DONE:
        enqueue(("char_done", data[0], data[1]))
    elif event == _IRQ_GATTC_DESCRIPTOR_RESULT:
        enqueue(("desc", data[0], data[1], bluetooth.UUID(data[2])))
    elif event == _IRQ_GATTC_DESCRIPTOR_DONE:
        enqueue(("desc_done", data[0]))
    elif event == _IRQ_GATTC_WRITE_DONE:
        enqueue(("write_done", data[2]))
    elif event == _IRQ_GATTC_NOTIFY:
        enqueue(("notify", bytes(data[2])))


def adv_has_service(adv_data):
    target = uuid_le(proto.SERVICE_UUID)
    i = 0
    while i < len(adv_data):
        length = adv_data[i]
        if length == 0 or i + length >= len(adv_data) + 1:
            break
        kind = adv_data[i + 1]
        value = adv_data[i + 2 : i + 1 + length]
        if kind in (0x06, 0x07):
            offset = 0
            while offset + 16 <= len(value):
                if value[offset : offset + 16] == target:
                    return True
                offset += 16
        i += 1 + length
    return False


def remember_message(message):
    global history, last_line
    record = {
        "message_id": proto.id_to_hex(message.message_id),
        "sender_id": proto.id_to_hex(message.sender_id),
        "kind": message.kind,
        "body": message.body,
    }
    history, added = store.remember(history, record)
    if added:
        last_line = message.body if message.body else "(empty)"
    return added


def queue_envelope(envelope):
    fragments = proto.fragment_bytes(envelope)
    if role == "central":
        for fragment in fragments:
            write_queue.append(fragment)
    elif role == "peripheral" and conn is not None:
        for fragment in fragments:
            pending_tx.append(fragment)


def send_message(kind, recipient, body, broadcast=False):
    message = proto.Message(kind, circle_id, proto.ZERO_ID if broadcast else recipient, new_id(), body, broadcast)
    queue_envelope(proto.encode_message(message))


def handle_complete(raw):
    try:
        message = proto.decode_message(raw)
    except proto.ProtocolError:
        return
    if message.sender_id == circle_id:
        return
    if not message.addressed_to(circle_id):
        return
    added = remember_message(message)
    if not added:
        return
    decision = badge_policy.decide_badge(message)
    if decision.reply:
        send_message(proto.KIND_REPLY, message.sender_id, decision.text, False)


def pump_peripheral_tx():
    if role != "peripheral" or conn is None:
        return
    while pending_tx:
        fragment = pending_tx[0]
        try:
            ble.gatts_notify(conn, tx_handle, fragment)
        except OSError:
            return
        pending_tx.pop(0)


def pump_central_tx():
    global write_waiting
    if role != "central" or conn is None or rx_handle_remote is None or write_waiting:
        return
    if not write_queue:
        return
    fragment = write_queue[0]
    try:
        ble.gattc_write(conn, rx_handle_remote, fragment, 1)
        write_waiting = True
    except OSError:
        pass


def resume_radio():
    global status
    advertise()
    start_scan()
    status = "looking"


def disconnect():
    if conn is not None:
        try:
            ble.gap_disconnect(conn)
        except OSError:
            pass


def begin_connect(addr_type, addr):
    global connecting_addr, connect_deadline, status, role
    if conn is not None or connecting_addr is not None:
        return
    stop_scan()
    try:
        ble.gap_advertise(None)
    except OSError:
        pass
    connecting_addr = (addr_type, addr)
    connect_deadline = time.ticks_add(time.ticks_ms(), CONNECT_TIMEOUT_MS)
    role = "central"
    status = "connecting"
    try:
        ble.gap_connect(addr_type, addr)
    except OSError:
        connecting_addr = None
        role = None
        resume_radio()


def on_event(item):
    global conn, role, status, svc_start, svc_end, rx_handle_remote
    global tx_handle_remote, cccd_handle, subscribed, write_waiting
    global connecting_addr, exchange_deadline, last_hello
    kind = item[0]
    now = time.ticks_ms()
    if kind == "scan":
        addr_type, addr, adv_type, rssi, adv_data = item[1], item[2], item[3], item[4], item[5]
        if adv_type in (0, 1) and adv_has_service(adv_data):
            nearby[addr] = (addr_type, now)
            if conn is None and connecting_addr is None and time.ticks_diff(now, last_hello) > HELLO_EVERY_MS:
                begin_connect(addr_type, addr)
    elif kind == "central_connect":
        conn = item[1]
        role = "peripheral"
        connecting_addr = None
        reasm.reset()
        exchange_deadline = time.ticks_add(now, EXCHANGE_TIMEOUT_MS)
        status = "peer connected"
        stop_scan()
    elif kind == "peripheral_connect":
        conn = item[1]
        role = "central"
        connecting_addr = None
        reasm.reset()
        subscribed = False
        rx_handle_remote = None
        tx_handle_remote = None
        cccd_handle = None
        exchange_deadline = time.ticks_add(now, EXCHANGE_TIMEOUT_MS)
        status = "connected"
        try:
            ble.gattc_discover_services(conn, SERVICE)
        except OSError:
            disconnect()
    elif kind == "service":
        if item[4] == SERVICE:
            svc_start = item[2]
            svc_end = item[3]
    elif kind == "service_done":
        if svc_start is None:
            disconnect()
            return
        try:
            ble.gattc_discover_characteristics(conn, svc_start, svc_end)
        except OSError:
            disconnect()
    elif kind == "char":
        if item[3] == bluetooth.UUID(proto.RX_UUID):
            rx_handle_remote = item[2]
        elif item[3] == bluetooth.UUID(proto.TX_UUID):
            tx_handle_remote = item[2]
    elif kind == "char_done":
        if tx_handle_remote is None or rx_handle_remote is None:
            disconnect()
            return
        try:
            ble.gattc_discover_descriptors(conn, svc_start, svc_end)
        except OSError:
            disconnect()
    elif kind == "desc":
        if item[2] == CCCD_UUID and tx_handle_remote is not None and item[1] > tx_handle_remote:
            if cccd_handle is None:
                cccd_handle = item[1]
    elif kind == "desc_done":
        if cccd_handle is None:
            disconnect()
            return
        try:
            ble.gattc_write(conn, cccd_handle, b"\x01\x00", 1)
            write_waiting = True
        except OSError:
            disconnect()
    elif kind == "write_done":
        write_waiting = False
        if not subscribed:
            subscribed = True
            body = want_chat if want_chat else "badge"
            msg_kind = proto.KIND_CHAT if want_chat else proto.KIND_HELLO
            want_chat = None
            send_message(msg_kind, proto.ZERO_ID, body, True)
            last_hello = now
        elif write_queue:
            write_queue.pop(0)
    elif kind == "rx" or kind == "notify":
        try:
            raw = reasm.push(item[1])
        except proto.ProtocolError:
            return
        if raw is not None:
            handle_complete(raw)
            exchange_deadline = time.ticks_add(now, 1500)
    elif kind == "disconnect":
        conn = None
        role = None
        connecting_addr = None
        write_queue[:] = []
        pending_tx[:] = []
        write_waiting = False
        subscribed = False
        reasm.reset()
        resume_radio()
    elif kind == "scan_done":
        if conn is None and connecting_addr is None:
            start_scan()


def draw():
    screen.pen = color.rgb(16, 18, 22)
    screen.clear()
    screen.pen = color.rgb(240, 240, 235)
    screen.text("circle", 12, 10)
    screen.pen = color.rgb(160, 170, 180)
    screen.text(status, 12, 36)
    screen.text("id " + proto.id_to_hex(circle_id)[:8], 12, 58)
    screen.text("heard %d" % len(history), 12, 80)
    screen.pen = color.rgb(230, 210, 140)
    line = last_line
    if len(line) > 28:
        line = line[:28]
    screen.text(line, 12, 112)
    screen.pen = color.rgb(180, 90, 90)
    screen.text("plaintext, not hidden", 12, 150)
    screen.pen = color.rgb(140, 150, 160)
    screen.text("A asks  B hello", 12, 200)
    screen.text("fixed rule, no model", 12, 220)


def update():
    global want_chat, status, last_hello
    feed()
    while events:
        on_event(events.pop(0))
    now = time.ticks_ms()
    if connecting_addr is not None and time.ticks_diff(now, connect_deadline) > 0:
        try:
            ble.gap_connect(None)
        except OSError:
            pass
        status = "connect timeout"
    if conn is not None and time.ticks_diff(now, exchange_deadline) > 0 and not write_queue and not pending_tx:
        disconnect()
    if badge.pressed(BUTTON_A):
        want_chat = "anyone there?"
        status = "will ask"
    if badge.pressed(BUTTON_B):
        want_chat = None
        last_hello = 0
    pump_central_tx()
    pump_peripheral_tx()
    draw()


ble.irq(irq)
resume_radio()
run(update)
