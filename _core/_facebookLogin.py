import requests
import string
import random
import pyotp
from _core._utils import safe_request_post, safe_parse_fb_response, detect_checkpoint, human_sleep

FB_AUTH_URL = "https://b-graph.facebook.com/auth/login"
TWO_FA_URL = "https://2fa.live/tok/{}"
REQUEST_TIMEOUT = 20

def jsonResults(dataJson, statusLogin, listExportCookies=None):
     payload = dataJson if isinstance(dataJson, dict) else {}
     cookies = listExportCookies or []

     if statusLogin == 1:
          setCookies = "".join(cookies)

          try:
               import json, os
               cookie_path = os.path.join(os.getcwd(), "cookie.json")
               with open(cookie_path, "w", encoding="utf-8") as f:
                    json.dump({"cookies": setCookies}, f, indent=4, ensure_ascii=False)
          except Exception:
               pass
          return {
               "success": {
                    "setCookies": setCookies,
                    "accessTokenFB": payload.get("access_token", ""),
                    "cookiesKey-ValueList": payload.get("session_cookies", []),
               }
          }

     error_data = payload.get("error") or {}
     return {
          "error": {
               "title": error_data.get("error_user_title") or "Login failed",
               "description": error_data.get("error_user_msg") or "Unknown error",
               "error_subcode": error_data.get("error_subcode"),
               "error_code": error_data.get("code"),
               "fbtrace_id": error_data.get("fbtrace_id"),
          }
     }

def randStr(length):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))

def _build_cookie_export(session_cookies):
     exported = []
     for cookie in session_cookies or []:
          name = cookie.get("name")
          value = cookie.get("value")
          if name is None or value is None:
               continue
          exported.append(f"{name}={value}; ")
     return exported

def _post_json(url, data, headers):
     status, text = safe_request_post(url, data=data, headers=headers, timeout=REQUEST_TIMEOUT, retries=3)
     if status == 0:
          return {"error": {"error_user_msg": "Request failed", "code": -1}}

     is_cp, reason = detect_checkpoint(text)
     if is_cp:
          return {"error": {"error_user_msg": f"Checkpoint detected: {reason}", "code": -2, "error_subcode": "checkpoint"}}
     parsed = safe_parse_fb_response(text)
     if not isinstance(parsed, dict):
          return {"error": {"error_user_msg": "Invalid JSON response", "code": -1}}
     return parsed

def GetToken2FA(key2Fa):
     try:
          if not key2Fa:
               return ""
          twoFARequests = pyotp.TOTP(key2Fa.replace(" ", "")).now()
          return str(twoFARequests)
     except (requests.RequestException, ValueError, TypeError):
          return str(random.randint(100000, 999999))

class loginFacebook:

     def __init__(self, username, password, AuthenticationGoogleCode=None):

          self.deviceID = self.adID = self.secureFamilyDeviceID = f"{randStr(8)}-{randStr(4)}-{randStr(4)}-{randStr(4)}-{randStr(12)}"
          self.manchineID = randStr(24)
          self.usernameFacebook = username
          self.passwordFacebook = password
          self.twoTokenAccess = AuthenticationGoogleCode

     def _headers(self):
          return {
               "Host": "b-graph.facebook.com",
               "Content-Type": "application/x-www-form-urlencoded",
               "X-Fb-Connection-Type": "unknown",
               "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 7.1.2; SM-G988N Build/NRD90M) [FBAN/FB4A;FBAV/340.0.0.27.113;FBPN/com.facebook.katana;FBLC/vi_VN;FBBV/324485361;FBCR/Viettel Mobile;FBMF/samsung;FBBD/samsung;FBDV/SM-G988N;FBSV/7.1.2;FBCA/x86:armeabi-v7a;FBDM/{density=1.0,width=540,height=960};FB_FW/1;FBRV/0;]",
               "X-Fb-Connection-Quality": "EXCELLENT",
               "Authorization": "OAuth null",
               "X-Fb-Friendly-Name": "authenticate",
               "Accept-Encoding": "gzip, deflate",
               "X-Fb-Server-Cluster": "True",
          }

     def _base_form(self, password, credentials_type, try_num):
          data = {
               "adid": self.adID,
               "format": "json",
               "device_id": self.deviceID,
               "email": self.usernameFacebook,
               "password": password,
               "generate_analytics_claim": "1",
               "community_id": "",
               "cpl": "true",
               "try_num": str(try_num),
               "family_device_id": self.deviceID,
               "secure_family_device_id": self.secureFamilyDeviceID,
               "credentials_type": credentials_type,
               "fb4a_shared_phone_cpl_experiment": "fb4a_shared_phone_nonce_cpl_at_risk_v3",
               "fb4a_shared_phone_cpl_group": "enable_v3_at_risk",
               "enroll_misauth": "false",
               "generate_session_cookies": "1",
               "error_detail_type": "button_with_disabled",
               "source": "login",
               "machine_id": self.manchineID,
               "meta_inf_fbmeta": "",
               "advertiser_id": self.adID,
               "encrypted_msisdn": "",
               "currently_logged_in_userid": "0",
               "locale": "vi_VN",
               "client_country_code": "VN",
               "fb_api_req_friendly_name": "authenticate",
               "fb_api_caller_class": "Fb4aAuthHandler",
               "api_key": "882a8490361da98702bf97a021ddc14d",
               "access_token": "350685531728|62f8ce9f74b12f84c123cc23437a4a32",
          }
          data["jazoest"] = "22421" if credentials_type == "password" else "22327"
          if credentials_type == "two_factor":
               data["sim_serials"] = "[]"
          return data

     def _login(self, data_form):
          return _post_json(FB_AUTH_URL, data_form, self._headers())

     def main(self):

          human_sleep(0.5, 1.2)
          data_form = self._base_form(self.passwordFacebook, "password", 1)
          dataJson = self._login(data_form)

          error = dataJson.get("error")
          if error is None:
               return jsonResults(dataJson, 1, _build_cookie_export(dataJson.get("session_cookies")))

          if error.get("error_subcode") == "checkpoint" or error.get("code") == -2:
               return jsonResults(dataJson, 0)

          if error.get("error_subcode") != 1348162:
               return jsonResults(dataJson, 0)

          token_2fa = GetToken2FA(self.twoTokenAccess)
          data_form_2fa = self._base_form(token_2fa, "two_factor", 2)
          error_data = error.get("error_data", {})
          data_form_2fa["twofactor_code"] = token_2fa
          data_form_2fa["userid"] = error_data.get("uid", "")
          data_form_2fa["first_factor"] = error_data.get("login_first_factor", "")

          pass2Fa = self._login(data_form_2fa)
          if pass2Fa.get("error") is not None:
               return jsonResults(pass2Fa, 0)

          return jsonResults(pass2Fa, 1, _build_cookie_export(pass2Fa.get("session_cookies")))

"""
✓Remake by Nguyễn Minh Huy
✓Tôn trọng tác giả ❤️
"""