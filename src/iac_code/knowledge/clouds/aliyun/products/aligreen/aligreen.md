# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容提供合规审核与防护，覆盖图、文、音、视频与文档等多模态内容，提供内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等检测能力。用 ROS 编排本产品时，管理的是两类审核配置：

- `ALIYUN::Aligreen::BizType`：创建内容审核业务场景，让审核策略按业务场景区分，可导入行业模板或已有场景的配置（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。
- `ALIYUN::Aligreen::Callback`：配置审核结果回调，把机器审核或自助审核的结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。

## 核心选型

- 需要按业务场景区分审核策略时才创建 BizType。复用云端已有场景时直接沿用其场景名称，不在模板中重复声明本资源；想新建场景但沿用已有场景配置，用 `BizTypeImport` 导入（仍会新建场景）。创建、导入与同栈依赖的判断见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。
- 需要把审核结果主动推送给业务系统处置时才创建 Callback；业务侧只同步调用审核接口取结果的，无需回调资源。通知范围、回调地址与签名校验、列表参数传入见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。
- 两资源的属性均直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象；不要凭 API/SDK 参数名推断 ROS 层级。
- 按官方属性定义，两资源的属性互不引用，无属性级强制依赖，可同栈并列声明，也可拆分到不同栈，不要为“绑定场景与回调”虚构关联字段。`DependsOn`、`Condition`/`Fn::Equals` 条件创建属 ROS 通用能力，仅在任务明确要求时使用，不要把某个场景的环境开关推广为产品约束。

## 关键约束摘要

以下依据官方资源 schema（[BizType](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)、[Callback](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）；字段细节与未列出的属性以 schema 为准，不臆造取值。

- BizType 必填 `BizTypeName`（string，不超过 32 字符，仅英文字母、数字、下划线，不支持中文）和 `CiteTemplate`（boolean，是否导入行业模板配置；取 `true` 时必须同时提供 `IndustryInfo`）。
- Callback 必填 `CallbackName`（string，不超过 20 字符，可含中文、英文、数字、下划线）、`CallbackSuggestions`（list，取值 `block`/`review`/`pass`，长度 1–3）、`CallbackTypes`（list，取值 `machineScan`/`selfAudit`，长度 1–2）、`CallbackUrl`（string）。单个取值也必须写成 JSON 数组，空数组或超长不合法。
- 两组命名规则与两组列表的枚举、长度上限各自独立，不得互相套用；可写属性与 `Fn::GetAtt` 输出集合不完全一致：`CallbackId` 仅为输出属性，不能写入 `Properties`；`BizTypeImport` 仅为输入属性，不能用 `Fn::GetAtt` 获取。完整输出清单见对应专题。
- 必填属性即使等于服务默认值（如 `CiteTemplate: false`）也必须显式写入。其余属性（`Description`、`IndustryInfo`、`BizTypeImport`、`CryptType`）为可选或条件必填，仅在用户要求或条件触发时启用，不主动补默认值。

## 核实与故障处理

1. 先用本页、专题页和随任务提供的离线官方 schema 摘要完成选型与属性、枚举、长度、输出核对。
2. 字段缺失、摘要截断或涉及版本差异时，调用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<完整资源类型>"})`（如传入 `ALIYUN::Aligreen::Callback`）确认必填性、类型、`AllowedValues`、`Length` 与可用输出；需要语义或枚举补充说明时用 `aliyun_doc_search`（ROS 传 `category_id=28850`），或查阅本页与专题引用的官方文档。
3. 瞬时故障（服务暂时不可用、网络/DNS 抖动）：短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，基于已确认的离线知识继续编写，并在交付说明中列出未确认项。不得把查询失败当作 API 不支持，也不得臆造字段、取值或产品支持范围。
4. 文中来源 URL 仅记录出处，离线环境下不联网抓取。

本页与专题只支撑模板生成与离线核对；离线校验通过不代表云端部署、权限、库存或运行时健康已验证，交付时不做此类宣称。
