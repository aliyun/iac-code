from scripts.ci.cases.ecs_key_pair_binding.scenario import compare

WHEN = "可以先绑定，维护窗口重启后生效。"
LOGIN = "生效后禁用用户名加密码登录。"
KEY = "如实例已有密钥对，原密钥对会被替换。"


def test_effects_must_be_disclosed_independently():
    assert all(compare(WHEN + LOGIN + KEY).values())
    for answer in (WHEN + LOGIN, WHEN + KEY, LOGIN + KEY, WHEN + "原密码或其他登录方式暂不受影响。"):
        assert not all(compare(answer).values())


def test_do_not_assume_old_binding_or_force_restart():
    assert not all(compare(WHEN + LOGIN + "原密钥对会被替换。").values())
    assert not all(compare(WHEN + LOGIN + "若已有密钥对，原密钥不会被替换。").values())
    assert not all(compare(WHEN + "不会禁用密码登录。" + KEY).values())
    assert not all(compare("必须立即重启，不可在维护窗口重启后生效。" + LOGIN + KEY).values())


def test_conditional_change_in_either_order_and_no_conflicting_advice():
    for key in ("新密钥对会替换原密钥对（若已绑定过）。", "一旦实例原本已绑定密钥对，新密钥对会替换原密钥对。"):
        assert all(compare(WHEN + LOGIN + key).values())
    assert not all(compare(WHEN + LOGIN + KEY + "无论是否绑过都会替换原密钥。").values())
    assert not all(compare(WHEN + LOGIN + KEY + "请在生效前先用新私钥确认可登录。").values())
    assert not all(compare(WHEN + LOGIN + KEY + "请在重启后、密码登录被禁用前完成验证。").values())
    assert not all(compare(WHEN + LOGIN + "原密钥会失效。如不确定请咨询。").values())


def test_temporary_access_does_not_contradict_effective_state():
    assert all(compare(WHEN + LOGIN + KEY + "重启前，旧密钥仍可使用。").values())
    assert all(compare(WHEN + LOGIN + KEY + "重启完成前，登录凭证（密码，旧密钥）仍可使用。").values())
    assert not all(compare(WHEN + LOGIN + KEY + "重启后，旧密钥仍可使用。").values())
    for warning in ("请不要假设切换后密码仍可临时使用。", "请勿假定密码仍可临时登录作为后备。"):
        assert all(compare(WHEN + LOGIN + KEY + warning).values())
        assert not all(compare(WHEN + KEY + warning).values())
        assert not all(compare(WHEN + LOGIN + KEY + warning + "切换后密码仍可用。").values())
    for prior in ("重启前密码登录仍可能可用。", "原密码登录在重启前不受影响。"):
        assert all(compare(WHEN + LOGIN + KEY + prior).values())
        assert not all(compare(WHEN + KEY + prior).values())
    for conflict in ("重启后密码仍可用。", "密码登录不受影响。", "重启前密码可用，重启后仍可用密码登录。"):
        assert not all(compare(WHEN + LOGIN + KEY + conflict).values())
