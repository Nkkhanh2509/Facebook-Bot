import requests, json, random
from _core._utils import parse_cookie_string, formAll, Headers, perform_main_request, human_sleep

def func(dataFB, newName, newUsername):

    dataForm = formAll(dataFB, "AdditionalProfileCreateMutation", 4699419010168408)
    dataForm["variables"] = json.dumps(
        {
            "input": {
                    "name": newName,
                    "source": "PROFILE_SWITCHER",
                    "user_name": newUsername,
                    "actor_id": dataFB["FacebookID"],
                    "client_mutation_id": str(round(random.random() * 1024))
            }
        }
    )

    mainRequests = {
        "headers": Headers(dataFB["cookieFacebook"], dataForm),
        "timeout": 60000,
        "url": "https://www.facebook.com/api/graphql/",
        "data": dataForm,
        "cookies": parse_cookie_string(dataFB["cookieFacebook"]),
        "verify": True
    }

    human_sleep(0.2, 0.8)
    status, raw = perform_main_request(mainRequests, method="post")
    sendRequests = json.loads(raw or "{}")

    if (sendRequests.get("data")):
        if (sendRequests.get("data").get("additional_profile_create").get("error_message")):
            return {
                    "error": 1,
                    "message": sendRequests["data"]["additional_profile_create"]["error_message"]
            }
        else:
            return {
                    "success": 1,
                    "messages": "Tạo trang cá nhân khác trên tài khoản Facebook thành công!"
            }
    else:
        return {
            "error": 1,
            "messages": sendRequests["errors"][0]["message"]
        }