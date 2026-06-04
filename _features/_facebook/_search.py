import requests, json, random
from _core._utils import formAll, mainRequests, randStr, perform_main_request, human_sleep

def func(dataFB, keywordSearch):

    dataForm = formAll(dataFB, "SearchCometResultsInitialResultsQuery", 6866854183333610)
    dataForm["variables"] = json.dumps(
        {
            "count": 5,
            "allow_streaming": False,
            "args": {
                    "callsite": "COMET_GLOBAL_SEARCH",
                    "config": {
                        "exact_match": False,
                        "high_confidence_config": None,
                        "intercept_config": None,
                        "sts_disambiguation": None,
                        "watch_config":None
                    },
                    "context": {
                        "bsid": str(randStr(8) + "-" + randStr(4) + "-" + randStr(4) + "-" + randStr(4) + "-" + randStr(12)),
                        "tsid": str(random.random())
                    },
                    "experience": {
                        "encoded_server_defined_params": None,
                        "fbid": None,
                        "type": "GLOBAL_SEARCH"
                    },
                    "filters": [],
                    "text": str(keywordSearch)
            },
            "cursor": None,
            "feedbackSource": 23,
            "fetch_filters": True,
            "renderLocation": "search_results_page",
            "scale": 3,
            "stream_initial_count": 0,
            "useDefaultActor": False,
            "__relay_internal__pv__SearchCometResultsShowUserAvailabilityrelayprovider": True,
            "__relay_internal__pv__IsWorkUserrelayprovider": False,
            "__relay_internal__pv__IsMergQAPollsrelayprovider": False,
            "__relay_internal__pv__StoriesArmadilloReplyEnabledrelayprovider": False,
            "__relay_internal__pv__StoriesRingrelayprovider": False
        }
    )

    listResultSearch = []
    dictListResultSearch = []

    try:
        human_sleep(0.2, 0.7)
        status, raw = perform_main_request(mainRequests("https://www.facebook.com/api/graphql/", dataForm, dataFB["cookieFacebook"]), method="post")
        sendRequests = json.loads(raw or "{}")
        getDataResultSearch = sendRequests["data"]["serpResponse"]["results"]["edges"][0]["relay_rendering_strategy"]["result_rendering_strategies"]
        for dataResults in getDataResultSearch:
            dictListResultSearch.append({
                "name": dataResults["view_model"]["profile"]["name"],
                "id": dataResults["view_model"]["profile"]["id"],
                "url": dataResults["view_model"]["profile"]["url"]
            })
            listResultSearch.append("🔮Tên người dùng: " + dataResults["view_model"]["profile"]["name"] + "\n⚗️ID người dùng: " + dataResults["view_model"]["profile"]["id"] + "\n🏷️Liên kết trang cá nhân: " + dataResults["view_model"]["profile"]["url"] + "\n≈ ≈ ≈ ≈ ≈ ≈ ≈ ≈")
        return {
            "success": 1,
            "searchResults": "≈ ≈ ≈ Tìm Kiếm Facebook ≈ ≈ ≈\n\n" + "\n".join(listResultSearch) + "\n🔎Từ khoá tìm kiếm: " + str(keywordSearch) + "\n📊Số lượng kết quả: 5",
            "searchResultsDict": dictListResultSearch
        }
    except Exception as errLog:
        return {
            "error": 1,
            "messages": "ERR: " + str(errLog)
        }