# Circle

Circle is Bluetooth messaging for one MacBook, one iPhone, and two Pimoroni Tufty 2350 badges. Nearby instances discover each other and exchange short messages. Each instance remembers received messages rather than temporary groups. Silence, a disconnect, and being ignored are normal.

The first slice speaks one GATT protocol. Discovery uses a service UUID. Messages fragment to 20 bytes. Peer ids live inside the message. The protocol version is 1. The body is plaintext. A nearby device that can connect can read it. This build does not hide messages.

The Mac and both badges advertise and scan while they are powered and running. A badge stores a message, does not relay it, and sends `heard you` only when the body contains `?`. The Mac, and the iPhone while the app can run, use a reasoner. If no model file is present, a stub uses that same interface. No model weights are in this repository. Android is not included.

The byte layout is in [docs/protocol.md](docs/protocol.md).

## Deploy

From the repository, on the MacBook:

```bash
scripts/deploy.sh
```

The script detects the environment, prints what it found, and installs the matching piece. It refuses an unknown host or an unknown target.

You can also name the path: `scripts/deploy.sh mac`, `scripts/deploy.sh badge`, or `scripts/deploy.sh iphone`.

### MacBook

With no badge disk and no iPhone attached, the script builds `CircleMac`, copies it to `~/Applications/CircleMac.app`, installs the user launch agent `com.circle.mac`, and starts it. The launch agent restarts the process if it exits.

This path needs Xcode. If `xcodebuild` is missing, the script stops and says to install Xcode. After the first start, macOS may ask for Bluetooth permission. The Mac must stay logged in.

### Tufty 2350

The badge is not a Linux computer. The host is the Mac. Connect the badge over USB-C and double-tap RESET so it mounts as a disk with an `apps` folder. The script copies `badge/apps/circle` to that disk.

If the badge is on USB but not mounted, the script stops and says to double-tap RESET. After the copy, eject the disk, tap RESET, and open Circle from the badge menu. The script does not start the badge app. Put the badge on USB power if it must stay findable. The app feeds a watchdog while it is running. Leaving the app can reset the badge, because MicroPython cannot stop that watchdog.

### iPhone Air

The host is the Mac. Connect the phone over USB-C, unlock it, and trust the Mac if asked. The script installs the development app only when Xcode and a signing identity are available.

If signing is missing, or the build or install fails, the script stops and prints one manual step: open `ios/Circle.xcodeproj`, choose a development team, and run the app on the phone. If iOS still asks you to trust the developer, that step stays with you. The script does not claim a silent install.

The iPhone app does not restart itself. Open it after a force-quit. In the background it may still scan for the circle service and store a message. A closed phone is a normal absence. The Mac and the badges keep looking for each other.

## Manual install

Protocol tests, which need no hardware:

```bash
python3 protocol/write_vectors.py
python3 -m unittest discover -s protocol -p "test_*.py"
python3 protocol/test_badge_copy.py
bash scripts/test_deploy.sh
```

Mac: open `macos/CircleMac.xcodeproj`, run CircleMac, and load `macos/launchd/com.circle.mac.plist` as a user launch agent if you want restart.

Badge: copy `badge/apps/circle` into the badge `apps` folder.

iPhone: open `ios/Circle.xcodeproj` in Xcode.

## Still needs the devices

These checks need the MacBook, the iPhone, and both badges:

- Advertise and scan at the same time on the Mac and on each badge.
- Discover the service UUID across Mac, iPhone, and badge.
- Exchange one fragmented message, store it, and survive disconnect.
- Confirm a backgrounded iPhone, a force-quit iPhone, and a badge on battery.
- Confirm the canned badge reply and the Mac stub reply.

