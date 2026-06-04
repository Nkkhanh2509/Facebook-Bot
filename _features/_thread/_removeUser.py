import requests, json
from _core._utils import formAll, mainRequests, formatResults, perform_main_request, human_sleep

def _parse_fb_response(text: str) -> dict:
    text = text.strip()
    if text.startswith("for (;;);"):
        text = text.split("for (;;);", 1)[-1].strip()
    if not text:
        return {}
    return json.loads(text)

def func(dataFB, threadID, userID):
    dataForm = formAll(dataFB, requireGraphql=False)
    dataForm["uid"]       = str(userID)
    dataForm["thread_fbid"] = str(threadID)

    try:
        human_sleep(0.3, 1.0)
        status, raw = perform_main_request(
            mainRequests(
                "https://www.facebook.com/chat/remove_participants/",
                dataForm,
                dataFB["cookieFacebook"],
            ),
            method="post",
        )

        payload = _parse_fb_response(raw)

        if payload.get("error"):
            match payload["error"]:
                case 1976004:
                    return formatResults("error", "Bot không có quyền quản trị viên trong nhóm này.")
                case 1357031:
                    return formatResults("error", "Đây không phải cuộc trò chuyện nhóm.")
                case 1545014:
                    return formatResults("error", "Người dùng không tồn tại trong nhóm.")
                case _:
                    return formatResults("error", f"Lỗi Facebook #{payload['error']}.")
        else:
            return formatResults("success", f"Đã kick {userID} khỏi nhóm thành công.")

    except Exception as exc:
        return formatResults("error", f"Exception: {exc}")