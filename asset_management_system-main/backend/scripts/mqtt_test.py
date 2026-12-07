#!/usr/bin/env python3
"""
Simple MQTT publisher.

Reads each line from a data file and publishes it to an MQTT topic on a
periodic loop. Intended as a quick test harness for feeding reader/scan
data into the ingestion pipeline (MQTT -> Django consumer -> buffer -> Celery).

Fill in the placeholder MQTT_CONFIG values below with real broker details.
"""

import time
import logging
import paho.mqtt.client as mqtt

# --------------------------------------------------------------------------
# MQTT CONFIG - PLACEHOLDER, replace with actual values
# --------------------------------------------------------------------------
MQTT_CONFIG = {
    "broker_host": "localhost",       # e.g. "mqtt.dev.gwcassetvision.com"
    "broker_port": 1883,              # 8883 if using TLS
    "username": "",
    "password": "",
    "client_id": "abc",
    "topic": "ams/t/321cedb2-2511-4358-8326-95e47f4b483d/r/WAREHOUSE1",
    "use_tls": False,
    "qos": 1,
}

# --------------------------------------------------------------------------
# Script settings
# --------------------------------------------------------------------------
DATA_FILE_PATH = "tags.txt"   # path to the txt file with lines to publish
PUBLISH_INTERVAL_SECONDS = 1              # delay between each publish
LOOP_FOREVER = True                       # if False, publishes the file once then exits
CONNECT_TIMEOUT_SECONDS = 10               # how long to wait for CONNACK before giving up

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("mqtt_publisher")


def build_client() -> mqtt.Client:
    client = mqtt.Client(client_id=MQTT_CONFIG["client_id"])

    if MQTT_CONFIG.get("username"):
        client.username_pw_set(MQTT_CONFIG["username"], MQTT_CONFIG["password"])

    if MQTT_CONFIG.get("use_tls"):
        client.tls_set()

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect

    return client


_connected = False


def on_connect(client, userdata, flags, rc):
    global _connected
    if rc == 0:
        _connected = True
        logger.info("Connected to MQTT broker at %s:%s", MQTT_CONFIG["broker_host"], MQTT_CONFIG["broker_port"])
    else:
        _connected = False
        logger.error(
            "Failed to connect to broker, return code %s (%s)", rc, mqtt.connack_string(rc)
        )


def on_disconnect(client, userdata, rc):
    global _connected
    _connected = False
    logger.warning("Disconnected from broker, return code %s (%s)", rc, mqtt.error_string(rc))


def read_lines(file_path: str):
    with open(file_path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def publish_lines(client: mqtt.Client, lines):
    for line in lines:
        result = client.publish(MQTT_CONFIG["topic"], payload=line, qos=MQTT_CONFIG["qos"])
        status = result[0]
        if status == mqtt.MQTT_ERR_SUCCESS:
            logger.info("Published to %s: %s", MQTT_CONFIG["topic"], line)
        else:
            logger.error(
                "Failed to publish message: %s (rc=%s, %s)", line, status, mqtt.error_string(status)
            )
    time.sleep(PUBLISH_INTERVAL_SECONDS)


def main():
    client = build_client()
    client.connect(MQTT_CONFIG["broker_host"], MQTT_CONFIG["broker_port"])
    client.loop_start()

    waited = 0.0
    while not _connected and waited < CONNECT_TIMEOUT_SECONDS:
        time.sleep(0.2)
        waited += 0.2

    if not _connected:
        logger.error(
            "Still not connected after %ss - aborting instead of publishing into a dead connection. "
            "Check broker_host/port/username/password/TLS in MQTT_CONFIG and the on_connect log above.",
            CONNECT_TIMEOUT_SECONDS,
        )
        client.loop_stop()
        return

    try:
        while True:
            lines = read_lines(DATA_FILE_PATH)
            if not lines:
                logger.warning("No data found in %s", DATA_FILE_PATH)
            else:
                publish_lines(client, lines)

            if not LOOP_FOREVER:
                break

    except KeyboardInterrupt:
        logger.info("Interrupted by user, shutting down.")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()