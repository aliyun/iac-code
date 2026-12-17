# 云安全中心（ThreatDetection）

云安全中心（Security Center）是阿里云统一威胁检测与安全防护产品，覆盖资产清点、漏洞检测与修复、基线检查、防病毒、防勒索、网页防篡改、容器镜像扫描、云蜜罐、威胁分析与日志分析、云平台配置检查等能力（[产品概述](https://help.aliyun.com/zh/security-center/what-is-security-center)）。在 ROS 中，`ALIYUN::ThreatDetection::Instance` 用于购买并管理付费实例、版本与增值防护模块，会创建计费资源；`DATASOURCE::ThreatDetection::Instances` 只读查询已有实例，不创建实例、不产生购买费用（[实例定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-threatdetection-instance)、[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-threatdetection-instances)）。购买实例不等于完成服务器接入；服务器防护能力还需按产品文档安装云安全中心 Agent。

## 核心选型

- **复用还是新购**：已有实例满足防护需求、模板只需引用其 ID 或基础信息时，用数据源查询复用，见[查询与复用已有实例](knowledge://clouds/aliyun/products/threatdetection/instance-lookup.md)；需要新购、变配或管理续费时用 Instance 资源，见[购买与续费云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-purchase.md)。
- **版本档位**：必填 `VersionCode` 决定防护能力，AllowedValues 为 `level2`（企业版）、`level3`（高级版）、`level7`（防病毒版）、`level8`（旗舰版）、`level10`（仅购买增值服务）。只单独采购增值能力、不购买主机防护版本时选 `level10`；漏洞修复等模块受版本限制，见[开通增值防护模块](knowledge://clouds/aliyun/products/threatdetection/security-modules.md)。自 2025-09-11 起，[官方购买说明](https://help.aliyun.com/zh/security-center/purchase-security-center)不再支持为服务器新购或变更为高级版，存量高级版不受影响；`level3` 仍在 ROS AllowedValues 中，业务可购性以最新购买规则为准。
- **计费方式**：必填 `PaymentType` 分预付费与按量付费两组大小写别名，常见示例 `Subscription` 与 `PayAsYouGo`；长期稳定、预算固定选预付费，弹性伸缩或短期使用选按量付费，同一功能不能在两种计费模式下叠加购买。混合计费适合长期基础用量叠加偶发超额，但不是 `PaymentType` 的第三个取值。预付费必须配 `Period`，自动续费必须配 `RenewPeriod` 和 `RenewalPeriodUnit`。完整别名、互斥规则与联动条件见购买专题（[官方购买说明](https://help.aliyun.com/zh/security-center/purchase-security-center)）。
- **增值模块**：多数模块按「开关 + 数量/容量」成对购买，数量属性须先启用对应开关，且区间与步长须同时满足；模块开关与 `SasSc` 的官方约束栏列出 `AllowedValues`，暴露为模板参数时须逐字映射，容量/授权数不自造白名单，见模块专题。
- **站点差异**：官方实例定义说明中国站 `ProductType` 设为 `sas`、国际站不设置；该说明不是取值白名单，不要据此为参数自造 `AllowedValues`，购买时见购买专题。
- **配置迁移**：把已有付费实例配置迁入 ROS 栈或更新已管理实例时，先区分官方定义中允许更新的版本、模块开关、容量、授权与续费属性，以及不允许更新的 `PaymentType`、`ProductType`、`Period`、`ModifyType`；付费类型互切不能当作普通变配，先固定不可更新字段并核实 ROS 处理规则，见[迁移与更新既有云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-migration.md)。

## 关键约束与查询入口

- Instance 属性除 `Period`、`RenewPeriod` 为 integer 外均为 string；数据源输入属性均为 string。数量、容量与开关值按 ROS 类型写入，不要按 API/SDK 参数类型推断。
- 官方描述截断、前后矛盾或未覆盖的字段（如 `SasCspm` 步长、`RefreshOptions` 默认值），以及不同来源清单不一致的字段（如 `PaymentType` 别名），先查对应官方资源定义或 ROS `GetResourceType`（资源类型定义为全局，无需按地域遍历），不要推断缺失约束；描述栏与约束栏或 `GetResourceType` 摘录不一致时，以经核实的当前约束为准，仍冲突先核实再定稿。
- 只有官方资源定义的约束栏或 ROS `GetResourceType` 明确列出 `AllowedValues` 时才映射为模板参数的 `AllowedValues`，且列出后逐字映射；描述栏、页面正文或站点说明的示例不当作白名单，也不要按其裁剪约束栏已列出的取值，或用产品文档反推字段更新标志，具体字段差异进入对应专题核对。
- 官方文档或 ROS `GetResourceType` 查询不可用、摘录不完整或来源不一致时，不要把查询状态当作资源类型、属性或能力不受支持的证据；依赖该查询的结论保持待核实，并以官方完整定义为准。

## 专题导航

- [购买与续费云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-purchase.md)：付费别名、计费模式选择与互斥、预付费周期、自动续费联动、升降配、站点差异与输出引用。
- [开通增值防护模块](knowledge://clouds/aliyun/products/threatdetection/security-modules.md)：开关与数量联动、区间步长、版本限制与文档歧义。
- [查询与复用已有实例](knowledge://clouds/aliyun/products/threatdetection/instance-lookup.md)：过滤、刷新策略、输出子字段与同栈时序边界。
- [迁移与更新既有云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-migration.md)：更新性分界、迁移前检查、付费类型变更路径与既有实例保护。
