"""
Generates the sample Nova Solara EV infotainment manual as a set of PDFs.
Run once to (re)populate ./pdfs/ before running ingest.py.

    cd backend/data
    python generate_manual.py
"""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

OUT_DIR = Path(__file__).parent / "pdfs"
OUT_DIR.mkdir(exist_ok=True)

styles = getSampleStyleSheet()
title_style = ParagraphStyle("T", parent=styles["Title"], fontSize=18, alignment=TA_CENTER,
                              textColor=colors.HexColor("#0b3d91"))
h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, spaceBefore=14, spaceAfter=6,
                     textColor=colors.HexColor("#0b3d91"))
h3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=11, spaceBefore=10, spaceAfter=4)
body = ParagraphStyle("B", parent=styles["Normal"], fontSize=10, leading=15, spaceAfter=6)
bullet = ParagraphStyle("Bul", parent=body, leftIndent=14, bulletIndent=4)


def build(filename: str, title: str, sections: list[tuple[str, list[str]]]):
    """sections = [(heading, [paragraph_or_bullet_strings]), ...]"""
    doc = SimpleDocTemplate(str(OUT_DIR / filename), pagesize=A4,
                             topMargin=2*cm, bottomMargin=2*cm, leftMargin=2.2*cm, rightMargin=2.2*cm)
    story = [Paragraph("NOVA SOLARA EV — INFOTAINMENT MANUAL", ParagraphStyle(
                "brand", fontSize=9, alignment=TA_CENTER, textColor=colors.grey)),
             Spacer(1, 6), Paragraph(title, title_style), Spacer(1, 8),
             HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0b3d91")),
             Spacer(1, 10)]
    for heading, paras in sections:
        story.append(Paragraph(heading, h2))
        for p in paras:
            if p.startswith("- "):
                story.append(Paragraph("• " + p[2:], bullet))
            else:
                story.append(Paragraph(p, body))
    doc.build(story)
    print(f"  → {filename}")


# ── 1. Touchscreen & Navigation ─────────────────────────────────────────────
build(
    "touchscreen_navigation.pdf",
    "Touchscreen &amp; Navigation Basics",
    [
        ("Overview", [
            "The Solara's 15.4-inch center touchscreen is the main interface for navigation, "
            "media, climate, and vehicle settings. Swipe down from the top edge at any time to "
            "reveal quick settings (brightness, Wi-Fi, Bluetooth, driver profile).",
        ]),
        ("Using Navigation", [
            "Tap the Map icon on the home bar to open Navigation. You can enter a destination by "
            "voice ('Hey Nova, navigate to...'), by typing an address, or by tapping a pin on the map.",
            "- Pinch to zoom in and out of the map.",
            "- Tap the steering-wheel icon in the top-right to switch between map view and "
            "turn-by-turn full-screen view.",
            "- Tap 'Charging Stops' below the destination bar to auto-insert charging stops along "
            "your route based on current battery percentage.",
            "- Traffic-aware rerouting is on by default; disable it under Settings > Navigation > "
            "Live Traffic.",
        ]),
        ("Screen Layout Customization", [
            "Long-press any widget on the home screen to enter edit mode, where you can drag "
            "widgets (Media, Climate, Navigation preview, Energy) into your preferred 2x2 or 1x4 "
            "layout. Tap 'Done' in the top-right to save.",
        ]),
        ("Split-Screen Mode", [
            "Swipe left from the right edge of the screen while any app is open to enable "
            "split-screen, letting you view Navigation and Media side-by-side.",
        ]),
    ],
)

# ── 2. Bluetooth & Media Pairing ────────────────────────────────────────────
build(
    "bluetooth_media_pairing.pdf",
    "Bluetooth &amp; Media Pairing",
    [
        ("Pairing a New Phone", [
            "1. On the touchscreen, tap Settings > Connectivity > Bluetooth.",
            "2. Tap 'Add New Device'. The Solara will become discoverable for 2 minutes.",
            "3. On your phone, open Bluetooth settings and select 'Solara-XXXX' from the list.",
            "4. Confirm the 6-digit pairing code matches on both screens, then tap 'Pair'.",
            "5. Grant the requested permissions (Contacts, Media Audio, Messages) for full "
            "hands-free functionality.",
        ]),
        ("Switching Between Paired Devices", [
            "Up to 8 phones can be paired at once, but only 2 can be connected simultaneously "
            "(driver + passenger audio). Swipe down the quick-settings panel and tap the "
            "Bluetooth icon to switch the active device.",
        ]),
        ("Media Playback", [
            "Once paired, tap the Media app icon to control playback from Bluetooth audio, "
            "USB-C storage, or an installed streaming app. Steering wheel buttons control "
            "play/pause and track skip regardless of source.",
            "- USB-C media must be formatted as exFAT or FAT32.",
            "- Supported audio formats: MP3, AAC, FLAC, WAV.",
        ]),
        ("Forgetting a Device", [
            "Settings > Connectivity > Bluetooth > tap the device name > 'Forget This Device'. "
            "This also clears any synced contacts and call history for that phone.",
        ]),
        ("Troubleshooting Pairing Failures", [
            "If pairing fails, toggle Bluetooth off and on from the quick-settings panel, move "
            "the phone within 1 meter of the center console, and ensure the phone isn't already "
            "connected to another vehicle or speaker.",
        ]),
    ],
)

# ── 3. Voice Assistant Commands ─────────────────────────────────────────────
build(
    "voice_assistant_commands.pdf",
    "Voice Assistant Commands ('Hey Nova')",
    [
        ("Activating the Assistant", [
            "Say 'Hey Nova' or press and hold the steering wheel's right-side button for one "
            "second. A blue ring animation on the screen confirms it's listening.",
        ]),
        ("Navigation Commands", [
            "- 'Hey Nova, navigate to [address / place name]'",
            "- 'Hey Nova, find the nearest charging station'",
            "- 'Hey Nova, avoid highways' (while a route is active)",
            "- 'Hey Nova, what's my ETA?'",
        ]),
        ("Climate Commands", [
            "- 'Hey Nova, set temperature to 22 degrees'",
            "- 'Hey Nova, turn on seat heating'",
            "- 'Hey Nova, defrost the windshield'",
        ]),
        ("Media &amp; Communication Commands", [
            "- 'Hey Nova, play [song/artist/playlist]'",
            "- 'Hey Nova, call [contact name]'",
            "- 'Hey Nova, read my messages'",
            "- 'Hey Nova, skip this track'",
        ]),
        ("Vehicle Commands", [
            "- 'Hey Nova, close the sunroof'",
            "- 'Hey Nova, how much battery range do I have left?'",
            "- 'Hey Nova, turn on driving mode Sport'",
        ]),
        ("Language &amp; Voice Settings", [
            "Change the assistant's language and voice under Settings > Voice Assistant > "
            "Language. Twelve languages are supported. You can also disable the wake word and "
            "require the steering wheel button instead, for quieter operation.",
        ]),
    ],
)

# ── 4. Climate Control via Infotainment ─────────────────────────────────────
build(
    "climate_control_infotainment.pdf",
    "Climate Control via Infotainment",
    [
        ("Quick Climate Panel", [
            "Swipe up from the bottom edge of the touchscreen at any time to reveal the climate "
            "bar, showing driver and passenger temperature, fan speed, and seat heating/cooling "
            "controls without leaving your current screen.",
        ]),
        ("Dual-Zone Control", [
            "Tap the lock icon between the driver and passenger temperature readouts to sync both "
            "zones to the same setting, or unlock it to set them independently.",
        ]),
        ("Seat &amp; Steering Wheel Heating", [
            "Tap the seat icon on the climate bar to cycle through Off > Low > Medium > High for "
            "seat heating (front seats) or cooling (ventilated seats, front only). The steering "
            "wheel heater toggle is the icon directly above the gear selector shortcut.",
        ]),
        ("Scheduled Pre-Conditioning", [
            "Settings > Climate > Pre-Conditioning lets you schedule the cabin to reach a target "
            "temperature by a set departure time while still plugged in, without draining "
            "driving range. This can also be triggered remotely from the Nova mobile app.",
        ]),
        ("Air Quality &amp; Filtration", [
            "The 'Bio-Defense' toggle in Settings > Climate > Air Quality activates the HEPA "
            "filtration system and recirculation mode automatically when poor air quality is "
            "detected by the cabin sensor.",
        ]),
    ],
)

# ── 5. Software Updates & Troubleshooting ───────────────────────────────────
build(
    "software_updates_troubleshooting.pdf",
    "Software Updates &amp; Troubleshooting",
    [
        ("Checking for Updates", [
            "Settings > Software > Check for Updates. Updates download over Wi-Fi only by "
            "default (toggle 'Allow Cellular Downloads' to change this). The car must be in Park.",
        ]),
        ("Installing an Update", [
            "1. Once downloaded, tap 'Install Now' or schedule it for overnight installation.",
            "2. The screen will go dark for 15-25 minutes during installation. Do not disconnect "
            "the 12V battery or drive during this time.",
            "3. The infotainment system will restart automatically and show a 'What's New' "
            "summary on completion.",
        ]),
        ("Restarting the Infotainment System", [
            "If the touchscreen becomes unresponsive, hold both scroll wheels on the steering "
            "wheel for 10 seconds to force a soft restart. This does not affect driving systems.",
        ]),
        ("Factory Reset", [
            "Settings > Software > Reset Options > 'Erase All Data and Settings'. This removes "
            "paired devices, saved locations, and driver profiles. A factory reset does not "
            "affect the vehicle's firmware or odometer.",
        ]),
        ("Common Issues", [
            "- Screen frozen: force restart via steering wheel scroll wheels.",
            "- Navigation not loading maps: check Wi-Fi/cellular connection under Settings > "
            "Connectivity.",
            "- Voice assistant not responding: check microphone mute status (icon in top status "
            "bar) and confirm wake word is enabled in Settings > Voice Assistant.",
        ]),
    ],
)

# ── 6. Driver Profiles & Safety Settings ────────────────────────────────────
build(
    "driver_profiles_safety.pdf",
    "Driver Profiles &amp; Safety Settings",
    [
        ("Creating a Driver Profile", [
            "Settings > Profiles > 'Add Profile'. Each profile stores seat position, mirror "
            "angles, climate preferences, media favorites, and driving mode defaults. Up to 6 "
            "profiles can be stored.",
        ]),
        ("Automatic Profile Switching", [
            "If phone-as-key is enabled, the car automatically loads the matching driver profile "
            "when that phone unlocks the vehicle. Otherwise, select a profile manually from the "
            "driver icon in the top-left of the touchscreen.",
        ]),
        ("Guest / Valet Mode", [
            "Guest Mode (Settings > Profiles > Guest Mode) hides navigation history, contacts, "
            "and garage door codes, and caps top speed and acceleration. Recommended for valet "
            "parking or letting someone else drive.",
        ]),
        ("Screen Time &amp; Distraction Settings", [
            "Settings > Safety > Screen Simplicity reduces on-screen animations and limits "
            "certain menus while the vehicle is in motion, to reduce distraction. This is "
            "enabled by default and cannot be fully disabled while driving, only reduced in "
            "sensitivity.",
        ]),
        ("Notifications While Driving", [
            "By default, incoming text messages are read aloud but not displayed as text while "
            "driving above 8 km/h. This can be adjusted under Settings > Safety > Notifications.",
        ]),
    ],
)

print("Done. All manual PDFs generated in ./pdfs/")
