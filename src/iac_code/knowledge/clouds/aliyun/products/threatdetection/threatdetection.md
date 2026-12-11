# 云安全中心（ThreatDetection）

云安全中心（Security Center）是阿里云统一威胁检测与安全防护产品，覆盖资产清点、漏洞检测与修复、基线检查、防病毒、防勒索、网页防篡改、容器镜像扫描、云蜜罐、威胁分析与日志分析、云平台配置检查等能力（[产品概述](https://help.aliyun.com/zh/security-center/what-is-security-center)）。在 ROS 中，`ALIYUN::ThreatDetection::Instance` 用于购买并管理付费实例、版本与增值防护模块，会创建计费资源；`DATASOURCE::ThreatDetection::Instances` 只读查询已有实例，不创建实例、不产生购买费用（[实例定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-threatdetection-instance)、[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-threatdetection-instances)）。购买实例不等于完成服务器接入；服务器防护能力还需按产品文档安装云安全中心 Agent。

## 核心选型

- **复用还是新购**：已有实例满足防护需求、模板只需引用其 ID 或基础信息时，用数据源查询复用，见[查询与复用已有实例](knowledge://clouds/aliyun/products/threatdetection/instance-lookup.md)；需要新购、变配或管理续费时用 Instance 资源，见[购买与续费云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-purchase.md)。
- **版本档位**：必填 `VersionCode` 决定防护能力，AllowedValues 为 `level2`（企业版）、`level3`（高级版）、`level7`（防病毒版）、`level8`（旗舰版）、`level10`（仅购买增值服务）。只单独采购增值能力、不购买主机防护版本时选 `level10`；漏洞修复等模块受版本限制，见[开通增值防护模块](knowledge://clouds/aliyun/products/threatdetection/security-modules.md)。
- **计费方式**：必填 `PaymentType` 分预付费与按量付费两组大小写别名，常见示例 `Subscription` 与 `PayAsYouGo`；预付费必须配 `Period`，自动续费必须配 `RenewPeriod` 和 `RenewalPeriodUnit`。完整别名与联动条件见购买专题。
- **增值模块**：多数模块按「开关 + 数量/容量」成对购买，数量属性须先启用对应开关，且区间与步长须同时满足；开关值域不统一，见模块专题。
- **站点差异**：中国站与国际站的 `ProductType` 设置不同，购买时见购买专题。

## 关键约束与查询入口

- Instance 属性除 `Period`、`RenewPeriod` 为 integer 外均为 string；数据源输入属性均为 string。数量、容量与开关值按 ROS 类型写入，不要按 API/SDK 参数类型推断。
- 官方描述截断、前后矛盾或未覆盖的字段（如 `SasCspm` 步长、`RefreshOptions` 默认值），先查对应官方资源定义或 ROS `GetResourceType`（资源类型定义为全局，无需按地域遍历），不要推断缺失约束；线上官方定义与摘录不一致时以官方为准。

## 专题导航

- [购买与续费云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-purchase.md)：付费别名、预付费周期、自动续费联动、升降配、站点差异与输出引用。
- [开通增值防护模块](knowledge://clouds/aliyun/products/threatdetection/security-modules.md)：开关与数量联动、区间步长、版本限制与文档歧义。
- [查询与复用已有实例](knowledge://clouds/aliyun/products/threatdetection/instance-lookup.md)：过滤、刷新策略、输出子字段与同栈时序边界。

通用 ROS 模板结构与参数元数据规范见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) 与 [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
