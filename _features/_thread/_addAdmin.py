import requests, json
from _core._utils import formAll, mainRequests, formatResults, safe_parse_fb_response, perform_main_request, human_sleep

def func(dataFB, threadID, idUser, statusChoice=True):
    dataForm = formAll(dataFB, requireGraphql=False)
    dataForm["thread_fbid"] = str(threadID)
    dataForm["admin_ids[0]"] = str(idUser)
    dataForm["add"] = statusChoice

    human_sleep(0.3, 0.9)
    status, raw = perform_main_request(mainRequests("https://www.facebook.com/messaging/save_admins/?dpr=1", dataForm, dataFB["cookieFacebook"]), method="post")
    sendRequests = safe_parse_fb_response(raw)

    if sendRequests.get("error"):
        error = sendRequests["error"]
        match error:
            case 1976004:
                return formatResults("error", "Bạn không phải là quản trị viên.")
            case 1357031:
                return formatResults("error", "Chủ đề này không phải là một cuộc trò chuyện nhóm.")
            case _:
             return formatResults("error", "Lỗi không xác định.")
    else:
        return formatResults("success", "Thêm admin cho nhóm thành công.")