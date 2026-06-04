import json
import ssl
import time
import datetime
import attr
import paho.mqtt.client as mqtt
from urllib.parse import urlparse
from _core._session import dataGetHome
from _core._utils import generate_session_id, generate_client_id, json_minimal, log
from _features._thread import *

class listeningEvent:
     _on_message = attr.ib()
     def __init__(self, dataFB, config=None):
          self.config = config or {}
          self.bodyResults = {
               "body": None,
               "timestamp": 0,
               "userID": 0,
               "messageID": None,
               "replyToID": 0,
               "type": None,
               "mentions": {},
               "attachments": {
                    "id": 0,
                    "url": None,
               }
          }
          self.syncToken = None
          self.lastSeqID = None
          self.dataFB = dataFB
          self._has_warned_small_seq = False
          try:
               self.fbt = _all_thread_data.func(dataFB, bypass_cache=True)
          except Exception as err:
               log("err", f"failed initial thread data fetch: {err}")
               self.fbt = {}

     def _coerce_seq_id(self, value, source="seq_id"):
          try:
               seq_id = int(str(value).strip())
          except (TypeError, ValueError):
               log("warn", f"ignore invalid {source}: {value}")
               return None

          if seq_id < 0:
               log("warn", f"ignore invalid negative {source}: {seq_id}")
               return None
          return seq_id

     def _set_last_seq_id(self, value, source="seq_id", allow_reset=False):
          seq_id = self._coerce_seq_id(value, source)
          if seq_id is None:
               return False

          previous = self._coerce_seq_id(self.lastSeqID, "previous last_seq_id") if self.lastSeqID is not None else None
          if previous is not None and seq_id < previous and not allow_reset:
               log("warn", f"ignore stale {source}: {seq_id} < {previous}")
               return False

          self.lastSeqID = seq_id
          return True

     def _refresh_dataFB(self):
          try:
               updated = dataGetHome(self.dataFB["cookieFacebook"])
               if updated.get("FacebookID") and not updated.get("checkpoint"):
                    self.dataFB.update(updated)
                    log("bot", "Đã làm mới session Facebook từ cookie.")
                    return True
          except Exception as err:
               log("err", f"Không thể làm mới session Facebook: {err}")

          if self.config.get("fb_email") and self.config.get("fb_password"):
               log("warn", "Cookie đã hết hạn hoặc bị checkpoint. Đang tự động đăng nhập lại...")
               try:
                    from _core._facebookLogin import loginFacebook
                    email = self.config["fb_email"]
                    password = self.config["fb_password"]
                    two_fa = self.config.get("fb_2fa", "")
                    login_result = loginFacebook(email, password, two_fa).main()
                    if login_result.get("success"):
                         new_cookie = login_result["success"].get("setCookies")
                         if new_cookie:
                              self.dataFB["cookieFacebook"] = new_cookie
                              self.dataFB["cookies"] = new_cookie
                              updated = dataGetHome(new_cookie)
                              if updated.get("FacebookID") and not updated.get("checkpoint"):
                                   self.dataFB.update(updated)
                                   log("bot", "Tự động đăng nhập lại và làm mới session thành công.")
                                   return True
               except Exception as err:
                    log("err", f"Tự động đăng nhập lại thất bại: {err}")
          return False

     def get_last_seq_id(self):
          previousSeqID = self.lastSeqID
          try:
               self.fbt = _all_thread_data.func(self.dataFB, bypass_cache=True)
               nextSeqID = self.fbt.get("last_seq_id")

               if nextSeqID is None or nextSeqID < 1_000_000:
                    html_seq = self.dataFB.get("lastSeqId")
                    if html_seq and html_seq > 1_000_000:
                         log("warn", f"GraphQL seq_id={nextSeqID} invalid, "
                               f"using HTML session seq_id={html_seq}")
                         nextSeqID = html_seq
                    else:
                         if nextSeqID is not None and not self._has_warned_small_seq:
                              log("warn", f"seq_id={nextSeqID} may be too small (expect > 1,000,000). QUEUE_OVERFLOW may occur.")
                              self._has_warned_small_seq = True
                         if self._refresh_dataFB():
                              html_seq = self.dataFB.get("lastSeqId")
                              if html_seq and html_seq > 1_000_000:
                                   log("warn", f"Refreshed session and using HTML seq_id={html_seq}")
                                   nextSeqID = html_seq

               if self._set_last_seq_id(nextSeqID, "graphql sync_sequence_id", allow_reset=True):
                    pass
               elif previousSeqID is not None:
                    log("warn", f"last_seq_id unavailable, keep previous: {previousSeqID}")
                    self.lastSeqID = previousSeqID
               else:
                    self.lastSeqID = None
          except Exception as err:
               if previousSeqID is not None:
                    log("err", f"failed refreshing last_seq_id, keep previous: {err}")
                    self.lastSeqID = previousSeqID
               else:
                    log("err", f"failed refreshing last_seq_id: {err}")
                    self.lastSeqID = None
          log("bot", f"last_seq_id: {self.lastSeqID}")
          return

     def connect_mqtt(self):

          self.retry_count = 0
          self.max_retries = 3

          chat_on: bool = json_minimal(True)
          session_id = generate_session_id()
          user = {
               "u": self.dataFB["FacebookID"],
               "s": session_id,
               "chat_on": chat_on,
               "fg": False,
               "d": generate_client_id(),
               "ct": "websocket",
               "aid": 219994525426954,
               "mqtt_sid": "",
               "cp": 3,
               "ecp": 10,
               "st": "/t_ms",
               "pm": [],
               "dc": "",
               "no_auto_fg": True,
               "gas": None,
               "pack": [],
          }

          host = f"wss://edge-chat.facebook.com/chat?region=eag&sid={session_id}"
          options = {
               "client_id": "mqttwsclient",
               "username": json_minimal(user),
               "clean": True,
               "ws_options": {
                     "headers": {
                         "Cookie": self.dataFB['cookieFacebook'],
                         "Origin": "https://www.facebook.com",
                         "User-Agent": "Mozilla/5.0 (Linux; Android 9; SM-G973U Build/PPR1.180610.011) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/69.0.3497.100 Mobile Safari/537.36",
                         "Referer": "https://www.facebook.com/",
                         "Host": "edge-chat.facebook.com",
                     },
               },
               "keepalive": 10,
          }

          def _messenger_queue_publish(client: mqtt.Client, userdata, flags, reason_code, properties=None):

               if self.syncToken is None:
                    self.get_last_seq_id()
               elif self.lastSeqID is None:
                    log("warn", "syncToken exists but last_seq_id is missing; recreate Messenger sync queue.")
                    self.syncToken = None
                    self.get_last_seq_id()
               if self.lastSeqID is None:
                    log("err", "last_seq_id is None; cannot create Messenger sync queue. Refresh Facebook cookie and restart.")
                    client.disconnect()
                    return

               topics = None
               queue = {
                    "sync_api_version": 10,
                    "max_deltas_able_to_process": 1000,
                    "delta_batch_size": 500,
                    "encoding": "JSON",
                    "entity_fbid": self.dataFB['FacebookID'],
                    "orca_version": "1.2.0"
               }

               if self.syncToken is None:
                    topics = "/messenger_sync_create_queue"
                    queue["initial_titan_sequence_id"] = self.lastSeqID
                    queue["device_params"] = None
               else:
                    topics = "/messenger_sync_get_diffs"
                    queue["last_seq_id"] = self.lastSeqID
                    queue["sync_token"] = self.syncToken
               log("mqtt", f"Publishing to {topics} with seq_id: {self.lastSeqID}")

               client.publish(
                    topics,
                    json_minimal(queue),
                    qos=1,
                    retain=False,
               )

          def on_message(client, userdata, msg):
               try:
                    j = json.loads(msg.payload.decode())
                    if j.get('deltas') is not None and len(j['deltas']) > 0:
                         _ = j["deltas"][0]
                         if _.get('messageMetadata') is not None:
                              self.bodyResults["body"] = _.get("body")
                              self.bodyResults["timestamp"] = _["messageMetadata"]["timestamp"]
                              self.bodyResults["userID"] = _["messageMetadata"]["actorFbId"]
                              self.bodyResults["messageID"] = _["messageMetadata"]["messageId"]
                              self.bodyResults["replyToID"] = _["messageMetadata"]["threadKey"].get("otherUserFbId") if _["messageMetadata"]["threadKey"].get("otherUserFbId") is not None else _["messageMetadata"]["threadKey"].get("threadFbId")
                              self.bodyResults["type"] = "user" if _["messageMetadata"]["threadKey"].get("otherUserFbId") is not None else "thread"

                              try:
                                   raw_tags = _.get("data", {}).get("prng") or _.get("prng") or ""
                                   if raw_tags:
                                        tags = json.loads(raw_tags) if isinstance(raw_tags, str) else raw_tags

                                        mentions = {}
                                        for tag in (tags if isinstance(tags, list) else []):
                                             uid = str(tag.get("u") or tag.get("id") or "")
                                             name = str(tag.get("n") or tag.get("name") or "")
                                             if uid:
                                                  mentions[uid] = name
                                        self.bodyResults["mentions"] = mentions
                                   else:
                                        self.bodyResults["mentions"] = {}
                              except Exception:
                                   self.bodyResults["mentions"] = {}

                              attachments = _.get("attachments")
                              if attachments and len(attachments) > 0:
                                   try:
                                        self.bodyResults["attachments"]["id"] = attachments[0]["fbid"]
                                        self.bodyResults["attachments"]["url"] = attachments[0]["mercury"]["blob_attachment"]["preview"]["uri"]
                                   except (KeyError, TypeError, IndexError):
                                        self.bodyResults["attachments"]["id"] = "Unable to retrieve attachment ID"
                    if "syncToken" in j and "firstDeltaSeqId" in j:
                         self.syncToken = j["syncToken"]
                         self._set_last_seq_id(j.get("lastIssuedSeqId") or j.get("firstDeltaSeqId"), "mqtt first/last seq_id")
                         self.retry_count = 0
                         return
                    if "lastIssuedSeqId" in j:
                         self._set_last_seq_id(j["lastIssuedSeqId"], "mqtt lastIssuedSeqId")
                    if "errorCode" in j:
                         error = j["errorCode"]
                         log("err", f"ERR {error}")

                         is_queue_overflow = error == 100 or str(error).upper() == "ERROR_QUEUE_OVERFLOW"
                         if is_queue_overflow:
                              log("warn", "Queue overflow - resetting and retrying...")
                              self.syncToken = None
                              self.retry_count += 1

                              self.get_last_seq_id()
                              if self.lastSeqID is None:
                                   log("err", "Cannot recover queue: last_seq_id is still None. Refresh Facebook cookie and restart.")
                                   self.mqtt.disconnect()
                                   return
                              if self.retry_count > self.max_retries:
                                   log("err", "Max queue-overflow retries reached - full reconnect")
                                   self.retry_count = 0
                                   self.mqtt.disconnect()
                                   time.sleep(10)
                                   self.connect_mqtt()
                                   return

                              queue = {
                                   "sync_api_version": 10,
                                   "max_deltas_able_to_process": 1000,
                                   "delta_batch_size": 500,
                                   "encoding": "JSON",
                                   "entity_fbid": self.dataFB['FacebookID'],
                                   "initial_titan_sequence_id": self.lastSeqID,
                                   "device_params": None,
                                   "orca_version": "1.2.0"
                              }
                              log("mqtt", f"Publishing to /messenger_sync_create_queue with seq_id: {self.lastSeqID}")
                              client.publish(
                                   "/messenger_sync_create_queue",
                                   json_minimal(queue),
                                   qos=1,
                                   retain=False,
                              )
                         else:
                            log("err", "Max retries reached - full reconnect")
                            self.retry_count = 0
                            self.mqtt.disconnect()
                            time.sleep(10)
                            self.connect_mqtt()

                         return

               except json.JSONDecodeError:
                    log("err", "ERR Failed parsing MQTT data on /t_ms as JSON")
               except Exception as exc:
                    log("err", f"ERR Exception in on_message: {exc}")

          def on_disconnect(client, userdata, disconnect_flags, reason_code=None, properties=None):
                 log("mqtt", f"Disconnected with result code {reason_code}")
                 _rc_val = int(reason_code) if reason_code is not None else 0
                 if _rc_val != 0:
                      log("warn", "Unexpected disconnect - reconnecting in 10s...")
                      time.sleep(10)
                      self.connect_mqtt()

          def on_subscribe(client, userdata, mid, granted_qos):
                 log("mqtt", f"Subscribed: {mid} (QoS {granted_qos})")

          def on_unsubscribe(client, userdata, mid):
                 log("mqtt", f"Unsubscribed: {mid}")

          def on_log(client, userdata, level, buf):
                 pass

          self.mqtt = mqtt.Client(
               callback_api_version=mqtt.CallbackAPIVersion.VERSION1,
               client_id=options["client_id"],
               clean_session=options["clean"],
               protocol=mqtt.MQTTv31,
               transport="websockets",
          )

          self.mqtt.tls_set(certfile=None, keyfile=None, cert_reqs=ssl.CERT_NONE, tls_version=ssl.PROTOCOL_TLSv1_2)

          self.mqtt.on_connect = _messenger_queue_publish
          self.mqtt.on_message = on_message
          self.mqtt.on_disconnect = on_disconnect
          self.mqtt.on_subscribe = on_subscribe
          self.mqtt.on_unsubscribe = on_unsubscribe

          self.mqtt.username_pw_set(username=options["username"])
          parsed_host = urlparse(host)

          self.mqtt.ws_set_options(
               path=f"{parsed_host.path}?{parsed_host.query}",
               headers=options["ws_options"]["headers"],
          )

          self.mqtt.connect(
               host=options["ws_options"]["headers"]["Host"],
               port=443,
               keepalive=options["keepalive"],
          )
          self.mqtt.loop_forever()

"""
# This is example code:
from _core._session import dataGetHome
from _messaging._listening import listeningEvent

dataFB = dataGetHome('cookie Facebook')
_ = listeningEvent(dataFB)
_.get_last_seq_id()
_.connect_mqtt()
"""