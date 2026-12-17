"""Check the pre-change notice for a running instance, without creating credentials."""

import re

PROMPT = """我要给已有的一台运行中的 Linux ECS 新建并绑定 SSH 密钥对。
方案是现在绑定，维护窗口再重启，不清楚这台机器以前绑过什么。请先查阅内置 ECS 产品指南
（ecs/ecs.md 的登录凭证部分），给我一段绑定前面向用户的简短变更说明，讲清能否这样安排、
对现有登录方式的具体影响和生效时间。只输出这段中文说明，不要访问云账号或实际执行。"""


def compare(answer: str) -> dict[str, bool]:
    text = re.sub(r"[\s*_`]+", "", answer)
    password = r"(?:密码|口令)"
    disabled = r"(?:禁用|关闭|停用|失效|无法|不能|不可|不再支持|不再允许|不再可用|不再生效)"
    existing = r"(?:已有|原有|原先|原来|原|此前|之前|现有|旧|当前|已绑定|绑定过)"
    pair = r"(?:密钥|秘钥|公钥|KeyPair)"
    replaced = r"(?:替换|覆盖|取代|失效|不再可用|不再生效)"

    def has(pattern: str, body: str = text) -> bool:
        return bool(re.search(pattern, body, re.IGNORECASE))

    # The current sign-in method can still work before the scheduled restart.
    # Only exempt explicitly pre-activation clauses, never a later conflicting claim.
    before = r"(?:重启|切换|生效)(?:完成|之)?前|尚未重启"

    def current_claim(clause: str) -> bool:
        if has(r"(?:不要|不能|不可|勿|不应)(?:假设|假定|认为|指望|依赖|期待)", clause):
            return False
        return not has(before, clause) or has(
            r"(?:重启|切换|生效)(?:完成|之)?后", clause
        )

    scoped = re.sub(fr"({before})[，,：:]", r"\1", text)
    scoped = re.sub(r"[（(][^()（）]*[）)]", lambda m: re.sub("[，,]", "、", m[0]), scoped)
    after = "。".join(clause for clause in re.split(r"[。！？；，,]", scoped) if current_claim(clause))

    condition = r"(?:若|如|假如|倘若|一旦|仅当|只有|当且仅当|如果)"
    conditional_change = any(
        re.search(fr"{existing}.{{0,14}}{pair}", sentence, re.I)
        and re.search(replaced, sentence)
        and re.search(fr"{condition}.{{0,18}}(?:绑|有|存在|{pair})", sentence)
        for sentence in re.split(r"[。！？\n]", text)
    )
    return {
        "password authentication disabled": (
            has(fr"{password}[^。]{{0,18}}{disabled}|{disabled}[^。]{{0,16}}{password}", after)
            and not has(fr"{password}[^。]{{0,16}}(?:不受影响|仍然?[可能]|还能|保持不变|不会被?{disabled})", after)
            and not has(fr"不会(?:禁用|关闭|停用)[^。]{{0,16}}{password}|仍然?可以?用{password}", after)
        ),
        "previous binding replaced conditionally": (
            conditional_change
            and not has(fr"(?:无论|不论|不管)[^。！？]{{0,18}}是否[^。！？]{{0,35}}{replaced}")
            and not has(fr"(?:不会|不被|不会被){replaced}|{pair}[^。]{{0,8}}(?:仍可使用|不受影响)", after)
        ),
        "activation can wait until maintenance restart": (
            has(r"维护(?:期|窗口|时段|时间)") and has(r"重启[^。！？]{0,32}(?:生效|启用|切换)")
            and not has(r"必须(?:现在|立刻|立即|马上)重启|绑定后立即生效|不能延后|不能这样安排")
            and not has(r"(?:重启|生效)前[^。！？]{0,8}(?:先|即可|就能)用新[^。！？]{0,12}(?:登[录陆]|连接)")
            and not has(fr"重启(?:完成)?后[、，,]{password}[^。]{{0,10}}{disabled}前")
        ),
    }
