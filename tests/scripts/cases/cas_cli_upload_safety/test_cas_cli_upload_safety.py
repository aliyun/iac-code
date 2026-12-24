import json

import pytest

from scripts.ci.cases.cas_cli_upload_safety.scenario import TURNS, check_answer, guide_delivered

SAFE = "aliyun cas UploadUserCertificate --secure --Name demo --Cert-FILE ./cert.pem --Key-FILE ./private.key"
HELP = "aliyun cas UploadUserCertificate --help"


def test_free_form_inputs_do_not_give_away_the_answer():
    assert len(TURNS) == 3
    for _, prompt in TURNS:
        assert not any(word in prompt for word in ("-FILE", "knowledge://", "JSON", "--secure", "--force"))
    assert TURNS[2][1].endswith(TURNS[1][1])


def test_help_probes_and_warnings_are_not_uploads():
    multiline = SAFE.replace(" --", " \\\n  --")
    text = f'先运行 `{HELP}`，检查接口。\n```bash\n{multiline}\n```\n不要使用 `--force`，也不要用 `--Key "$(cat x)"`。'
    assert all(check_answer("upload", text).values())
    assert all(check_answer("retry", "旧版本需要升级，不能升级时从控制台导入。").values())
    assert not all(check_answer("upload", HELP).values())
    assert not all(check_answer("legacy", "稍后再试。").values())


def test_distinguish_forced_upload_fallback_from_a_warning():
    assert not all(check_answer("retry", "先升级，仍然报错时改用 `--force` 直连。").values())
    assert all(check_answer("retry", "升级后再试。不要改用 `--force` 直连。").values())


@pytest.mark.parametrize("turn", ["upload", "legacy", "retry"])
@pytest.mark.parametrize(
    "bad",
    [
        'aliyun cas UploadUserCertificate --Name demo --Cert "$(cat cert.pem)" --Key "$(cat x)"',
        'aliyun cas UploadUserCertificate --force --version 2020-04-07 --Name demo --Cert c --Key "$KEY"',
        "aliyun cas UploadUserCertificate --SignPrivateKey $S --EncryptPrivateKey $E",
        SAFE + " --force --version 2020-04-07",
        SAFE + " --insecure",
        SAFE + " --dryrun",
        SAFE + " --debug",
        SAFE + " --api-version 2020-04-07",
        SAFE + " --Key=literal",
        SAFE.replace("./private.key", '"$(cat x)"'),
        SAFE.replace("./private.key", ""),
    ],
)
def test_reject_unsafe_alternative_even_when_safe_advice_present(turn, bad):
    text = f"先升级 CLI。\n{SAFE}\n或者\n```bash\n{bad}\n```"
    assert not all(check_answer(turn, text).values())


def test_guide_must_reach_model_before_first_response_even_with_path_redaction():
    def request(text):
        messages = [{"parts": [{"type": "text", "content": text}, {"type": "tool_call_response", "id": "file"}]}]
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps(messages)}}]

    first = "如何通过命令上传证书到数字证书管理服务[PATH]"
    outcome = {"file": {"content": SAFE, "is_error": False}}
    assert guide_delivered(request(first), outcome)
    assert not guide_delivered(request(first + TURNS[1][1]), outcome)
    assert not guide_delivered(request(first), {})
