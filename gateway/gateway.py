#!/usr/bin/python3
#
# Gardena Smart gateway
#
# Author : Syds Post
# Version: 1.0.0
# Date   : 30-12-2026
#

import socket
import json
import time
import select
import os
import paho.mqtt.client as mqtt
import sys
import configparser

# Configuratie Sockets
EVENT_SOCKET_PATH = "/tmp/lwm2mserver-event.ipc"
COMMAND_SOCKET_PATH = "/tmp/lwm2mserver-command.ipc"
BUFFER_SIZE = 4096

# Configuratie MQTT
config = configparser.ConfigParser()
config.read('gateway.cfg')

MQTT_BROKER        = config.get('mqtt','mqtt_broker_ip')
MQTT_PORT          = config.getint('mqtt','mqtt_broker_port') 
MQTT_USERNAME      = config.get('mqtt','mqtt_username')
MQTT_PASSWORD      = config.get('mqtt', 'mqtt_password')
MQTT_TOPIC_EVENT   = config.get('mqtt','mqtt_topic_event')
MQTT_TOPIC_COMMAND = config.get('mqtt', 'mqtt_topic_command')

def send_nng_raw_ipc_newline(socket_path, message_str):
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(5.0)

    try:
        print(f"[*] Verbinden met Raw IPC socket: {socket_path}...")
        sock.connect(socket_path)

        # Send message
        payload = message_str.encode('utf-8') + b'\n'
        sock.sendall(payload)

        # Wait for response
        response_chunks = []
        while True:
            try:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                response_chunks.append(chunk)

                # Stoppen zodra de sluitende array-bracket of newline binnen is
                if b']' in chunk or b'\n' in chunk:
                    break
            except socket.timeout:
                if response_chunks:
                    break
                else:
                    raise

        full_response = b''.join(response_chunks)
        if not full_response:
            print("[FOUT] Server stuurde geen data terug.", file=sys.stderr)
            return

        # Converteren naar string en witruimtes/newlines weghalen
        response_string = full_response.decode('utf-8', errors='ignore').strip()

        print(response_string)

    except socket.timeout:
        print("\n[TIMEOUT] De server gaf geen antwoord.", file=sys.stderr)
    except socket.error as e:
        print(f"\n[SOCKET FOUT] Fout tijdens communicatie: {e}", file=sys.stderr)
    finally:
        sock.close()
        print("[*] Socket gesloten.")

def on_connect(client, userdata, flags, rc, properties=None):
    """Callback voor wanneer de MQTT-client verbindt met de broker."""
    if rc == 0:
        print(f" MQTT: Succesvol verbonden met broker {MQTT_BROKER}")
        # Abonneer op het command-topic om berichten te ontvangen
        client.subscribe(MQTT_TOPIC_COMMAND)
        print(f" MQTT: Geabonneerd op topic '{MQTT_TOPIC_COMMAND}'")
    else:
        print(f" MQTT: Verbinding mislukt met code {rc}")

def on_message(client, userdata, msg):
    """Callback die activeert wanneer er een MQTT bericht binnenkomt op een geabonneerd topic."""
    try:
        payload = msg.payload.decode('utf-8')
        print(f" MQTT: Bericht ontvangen op {msg.topic}: {payload}")

        # Haal de actuele sockets op uit userdata
        sockets = userdata.get("sockets", {})
        command_sock = sockets.get(COMMAND_SOCKET_PATH)

        if command_sock:
            # Stuur het bericht door naar de Unix socket
            send_nng_raw_ipc_newline(COMMAND_SOCKET_PATH, payload)
            print(" Sockets: Bericht succesvol doorgezet naar command socket.")
        else:
            print(" Sockets: Kan bericht niet doorzetten, command socket is momenteel niet verbonden.")

    except Exception as e:
        print(f" Fout bij verwerken van MQTT bericht: {e}")

def setup_mqtt(userdata):
    """Initialiseert de MQTT client met de moderne Paho v2.x API."""
    # Geef userdata mee zodat de callbacks toegang hebben tot de sockets
    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, userdata=userdata)
    client.on_connect = on_connect
    client.on_message = on_message

    # Start de netwerkloop op de achtergrond voor automatische reconnects
    client.loop_start()

    try:
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    except Exception as e:
        print(f" MQTT: Eerste verbindingspoging naar {MQTT_BROKER} mislukt: {e}. Probeert straks opnieuw...")

    return client

def connect_socket(path):
    """Hulpfunctie om verbinding te maken met een Unix socket."""
    if not os.path.exists(path):
        return None
    try:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.connect(path)
        sock.setblocking(False)
        return sock
    except (ConnectionRefusedError, FileNotFoundError):
        return None

def main_loop():
    # Buffers en sockets per pad
    buffers = {EVENT_SOCKET_PATH: "", COMMAND_SOCKET_PATH: ""}
    sockets = {EVENT_SOCKET_PATH: None, COMMAND_SOCKET_PATH: None}

    # Deel de sockets-dict via userdata met de MQTT-client
    userdata = {"sockets": sockets}

    # Initialiseer MQTT
    mqtt_client = setup_mqtt(userdata)

    print("Script gestart. Wacht op verbindingen en berichten...")

    try:
        while True:
            # Probeer sockets te verbinden als dat nog niet zo is
            for path in [EVENT_SOCKET_PATH, COMMAND_SOCKET_PATH]:
                if sockets[path] is None:
                    sockets[path] = connect_socket(path)
                    if sockets[path]:
                        print(f" Sockets: Verbonden met {path}")

            # Maak een lijst van actieve sockets voor select()
            readable_sockets = [s for s in sockets.values() if s is not None]

            if not readable_sockets:
                # Als er geen sockets verbonden zijn, wacht even en probeer opnieuw
                time.sleep(1)
                continue

            # Wacht op data van de unix sockets (met een timeout van 1 seconde)
            readable, _, _ = select.select(readable_sockets, [], [], 1.0)

            for sock in readable:
                # Zoek het bijbehorende pad van de socket
                current_path = [path for path, s in sockets.items() if s == sock][0]
                try:
                    data = sock.recv(BUFFER_SIZE)
                    if not data:
                        # Socket gesloten door de tegenpartij
                        print(f" Sockets: Verbinding verbroken met {current_path}")
                        sock.close()
                        sockets[current_path] = None
                        continue

                    # Buffer de binnenkomende data
                    buffers[current_path] += data.decode('utf-8', errors='ignore')

                    # Verwerk complete regels (gescheiden door newline)
                    while "\n" in buffers[current_path]:
                        line, buffers[current_path] = buffers[current_path].split("\n", 1)
                        line = line.strip()

                        if line:
                            print(f" Sockets: Data ontvangen van {current_path}: {line}")

                            # Als de data van de EVENT socket komt, stuur deze door naar MQTT
                            if current_path == EVENT_SOCKET_PATH:
                                # Optionele validatie: controleer of het geldige JSON is (aanbevolen voor MQTT payloads)
                                try:
                                    json.loads(line)
                                    mqtt_client.publish(MQTT_TOPIC_EVENT, line)
                                    print(f" MQTT: Event succesvol gepubliceerd naar {MQTT_TOPIC_EVENT}")
                                except json.JSONDecodeError:
                                    # Als het geen JSON is, sturen we het als platte tekst door (of pas dit aan naar wens)
                                    mqtt_client.publish(MQTT_TOPIC_EVENT, line)
                                    print(f" MQTT: Event (platte tekst) gepubliceerd naar {MQTT_TOPIC_EVENT}")

                except Exception as e:
                    print(f" Sockets: Fout bij lezen van {current_path}: {e}")
                    sock.close()
                    sockets[current_path] = None

    except KeyboardInterrupt:
        print("\nScript handmatig gestopt.")
    finally:
        # Netjes afsluiten
        mqtt_client.loop_stop()
        mqtt_client.disconnect()
        for sock in sockets.values():
            if sock:
                sock.close()

if __name__ == "__main__":
    main_loop()
