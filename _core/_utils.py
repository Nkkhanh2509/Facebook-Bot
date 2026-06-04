import attr, re, json, random, string, time
import requests
from typing import Tuple
from mimetypes import guess_type
import threading

def Headers(dataForm=None, Host='www.facebook.com'):
     headers = {}
     headers["Host"] = Host
     headers["Connection"] = "keep-alive"
     if (dataForm is not None):
          headers["Content-Length"] = str(len(dataForm))
     headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/86.0.4240.198 Safari/537.36"
     headers["Accept"] = "*/*"
     headers["Origin"] = "https://" + Host
     headers["Sec-Fetch-Site"] = "same-origin"
     headers["Sec-Fetch-Mode"] = "cors"
     headers["Sec-Fetch-Dest"] = "empty"
     headers["Referer"] = "https://" + Host
     headers["sec-ch-ua"] = "\"Chromium\";v=\"134\", \"Not;A=Brand\";v=\"24\", \"Google Chrome\";v=\"134\""
     headers["sec-ch-ua-mobile"] = "?0"
     headers["sec-ch-ua-platform"] = "\"Windows\""
     headers["Accept-Language"] = "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7"
     return headers

def digitToChar(digit):
          if digit < 10:
               return str(digit)
          return chr(ord("a") + digit - 10)

def str_base(number, base):
     if number < 0:
          return "-" + str_base(-number, base)
     (d, m) = divmod(number, base)
     if d > 0:
          return str_base(d, base) + digitToChar(m)
     return digitToChar(m)

def parse_cookie_string(cookie_string):
     cookie_dict = {}
     cookies = cookie_string.split(";")

     for cookie in cookies:
          if "=" in cookie:
               key, value = cookie.split("=", 1)
               cookie_dict[key] = value

     return cookie_dict

def safe_request_get(url: str, headers: dict | None = None, cookies: dict | None = None, timeout: int = 10, retries: int = 3) -> tuple[int, str]:
     attempt = 0
     while attempt < retries:
          try:
               resp = requests.get(url, headers=headers or {}, cookies=cookies or {}, timeout=timeout)
               return resp.status_code, resp.text
          except requests.RequestException:
               wait = (2 ** attempt) + random.random()
               time.sleep(wait)
               attempt += 1
     return 0, ""

def detect_checkpoint(html: str) -> Tuple[bool, str]:
     if not html:
          return False, "empty-response"
     lowered = html.lower()
     patterns = [
          ("checkpoint", "contains 'checkpoint'"),
          ("security checkpoint", "contains 'security checkpoint'"),
          ("we detected unusual activity", "unusual activity"),
          ("challenge", "contains 'challenge'"),
          ("confirm your identity", "confirm identity"),
          ("two-factor", "two-factor prompt"),
          ("captcha", "captcha present"),
     ]
     for pat, reason in patterns:
          if pat in lowered:
               return True, reason
     return False, "none"

def safe_request_post(url: str, data: dict | None = None, headers: dict | None = None, files=None, cookies: dict | None = None, timeout: int = 10, retries: int = 3) -> tuple[int, str]:
     attempt = 0
     while attempt < retries:
          try:
               resp = requests.post(url, data=data or {}, headers=headers or {}, files=files, cookies=cookies or {}, timeout=timeout)
               return resp.status_code, resp.text
          except requests.RequestException:
               wait = (2 ** attempt) + random.random()
               time.sleep(wait)
               attempt += 1
     return 0, ""

def human_sleep(min_s: float = 0.4, max_s: float = 1.6, multiplier: float = 1.0) -> None:
     t = (min_s + random.random() * (max_s - min_s)) * multiplier
     time.sleep(t)

def perform_main_request(request_args: dict, method: str = "post") -> tuple[int, str]:
     url = request_args.get("url")
     headers = request_args.get("headers")
     cookies = request_args.get("cookies")
     data = request_args.get("data")
     files = request_args.get("files")
     timeout = int(request_args.get("timeout", 10))

     try:
          rate_limit_acquire()
     except Exception:
          pass

     if method.lower() == "get":
          return safe_request_get(url, headers=headers, cookies=cookies, timeout=timeout, retries=3)
     return safe_request_post(url, data=data, headers=headers, files=files, cookies=cookies, timeout=timeout, retries=3)

class TokenBucket:
     def __init__(self, rate: float = 5.0, capacity: float = 10.0):
          self.rate = float(rate)
          self.capacity = float(capacity)
          self._tokens = float(capacity)
          self._last = time.time()
          self._lock = threading.Lock()

     def consume(self, tokens: float = 1.0) -> bool:
          with self._lock:
               now = time.time()
               elapsed = now - self._last
               self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
               self._last = now
               if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True
               return False

     def wait_for_token(self, tokens: float = 1.0):
          while True:
               if self.consume(tokens):
                    return

               time.sleep(max(0.01, 1.0 / max(1.0, self.rate)))

global_rate_limiter = TokenBucket(rate=5.0, capacity=10.0)

def rate_limit_acquire(tokens: float = 1.0):
     return global_rate_limiter.wait_for_token(tokens)

def dataSplit(string1, string2, numberSplit1=None, numberSplit2=None, HTML=None, amount=None, string3=None, numberSplit3=None, defaultValue=None):
     if (defaultValue): numberSplit1, numberSplit2 = 1, 0
     if (amount == None):
          return HTML.split(string1)[numberSplit1].split(string2)[numberSplit2]
     elif (amount == 3):
          return HTML.split(string1)[numberSplit1].split(string2)[numberSplit2].split(string3)[numberSplit3]

def formAll(dataFB, FBApiReqFriendlyName=None, docID=None, requireGraphql=True):
     __reg = attr.ib(0).counter
     __reg += 1
     dataForm = {
          "fb_dtsg": dataFB["fb_dtsg"],
          "jazoest": dataFB["jazoest"],
          "__a": 1,
          "__user": str(dataFB["FacebookID"]),
          "__req": str_base(__reg, 36),
          "__rev": dataFB["clientRevision"],
          "av": dataFB["FacebookID"],
     }

     if (requireGraphql != False):
          dataForm["fb_api_caller_class"] = "RelayModern"
          dataForm["fb_api_req_friendly_name"] = FBApiReqFriendlyName
          dataForm["server_timestamps"] = "true"
          dataForm["doc_id"] = str(docID)

     return dataForm

def clearHTML(text):
     regex = re.compile(r'<[^>]+>')
     return regex.sub('', text)

def mainRequests(urlRequests, dataForm, setCookies):
     return {
          "headers": Headers(dataForm, 'www.facebook.com'),
          "timeout": 5,
          "url": urlRequests,
          "data": dataForm,
          "cookies": parse_cookie_string(setCookies),
          "verify": True
     }

def generate_session_id():

     return random.randint(1, 2 ** 53)

def generate_client_id():

     def gen(length):
          return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))
     return gen(8) + '-' + gen(4) + '-' + gen(4) + '-' + gen(4) + '-' + gen(12)

def json_minimal(data):

     return json.dumps(data, separators=(",", ":"))

def _set_chat_on(value):

     return json_minimal(value)

def gen_threading_id():

     return str(
          int(format(int(time.time() * 1000), "b") +
          ("0000000000000000000000" +
          format(int(random.random() * 4294967295), "b"))
          [-22:], 2)
     )

def require_list(list_):
     if isinstance(list_, list):
          return set(list_)
     else:
          return set([list_])

def get_files_from_paths(filenames):
     if isinstance(filenames, (list, tuple)):
          for filename in filenames:
               yield (
                    os.path.basename(filename),
                    open(filename, "rb"),
                    guess_type(filename)[0] or "application/octet-stream",
               )
          return

     yield (
          os.path.basename(filenames),
          open(filenames, "rb"),
          guess_type(filenames)[0] or "application/octet-stream",
     )

def formatResults(type, text):
     return {
          "status": type,
          "message": text
     }

def randStr(length):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))

class Colors:
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    MAGENTA = '\033[95m'
    GREY = '\033[90m'
    BOLD = '\033[1m'
    ENDC = '\033[0m'

import os
if os.name == 'nt':
    os.system('')

def log(tag: str, msg: str) -> None:
    from datetime import datetime
    time_str = f"{Colors.GREY}{datetime.now():%Y-%m-%d %H:%M:%S}{Colors.ENDC}"
    tag_upper = tag.upper().strip()

    if tag_upper in ("BOOT", "SYSTEM"):
        tag_formatted = f"{Colors.CYAN}{Colors.BOLD}🚀 SYSTEM{Colors.ENDC}"
    elif tag_upper == "BOT":
        tag_formatted = f"{Colors.GREEN}{Colors.BOLD}🤖 BOT   {Colors.ENDC}"
    elif tag_upper == "RECV":
        tag_formatted = f"{Colors.BLUE}{Colors.BOLD}📥 RECV  {Colors.ENDC}"
    elif tag_upper == "SEND":
        tag_formatted = f"{Colors.GREEN}{Colors.BOLD}📤 SEND  {Colors.ENDC}"
    elif tag_upper in ("ERR", "ERROR"):
        tag_formatted = f"{Colors.RED}{Colors.BOLD}❌ ERROR {Colors.ENDC}"
    elif tag_upper == "UNSEND":
        tag_formatted = f"{Colors.MAGENTA}{Colors.BOLD}🔄 UNSEND{Colors.ENDC}"
    elif tag_upper in ("WARN", "WARNING"):
        tag_formatted = f"{Colors.YELLOW}{Colors.BOLD}⚠️  WARN  {Colors.ENDC}"
    elif tag_upper == "MQTT":
        tag_formatted = f"{Colors.CYAN}{Colors.BOLD}🔌 MQTT  {Colors.ENDC}"
    else:
        tag_formatted = f"{Colors.BOLD}{tag_upper:<8}{Colors.ENDC}"

    log_line = f"[{time_str}] {tag_formatted} | {msg}"
    try:
        print(log_line)
    except UnicodeEncodeError:
        import sys
        try:
            sys.stdout.buffer.write((log_line + "\n").encode('utf-8'))
            sys.stdout.flush()
        except Exception:
            try:
                clean_line = log_line.encode(sys.stdout.encoding or 'ascii', errors='replace').decode(sys.stdout.encoding or 'ascii')
                print(clean_line)
            except Exception:
                pass

def safe_parse_fb_response(text: str) -> dict:
    text = (text or "").strip()
    if text.startswith("for (;;);"):
        text = text.split("for (;;);", 1)[-1].strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except Exception:
        return {}

_name_cache = {}
_name_cache_lock = threading.Lock()

def get_cached_name(entity_id: str) -> str | None:
    with _name_cache_lock:
        return _name_cache.get(str(entity_id))

def set_cached_name(entity_id: str, name: str):
    if not name:
        return
    with _name_cache_lock:
        _name_cache[str(entity_id)] = str(name)

def resolve_name_async(dataFB, entity_id: str, is_thread: bool = False):
    entity_id = str(entity_id)
    if get_cached_name(entity_id):
        return

    def worker():
        try:
            if is_thread:
                from _modules._common import get_thread_info
                info = get_thread_info(dataFB, entity_id)
                if info and info.get("name"):
                    set_cached_name(entity_id, info["name"])
            else:
                from _features._facebook import _get_user_info
                info = _get_user_info.func(dataFB, entity_id)
                if info and info.get("nameUser"):
                    set_cached_name(entity_id, info["nameUser"])
        except Exception:
            pass

    t = threading.Thread(target=worker, daemon=True)
    t.start()

def preload_name_cache(dataFB, fbt_data: dict):
    try:
        nodes = fbt_data.get("dataGet")
        if not nodes:
            return
        data = json.loads(nodes)
        threads = data.get("o0", {}).get("data", {}).get("viewer", {}).get("message_threads", {}).get("nodes", [])

        for t in threads:
            tid = str(t.get("thread_key", {}).get("thread_fbid") or "")
            if tid:
                tname = t.get("name")
                if tname:
                    set_cached_name(tid, tname)

            edges = t.get("all_participants", {}).get("edges", [])
            for edge in edges:
                actor = edge.get("node", {}).get("messaging_actor") or {}
                uid = str(actor.get("id") or "")
                uname = actor.get("name")
                if uid and uname:
                    set_cached_name(uid, uname)
    except Exception:
        pass

def check_and_download_fonts():
    import os
    import requests
    font_dir = os.path.join(os.getcwd(), "assets", "fonts")
    os.makedirs(font_dir, exist_ok=True)

    fonts = {
        "Roboto-Regular.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/roboto/static/Roboto-Regular.ttf",
        "Roboto-Bold.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/roboto/static/Roboto-Bold.ttf"
    }

    for name, url in fonts.items():
        path = os.path.join(font_dir, name)
        if not os.path.exists(path) or os.path.getsize(path) < 1000:
            try:
                r = requests.get(url, timeout=10)
                if r.status_code == 200:
                    with open(path, "wb") as f:
                        f.write(r.content)
            except Exception:
                pass