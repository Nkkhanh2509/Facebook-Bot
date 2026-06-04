import requests, json
from _core._utils import formAll, mainRequests, perform_main_request, human_sleep

def func(dataFB):

    dataForm = formAll(dataFB, "CometNotificationsDropdownQuery", 6770067089747450)
    dataForm["variables"] = json.dumps(
        {
            "count":15,
            "environment":"MAIN_SURFACE",
            "scale":3
        }
    )

    listNotificationResults = []

    human_sleep(0.2, 0.8)
    status, raw = perform_main_request(mainRequests("https://www.facebook.com/api/graphql/", dataForm, dataFB["cookieFacebook"]), method="post")
    sendRequests = json.loads(raw or "{}")

    try:
        getDataResultNotificationFacebook = sendRequests["data"]["viewer"]["notifications_page"]["edges"]
        for dataResults, sttCount in zip(getDataResultNotificationFacebook, range(1, len(getDataResultNotificationFacebook) + 1)):
            try:
                    listNotificationResults.append(str(sttCount) + "." + dataResults["node"]["notif"]["body"]["text"])
            except (KeyError, TypeError):
                    pass
    except Exception as errLog:
        return {
            "error": 1,
            "messages": "ERR: " + str(errLog)
        }
    return {
        "success": 1,
        "NotificationResults": listNotificationResults
    }