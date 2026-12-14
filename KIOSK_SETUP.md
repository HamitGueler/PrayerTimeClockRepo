# Raspberry Pi als Kiosk einrichten

Die Uhr läuft als rahmenloses Vollbildfenster, das immer im Vordergrund bleibt.
Sie klickt oder bestätigt **niemals** automatisch Systemdialoge, denn das könnte
ein Update, eine Passwortabfrage oder ein Herunterfahren bestätigen.

Stattdessen werden die Quellen der Popups im System abgeschaltet. Dafür gibt es
ein Skript, das einmalig als der Benutzer ausgeführt wird, unter dem die Uhr
läuft (nicht als root):

```bash
cd ~/PrayerTimeClockRepo
bash scripts/kiosk-setup.sh
sudo reboot
```

Das Skript kann gefahrlos mehrfach ausgeführt werden und erledigt Folgendes:

| Popup | Ursache | Maßnahme |
| --- | --- | --- |
| „Wechseldatenträger wurde eingelegt“ | pcmanfm-Autorun bei USB-Sticks | `autorun=0` in `~/.config/pcmanfm/*/pcmanfm.conf` |
| Benachrichtigungen / „Updates verfügbar“ | Taskleiste (wf-panel-pi) bzw. Update-Notifier | `notify_enable=false`, `updater_interval=0`; Notifier-Autostart ausgeblendet |
| Passwortabfrage beim WLAN-Reconnect | polkit fragt bei `nmcli` nach Rechten | polkit-Regel für den Uhr-Benutzer (nur Verbindungen steuern, keine neuen anlegen) |
| Schwarzer Bildschirm | Bildschirmschoner/DPMS (X11) | `xset s off`, `-dpms`, `s noblank` im LXDE-Autostart |

Unter Wayland (Raspberry Pi OS ab Bookworm) die Bildschirmabschaltung
zusätzlich unter *Raspberry-Pi-Konfiguration › Display › Screen Blanking*
ausschalten.

Sicherheitsupdates bleiben aktiv. Abgeschaltet werden nur die grafischen
Hinweise darauf. Updates lassen sich weiterhin im Terminal mit
`sudo apt update && sudo apt full-upgrade` einspielen.

## Rückgängig machen

```bash
sudo rm /etc/polkit-1/rules.d/50-prayerclock-networkmanager.rules
rm -f ~/.config/autostart/pi-updater*.desktop ~/.config/autostart/update-notifier*.desktop
```

`autorun`, `notify_enable` und `updater_interval` lassen sich in den genannten
Dateien wieder auf `1`, `true` bzw. `3600` setzen.

## Wenn trotzdem ein Dialog erscheint

Die Einstellungen der Uhr und ihre Touch-Dialoge liegen selbst immer im
Vordergrund. Ein offen vergessener Einstellungsdialog schließt sich nach drei
Minuten ohne Berührung von selbst, damit die Uhr nie hinter ihm hängen bleibt.
Taucht trotzdem ein fremdes Systemfenster auf, bitte ein Foto davon machen:
Dann lässt sich seine Quelle gezielt abschalten.
