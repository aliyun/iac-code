# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容提供合规审核与防护，覆盖图、文、音、视频与文档等多模态内容，提供内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等检测能力。用 ROS 编排本产品常见三类配置：审核业务场景、审核结果回调、审计回调。两类回调都推送结果，但必填项、算法类型与可更新范围不同，先按业务语义选类型。

## 资源选型

- `ALIYUN::Aligreen::AuditCallback`：创建审计回调，推送机器审计、自助审计通知及触发通知的人工审核结论到业务地址（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)）。接收端已实现 HMAC-SHA256 或国密 SM3 验签、需异步接收并处置时创建；只同步查询、无推送需求时不创建。五项属性均必填（含字符串算法 `SHA256`/`SM3`）、无 ID 类输出；名称不可更新、其余四项允许更新，不套用 `ALIYUN::Aligreen::Callback` 的可选整数算法与不可更新结论。字段、条件化创建、更新与名称变更边界、通知排查见[创建与调整审计回调](knowledge://clouds/aliyun/products/aligreen/audit-callback.md)。
- `ALIYUN::Aligreen::BizType`：创建内容审核业务场景，按业务场景区分审核策略，可导入行业模板或已有场景配置（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。已有场景够用时沿用其场景名、不声明本资源；需新场景才创建。已建场景仅 `Description` 允许更新，改名、切换行业模板、调整行业分类或更换导入来源不按原地更新设计。下游引用场景名读 `BizTypeName`。复用、新建与导入、变更与输出排障见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。
- `ALIYUN::Aligreen::Callback`：配置审核结果回调，把机器审核或自助审核的结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。需要主动推送并由业务系统处置时才创建；只同步调用审核接口取结果的不需要本资源。算法可省略或需回调 ID 输出时选本类型。常规创建、参数化与「名称能否照用」按下节判断即可：下节已完整转录必填项、枚举与数量上限、算法取值、参数承载与元数据取舍及可用输出，不必为同一结论再读专题或官方 schema；仅在追溯名称长度口径差异、迁移/换算法、通知缺失或承载/引用报错时再读[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。

## Callback 常用判断

- 官方属性表共五项，属性直接位于 `Resources.<逻辑ID>.Properties` 下、无嵌套配置对象；必填四项且均允许更新：`CallbackName`、`CallbackUrl` 为 `String`；`CallbackTypes` 为 `List`，1–2 项，取 `machineScan`（机器审核结果通知）、`selfAudit`（自助审核通知）；`CallbackSuggestions` 为 `List`，1–3 项，取 `block`（违规）、`review`（疑似违规）、`pass`（通过）。两列表分别控制审核方式与人工结论范围，不可互替、不默认全选；列表项是字符串，单项也写成数组，空数组不合法。
- 名称与地址的证据边界：所给官方正文对 `CallbackName`、`CallbackUrl` 的「约束」列均为「无」，未列字符集、长度或格式等额外约束；名称仍必填且允许更新，按调用方给定名称原样承载，不能据此要求改名、截断或转写，也不判定中文或超过 20 字符的名称非法。具体校验以官方资料为准。
- 第五项 `CryptType` 为可选整数且不可更新：`0` 使用 HMAC-SHA256，`1` 使用国密 SM3。需要验签时先确认接收端已实现的算法再显式选值；未要求验签可不设置，官方未列缺省算法，不推断默认值。
- 经参数传入时按属性类型选参数：字符串用 `String`、列表用 `Json` 整体承载、整数用 `Number`，`Properties` 用 `Ref` 绑定。调用方指定取值或范围（哪怕只允许一个值）时用独立参数承载，`AllowedValues` 只写给定取值、不自行扩成官方全枚举；调用方未给定取值清单时不补写 `AllowedValues`——资源枚举约束的是属性取值，不自动复制为参数限制；模板自行定值且调用方不干预时才写属性字面量。参数定义只写调用方明确要求字段，未指定的 `NoEcho`、`Description`、`Label` 等不加；必填由不写 `Default` 表达，不加 `Required`（只影响控制台显示、不参与校验，[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 输出用 `Fn::GetAtt`，可用输出仅这六项：`CallbackId`、`CallbackName`、`CallbackUrl`、`CallbackTypes`、`CallbackSuggestions`、`CryptType`。回调标识读只读的 `CallbackId`（创建后生成，不能写入 `Properties`）；官方未说明本资源 `Ref` 的返回语义，不要用 `Ref` 指向资源自身代替。

## 跨资源边界与查证入口

- 三类资源的命名、枚举与长度、必填性、允许更新范围与 `Fn::GetAtt` 输出集合相互独立，不能互相套用；官方未提供三者间的绑定字段或属性级强制依赖，可同栈并列或拆分到不同栈，不为“绑定场景与回调”虚构字段。
- 替换/重建与迁移语义、只读查询类型、名称实际校验等缺口，或资料冲突、需实时核实时，查官方资源 schema、官方资源目录或 ROS `GetResourceType`；官方链接只作出处与缺口查证入口，暂不可用不等于类型不受支持，不据缺口推断约束。


## 补充说明

- 想新建场景但沿用已有场景配置，用 `BizTypeImport` 导入（仍会新建场景）；想引入行业模板配置则设 `CiteTemplate: true`，并连带必填行业分类 `IndustryInfo`。

- 同时要求导入已有场景配置并引入行业模板：`BizTypeImport` 不替代显式布尔开关，`CiteTemplate: true` 时 `IndustryInfo` 仍必填；两类配置叠加的生效顺序官方资料未证实，不预设谁覆盖谁，部署前按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查证，逐项输入核对见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。

- 变更场景或修改既有模板（含尚未创建的草稿）：仅 `Description` 可原地更新，其余属性取值变化须新建场景并切换调用方引用，未请求的既有配置逐项原样保留；判定与旧场景保护顺序见[变更审核业务场景与既有场景保护](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。

- 审核来源或处置范围调整后通知不符预期：先核对 `CallbackTypes` 是否覆盖实际审核来源、`CallbackSuggestions` 是否覆盖需处置结论；未覆盖先修正通知范围，属条件未命中，不是接收或验签问题。范围已覆盖仍异常，再按[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)区分接收联调与验签口径；离线核对不能当作云端验证。

- `DependsOn`、`Condition`/`Fn::Equals` 条件创建属 ROS 通用能力，仅在部署方案明确要求时使用，不要把某个场景的环境开关推广为产品约束。

- 字段缺失、摘录截断或版本差异时，按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)核对 ROS `GetResourceType` 与官方资源 schema；仍无依据时保留为未确认项，不臆造取值。来源 URL 仅记录出处，离线环境下不联网抓取。离线核对通过不代表云端部署、权限、库存或运行时健康已验证，交付时不做此类宣称。
