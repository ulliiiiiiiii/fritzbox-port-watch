#!/usr/bin/env bash
# Watch a FRITZ!Box for port forwardings that appear without asking.
#
# Why: with UPnP, any device on the home network can open a port to the internet for itself,
# without a prompt. Game consoles do it on purpose, malware just as happily. This script
# remembers the list of forwardings and reports every change.
#
# Runs from cron or a systemd timer, needs no root and changes nothing on the box.
set -u

BOX=${FRITZBOX_URL:-http://fritz.box:49000}
STATE_DIR=${FRITZBOX_WATCH_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/fritzbox-port-watch}
STATE=$STATE_DIR/forwardings.txt
LOG=$STATE_DIR/changes.log
NOTIFY=${FRITZBOX_WATCH_NOTIFY:-}  # optional command; the message is appended as its last argument

forwardings() {
  local i r proto ext client desc
  for i in $(seq 0 15); do
    r=$(curl -s -m 6 "$BOX/igdupnp/control/WANIPConn1" \
      -H 'Content-Type: text/xml; charset="utf-8"' \
      -H 'SoapAction: urn:schemas-upnp-org:service:WANIPConnection:1#GetGenericPortMappingEntry' \
      -d "<?xml version=\"1.0\"?><s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\"><s:Body><u:GetGenericPortMappingEntry xmlns:u=\"urn:schemas-upnp-org:service:WANIPConnection:1\"><NewPortMappingIndex>$i</NewPortMappingIndex></u:GetGenericPortMappingEntry></s:Body></s:Envelope>" 2>/dev/null)
    echo "$r" | grep -q NewExternalPort || break
    proto=$(echo "$r" | grep -oE '<NewProtocol>[^<]*' | cut -d'>' -f2)
    ext=$(echo "$r" | grep -oE '<NewExternalPort>[^<]*' | cut -d'>' -f2)
    client=$(echo "$r" | grep -oE '<NewInternalClient>[^<]*' | cut -d'>' -f2)
    desc=$(echo "$r" | grep -oE '<NewPortMappingDescription>[^<]*' | cut -d'>' -f2)
    echo "$proto $ext -> $client ($desc)"
  done
}

notify() {
  [ -n "$NOTIFY" ] || return 0
  local cmd
  read -ra cmd <<< "$NOTIFY"
  "${cmd[@]}" "$1" >/dev/null 2>&1 || true
}

mkdir -p "$STATE_DIR"
NOW=$(forwardings)
# Box not reachable? Then report nothing, otherwise every outage would be a false alarm.
curl -s -m 6 -o /dev/null "$BOX/tr64desc.xml" || exit 0

if [ ! -f "$STATE" ]; then
  echo "$NOW" > "$STATE"
  if [ -z "$NOW" ]; then count="no forwardings"; else count="$(echo "$NOW" | wc -l) forwarding(s)"; fi
  echo "$(date '+%F %H:%M')  first run: $count" >> "$LOG"
  exit 0
fi

BEFORE=$(cat "$STATE")
if [ "$NOW" != "$BEFORE" ]; then
  {
    echo "$(date '+%F %H:%M')  port forwardings changed"
    echo "  before: ${BEFORE:-none}"
    echo "  now:    ${NOW:-none}"
  } >> "$LOG"
  logger -t fritzbox-port-watch "port forwardings of the FRITZ!Box changed"
  notify "FRITZ!Box port forwardings changed, see $LOG"
  echo "$NOW" > "$STATE"
fi

# keep the log short
tail -200 "$LOG" > "$LOG.tmp" 2>/dev/null && mv "$LOG.tmp" "$LOG"
