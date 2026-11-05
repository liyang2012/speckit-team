"""Small standalone official REST client. Never imports Business Wiki."""

import json
import os
from pathlib import Path
import re
import time
from urllib import error, parse, request


class KnowledgeError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class ResponseTooLarge(KnowledgeError):
    """A read exceeded the response cap; callers may reduce request scope."""


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_.-]{0,159}", value
    ):
        raise KnowledgeError("无效的知识标识")
    return value


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise KnowledgeError("拒绝重定向，凭据未转发", code)


class Client:
    def __init__(self, config, write=False):
        self.config = config
        self.kb = identifier(config["kb_id"])
        self.write = write
        self.base = config["base_url"].rstrip("/")
        address = parse.urlsplit(self.base)
        if (
            address.scheme not in ("http", "https")
            or not address.hostname
            or address.username
            or address.password
            or address.query
            or address.fragment
        ):
            raise KnowledgeError("地址必须为 HTTP 或 HTTPS，不得携带凭据")
        credential = config["writer" if write else "reader"]
        if set(credential) == {"file"}:
            path = Path(credential["file"]).expanduser()
            if path.stat().st_mode & 0o077:
                raise KnowledgeError("凭据文件必须仅当前用户可读写")
            value = path.read_text().strip()
        elif set(credential) == {"env"}:
            value = os.environ.get(credential["env"], "")
        else:
            raise KnowledgeError("凭据须明确指定一个 file 或 env")
        if (
            not value
            or len(value) > 16384
            or any(ord(c) < 33 or ord(c) > 126 for c in value)
        ):
            raise KnowledgeError("凭据缺失或格式无效")
        self.headers = {
            "X-API-Key": value,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self.opener = request.build_opener(request.ProxyHandler({}), NoRedirect())
        self.timeout = min(max(float(config.get("timeout", 20)), 1), 60)
        self.calls = 0

    def call(self, method, path, body=None, raw=False):
        if not self.write and method != "GET":
            raise KnowledgeError("只读客户端拒绝写入")
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
        self.calls += 1
        try:
            with self.opener.open(
                request.Request(
                    self.base + "/api/v1" + path,
                    data=data,
                    headers=self.headers,
                    method=method,
                ),
                timeout=self.timeout,
            ) as response:
                if response.headers.get_content_type() != "application/json":
                    raise KnowledgeError("远端未返回 JSON")
                payload = response.read(16 * 1024 * 1024 + 1)
                if len(payload) > 16 * 1024 * 1024:
                    raise ResponseTooLarge("远端响应超出上限")
                result = json.loads(payload)
        except error.HTTPError as exc:
            raise KnowledgeError(
                f"WeKnora HTTP {exc.code}，响应正文已隐藏", exc.code
            ) from None
        except (error.URLError, TimeoutError, OSError):
            raise KnowledgeError(
                "WeKnora 不可用；未使用本地旧正文冒充当前远端版本"
            ) from None
        except (ValueError, UnicodeError):
            raise KnowledgeError("远端 JSON 无效") from None
        if (raw and not isinstance(result, (dict, list))) or (
            not raw
            and (not isinstance(result, dict) or result.get("success") is not True)
        ):
            raise KnowledgeError("远端操作未确认成功")
        return result
