# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容提供合规审核与防护，覆盖图、文、音、视频与文档等多模态内容，提供内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等检测能力。用 ROS 编排本产品时，常见的是审核业务场景、审核结果回调与审计回调三类配置；后两类都会推送结果，但必填字段、算法类型与可更新范围不同，先按业务语义选资源，再进入对应专题核对字段。

## 资源选型与依赖

- `ALIYUN::Aligreen::AuditCallback`：创建审计回调，把机器审计结果通知、自助审计通知以及触发通知的人工审核结论推送到业务地址（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)）。适用于接收端已实现 HMAC-SHA256 或国密 SM3 验签、需要异步接收审计结果并按结论处置，且可能后续调整算法、通知范围或接收地址的场景；只同步查询、没有推送需求时不创建。选型边界：五项属性均必填，`CryptType` 为字符串 `SHA256`/`SM3`，名称不可更新、其余四项允许更新；不能套用 `ALIYUN::Aligreen::Callback` 的可选整数算法 `0`/`1` 及其不可更新结论。字段取值、参数承载、算法迁移、更新边界、条件化创建、输出回读与通知缺失排查见[创建与调整审计回调](knowledge://clouds/aliyun/products/aligreen/audit-callback.md)。
- `ALIYUN::Aligreen::BizType`：创建内容审核业务场景，让审核策略按业务场景区分，可导入行业模板或已有场景配置（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。需要按业务场景区分审核策略时才创建；已建场景仅 `Description` 允许更新，改名、切换行业模板、调整行业分类或更换导入来源不按原地更新设计。下游引用场景名用 `BizTypeName`；输出集合、`BizTypeImport` 仅为创建输入等引用边界见专题。复用、新建、导入、已建场景变更与输出引用排障见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。
- `ALIYUN::Aligreen::Callback`：配置审核结果回调，把机器审核或自助审核的结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。需要主动推送并由业务系统处置时才创建；业务侧只同步调用审核接口取结果的，无需本资源。首次接入且接收端需要验签时，先确认接收端已实现的算法，再在创建时显式选择 `CryptType`（整数 `0`/`1`，不可更新）；四个必填字段允许更新。创建或更新后按变更项选择输出回读，下游或跨栈需要回调标识时读 `CallbackId`；通知范围、回调地址、算法映射、已建回调迁移、生效核实与引用边界见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。

审计回调已创建但某类通知缺失时，先按缺失来源分支：只缺机器审计结果通知或自助审计通知，查 `CallbackTypes`；只缺某类人工结论通知，查 `CallbackSuggestions`。两列表分别控制审计通知类型与人工结论范围，不可互相替代，也不默认全选补值；合法取值、数量上限、五项输出回读与何时停止模板侧排查见[创建与调整审计回调](knowledge://clouds/aliyun/products/aligreen/audit-callback.md)的「通知缺失的配置排查」。

## 跨资源边界与查证顺序

- 官方属性定义未提供三类资源之间的绑定字段，也没有属性级强制依赖；三者可同栈并列声明，也可拆分到不同栈，不要为“绑定场景与回调”虚构字段。
- 三类资源的命名规则、列表枚举、长度上限、必填性、可写属性、允许更新的属性范围与 `Fn::GetAtt` 输出集合相互独立，不能互相套用。
- 查证顺序：先按本页确定资源类型，再读对应专题。专题已按官方资源 schema 转录并给出出处的字段类型、枚举、长度、必填性、允许更新范围与 `Fn::GetAtt` 输出集合，直接用于模板判断即可，不要为同一已覆盖结论重复检索官方资料或调用 ROS `GetResourceType`；正文官方链接只作出处记录与缺口查证入口，临时抓取失败不影响已转录结论的效力。仅对专题标为待核实的缺口（替换/重建与迁移语义、只读查询类型等）、资料冲突或调用方要求实时核实时，查官方资源 schema、官方资源目录或 ROS `GetResourceType`。同一官方链接暂不可达时不连续重复抓取，改用 `GetResourceType` 或官方资源目录核对同一类型；`GetResourceType` 元数据暂不可用属临时故障，稍候重试同一查询一次，仍失败则如实报告临时故障，不把该类型当作不受支持，也不据缺口推断约束；未覆盖语义保持待核实，不在正文推断。
