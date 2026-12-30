# Domoticz---GardenaSmart
Domoticz plugin for connecting locally with you gateway. This plugin operates without the Husqvarna/Gardena Cloud API, retrieving information or sending commands directly to a Gardena Gateway. The plugin supports the following functionality.

Read only:
- Battery level
- Status
- Activity
- Mode

Commands:
- Manual mowing time
- Start or Park

Errors are added to the Domoticz Log

Tested with a Gardena Sileno Max robotic lawnmower in combination with a Gardena Gateway. Probably work with all Gardena Sileno mowers and more.

Installation Domoticz plugin:
cd ~/domoticz/plugins
git clone https://github.com/sydspost/Domoticz---GardenaSmart
mv Domoticz---GardenaSmart GardenaSmart
cd GardenaSmart
pip3 install -r requirements.txt
sudo /etc/init.d/domoticz.sh restart

Installation on Gardena Gateway:
```cd ~/domoticz/plugins/GardenaSmart/gateway
./enable_ssh_on_gateway.sh <ip-address> <ID>  # ID are the first 8 characters of your 36 characters of your Gateway ID, which is on the back of the gateway
ssh root@<ip-address>
````

Futher on your Gateway:
```root@GARDENA-XXXXXX:~# scp pi@<ip-address of your domoticz server>:/home/pi/domoticz/plugins/GardenaSmart/gateway.cfg .
root@GARDENA-XXXXXX:~# scp pi@<ip-address of your domoticz server>:/home/pi/domoticz/plugins/GardenaSmart/gateway.py .
root@GARDENA-XXXXXX:~# scp pi@<ip-address of your domoticz server>:/home/pi/domoticz/plugins/GardenaSmart/gardenasmart.service .
root@GARDENA-XXXXXX:~# opkg update
root@GARDENA-XXXXXX:~# opkg install python3-pip
root@GARDENA-XXXXXX:~# pip3 install paho-mqtt
root@GARDENA-XXXXXX:~# vi gateway.cfg  # change mqtt_broker_ip, mqtt_broker_port, and save file
root@GARDENA-XXXXXX:~# systemctl --system daemon-reload
root@GARDENA-XXXXXX:~# systemctl enable gardenasmart
root@GARDENA-XXXXXX:~# systemctl start gardenasmart
root@GARDENA-XXXXXX:~# exit
```

Add the plugin to Domoticz via Settings > Hardware. Enter the IP address and port number of your MQTT server.

Enjoy

Full (Dutch) story on https://www.sydspost.nl/index.php/2026/12/30/domoticz-plugin-for-gardena-smart/ 


Add the plugin to Domoticz via Settings, Hardware. 
