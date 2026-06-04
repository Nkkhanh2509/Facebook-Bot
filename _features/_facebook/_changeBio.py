import requests, json, random
from _core._utils import formAll, mainRequests, perform_main_request, human_sleep

def func(dataFB, newContents, uploadPost=False):

    dataForm = formAll(dataFB, "ProfileCometSetBioMutation", 6293552847364844)
    dataForm["variables"] = json.dumps(
        {
            "input": {
                    "bio": str(newContents),
                    "publish_bio_feed_story": uploadPost,
                    "actor_id": dataFB["FacebookID"],
                    "client_mutation_id": str(round(random.random() * 1024))
            },
            "hasProfileTileViewID": False,
            "profileTileViewID": None,
            "scale": 1
        }
    )

    human_sleep(0.2, 0.8)
    status, raw = perform_main_request(mainRequests("https://www.facebook.com/api/graphql/", dataForm, dataFB["cookieFacebook"]), method="post")
    sendRequests = json.loads(raw or "{}")

    if (sendRequests.get("data")):
        checkResultsChangeBio = sendRequests.get("data").get("profile_intro_card_set").get("profile_intro_card").get("bio")
        if (checkResultsChangeBio.get("text") == newContents):
            return {
                    "success": 1,
                    "messages": "Thay đổi bio của bạn thành công!!"
            }
        else:
            return {
                    "error": 1,
                    "description": "??"
            }
    else:
        return {
            "error": 1
        }