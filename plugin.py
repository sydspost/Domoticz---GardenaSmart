#!/usr/bin/python3 
#
# Gardena Smart
#
# Author : Syds Post
# Version: 1.1.0
# Date   : 30-12-2026
#
"""
<plugin key="GardenaSmart" name="Gardena Smart" author="Syds Post" version="1.1.0" wikilink="https://sydspost.nl" externallink="https://gardena.com/">
    <description>
        <h2>Gardena Smart</h2><br/>
        This plugin support Gardena Smart integration for Domoticz<br/>
        <h3>Features</h3>
        <ul style="list-style-type:square">
            <li>Battery level</li>
            <li>Status</li>
            <li>Activity</li>
            <li>Mode</li>
            <li>Select Manual Timer</li>
            <li>Start or Park</li>
            <li>Log errors</li>
        </ul>
        <h3>Devices</h3>
        <ul style="list-style-type:square">
            <li>Supports Gardena Sileno Max mowers</li>
        </ul>
    </description>
    <params>
        <param field="Address" label="MQTT Broker" width="200px" required="true"/>
        <param field="Port" label="MQTT Port" width="200px" required="true" default="1883"/>
        <param field="Username" label="Username" width="200px" required="false"/>
        <param field="Password" label="Password" width="200px" required="false"/>
        <param field="Mode6" label="Debug" width="150px">
            <options>
                <option label="None" value="0" default="true" />
                <option label="Python Only" value="2"/>
                <option label="Basic Debugging" value="62"/>
                <option label="Basic+Messages" value="126"/>
                <option label="Queue" value="128"/>
                <option label="Connections Only" value="16"/>
                <option label="Connections+Queue" value="144"/>
                <option label="All" value="-1"/>
            </options>
        </param>
    </params>
</plugin>
"""
import Domoticz
import json
import datetime
from paho.mqtt import client as mqtt_client

class BasePlugin:

    def __init__(self):
        # Configuratie
        self.MQTT_BROKER     = Parameters["Address"]
        self.MQTT_PORT       = int(Parameters["Port"])
        self.MQTT_TOPIC      = "gardena/event"
        self.MQTT_USERNAME   = Parameters["Username"]
        self.MQTT_PASSWORD   = Parameters["Password"]
        self.sequence        = 0                        # message sequence
        self.client          = None
        self.mower_device_id = None

        self.automower_errors = {
            0: "No message",
            1: "Outside working area",
            2: "No loop signal",
            3: "Wrong loop signal",
            4: "Loop sensor problem, front",
            5: "Loop sensor problem, rear",
            6: "Loop sensor problem, left",
            7: "Loop sensor problem, right",
            8: "Wrong PIN code",
            9: "Trapped",
            10: "Upside down",
            11: "Low battery",
            12: "Empty battery",
            13: "No drive",
            14: "Mower lifted",
            15: "Lifted",
            16: "Stuck in charging station",
            17: "Charging station blocked",
            18: "Collision sensor problem, rear",
            19: "Collision sensor problem, front",
            20: "Wheel motor blocked, right",
            21: "Wheel motor blocked, left",
            22: "Wheel drive problem, right",
            23: "Wheel drive problem, left",
            24: "Cutting system blocked",
            25: "Cutting system blocked",
            26: "Invalid sub-device combination",
            27: "Settings restored",
            28: "Memory circuit problem",
            29: "Slope too steep",
            30: "Charging system problem",
            31: "STOP button problem",
            32: "Tilt sensor problem",
            33: "Mower tilted",
            34: "Cutting stopped - slope too steep",
            35: "Wheel motor overloaded, right",
            36: "Wheel motor overloaded, left",
            37: "Charging current too high",
            38: "Electronic problem",
            39: "Cutting motor problem",
            40: "Limited cutting height range",
            41: "Unexpected cutting height adj",
            42: "Limited cutting height range",
            43: "Cutting height problem, drive",
            44: "Cutting height problem, curr",
            45: "Cutting height problem, dir",
            46: "Cutting height blocked",
            47: "Cutting height problem",
            48: "No response from charger",
            49: "Ultrasonic problem",
            50: "Guide 1 not found",
            51: "Guide 2 not found",
            52: "Guide 3 not found",
            53: "GPS navigation problem",
            54: "Weak GPS signal",
            55: "Difficult finding home",
            56: "Guide calibration accomplished",
            57: "Guide calibration failed",
            58: "Temporary battery problem",
            59: "Temporary battery problem",
            60: "Temporary battery problem",
            61: "Temporary battery problem",
            62: "Temperature restriction",
            63: "Temporary battery problem",
            64: "Temporary battery problem",
            65: "Temporary battery problem",
            66: "Battery problem",
            67: "Battery problem",
            68: "Temporary battery problem",
            69: "Alarm! Mower switched off",
            70: "Alarm! Mower stopped",
            71: "Alarm! Mower lifted",
            72: "Alarm! Mower tilted",
            73: "Alarm! Mower in motion",
            74: "Alarm! Outside geofence",
            75: "Connection changed",
            76: "Connection NOT changed",
            77: "Com board not available",
            78: "Slipped - Mower has Slipped.Situation not solved with moving pattern",
            79: "Invalid battery combination - Invalid combination of different battery types.",
            80: "Cutting system imbalance       Warning",
            81: "Safety function faulty",
            82: "Wheel motor blocked, rear right",
            83: "Wheel motor blocked, rear left",
            84: "Wheel drive problem, rear right",
            85: "Wheel drive problem, rear left",
            86: "Wheel motor overloaded, rear right",
            87: "Wheel motor overloaded, rear left",
            88: "Angular sensor problem",
            89: "Invalid system configuration",
            90: "No power in charging station",
            91: "Switch cord problem",
            92: "Work area not valid",
            93: "No accurate position from satellites",
            94: "Reference station communication problem",
            95: "Folding sensor activated",
            96: "Right brush motor overloaded",
            97: "Left brush motor overloaded",
            98: "Ultrasonic Sensor 1 defect",
            99: "Ultrasonic Sensor 2 defect",
            100: "Ultrasonic Sensor 3 defect",
            101: "Ultrasonic Sensor 4 defect",
            102: "Cutting drive motor 1 defect",
            103: "Cutting drive motor 2 defect",
            104: "Cutting drive motor 3 defect",
            105: "Lift Sensor defect",
            106: "Collision sensor defect",
            107: "Docking sensor defect",
            108: "Folding cutting deck sensor defect",
            109: "Loop sensor defect",
            110: "Collision sensor error",
            111: "No confirmed position",
            112: "Cutting system major imbalance",
            113: "Complex working area",
            114: "Too high discharge current",
            115: "Too high internal current",
            116: "High charging power loss",
            117: "High internal power loss",
            118: "Charging system problem",
            119: "Zone generator problem",
            120: "Internal voltage error",
            121: "High internal temerature",
            122: "CAN error",
            123: "Destination not reachable",
            124: "Destination blocked",
            125: "Battery needs replacement",
            126: "Battery near end of life",
            127: "Battery problem",
            128: "Multiple reference stations detected",
            129: "Auxiliary cutting means blocked",
            130: "Imbalanced auxiliary cutting disc detected",
            131: "Lifted in link arm",
            132: "EPOS accessory missing",
            133: "Bluetooth com with CS failed",
            134: "Invalid SW configuration",
            135: "Radar problem",
            136: "Work area tampered",
            137: "High temperature in cutting motor, right",
            138: "High temperature in cutting motor, center",
            139: "High temperature in cutting motor, left",
            141: "Wheel brush motor problem",
            142: "Self diagnostic error",
            143: "Accessory power problem",
            144: "Boundary wire problem",
            145: "No correction data available",
            147: "Cutting disc lost",
            148: "Chassis collision",
            149: "Vision system malfunction",
            151: "Poor vision performance",
            152: "Vision system error",
            153: "Charging aborted",
            154: "Water hose found in working area",
            155: "PIN code changed",
            156: "WiFi Setting e.g SSID added/changed/deleted",
            157: "Blutooth paired device/ device name added/changed/deleted",
            158: "Cellular setting e.g modem on/off added/deleted/changed",
            159: "Mower installation position changed",
            160: "Firmware has been updated",
            161: "No charging station signal",
            162: "Camera lens wet",
            163: "Camera lens blocked",
            165: "Sitemap changed",
            166: "Partly uncut area",
            701: "Connectivity problem",
            702: "Connectivity settings restored",
            703: "Connectivity problem",
            704: "Connectivity problem",
            705: "Connectivity problem",
            706: "Poor signal quality",
            707: "SIM card requires PIN",
            708: "SIM card locked",
            709: "SIM card not found",
            710: "SIM card locked",
            711: "SIM card locked",
            712: "SIM card locked",
            713: "Geofence problem",
            714: "Geofence problem",
            715: "Connectivity problem",
            716: "Connectivity problem",
            717: "SMS could not be sent",
            724: "Communication circuit board SW must be updated"
        }
        return

    def onStart(self):
        Domoticz.Log("Gardena Smart plugin started")

        # Herstel de maaier-ID uit bestaande Domoticz-devices
        self.mower_device_id = None
        
        for device in Devices:
            if Devices[device].Unit == 1:
                self.mower_device_id = Devices[device].DeviceID
                Domoticz.Log(
                    f"Gardena maaier-ID hersteld: {self.mower_device_id}"
                )
                break
        
        if not self.mower_device_id:
            Domoticz.Log(
                "Nog geen Gardena maaier-ID beschikbaar. Wachten op MQTT-events."
            )
        
        if Parameters["Mode6"] != "0":
            Domoticz.Log("Debugger started, use 'telnet 0.0.0.0 4444' to connect")
        
        # Create icons if not existing
        if 'gardenasmart' not in Images:
            try:
                Domoticz.Image(Filename='gardena.zip').Create()
                Domoticz.Image(Filename='inchargestation.zip').Create()
                Domoticz.Image(Filename='outchargestation.zip').Create()
                Domoticz.Log('icons created')
            except:
                Domoticz.Log('Could not upload icons, zip files not found in plugin file folder')

        # Maak een MQTT-client instantie aan (geschikt voor paho-mqtt v1.x en v2.x)
        self.client = mqtt_client.Client(callback_api_version=mqtt_client.CallbackAPIVersion.VERSION2, client_id="Domoticz GardenaSmart plugin")
        self.client.suppress_exceptions=True

        if self.MQTT_USERNAME:
            self.client.username_pw_set(self.MQTT_USERNAME, self.MQTT_PASSWORD)

        # Koppel de callback-functies
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        self.client.on_log = self.on_log

        Domoticz.Log("Verbinding maken met de broker...")

        try:
            self.client.connect(self.MQTT_BROKER, self.MQTT_PORT, keepalive=60)
            self.client.loop_start()
        except Exception as e:
            Domoticz.Log(f"Kan geen verbinding maken met {self.MQTT_BROKER}: {e}")

    def get_error_message(self, code):
        return self.automower_errors.get(code, f"Onbekende foutcode ({code})")

    def calculate_rssi_scale(self, current_dbm):
        max_dbm=-50
        min_dbm=-98

        # 1. Guard rails to prevent values outside the 0-12 range
        if current_dbm >= max_dbm:
            return 12
        if current_dbm <= min_dbm:
            return 0
        
        # 2. Linear scaling formula
        scaled_value = ((current_dbm - min_dbm) / (max_dbm - min_dbm)) * 12

        return int(scaled_value)

    def createDevices(self, deviceId):
        # Haal het custom image ID op
        img_id = Images["gardenasmart"].ID if 'gardenasmart' in Images else 0

        try:
            # Unit 1. Remaining_charging_time + batterylevel
            Domoticz.Device(Name="Remaining Charging Time", Unit=1, Type=243, Subtype=19, DeviceID=deviceId, Used=1, Image=img_id).Create()

            # Unit 2. State
            Options={"LevelActions": "|| ||", "LevelNames": "UNKNOWN|NOT_APPLICABLE|PAUSED|IN_OPERATION|WAIT_UPDATING|WAIT_POWER_UP|RESTRICTED|OFF|STOPPED|ERROR|FATAL_ERROR|ERROR_AT_POWER_UP", "LevelOffHidden": "false", "SelectorStyle": "1"}
            Domoticz.Device(Name="State", Unit=2, TypeName="Selector Switch", DeviceID=deviceId, Used=1, Image=img_id, Options=Options).Create()

            # Unit 3. Activity
            Options={"LevelActions": "|| ||", "LevelNames": "UNKNOWN|NOT_APPLICABLE|MOWING|GOING_HOME|CHARGING|LEAVING|PARKED_IN_CS|STOPPED_IN_GARDEN", "LevelOffHidden": "false", "SelectorStyle": "1"}
            Domoticz.Device(Name="Activity", Unit=3, TypeName="Selector Switch", DeviceID=deviceId, Used=1, Image=img_id, Options=Options).Create()

            # Unit 4. Mode
            Options={"LevelActions": "|| ||", "LevelNames": "MAIN_AREA|SECONDARY_AREA|HOME|DEMO|UNKNOWN", "LevelOffHidden": "false", "SelectorStyle": "1"}
            Domoticz.Device(Name="Mode", Unit=4, TypeName="Selector Switch", DeviceID=deviceId, Used=1, Image=img_id, Options=Options).Create()

            # Unit 5. Manual start timer
            Options={'ValueStep':'1', ' ValueMin':'1', 'ValueMax':'6', 'ValueUnit':'Hours'}
            Domoticz.Device(Name="Manual start Timer", Unit=5, TypeName="Set Point", DeviceID=deviceId, Used=1, Image=img_id, Options=Options).Create()

            # Unit 6. Start or Park
            Options={"LevelActions": "|| ||", "LevelNames": "Start conform schedule|Park until next schedule|Park for 24 hours", "LevelOffHidden": "false", "SelectorStyle": "1"}
            Domoticz.Device(Name="Start or Park", Unit=6, TypeName="Selector Switch", DeviceID=deviceId, Used=1, Image=img_id, Options=Options).Create()

            Domoticz.Log(f"Devices created: {deviceId}")
            return True

        except Exception as e:
            Domoticz.Error(
                f"Device creation failed for {deviceId}: {e}"
            )
            return False

    def on_log(self, client, userdata, level, buf):
        Domoticz.Log(f"MQTT Log: {buf}")
    
    def on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        if reason_code == 0:
            Domoticz.Log("MQTT-verbinding netjes verbroken")
        else:
            Domoticz.Error(
                f"MQTT-verbinding onverwacht verbroken: {reason_code}"
            )
    
    def on_connect(self, client, userdata, flags, rc, properties=None):
        """Wordt aangeroepen wanneer de verbinding met de broker is gemaakt."""
        if rc == 0:
            Domoticz.Log(f"Succesvol verbonden met MQTT Broker ({self.MQTT_BROKER})")
            self.client.subscribe(self.MQTT_TOPIC)
            Domoticz.Log(f"Luisteren naar topic: {self.MQTT_TOPIC}")
        else:
            Domoticz.Log(f"Verbinding mislukt met code {rc}")
    
    def on_message(self, client, userdata, msg):
        """Wordt aangeroepen wanneer er een nieuw bericht binnenkomt."""
        try:
            # Decodeer de payload naar tekst
            payload = msg.payload.decode("utf-8")
            raw_json = json.loads(payload)

            if isinstance(raw_json, list):
                if not raw_json:
                    Domoticz.Log("Leeg MQTT-event ontvangen")
                    return
                eventDict = raw_json[0]
            else:
                eventDict = raw_json

            if not isinstance(eventDict, dict):
                Domoticz.Error("Ongeldig MQTT-event: geen JSON-object")
                return

        except Exception as e:
            Domoticz.Log(f"Fout bij het verwerken van JSON: {e}")
            return

        # Controleer of de juiste velden aanwezig zijn in het bericht
        if "entity" not in eventDict or "device" not in eventDict["entity"] or "path" not in eventDict["entity"]:
            Domoticz.Log(f"Mallformed message: {eventDict}, no entity, device or path attribute")
            return
    
        self.mower_device_id = eventDict["entity"]["device"]
        deviceFound = False
        for Device in Devices:
            if ((self.mower_device_id == Devices[Device].DeviceID)):
                deviceFound = True

        if not deviceFound:
            deviceFound = self.createDevices(self.mower_device_id)

        if deviceFound:
            # update Remaining charging time (unit 1)
            if ((eventDict["entity"]["path"] == "battery/0")):
                for Device in Devices:
                    if ((self.mower_device_id == Devices[Device].DeviceID) and (Devices[Device].Unit == 1)):
                        Devices[Device].Update(nValue=0, sValue=str(datetime.timedelta(seconds=int(eventDict["payload"]["remaining_charging_time"]["vi"]))), TimedOut=False)

            # update BatteryLevel (unit 1)
            if ((eventDict["entity"]["path"] == "device/0")):
                for Device in Devices:
                    if ((self.mower_device_id == Devices[Device].DeviceID) and (Devices[Device].Unit == 1)):
                        Devices[Device].Update(nValue=0, sValue=Devices[Device].sValue, BatteryLevel=int(eventDict["payload"]["battery_level"]["vi"]), TimedOut=False)

            # update SignalLevel (unit 1)
            if ((eventDict["entity"]["path"] == "connectivity_monitoring/0")):
                for Device in Devices:
                    if ((self.mower_device_id == Devices[Device].DeviceID) and (Devices[Device].Unit == 1)):
                        Devices[Device].Update(nValue=0, sValue=Devices[Device].sValue, SignalLevel=self.calculate_rssi_scale(int(eventDict["payload"]["radio_signal_strength"]["vi"])), TimedOut=False)

            # update charging_station (unit 1)
            if ((eventDict["entity"]["path"] == "charging_station/0")):
                for Device in Devices:
                    if ((self.mower_device_id == Devices[Device].DeviceID) and (Devices[Device].Unit == 1)):
                        if eventDict["payload"]["mower_in_charging_station"]["vb"]:
                            image=Images["inchargestation"].ID if 'inchargestation' in Images else 0
                        else:
                            image=Images["outchargestation"].ID if 'outchargestation' in Images else 0
                        Devices[Device].Update(nValue=Devices[Device].nValue, sValue=Devices[Device].sValue, image=image, TimedOut=False)

            # update state selector switch (unit 2)
            if ((eventDict["entity"]["path"] == "") and ("mower_app" in eventDict["payload"])):
                # if error log it
                if (("error" in eventDict["payload"]["mower_app"]["0"])):
                    Domoticz.Log(f"Error: {eventDict['payload']['mower_app']['0']['error']['vi']} {self.get_error_message(int(eventDict['payload']['mower_app']['0']['error']['vi']))}")
                elif (("state" in eventDict["payload"]["mower_app"]["0"])):
                    for Device in Devices:
                        if ((self.mower_device_id == Devices[Device].DeviceID) and (Devices[Device].Unit == 2)):
                            # selectorOptions=["UNKNOWN", "NOT_APPLICABLE", "PAUSED", "IN_OPERATION", "WAIT_UPDATING", "WAIT_POWER_UP", "RESTRICTED", "OFF", "STOPPED", "ERROR", "FATAL_ERROR", "ERROR_AT_POWER_UP"]
                            try:
                                if ((int(eventDict["payload"]["mower_app"]["0"]["state"]["vi"]) == 7)): 
                                    nValue=0
                                else:
                                    nValue=1
                                Devices[Device].Update(nValue=nValue, sValue=str(int(eventDict["payload"]["mower_app"]["0"]["state"]["vi"])*10), TimedOut=False)
                            except:
                                Domoticz.Log(f"Unhandeld message: {eventDict}")

            # update activity selector switch (unit 3)
            if ((eventDict["entity"]["path"] == "") and ("mower_app" in eventDict["payload"])):
                if (("activity" in eventDict["payload"]["mower_app"]["0"])):
                    for Device in Devices:
                        if ((self.mower_device_id == Devices[Device].DeviceID) and (Devices[Device].Unit == 3)):
                            # selectorOptions=["UNKNOWN", "NOT_APPLICABLE", "MOWING", "GOING_HOME", "CHARGING", "LEAVING", "PARKED_IN_CS", "STOPPED_IN_GARDEN"]
                            Devices[Device].Update(nValue=1, sValue=str(int(eventDict["payload"]["mower_app"]["0"]["activity"]["vi"])*10), TimedOut=False)

            # update mode selector switch (unit 4)
            if ((eventDict["entity"]["path"] == "system_power/0")):
                for Device in Devices:
                    if ((self.mower_device_id == Devices[Device].DeviceID) and (Devices[Device].Unit == 4)):
                        # selectorOptions=["MAIN_AREA", "SECONDARY_AREA", "HOME", "DEMO", "UNKNOWN"]
                        Devices[Device].Update(nValue=1, sValue=str(int(eventDict["payload"]["mode"]["vi"])*10), TimedOut=False)

            # Log error on mower_app/0
            if ((eventDict["entity"]["path"] == "mower_app/0") and ("error" in eventDict["payload"])):
                Domoticz.Log(f"Error: {eventDict['payload']['error']['vi']} {self.get_error_message(int(eventDict['payload']['error']['vi']))}")

    def onStop(self):
        Domoticz.Log("onStop called")
        # Veilig de MQTT background loop stoppen
        if self.client is not None:
            try:
                self.client.disconnect()
                self.client.loop_stop()
                Domoticz.Log("MQTT achtergrond-thread en verbinding succesvol gestopt.")
            except Exception as e:
                Domoticz.Error(f"Fout tijdens stoppen MQTT loop of verbinding: {str(e)}")
        
        Domoticz.Log("onStop succesvol afgerond.")

    def onCommand(self, Unit, Command, Level, Color):
        Domoticz.Log("onCommand called for Unit " + str(Unit) + ": Parameter '" + str(Command) + "', Level: " + str(Level) + "', Color: " + str(Color))

        # ============================================================
        # Unit 5 - Manual start timer
        # ============================================================
        if Unit == 5:
            if not self.mower_device_id:
                Domoticz.Error("Geen Gardena maaier device-ID beschikbaar")
                return
        
            # Ingestelde maaiduur omrekenen naar seconden
            duration_seconds = int(float(Level) * 3600)
        
            # Verhoog sequence
            self.sequence += 1
        
            # MQTT-commando samenstellen
            command = [{
                "op": "execute",
                "entity": {
                    "device": self.mower_device_id,
                    "path": "actuator/0/start"
                },
                "metadata": {
                    "sequence": self.sequence
                },
                "payload": {
                    "as": f"as=[0='16',1='{duration_seconds}']"
                }
            }]
        
            message_str = json.dumps(command)
        
            Domoticz.Log(f"Gardena handmatige start: {duration_seconds} seconden")
        
        # ============================================================
        # Unit 6 - Start or Park
        # ============================================================
        elif Unit == 6:

            if not self.mower_device_id:
                Domoticz.Error("Geen Gardena maaier device-ID beschikbaar")
                return

            level = int(Level)

            if level == 0:
                # Start conform schedule
                path = "planner/0/clear_override"
                payload = {}
                action = "Start conform schedule"

            elif level == 10:
                # Park until next schedule
                path = "planner/0/set_override_until_next_start"
                payload = {}
                action = "Park until next schedule"

            elif level == 20:
                # Park voor 24 uur (niet permanent)
                path = "planner/0/set_override_park"
                payload = {
                    "as": "as=[0='86400']"
                }
                action = "Park for 24 hours"

            else:
                Domoticz.Error(f"Onbekend Start/Park level: {level}")
                return

            self.sequence += 1

            command = [{
                "op": "execute",
                "entity": {
                    "device": self.mower_device_id,
                    "path": path
                },
                "metadata": {
                    "sequence": self.sequence
                },
                "payload": payload
            }]

            message_str = json.dumps(command)

            Domoticz.Log(f"Gardena Start/Park: {action}")
        else:
            Domoticz.Log(f"Geen MQTT-actie voor Unit {Unit}")
            return

        Domoticz.Log(f"MQTT: {message_str}")

        result = self.client.publish(
            "gardena/command",
            message_str,
            qos=1
        )

        if result.rc != mqtt_client.MQTT_ERR_SUCCESS:
            Domoticz.Error(
                f"MQTT-publicatie mislukt: {result.rc}"
            )

    def onNotification(self, Name, Subject, Text, Status, Priority, Sound, ImageFile):
        Domoticz.Log("Notification: " + Name + "," + Subject + "," + Text + "," + Status + "," + str(Priority) + "," + Sound + "," + ImageFile)

_plugin = None

def onStart():
    global _plugin
    if _plugin is None: 
        _plugin = BasePlugin()
    _plugin.onStart()

def onStop():
    global _plugin
    if _plugin:
        _plugin.onStop()

def onCommand(Unit, Command, Level, Color):
    global _plugin
    if _plugin:
        _plugin.onCommand(Unit, Command, Level, Color)

def onNotification(Name, Subject, Text, Status, Priority, Sound, ImageFile):
    global _plugin
    if _plugin:
        _plugin.onNotification(Name, Subject, Text, Status, Priority, Sound, ImageFile)
