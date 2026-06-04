import random, attr, json
from _core._utils import str_base, get_files_from_paths, safe_request_post
from _core._utils import log as _log

def func(filenames, dataFB):

     USER_AGENTS = ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_10_2) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/42.0.2311.90 Safari/537.36", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_10_3) AppleWebKit/601.1.10 (KHTML, like Gecko) Version/8.0.5 Safari/601.1.10", "Mozilla/5.0 (Windows NT 6.3; WOW64; ; NCT50_AAP285C84A1328) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/42.0.2311.90 Safari/537.36", "Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.1 (KHTML, like Gecko) Chrome/22.0.1207.1 Safari/537.1", "Mozilla/5.0 (X11; CrOS i686 2268.111.0) AppleWebKit/536.11 (KHTML, like Gecko) Chrome/20.0.1132.57 Safari/536.11", "Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/536.6 (KHTML, like Gecko) Chrome/20.0.1092.0 Safari/536.6"]

     headers = {
          "Referer": "https://www.facebook.com",
          "Accept": "text/html",
          "User-Agent": random.choice(USER_AGENTS),
          "Cookie": dataFB["cookieFacebook"],
     }

     files = list(get_files_from_paths(filenames))
     __reg = attr.ib(0).counter
     __reg += 1
     dataForm = {}
     dataForm["voice_clip"] = False
     dataForm["__a"] = 1
     dataForm["__req"] = str_base(__reg, 36)
     dataForm["fb_dtsg"] = dataFB["fb_dtsg"]

     file_list = [
          (f"upload_{i}", f)
          for i, f in enumerate(files)
     ]

     status, text = safe_request_post(
          "https://upload.facebook.com/ajax/mercury/upload.php",
          data=dataForm,
          headers=headers,
          files=file_list,
          timeout=30,
          retries=3,
     )

     if status == 0:
          try:
               _log("err", "ERROR-UPLOADED: request failed")
          except Exception:
               pass
          return None

     try:
          resultRequests = json.loads(text.replace("for (;;);", ""))["payload"]
     except (json.JSONDecodeError, KeyError, TypeError) as e:
          try:
               _log("err", f"ERROR-UPLOADED: {e} - response: {str(text)[:1000]}")
          except Exception:
               pass
          return None

     dataList = []
     try:
          metadata = resultRequests["metadata"]
          if isinstance(metadata, list):
               for item in metadata:
                    if isinstance(item, dict):
                         for data in item.values():
                              dataList.append(data)
                    else:
                         dataList.append(item)
          elif isinstance(metadata, dict):
               for data in metadata.values():
                    dataList.append(data)
          else:
               dataList.append(metadata)
     except (KeyError, TypeError):
          try:
               from _core._utils import log
               log("err", "ERROR-UPLOADED (metadata fallback failed): " + str(resultRequests))
          except Exception:
               pass
          return None

     attachment_ids = []
     for data in dataList:
          try:
                    if isinstance(data, (list, tuple)) and len(data) > 0:
                         attachment_ids.append(data[0])
                    elif isinstance(data, dict):

                         if "id" in data:
                              attachment_ids.append(data["id"])
                         elif "fbid" in data:
                              attachment_ids.append(data["fbid"])
                         elif "image_id" in data:
                              attachment_ids.append(data["image_id"])
          except Exception:
               pass

          attachmentUrl = None
          attachment_type = None
          try:
               first = dataList[0]
               if isinstance(first, (list, tuple)) and len(first) > 3:
                    attachmentUrl = first[3]
               elif isinstance(first, dict):
                    attachmentUrl = first.get("src") or first.get("url")
                    attachment_type = first.get("filetype") or first.get("type")
          except Exception:
               attachmentUrl = None

     if not attachment_ids:
          return None

     attachment_id = attachment_ids if len(attachment_ids) > 1 else attachment_ids[0]

     attachment_type = None
     if isinstance(dataList[0], (list, tuple)) and len(dataList[0]) > 2:
          attachment_type = dataList[0][2]

     return {
          "attachmentID": attachment_id,
          "attachmentUrl": attachmentUrl,
          "attachmentType": attachment_type,
          "attachmentDataSend": dataList
     }