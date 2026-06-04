import os
import json
import random
import re
import requests
from typing import Any
from PIL import Image, ImageDraw, ImageFilter
from _modules._common import safe_send, get_thread_id, get_sender_id
from _core._image_generator import get_font, _tw, _temp_path

THINH_LIST = [
    "Cầm vàng đừng để vàng rơi. Anh ơi anh rớt người yêu rồi này.",
    "Cần gì quà cáp cao siêu. Đóa hồng, tấm thiệp là yêu rồi mà.",
    "Bao nhiêu cân thính cho vừa. Bao nhiêu cân bả mới lừa được anh.",
    "Bầu trời xanh, làn mây trắng. Anh yêu nắng hay yêu em?",
    "Nhờ có nắng mới thấy cầu vồng. Nhờ có anh mới thấy màu hạnh phúc.",
    "Anh yêu ơi ới ời. Anh đang ở đâu?",
    "Soái ca là của ngôn tình. Còn anh thì chỉ của mình em thôi.",
    "Giữa cuộc đời hàng ngàn cám dỗ. Em chỉ cần bến đỗ anh thôi.",
    "Bồ công anh bay khi có gió. Em chỉ cười vì ở đó có anh.",
    "Ba mươi chưa phải là Tết. Không làm bạn đâu phải là hết, còn có thể làm người yêu mà.",
    "Ai nào cho mượn avatar để em đỡ cô đơn đi.",
    "Nắng đã có mũ, mưa đã có ô, còn em sẽ có ai?",
    "Cuộc sống có khó khăn vất vả thì vẫn cứ hạnh phúc thật nhiều nhé."
]

def clean_name(name):
    name = re.sub(r'[^\w\sàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]', '', name)
    return name.strip()

def get_members_info(bot, thread_id):
    from _features._thread._all_thread_data import func as get_threads
    try:
        res = get_threads(bot.dataFB)
        data = json.loads(res.get("dataGet", "{}"))
        nodes = data["o0"]["data"]["viewer"]["message_threads"]["nodes"]
        for t in nodes:
            tid = str(t.get("thread_key", {}).get("thread_fbid") or t.get("thread_key", {}).get("other_user_id"))
            if tid == str(thread_id):
                members = []
                for edge in t.get("all_participants", {}).get("edges", []):
                    actor = edge.get("node", {}).get("messaging_actor") or {}
                    uid = str(actor.get("id") or "")
                    name = str(actor.get("name") or "")
                    gender = str(actor.get("gender") or "").upper()
                    av_url = ""
                    if "big_image_src" in actor and actor["big_image_src"]:
                        av_url = actor["big_image_src"].get("uri", "")
                    elif "profile_picture" in actor and actor["profile_picture"]:
                        av_url = actor["profile_picture"].get("uri", "")
                    if uid:
                        members.append({
                            "id": uid,
                            "name": name,
                            "gender": gender,
                            "avatar_url": av_url
                        })
                return members
    except:
        pass
    return []

def download_url(url, uid):
    if not url:
        return None
    path = _temp_path(f"avt_{uid}.png")
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            with open(path, "wb") as f:
                f.write(r.content)
            return path
    except:
        pass
    return None

def download_avatar(uid, url=None):
    if url:
        p = download_url(url, uid)
        if p:
            return p
    fallback_url = f"https://graph.facebook.com/{uid}/picture?width=512&height=512"
    return download_url(fallback_url, uid)

def create_circle_avatar(image_path, size=300):
    if not image_path or not os.path.exists(image_path):
        img = Image.new("RGBA", (size, size), (40, 40, 60, 255))
    else:
        try:
            img = Image.open(image_path).convert("RGBA")
            img = img.resize((size, size), Image.Resampling.LANCZOS)
        except:
            img = Image.new("RGBA", (size, size), (40, 40, 60, 255))

    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)

    result = Image.new("RGBA", (size, size))
    result.paste(img, (0, 0), mask)
    return result

def generate_ghep_image(uid1, uid2, name1, name2, av1_url, av2_url, tile):
    W, H = 1200, 700
    BG_URL = "https://i.pinimg.com/736x/d3/fc/36/d3fc365d823195fe96d5bd35df367748.jpg"
    BG_PATH = _temp_path("ghep_bg.jpg")

    if not os.path.exists(BG_PATH):
        try:
            r = requests.get(BG_URL, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                with open(BG_PATH, "wb") as f:
                    f.write(r.content)
        except:
            pass

    if os.path.exists(BG_PATH):
        try:
            bg = Image.open(BG_PATH).convert("RGBA")
            bw, bh = bg.size
            target_ratio = W / H
            src_ratio = bw / bh
            if src_ratio > target_ratio:
                new_w = int(bh * target_ratio)
                left = (bw - new_w) // 2
                bg = bg.crop((left, 0, left + new_w, bh))
            else:
                new_h = int(bw / target_ratio)
                top = (bh - new_h) // 2
                bg = bg.crop((0, top, bw, top + new_h))
            img = bg.resize((W, H), Image.Resampling.LANCZOS)
        except:
            img = Image.new("RGBA", (W, H), (20, 10, 40, 255))
    else:
        img = Image.new("RGBA", (W, H), (20, 10, 40, 255))

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 60))
    img.alpha_composite(overlay)

    cx1, cx2, cy = 300, 900, 300
    size = 300

    p1 = download_avatar(uid1, av1_url)
    p2 = download_avatar(uid2, av2_url)
    av1 = create_circle_avatar(p1, size)
    av2 = create_circle_avatar(p2, size)

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse([cx1 - 155, cy - 155, cx1 + 155, cy + 155], fill=(0, 0, 0, 120))
    sd.ellipse([cx2 - 155, cy - 155, cx2 + 155, cy + 155], fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(15))
    img.alpha_composite(shadow)

    draw = ImageDraw.Draw(img)
    draw.ellipse([cx1 - 153, cy - 153, cx1 + 153, cy + 153], outline=(255, 255, 255, 220), width=6)
    draw.ellipse([cx2 - 153, cy - 153, cx2 + 153, cy + 153], outline=(255, 255, 255, 220), width=6)

    img.paste(av1, (cx1 - 150, cy - 150), av1)
    img.paste(av2, (cx2 - 150, cy - 150), av2)

    heart_path = _temp_path("heart.gif")
    heart_pasted = False
    try:
        if not os.path.exists(heart_path):
            r = requests.get("https://i.ibb.co/wC2JJBb/trai-tim-lap-lanh.gif", timeout=10)
            if r.status_code == 200:
                with open(heart_path, "wb") as f:
                    f.write(r.content)
        if os.path.exists(heart_path):
            heart = Image.open(heart_path).convert("RGBA")
            heart = heart.resize((200, 200), Image.Resampling.LANCZOS)
            img.paste(heart, (W//2 - 100, cy - 100), heart)
            heart_pasted = True
    except:
        pass

    if not heart_pasted:
        draw.ellipse([W//2 - 60, cy - 40, W//2, cy + 20], fill=(255, 40, 100, 255))
        draw.ellipse([W//2, cy - 40, W//2 + 60, cy + 20], fill=(255, 40, 100, 255))
        draw.polygon([(W//2 - 60, cy + 5), (W//2 + 60, cy + 5), (W//2, cy + 70)], fill=(255, 40, 100, 255))

    f_name = get_font(36, bold=True)
    n1_clean = clean_name(name1)
    n2_clean = clean_name(name2)

    w1 = _tw(draw, n1_clean, f_name)
    w2 = _tw(draw, n2_clean, f_name)

    pad_x, pad_y = 20, 10

    rx1, ry1 = cx1 - w1//2 - pad_x, cy + 180
    rw1, rh1 = cx1 + w1//2 + pad_x, cy + 180 + 50

    rx2, ry2 = cx2 - w2//2 - pad_x, cy + 180
    rw2, rh2 = cx2 + w2//2 + pad_x, cy + 180 + 50

    name_plates = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    np_draw = ImageDraw.Draw(name_plates)
    np_draw.rounded_rectangle([rx1, ry1, rw1, rh1], radius=25, fill=(0, 0, 0, 150))
    np_draw.rounded_rectangle([rx2, ry2, rw2, rh2], radius=25, fill=(0, 0, 0, 150))
    img.alpha_composite(name_plates)

    draw = ImageDraw.Draw(img)
    draw.text((cx1 - w1//2, cy + 180 + pad_y), n1_clean, fill=(255, 255, 255), font=f_name)
    draw.text((cx2 - w2//2, cy + 180 + pad_y), n2_clean, fill=(255, 255, 255), font=f_name)

    f_rate = get_font(44, bold=True)
    rate_txt = f"{tile}% MATCH"
    wr = _tw(draw, rate_txt, f_rate)

    bx = W//2 - wr//2 - 30
    by = cy + 180
    bw = wr + 60
    bh = 70

    badge_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bl_draw = ImageDraw.Draw(badge_layer)
    bl_draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=35, fill=(255, 40, 100, 220))
    bl_draw.rounded_rectangle([bx + 2, by + 2, bx + bw - 2, by + 35], radius=17, fill=(255, 120, 160, 100))
    img.alpha_composite(badge_layer)

    draw = ImageDraw.Draw(img)
    draw.text((W//2 - wr//2, by + 12), rate_txt, fill=(255, 255, 255), font=f_rate)

    out = _temp_path("ghep.png")
    img.convert("RGB").save(out, "PNG", quality=100)
    return out

def cmd_ghep(bot: Any, snap: Any, arg: str) -> None:
    thread_id = get_thread_id(snap)
    sender_id = get_sender_id(snap)

    arg = arg.strip().lower()
    if arg not in ["nam", "nu", "nữ"]:
        safe_send(bot, snap, f"❓ Vui lòng chọn giới tính bạn muốn ghép:\nVí dụ: {bot.prefix}ghep nam\nHoặc: {bot.prefix}ghep nu")
        return

    safe_send(bot, snap, "📌 Đang tìm đối tượng hợp với bạn...")

    target_gender = "MALE" if arg == "nam" else "FEMALE"
    members = get_members_info(bot, thread_id)

    valid_matches = [m for m in members if m["gender"] == target_gender and m["id"] != sender_id]

    if not valid_matches:
        safe_send(bot, snap, "❌ Rất tiếc, không tìm thấy ai phù hợp trong nhóm này!")
        return

    partner = random.choice(valid_matches)
    partner_id = partner["id"]
    partner_name = partner["name"]
    partner_av = partner["avatar_url"]

    me = next((m for m in members if m["id"] == sender_id), None)
    sender_name = me["name"] if me else "Bạn"
    sender_av = me["avatar_url"] if me else ""

    tile = random.randint(10, 100)
    thinh = random.choice(THINH_LIST)

    try:
        img_path = generate_ghep_image(sender_id, partner_id, sender_name, partner_name, sender_av, partner_av, tile)

        from _messaging._attachments import func as upload_attachment
        upload_res = upload_attachment(img_path, bot.dataFB)

        aid = upload_res.get("attachmentID") if upload_res else None

        msg = (
            "[ TINDER DATING LOVE ]\n\n"
            "🥰 Ghép đôi thành công!\n"
            f"💌 Thính: {thinh}\n"
            f"💞 Tỉ lệ hợp nhau: {tile}%\n"
            f"❤️ Tên người ấy: {partner_name}\n"
            f"🤍 Tên của bạn: {sender_name}"
        )

        if aid:
            bot._reply(snap, msg, typeAttachment="image", attachmentID=aid)
        else:
            bot._reply(snap, msg + "\n(Lỗi tải ảnh đính kèm)")
    except Exception as e:
        from _core._utils import log
        log("err", f"[ghep] Exception: {e}")
        safe_send(bot, snap, f"❌ Đã xảy ra lỗi khi tạo ảnh ghép đôi: {e}")

COMMANDS = {"ghep": cmd_ghep}
ALIASES = {"ghép": "ghep"}

HELP_INFO = {
    "ghep": {
        "desc": "Tìm người hẹn hò trong nhóm, render ảnh ghép đôi siêu VIP.",
        "usage": (
            "{p}ghep nam\n"
            "   {p}ghep nu"
        ),
        "example": "{p}ghep nu",
    }
}