# 购买与续费云安全中心实例

增值模块组合见[开通增值防护模块](knowledge://clouds/aliyun/products/threatdetection/security-modules.md)；只引用已有实例见[查询与复用已有实例](knowledge://clouds/aliyun/products/threatdetection/instance-lookup.md)。约束依据[官方实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-threatdetection-instance)。

## 何时采用

需要新购付费实例、变更版本/规格或管理续费时使用 `ALIYUN::ThreatDetection::Instance`；它会直接创建计费实例。只引用已有实例时改用数据源。未要求的增值模块、续费策略或变配类型不必主动补齐。官方实例定义未列出网络类前置资源，不要为购买实例虚构 VPC/交换机等依赖。

## 必填项与站点差异

- `PaymentType`、`VersionCode` 为必填。版本档位语义见产品入口。
- `ProductType`：仅中国站需要设置为 `sas`，国际站不设置。

## 付费方式：两组别名，逐字使用

`PaymentType` 的官方 AllowedValues 是预付费与按量付费两组大小写别名，取值须逐字落在清单内，不要自造其他大小写写法：

- 按量付费系：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`POSTPAY`、`postPaid`，常见示例 `PayAsYouGo`。
- 预付费（包年包月）系：`Subscription`、`PrePaid`、`PrePay`、`Prepaid`、`PREPAY`、`prePaid`，常见示例 `Subscription`。

## 预付费周期与自动续费

- `Period`（integer，条件必填）：创建包年包月实例时必须设置；单位为月，按年付费产品须填 12 的整数倍。按量付费不触发该条件必填。
- `RenewalStatus`：AllowedValues `AutoRenewal`（自动续费）/ `ManualRenewal`（手动续费），官方默认 `ManualRenewal`，不启用自动续费时无需显式写入。
- 设为 `AutoRenewal` 时必须同时设置 `RenewPeriod`（integer，官方描述单位为月）与 `RenewalPeriodUnit`（AllowedValues `M` 月 / `Y` 年），漏写任一项都会导致条件必填缺失。`RenewPeriod` 与 `RenewalPeriodUnit` 的组合语义以官方定义为准，不要自行推断年付时的换算。

## 变配与授权规模

- `ModifyType`：AllowedValues `Upgrade`（升配）/ `Downgrade`（降配），用于变配场景。具体变配限制官方资源定义未展开，使用前核对官方文档。
- `BuyNumber`（保有服务器台数）、`VCore`（核数）按需以 string 写入；官方摘要未给出区间或步长，填写具体限制前核对官方资源定义，不要自造范围。

## 输出引用

`Fn::GetAtt` 的合法输出属性为以下清单（据官方资源定义核对），常用 `InstanceId`、`CreateTime`：

```
BuyNumber, ContainerImageScan, ContainerImageScanNew, CreateTime, Honeypot,
HoneypotSwitch, InstanceId, PaymentType, RaspCount, RenewPeriod,
RenewalPeriodUnit, RenewalStatus, SasAntiRansomware, SasCspm, SasCspmSwitch,
SasSc, SasSdk, SasSdkSwitch, SasSlsStorage, SasWebguardBoolean,
SasWebguardOrderNum, ThreatAnalysis, ThreatAnalysisSwitch, VCore,
VersionCode, VulCount, VulSwitch
```

最短片段：`{"Fn::GetAtt": ["<实例资源逻辑ID>", "InstanceId"]}`。

- `InstanceId` 是输出属性，不是创建时的输入 `Properties`。
- 对该资源使用 `Ref` 的返回值语义官方资料未覆盖，需要时查官方文档或 ROS `GetResourceType` 确认；获取具名属性值用 `Fn::GetAtt`。

## 易错点

- 预付费漏写 `Period`；`AutoRenewal` 漏写 `RenewPeriod` / `RenewalPeriodUnit`。
- 把 `PaymentType` 别名当作大小写不敏感，自造写法。
- 对清单外的属性名使用 `Fn::GetAtt`，或把 `InstanceId` 当创建输入写入。
