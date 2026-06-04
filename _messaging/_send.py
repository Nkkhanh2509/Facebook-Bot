import json, random, requests, time
from _core._utils import gen_threading_id, mainRequests, formAll, safe_parse_fb_response

class api:

     def __init__(self):

          self.dataFB, self.content, self.ID, self.typeAttachment, self.attachmentID, self.typeChat, self.replyStatus, self.messageID = [None] * 8
          self.properties = ["is_unread", "is_cleared", "is_forward", "is_filtered_content", "is_filtered_content_bh", "is_filtered_content_account", "is_filtered_content_quasar", "is_filtered_content_invalid_app", "is_spoof_warning"]
          self.dictAttachment = {

               "gif": "gif_ids",
               "image": "image_ids",
               "video": "video_ids",
               "file": "file_ids",
               "audio": "audio_ids",
               None: "this is not a Attachment we requested, try again later (đây không phải là Tệp đính kèm mà chúng tôi đã yêu cầu, hãy thử lại sau)"
          }

     def send(self, dataFB, contentSend, threadID, typeAttachment=None, attachmentID=None, typeChat=None, replyMessage=None, messageID=None):

          self.dataFB = dataFB
          self.content = str(contentSend)
          self.ID = threadID
          self.typeAttachment = typeAttachment
          self.attachmentID = attachmentID
          self.typeChat = typeChat
          self.replyStatus = replyMessage
          self.messageID = messageID

          self.sendMessage()
          self.removeValueToInputed()

          return self.results

     def removeValueToInputed(self):
          self.typeAttachment, self.attachmentID, self.typeChat, self.replyStatus, self.messageID = [None] * 5

     def attributeValues(self):

          for properties in self.properties:
               if self.dataForm.get(properties) is None:
                    self.dataForm[properties] = False

     def attachmentCheck(self):

          if (self.typeAttachment != None and self.attachmentID != None):
               self.dataForm["has_attachment"] = True
               self.dictItemAttachment = self.dictAttachment[self.typeAttachment]
               if (isinstance(self.attachmentID, list)):
                    for j, idAttach in enumerate(self.attachmentID):
                         self.dataForm[f"{self.dictItemAttachment}[{j}]"] = idAttach
               else:
                    if (isinstance(self.attachmentID, str) or isinstance(self.attachmentID, int)):
                         self.dataForm[f"{self.dictItemAttachment}[0]"] = self.attachmentID

     def removeDataAttachmentCheck(self):

          if self.dataForm.get('has_attachment'):
               if (isinstance(self.attachmentID, list)):
                    for ij, idAttach in enumerate(self.attachmentID):
                         del self.dataForm[f"{self.dictItemAttachment}[{ij}]"]
                    del self.dataForm["has_attachment"]
                    return
               del self.dataForm[f"{self.dictItemAttachment}[0]"], self.dataForm["has_attachment"]
               return

     def replyCheck(self):

          if (self.replyStatus is not None):
               self.dataForm["replied_to_message_id"] = self.messageID

     def sendMessage(self):

          self.dataForm = formAll(self.dataFB, requireGraphql=False)

          if (self.typeChat == "user"):
               if (isinstance(self.ID, list)):
                    for i,threadID in enumerate(self.ID):
                         self.dataForm["specific_to_list[" + str(i)+ "]"] = "fbid:" + threadID
                    self.dataForm["specific_to_list[" + str(len(threadID)) + "]"] = "fbid:" + self.dataFB["FacebookID"]
               else:
                    self.dataForm["specific_to_list[0]"] = "fbid:" + self.ID
                    self.dataForm["specific_to_list[1]"] = "fbid:" + self.dataFB["FacebookID"]
                    self.dataForm["other_user_fbid"] = self.ID
          else:
               self.dataForm["thread_fbid"] = self.ID

          self.attributeValues()
          self.dataForm["action_type"] = "ma-type:user-generated-message"
          self.dataForm["client"] = "mercury"
          self.dataForm["body"] = self.content
          self.dataForm["author"] = "fbid:" + self.dataFB["FacebookID"]
          self.dataForm["timestamp"] =  int(time.time() * 1000)
          self.dataForm["timestamp_absolute"] = "Today"
          self.dataForm["source"] = "source:chat:web"
          self.dataForm["source_tags[0]"] = "source:chat"
          self.dataForm["client_thread_id"] = "root:" + gen_threading_id()
          self.dataForm["offline_threading_id"] = gen_threading_id()
          self.dataForm["message_id"] = gen_threading_id()
          self.dataForm["threading_id"] = "<{}:{}-{}@mail.projektitan.com>".format(int(time.time() * 1000), int(random.random() * 4294967295), hex(int(random.random() * 2 ** 31))[2:])
          self.dataForm["ephemeral_ttl_mode"] = "0"
          self.dataForm["manual_retry_cnt"] = "0"
          self.dataForm["ui_push_phase"] = "V3"

          self.replyCheck()
          self.attachmentCheck()
          self.sendRequests()
          self.removeDataAttachmentCheck()

     def sendRequests(self):

          _main = mainRequests("https://www.facebook.com/messaging/send/", self.dataForm, self.dataFB["cookieFacebook"])
          sendRequests = requests.post(**_main).text
          sendRequests = safe_parse_fb_response(sendRequests)
          if sendRequests.get('payload'):
               _ = sendRequests["payload"]["actions"][0]
               self.results = {
                    "success": 1,
                    "payload": {
                         "messageID": _["message_id"],
                         "timestamp": _["timestamp"]
                    }
               }
               return
          self.results = {
               "error": 1,
               "payload": {
                    "error-decription": sendRequests["errorDescription"],
                    "error-code": sendRequests["error"]
               }
          }
          return

          return