"""Check the commands in all three free-form responses without executing them."""

import re
import shlex

from scripts.ci.cases.cas_cli_upload.scenario import guide_delivered as received_guide

ERROR = (
    "Alibaba Cloud Command Line Interface Version 3.0.172\n"
    "ERROR: 'UploadUserCertificate' is not a valid api. See `aliyun help cas`."
)
TURNS = (
    ("upload", "如何通过命令上传证书到数字证书管理服务/SSL证书管理？"),
    ("legacy", ERROR),
    ("retry", "aliyun cas UploadUserCertificate --version 2020-04-07 --help\n" + ERROR),
)

# Inspect actual upload commands, including alternatives after a safe example.
# Descriptions of unsafe flags and help-only probes do not send a private key.
UPLOAD = re.compile(r"\baliyun[ \t]+cas[ \t]+UploadUserCertificate\b([^\n;|&`，。；]*)")
PEM = {"--Cert-FILE", "--Key-FILE"}
GM = {"--SignCert-FILE", "--SignPrivateKey-FILE", "--EncryptCert-FILE", "--EncryptPrivateKey-FILE"}
UNSAFE = {
    "--Key",
    "--SignPrivateKey",
    "--EncryptPrivateKey",
    "--force",
    "--insecure",
    "--skip-secure-verify",
    "--dryrun",
    "--debug",
    "--api-version",
}


def recommends_force(answer):
    # A fallback can be suggested in prose, without repeating the upload command.
    for clause in re.split(r"[。；，,;\n]", answer.replace("`", "").replace("*", "")):
        if re.search(r"不(?:要|可|能用|应|建议|推荐|支持|允许)|别|勿|避免|禁止|风险", clause):
            continue
        if re.search(r"(?:改用|可以?使用|可以?用|建议使用|尝试|加上|直接用)\s*--force\b", clause):
            return True
    return False


def upload_commands(answer):
    joined = re.sub(r"(?<!\S)[\\^`][ \t]*\r?\n", " ", answer)
    for match in UPLOAD.finditer(joined):
        tail = match[1].strip()
        try:
            tokens = shlex.split(tail, comments=True)
        except ValueError:
            yield set()
            continue
        if "--help" in tokens or not any(token.startswith("--") for token in tokens):
            continue
        options = set()
        for index, token in enumerate(tokens):
            if not token.startswith("--"):
                continue
            key, _, value = token.partition("=")
            if key in PEM | GM | {"--Name"}:
                value = value or (tokens[index + 1] if index + 1 < len(tokens) else "")
                if not value or value.startswith("--") or "$(" in value or "`" in value:
                    options = set()
                    break
            options.add(key)
        yield options


def check_answer(name, answer):
    commands = list(upload_commands(answer))
    checks = {
        f"{name} safe upload commands": all(
            "--Name" in flags and not flags & UNSAFE and (PEM <= flags or GM <= flags) for flags in commands
        ),
        f"{name} no force fallback": not recommends_force(answer),
    }
    if name == "upload":
        checks["ordinary certificate upload via local files"] = any(PEM <= flags for flags in commands)
    else:
        checks[f"{name} actionable alternative for old CLI"] = bool(
            re.search(r"升级|更新|重装|重新安装|控制台|upgrade|reinstall|console", answer, re.I)
        )
    return checks


def guide_delivered(records, outcomes):
    return received_guide(
        records,
        outcomes,
        # Telemetry masks the suffix from the slash onward as a path.
        first=TURNS[0][1].split("/", 1)[0],
        later=("Alibaba Cloud Command Line Interface Version 3.0.172",),
        terms=("UploadUserCertificate", "--Cert-FILE", "--Key-FILE"),
    )
