import requests, time
from _core._utils import formAll, mainRequests, formatResults, gen_threading_id, safe_parse_fb_response, perform_main_request, human_sleep

def func(dataFB, threadID, userID):
    dataForm = formAll(dataFB, requireGraphql=False)

    if not isinstance(userID, list):
        user_ids = [str(userID)]
    else:
        user_ids = [str(uid) for uid in userID]

    msg_id = gen_threading_id()

    dataForm["client"] = "mercury"
    dataForm["action_type"] = "ma-type:log-message"
    dataForm["author"] = "fbid:" + str(dataFB["FacebookID"])
    dataForm["thread_id"] = ""
    dataForm["timestamp"] = int(time.time() * 1000)
    dataForm["timestamp_absolute"] = "Today"
    dataForm["timestamp_relative"] = "Today"
    dataForm["timestamp_time_passed"] = "0"
    dataForm["is_unread"] = False
    dataForm["is_cleared"] = False
    dataForm["is_forward"] = False
    dataForm["is_filtered_content"] = False
    dataForm["is_filtered_content_bh"] = False
    dataForm["is_filtered_content_account"] = False
    dataForm["is_spoof_warning"] = False
    dataForm["source"] = "source:chat:web"
    dataForm["source_tags[0]"] = "source:chat"
    dataForm["log_message_type"] = "log:subscribe"
    dataForm["status"] = "0"
    dataForm["offline_threading_id"] = msg_id
    dataForm["message_id"] = msg_id
    dataForm["threading_id"] = msg_id
    dataForm["manual_retry_cnt"] = "0"
    dataForm["thread_fbid"] = str(threadID)

    for i, uid in enumerate(user_ids):
        dataForm[f"log_message_data[added_participants][{i}]"] = "fbid:" + uid

    try:
        human_sleep(0.3, 1.0)
        status, raw = perform_main_request(
            mainRequests(
                "https://www.facebook.com/messaging/send/",
                dataForm,
                dataFB["cookieFacebook"]
            ),
            method="post",
        )
        payload = safe_parse_fb_response(raw)

        if payload.get("error"):
            error_code = payload.get("error")
            return formatResults("error", f"Facebook Error #{error_code}: {payload.get('errorDescription', 'Lỗi không xác định')}")

        return formatResults("success", f"Đã thêm {len(user_ids)} thành viên thành công.")
    except Exception as exc:
        return formatResults("error", f"Exception: {exc}")