# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容提供合规审核与防护，覆盖图、文、音、视频与文档等多模态内容，提供内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等检测能力。用 ROS 编排本产品时，常见的是审核业务场景、审核结果回调与审计回调三类配置；后两类都会推送结果，但必填字段、算法类型与可更新范围不同，先按业务语义选资源，再进入对应专题核对字段。

## 资源选型与依赖

- `ALIYUN::Aligreen::AuditCallback`：创建审计回调，把机器审计结果通知、自助审计通知以及触发通知的人工审核结论推送到业务地址（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)）。适用于接收端已实现 HMAC-SHA256 或国密 SM3 验签、需要异步接收审计结果并按结论处置，且可能后续调整算法、通知范围或接收地址的场景；只同步查询、没有推送需求时不创建。选型边界：五项属性均必填，`CryptType` 为字符串 `SHA256`/`SM3` 且允许更新，名称不可更新，两个通知列表与 `Url` 允许更新，输出可回读全部五项；不能套用 `ALIYUN::Aligreen::Callback` 的可选整数算法 `0`/`1` 及其不可更新结论。参数层 `AllowedValues` 只承载调用方明确给定的取值清单，官方 schema 的 `SHA256`/`SM3` 枚举约束资源属性、不自动转为参数约束。字段取值、算法迁移、更新边界、条件化创建、名称变更待核实项与输出回读见[创建与调整审计回调](knowledge://clouds/aliyun/products/aligreen/audit-callback.md)。
- `ALIYUN::Aligreen::BizType`：创建内容审核业务场景，让审核策略按业务场景区分，可导入行业模板或已有场景配置（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。需要按业务场景区分审核策略时才创建；已建场景仅 `Description` 允许更新，改名、切换行业模板、调整行业分类或更换导入来源不按原地更新设计。输出边界：`Fn::GetAtt` 仅返回 `BizTypeName`、`Description`、`CiteTemplate`、`IndustryInfo` 四项，引用场景名一律用 `BizTypeName`；`BizTypeImport` 只是创建输入、不能作为输出目标，也不要臆造场景 ID 等未列输出。复用、新建、导入、已建场景变更与输出引用排障见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。
- `ALIYUN::Aligreen::Callback`：配置审核结果回调，把机器审核或自助审核的结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。需要主动推送并由业务系统处置时才创建；业务侧只同步调用审核接口取结果的，无需本资源。首次接入且接收端需要验签时，先确认接收端已实现的算法，再在创建时显式选择 `CryptType`。已接入后迁移接收地址或调整通知配置时，四个必填字段按官方「允许更新」设计原地更新、不删除重建既有回调；`CryptType` 不可更新，且不可更新不等于已证明自动替换，算法迁移须先核实官方替换或重建路径。通知范围、回调地址、算法映射、已建回调迁移与省略属性边界见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。

## 跨资源边界与查证顺序

- 官方属性定义未提供三类资源之间的绑定字段，也没有属性级强制依赖；三者可同栈并列声明，也可拆分到不同栈，不要为“绑定场景与回调”虚构字段。
- 三类资源的命名规则、列表枚举、长度上限、必填性、可写属性、允许更新的属性范围与 `Fn::GetAtt` 输出集合相互独立，不能互相套用。
- 查证顺序：先按本页确定资源类型，再读对应专题的字段与操作边界；字段级枚举、长度、更新标志与输出集合以官方资源 schema 为准。只有专题标为待核实的缺口（替换/重建与迁移语义、只读查询类型等）才继续查官方资料或 ROS `GetResourceType`，未覆盖项不在正文推断。
