import requests, json
from _core._utils import formAll, mainRequests, safe_parse_fb_response, perform_main_request, human_sleep

def func(messageID, dataFB):

     dataForm = formAll(dataFB, requireGraphql=False)
     dataForm["message_id"] = messageID

     human_sleep(0.2, 0.6)
     status, raw = perform_main_request(mainRequests("https://www.facebook.com/messaging/unsend_message/", dataForm, dataFB["cookieFacebook"]), method="post")
     sendRequests = safe_parse_fb_response(raw)

     if (sendRequests.get("error")):
          return Exception({"error": str(sendRequests)})
     return {
          "success": 1,
          "messages": "Thu hồi tin nhắn thành công."
     }