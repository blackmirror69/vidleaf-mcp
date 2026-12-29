// Zero-dependency Node 18+ 14-platform URL normalizer & Vidleaf HTTP client.

import { isIP } from "node:net";

export const VERSION = "1.6.0";
export const DEFAULT_BASE_URL = "https://vidleaf.app";
export const SELF_HOSTS = new Set([
  "vidleaf.app",
  "www.vidleaf.app",
  "m.vidleaf.app",
  "getvidleaf.com",
  "www.getvidleaf.com",
  "m.getvidleaf.com",
]);
export const ALLOWED_LOCALES = ["zh", "zh-Hant", "en", "pt-BR", "ja", "es"];
export const ALLOWED_GOALS = ["transcript", "summary"];
export const SUPPORTED_PLATFORMS = [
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
];
const MAX_SHARE_INPUT = 4096;
const MAX_BILI_DEEP_LINK_INPUT = 8192;
const TRAILING_PUNCT_RE = /[.,;:!?']+$/;

const QUERY_HARD_STOP_CHARS = "\\s<>\"'`\\[\\](){}";
const NON_ASCII_PUNCT_CHARS = "\u201c\u201d\u2018\u2019\uff0c\uff01\uff1f\uff1b\uff1a\uff08\uff09\uff3b\uff3d\uff5b\uff5d\uff5e\\u3001-\\u303f";
const GLUED_TEXT_CHARS = "\\u2600-\\u27bf\\u3040-\\u30ff\\u3400-\\u9fff\\uac00-\\ud7af\\uf900-\\ufaff\\u{10000}-\\u{10ffff}";
const TAIL_GLUED_CHARS = NON_ASCII_PUNCT_CHARS + GLUED_TEXT_CHARS;
const URL_STOP_CHARS = QUERY_HARD_STOP_CHARS + TAIL_GLUED_CHARS;

const TAIL_GLUED_RE = new RegExp(`[${TAIL_GLUED_CHARS}]`, "u");
const GLUED_NEXT_HTTP_RE = new RegExp(`[${TAIL_GLUED_CHARS}][^:/\\\\?=%&]*?(?=https?://)`, "iu");
const HTTP_SCHEME_GLOBAL_RE = /https?:\/\//gi;
const HTTP_SCHEME_START_RE = /^https?:\/\//i;
const GLUED_HTTP_BOUNDARY = new Set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/_-");

const YT_ID_RE = /^[A-Za-z0-9_-]{11}$/;
const YT_BILI_PREFIX_RE = /^BV1[0-9A-Za-z]{8}$/;
const SELF_READER_PATH_RE = /^(?:\/(?:(?:zh|en|es|ja|pt-br|zh-hant)\/?)?)?$/i;
const REDNOTE_SHORT_PATH_RE = /^\/o\/([A-Za-z0-9]{1,64})\/?$/;
const XHS_HOSTS = new Set(["xiaohongshu.com", "www.xiaohongshu.com", "m.xiaohongshu.com", "rednote.com", "www.rednote.com", "m.rednote.com"]);
const XHS_SHORT_HOSTS = new Set(["xhslink.com", "www.xhslink.com", "xhslink.cn", "www.xhslink.cn"]);
const XHS_NOTE_PATH_RE = /^\/(?:[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2}\/)?(?:explore|discovery\/item|user\/profile\/[0-9a-fA-F]{24})\/([0-9a-fA-F]{24})\/?$/;
const BILI_WRAPPER_HOSTS = new Set([
  "downsub.com", "www.downsub.com",
  "savesubs.com", "www.savesubs.com",
  "bilibilivideosdownloader.com", "www.bilibilivideosdownloader.com",
]);
const BILI_DYNAMIC_POST_PATH_RE = /^\/(?:[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2}\/)?(?:opus|dynamic|v\/opus|h5\/dynamic(?:\/detail)?)(?:\/[0-9]+)?(?:\/|$)/i;
const FILMOT_HOSTS = new Set(["filmot.com", "www.filmot.com"]);
const FILMOT_VIDEO_PATH_RE = /^\/(?:video|sidebyside)\/([A-Za-z0-9_-]{11})(?:\/[^\\]*)?$/;
const BARE_YT_ROOT_HOSTS = new Set(["youtube.com", "www.youtube.com", "m.youtube.com"]);
const BARE_YT_ROOT_ID_RE = /^\/([A-Za-z0-9_-]{11})\/?$/;

const REDIRECTOR_RULES = new Map([
  ["security.feishu.cn", [new Set(["/link/safety", "/link/safety/"]), ["target"]]],
  ["link.wtturl.cn", [null, ["target", "url", "pfurl", "u"]]],
  ["link.zhihu.com", [null, ["target", "url", "pfurl", "u"]]],
  ["link.csdn.net", [null, ["target", "url"]]],
  ["link.juejin.cn", [null, ["target", "url", "pfurl", "u"]]],
  ["link.jianshu.com", [null, ["t", "target", "url"]]],
  ["c.pc.qq.com", [null, ["pfurl", "url", "target", "u"]]],
  ["weixin110.qq.com", [null, ["url", "target", "pfurl", "u"]]],
  ["weibo.cn", [new Set(["/sinaurl", "/sinaurl/"]), ["u", "url", "target", "pfurl"]]],
  ["www.weibo.cn", [new Set(["/sinaurl", "/sinaurl/"]), ["u", "url", "target", "pfurl"]]],
  ["m.weibo.cn", [new Set(["/sinaurl", "/sinaurl/"]), ["u", "url", "target", "pfurl"]]],
  ["www.google.com", [new Set(["/url", "/url/"]), ["q", "url"]]],
  ["google.com", [new Set(["/url", "/url/"]), ["q", "url"]]],
  ["www.youtube.com", [new Set(["/redirect", "/redirect/"]), ["q"]]],
  ["youtube.com", [new Set(["/redirect", "/redirect/"]), ["q"]]],
  ["m.youtube.com", [new Set(["/redirect", "/redirect/"]), ["q"]]],
  ["l.facebook.com", [null, ["u"]]],
  ["lm.facebook.com", [null, ["u"]]],
  ["out.reddit.com", [null, ["url"]]],
  ["t.umblr.com", [null, ["z"]]],
  ["ref.gamer.com.tw", [null, ["url"]]],
]);

const APPLEPODCASTS_URL_BODY =
  `(?:podcasts|itunes)\\.apple\\.com(?:/[A-Za-z]{2})?/podcast/` +
  `(?:[^/${QUERY_HARD_STOP_CHARS}?#]+/)?id[1-9][0-9]{4,14}/?(?:(?=https?://)|(?![0-9A-Za-z_/%-]))` +
  `(?:[?#][^${QUERY_HARD_STOP_CHARS}]*)?`;
const APPLEPODCASTS_PATH_PREFIX_RE = new RegExp(
  `^(?:https?://|//)?(?:podcasts|itunes)\\.apple\\.com(?:/[A-Za-z]{2})?/podcast/` +
  `(?:[^/${QUERY_HARD_STOP_CHARS}?#]+/)?id[1-9][0-9]{4,14}/?(?![0-9A-Za-z_/%-])`,
  "iu"
);
const DOUYIN_MODAL_URL_BODY =
  `(?:(?:www|m)\\.)?(?:douyin\\.com|vidleaf\\.app|getvidleaf\\.com)/(?!(?:[a-z]{2}(?:-[A-Za-z]{2,4})?/)?(?:share/)?(?:video|note)(?:/|[?#]|$))` +
  `[^${QUERY_HARD_STOP_CHARS}?#]*` +
  `\\?(?:[^#${QUERY_HARD_STOP_CHARS}]*&)?modal_id=[0-9]{10,25}(?![0-9])` +
  `[^#${QUERY_HARD_STOP_CHARS}]*(?:#[^${QUERY_HARD_STOP_CHARS}]*)?`;

const EMBEDDED_HTTP_RE = new RegExp(
  `https?://(?:${APPLEPODCASTS_URL_BODY}|${DOUYIN_MODAL_URL_BODY}|[^${URL_STOP_CHARS}?#]*(?:[?#][^${QUERY_HARD_STOP_CHARS}]*)?)`,
  "giu"
);
const EMBEDDED_HTTP_SINGLE_RE = new RegExp(
  `^https?://(?:${APPLEPODCASTS_URL_BODY}|${DOUYIN_MODAL_URL_BODY}|[^${URL_STOP_CHARS}?#]*(?:[?#][^${QUERY_HARD_STOP_CHARS}]*)?)`,
  "iu"
);

const REDIRECTOR_HOST_BODY =
  `(?:security\\.feishu\\.cn|link\\.(?:wtturl\\.cn|zhihu\\.com|csdn\\.net|juejin\\.cn|jianshu\\.com)|` +
  `c\\.pc\\.qq\\.com|weixin110\\.qq\\.com|(?:www\\.|m\\.)?weibo\\.cn|(?:www\\.)?google\\.com|` +
  `lm?\\.facebook\\.com|out\\.reddit\\.com|t\\.umblr\\.com|ref\\.gamer\\.com\\.tw)`;
const BARE_STANDARD_HOST_BODY =
  `(?:(?:(?:www|m)\\.)?(?:vidleaf\\.app|getvidleaf\\.com)|` +
  `(?:(?:www|m|music)\\.)?youtube\\.com|(?:www\\.)?youtube-nocookie\\.com|(?:www\\.)?filmot\\.com|youtu\\.be|` +
  `(?:(?:www|m)\\.)?bilibili\\.com|(?:www\\.)?(?:bilibili\\.tv|biliintl\\.com)|b23\\.tv|bili\\.im|bili2233\\.cn|` +
  `(?:www\\.)?(?:downsub|savesubs|bilibilivideosdownloader)\\.com|` +
  `(?:(?:www|m|vm|vt)\\.)?tiktok\\.com|(?:(?:www|m|player)\\.)?vimeo\\.com|` +
  `(?:(?:v|www|m|jingxuan)\\.)?douyin\\.com|(?:www\\.)?iesdouyin\\.com|` +
  `(?:(?:www|m)\\.)?(?:xiaohongshu|rednote)\\.com|(?:www\\.)?xhslink\\.(?:com|cn)|(?:www\\.)?r\\.rednote\\.com|` +
  `(?:(?:www|m|web|mbasic)\\.)?facebook\\.com|(?:(?:www|m)\\.)?fb\\.com|fb\\.watch|` +
  `(?:(?:www|m|mobile)\\.)?(?:x|twitter)\\.com|t\\.co|` +
  `(?:(?:www|m)\\.)?xiaoyuzhoufm\\.com|(?:(?:www|m|mobile)\\.)?ximalaya\\.com|(?:www\\.)?xima\\.tv|` +
  `(?:podcasts|itunes)\\.apple\\.com|(?:(?:www|m)\\.)?(?:toutiao|ixigua)\\.com|v\\.ixigua\\.com|` +
  `(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)*(?:cctv\\.(?:com|cn)|cntv\\.cn)|` +
  `(?:feeds|rss|feed)\\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+|` +
  `(?:www\\.)?(?:anchor\\.fm|omnycontent\\.com|audioboom\\.com|pinecast\\.com|spreaker\\.com)|` +
  `api\\.substack\\.com|podcasts\\.files\\.bbci\\.co\\.uk|${REDIRECTOR_HOST_BODY})`;

const WWW_M_HOSTS =
  `(?:(?:bilibili|youtube|douyin|xiaohongshu|rednote|facebook|vimeo|tiktok|` +
  `xiaoyuzhoufm|ximalaya|toutiao|ixigua|x|twitter)\\.com|vidleaf\\.app|getvidleaf\\.com)`;
const WWW_CAPABLE_HOSTS =
  `(?:(?:bilibili|youtube|filmot|downsub|savesubs|bilibilivideosdownloader|douyin|xiaohongshu|rednote|facebook|vimeo|tiktok|` +
  `xiaoyuzhoufm|ximalaya|toutiao|ixigua|x|twitter)\\.com|` +
  `vidleaf\\.app|getvidleaf\\.com|r\\.rednote\\.com|youtube-nocookie\\.com|bilibili\\.tv|biliintl\\.com|iesdouyin\\.com|` +
  `xhslink\\.(?:com|cn)|xima\\.tv|anchor\\.fm|omnycontent\\.com|audioboom\\.com|pinecast\\.com|spreaker\\.com)`;
const SPACED_WWW_TOKEN = `w(?:[ \\t]*w){0,3}`;
const SPACED_THREE_W = `w(?:[ \\t]*w){2}`;
const REPAIRABLE_HOST_PREFIX =
  `(?:(?:${SPACED_WWW_TOKEN}[ \\t]*\\.(?:[ \\t]+|/|\\.)?|${SPACED_THREE_W}(?:[ \\t]+|/)?|\\.)${WWW_CAPABLE_HOSTS}` +
  `|m[ \\t]*\\.(?:[ \\t]+|/)?${WWW_M_HOSTS}` +
  `|mobile[ \\t]*\\.[ \\t]*(?:x|twitter|ximalaya)\\.com|player[ \\t]*\\.[ \\t]*vimeo\\.com|(?:vm|vt)[ \\t]*\\.[ \\t]*tiktok\\.com|` +
  `(?:podcasts|itunes)[ \\t]*\\.[ \\t]*apple\\.com|v[ \\t]*\\.[ \\t]*(?:douyin|ixigua)\\.com|jingxuan[ \\t]*\\.[ \\t]*douyin\\.com|` +
  `music[ \\t]*\\.[ \\t]*youtube\\.com|api[ \\t]*\\.[ \\t]*substack\\.com|` +
  `${BARE_STANDARD_HOST_BODY})`;
const EXACT_REPAIRABLE_HOST_RE = new RegExp(
  `^(?:(?:w{1,4}\\.)?${WWW_CAPABLE_HOSTS}` +
  `|m\\.${WWW_M_HOSTS}` +
  `|(?:web|mbasic)\\.facebook\\.com|(?:www\\.|m\\.)?fb\\.com|mobile\\.(?:x|twitter|ximalaya)\\.com` +
  `|player\\.vimeo\\.com|(?:vm|vt)\\.tiktok\\.com|(?:podcasts|itunes)\\.apple\\.com` +
  `|v\\.(?:douyin|ixigua)\\.com|jingxuan\\.douyin\\.com|music\\.youtube\\.com` +
  `|youtu\\.be|b23\\.tv|bili\\.im|bili2233\\.cn|fb\\.watch|t\\.co|api\\.substack\\.com|podcasts\\.files\\.bbci\\.co\\.uk` +
  `|(?:(?:www|tv|app|v|m|news|sports|english)\\.)?(?:cctv\\.(?:com|cn)|cntv\\.cn)` +
  `|(?:feeds|rss|feed)\\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+` +
  `|${REDIRECTOR_HOST_BODY})$`,
  "i"
);
const SPACED_EXPLICIT_HOST_RE = /(?<![A-Za-z0-9@:/\\?=#%.\-])(https?:\/\/|\/\/)([A-Za-z0-9.-]+(?:[ \t]+[A-Za-z0-9.-]+){1,8})(?=[/?#])/gi;
const HTTP_ONLY_TYPO_SCHEMES = new Set(["http", "ttp", "tp", "p", "htp", "hhttp", "hhtp", "htpp", "httpp"]);
const DAMAGED_SCHEME_PREFIX =
  `(?:(https|ttps|tps|htps|htts|hhttps|hhtps|htpps|httpps|httpss|httsp|http|ttp|htp|hhttp|hhtp|htpp|httpp)` +
  `(?:[ \\t]*[:\uff1a][ \\t]*[/\uff0f]{1,3}(?:[ \\t]+[/\uff0f]{2})?[ \\t]*|[ \\t]*[/\uff0f]{2,3}[ \\t]*|[:\uff1a][ \\t]*)|` +
  `(ps|s|tp|p)(?:[:\uff1a][ \\t]*[/\uff0f]{1,3}[ \\t]*|[/\uff0f]{2}[ \\t]*)|` +
  `[:\uff1a][ \\t]*[/\uff0f]{1,3}[ \\t]*)`;
const REPAIR_SCHEME_RE = new RegExp(
  `(?<![A-Za-z0-9@:/\\\\?=#%.\\-])${DAMAGED_SCHEME_PREFIX}(?=(?:${REPAIRABLE_HOST_PREFIX}|${REDIRECTOR_HOST_BODY})(?:[/?#]|$))`,
  "giu"
);
const REPAIR_LEADING_SLASH_RE = new RegExp(
  `(?<![A-Za-z0-9@:/\\\\?=#%.\uff1a\uff0f\\-])[/\uff0f]{1,2}(?=${REPAIRABLE_HOST_PREFIX}(?:[/?#]|$))`,
  "giu"
);
const REPAIR_GLUED_HTTP_WWW_RE = new RegExp(
  `(?<![A-Za-z0-9@:/\\\\?=#%.\\-])(https?)(?=${SPACED_THREE_W}[ \\t]*\\.${WWW_CAPABLE_HOSTS}(?:[/?#]|$))`,
  "gi"
);
const REPAIR_WWW_PREFIX_RE = new RegExp(
  `(?<![A-Za-z0-9@:/\\\\?=#%.\\-])(https?://|//)?(?:${SPACED_WWW_TOKEN}[ \\t]*\\.(?:[ \\t]+|/|\\.)?|${SPACED_THREE_W}(?:[ \\t]+|/)?|\\.)(?=${WWW_CAPABLE_HOSTS}(?:[/?#]|$))`,
  "gi"
);
const REPAIR_SUBDOMAIN_SEP_RE = new RegExp(
  `(?<![A-Za-z0-9@:/\\\\?=#%.\\-])((?:https?://|//)?(?:` +
  `m(?=[ \\t]*\\.(?:[ \\t]+|/)?${WWW_M_HOSTS}(?:[/?#]|$))|` +
  `mobile(?=[ \\t]*\\.[ \\t]*(?:x|twitter|ximalaya)\\.com(?:[/?#]|$))|` +
  `player(?=[ \\t]*\\.[ \\t]*vimeo\\.com(?:[/?#]|$))|` +
  `(?:vm|vt)(?=[ \\t]*\\.[ \\t]*tiktok\\.com(?:[/?#]|$))|` +
  `(?:podcasts|itunes)(?=[ \\t]*\\.[ \\t]*apple\\.com(?:[/?#]|$))|` +
  `v(?=[ \\t]*\\.[ \\t]*(?:douyin|ixigua)\\.com(?:[/?#]|$))|` +
  `r(?=[ \\t]*\\.[ \\t]*rednote\\.com(?:[/?#]|$))|` +
  `jingxuan(?=[ \\t]*\\.[ \\t]*douyin\\.com(?:[/?#]|$))|` +
  `music(?=[ \\t]*\\.[ \\t]*youtube\\.com(?:[/?#]|$))|` +
  `api(?=[ \\t]*\\.[ \\t]*substack\\.com(?:[/?#]|$))))[ \\t]*\\.(?:[ \\t]+|/)?`,
  "gi"
);
const GLUED_BV_BEFORE_HTTP_RE = /(?<![0-9A-Za-z_:/.-])(BV1[0-9A-Za-z]{9})(?=[Hh][Tt][Tt][Pp][Ss]?:\/\/)/g;
const GLUED_TITLE_RE = /^(?=[^:/\\?#@=%\r\n]*[【\u3400-\u9fff \t])[^:/\\?#@=%\r\n]*?[A-Za-z0-9](?=https?:\/\/)/gim;
const CLIPPED_HTTP_INLINE_RE = new RegExp(
  `(?<![A-Za-z0-9@:/\\\\?=#%&.\\-])(://|ttps://|tps://|ttp://)(?=[A-Za-z0-9])([^${QUERY_HARD_STOP_CHARS}]+)`,
  "giu"
);
const BARE_HOST_URL_RE = new RegExp(
  `(?<![A-Za-z0-9@:/\\\\?=#%.\\-])(?://)?(` +
  `${APPLEPODCASTS_URL_BODY}|${DOUYIN_MODAL_URL_BODY}|` +
  `${BARE_STANDARD_HOST_BODY}/[^${URL_STOP_CHARS}?#]*(?:[?#][^${QUERY_HARD_STOP_CHARS}]*)?)`,
  "giu"
);

const BILI_DEEP_RE = new RegExp(
  `bilibili://video/(BV1[0-9A-Za-z]{9}|av[1-9][0-9]{0,19}|[1-9][0-9]{0,19})(?![0-9A-Za-z])(?:[/?#]([^${QUERY_HARD_STOP_CHARS}]*))?`,
  "iu"
);
const BILI_BANGUMI_DEEP_RE = /bilibili:\/\/bangumi\/season\/(ep[1-9][0-9]{0,19})(?![0-9A-Za-z])/i;
const BILIINTL_DEEP_RE = /biliintl:\/\/video\/([1-9][0-9]{0,19})(?![0-9A-Za-z])/i;
const BV_RE = /(?<![A-Za-z0-9])(BV1[0-9A-Za-z]{9})(?:(?:\/p=|[?&]p=)([1-9][0-9]{0,3}))?(?![A-Za-z0-9])/;
const AV_RE = /(?<![A-Za-z0-9])av([1-9][0-9]{0,19})(?:(?:\/p=|[?&]p=)([1-9][0-9]{0,3}))?(?![0-9])/i;

const TIKTOK_HOSTS = new Set(["tiktok.com", "www.tiktok.com", "m.tiktok.com"]);
const TIKTOK_SHORT_HOSTS = new Set(["vm.tiktok.com", "vt.tiktok.com"]);
const TIKTOK_PROMO_PATH_RE = /^\/(?:tiktoklite|download)\/?$/i;
const TIKTOK_PHOTO_PATH_RE = /^\/(?:@(?:[A-Za-z0-9._-]{1,64})?\/)?photo\/[1-9][0-9]{0,24}\/?$/;
const TIKTOK_LIVE_PATH_RE = /^\/(?:@[A-Za-z0-9._-]{1,64}\/live|share\/live\/[1-9][0-9]{0,24}|live)(?:\/|$)/;
const TIKTOK_MUSIC_PATH_RE = /^\/music(?:\/|$)/;
const TIKTOK_VIDEO_PATH_RE = /^(?:\/@(?:[A-Za-z0-9._-]{1,64})?\/video\/[1-9][0-9]{0,24}|\/(?:share\/)?video\/[1-9][0-9]{0,24}|\/(?:embed(?:\/v2)?|player\/v1)\/[1-9][0-9]{0,24}|\/v\/[1-9][0-9]{0,24}(?:\.html)?|\/t\/[A-Za-z0-9_-]{1,64})\/?$/;

const X_HOSTS = new Set([
  "x.com", "www.x.com", "m.x.com", "mobile.x.com",
  "twitter.com", "www.twitter.com", "m.twitter.com", "mobile.twitter.com",
]);
const X_RESERVED_HANDLES = new Set([
  "home", "explore", "search", "notifications", "messages", "settings",
  "compose", "hashtag", "tos", "privacy", "intent", "share", "safety",
  "login", "logout", "signup", "account", "admin", "api", "public-assets", "static",
]);
const X_STATUS_RE = /^\/(?:i(?:\/web)?\/status(?:es)?|statuses|([A-Za-z0-9_]{1,15})\/status(?:es)?)\/([1-9][0-9]{0,19})(?:(\/mediaViewer)|\/(video|photo)\/([^/]*))?\/?$/;
const X_LIVE_OR_SPACE_RE = /^\/i\/(?:broadcasts|spaces|events)\/[A-Za-z0-9_-]{1,64}\/?$/;

const XIAOYUZHOU_HOSTS = new Set(["xiaoyuzhoufm.com", "www.xiaoyuzhoufm.com", "m.xiaoyuzhoufm.com"]);
const XIMALAYA_HOSTS = new Set(["ximalaya.com", "www.ximalaya.com", "m.ximalaya.com", "mobile.ximalaya.com"]);
const XIMALAYA_SHORT_HOSTS = new Set(["xima.tv", "www.xima.tv"]);
const XIMALAYA_RESERVED_SLUGS = new Set([
  "sound", "album", "albums", "zhubo", "selfshare", "gatekeeper", "channel", "revision",
  "m-revision", "page", "common", "jt", "mobile", "mobile-playpage", "v1", "v2", "v3",
  "tracks", "download", "search", "live", "ting", "my", "discovery", "explore",
]);
const APPLEPODCASTS_HOSTS = new Set(["podcasts.apple.com", "itunes.apple.com"]);
const TOUTIAO_HOSTS = new Set(["toutiao.com", "www.toutiao.com", "m.toutiao.com"]);
const IXIGUA_HOSTS = new Set(["ixigua.com", "www.ixigua.com", "m.ixigua.com"]);
const CCTV_HOST_RE = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*(?:cctv\.(?:com|cn)|cntv\.cn)$/;
const CCTV_VID_KEY_RE = /^(?:VIDE[A-Za-z0-9]{10,40}|guid_[0-9a-f]{32}|arti(?:cntv|cctvcn)?_[a-z0-9]{1,24}_\d{8}_ARTI[A-Za-z0-9]{10,40})$/;

const PODCASTRSS_EXCLUDED_DOMAINS = [
  "vidleaf.app", "getvidleaf.com", "youtube.com", "youtu.be", "youtube-nocookie.com",
  "bilibili.com", "bilibili.tv", "biliintl.com", "b23.tv", "bili.im", "bili2233.cn",
  "douyin.com", "iesdouyin.com", "xiaohongshu.com", "rednote.com", "r.rednote.com", "xhslink.com", "xhslink.cn",
  "facebook.com", "fb.watch", "fb.com", "vimeo.com", "tiktok.com", "x.com", "twitter.com", "t.co",
  "xiaoyuzhoufm.com", "xima.tv", "podcasts.apple.com", "itunes.apple.com",
  "toutiao.com", "ixigua.com", "cctv.com", "cctv.cn", "cntv.cn",
  "downsub.com", "savesubs.com", "bilibilivideosdownloader.com", "filmot.com",
];
const PODCASTRSS_CLOUD_DRIVE_HOSTS = new Set([
  "pan.quark.cn", "pan.baidu.com", "alipan.com", "www.alipan.com",
  "aliyundrive.com", "www.aliyundrive.com", "drive.google.com",
  "idriveshare.com", "www.idriveshare.com", "1drv.ms", "onedrive.live.com",
  "dropbox.com", "www.dropbox.com", "mega.nz", "123pan.com", "www.123pan.com",
  "weiyun.com", "share.weiyun.com", "115.com", "www.115.com",
]);
const PODCASTRSS_CLOUD_DRIVE_SUFFIXES = [".alipan.com", ".aliyundrive.com", ".idriveshare.com", ".123pan.com", ".weiyun.com", ".115.com"];
const PODCASTRSS_KNOWN_HOST_PATHS = [
  [new Set(["anchor.fm", "www.anchor.fm"]), /^\/s\/[^/]+\/podcast\/rss\/?$/i],
  [new Set(["omnycontent.com", "www.omnycontent.com"]), /^\/d\/playlist\/.+/i],
  [new Set(["audioboom.com", "www.audioboom.com"]), /^\/channels\/.+/i],
  [new Set(["ximalaya.com", "www.ximalaya.com"]), /^\/album\/\d+\.xml$/i],
  [new Set(["api.substack.com"]), /^\/feed\/podcast(?:\/.*)?$/i],
  [new Set(["pinecast.com", "www.pinecast.com"]), /^\/feed\/.+/i],
  [new Set(["spreaker.com", "www.spreaker.com"]), /^\/show\/[^/]+\/episodes\/feed\/?$/i],
  [new Set(["podcasts.files.bbci.co.uk"]), /^\/.+/i],
];

function trimGluedQueryTail(query) {
  if (!query || !TAIL_GLUED_RE.test(query)) return query;
  const parts = query.split("&");
  let idx = parts.length - 1;
  while (idx > 0 && !parts[idx].includes("=")) idx -= 1;
  const seg = parts[idx];
  const m = TAIL_GLUED_RE.exec(seg);
  if (m && !(m.index > 0 && seg[m.index - 1] === "=")) {
    return [...parts.slice(0, idx), seg.slice(0, m.index)].join("&");
  }
  for (let j = idx + 1; j < parts.length; j += 1) {
    const mj = TAIL_GLUED_RE.exec(parts[j]);
    if (mj) {
      const tail = mj.index > 0 ? [parts[j].slice(0, mj.index)] : [];
      return [...parts.slice(0, j), ...tail].join("&");
    }
  }
  return query;
}

const SHORT_LINK_SPACE_TAIL_RE = new RegExp(
  `^((?:https?://|//)?(?:` +
  `(?:(?:vt|vm)\\.tiktok\\.com|v\\.douyin\\.com|fb\\.watch|(?:www\\.)?xima\\.tv|v\\.ixigua\\.com)/[A-Za-z0-9_-]{1,64}` +
  `|(?:b23\\.tv|bili2233\\.cn|bili\\.im)/[A-Za-z0-9]{1,64}` +
  `|t\\.co/[A-Za-z0-9]{1,32}` +
  `|(?:www\\.)?xhslink\\.(?:com|cn)/(?:[A-Za-z]/)?[A-Za-z0-9]{1,64}` +
  `|(?:(?:www\\.)?r\\.rednote\\.com|www\\.rednote\\.com)/o/[A-Za-z0-9]{1,64}` +
  `))/?(?:%20|%c2%a0|%e3%80%80|%09|%0a|%0d|\\u00a0|\\u3000)(.*)$`,
  "is"
);

function trimShortLinkSpaceTail(raw) {
  if (!raw || (!raw.includes("%") && !raw.includes("\u00a0") && !raw.includes("\u3000"))) return raw;
  const m = SHORT_LINK_SPACE_TAIL_RE.exec(raw);
  if (m && !m[2].includes("://") && !/https?%3a%2f%2f/i.test(m[2])) return m[1];
  return raw;
}

function trimGluedUrlTail(raw) {
  if (!raw) return "";
  raw = trimShortLinkSpaceTail(raw);
  if (!TAIL_GLUED_RE.test(raw)) return raw.replace(TRAILING_PUNCT_RE, "");
  const pm = APPLEPODCASTS_PATH_PREFIX_RE.exec(raw);
  const pathSafeStart = pm ? pm[0].length : 0;
  const hashIdx = raw.indexOf("#");
  if (hashIdx >= 0) {
    const beforeHash = raw.slice(0, hashIdx);
    const frag = raw.slice(hashIdx + 1);
    let beforeTrimmed = beforeHash;
    let beforeWasTrimmed = false;
    const qIdx = beforeHash.indexOf("?");
    if (qIdx >= 0) {
      const rawQ = beforeHash.slice(qIdx + 1);
      const trimmedQ = trimGluedQueryTail(rawQ);
      if (trimmedQ !== rawQ) beforeWasTrimmed = true;
      const cleanQ = trimmedQ.replace(TRAILING_PUNCT_RE, "");
      beforeTrimmed = cleanQ ? `${beforeHash.slice(0, qIdx)}?${cleanQ}` : beforeHash.slice(0, qIdx);
    } else {
      const sub = beforeHash.slice(Math.min(pathSafeStart, beforeHash.length));
      const mb = TAIL_GLUED_RE.exec(sub);
      if (mb) {
        beforeWasTrimmed = true;
        beforeTrimmed = beforeHash.slice(0, Math.min(pathSafeStart, beforeHash.length) + mb.index);
      }
    }
    if (beforeWasTrimmed && !frag.startsWith("/v/") && !/^(?:t=\d|vidleaf_ep=[0-9a-f]{16}$)/i.test(frag)) {
      return beforeTrimmed.replace(TRAILING_PUNCT_RE, "");
    }
    const mf = TAIL_GLUED_RE.exec(frag);
    const trimmedFrag = (mf ? frag.slice(0, mf.index) : frag).replace(TRAILING_PUNCT_RE, "");
    return trimmedFrag ? `${beforeTrimmed}#${trimmedFrag}` : beforeTrimmed.replace(TRAILING_PUNCT_RE, "");
  }
  const qIdx = raw.indexOf("?");
  if (qIdx < 0) {
    const sub = raw.slice(Math.min(pathSafeStart, raw.length));
    const m = TAIL_GLUED_RE.exec(sub);
    const cut = m ? raw.slice(0, Math.min(pathSafeStart, raw.length) + m.index) : raw;
    return cut.replace(TRAILING_PUNCT_RE, "");
  }
  const beforeQ = raw.slice(0, qIdx);
  const query = trimGluedQueryTail(raw.slice(qIdx + 1)).replace(TRAILING_PUNCT_RE, "");
  return query ? `${beforeQ}?${query}` : beforeQ.replace(TRAILING_PUNCT_RE, "");
}

function validYtId(vid) {
  return Boolean(vid && YT_ID_RE.test(vid) && !YT_BILI_PREFIX_RE.test(vid));
}

function isBareYoutubeRootId(seg) {
  return validYtId(seg) && /[A-Z0-9_-]/.test(seg);
}

function filmotYoutubeId(rawPath) {
  if (!rawPath || /(?:^|\/)\.\.(?:\/|$)/.test(rawPath)) return "";
  const m = FILMOT_VIDEO_PATH_RE.exec(rawPath);
  return m && validYtId(m[1]) ? m[1] : "";
}

function parseRawHttpParts(rawUrl) {
  const m = /^(https?):\/\/([^/?#]+)([^?#]*)/i.exec(rawUrl || "");
  if (!m) return null;
  return { scheme: m[1].toLowerCase(), authority: m[2], rawPath: m[3] || "" };
}

function douyinShareVideoId(rawParts) {
  if (!rawParts || (rawParts.scheme !== "http" && rawParts.scheme !== "https") || rawParts.rawPath.includes(";")) {
    return "";
  }
  const host = rawParts.authority.toLowerCase();
  let m = null;
  if (host === "jingxuan.douyin.com") {
    m = /^\/m\/video\/([0-9]{10,25})\/?$/.exec(rawParts.rawPath);
  } else if (host === "iesdouyin.com" || host === "www.iesdouyin.com") {
    m = /^\/xg\/video\/([1-9][0-9]{9,24})\/?$/.exec(rawParts.rawPath);
  }
  return m ? m[1] : "";
}

function splitGluedHttpUrls(candidate) {
  if (!HTTP_SCHEME_START_RE.test(candidate)) return [candidate];
  const cuts = [];
  for (const m of candidate.matchAll(HTTP_SCHEME_GLOBAL_RE)) {
    if (m.index > 0 && GLUED_HTTP_BOUNDARY.has(candidate[m.index - 1])) {
      cuts.push(m.index);
    }
  }
  if (!cuts.length) return [candidate];
  const pieces = [];
  let start = 0;
  for (const cut of cuts) {
    pieces.push(candidate.slice(start, cut));
    start = cut;
  }
  pieces.push(candidate.slice(start));
  return pieces;
}

function scanHttpUrls(text) {
  const rawChunks = [];
  for (const match of text.matchAll(EMBEDDED_HTTP_RE)) {
    let chunk = match[0];
    while (true) {
      const qPos = chunk.indexOf("?");
      const hPos = chunk.indexOf("#");
      if (qPos === -1 && hPos === -1) {
        rawChunks.push(chunk);
        break;
      }
      const tailPos = qPos === -1 ? hPos : (hPos === -1 ? qPos : Math.min(qPos, hPos));
      const sub = chunk.slice(tailPos);
      const mn = GLUED_NEXT_HTTP_RE.exec(sub);
      if (!mn) {
        rawChunks.push(chunk);
        break;
      }
      const splitAt = tailPos + mn.index + mn[0].length;
      rawChunks.push(chunk.slice(0, splitAt));
      const rm = EMBEDDED_HTTP_SINGLE_RE.exec(chunk.slice(splitAt));
      if (!rm) break;
      chunk = rm[0];
    }
  }
  const out = [];
  for (const item of rawChunks) {
    for (const piece of splitGluedHttpUrls(item)) {
      const trimmed = trimGluedUrlTail(piece);
      if (trimmed) out.push(trimmed);
    }
  }
  return out;
}

function parseValidPart(rawP) {
  if (!rawP || !/^[1-9][0-9]{0,3}$/.test(rawP)) return null;
  const n = Number(rawP);
  return n >= 1 && n <= 1000 ? n : null;
}

function extractH5AwakenPart(queryStr) {
  const params = new URLSearchParams(queryStr);
  const vals = params.getAll("h5awaken").filter(Boolean);
  if (vals.length !== 1) return null;
  let raw = vals[0].trim();
  if (raw.includes("%")) {
    try { raw = decodeURIComponent(raw).trim(); } catch { return null; }
  }
  let b64 = raw.replace(/ /g, "+").replace(/-/g, "+").replace(/_/g, "/");
  if (!b64 || b64.length % 4 === 1 || !/^[A-Za-z0-9+/]+={0,2}$/.test(b64)) return null;
  b64 += "=".repeat((4 - (b64.length % 4)) % 4);
  let decoded = "";
  try { decoded = Buffer.from(b64, "base64").toString("utf8").trim(); } catch { return null; }
  let openUrl = "";
  if (decoded.startsWith("{")) {
    try {
      const obj = JSON.parse(decoded);
      if (obj && typeof obj.open_app_url === "string") openUrl = obj.open_app_url.trim();
    } catch { return null; }
  } else {
    const inner = new URLSearchParams(decoded.replace(/^\?/, ""));
    const openVals = inner.getAll("open_app_url").map((v) => v.trim()).filter(Boolean);
    if (openVals.length === 1) openUrl = openVals[0];
  }
  if (/^https?%3a/i.test(openUrl)) {
    try { openUrl = decodeURIComponent(openUrl).trim(); } catch { return null; }
  }
  if (!openUrl) return null;
  try {
    const u = new URL(openUrl);
    const pVals = u.searchParams.getAll("p");
    return pVals.length === 1 ? parseValidPart(pVals[0]) : null;
  } catch { return null; }
}

function resolveBiliDeepLink(rawId, tail) {
  const lower = rawId.toLowerCase();
  const vid = lower.startsWith("bv") ? `BV${rawId.slice(2)}` : (lower.startsWith("av") ? `av${rawId.slice(2)}` : `av${rawId}`);
  const rawQ = tail ? tail.split("#", 1)[0].replace(/^[/?]+/, "") : "";
  const queryStr = trimGluedQueryTail(rawQ).replace(TRAILING_PUNCT_RE, "");
  const params = new URLSearchParams(queryStr);
  const pVals = params.getAll("p").map((v) => v.trim()).filter(Boolean);
  const part = pVals.length === 1 ? parseValidPart(pVals[0]) : extractH5AwakenPart(queryStr);
  const out = [];
  if (part && part > 1) out.push(`p=${part}`);
  const tVal = (params.get("t") || "").trim();
  const spVal = (params.get("start_progress") || "").trim();
  if (/^[0-9]+$/.test(tVal) && Number(tVal) > 0) out.push(`t=${tVal}`);
  else if (/^[0-9]+$/.test(spVal) && Number(spVal) >= 1000) out.push(`t=${Math.floor(Number(spVal) / 1000)}`);
  return `https://www.bilibili.com/video/${vid}${out.length ? `?${out.join("&")}` : ""}`;
}

export function isTiktokAppPromoUrl(raw) {
  if (typeof raw !== "string" || !raw || raw.length > 2048 || /[\s\x00-\x1f\x7f\\]/.test(raw)) return false;
  const cand = raw.includes("://") ? raw : (raw.startsWith("//") ? `https:${raw}` : `https://${raw}`);
  const rawParts = parseRawHttpParts(cand);
  if (!rawParts || /[:@\\]/.test(rawParts.authority)) return false;
  let u;
  try { u = new URL(cand); } catch { return false; }
  const host = u.hostname.toLowerCase();
  if ((u.protocol !== "http:" && u.protocol !== "https:") || !TIKTOK_HOSTS.has(host) || u.username || u.password || u.port || u.host.includes(":")) {
    return false;
  }
  return TIKTOK_PROMO_PATH_RE.test(rawParts.rawPath);
}

function parseXPath(path) {
  const p = path || "";
  if (X_LIVE_OR_SPACE_RE.test(p)) return ["live_or_space", "", "", 1, false];
  const m = X_STATUS_RE.exec(p);
  if (!m) return ["not_video", "", "", 1, false];
  const handle = m[1] || "";
  const twid = m[2];
  const mediaViewer = Boolean(m[3]);
  const mediaKind = m[4] || "";
  const idxRaw = m[5] || "";
  if (handle && (handle.toLowerCase() === "i" || X_RESERVED_HANDLES.has(handle.toLowerCase()))) {
    return ["not_video", "", "", 1, false];
  }
  if (mediaKind === "photo") return ["photo", handle, twid, 1, false];
  if (mediaKind === "video") {
    if (!/^[1-4]$/.test(idxRaw)) return ["invalid_part", handle, twid, 1, false];
    return ["video", handle, twid, Number(idxRaw), false];
  }
  return ["video", handle, twid, 1, mediaViewer];
}

function cctvVideoUrl(vid) {
  if (typeof vid !== "string" || !CCTV_VID_KEY_RE.test(vid)) return "";
  if (vid.startsWith("VIDE")) return `https://tv.cctv.com/v/v1/${vid}.html`;
  if (vid.startsWith("guid_")) return `https://app.cctv.com/special/m/livevod/index.html?guid=${vid.slice(5)}`;
  const m = /^(arti|articctvcn|articntv)_([a-z0-9]{1,24})_(\d{4})(\d{2})(\d{2})_(ARTI[A-Za-z0-9]{10,40})$/.exec(vid);
  if (m) {
    const dom = m[1] === "arti" ? "cctv.com" : (m[1] === "articctvcn" ? "cctv.cn" : "cntv.cn");
    return `https://${m[2]}.${dom}/${m[3]}/${m[4]}/${m[5]}/${m[6]}.shtml`;
  }
  return "";
}

function parseStrictBiliQueryPart(queryStr) {
  if (!queryStr) return [false, 1];
  const params = new URLSearchParams(queryStr);
  const vals = params.getAll("p").map((v) => v.trim());
  if (!vals.length) return [false, 1];
  const set = new Set();
  for (const val of vals) {
    const part = parseValidPart(val);
    if (part === null) return null;
    set.add(part);
  }
  return set.size === 1 ? [true, [...set][0]] : null;
}

function isRedirectorEndpoint(host, pathname) {
  const rule = REDIRECTOR_RULES.get(host);
  if (!rule) return false;
  return rule[0] === null || rule[0].has(pathname);
}

function unwrapRedirectUrl(rawUrl) {
  if (typeof rawUrl !== "string" || !rawUrl || rawUrl.length > 2048 || !/^https?:\/\//i.test(rawUrl)) return null;
  if (/[\s\x00-\x1f\x7f\\]/.test(rawUrl)) return null;
  const outerRaw = parseRawHttpParts(rawUrl);
  if (!outerRaw || /[:@\\]/.test(outerRaw.authority)) return null;
  let u;
  try { u = new URL(rawUrl); } catch { return null; }
  if (u.username || u.password || u.port || u.host.includes(":")) return null;
  const host = u.hostname.toLowerCase();
  const rule = REDIRECTOR_RULES.get(host);
  if (!rule) return null;
  const [allowedPaths, paramNames] = rule;
  if (allowedPaths !== null && !allowedPaths.has(u.pathname)) return null;
  const matched = [];
  for (const name of paramNames) {
    const vals = u.searchParams.getAll(name);
    if (vals.length) matched.push(...vals);
  }
  if (matched.length !== 1 || !matched[0].trim()) return null;
  let inner = matched[0].trim();
  if (/^https?%3a/i.test(inner)) {
    try { inner = decodeURIComponent(inner).trim(); } catch { return null; }
  }
  if (inner.startsWith("//")) inner = `https:${inner}`;
  inner = trimGluedUrlTail(inner);
  if (!inner || inner.length > 2048 || !/^https?:\/\//i.test(inner) || /[\s\x00-\x1f\x7f\\]/.test(inner)) return null;
  const innerRaw = parseRawHttpParts(inner);
  if (!innerRaw || /[:@\\]/.test(innerRaw.authority)) return null;
  let iu;
  try { iu = new URL(inner); } catch { return null; }
  const ihost = iu.hostname.toLowerCase();
  if (!ihost || iu.username || iu.password || iu.port || iu.host.includes(":")) return null;
  if (SELF_HOSTS.has(ihost) || isRedirectorEndpoint(ihost, iu.pathname)) return null;
  return detectPlatformDirect(inner, false) !== "unknown" ? inner : null;
}

function unwrapBiliWrapperUrl(u, rawParts = null) {
  const host = u.hostname.toLowerCase();
  const path = rawParts ? rawParts.rawPath : (u.pathname || "");
  if (
    (u.protocol !== "http:" && u.protocol !== "https:") ||
    !BILI_WRAPPER_HOSTS.has(host) ||
    u.username ||
    u.password ||
    u.port ||
    u.host.includes(":") ||
    (rawParts && /[:@\\]/.test(rawParts.authority)) ||
    path.includes(";") ||
    path.split("/").includes("..")
  ) {
    return null;
  }
  const outerP = parseStrictBiliQueryPart(u.search ? u.search.slice(1) : "");
  if (!u.searchParams.has("url")) {
    const wm = /^\/(?:video\/)?(BV1[0-9A-Za-z]{9})\/?$/.exec(path);
    if (!wm || !outerP) return null;
    const page = outerP[1];
    return `https://www.bilibili.com/video/${wm[1]}${page > 1 ? `?p=${page}` : ""}`;
  }
  const urlVals = u.searchParams.getAll("url");
  if (urlVals.length !== 1 || !(urlVals[0] || "").trim()) return null;
  let val = urlVals[0].trim();
  if (/^(?:https?|javascript|data|vbscript)%3a/i.test(val)) {
    try { val = decodeURIComponent(val).trim(); } catch { return null; }
  }
  if (val.length > 2048 || /[\s\x00-\x1f\x7f\\]/.test(val)) return null;
  if (/^BV1[0-9A-Za-z]{9}$/.test(val)) {
    if (!outerP) return null;
    const page = outerP[1];
    return `https://www.bilibili.com/video/${val}${page > 1 ? `?p=${page}` : ""}`;
  }
  if (/^https?:\/\//i.test(val)) {
    const innerRaw = parseRawHttpParts(val);
    if (!innerRaw || /[:@\\]/.test(innerRaw.authority)) return null;
    let inner;
    try { inner = new URL(val); } catch { return null; }
    const innerHost = inner.hostname.toLowerCase();
    const innerPath = innerRaw.rawPath || "";
    if (
      (inner.protocol !== "http:" && inner.protocol !== "https:") ||
      !["bilibili.com", "www.bilibili.com", "m.bilibili.com"].includes(innerHost) ||
      inner.username ||
      inner.password ||
      inner.port ||
      inner.host.includes(":") ||
      innerPath.includes(";") ||
      innerPath.split("/").includes("..")
    ) {
      return null;
    }
    const bm = /^\/(?:[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2}\/)?(?:video\/)?(BV1[0-9A-Za-z]{9})(?:\/p=([^/]*))?\/?$/.exec(innerPath);
    if (!bm) return null;
    const innerP = parseStrictBiliQueryPart(inner.search ? inner.search.slice(1) : "");
    if (!innerP || !outerP) return null;
    let [hasInnerP, page] = innerP;
    if (bm[2] !== undefined) {
      const pathP = parseValidPart(bm[2]);
      if (pathP === null || (hasInnerP && page !== pathP)) return null;
      page = pathP;
      hasInnerP = true;
    }
    if (outerP[0]) {
      if (hasInnerP && outerP[1] !== page) return null;
      page = outerP[1];
    }
    return `https://www.bilibili.com/video/${bm[1]}${page > 1 ? `?p=${page}` : ""}`;
  }
  return null;
}

function parseXimalayaUrl(u, rawParts = null, depth = 0) {
  const host = u.hostname.toLowerCase();
  const path = rawParts ? rawParts.rawPath : (u.pathname || "");
  if (!XIMALAYA_HOSTS.has(host) || ((host === "ximalaya.com" || host === "www.ximalaya.com") && /^\/album\/\d+\.xml$/i.test(path))) {
    return ["not_ximalaya", ""];
  }
  if (path.includes(";")) return ["not_video", ""];
  const ms =
    /^\/(?:selfshare\/|gatekeeper\/podcast-share\/|[1-9][0-9]{0,19}\/)?sound\/([1-9][0-9]{0,19})\/?$/.exec(path) ||
    /^\/m-revision\/(?:common|page)\/track(?:\/v[123])?\/([1-9][0-9]{0,19})\/?$/.exec(path);
  if (ms) return ["sound", ms[1]];
  const mm = /^\/mobile-playpage\/track\/([1-9][0-9]{0,19})(?:\/[^?#\\]*)?$/.exec(path);
  if (mm && !/(?:^|\/)\.\.(?:\/|$)/.test(path) && !/[\s\x00-\x1f\x7f\\]/.test(path)) {
    return ["sound", mm[1]];
  }
  if (/^\/(?:mobile\/v1\/track\/share\/content|m-revision\/(?:common|page)\/track(?:\/v[123])?|revision\/track)\/?$/.test(path)) {
    const trackIds = u.searchParams.getAll("trackId").map((v) => v.trim());
    if (trackIds.length === 1 && /^[1-9][0-9]{0,19}$/.test(trackIds[0])) return ["sound", trackIds[0]];
    return ["not_video", ""];
  }
  const mc = /^\/((?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{2,32})\/[1-9][0-9]{0,19}\/([1-9][0-9]{0,19})\/?$/.exec(path);
  if (mc && !XIMALAYA_RESERVED_SLUGS.has(mc[1].toLowerCase())) return ["sound", mc[2]];
  if (depth === 0 && /^\/jt\/[A-Za-z0-9_-]{1,32}\/?$/.test(path)) {
    const jtVals = u.searchParams.getAll("jt").map((v) => v.trim()).filter(Boolean);
    if (jtVals.length === 1 && jtVals[0].length <= 2048 && !/[\s\x00-\x1f\x7f\\]/.test(jtVals[0])) {
      const innerRaw = parseRawHttpParts(jtVals[0]);
      if (innerRaw && !/[:@\\]/.test(innerRaw.authority)) {
        try {
          const inner = new URL(jtVals[0]);
          if (
            (inner.protocol === "http:" || inner.protocol === "https:") &&
            XIMALAYA_HOSTS.has(inner.hostname.toLowerCase()) &&
            !inner.username &&
            !inner.password
          ) {
            return parseXimalayaUrl(inner, innerRaw, 1);
          }
        } catch {
          return ["redirector", ""];
        }
      }
    }
    return ["redirector", ""];
  }
  if (/^\/(?:selfshare\/|gatekeeper\/podcast-share\/|[1-9][0-9]{0,19}\/)?album\/[1-9][0-9]{0,19}\/?$/.test(path)) {
    return ["album", ""];
  }
  return ["not_video", ""];
}

function isXimalayaSound(u, rawParts = null) {
  return parseXimalayaUrl(u, rawParts, 0)[0] === "sound";
}

function isCctvVideo(u) {
  const host = u.hostname.toLowerCase();
  const path = u.pathname || "";
  if (!host || !CCTV_HOST_RE.test(host) || /^\/(?:live|epg)(?:\/|$)/i.test(path)) return false;
  if (/^\/\d{4}\/\d{2}\/\d{2}\/VIDE[A-Za-z0-9]{10,40}\.s?html$/.test(path) ||
      /^\/(?:v\/v1\/)?VIDE[A-Za-z0-9]{10,40}\.s?html$/.test(path) ||
      /^\/video\/[A-Za-z0-9_-]{1,32}\/[0-9a-fA-F]{32}\/?$/.test(path)) {
    return true;
  }
  for (const qk of ["guid", "pid"]) {
    const vals = u.searchParams.getAll(qk).map((v) => v.trim()).filter(Boolean);
    if (vals.length === 1 && /^[0-9a-fA-F]{32}$/.test(vals[0])) return true;
  }
  if (/^\/\d{4}\/\d{2}\/\d{2}\/ARTI[A-Za-z0-9]{10,40}\.s?html$/.test(path)) {
    const sub = host.endsWith(".cctv.com")
      ? host.slice(0, -9)
      : (host.endsWith(".cctv.cn") ? host.slice(0, -8) : (host.endsWith(".cntv.cn") ? host.slice(0, -8) : ""));
    return Boolean(sub && /^[a-z0-9]{1,24}$/.test(sub));
  }
  return false;
}

function isExcludedPodcastrssHost(host) {
  if (!host || host === "localhost" || [".localhost", ".local", ".internal", ".arpa"].some((s) => host.endsWith(s))) return true;
  if (isIP(host.replace(/^\[|\]$/g, "")) !== 0) return true;
  if (!/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/.test(host)) return true;
  if (/^\d+$/.test(host.slice(host.lastIndexOf(".") + 1))) return true;
  for (const dom of PODCASTRSS_EXCLUDED_DOMAINS) {
    if (host === dom || host.endsWith(`.${dom}`)) return true;
  }
  return (
    PODCASTRSS_CLOUD_DRIVE_HOSTS.has(host) ||
    PODCASTRSS_CLOUD_DRIVE_SUFFIXES.some((s) => host.endsWith(s)) ||
    /(?:^|\.)lanzou[a-z0-9]*\.com$/.test(host)
  );
}

function isPodcastrssUrl(u, rawUrl) {
  if ((u.protocol !== "http:" && u.protocol !== "https:") || u.username || u.password || u.port || u.host.includes(":")) return false;
  if (typeof rawUrl === "string") {
    if (rawUrl.includes("\\")) return false;
    const rawParts = parseRawHttpParts(rawUrl);
    if (!rawParts || /[:@\\]/.test(rawParts.authority)) return false;
  }
  const host = u.hostname.toLowerCase();
  if (isExcludedPodcastrssHost(host)) return false;
  const path = u.pathname || "";
  const query = u.search ? u.search.slice(1) : "";
  if (path.includes("://") || query.includes("://") || !path || path === "/" ||
      /(?:^|\/)sitemap[^/]*\.xml$|\/(?:robots\.txt|opensearch\.xml|manifest\.xml|browserconfig\.xml|crossdomain\.xml)$/i.test(path)) {
    return false;
  }
  let matched = (host.startsWith("feeds.") || host.startsWith("rss.") || host.startsWith("feed.")) && path.length > 1 && path.startsWith("/");
  if (!matched) {
    for (const [hosts, pattern] of PODCASTRSS_KNOWN_HOST_PATHS) {
      if (hosts.has(host)) {
        matched = pattern.test(path);
        break;
      }
    }
  }
  if (!matched) {
    matched = /\.(?:rss|xml)$/i.test(path) || /^\/(?:.*\/)?(?:feed\/podcast|podcast\/feed|podcast\/rss|episodes\/feed|rss|feed)\/?$/i.test(path);
  }
  if (!matched) return false;
  const frag = u.hash ? u.hash.slice(1) : "";
  if (frag && frag.toLowerCase().startsWith("vidleaf_ep=") && !/^vidleaf_ep=[0-9a-fA-F]{16}$/.test(frag)) return false;
  return true;
}

function unwrapSelfUrl(rawUrl, allowOpen = true) {
  if (typeof rawUrl !== "string" || !rawUrl || rawUrl.length > MAX_SHARE_INPUT || /[\s\x00-\x1f\x7f\\]/.test(rawUrl)) return null;
  const rawParts = parseRawHttpParts(rawUrl);
  if (!rawParts || /[:@\\]/.test(rawParts.authority)) return null;
  let u;
  try { u = new URL(rawUrl); } catch { return null; }
  const host = u.hostname.toLowerCase();
  const rawPath = rawParts.rawPath || "";
  if ((u.protocol !== "http:" && u.protocol !== "https:") || !SELF_HOSTS.has(host) || u.username || u.password || u.port || u.host.includes(":") || rawPath.split("/").includes("..")) {
    return null;
  }
  const fragFull = u.hash.startsWith("#") ? u.hash.slice(1) : u.hash;
  if (SELF_READER_PATH_RE.test(rawPath) && fragFull.startsWith("/v/")) {
    const frag = fragFull.slice(3).split("?", 1)[0];
    if (frag.startsWith("youtube_") && validYtId(frag.slice(8))) {
      return ["youtube", `https://www.youtube.com/watch?v=${frag.slice(8)}`];
    }
    const bm = /^bilibili_(BV1[0-9A-Za-z]{9}|av[1-9][0-9]{0,19})(?:_p([1-9][0-9]{0,3}))?$/.exec(frag);
    if (bm) {
      const page = Number(bm[2] || "1");
      if (page >= 1 && page <= 1000) {
        return ["bilibili", `https://www.bilibili.com/video/${bm[1]}${page > 1 ? `?p=${page}` : ""}`];
      }
    }
    if (/^bilibili_ep[1-9][0-9]{0,19}$/.test(frag)) return ["bilibili", `https://www.bilibili.com/bangumi/play/${frag.slice(9)}`];
    if (/^biliintl_[1-9][0-9]{0,19}$/.test(frag)) return ["bilibili", `https://www.bilibili.tv/en/video/${frag.slice(9)}`];
    if (/^douyin_[0-9]{10,25}$/.test(frag)) return ["douyin", `https://www.douyin.com/video/${frag.slice(7)}`];
    if (/^xiaohongshu_[0-9a-fA-F]{24}$/.test(frag)) return ["xiaohongshu", `https://www.xiaohongshu.com/explore/${frag.slice(12).toLowerCase()}`];
    if (/^tiktok_[1-9][0-9]{0,24}$/.test(frag)) return ["tiktok", `https://www.tiktok.com/@_/video/${frag.slice(7)}`];
    if (/^vimeo_[1-9][0-9]{0,19}$/.test(frag)) return ["vimeo", `https://vimeo.com/${frag.slice(6)}`];
    if (/^facebook_[1-9][0-9]{0,19}$/.test(frag)) return ["facebook", `https://www.facebook.com/watch/?v=${frag.slice(9)}`];
    const xm = /^x_([1-9][0-9]{0,19})(?:_p([1-4]))?$/.exec(frag);
    if (xm) {
      const xPage = Number(xm[2] || "1");
      return ["x", `https://x.com/i/status/${xm[1]}${xPage > 1 ? `/video/${xPage}` : ""}`];
    }
    if (/^xiaoyuzhou_[0-9a-fA-F]{24}$/.test(frag)) return ["xiaoyuzhou", `https://www.xiaoyuzhoufm.com/episode/${frag.slice(11).toLowerCase()}`];
    if (/^ximalaya_[1-9][0-9]{0,19}$/.test(frag)) return ["ximalaya", `https://www.ximalaya.com/sound/${frag.slice(9)}`];
    const apm = /^applepodcasts_([1-9][0-9]{4,14})_([1-9][0-9]{5,19})$/.exec(frag);
    if (apm) return ["applepodcasts", `https://podcasts.apple.com/us/podcast/id${apm[1]}?i=${apm[2]}`];
    if (/^toutiao_[0-9]{10,25}$/.test(frag)) return ["toutiao", `https://www.toutiao.com/video/${frag.slice(8)}/`];
    if (frag.startsWith("cctv_") && CCTV_VID_KEY_RE.test(frag.slice(5))) {
      const cctvU = cctvVideoUrl(frag.slice(5));
      if (cctvU) return ["cctv", cctvU];
    }
    return null;
  }
  if (allowOpen && rawPath === "/open") {
    const urlVals = u.searchParams.getAll("url");
    if (urlVals.length !== 1 || !urlVals[0].trim()) return null;
    let rawInner = urlVals[0].trim();
    if (/^https?%3a/i.test(rawInner)) {
      try { rawInner = decodeURIComponent(rawInner).trim(); } catch { return null; }
    }
    const repairedInner = repairPasteDamage(rawInner, false);
    const trimmedInner = trimGluedUrlTail(repairedInner);
    const probe = trimmedInner.includes("://") ? trimmedInner : (trimmedInner.startsWith("//") ? `https:${trimmedInner}` : `https://${trimmedInner}`);
    let innerHost = "";
    try { innerHost = new URL(probe).hostname.toLowerCase(); } catch { innerHost = ""; }
    const lowerTrim = trimmedInner.toLowerCase();
    if (SELF_HOSTS.has(innerHost) || [...SELF_HOSTS].some((h) => lowerTrim.startsWith(`http://${h}`) || lowerTrim.startsWith(`https://${h}`))) {
      return null;
    }
    let extractedInner;
    try { extractedInner = extractVideoUrlInternal(rawInner, false); } catch { return null; }
    const plat = detectPlatformInternal(extractedInner, false);
    return plat !== "unknown" ? [plat, extractedInner] : null;
  }
  if (/^\/(?:[a-z]{2}(?:-[A-Za-z]{2,4})?\/)?watch\/?$/i.test(rawPath)) {
    const vVals = u.searchParams.getAll("v");
    const vid = vVals[0] || "";
    if (validYtId(vid)) return ["youtube", `https://www.youtube.com/watch?v=${vid}`];
    if (vVals.length === 1 && /^[1-9][0-9]{9,19}$/.test(vid)) return ["facebook", `https://www.facebook.com/watch/?v=${vid}`];
    return null;
  }
  const ym = /^\/(?:[a-z]{2}(?:-[A-Za-z]{2,4})?\/)?(shorts|embed|live|v|e)\/([A-Za-z0-9_-]{11})\/?$/i.exec(rawPath);
  if (ym && validYtId(ym[2])) return ["youtube", `https://www.youtube.com/${ym[1].toLowerCase()}/${ym[2]}`];
  const tm = /^\/(?:en|zh|ja|pt-BR|zh-Hant|es)\/transcripts\/[a-z0-9]+(?:-[a-z0-9]+)*-([A-Za-z0-9_-]{11})\/?$/.exec(rawPath);
  if (tm && validYtId(tm[1])) return ["youtube", `https://www.youtube.com/watch?v=${tm[1]}`];
  const fbM = /^\/(?:[a-z]{2}(?:-[A-Za-z]{2,4})?\/)?(?:reel|[A-Za-z0-9._-]+\/videos)\/([1-9][0-9]{0,19})\/?$/.exec(rawPath);
  if (fbM) return ["facebook", `https://www.facebook.com/watch/?v=${fbM[1]}`];
  const dyM = /^\/(?:[a-z]{2}(?:-[A-Za-z]{2,4})?\/)?video\/([0-9]{18,25})\/?$/.exec(rawPath);
  if (dyM) return ["douyin", `https://www.douyin.com/video/${dyM[1]}`];
  const xhsM = XHS_NOTE_PATH_RE.exec(rawPath);
  if (xhsM) return ["xiaohongshu", `https://www.xiaohongshu.com/explore/${xhsM[1].toLowerCase()}`];
  const ttM = /^\/(?:[a-z]{2}(?:-[A-Za-z]{2,4})?\/)?@(?:[A-Za-z0-9._-]{1,64})?\/video\/([1-9][0-9]{0,24})\/?$/.exec(rawPath);
  if (ttM) return ["tiktok", `https://www.tiktok.com/@_/video/${ttM[1]}`];
  const [xKind, , xTwid, xPage] = parseXPath(rawPath);
  if (xKind === "video" && xTwid) return ["x", `https://x.com/i/status/${xTwid}${xPage > 1 ? `/video/${xPage}` : ""}`];
  const bgM = /^\/(?:[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2}\/)?bangumi\/play\/((?:ep|ss)[1-9][0-9]{0,19})\/?$/.exec(rawPath);
  if (bgM) return ["bilibili", `https://www.bilibili.com/bangumi/play/${bgM[1]}`];
  const chM = /^\/(?:[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2}\/)?cheese\/play\/(ep[1-9][0-9]{0,19})\/?$/.exec(rawPath);
  if (chM) return ["bilibili", `https://www.bilibili.com/cheese/play/${chM[1]}`];
  const biliM = /^\/(?:[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2}\/)?(?:video\/)?(BV1[0-9A-Za-z]{9}|av[1-9][0-9]{0,19})(?:\/p=([^/]*))?\/?$/.exec(rawPath);
  if (biliM) {
    const qPart = parseStrictBiliQueryPart(u.search ? u.search.slice(1) : "");
    if (!qPart) return null;
    const [hasQP, qP] = qPart;
    let page = qP;
    if (biliM[2] !== undefined) {
      const pathP = parseValidPart(biliM[2]);
      if (pathP === null || (hasQP && qP !== pathP)) return null;
      page = pathP;
    }
    return ["bilibili", `https://www.bilibili.com/video/${biliM[1]}${page > 1 ? `?p=${page}` : ""}`];
  }
  if (!/^\/(?:[a-z]{2}(?:-[A-Za-z]{2,4})?\/)?(?:open(?:\/|$)|watch(?:\/|$)|(?:share\/)?(?:video|note)(?:\/|$))/i.test(rawPath)) {
    const rawModals = u.searchParams.getAll("modal_id");
    if (rawModals.length === 1 && /^[0-9]{10,25}$/.test(rawModals[0])) {
      return ["douyin", `https://www.douyin.com/video/${rawModals[0]}`];
    }
  }
  return null;
}

function detectPlatformDirect(rawUrl, allowSelf = true) {
  if (typeof rawUrl !== "string" || !rawUrl || /[\s\x00-\x1f\x7f\\]/.test(rawUrl)) return "unknown";
  const rawParts = parseRawHttpParts(rawUrl);
  let u;
  try { u = new URL(rawUrl); } catch { return "unknown"; }
  if ((u.protocol !== "http:" && u.protocol !== "https:") || u.username || u.password) return "unknown";
  const host = u.hostname.toLowerCase();
  const path = u.pathname || "";
  const rawPath = rawParts ? rawParts.rawPath : path;
  if (!host || isRedirectorEndpoint(host, path) || ["t.bilibili.com", "t.vidleaf.app", "t.getvidleaf.com"].includes(host)) {
    return "unknown";
  }
  if (SELF_HOSTS.has(host)) {
    if (!allowSelf) return "unknown";
    const unwrappedSelf = unwrapSelfUrl(rawUrl);
    return unwrappedSelf ? unwrappedSelf[0] : "unknown";
  }
  if (BILI_WRAPPER_HOSTS.has(host)) {
    return unwrapBiliWrapperUrl(u, rawParts) !== null ? "bilibili" : "unknown";
  }
  if (FILMOT_HOSTS.has(host)) {
    if (!rawParts || /[:@\\]/.test(rawParts.authority)) return "unknown";
    return filmotYoutubeId(rawPath) ? "youtube" : "unknown";
  }
  if (host === "r.rednote.com" || host === "www.r.rednote.com" || (host === "www.rednote.com" && rawPath.startsWith("/o/"))) {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":") || rawPath.split("/").includes("..")) return "unknown";
    return REDNOTE_SHORT_PATH_RE.test(rawPath) ? "xiaohongshu" : "unknown";
  }
  if (XHS_HOSTS.has(host)) {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":") || rawPath.split("/").includes("..")) return "unknown";
    return XHS_NOTE_PATH_RE.test(rawPath) ? "xiaohongshu" : "unknown";
  }
  if (XHS_SHORT_HOSTS.has(host)) {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":")) return "unknown";
    return /^\/(?:[A-Za-z]\/)?[A-Za-z0-9_-]{1,64}\/?$/.test(rawPath) ? "xiaohongshu" : "unknown";
  }
  if (TIKTOK_SHORT_HOSTS.has(host)) {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":")) return "unknown";
    return /^\/[A-Za-z0-9_-]{1,64}\/?$/.test(rawPath) ? "tiktok" : "unknown";
  }
  if (TIKTOK_HOSTS.has(host)) {
    if (isTiktokAppPromoUrl(rawUrl) || TIKTOK_PHOTO_PATH_RE.test(rawPath) || TIKTOK_LIVE_PATH_RE.test(rawPath) || TIKTOK_MUSIC_PATH_RE.test(rawPath)) {
      return "unknown";
    }
    return TIKTOK_VIDEO_PATH_RE.test(rawPath) ? "tiktok" : "unknown";
  }
  if (host === "t.co") {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":")) return "unknown";
    return /^\/[A-Za-z0-9]{1,32}\/?$/.test(rawPath) ? "x" : "unknown";
  }
  if (X_HOSTS.has(host)) {
    if (rawPath.split("/").includes("..")) return "unknown";
    return parseXPath(rawPath)[0] === "video" ? "x" : "unknown";
  }
  if (["b23.tv", "bili.im", "bili2233.cn"].includes(host)) {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":")) return "unknown";
    return /^\/[A-Za-z0-9_-]{1,64}\/?$/.test(rawPath) ? "bilibili" : "unknown";
  }
  if (["bilibili.com", "www.bilibili.com", "m.bilibili.com"].includes(host) && BILI_DYNAMIC_POST_PATH_RE.test(rawPath)) {
    const bvidVals = u.searchParams.getAll("bvid").map((v) => v.trim()).filter(Boolean);
    if (!(bvidVals.length === 1 && /^BV1[0-9A-Za-z]{9}$/.test(bvidVals[0]))) return "unknown";
  }
  if (host === "v.douyin.com") {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":")) return "unknown";
    return /^\/[A-Za-z0-9_-]{1,64}\/?$/.test(rawPath) ? "douyin" : "unknown";
  }
  if (host === "fb.watch") {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":")) return "unknown";
    return /^\/[A-Za-z0-9_-]{1,64}\/?$/.test(rawPath) ? "facebook" : "unknown";
  }
  const bare = host.startsWith("www.") || host.startsWith("m.") ? host.slice(host.indexOf(".") + 1) : host;

  if (["youtube.com", "youtu.be", "youtube-nocookie.com"].includes(bare) || host === "music.youtube.com") return "youtube";
  if (["bilibili.com", "bilibili.tv", "biliintl.com"].includes(bare)) return "bilibili";
  if (bare === "vimeo.com" || host === "player.vimeo.com") return "vimeo";
  if (["douyin.com", "iesdouyin.com"].includes(bare) || host === "jingxuan.douyin.com") return "douyin";
  if (["facebook.com", "fb.com"].includes(bare) || ["web.facebook.com", "mbasic.facebook.com"].includes(host)) return "facebook";
  if (XIAOYUZHOU_HOSTS.has(host)) return /^\/episode\/[0-9a-fA-F]{24}\/?$/.test(rawPath) ? "xiaoyuzhou" : "unknown";
  if (XIMALAYA_SHORT_HOSTS.has(host)) {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":")) return "unknown";
    return /^\/[A-Za-z0-9_-]{1,64}\/?$/.test(rawPath) ? "ximalaya" : "unknown";
  }
  if (XIMALAYA_HOSTS.has(host) && !((host === "ximalaya.com" || host === "www.ximalaya.com") && /^\/album\/\d+\.xml$/i.test(rawPath))) {
    return isXimalayaSound(u, rawParts) ? "ximalaya" : "unknown";
  }
  if (APPLEPODCASTS_HOSTS.has(host)) {
    if (!/^(?:\/[A-Za-z]{2})?\/podcast\/(?:[^/?#]+\/)?id[1-9][0-9]{4,14}\/?$/.test(path)) return "unknown";
    const iVals = u.searchParams.getAll("i");
    if (!iVals.length || (iVals.length === 1 && (!iVals[0] || /^[1-9][0-9]{5,19}$/.test(iVals[0])))) return "applepodcasts";
    return "unknown";
  }
  if (TOUTIAO_HOSTS.has(host)) return (/^\/video\/[0-9]{10,25}\/?$/.test(path) || /^\/is\/[A-Za-z0-9_-]{1,64}\/?$/.test(path)) ? "toutiao" : "unknown";
  if (IXIGUA_HOSTS.has(host)) return /^\/(?:video\/)?[0-9]{10,25}\/?$/.test(path) ? "toutiao" : "unknown";
  if (host === "v.ixigua.com") {
    if (!rawParts || /[:@\\]/.test(rawParts.authority) || u.port || u.host.includes(":")) return "unknown";
    return /^\/[A-Za-z0-9_-]{1,64}\/?$/.test(rawPath) ? "toutiao" : "unknown";
  }
  if (CCTV_HOST_RE.test(host)) return isCctvVideo(u) ? "cctv" : "unknown";
  if (isPodcastrssUrl(u, rawUrl)) return "podcastrss";
  return "unknown";
}

function detectPlatformInternal(rawUrl, allowSelf = true) {
  const unwrapped = unwrapRedirectUrl(rawUrl);
  return unwrapped !== null ? detectPlatformDirect(unwrapped, false) : detectPlatformDirect(rawUrl, allowSelf);
}

export function detectPlatform(rawUrl) {
  return detectPlatformInternal(rawUrl, true);
}

function canonicalizeVideoUrl(rawUrl, allowSelf = true) {
  const rawParts = parseRawHttpParts(rawUrl);
  if (!rawParts || /[:@\\]/.test(rawParts.authority)) return rawUrl;
  let u;
  try { u = new URL(rawUrl); } catch { return rawUrl; }
  if (u.username || u.password || u.port || u.host.includes(":")) return rawUrl;
  const dyVid = douyinShareVideoId(rawParts);
  if (dyVid) return `https://www.douyin.com/video/${dyVid}`;
  const host = u.hostname.toLowerCase();
  const rawPath = rawParts.rawPath;
  if (allowSelf && SELF_HOSTS.has(host)) {
    const unwrappedSelf = unwrapSelfUrl(rawUrl);
    if (unwrappedSelf) return unwrappedSelf[1];
  }
  if (BILI_WRAPPER_HOSTS.has(host)) {
    const unwrappedBili = unwrapBiliWrapperUrl(u, rawParts);
    if (unwrappedBili) return unwrappedBili;
  }
  if ((host === "r.rednote.com" || host === "www.r.rednote.com" || host === "www.rednote.com") && !rawPath.split("/").includes("..")) {
    const rm = REDNOTE_SHORT_PATH_RE.exec(rawPath);
    if (rm) return `https://r.rednote.com/o/${rm[1]}`;
  }
  if (X_HOSTS.has(host) && !rawPath.split("/").includes("..")) {
    const [xKind, xHandle, xTwid, , xMv] = parseXPath(rawPath);
    if (xKind === "video" && xMv && xTwid) return `https://x.com/${xHandle || "i"}/status/${xTwid}`;
  }
  if (FILMOT_HOSTS.has(host)) {
    const fVid = filmotYoutubeId(rawPath);
    if (fVid) return `https://www.youtube.com/watch?v=${fVid}`;
  }
  if (BARE_YT_ROOT_HOSTS.has(host)) {
    const bm = BARE_YT_ROOT_ID_RE.exec(rawPath);
    if (bm && isBareYoutubeRootId(bm[1]) && !u.searchParams.has("v")) {
      return `https://www.youtube.com/watch?v=${bm[1]}`;
    }
  }
  if (XIMALAYA_HOSTS.has(host) && !((host === "ximalaya.com" || host === "www.ximalaya.com") && /^\/album\/\d+\.xml$/i.test(rawPath))) {
    const [xmKind, xmId] = parseXimalayaUrl(u, rawParts, 0);
    if (xmKind === "sound" && xmId) return `https://www.ximalaya.com/sound/${xmId}`;
  }
  return rawUrl;
}

function repairClippedHttpTokens(text, allowSelf = true) {
  if (!text) return text;
  return text.replace(CLIPPED_HTTP_INLINE_RE, (full, prefix, body) => {
    const scheme = prefix.toLowerCase() === "ttp://" ? "http://" : "https://";
    const cand = `${scheme}${body}`;
    const pieces = splitGluedHttpUrls(trimGluedUrlTail(cand));
    const first = trimGluedUrlTail(pieces[0] || "");
    if (first && first.length <= 2048 && detectPlatformInternal(first, allowSelf) !== "unknown") {
      return cand;
    }
    return full;
  });
}

function repairPasteDamage(text, allowSelf = true) {
  let repaired = repairClippedHttpTokens(text, allowSelf);
  repaired = repaired.replace(GLUED_BV_BEFORE_HTTP_RE, "https://www.bilibili.com/video/$1 ");
  repaired = repaired.replace(GLUED_TITLE_RE, "$& ");
  repaired = repaired.replace(REPAIR_SCHEME_RE, (_full, g1, g2) => {
    const tok = String(g1 || g2 || "").toLowerCase();
    return HTTP_ONLY_TYPO_SCHEMES.has(tok) ? "http://" : "https://";
  });
  repaired = repaired.replace(REPAIR_LEADING_SLASH_RE, "https://");
  repaired = repaired.replace(REPAIR_GLUED_HTTP_WWW_RE, (_full, sch) => `${sch.toLowerCase()}://`);
  repaired = repaired.replace(SPACED_EXPLICIT_HOST_RE, (full, schemePart, hostPart) => {
    const collapsed = hostPart.replace(/[ \t]+/g, "");
    return EXACT_REPAIRABLE_HOST_RE.test(collapsed) ? `${schemePart}${collapsed}` : full;
  });
  repaired = repaired.replace(REPAIR_WWW_PREFIX_RE, (_full, sch) => `${sch || ""}www.`);
  repaired = repaired.replace(REPAIR_SUBDOMAIN_SEP_RE, "$1.");
  return repairClippedHttpTokens(repaired, allowSelf);
}

function extractVideoUrlInternal(rawInput, allowSelf = true) {
  const text = String(rawInput || "").trim();
  if (!text) throw new Error("Video URL or share text cannot be empty.");
  const lowerText = text.toLowerCase();
  const hasBiliDeep = lowerText.includes("bilibili://") || lowerText.includes("biliintl://");
  const limit = hasBiliDeep ? MAX_BILI_DEEP_LINK_INPUT : MAX_SHARE_INPUT;
  if (text.length > limit) throw new Error(`Input exceeds ${limit} characters; pass a single video URL or share snippet.`);

  if (hasBiliDeep) {
    const bg = text.match(BILI_BANGUMI_DEEP_RE);
    if (bg) return `https://www.bilibili.com/bangumi/play/ep${bg[1].slice(2)}`;
    const intl = text.match(BILIINTL_DEEP_RE);
    if (intl) return `https://www.bilibili.tv/en/video/${intl[1]}`;
    const dm = text.match(BILI_DEEP_RE);
    if (dm) return resolveBiliDeepLink(dm[1], dm[2] || "");
  }

  const repairedText = repairPasteDamage(text, allowSelf);

  let matches = scanHttpUrls(repairedText);
  if (matches.length > 1) {
    const nonPromo = matches.filter((c) => !isTiktokAppPromoUrl(c));
    if (nonPromo.length > 0) matches = nonPromo;
  }
  for (const candidate of matches) {
    const unwrapped = unwrapRedirectUrl(candidate);
    if (unwrapped !== null) return canonicalizeVideoUrl(unwrapped, false);
    if (detectPlatformDirect(candidate, allowSelf) !== "unknown") return canonicalizeVideoUrl(candidate, allowSelf);
  }

  for (const bm of repairedText.matchAll(BARE_HOST_URL_RE)) {
    for (const piece of splitGluedHttpUrls(`https://${bm[1]}`)) {
      const candidate = trimGluedUrlTail(piece);
      if (!candidate) continue;
      const unwrapped = unwrapRedirectUrl(candidate);
      if (unwrapped !== null) return canonicalizeVideoUrl(unwrapped, false);
      if (detectPlatformDirect(candidate, allowSelf) !== "unknown") return canonicalizeVideoUrl(candidate, allowSelf);
    }
  }

  const bv = repairedText.match(BV_RE);
  if (bv) {
    const part = parseValidPart(bv[2]);
    return `https://www.bilibili.com/video/${bv[1]}${part && part > 1 ? `?p=${part}` : ""}`;
  }
  const av = repairedText.match(AV_RE);
  if (av) {
    const part = parseValidPart(av[2]);
    return `https://www.bilibili.com/video/av${av[1]}${part && part > 1 ? `?p=${part}` : ""}`;
  }
  if (matches.length > 0) return matches[0];

  throw new Error(
    "No supported video or podcast URL found. Provide a public link from YouTube, Bilibili, " +
    "TikTok, Vimeo, Facebook, Douyin, Xiaohongshu, X (Twitter), Xiaoyuzhou, Ximalaya, " +
    "Apple Podcasts, Podcast RSS, Toutiao/Xigua, or CCTV."
  );
}

export function extractVideoUrl(rawInput) {
  return extractVideoUrlInternal(rawInput, true);
}

export function normalizeVideoUrl(rawInput) {
  return extractVideoUrl(rawInput);
}

export function formatTimestamp(seconds) {
  const total = Math.max(0, Math.floor(Number(seconds) || 0));
  const hrs = Math.floor(total / 3600);
  const mins = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  const pad = (n) => String(n).padStart(2, "0");
  return hrs > 0 ? `${pad(hrs)}:${pad(mins)}:${pad(secs)}` : `${pad(mins)}:${pad(secs)}`;
}

export function formatSrtTimestamp(seconds) {
  const msTotal = Math.max(0, Math.round((Number(seconds) || 0) * 1000));
  const hrs = Math.floor(msTotal / 3600000);
  const mins = Math.floor((msTotal % 3600000) / 60000);
  const secs = Math.floor((msTotal % 60000) / 1000);
  const ms = msTotal % 1000;
  const pad = (n, w = 2) => String(n).padStart(w, "0");
  return `${pad(hrs)}:${pad(mins)}:${pad(secs)},${pad(ms, 3)}`;
}

function domainSwapShortcut(targetUrl, platform, root) {
  try {
    const u = new URL(targetUrl);
    const h = u.hostname.toLowerCase();
    if (platform === "youtube" && ["www.youtube.com", "youtube.com", "m.youtube.com"].includes(h) &&
        (u.pathname === "/watch" || u.pathname === "/watch/" || ["/shorts/", "/live/", "/embed/"].some((p) => u.pathname.startsWith(p)))) {
      const pathNorm = u.pathname === "/watch/" ? "/watch" : u.pathname;
      return `${root}${pathNorm}${u.search}`;
    }
    if (platform === "youtube" && h === "youtu.be") {
      const ym = /^\/([A-Za-z0-9_-]{11})\/?$/.exec(u.pathname);
      if (ym && validYtId(ym[1])) {
        const tSec = parseTimestampSeconds(u.searchParams.get("t"));
        return `${root}/watch?v=${ym[1]}${tSec ? `&t=${tSec}` : ""}`;
      }
    }
    if (platform === "bilibili" && ["www.bilibili.com", "bilibili.com", "m.bilibili.com"].includes(h) &&
        ["/video/", "/bangumi/play/", "/cheese/play/"].some((p) => u.pathname.startsWith(p))) {
      return `${root}${u.pathname}${u.search}`;
    }
    if (platform === "x" && ["x.com", "www.x.com", "m.x.com", "mobile.x.com", "twitter.com", "www.twitter.com", "m.twitter.com", "mobile.twitter.com"].includes(h) &&
        (u.pathname.includes("/status/") || u.pathname.includes("/statuses/") || ["/i/status/", "/i/web/status/", "/statuses/"].some((p) => u.pathname.startsWith(p)))) {
      return `${root}${u.pathname}`;
    }
    if (platform === "douyin" && ["www.douyin.com", "douyin.com", "m.douyin.com", "iesdouyin.com", "www.iesdouyin.com"].includes(h)) {
      const dm = /^\/(?:share\/)?video\/([0-9]{18,25})\/?$/.exec(u.pathname);
      if (dm) return `${root}/video/${dm[1]}`;
    }
    if (platform === "facebook" && ["www.facebook.com", "facebook.com", "m.facebook.com", "web.facebook.com", "mbasic.facebook.com"].includes(h) &&
        (u.pathname === "/watch" || u.pathname === "/watch/")) {
      const vVals = u.searchParams.getAll("v");
      if (vVals.length === 1 && /^[1-9][0-9]{9,19}$/.test(vVals[0])) {
        return `${root}/watch?v=${vVals[0]}`;
      }
    }
  } catch {}
  return null;
}

function parseTimestampSeconds(rawVal) {
  const s = String(rawVal ?? "").trim();
  if (!s) return null;
  const mn = /^(\d+(?:\.\d+)?)s?$/i.exec(s);
  if (mn) {
    const secs = Math.floor(Number(mn[1]));
    return secs > 0 && secs <= 604800 ? secs : null;
  }
  if (/[hm]/i.test(s)) {
    const mh = /^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s?)?$/i.exec(s);
    if (mh && (mh[1] || mh[2] || mh[3])) {
      const secs = Number(mh[1] || 0) * 3600 + Number(mh[2] || 0) * 60 + Math.floor(Number(mh[3] || 0));
      return secs > 0 && secs <= 604800 ? secs : null;
    }
  }
  return null;
}

function extractUrlTimestampSeconds(rawUrl) {
  if (!rawUrl) return null;
  let u;
  try { u = new URL(rawUrl); } catch { return null; }
  for (const key of ["t", "start"]) {
    for (const val of u.searchParams.getAll(key)) {
      const parsed = parseTimestampSeconds(val);
      if (parsed !== null) return parsed;
    }
  }
  const frag = u.hash ? u.hash.slice(1) : "";
  if (frag) {
    const fragQ = frag.startsWith("/v/") && frag.includes("?") ? frag.slice(frag.indexOf("?") + 1) : frag.replace(/^\?+/, "");
    const fp = new URLSearchParams(fragQ);
    for (const [k, v] of fp.entries()) {
      const kl = k.toLowerCase();
      if (kl === "t" || kl === "start") {
        const parsed = parseTimestampSeconds(v);
        if (parsed !== null) return parsed;
      }
    }
  }
  return null;
}

function inferInputTimestampSeconds(rawInput, extracted, platform) {
  const direct = extractUrlTimestampSeconds(extracted);
  if (direct !== null) return direct;
  const repaired = repairPasteDamage(String(rawInput || "").trim());
  const candidates = scanHttpUrls(repaired).filter((c) => !isTiktokAppPromoUrl(c));
  for (const bm of repaired.matchAll(BARE_HOST_URL_RE)) {
    for (const piece of splitGluedHttpUrls(`https://${bm[1]}`)) {
      const trimmed = trimGluedUrlTail(piece);
      if (trimmed && !isTiktokAppPromoUrl(trimmed)) candidates.push(trimmed);
    }
  }
  for (const cand of candidates) {
    if (detectPlatform(cand) === platform) {
      const ts = extractUrlTimestampSeconds(cand);
      if (ts !== null) return ts;
    }
  }
  return null;
}

export function buildOpenUrl(rawInput, { goal = "transcript", locale = "", startSeconds = null, baseUrl = DEFAULT_BASE_URL } = {}) {
  if (!ALLOWED_GOALS.includes(goal)) throw new Error(`Invalid goal '${goal}'; expected 'transcript' or 'summary'.`);
  const normLocale = locale === "zh-CN" ? "zh" : (locale || "").trim();
  if (normLocale && !ALLOWED_LOCALES.includes(normLocale)) {
    throw new Error(`Unsupported locale '${locale}'; choose from ${ALLOWED_LOCALES.join(", ")}.`);
  }
  let targetUrl = extractVideoUrl(rawInput);
  const platform = detectPlatform(targetUrl);
  let effectiveStart = (startSeconds !== null && startSeconds !== undefined) ? Math.floor(Number(startSeconds)) : null;
  if (effectiveStart === null && ["youtube", "bilibili"].includes(platform)) {
    effectiveStart = inferInputTimestampSeconds(rawInput, targetUrl, platform);
  }
  if (effectiveStart !== null && Number.isFinite(effectiveStart) && effectiveStart > 0 && ["youtube", "bilibili"].includes(platform)) {
    const u = new URL(targetUrl);
    const pairs = [];
    for (const [k, v] of u.searchParams.entries()) {
      if (k !== "t" && k !== "start") pairs.push([k, v]);
    }
    pairs.push(["t", String(effectiveStart)]);
    u.search = new URLSearchParams(pairs).toString();
    u.hash = "";
    targetUrl = u.toString();
  }
  const root = baseUrl.replace(/\/+$/, "");
  const makeOpen = (g) => {
    const parts = [`url=${encodeURIComponent(targetUrl)}`];
    if (normLocale) parts.push(`locale=${encodeURIComponent(normLocale)}`);
    if (g === "summary") parts.push("goal=summary");
    return `${root}/open?${parts.join("&")}`;
  };
  const openUrl = makeOpen(goal);
  const summaryOpenUrl = makeOpen("summary");
  const domainSwapUrl = domainSwapShortcut(targetUrl, platform, root);
  const label = goal === "summary" ? "Chapter Summary in Vidleaf" : "Read Transcript in Vidleaf";
  return {
    extracted_url: targetUrl,
    platform,
    open_url: openUrl,
    summary_open_url: summaryOpenUrl,
    domain_swap_url: domainSwapUrl,
    markdown_citation: `- **Source (${platform})**: ${targetUrl}\n- **[${label}](${openUrl})**`,
  };
}

export class VidleafClient {
  constructor({ baseUrl, sessionCookie, timeoutMs = 25000, fetchImpl = globalThis.fetch } = {}) {
    this.baseUrl = (baseUrl || process.env.VIDLEAF_BASE_URL || DEFAULT_BASE_URL).replace(/\/+$/, "");
    this.sessionCookie = (sessionCookie || process.env.VIDLEAF_SESSION_COOKIE || "").trim();
    this.timeoutMs = timeoutMs;
    this.fetchImpl = fetchImpl;
    this.cookies = new Map();
    this.bootstrapped = false;
    this.ua = `vidleaf-mcp/${VERSION} (+https://github.com/blackmirror69/vidleaf-mcp)`;
  }

  _cookieHeader() {
    if (this.sessionCookie) {
      return this.sessionCookie.includes("=") ? this.sessionCookie : `vsub_session=${this.sessionCookie}`;
    }
    return Array.from(this.cookies.entries()).map(([k, v]) => `${k}=${v}`).join("; ");
  }

  _saveSetCookies(headers) {
    const list = typeof headers.getSetCookie === "function"
      ? headers.getSetCookie()
      : (headers.get("set-cookie") ? [headers.get("set-cookie")] : []);
    for (const raw of list) {
      const pair = String(raw || "").split(";", 1)[0].trim();
      const eq = pair.indexOf("=");
      if (eq > 0) this.cookies.set(pair.slice(0, eq).trim(), pair.slice(eq + 1).trim());
    }
  }

  async requestJson(method, path, payload = null) {
    const headers = { "User-Agent": this.ua, Accept: "application/json" };
    const cookie = this._cookieHeader();
    if (cookie) headers.Cookie = cookie;
    const init = { method, headers, signal: AbortSignal.timeout(this.timeoutMs) };
    if (method !== "GET") {
      headers.Origin = this.baseUrl;
      headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(payload || {});
    }
    const resp = await this.fetchImpl(`${this.baseUrl}${path}`, init);
    this._saveSetCookies(resp.headers);
    const text = await resp.text();
    if (!resp.ok) {
      let msg = `HTTP ${resp.status}`;
      let code = "";
      try {
        const parsed = JSON.parse(text);
        if (parsed?.detail && typeof parsed.detail === "object") {
          msg = parsed.detail.message || parsed.detail.code || msg;
          code = parsed.detail.code || "";
        } else if (typeof parsed?.detail === "string") {
          msg = parsed.detail;
        }
      } catch {
        if (text.trim()) msg = text.trim().slice(0, 200);
      }
      const err = new Error(msg);
      err.statusCode = resp.status;
      err.code = code;
      throw err;
    }
    return text ? JSON.parse(text) : {};
  }

  async ensureSession() {
    if (this.bootstrapped || this.sessionCookie) {
      this.bootstrapped = true;
      return;
    }
    await this.requestJson("GET", "/api/auth/me");
    this.bootstrapped = true;
  }

  async resolveJob(rawInput, langs = null, maxWaitMs = 28000) {
    await this.ensureSession();
    const links = buildOpenUrl(rawInput, { baseUrl: this.baseUrl });
    const cleanLangs = (Array.isArray(langs) ? langs : ["zh", "en"])
      .map((s) => String(s || "").trim())
      .filter(Boolean)
      .slice(0, 3);
    let state = await this.requestJson("POST", "/api/jobs", {
      url: links.extracted_url,
      langs: cleanLangs.length ? cleanLangs : ["zh", "en"],
      use_cache: true,
    });
    const jobId = state.job_id;
    const deadline = Date.now() + Math.max(3000, Math.min(maxWaitMs, 60000));
    let delay = 600;
    while (!["done", "error", "canceled"].includes(state.status) && Date.now() < deadline) {
      await new Promise((r) => setTimeout(r, delay));
      state = await this.requestJson("GET", `/api/jobs/${encodeURIComponent(jobId)}`);
      delay = Math.min(1800, Math.round(delay * 1.35));
    }
    return { job: state, links };
  }

  async readTranscript(rawInput, { langs = null, offset = 0, limit = 300, format = "timestamped", locale = "" } = {}) {
    const { job: state } = await this.resolveJob(rawInput, langs);
    const links = buildOpenUrl(rawInput, { locale, baseUrl: this.baseUrl });
    const videoKey = state.video_key || "";
    if (state.status !== "done") {
      return {
        status: ["error", "canceled"].includes(state.status) ? "error" : "processing",
        video_key: videoKey,
        title: state.preflight?.title || "",
        platform: links.platform,
        source_url: links.extracted_url,
        open_url: links.open_url,
        summary_open_url: links.summary_open_url,
        message: state.error || state.stage || `Job ended in status: ${state.status}`,
        total_cues: 0,
        returned_cues: 0,
        has_more: false,
        cues: [],
        formatted_transcript: "",
      };
    }
    const videoInfo = await this.requestJson("GET", `/api/videos/${encodeURIComponent(videoKey)}`);
    const meta = videoInfo.meta || {};
    const tracks = videoInfo.tracks || [];
    if (!tracks.length) {
      return {
        status: "asr_confirmation_required",
        video_key: videoKey,
        title: meta.title || "",
        duration_seconds: meta.duration ?? null,
        platform: links.platform,
        source_url: meta.url || links.extracted_url,
        open_url: links.open_url,
        summary_open_url: links.summary_open_url,
        message: "This video or podcast episode has no existing platform captions. Open the Vidleaf link to inspect duration/free allowance and confirm speech-to-text transcription.",
        total_cues: 0,
        returned_cues: 0,
        has_more: false,
        cues: [],
        formatted_transcript: "",
      };
    }
    let preferredLang = "";
    if (Array.isArray(langs)) {
      for (const w of langs) {
        const match = tracks.find((t) => String(t.lang || "").toLowerCase().startsWith(String(w).toLowerCase()));
        if (match) { preferredLang = match.lang || ""; break; }
      }
    }
    const boundedLimit = Math.max(1, Math.min(Number(limit) || 300, 500));
    const boundedOffset = Math.max(0, Number(offset) || 0);
    const qs = new URLSearchParams({ offset: String(boundedOffset), limit: String(boundedLimit) });
    if (preferredLang) qs.set("lang", preferredLang);
    const cuesResp = await this.requestJson("GET", `/api/videos/${encodeURIComponent(videoKey)}/cues?${qs.toString()}`);
    const rawCues = cuesResp.cues || [];
    const title = cuesResp.title || meta.title || "";
    const sourceUrl = cuesResp.url || links.extracted_url;
    return {
      status: "ok",
      video_key: videoKey,
      title,
      duration_seconds: cuesResp.duration_seconds ?? meta.duration ?? null,
      platform: links.platform,
      lang: cuesResp.lang || "",
      track_source: cuesResp.source || "",
      available_tracks: tracks.map((t) => ({ lang: t.lang || "", source: t.source || "", count: Number(t.count || 0) })),
      source_url: sourceUrl,
      open_url: links.open_url,
      summary_open_url: links.summary_open_url,
      total_cues: Number(cuesResp.total || rawCues.length),
      offset: boundedOffset,
      returned_cues: rawCues.length,
      next_offset: cuesResp.next_offset ?? null,
      has_more: cuesResp.next_offset !== null && cuesResp.next_offset !== undefined,
      cues: rawCues.map((c) => ({ start: Number(c.start), end: Number(c.end), time: formatTimestamp(c.start), text: c.text })),
      formatted_transcript: formatCues(rawCues, { format, title, sourceUrl, openUrl: links.open_url, offset: boundedOffset }),
    };
  }

  async searchTranscript(rawInput, keywords, { lang = "", context = 1, limit = 25, offset = 0, locale = "" } = {}) {
    const cleanKws = (Array.isArray(keywords) ? keywords : []).map((k) => String(k || "").trim()).filter(Boolean).slice(0, 10);
    if (!cleanKws.length) throw new Error("At least one non-empty keyword is required.");
    const { job: state } = await this.resolveJob(rawInput, lang ? [lang] : null);
    const links = buildOpenUrl(rawInput, { locale, baseUrl: this.baseUrl });
    const videoKey = state.video_key || "";
    if (state.status !== "done") {
      return { status: "error", video_key: videoKey, title: "", open_url: links.open_url, total_hits: 0, has_more: false, hits: [], message: state.error || `Caption fetch not ready: ${state.status}` };
    }
    try {
      const resp = await this.requestJson("POST", "/api/search", {
        video_key: videoKey,
        keywords: cleanKws,
        lang,
        context: Math.max(0, Math.min(Number(context) || 0, 3)),
        limit: Math.max(1, Math.min(Number(limit) || 25, 100)),
        offset: Math.max(0, Number(offset) || 0),
      });
      const normLocale = locale === "zh-CN" ? "zh" : String(locale || "").trim();
      const respLang = resp.lang || "";
      let readerPrefix = `${this.baseUrl}/`;
      if (["en", "es", "ja", "pt-BR", "zh-Hant"].includes(normLocale)) {
        readerPrefix = `${this.baseUrl}/${normLocale}/`;
      } else if (normLocale === "zh") {
        readerPrefix = `${this.baseUrl}/?ui=zh`;
      }
      return {
        status: "ok",
        video_key: videoKey,
        title: resp.title || "",
        lang: respLang,
        open_url: links.open_url,
        total_hits: Number(resp.total || 0),
        has_more: Boolean(resp.has_more),
        matched_keywords: resp.matched || [],
        missing_keywords: resp.missing || [],
        hits: (resp.hits || []).map((h) => {
          const startVal = Number(h.start || 0);
          const endVal = Number(h.end || 0);
          let readerJumpUrl = links.open_url;
          if (videoKey) {
            const tStr = String(Number(Math.max(0, startVal).toFixed(3)));
            const qPairs = [];
            if (respLang) qPairs.push(`lang=${encodeURIComponent(respLang)}`);
            qPairs.push(`t=${encodeURIComponent(tStr)}`);
            readerJumpUrl = `${readerPrefix}#/v/${encodeURIComponent(videoKey)}?${qPairs.join("&")}`;
          }
          return {
            keyword: h.keyword || "",
            time: h.time || formatTimestamp(startVal),
            start: startVal,
            end: endVal,
            text: h.text || "",
            context: h.context || "",
            jump_url: h.url || readerJumpUrl,
            reader_jump_url: readerJumpUrl,
          };
        }),
      };
    } catch (err) {
      if (err?.statusCode === 404 && err?.code === "search_no_tracks") {
        return {
          status: "asr_confirmation_required",
          video_key: videoKey,
          title: "",
          open_url: links.open_url,
          total_hits: 0,
          has_more: false,
          hits: [],
          message: "This video or podcast episode has no existing platform captions. Open the Vidleaf link to confirm speech-to-text transcription first.",
        };
      }
      throw err;
    }
  }
}

function formatCues(cues, { format, title, sourceUrl, openUrl, offset = 0 }) {
  if (format === "plain") return cues.map((c) => c.text).join("\n");
  if (format === "srt") {
    return cues.map((c, idx) => `${offset + idx + 1}\n${formatSrtTimestamp(c.start)} --> ${formatSrtTimestamp(c.end)}\n${c.text}`).join("\n\n");
  }
  if (format === "markdown") {
    const header = `# ${title || "Video Transcript"}\n\n- Source: ${sourceUrl}\n- Deep Reader: ${openUrl}\n\n`;
    return header + cues.map((c) => `- \`${formatTimestamp(c.start)}\` ${c.text}`).join("\n");
  }
  return cues.map((c) => `[${formatTimestamp(c.start)}] ${c.text}`).join("\n");
}
