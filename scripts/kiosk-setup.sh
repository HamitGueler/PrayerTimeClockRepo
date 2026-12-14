#!/bin/bash
# Kiosk-Einrichtung für die PrayerTimeClock auf Raspberry Pi OS.
#
# Unterdrückt System-Popups, die vor oder hinter der Vollbild-Uhr auftauchen
# und dabei Touch-Eingaben abfangen können:
#   1. „Wechseldatenträger eingelegt“ (pcmanfm-Autorun)
#   2. Desktop-Benachrichtigungen und Update-Hinweise der Taskleiste
#   3. NetworkManager-Passwortabfragen (polkit) beim automatischen WLAN-Reconnect
#   4. Bildschirmschoner / Display-Abschaltung (nur X11/LXDE)
#
# Nichts davon klickt Dialoge automatisch weg. Sicherheitsupdates bleiben
# aktiv; nur die grafischen Hinweise werden ausgeschaltet.
#
# Aufruf als normaler Benutzer der Uhr (nicht als root):
#   bash scripts/kiosk-setup.sh
# Schritt 3 fragt einmal nach dem sudo-Passwort. Danach neu starten.
set -u

user_name=$(id -un)
config="${XDG_CONFIG_HOME:-$HOME/.config}"

if [ "$(id -u)" -eq 0 ]; then
    echo "Bitte als der Benutzer ausführen, unter dem die Uhr läuft, nicht als root."
    exit 1
fi

set_ini_value() {
    # set_ini_value <datei> <sektion> <schlüssel> <wert>
    local file=$1 section=$2 key=$3 value=$4
    mkdir -p "$(dirname "$file")"
    touch "$file"
    python3 - "$file" "$section" "$key" "$value" <<'PY'
import configparser, sys
path, section, key, value = sys.argv[1:]
parser = configparser.RawConfigParser(strict=False, interpolation=None)
parser.optionxform = str
parser.read(path, encoding="utf-8")
if section not in parser:
    parser[section] = {}
parser[section][key] = value
with open(path, "w", encoding="utf-8") as handle:
    parser.write(handle, space_around_delimiters=False)
PY
    echo "  $file: [$section] $key=$value"
}

echo "1. Kein Autorun-Dialog bei USB-Sticks"
for profile in LXDE-pi default; do
    set_ini_value "$config/pcmanfm/$profile/pcmanfm.conf" volume autorun 0
done

echo "2. Keine Desktop-Benachrichtigungen / Update-Popups"
# Wayland-Desktop (labwc/wayfire, Raspberry Pi OS ab Bookworm)
if [ -f /etc/xdg/wf-panel-pi/wf-panel-pi.ini ] || [ -f "$config/wf-panel-pi.ini" ] || command -v wf-panel-pi >/dev/null 2>&1; then
    set_ini_value "$config/wf-panel-pi.ini" panel notify_enable false
    set_ini_value "$config/wf-panel-pi.ini" panel updater_interval 0
fi
# X11-Desktop (LXDE): Update-Notifier nicht mehr automatisch starten
for desktop in /etc/xdg/autostart/pi-updater*.desktop /etc/xdg/autostart/update-notifier*.desktop; do
    [ -e "$desktop" ] || continue
    target="$config/autostart/$(basename "$desktop")"
    mkdir -p "$config/autostart"
    printf '[Desktop Entry]\nHidden=true\n' > "$target"
    echo "  $target: Hidden=true"
done

echo "3. NetworkManager ohne Passwort-Dialog für $user_name"
rule=/etc/polkit-1/rules.d/50-prayerclock-networkmanager.rules
rule_text="// Von PrayerTimeClock/scripts/kiosk-setup.sh angelegt.
// Erlaubt $user_name, gespeicherte WLAN-Verbindungen ohne Passwort-Dialog
// zu aktivieren. Neue Netzwerke anlegen bleibt weiterhin geschützt.
polkit.addRule(function(action, subject) {
    if (subject.user == \"$user_name\" && (
            action.id == \"org.freedesktop.NetworkManager.network-control\" ||
            action.id == \"org.freedesktop.NetworkManager.enable-disable-wifi\" ||
            action.id == \"org.freedesktop.NetworkManager.wifi.scan\")) {
        return polkit.Result.YES;
    }
});"
if [ -d /etc/polkit-1/rules.d ]; then
    if printf '%s\n' "$rule_text" | sudo tee "$rule" >/dev/null; then
        echo "  $rule angelegt"
    else
        echo "  Übersprungen (sudo nicht möglich)"
    fi
else
    echo "  Übersprungen (polkit-Regeln werden hier nicht unterstützt)"
fi

echo "4. Kein Bildschirmschoner (X11)"
lxde_autostart="$config/lxsession/LXDE-pi/autostart"
if [ -d "$(dirname "$lxde_autostart")" ] || [ -d /etc/xdg/lxsession/LXDE-pi ]; then
    mkdir -p "$(dirname "$lxde_autostart")"
    touch "$lxde_autostart"
    for line in "@xset s off" "@xset -dpms" "@xset s noblank"; do
        grep -qxF "$line" "$lxde_autostart" || echo "$line" >> "$lxde_autostart"
    done
    echo "  $lxde_autostart ergänzt"
else
    echo "  Wayland: Bildschirmabschaltung unter Raspberry-Pi-Konfiguration › Display › Screen Blanking ausschalten"
fi

echo
echo "Fertig. Bitte den Raspberry Pi neu starten."
