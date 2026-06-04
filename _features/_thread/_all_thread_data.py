import requests, random, time, json, threading
from _core._utils import formAll, mainRequests, perform_main_request, human_sleep

GRAPHQLBATCH_TIMEOUT = (10, 60)
GRAPHQLBATCH_RETRIES = 2

_thread_data_cache = None
_thread_data_cache_time = 0.0
_thread_data_cache_lock = threading.Lock()

def _parse_graphqlbatch_response(text):
    text = (text or "").strip()
    if text.startswith("for (;;);"):
        text = text.split("for (;;);", 1)[1].lstrip()

    decoder = json.JSONDecoder()
    idx = 0
    objects = []
    while idx < len(text):
        while idx < len(text) and text[idx].isspace():
            idx += 1
        if idx >= len(text):
            break
        obj, end = decoder.raw_decode(text, idx)
        objects.append(obj)
        idx = end

    for obj in objects:
        if isinstance(obj, dict) and "o0" in obj:
            return obj

    raise ValueError("Không tìm thấy object o0 trong response GraphQL batch.")

def _normalize_seq_id(value):
    try:
        seq_id = int(str(value).strip())
    except (TypeError, ValueError):
        return None

    if seq_id < 0:
        return None
    return seq_id

def _post_graphqlbatch(dataForm, dataFB):
    request_args = mainRequests(
        "https://www.facebook.com/api/graphqlbatch/",
        dataForm,
        dataFB["cookieFacebook"],
    )

    timeout = request_args.get("timeout")

    if isinstance(timeout, (list, tuple)):
        request_args["timeout"] = int(timeout[-1])

    last_text = None
    for attempt in range(GRAPHQLBATCH_RETRIES + 1):
        human_sleep(0.2, 0.6)
        status, text = perform_main_request(request_args, method="post")
        last_text = text
        if status and status < 400 and text:

            class ResponseLike:
                def __init__(self, text, elapsed=0.0):
                    self.text = text
                    import types, datetime
                    self.elapsed = types.SimpleNamespace(total_seconds=lambda: elapsed)
                def raise_for_status(self):
                    return None
            return ResponseLike(text, elapsed=0.1)
        if attempt < GRAPHQLBATCH_RETRIES:
            continue
    raise RuntimeError(f"GraphQL batch failed: {last_text}")

def func(dataFB, bypass_cache=False):
    global _thread_data_cache, _thread_data_cache_time

    now = time.time()
    cache_ttl = 5.0

    with _thread_data_cache_lock:
        if not bypass_cache and _thread_data_cache is not None and (now - _thread_data_cache_time < cache_ttl):
            return _thread_data_cache

    randomNumber = str(int(format(int(time.time() * 1000), "b") + ("0000000000000000000000" + format(int(random.random() * 4294967295), "b"))[-22:], 2))
    dataForm = formAll(dataFB, requireGraphql=0)

    dataForm["queries"] = json.dumps({
        "o0": {
            "doc_id": "3336396659757871",
            "query_params": {
                    "limit": 50,
                    "before": None,
                    "tags": ["INBOX"],
                    "includeDeliveryReceipts": False,
                    "includeSeqID": True,
            }
        }
    })

    sendRequests = _post_graphqlbatch(dataForm, dataFB)
    parsedBatch = _parse_graphqlbatch_response(sendRequests.text)
    dataGet = json.dumps(parsedBatch, ensure_ascii=False)
    ProcessingTime = sendRequests.elapsed.total_seconds()
    message_threads = parsedBatch["o0"]["data"]["viewer"]["message_threads"]
    last_seq_id = _normalize_seq_id(message_threads.get("sync_sequence_id"))
    if last_seq_id is None:
        raise ValueError(f"sync_sequence_id không hợp lệ: {message_threads.get('sync_sequence_id')}")
    try:
        threadIDList = []
        threadNameList = []

        getData = message_threads["nodes"]
        for getThreadID in getData:
            if (getThreadID["thread_key"]["thread_fbid"] != None):
                    threadIDList.append(getThreadID["thread_key"]["thread_fbid"])
                    threadNameList.append(getThreadID["name"])
        dataAllThread = {
            "threadIDList": threadIDList,
            "threadNameList": threadNameList,
            "countThread": len(threadIDList)
        }
    except Exception as errLog:
        dataAllThread = {
            "error": str(errLog)
        }

    result = {
        "dataGet": dataGet,
        "ProcessingTime": ProcessingTime,
        "last_seq_id": last_seq_id,
        "dataAllThread": dataAllThread
    }

    with _thread_data_cache_lock:
        _thread_data_cache = result
        _thread_data_cache_time = now

    return result

def features(dataGet, threadID, commandUse):
    listData = []

    try:
        getData = json.loads(dataGet)["o0"]["data"]["viewer"]["message_threads"]["nodes"]
    except (KeyError, TypeError, json.JSONDecodeError):
        try:
            return json.loads(dataGet)["o0"]["errors"][0]["summary"]
        except (KeyError, TypeError, json.JSONDecodeError):
            return "Không thể xử lý dữ liệu ThreadList."
    for getNeedIDThread in getData:
        if (str(getNeedIDThread["thread_key"]["thread_fbid"]) == str(threadID)):
            dataThread = getNeedIDThread

    if (dataThread != None):
        match commandUse:
            case "getAdmin":
                for dataID in dataThread["thread_admins"]:
                        listData.append(str(dataID["id"]))
                exportData = {
                        "adminThreadList": listData
                }

            case "threadInfomation":
                threadInfoList = dataThread["customization_info"]
                exportData = {
                        "nameThread": dataThread["name"],
                        "IDThread": threadID,
                        "emojiThread": threadInfoList["emoji"],
                        "messageCount": dataThread["messages_count"],
                        "adminThreadCount": len(dataThread["thread_admins"]),
                        "memberCount": len(dataThread["all_participants"]["edges"]),
                        "approvalMode": "Bật" if (dataThread["approval_mode"] != 0) else "Tắt",
                        "joinableMode": "Bật" if (dataThread["joinable_mode"]["mode"] != "0") else "Tắt",
                        "urlJoinableThread": dataThread["joinable_mode"]["link"]
                }
            case "exportMemberListToJson":
                getMemberList = dataThread["all_participants"]["edges"]
                for exportMemberList in getMemberList:
                        dataUserThread = exportMemberList["node"]["messaging_actor"]
                        exportData = json.dumps({
                            dataUserThread["id"]: {
                                "nameFB": str(dataUserThread.get("name")),
                                "idFacebook": str(dataUserThread.get("id")),
                                "profileUrl": str(dataUserThread.get("url")),
                                "avatarUrl": str(dataUserThread["big_image_src"]["uri"]),
                                "gender": str(dataUserThread.get("gender")),
                                "usernameFB": str(dataUserThread.get("username"))
                            }
                        }, skipkeys=True, allow_nan=True, ensure_ascii=False, indent=5)
                        listData.append(exportData)
                exportData = listData
            case _:
                exportData = {
                        "err": "no data"
                }

        return exportData

    else:
        return "Không lấy được dữ liệu ThreadList, đã xảy ra lỗi T___T"