import requests, json
from _core._utils import formAll, mainRequests, formatResults, perform_main_request, human_sleep

def _parse_fb_response(text: str) -> dict:
    text = text.strip()
    if text.startswith("for (;;);"):
        text = text.split("for (;;);", 1)[-1].strip()
    if not text:
        return {}
    return json.loads(text)

def func(dataFB, threadID, idUser, NewNickname):

    dataForm = formAll(dataFB, requireGraphql=False)
    dataForm["nickname"] = NewNickname
    dataForm["participant_id"] = idUser
    dataForm["thread_or_other_fbid"] = str(threadID)

    human_sleep(0.3, 0.9)
    status, raw = perform_main_request(mainRequests(
        "https://www.facebook.com/messaging/save_thread_nickname/?source=thread_settings&dpr=1",
        dataForm,
        dataFB["cookieFacebook"]
    ), method="post")
    sendRequests = _parse_fb_response(raw)

    if sendRequests.get("error"):
        match sendRequests.get("error"):
            case 1545014:
                return formatResults("error", "Người dùng không tồn tại trong nhóm/cuộc trò chuyện.")
            case 1357031:
                return formatResults("error", "Người dùng không tồn tại.")
            case _:
                return formatResults("error", f"Lỗi Facebook #{sendRequests.get('error')}.")
    else:
        return formatResults("success", "Thay đổi biệt danh người dùng thành công.")