# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容提供合规审核与防护，覆盖图、文、音、视频与文档等多模态内容，提供内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等检测能力。用 ROS 编排本产品时，管理的是审核业务场景与两类回调规则：审计回调、审核结果回调。本入口保留选型与常用判断，同目录专题按对应操作按需读取。

## 专题读取顺序

先在本入口按 ROS 类型与要做的操作定位，未涉及的专题不遍历读取：`ALIYUN::Aligreen::AuditCallback` 已上线改名、换地址或混合变更时读[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)；`ALIYUN::Aligreen::Callback` 创建与参数承载读[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)，已上线异常或算法切换读[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)；`ALIYUN::Aligreen::BizType` 创建与导入读[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)，变更读[变更审核业务场景与既有场景保护](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。字段依据不足或口径冲突时才读[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)。

## 资源与核心选型

### ALIYUN::Aligreen::BizType：审核业务场景

`ALIYUN::Aligreen::BizType` 创建客户自定义的内容审核业务场景，让审核策略按业务场景区分（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。

- 需要按业务场景区分审核策略时才创建；复用云端已有场景时直接沿用其场景名称，不在模板中重复声明本资源。
- 想新建场景但沿用已有场景配置，用 `BizTypeImport` 导入（仍会新建场景）；想引入行业模板配置则设 `CiteTemplate: true`，并连带必填行业分类 `IndustryInfo`。
- 同时要求导入已有场景配置并引入行业模板：`BizTypeImport` 不替代显式布尔开关，`CiteTemplate: true` 时 `IndustryInfo` 仍必填；两类配置叠加的生效顺序官方资料未证实，不预设谁覆盖谁，部署前按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查证，逐项输入核对见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。
- 变更场景或修改既有模板（含尚未创建的草稿）：仅 `Description` 可原地更新，其余属性取值变化须新建场景并切换调用方引用，未请求的既有配置逐项原样保留；判定与旧场景保护顺序见[变更审核业务场景与既有场景保护](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。
- 命名规则、字段联动、输入清单、必填生效条件与同栈导入依赖见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。

### ALIYUN::Aligreen::AuditCallback：审计回调

`ALIYUN::Aligreen::AuditCallback` 创建审计回调，把机器审计或自助审计的审计结果推送到 `Url` 指定的业务服务地址（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)）。它与 `ALIYUN::Aligreen::Callback` 是两类独立回调规则，字段名与更新能力不同，不互相替代。

- 选型：需要把审计结果主动推送给业务系统处置时才创建；业务侧只同步查询审计结果且不需要推送的，无需本资源。创建时五项属性全部必填：`AuditCallbackName`、`Url`、`CryptType`、`CallbackTypes`、`CallbackSuggestions`；`CryptType` 取 `SHA256` 或 `SM3`，与 `Callback` 的可选整数算法不是同一口径。
- 更新判定：仅 `AuditCallbackName` 不可更新，改名须新建目标审计回调并切换引用；`Url`、`CryptType`、`CallbackTypes`、`CallbackSuggestions` 可原地更新，仅换接收地址时不新建。不得套用 `Callback` 中 `CallbackName` 可原地改名的规则。
- 改名与换地址同批请求的逐项路径、新建切换与旧配置保留顺序、两类回调的参数绑定与输出区分，见[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)。

### ALIYUN::Aligreen::Callback：审核结果回调

`ALIYUN::Aligreen::Callback` 配置审核结果的消息通知，把机器审核或自助审核的结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。命名规则、数组与长度约束、参数承载与输出细节见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)；已上线变更、通知不符预期与验签排查见[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)。

- 选型：需要把审核结果主动推送给业务系统处置时才创建；业务侧只同步调用审核接口取结果的，无需回调资源。
- 创建条件：必填 `CallbackName`、`CallbackUrl`、`CallbackTypes`、`CallbackSuggestions`；`CallbackTypes` 覆盖实际接入的审核来源（`machineScan`、`selfAudit`），`CallbackSuggestions` 覆盖需处置结论（`block`、`review`、`pass`），`CallbackUrl` 为能接收内容安全回调请求的业务地址。
- 审核来源或处置范围调整后通知不符预期：先核对 `CallbackTypes` 是否覆盖实际审核来源、`CallbackSuggestions` 是否覆盖需处置结论；未覆盖先修正通知范围，属条件未命中，不是接收或验签问题。范围已覆盖仍异常，再按[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)区分接收联调与验签口径；离线核对不能当作云端验证。
- 调整已上线回调：仅签名算法 `CryptType` 不允许更新，切换算法按新建回调并切换接收方处理，其余配置可原地更新；更新判定与切换顺序见[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)。

## 资源依赖与通用边界

- 生成或回读本产品 ROS JSON 模板时，先核对顶层版本声明：官方必选键为 `ROSTemplateFormatVersion`，当前取值 `2015-09-01`。`ROStemplateFormatVersion` 等拼写变体即使 JSON 可解析、资源与参数核对通过，也不是有效模板版本声明，回读校验须把该键纳入逐项核对。依据[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)，JSON 写法见 [AuditCallback 官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)。
- 本产品各 ROS 资源的属性均直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象，不要凭 API/SDK 参数名推断 ROS 层级；属性互不引用、无属性级强制依赖，可同栈并列声明或拆分到不同栈，不要为“绑定场景、回调或审计回调”虚构关联字段。
- `DependsOn`、`Condition`/`Fn::Equals` 条件创建属 ROS 通用能力，仅在部署方案明确要求时使用，不要把某个场景的环境开关推广为产品约束。
- 字段缺失、摘录截断或版本差异时，按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)核对 ROS `GetResourceType` 与官方资源 schema；仍无依据时保留为未确认项，不臆造取值。来源 URL 仅记录出处，离线环境下不联网抓取。离线核对通过不代表云端部署、权限、库存或运行时健康已验证，交付时不做此类宣称。
