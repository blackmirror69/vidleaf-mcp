"""Offline URL extraction, 14-platform detection, and Vidleaf /open deep-link builder."""

from __future__ import annotations

import base64
import ipaddress
import json
import re
from urllib.parse import parse_qs, parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

from . import DEFAULT_BASE_URL

ALLOWED_LOCALES = ("zh", "zh-Hant", "en", "pt-BR", "ja", "es")
ALLOWED_GOALS = ("transcript", "summary")
SUPPORTED_PLATFORMS = (
    "youtube",
    "bilibili",
    "tiktok",
    "vimeo",
    "facebook",
    "douyin",
    "xiaohongshu",
    "x",
    "xiaoyuzhou",
    "ximalaya",
    "applepodcasts",
    "podcastrss",
    "toutiao",
    "cctv",
)
MAX_SHARE_INPUT = 4096
MAX_BILI_DEEP_LINK_INPUT = 8192
_TRAILING_PUNCT = ".,;:!?'"

_QUERY_HARD_STOP_CHARS = r"""\s<>"'`\[\](){}"""
_NON_ASCII_PUNCT_CHARS = r"""“”‘’，！？；：（）［］｛｝～\u3001-\u303f"""
_GLUED_TEXT_CHARS = r"""\u2600-\u27bf\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff\U00010000-\U0010ffff"""
_TAIL_GLUED_CHARS = _NON_ASCII_PUNCT_CHARS + _GLUED_TEXT_CHARS
_URL_STOP_CHARS = _QUERY_HARD_STOP_CHARS + _TAIL_GLUED_CHARS
_TAIL_GLUED_RE = re.compile("[" + _TAIL_GLUED_CHARS + "]")
_GLUED_NEXT_HTTP_RE = re.compile(r"[" + _TAIL_GLUED_CHARS + r"][^:/\\?=%&]*?(?=https?://)", re.IGNORECASE)
_HTTP_SCHEME_RE = re.compile(r"https?://", re.IGNORECASE)
_GLUED_HTTP_BOUNDARY = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/_-")

_YT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_YT_BILI_PREFIX_RE = re.compile(r"^BV1[0-9A-Za-z]{8}$")
_FILMOT_HOSTS = frozenset(("filmot.com", "www.filmot.com"))
_FILMOT_VIDEO_PATH_RE = re.compile(r"^/(?:video|sidebyside)/([A-Za-z0-9_-]{11})(?:/[^\\]*)?$")
_BARE_YT_ROOT_HOSTS = frozenset(("youtube.com", "www.youtube.com", "m.youtube.com"))
_BARE_YT_ROOT_ID_RE = re.compile(r"^/([A-Za-z0-9_-]{11})/?$")

_REDIRECTOR_RULES: dict[str, tuple[frozenset[str] | None, tuple[str, ...]]] = {
    "link.wtturl.cn": (None, ("target", "url", "pfurl", "u")),
    "link.zhihu.com": (None, ("target", "url", "pfurl", "u")),
    "link.csdn.net": (None, ("target", "url")),
    "link.juejin.cn": (None, ("target", "url", "pfurl", "u")),
    "link.jianshu.com": (None, ("t", "target", "url")),
    "c.pc.qq.com": (None, ("pfurl", "url", "target", "u")),
    "weixin110.qq.com": (None, ("url", "target", "pfurl", "u")),
    "weibo.cn": (frozenset(("/sinaurl", "/sinaurl/")), ("u", "url", "target", "pfurl")),
    "www.weibo.cn": (frozenset(("/sinaurl", "/sinaurl/")), ("u", "url", "target", "pfurl")),
    "m.weibo.cn": (frozenset(("/sinaurl", "/sinaurl/")), ("u", "url", "target", "pfurl")),
    "www.google.com": (frozenset(("/url", "/url/")), ("q", "url")),
    "google.com": (frozenset(("/url", "/url/")), ("q", "url")),
    "www.youtube.com": (frozenset(("/redirect", "/redirect/")), ("q",)),
    "youtube.com": (frozenset(("/redirect", "/redirect/")), ("q",)),
    "m.youtube.com": (frozenset(("/redirect", "/redirect/")), ("q",)),
    "l.facebook.com": (None, ("u",)),
    "lm.facebook.com": (None, ("u",)),
    "out.reddit.com": (None, ("url",)),
    "t.umblr.com": (None, ("z",)),
    "ref.gamer.com.tw": (None, ("url",)),
}

_APPLEPODCASTS_URL_BODY = (
    r"(?:podcasts|itunes)\.apple\.com(?:/[A-Za-z]{2})?/podcast/"
    r"(?:[^/" + _QUERY_HARD_STOP_CHARS + r"?#]+/)?id[1-9][0-9]{4,14}/?(?:(?=https?://)|(?![0-9A-Za-z_/%-]))"
    r"(?:[?#][^" + _QUERY_HARD_STOP_CHARS + r"]*)?"
)
_APPLEPODCASTS_PATH_PREFIX_RE = re.compile(
    r"^(?:https?://|//)?(?:podcasts|itunes)\.apple\.com(?:/[A-Za-z]{2})?/podcast/"
    r"(?:[^/" + _QUERY_HARD_STOP_CHARS + r"?#]+/)?id[1-9][0-9]{4,14}/?(?![0-9A-Za-z_/%-])",
    re.IGNORECASE,
)
_DOUYIN_MODAL_URL_BODY = (
    r"(?:(?:www|m)\.)?douyin\.com/(?!(?:[a-z]{2}(?:-[A-Za-z]{2,4})?/)?(?:share/)?(?:video|note)(?:/|[?#]|$))"
    r"[^" + _QUERY_HARD_STOP_CHARS + r"?#]*"
    r"\?(?:[^#" + _QUERY_HARD_STOP_CHARS + r"]*&)?modal_id=[0-9]{10,25}(?![0-9])"
    r"[^#" + _QUERY_HARD_STOP_CHARS + r"]*(?:#[^" + _QUERY_HARD_STOP_CHARS + r"]*)?"
)
_EMBEDDED_HTTP_RE = re.compile(
    r"https?://(?:" + _APPLEPODCASTS_URL_BODY + r"|" + _DOUYIN_MODAL_URL_BODY
    + r"|[^" + _URL_STOP_CHARS + r"?#]*(?:[?#][^" + _QUERY_HARD_STOP_CHARS + r"]*)?)",
    re.IGNORECASE,
)

_REDIRECTOR_HOST_BODY = (
    r"(?:link\.(?:wtturl\.cn|zhihu\.com|csdn\.net|juejin\.cn|jianshu\.com)|"
    r"c\.pc\.qq\.com|weixin110\.qq\.com|(?:www\.|m\.)?weibo\.cn|(?:www\.)?google\.com|"
    r"lm?\.facebook\.com|out\.reddit\.com|t\.umblr\.com|ref\.gamer\.com\.tw)"
)
_BARE_STANDARD_HOST_BODY = (
    r"(?:(?:(?:www|m|music)\.)?youtube\.com|(?:www\.)?youtube-nocookie\.com|(?:www\.)?filmot\.com|youtu\.be|"
    r"(?:(?:www|m)\.)?bilibili\.com|(?:www\.)?(?:bilibili\.tv|biliintl\.com)|b23\.tv|bili\.im|bili2233\.cn|"
    r"(?:(?:www|m|vm|vt)\.)?tiktok\.com|(?:(?:www|m|player)\.)?vimeo\.com|"
    r"(?:(?:v|www|m|jingxuan)\.)?douyin\.com|(?:www\.)?iesdouyin\.com|"
    r"(?:(?:www|m)\.)?(?:xiaohongshu|rednote)\.com|(?:www\.)?xhslink\.(?:com|cn)|"
    r"(?:(?:www|m|web|mbasic)\.)?facebook\.com|(?:(?:www|m)\.)?fb\.com|fb\.watch|"
    r"(?:(?:www|m|mobile)\.)?(?:x|twitter)\.com|t\.co|"
    r"(?:(?:www|m)\.)?xiaoyuzhoufm\.com|(?:(?:www|m|mobile)\.)?ximalaya\.com|(?:www\.)?xima\.tv|"
    r"(?:podcasts|itunes)\.apple\.com|(?:(?:www|m)\.)?(?:toutiao|ixigua)\.com|v\.ixigua\.com|"
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*(?:cctv\.com|cntv\.cn)|"
    r"(?:feeds|rss|feed)\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+|"
    r"(?:www\.)?(?:anchor\.fm|omnycontent\.com|audioboom\.com|pinecast\.com|spreaker\.com)|"
    r"api\.substack\.com|podcasts\.files\.bbci\.co\.uk|" + _REDIRECTOR_HOST_BODY + r")"
)

_WWW_M_HOSTS = (
    r"(?:(?:bilibili|youtube|douyin|xiaohongshu|rednote|facebook|vimeo|tiktok|"
    r"xiaoyuzhoufm|ximalaya|toutiao|ixigua|x|twitter)\.com|vidleaf\.app)"
)
_WWW_CAPABLE_HOSTS = (
    r"(?:(?:bilibili|youtube|filmot|douyin|xiaohongshu|rednote|facebook|vimeo|tiktok|"
    r"xiaoyuzhoufm|ximalaya|toutiao|ixigua|x|twitter)\.com|"
    r"vidleaf\.app|youtube-nocookie\.com|bilibili\.tv|biliintl\.com|iesdouyin\.com|"
    r"xhslink\.(?:com|cn)|xima\.tv|anchor\.fm|omnycontent\.com|audioboom\.com|pinecast\.com|spreaker\.com)"
)
_SPACED_WWW_TOKEN = r"w(?:[ \t]*w){0,3}"
_SPACED_THREE_W = r"w(?:[ \t]*w){2}"
_REPAIRABLE_HOST_PREFIX = (
    r"(?:(?:" + _SPACED_WWW_TOKEN + r"[ \t]*\.(?:[ \t]+|/|\.)?|" + _SPACED_THREE_W + r"(?:[ \t]+|/)?|\.)" + _WWW_CAPABLE_HOSTS
    + r"|m[ \t]*\.(?:[ \t]+|/)?" + _WWW_M_HOSTS
    + r"|mobile[ \t]*\.[ \t]*(?:x|twitter|ximalaya)\.com|player[ \t]*\.[ \t]*vimeo\.com|(?:vm|vt)[ \t]*\.[ \t]*tiktok\.com|"
    r"(?:podcasts|itunes)[ \t]*\.[ \t]*apple\.com|v[ \t]*\.[ \t]*(?:douyin|ixigua)\.com|jingxuan[ \t]*\.[ \t]*douyin\.com|"
    r"music[ \t]*\.[ \t]*youtube\.com|api[ \t]*\.[ \t]*substack\.com|"
    + _BARE_STANDARD_HOST_BODY + r")"
)
_EXACT_REPAIRABLE_HOST_RE = re.compile(
    r"^(?:(?:w{1,4}\.)?" + _WWW_CAPABLE_HOSTS
    + r"|m\." + _WWW_M_HOSTS
    + r"|(?:web|mbasic)\.facebook\.com|(?:www\.|m\.)?fb\.com|mobile\.(?:x|twitter|ximalaya)\.com"
    + r"|player\.vimeo\.com|(?:vm|vt)\.tiktok\.com|(?:podcasts|itunes)\.apple\.com"
    + r"|v\.(?:douyin|ixigua)\.com|jingxuan\.douyin\.com|music\.youtube\.com"
    + r"|youtu\.be|b23\.tv|bili\.im|bili2233\.cn|fb\.watch|t\.co|api\.substack\.com|podcasts\.files\.bbci\.co\.uk"
    + r"|(?:(?:www|tv|app|v|m|news|sports|english)\.)?(?:cctv\.com|cntv\.cn)"
    + r"|(?:feeds|rss|feed)\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+"
    + r"|" + _REDIRECTOR_HOST_BODY + r")$",
    re.IGNORECASE,
)
_SPACED_EXPLICIT_HOST_RE = re.compile(
    r"(?<![A-Za-z0-9@:/\\?=#%.-])(https?://|//)([A-Za-z0-9.-]+(?:[ \t]+[A-Za-z0-9.-]+){1,8})(?=[/?#])",
    re.IGNORECASE,
)
_HTTP_ONLY_TYPO_SCHEMES = frozenset(("http", "ttp", "tp", "p", "htp", "hhttp", "hhtp", "htpp", "httpp"))
_DAMAGED_SCHEME_PREFIX = (
    r"(?:(https|ttps|tps|htps|htts|hhttps|hhtps|htpps|httpps|httpss|httsp|"
    r"http|ttp|htp|hhttp|hhtp|htpp|httpp)"
    r"(?:[ \t]*[:：][ \t]*[/／]{1,3}(?:[ \t]+[/／]{2})?[ \t]*|[ \t]*[/／]{2,3}[ \t]*|[:：][ \t]*)|"
    r"(ps|s|tp|p)(?:[:：][ \t]*[/／]{1,3}[ \t]*|[/／]{2}[ \t]*)|"
    r"[:：][ \t]*[/／]{1,3}[ \t]*)"
)
_REPAIR_SCHEME_RE = re.compile(
    r"(?<![A-Za-z0-9@:/\\?=#%.-])" + _DAMAGED_SCHEME_PREFIX
    + r"(?=(?:" + _REPAIRABLE_HOST_PREFIX + r"|" + _REDIRECTOR_HOST_BODY + r")(?:[/?#]|$))",
    re.IGNORECASE,
)
_REPAIR_LEADING_SLASH_RE = re.compile(
    r"(?<![A-Za-z0-9@:/\\?=#%.：／-])[/／]{1,2}(?=" + _REPAIRABLE_HOST_PREFIX + r"(?:[/?#]|$))",
    re.IGNORECASE,
)
_REPAIR_GLUED_HTTP_WWW_RE = re.compile(
    r"(?<![A-Za-z0-9@:/\\?=#%.-])(https?)(?=" + _SPACED_THREE_W + r"[ \t]*\." + _WWW_CAPABLE_HOSTS + r"(?:[/?#]|$))",
    re.IGNORECASE,
)
_REPAIR_WWW_PREFIX_RE = re.compile(
    r"(?<![A-Za-z0-9@:/\\?=#%.-])(https?://|//)?"
    r"(?:" + _SPACED_WWW_TOKEN + r"[ \t]*\.(?:[ \t]+|/|\.)?|" + _SPACED_THREE_W + r"(?:[ \t]+|/)?|\.)"
    r"(?=" + _WWW_CAPABLE_HOSTS + r"(?:[/?#]|$))",
    re.IGNORECASE,
)
_REPAIR_SUBDOMAIN_SEP_RE = re.compile(
    r"(?<![A-Za-z0-9@:/\\?=#%.-])((?:https?://|//)?(?:"
    r"m(?=[ \t]*\.(?:[ \t]+|/)?" + _WWW_M_HOSTS + r"(?:[/?#]|$))|"
    r"mobile(?=[ \t]*\.[ \t]*(?:x|twitter|ximalaya)\.com(?:[/?#]|$))|"
    r"player(?=[ \t]*\.[ \t]*vimeo\.com(?:[/?#]|$))|"
    r"(?:vm|vt)(?=[ \t]*\.[ \t]*tiktok\.com(?:[/?#]|$))|"
    r"(?:podcasts|itunes)(?=[ \t]*\.[ \t]*apple\.com(?:[/?#]|$))|"
    r"v(?=[ \t]*\.[ \t]*(?:douyin|ixigua)\.com(?:[/?#]|$))|"
    r"jingxuan(?=[ \t]*\.[ \t]*douyin\.com(?:[/?#]|$))|"
    r"music(?=[ \t]*\.[ \t]*youtube\.com(?:[/?#]|$))|"
    r"api(?=[ \t]*\.[ \t]*substack\.com(?:[/?#]|$))))[ \t]*\.(?:[ \t]+|/)?",
    re.IGNORECASE,
)
_GLUED_TITLE_RE = re.compile(
    r"^(?=[^:/\\?#@=%\r\n]*[【\u3400-\u9fff \t])[^:/\\?#@=%\r\n]*?[A-Za-z0-9](?=https?://)",
    re.IGNORECASE | re.MULTILINE,
)
_CLIPPED_HTTP_INLINE_RE = re.compile(
    r"(?<![A-Za-z0-9@:/\\?=#%&.-])(://|ttps://|tps://|ttp://)(?=[A-Za-z0-9])([^" + _QUERY_HARD_STOP_CHARS + r"]+)",
    re.IGNORECASE,
)
_BARE_HOST_URL_RE = re.compile(
    r"(?<![A-Za-z0-9@:/\\?=#%.-])(?://)?("
    + _APPLEPODCASTS_URL_BODY
    + r"|"
    + _DOUYIN_MODAL_URL_BODY
    + r"|"
    + _BARE_STANDARD_HOST_BODY
    + r"/[^" + _URL_STOP_CHARS + r"?#]*(?:[?#][^" + _QUERY_HARD_STOP_CHARS + r"]*)?)",
    re.IGNORECASE,
)

_BILI_DEEP_RE = re.compile(
    r"bilibili://video/(BV[0-9A-Za-z]{10}|av[1-9][0-9]{0,19}|[1-9][0-9]{0,19})(?![0-9A-Za-z])"
    r"(?:[/?#]([^" + _QUERY_HARD_STOP_CHARS + r"]*))?",
    re.IGNORECASE,
)
_BILI_BANGUMI_DEEP_RE = re.compile(r"bilibili://bangumi/season/(ep[1-9][0-9]{0,19})(?![0-9A-Za-z])", re.IGNORECASE)
_BILIINTL_DEEP_RE = re.compile(r"biliintl://video/([1-9][0-9]{0,19})(?![0-9A-Za-z])", re.IGNORECASE)
_BV_RE = re.compile(r"(?<![A-Za-z0-9])(BV[0-9A-Za-z]{10})(?:(?:/p=|[?&]p=)([1-9][0-9]{0,3}))?(?![A-Za-z0-9])")
_AV_RE = re.compile(r"(?<![A-Za-z0-9])av([1-9][0-9]{0,19})(?:(?:/p=|[?&]p=)([1-9][0-9]{0,3}))?(?![0-9])", re.IGNORECASE)

_XIAOYUZHOU_HOSTS = frozenset(("xiaoyuzhoufm.com", "www.xiaoyuzhoufm.com", "m.xiaoyuzhoufm.com"))
_XIAOYUZHOU_EPISODE_RE = re.compile(r"^/episode/[0-9a-fA-F]{24}/?$")

_XIMALAYA_HOSTS = frozenset(("ximalaya.com", "www.ximalaya.com", "m.ximalaya.com", "mobile.ximalaya.com"))
_XIMALAYA_SHORT_HOSTS = frozenset(("xima.tv", "www.xima.tv"))
_XIMALAYA_RSS_PATH_RE = re.compile(r"^/album/\d+\.xml$", re.IGNORECASE)
_XIMALAYA_SOUND_RE = re.compile(
    r"^/(?:selfshare/|gatekeeper/podcast-share/|[1-9][0-9]{0,19}/)?sound/([1-9][0-9]{0,19})/?$"
)
_XIMALAYA_ALBUM_RE = re.compile(
    r"^/(?:selfshare/|gatekeeper/podcast-share/|[1-9][0-9]{0,19}/)?album/[1-9][0-9]{0,19}/?$"
)
_XIMALAYA_CAT_SOUND_RE = re.compile(r"^/([a-z][a-z0-9_-]{1,31})/[1-9][0-9]{0,19}/([1-9][0-9]{0,19})/?$")
_XIMALAYA_JT_PATH_RE = re.compile(r"^/jt/[A-Za-z0-9_-]{1,32}/?$")
_XIMALAYA_RESERVED_SLUGS = frozenset((
    "sound", "album", "albums", "zhubo", "selfshare", "gatekeeper", "channel", "revision",
    "m-revision", "jt", "mobile", "mobile-playpage", "v1", "v2", "v3",
    "tracks", "download", "search", "live", "ting", "my", "discovery", "explore",
))

_APPLEPODCASTS_HOSTS = frozenset(("podcasts.apple.com", "itunes.apple.com"))
_APPLEPODCASTS_PATH_RE = re.compile(r"^(?:/[A-Za-z]{2})?/podcast/(?:[^/?#]+/)?id[1-9][0-9]{4,14}/?$")
_APPLEPODCASTS_EP_ID_RE = re.compile(r"^[1-9][0-9]{5,19}$")

_TOUTIAO_HOSTS = frozenset(("toutiao.com", "www.toutiao.com", "m.toutiao.com"))
_IXIGUA_HOSTS = frozenset(("ixigua.com", "www.ixigua.com", "m.ixigua.com"))
_TOUTIAO_VIDEO_RE = re.compile(r"^/video/[0-9]{10,25}/?$")
_TOUTIAO_SHARE_RE = re.compile(r"^/is/[A-Za-z0-9_-]{1,64}/?$")
_IXIGUA_VIDEO_RE = re.compile(r"^/(?:video/)?[0-9]{10,25}/?$")

_CCTV_HOST_RE = re.compile(r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*(?:cctv\.com|cntv\.cn)$")
_CCTV_SUBDOMAIN_RE = re.compile(r"^[a-z0-9]{1,24}$")
_CCTV_LIVE_PATH_RE = re.compile(r"^/(?:live|epg)(?:/|$)", re.IGNORECASE)
_CCTV_VIDE_DATED_RE = re.compile(r"^/\d{4}/\d{2}/\d{2}/VIDE[A-Za-z0-9]{10,40}\.s?html$")
_CCTV_VIDE_V1_RE = re.compile(r"^/(?:v/v1/)?VIDE[A-Za-z0-9]{10,40}\.s?html$")
_CCTV_ARTI_DATED_RE = re.compile(r"^/\d{4}/\d{2}/\d{2}/ARTI[A-Za-z0-9]{10,40}\.s?html$")
_CCTV_CNTV_VIDEO_RE = re.compile(r"^/video/[A-Za-z0-9_-]{1,32}/[0-9a-fA-F]{32}/?$")
_CCTV_GUID_RE = re.compile(r"^[0-9a-fA-F]{32}$")

_PODCASTRSS_EP_FRAG_RE = re.compile(r"^vidleaf_ep=([0-9a-fA-F]{16})$")
_PODCASTRSS_VALID_HOST_RE = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$"
)
_PODCASTRSS_BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".arpa")
_PODCASTRSS_EXCLUDED_DOMAINS = frozenset((
    "vidleaf.app", "youtube.com", "youtu.be", "youtube-nocookie.com",
    "bilibili.com", "bilibili.tv", "biliintl.com", "b23.tv", "bili.im", "bili2233.cn",
    "douyin.com", "iesdouyin.com", "xiaohongshu.com", "rednote.com", "xhslink.com", "xhslink.cn",
    "facebook.com", "fb.watch", "fb.com", "vimeo.com", "tiktok.com", "x.com", "twitter.com", "t.co",
    "xiaoyuzhoufm.com", "xima.tv", "podcasts.apple.com", "itunes.apple.com",
    "toutiao.com", "ixigua.com", "cctv.com", "cntv.cn", "downsub.com", "savesubs.com", "filmot.com",
))
_PODCASTRSS_CLOUD_DRIVE_HOSTS = frozenset((
    "pan.quark.cn", "pan.baidu.com", "alipan.com", "www.alipan.com",
    "aliyundrive.com", "www.aliyundrive.com", "drive.google.com",
    "idriveshare.com", "www.idriveshare.com", "1drv.ms", "onedrive.live.com",
    "dropbox.com", "www.dropbox.com", "mega.nz", "123pan.com", "www.123pan.com",
    "weiyun.com", "share.weiyun.com", "115.com", "www.115.com",
))
_PODCASTRSS_CLOUD_DRIVE_SUFFIXES = (
    ".alipan.com", ".aliyundrive.com", ".idriveshare.com", ".123pan.com", ".weiyun.com", ".115.com",
)
_PODCASTRSS_LANZOU_RE = re.compile(r"(?:^|\.)lanzou[a-z0-9]*\.com$")
_PODCASTRSS_EXCLUDED_PATH_RE = re.compile(
    r"(?:^|/)sitemap[^/]*\.xml$|/(?:robots\.txt|opensearch\.xml|manifest\.xml|browserconfig\.xml|crossdomain\.xml)$",
    re.IGNORECASE,
)
_PODCASTRSS_KNOWN_HOST_PATHS = (
    (frozenset(("anchor.fm", "www.anchor.fm")), re.compile(r"^/s/[^/]+/podcast/rss/?$", re.IGNORECASE)),
    (frozenset(("omnycontent.com", "www.omnycontent.com")), re.compile(r"^/d/playlist/.+", re.IGNORECASE)),
    (frozenset(("audioboom.com", "www.audioboom.com")), re.compile(r"^/channels/.+", re.IGNORECASE)),
    (frozenset(("ximalaya.com", "www.ximalaya.com")), re.compile(r"^/album/\d+\.xml$", re.IGNORECASE)),
    (frozenset(("api.substack.com",)), re.compile(r"^/feed/podcast(?:/.*)?$", re.IGNORECASE)),
    (frozenset(("pinecast.com", "www.pinecast.com")), re.compile(r"^/feed/.+", re.IGNORECASE)),
    (frozenset(("spreaker.com", "www.spreaker.com")), re.compile(r"^/show/[^/]+/episodes/feed/?$", re.IGNORECASE)),
    (frozenset(("podcasts.files.bbci.co.uk",)), re.compile(r"^/.+", re.IGNORECASE)),
)
_PODCASTRSS_EXT_PATH_RE = re.compile(r"\.(?:rss|xml)$", re.IGNORECASE)
_PODCASTRSS_FEED_PATH_RE = re.compile(
    r"^/(?:.*/)?(?:feed/podcast|podcast/feed|podcast/rss|episodes/feed|rss|feed)/?$",
    re.IGNORECASE,
)


def _trim_glued_query_tail(query: str) -> str:
    if not query or not _TAIL_GLUED_RE.search(query):
        return query
    parts = query.split("&")
    idx = len(parts) - 1
    while idx > 0 and "=" not in parts[idx]:
        idx -= 1
    seg = parts[idx]
    m = _TAIL_GLUED_RE.search(seg)
    if m and not (m.start() > 0 and seg[m.start() - 1] == "="):
        return "&".join(parts[:idx] + [seg[: m.start()]])
    if idx < len(parts) - 1:
        for j in range(idx + 1, len(parts)):
            mj = _TAIL_GLUED_RE.search(parts[j])
            if mj:
                tail = [parts[j][: mj.start()]] if mj.start() > 0 else []
                return "&".join(parts[:j] + tail)
    return query


def _trim_glued_url_tail(raw: str) -> str:
    if not raw or not _TAIL_GLUED_RE.search(raw):
        return raw.rstrip(_TRAILING_PUNCT)
    path_prefix = _APPLEPODCASTS_PATH_PREFIX_RE.match(raw)
    path_safe_start = path_prefix.end() if path_prefix else 0
    hash_idx = raw.find("#")
    if hash_idx >= 0:
        before_hash, frag = raw[:hash_idx], raw[hash_idx + 1 :]
        before_trimmed, before_was_trimmed = before_hash, False
        q_idx = before_hash.find("?")
        if q_idx >= 0:
            raw_q = before_hash[q_idx + 1 :]
            trimmed_q = _trim_glued_query_tail(raw_q)
            if trimmed_q != raw_q:
                before_was_trimmed = True
            trimmed_q = trimmed_q.rstrip(_TRAILING_PUNCT)
            before_trimmed = f"{before_hash[:q_idx]}?{trimmed_q}" if trimmed_q else before_hash[:q_idx]
        else:
            mb = _TAIL_GLUED_RE.search(before_hash, min(path_safe_start, len(before_hash)))
            if mb:
                before_was_trimmed = True
                before_trimmed = before_hash[: mb.start()]
        if before_was_trimmed and not frag.startswith("/v/") and not re.match(
            r"^(?:t=\d|vidleaf_ep=[0-9a-f]{16}$)", frag, re.IGNORECASE
        ):
            return before_trimmed.rstrip(_TRAILING_PUNCT)
        m_frag = _TAIL_GLUED_RE.search(frag)
        trimmed_frag = (frag[: m_frag.start()] if m_frag else frag).rstrip(_TRAILING_PUNCT)
        return f"{before_trimmed}#{trimmed_frag}" if trimmed_frag else before_trimmed.rstrip(_TRAILING_PUNCT)
    q_idx = raw.find("?")
    if q_idx < 0:
        m = _TAIL_GLUED_RE.search(raw, path_safe_start)
        return (raw[: m.start()] if m else raw).rstrip(_TRAILING_PUNCT)
    before_q = raw[:q_idx]
    query = _trim_glued_query_tail(raw[q_idx + 1 :]).rstrip(_TRAILING_PUNCT)
    return f"{before_q}?{query}" if query else before_q.rstrip(_TRAILING_PUNCT)


def _valid_yt_id(vid: str) -> bool:
    return bool(_YT_ID_RE.fullmatch(vid) and not _YT_BILI_PREFIX_RE.fullmatch(vid))


def _is_bare_youtube_root_id(seg: str) -> bool:
    return bool(_valid_yt_id(seg) and re.search(r"[A-Z0-9_-]", seg))


def _filmot_youtube_id(path: str) -> str:
    if not path or re.search(r"(?:^|/)\.\.(?:/|$)", path):
        return ""
    m = _FILMOT_VIDEO_PATH_RE.fullmatch(path)
    return m.group(1) if m and _valid_yt_id(m.group(1)) else ""


def _douyin_share_video_id(parsed) -> str:
    if parsed.scheme.lower() not in ("http", "https") or ";" in (parsed.path or ""):
        return ""
    host = (parsed.netloc or "").lower()
    if host == "jingxuan.douyin.com":
        m = re.fullmatch(r"/m/video/([0-9]{10,25})/?", parsed.path or "")
    elif host in ("iesdouyin.com", "www.iesdouyin.com"):
        m = re.fullmatch(r"/xg/video/([1-9][0-9]{9,24})/?", parsed.path or "")
    else:
        return ""
    return m.group(1) if m else ""


def _split_glued_http_urls(candidate: str) -> list[str]:
    if not _HTTP_SCHEME_RE.match(candidate):
        return [candidate]
    cuts = [
        m.start()
        for m in _HTTP_SCHEME_RE.finditer(candidate)
        if m.start() > 0 and candidate[m.start() - 1] in _GLUED_HTTP_BOUNDARY
    ]
    if not cuts:
        return [candidate]
    pieces: list[str] = []
    start = 0
    for cut in cuts:
        pieces.append(candidate[start:cut])
        start = cut
    pieces.append(candidate[start:])
    return pieces


def _scan_http_urls(text: str) -> list[str]:
    raw_chunks: list[str] = []
    for match in _EMBEDDED_HTTP_RE.finditer(text):
        chunk = match.group(0)
        while True:
            q_pos, h_pos = chunk.find("?"), chunk.find("#")
            if q_pos == -1 and h_pos == -1:
                raw_chunks.append(chunk)
                break
            tail_pos = q_pos if h_pos == -1 else (h_pos if q_pos == -1 else min(q_pos, h_pos))
            m_next = _GLUED_NEXT_HTTP_RE.search(chunk, tail_pos)
            if not m_next:
                raw_chunks.append(chunk)
                break
            raw_chunks.append(chunk[: m_next.end()])
            rest_match = _EMBEDDED_HTTP_RE.match(chunk[m_next.end() :])
            if not rest_match:
                break
            chunk = rest_match.group(0)
    out: list[str] = []
    for item in raw_chunks:
        for piece in _split_glued_http_urls(item):
            trimmed = _trim_glued_url_tail(piece)
            if trimmed:
                out.append(trimmed)
    return out


def _parse_valid_part(raw_p: str | None) -> int | None:
    if not raw_p or not re.fullmatch(r"[1-9][0-9]{0,3}", raw_p):
        return None
    val = int(raw_p)
    return val if 1 <= val <= 1000 else None


def _extract_h5awaken_part(query_str: str) -> int | None:
    awaken_vals = [v for k, v in parse_qsl(query_str, keep_blank_values=True) if k == "h5awaken" and v]
    if len(awaken_vals) != 1:
        return None
    val = unquote(awaken_vals[0]).strip() if "%" in awaken_vals[0] else awaken_vals[0].strip()
    b64 = val.replace(" ", "+").replace("-", "+").replace("_", "/")
    if not b64 or len(b64) % 4 == 1 or not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", b64):
        return None
    b64 += "=" * ((4 - len(b64) % 4) % 4)
    try:
        decoded = base64.b64decode(b64, validate=True).decode("utf-8").strip()
    except (ValueError, UnicodeDecodeError):
        return None
    open_url = ""
    if decoded.startswith("{"):
        try:
            obj = json.loads(decoded)
        except ValueError:
            return None
        if isinstance(obj, dict) and isinstance(obj.get("open_app_url"), str):
            open_url = obj["open_app_url"].strip()
    else:
        vals = [v.strip() for k, v in parse_qsl(decoded.lstrip("?"), keep_blank_values=True) if k == "open_app_url" and v.strip()]
        if len(vals) == 1:
            open_url = vals[0]
    if re.match(r"^https?%3a", open_url, re.IGNORECASE):
        open_url = unquote(open_url).strip()
    if not open_url:
        return None
    try:
        inner_qs = urlsplit(open_url).query
    except ValueError:
        return None
    p_vals = [v for k, v in parse_qsl(inner_qs, keep_blank_values=True) if k == "p"]
    return _parse_valid_part(p_vals[0]) if len(p_vals) == 1 else None


def _resolve_bili_deep_link(raw_id: str, tail: str) -> str:
    vid = f"BV{raw_id[2:]}" if raw_id.lower().startswith("bv") else (
        f"av{raw_id[2:]}" if raw_id.lower().startswith("av") else f"av{raw_id}"
    )
    raw_q = tail.split("#", 1)[0].lstrip("/?") if tail else ""
    query_str = _trim_glued_query_tail(raw_q).rstrip(_TRAILING_PUNCT)
    p_vals = [v.strip() for k, v in parse_qsl(query_str, keep_blank_values=True) if k == "p" and v.strip()]
    part = _parse_valid_part(p_vals[0]) if len(p_vals) == 1 else _extract_h5awaken_part(query_str)
    q_items: list[tuple[str, str]] = []
    if part and part > 1:
        q_items.append(("p", str(part)))
    t_vals = [v.strip() for k, v in parse_qsl(query_str, keep_blank_values=True) if k == "t" and re.fullmatch(r"[0-9]+", v.strip())]
    if t_vals and int(t_vals[0]) > 0:
        q_items.append(("t", t_vals[0]))
    else:
        sp = [v.strip() for k, v in parse_qsl(query_str, keep_blank_values=True) if k == "start_progress" and re.fullmatch(r"[0-9]+", v.strip())]
        if sp and int(sp[0]) >= 1000:
            q_items.append(("t", str(int(sp[0]) // 1000)))
    suffix = f"?{urlencode(q_items)}" if q_items else ""
    return f"https://www.bilibili.com/video/{vid}{suffix}"


def _is_redirector_endpoint(host: str, path: str) -> bool:
    rule = _REDIRECTOR_RULES.get(host)
    if not rule:
        return False
    allowed_paths, _ = rule
    return allowed_paths is None or path in allowed_paths


def _unwrap_redirect_url(u: str) -> str | None:
    if not isinstance(u, str) or not u or len(u) > 2048 or not u.startswith(("http://", "https://")):
        return None
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in u):
        return None
    try:
        parsed = urlsplit(u)
    except ValueError:
        return None
    if parsed.username or parsed.password or parsed.port or any(c in parsed.netloc for c in ":@\\"):
        return None
    host = (parsed.hostname or "").lower()
    rule = _REDIRECTOR_RULES.get(host)
    if not rule:
        return None
    allowed_paths, param_names = rule
    if allowed_paths is not None and parsed.path not in allowed_paths:
        return None
    params = parse_qs(parsed.query, keep_blank_values=True)
    matched: list[str] = []
    for name in param_names:
        vals = params.get(name)
        if vals:
            matched.extend(vals)
    if len(matched) != 1 or not matched[0].strip():
        return None
    inner = matched[0].strip()
    if re.match(r"^https?%3a", inner, re.IGNORECASE):
        inner = unquote(inner).strip()
    if inner.startswith("//"):
        inner = "https:" + inner
    inner = _trim_glued_url_tail(inner)
    if not inner or len(inner) > 2048 or not inner.startswith(("http://", "https://")):
        return None
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in inner):
        return None
    try:
        ip = urlsplit(inner)
    except ValueError:
        return None
    ihost = (ip.hostname or "").lower()
    if not ihost or ip.username or ip.password or ip.port or any(c in ip.netloc for c in ":@\\"):
        return None
    if ihost in ("vidleaf.app", "www.vidleaf.app", "m.vidleaf.app") or _is_redirector_endpoint(ihost, ip.path):
        return None
    return inner if _detect_platform_direct(inner) != "unknown" else None


def _parse_ximalaya_url(parsed, *, _depth: int = 0) -> tuple[str, str]:
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    if host not in _XIMALAYA_HOSTS or (host in ("ximalaya.com", "www.ximalaya.com") and _XIMALAYA_RSS_PATH_RE.fullmatch(path)):
        return "not_ximalaya", ""
    m = _XIMALAYA_SOUND_RE.fullmatch(path)
    if m:
        return "sound", m.group(1)
    mc = _XIMALAYA_CAT_SOUND_RE.fullmatch(path)
    if mc and mc.group(1) not in _XIMALAYA_RESERVED_SLUGS:
        return "sound", mc.group(2)
    if _depth == 0 and _XIMALAYA_JT_PATH_RE.fullmatch(path):
        jt_vals = [v.strip() for v in parse_qs(parsed.query, keep_blank_values=True).get("jt", []) if v and v.strip()]
        if len(jt_vals) == 1 and len(jt_vals[0]) <= 2048 and not any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in jt_vals[0]):
            try:
                inner = urlsplit(jt_vals[0])
            except ValueError:
                inner = None
            if (
                inner is not None
                and inner.scheme.lower() in ("http", "https")
                and (inner.hostname or "").lower() in _XIMALAYA_HOSTS
                and not inner.username
                and not inner.password
                and not any(c in (inner.netloc or "") for c in ":@\\")
            ):
                return _parse_ximalaya_url(inner, _depth=1)
        return "redirector", ""
    if _XIMALAYA_ALBUM_RE.fullmatch(path):
        return "album", ""
    return "not_video", ""


def _is_ximalaya_sound(parsed, *, _depth: int = 0) -> bool:
    return _parse_ximalaya_url(parsed, _depth=_depth)[0] == "sound"


def _is_cctv_video(parsed) -> bool:
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    if not host or not _CCTV_HOST_RE.fullmatch(host) or _CCTV_LIVE_PATH_RE.match(path):
        return False
    if _CCTV_VIDE_DATED_RE.fullmatch(path) or _CCTV_VIDE_V1_RE.fullmatch(path) or _CCTV_CNTV_VIDEO_RE.fullmatch(path):
        return True
    q = parse_qs(parsed.query, keep_blank_values=True)
    for qk in ("guid", "pid"):
        vals = [v.strip() for v in q.get(qk, []) if v and v.strip()]
        if len(vals) == 1 and _CCTV_GUID_RE.fullmatch(vals[0]):
            return True
    if _CCTV_ARTI_DATED_RE.fullmatch(path):
        sub = host[: -len(".cctv.com")] if host.endswith(".cctv.com") else (host[: -len(".cntv.cn")] if host.endswith(".cntv.cn") else "")
        return bool(sub and _CCTV_SUBDOMAIN_RE.fullmatch(sub))
    return False


def _is_excluded_podcastrss_host(host: str) -> bool:
    if not host or host == "localhost" or host.endswith(_PODCASTRSS_BLOCKED_SUFFIXES):
        return True
    if not _PODCASTRSS_VALID_HOST_RE.fullmatch(host):
        return True
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    if host.rsplit(".", 1)[-1].isdigit():
        return True
    for dom in _PODCASTRSS_EXCLUDED_DOMAINS:
        if host == dom or host.endswith("." + dom):
            return True
    return bool(
        host in _PODCASTRSS_CLOUD_DRIVE_HOSTS
        or any(host.endswith(sfx) for sfx in _PODCASTRSS_CLOUD_DRIVE_SUFFIXES)
        or _PODCASTRSS_LANZOU_RE.search(host)
    )


def _is_podcastrss_url(parsed) -> bool:
    if parsed.scheme.lower() not in ("http", "https"):
        return False
    netloc = parsed.netloc or ""
    if not netloc or any(c in netloc for c in "@\\:"):
        return False
    host = (parsed.hostname or "").lower()
    if _is_excluded_podcastrss_host(host):
        return False
    path = parsed.path or ""
    if "://" in path or "://" in (parsed.query or "") or not path or path == "/" or _PODCASTRSS_EXCLUDED_PATH_RE.search(path):
        return False
    matched = host.startswith(("feeds.", "rss.", "feed.")) and len(path) > 1 and path.startswith("/")
    if not matched:
        for hosts, pattern in _PODCASTRSS_KNOWN_HOST_PATHS:
            if host in hosts:
                matched = bool(pattern.fullmatch(path))
                break
    if not matched:
        matched = bool(_PODCASTRSS_EXT_PATH_RE.search(path) or _PODCASTRSS_FEED_PATH_RE.fullmatch(path))
    if not matched:
        return False
    frag = parsed.fragment or ""
    if frag and frag.lower().startswith("vidleaf_ep=") and not _PODCASTRSS_EP_FRAG_RE.fullmatch(frag):
        return False
    return True


def _detect_platform_direct(url: str) -> str:
    if not isinstance(url, str) or not url or any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c == "\\" for c in url):
        return "unknown"
    try:
        parsed = urlsplit(url)
    except ValueError:
        return "unknown"
    if parsed.scheme.lower() not in ("http", "https") or parsed.username or parsed.password:
        return "unknown"
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    if not host or _is_redirector_endpoint(host, path):
        return "unknown"
    if host in _FILMOT_HOSTS:
        if any(c in (parsed.netloc or "") for c in ":@\\"):
            return "unknown"
        return "youtube" if bool(_filmot_youtube_id(path)) else "unknown"
    bare = host.split(".", 1)[1] if (host.startswith("www.") or host.startswith("m.")) else host

    if bare in ("youtube.com", "youtu.be", "youtube-nocookie.com") or host == "music.youtube.com":
        return "youtube"
    if bare in ("bilibili.com", "b23.tv", "bilibili.tv", "biliintl.com", "bili.im", "bili2233.cn"):
        return "bilibili"
    if bare == "tiktok.com" or host in ("vm.tiktok.com", "vt.tiktok.com"):
        return "tiktok"
    if bare == "vimeo.com" or host == "player.vimeo.com":
        return "vimeo"
    if bare in ("douyin.com", "iesdouyin.com") or host in ("v.douyin.com", "jingxuan.douyin.com"):
        return "douyin"
    if bare in ("xiaohongshu.com", "rednote.com", "xhslink.com", "xhslink.cn"):
        return "xiaohongshu"
    if bare in ("facebook.com", "fb.watch", "fb.com") or host in ("web.facebook.com", "mbasic.facebook.com"):
        return "facebook"
    if bare in ("x.com", "twitter.com", "t.co") or host in ("mobile.twitter.com", "mobile.x.com"):
        return "x"
    if host in _XIAOYUZHOU_HOSTS:
        return "xiaoyuzhou" if _XIAOYUZHOU_EPISODE_RE.fullmatch(path) else "unknown"
    if host in _XIMALAYA_SHORT_HOSTS:
        return "ximalaya" if bool(path.strip("/")) else "unknown"
    if host in _XIMALAYA_HOSTS and not (host in ("ximalaya.com", "www.ximalaya.com") and _XIMALAYA_RSS_PATH_RE.fullmatch(path)):
        return "ximalaya" if _is_ximalaya_sound(parsed) else "unknown"
    if host in _APPLEPODCASTS_HOSTS:
        if not _APPLEPODCASTS_PATH_RE.fullmatch(path):
            return "unknown"
        i_vals = parse_qs(parsed.query, keep_blank_values=True).get("i", [])
        if not i_vals or (len(i_vals) == 1 and (not i_vals[0] or _APPLEPODCASTS_EP_ID_RE.fullmatch(i_vals[0]))):
            return "applepodcasts"
        return "unknown"
    if host in _TOUTIAO_HOSTS:
        return "toutiao" if (_TOUTIAO_VIDEO_RE.fullmatch(path) or _TOUTIAO_SHARE_RE.fullmatch(path)) else "unknown"
    if host in _IXIGUA_HOSTS:
        return "toutiao" if _IXIGUA_VIDEO_RE.fullmatch(path) else "unknown"
    if host == "v.ixigua.com":
        return "toutiao" if bool(path.strip("/")) else "unknown"
    if _CCTV_HOST_RE.fullmatch(host):
        return "cctv" if _is_cctv_video(parsed) else "unknown"
    if _is_podcastrss_url(parsed):
        return "podcastrss"
    return "unknown"


def detect_platform(url: str) -> str:
    """Identify the canonical platform name from a URL across all 14 supported platforms."""
    unwrapped = _unwrap_redirect_url(url)
    if unwrapped is not None:
        return _detect_platform_direct(unwrapped)
    return _detect_platform_direct(url)


def _canonicalize_video_url(url: str) -> str:
    try:
        parsed = urlsplit(url)
    except ValueError:
        return url
    if parsed.scheme.lower() not in ("http", "https") or any(c in (parsed.netloc or "") for c in ":@\\"):
        return url
    dy_vid = _douyin_share_video_id(parsed)
    if dy_vid:
        return f"https://www.douyin.com/video/{dy_vid}"
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    if host in _FILMOT_HOSTS:
        f_vid = _filmot_youtube_id(path)
        if f_vid:
            return f"https://www.youtube.com/watch?v={f_vid}"
    if host in _BARE_YT_ROOT_HOSTS:
        bm = _BARE_YT_ROOT_ID_RE.fullmatch(path)
        if bm and _is_bare_youtube_root_id(bm.group(1)) and "v" not in parse_qs(parsed.query, keep_blank_values=True):
            return f"https://www.youtube.com/watch?v={bm.group(1)}"
    if host in _XIMALAYA_HOSTS and not (host in ("ximalaya.com", "www.ximalaya.com") and _XIMALAYA_RSS_PATH_RE.fullmatch(path)):
        xm_kind, xm_id = _parse_ximalaya_url(parsed)
        if xm_kind == "sound" and xm_id:
            return f"https://www.ximalaya.com/sound/{xm_id}"
    return url


def _repaired_scheme_for(match: re.Match) -> str:
    token = (match.group(1) or match.group(2) or "").lower()
    return "http://" if token in _HTTP_ONLY_TYPO_SCHEMES else "https://"


def _repair_spaced_explicit_host(match: re.Match) -> str:
    collapsed = re.sub(r"[ \t]+", "", match.group(2))
    return (match.group(1) + collapsed) if _EXACT_REPAIRABLE_HOST_RE.fullmatch(collapsed) else match.group(0)


def _repair_clipped_http_tokens(text: str) -> str:
    if not text:
        return text

    def _replace(match: re.Match) -> str:
        prefix, body = match.group(1), match.group(2)
        scheme = "http://" if prefix.lower() == "ttp://" else "https://"
        cand = scheme + body
        pieces = _split_glued_http_urls(_trim_glued_url_tail(cand))
        first = _trim_glued_url_tail(pieces[0]) if pieces else _trim_glued_url_tail(cand)
        if first and len(first) <= 2048 and detect_platform(first) != "unknown":
            return cand
        return match.group(0)

    return _CLIPPED_HTTP_INLINE_RE.sub(_replace, text)


def _repair_paste_damage(text: str) -> str:
    repaired = _repair_clipped_http_tokens(text)
    repaired = _GLUED_TITLE_RE.sub(r"\g<0> ", repaired)
    repaired = _REPAIR_SCHEME_RE.sub(_repaired_scheme_for, repaired)
    repaired = _REPAIR_LEADING_SLASH_RE.sub("https://", repaired)
    repaired = _REPAIR_GLUED_HTTP_WWW_RE.sub(lambda m: m.group(1).lower() + "://", repaired)
    repaired = _SPACED_EXPLICIT_HOST_RE.sub(_repair_spaced_explicit_host, repaired)
    repaired = _REPAIR_WWW_PREFIX_RE.sub(lambda m: (m.group(1) or "") + "www.", repaired)
    repaired = _REPAIR_SUBDOMAIN_SEP_RE.sub(r"\1.", repaired)
    return _repair_clipped_http_tokens(repaired)


def extract_video_url(raw_input: str) -> str:
    """Extract and clean a single supported video/podcast URL, deep link, or BV/av ID from raw text or mobile share copy."""
    text = (raw_input or "").strip()
    if not text:
        raise ValueError("Video URL or share text cannot be empty.")
    lower_text = text.lower()
    has_bili_deep = "bilibili://" in lower_text or "biliintl://" in lower_text
    limit = MAX_BILI_DEEP_LINK_INPUT if has_bili_deep else MAX_SHARE_INPUT
    if len(text) > limit:
        raise ValueError(f"Input exceeds {limit} characters; pass a single video URL or share snippet.")

    if has_bili_deep:
        bg_match = _BILI_BANGUMI_DEEP_RE.search(text)
        if bg_match:
            return f"https://www.bilibili.com/bangumi/play/ep{bg_match.group(1)[2:]}"
        intl_match = _BILIINTL_DEEP_RE.search(text)
        if intl_match:
            return f"https://www.bilibili.tv/en/video/{intl_match.group(1)}"
        deep_match = _BILI_DEEP_RE.search(text)
        if deep_match:
            return _resolve_bili_deep_link(deep_match.group(1), deep_match.group(2) or "")

    repaired_text = _repair_paste_damage(text)

    matches = _scan_http_urls(repaired_text)
    if matches:
        for candidate in matches:
            unwrapped = _unwrap_redirect_url(candidate)
            if unwrapped is not None:
                return _canonicalize_video_url(unwrapped)
            if _detect_platform_direct(candidate) != "unknown":
                return _canonicalize_video_url(candidate)

    for bare_match in _BARE_HOST_URL_RE.finditer(repaired_text):
        raw_bare = "https://" + bare_match.group(1)
        for piece in _split_glued_http_urls(raw_bare):
            candidate = _trim_glued_url_tail(piece)
            if not candidate:
                continue
            unwrapped = _unwrap_redirect_url(candidate)
            if unwrapped is not None:
                return _canonicalize_video_url(unwrapped)
            if _detect_platform_direct(candidate) != "unknown":
                return _canonicalize_video_url(candidate)

    bv_match = _BV_RE.search(repaired_text)
    if bv_match:
        part = _parse_valid_part(bv_match.group(2))
        suffix = f"?p={part}" if part and part > 1 else ""
        return f"https://www.bilibili.com/video/{bv_match.group(1)}{suffix}"
    av_match = _AV_RE.search(repaired_text)
    if av_match:
        part = _parse_valid_part(av_match.group(2))
        suffix = f"?p={part}" if part and part > 1 else ""
        return f"https://www.bilibili.com/video/av{av_match.group(1)}{suffix}"

    if matches:
        return matches[0]

    raise ValueError(
        "No supported video or podcast URL found. Provide a public link from YouTube, Bilibili, "
        "TikTok, Vimeo, Facebook, Douyin, Xiaohongshu, X (Twitter), Xiaoyuzhou, Ximalaya, "
        "Apple Podcasts, Podcast RSS, Toutiao/Xigua, or CCTV."
    )


def normalize_video_url(raw_input: str) -> str:
    """Extract, repair, and normalize the first supported video or podcast URL from raw input."""
    return extract_video_url(raw_input)


def normalize_locale(locale: str | None) -> str:
    if not locale:
        return ""
    val = locale.strip()
    if val == "zh-CN":
        return "zh"
    if val not in ALLOWED_LOCALES:
        raise ValueError(f"Unsupported locale {locale!r}; choose from {', '.join(ALLOWED_LOCALES)}.")
    return val


def build_open_url(
    raw_input: str,
    *,
    goal: str = "transcript",
    locale: str = "",
    start_seconds: int | None = None,
    base_url: str = DEFAULT_BASE_URL,
) -> dict:
    """Build Vidleaf /open handoff URL, optional domain-swap shortcut, and Markdown citation."""
    if goal not in ALLOWED_GOALS:
        raise ValueError(f"Invalid goal {goal!r}; expected 'transcript' or 'summary'.")
    norm_locale = normalize_locale(locale)
    extracted = extract_video_url(raw_input)
    platform = detect_platform(extracted)

    target_url = extracted
    if start_seconds is not None and start_seconds > 0 and platform in ("youtube", "bilibili"):
        parts = urlsplit(extracted)
        qs = parse_qs(parts.query, keep_blank_values=True)
        qs["t"] = [str(int(start_seconds))]
        new_query = urlencode(qs, doseq=True)
        target_url = urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, ""))

    root = base_url.rstrip("/")
    params: list[tuple[str, str]] = [("url", target_url)]
    if norm_locale:
        params.append(("locale", norm_locale))
    if goal == "summary":
        params.append(("goal", "summary"))
    open_url = f"{root}/open?{urlencode(params, quote_via=quote)}"

    summary_params = [("url", target_url)]
    if norm_locale:
        summary_params.append(("locale", norm_locale))
    summary_params.append(("goal", "summary"))
    summary_open_url = f"{root}/open?{urlencode(summary_params, quote_via=quote)}"

    domain_swap_url = _domain_swap_shortcut(target_url, platform, root)
    action_label = "Chapter Summary in Vidleaf" if goal == "summary" else "Read Transcript in Vidleaf"
    markdown_citation = f"- **Source ({platform})**: {target_url}\n- **[{action_label}]({open_url})**"
    return {
        "extracted_url": target_url,
        "platform": platform,
        "open_url": open_url,
        "summary_open_url": summary_open_url,
        "domain_swap_url": domain_swap_url,
        "markdown_citation": markdown_citation,
    }


def _domain_swap_shortcut(url: str, platform: str, root: str) -> str | None:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if platform == "youtube" and host in ("www.youtube.com", "youtube.com", "m.youtube.com"):
        if parts.path in ("/watch", "/watch/") or parts.path.startswith(("/shorts/", "/live/", "/embed/")):
            path_norm = "/watch" if parts.path == "/watch/" else parts.path
            suffix = f"{path_norm}?{parts.query}" if parts.query else path_norm
            return f"{root}{suffix}"
    if platform == "bilibili" and host in ("www.bilibili.com", "bilibili.com", "m.bilibili.com"):
        if parts.path.startswith(("/video/", "/bangumi/play/", "/cheese/play/")):
            suffix = f"{parts.path}?{parts.query}" if parts.query else parts.path
            return f"{root}{suffix}"
    if platform == "x" and host in ("x.com", "www.x.com", "m.x.com", "mobile.x.com", "twitter.com", "www.twitter.com", "m.twitter.com", "mobile.twitter.com"):
        if "/status/" in parts.path or "/statuses/" in parts.path or parts.path.startswith(("/i/status/", "/i/web/status/", "/statuses/")):
            return f"{root}{parts.path}"
    if platform == "douyin" and host in ("www.douyin.com", "douyin.com", "m.douyin.com", "iesdouyin.com", "www.iesdouyin.com"):
        m = re.fullmatch(r"/(?:share/)?video/([0-9]{18,25})/?", parts.path)
        if m:
            return f"{root}/video/{m.group(1)}"
    if platform == "facebook" and host in ("www.facebook.com", "facebook.com", "m.facebook.com", "web.facebook.com", "mbasic.facebook.com"):
        if parts.path in ("/watch", "/watch/"):
            v_vals = parse_qs(parts.query, keep_blank_values=True).get("v", [])
            if len(v_vals) == 1 and re.fullmatch(r"[1-9][0-9]{9,19}", v_vals[0]):
                return f"{root}/watch?v={v_vals[0]}"
    return None


def format_timestamp(seconds: float) -> str:
    total = max(0, int(seconds))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def format_srt_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"
