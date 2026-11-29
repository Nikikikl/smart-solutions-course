"""Shared local MQTT adapter. The broker ACL authenticates publisher topics."""

import json
import logging
from threading import Event
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
import base64
import sqlite3

from ..src.record import key, manifest_for, strict_json, topic


class DenyRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def upload(port, username, password, path, data, meta):
    client = build_opener(ProxyHandler({}), DenyRedirect())
    auth = base64.b64encode(f"{username}:{password}".encode()).decode()
    request = Request(f"http://127.0.0.1:{port}/files/{path}", data=data, method="PUT",
                      headers={"Authorization": "Basic " + auth, "X-SHA256": meta["sha256"]})
    with client.open(request, timeout=3) as response:
        if response.status != 204:
            raise OSError("Failiteenus ei kinnitanud salvestust.")


def envelope(record, files):
    return json.dumps({"record": record, "files": manifest_for(files)}, separators=(",", ":")).encode()


class Mqtt:
    def __init__(self, username, password, subscriptions, handler):
        import paho.mqtt.client as mqtt

        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv5)
        self.client.username_pw_set(username, password)
        self.client.reconnect_delay_set(1, 5)
        self.ready = Event()
        self.subscriptions = subscriptions
        self.handler = handler
        self.client.on_connect = self.connected
        self.client.on_subscribe = self.subscribed
        self.client.on_disconnect = lambda *_: self.ready.clear()
        self.client.on_message = self.message

    def connected(self, client, _data, _flags, reason, _props):
        if not reason.is_failure:
            client.subscribe([(name, 1) for name in self.subscriptions])

    def subscribed(self, _client, _data, _mid, reasons, _props):
        if reasons and all(not reason.is_failure and reason.value == 1 for reason in reasons):
            self.ready.set()

    def message(self, _client, _data, message):
        if message.retain or message.qos != 1:
            return
        try:
            self.handler(message.topic, message.payload)
        except (ValueError, OSError, sqlite3.Error):
            logging.getLogger(__name__).warning("Lab 4 sõnum jäi kinnitamata.")

    def start(self, port):
        self.client.connect_async("127.0.0.1", port, 15)
        self.client.loop_start()

    def close(self):
        self.client.disconnect()
        self.client.loop_stop()
        self.ready.clear()

    def publish(self, subject, value):
        return self.client.publish(subject, value, qos=1, retain=False)


class Writer:
    def __init__(self, receiver, username, password):
        self.receiver = receiver
        subjects = [topic(*identity, "cycles") for identity in sorted(receiver.identities)]
        self.link = Mqtt(username, password, subjects, self.receive)
        self.drop_next_ack = False

    def receive(self, subject, payload):
        ack = self.receiver.insert(subject, payload)
        if self.drop_next_ack:
            self.drop_next_ack = False
            return
        self.link.publish(topic(ack["team"], ack["station_id"], "stored"), json.dumps(ack))


class Sender:
    def __init__(self, outbox, username, password, file_port):
        self.outbox, self.username, self.password, self.file_port = outbox, username, password, file_port
        self.subject = topic(outbox.team, outbox.station, "stored")
        self.link = Mqtt(username, password, [self.subject], self.receive)

    def receive(self, subject, payload):
        if subject == self.subject:
            self.outbox.acknowledge(strict_json(payload))

    def tick(self):
        if not self.link.ready.is_set():
            return False
        delivery = self.outbox.next_delivery()
        if delivery is None:
            return False
        record, files, _sha = delivery
        meta = manifest_for(files)
        try:
            for path, data in files.items():
                upload(self.file_port, self.username, self.password, path, data, meta[path])
        except HTTPError as error:
            if error.code == 409:
                team, station, cycle = key(record)
                # Ask the receiver to classify a committed-key conflict. Its
                # file verification withholds stored for uncommitted keys.
                self.link.publish(topic(team, station, "cycles"), envelope(record, files))
            return False
        except (OSError, URLError):
            return False
        self.link.publish(topic(*key(record)[:2], "cycles"), envelope(record, files))
        return True
