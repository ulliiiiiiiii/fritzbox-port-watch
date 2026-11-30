# fritzbox-port-watch

fritzbox-port-watch helps home network owners track changes to the port forwardings their FRITZ!Box
reports over UPnP. It logs changes and can send notifications.

With UPnP, any device on a home network can open a port to the internet for itself, without asking.
Game consoles do it on purpose; malware does it just as happily.

The script asks the box over UPnP, the same interface the devices use, remembers the list and compares it on
every run. It needs no root and no password, and it changes nothing on the box. While the box cannot
be reached it stays quiet instead of raising false alarms.

## Requirements

- a FRITZ!Box that transmits status information over UPnP (Home Network, Network, Network Settings)
- bash, curl and logger

## Usage

```sh
git clone https://github.com/ulliiiiiiiii/fritzbox-port-watch
cd fritzbox-port-watch
./fritzbox-port-watch.sh
```

The first run records the current forwardings. Every later run compares, and a change goes to
`~/.local/state/fritzbox-port-watch/changes.log` and to the system journal.

| Variable | Default | Meaning |
|---|---|---|
| `FRITZBOX_URL` | `http://fritz.box:49000` | UPnP address of the box |
| `FRITZBOX_WATCH_DIR` | `~/.local/state/fritzbox-port-watch` | state and log |
| `FRITZBOX_WATCH_NOTIFY` | none | command to run on a change, with the message appended, for example `notify-send -u critical` or `wall` |

Every ten minutes from cron:

```
*/10 * * * * FRITZBOX_WATCH_NOTIFY=wall /path/to/fritzbox-port-watch.sh
```

## Tests

`pytest` runs the script against a stand-in for curl that answers like a FRITZ!Box.

## License

MIT
