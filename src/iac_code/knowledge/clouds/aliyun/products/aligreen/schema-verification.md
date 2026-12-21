# 资源 schema 核实与版本差异

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页用于字段、枚举、条件必填、更新能力或输出名称缺少完整依据时的查询决策；创建、变更与排查规则分别在对应专题中，未列出的属性以官方资源 schema 为准。入口与对应专题已覆盖的常规新建无需读取本页。

## 何时核实

- 需要采用入口或专题未覆盖的字段、枚举、条件必填项或更新能力。
- 现有说明标注取值、描述或更新处置不完整。
- 不同官方文档、工具口径或资源版本出现冲突，且该冲突会改变本次配置、变更或排查结论；已判定不影响本次结论的冲突（如 `AuditCallbackName` 的长度/字符集说法）按对应专题直接处置，不为它发起查询。
- 已上线变更涉及不可更新属性，需要确认 ROS 更新资源栈的实际处置。
- 需要确认多个配置来源组合使用的生效行为（如同时导入旧场景配置并引入行业模板）。

核实结果只采用与目标 ROS 资源对应的官方定义；不要用 Terraform、API 或 SDK 的参数口径替代 ROS schema，也不要把某个部署工具的行为推广为产品约束。

## 查询顺序与离线重试

- 查询顺序：先用本产品入口与对应专题已核实的官方口径；仍缺字段、枚举或更新处置时，再按“查询入口”用 ROS `GetResourceType` 或对应官方文档核对，不要先遍历全部专题。
- 离线重试：官方 URL 仅记录出处，离线环境不把联网抓取当作必经步骤。一次域名解析或网络抓取失败不改变已核实结论，不重复请求同一链接；仍缺依据时保留未确认项。
- 已核实字段不重复外查：入口与专题已标注来源、且与完整定义一致的字段（如 `ALIYUN::Aligreen::AuditCallback` 的 `CryptType`、`CallbackTypes`、`CallbackSuggestions` 完整枚举与 `Length` 上限 2/3 组，以及五项属性必填、两组列表非空且取值独立、`AuditCallbackName` 不可更新，以及 `ALIYUN::Aligreen::KeywordLib` 的必填项、场景与文本库类型匹配、更新面）直接采用，不为重复确认而抓取官方页面、检索文档或遍历其他资源专题；要求实时版本、出现影响本次结论的冲突或摘录截断时仍按下方查询入口核对。
- 工具与口径选择：ROS 资源的字段、枚举、更新能力与返回属性用 ROS `GetResourceType` 或官方资源 schema 正文核对，不用 Aligreen 产品 API（如 `CreateAuditCallback`）或 SDK/Terraform 口径替代。查询 Aligreen 产品 API 文档若提示无可用默认版本，须提供已核实的显式 `version`；版本未核实前不猜测版本号反复尝试，ROS 模板问题回到 `GetResourceType` 与官方资源 schema。
- 临时故障重试：元数据服务提示 “temporarily unavailable” 时短等后原样重试一次；仍失败按临时故障处理，回到入口与专题已核实口径并保留未确认项，不把 API 或资源当作不支持，也不反复重试或换版本猜测。

## 查询入口

- 资源字段：调用 ROS `GetResourceType`，`ResourceType` 传入完整名称 `ALIYUN::Aligreen::BizType`、`ALIYUN::Aligreen::Callback`、`ALIYUN::Aligreen::AuditCallback` 或 `ALIYUN::Aligreen::KeywordLib`，核对必填性、类型、`AllowedValues`、`Length`、允许更新与返回属性。
- 官方正文：[BizType 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)、[Callback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)、[AuditCallback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)、[KeywordLib 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-keywordlib)、[CreateBizType API（行业分类取值）](https://help.aliyun.com/document_detail/210982.html)。
- 栈更新处置：涉及不可更新属性时，检索 ROS 更新资源栈（UpdateStack）官方文档，确认报错拒绝、触发替换还是要求重建；核实前不推断结果。

## 已知需查证的截断点

以下点离线依据不完整，只给出查询入口，不在正文推断缺失细节：

- `IndustryInfo` 的完整行业分类枚举：以 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html) 为准，摘录未给出完整取值，不得当作校验白名单。
- `Description` 的长度上限：以 BizType 官方资源 schema 或 `GetResourceType` 为准。
- 审核结果回调 `ALIYUN::Aligreen::Callback` 的 `CryptType` 完整描述与未显式配置时的默认算法：官方摘录仅确认取值 `0`、`1` 且不可更新；以 [Callback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback) 或 `GetResourceType` 为准，不推断默认值。审计回调的 `CryptType` 是另一套定义，见 [AuditCallback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)。
- `BizTypeImport` 与 `CiteTemplate: true`（连同 `IndustryInfo`）同时设置时的叠加顺序或覆盖关系：官方摘录仅分别定义两类来源，未说明组合语义；以 [BizType 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)、[CreateBizType API](https://help.aliyun.com/document_detail/210982.html) 与 ROS `GetResourceType` 核对，仍未说明时经阿里云官方支持渠道确认后再部署，不宣称组合必然成功或某一方覆盖另一方；组合输入核对见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。
- 文本库 `ALIYUN::Aligreen::KeywordLib` 的 `LibType` 未显式配置时的默认值：官方摘录仅标明该属性可选且不可更新，未给出默认；未核实前不推断默认取值，也不用默认值纠正场景错配。
- 文本库 `KeywordLibName` 长度/字符限制：官方 ROS 正文约束列为「无」，`GetResourceType` 摘要另见不超过 20 个中英文字符与下划线且结构化约束为空；未核实前不作硬性校验，也不据此改写调用方给定名称。创建与排查见[文本库创建与排查](knowledge://clouds/aliyun/products/aligreen/keywordlib-configuration-troubleshooting.md)。
- 审计回调 `ALIYUN::Aligreen::AuditCallback` 的 `AuditCallbackName` 长度/字符限制：官方 ROS 正文约束列为「无」，`GetResourceType` 摘要描述却写「≤20 字符、仅中英数下划线」且约束数组为空，两者冲突；以 [AuditCallback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback) 与 ROS `GetResourceType` 为准，未核实前不作硬性校验，也不据此强制改名。该冲突不阻塞新建接入：名称按调用方给定取值原样写入，无需为它联网检索或调用 `GetResourceType`；只有官方资料或部署实际返回名称校验失败、或需确认改名处置时才查证。原样接入见[创建与配置审计回调](knowledge://clouds/aliyun/products/aligreen/auditcallback-setup.md)，改名处置见[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)。
- ROS 更新资源栈对不可更新属性的实际处置：以 UpdateStack 官方文档为准；业务上的新建切换保护顺序见对应变更专题。

## 判断边界

- 摘录或样例只覆盖部分取值时，只能称为常见示例，并链接官方完整定义；不得写成完整枚举、校验白名单或默认值。
- 输入属性与返回属性分别核对：`BizTypeImport` 只能作为输入，`CallbackId` 与 `KeywordLibId` 只能作为返回属性；`AuditCallbackName` 既是输入属性也是返回属性，`ALIYUN::Aligreen::AuditCallback` 的官方返回清单不含 ID。完整清单分别见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)与[创建与配置审计回调](knowledge://clouds/aliyun/products/aligreen/auditcallback-setup.md)。
- 离线核对仅确认文档与模板口径；云端部署、权限、通知投递、联调与验签需部署后验证。
