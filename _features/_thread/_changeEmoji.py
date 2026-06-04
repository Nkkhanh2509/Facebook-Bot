import requests, json
from _core._utils import formAll, mainRequests, formatResults, safe_parse_fb_response, perform_main_request, human_sleep

def func(dataFB, threadID, newEmoji):
    dataForm = formAll(dataFB, requireGraphql=False)
    dataForm["emoji_choice"] = newEmoji
    dataForm["thread_or_other_fbid"] = threadID

    human_sleep(0.3, 0.9)
    status, raw = perform_main_request(mainRequests("https://www.facebook.com/messaging/save_thread_emoji/?source=thread_settings&__pc=EXP1%3Amessengerdotcom_pkg", dataForm, dataFB["cookieFacebook"]), method="post")
    sendRequests = safe_parse_fb_response(raw)

    if (sendRequests.get("error")):
        error = sendRequests.get("error")
        if error == 1357031:
            return formatResults("error", "Không thể thay đổi trạng thái emoji của một cuộc trò chuyện không tồn tại.")
        else:
            return formatResults("error", "Lỗi không xác định.")
    else:
            return formatResults("success", "Thay đổi biểu tượng cảm xúc nhanh thành công.")