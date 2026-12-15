# 购买与续费云安全中心实例

返回[云安全中心产品入口](knowledge://clouds/aliyun/products/threatdetection/threatdetection.md)。增值模块组合见[开通增值防护模块](knowledge://clouds/aliyun/products/threatdetection/security-modules.md)；只引用已有实例见[查询与复用已有实例](knowledge://clouds/aliyun/products/threatdetection/instance-lookup.md)。约束依据[官方实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-threatdetection-instance)、配套 ROS `GetResourceType` 属性摘要与[官方购买说明](https://help.aliyun.com/zh/security-center/purchase-security-center)。

## 何时采用

需要新购付费实例、变更版本/规格或管理续费时使用 `ALIYUN::ThreatDetection::Instance`；它会直接创建计费实例。只引用已有实例时改用数据源。未要求的增值模块、续费策略或变配类型不必主动补齐。官方实例定义未列出网络类前置资源，不要为购买实例虚构 VPC、交换机等依赖。

## 必填项与站点差异

- `PaymentType`、`VersionCode` 为必填。
- 版本档位：`VersionCode` 的 AllowedValues 仍包含 `level3`（高级版），但官方购买说明自 2025-09-11 起不再支持为服务器新购或变更为高级版，存量高级版用户不受影响（[官方购买说明](https://help.aliyun.com/zh/security-center/purchase-security-center)）。版本语义见产品入口；选购或变更前先核对最新购买规则，不要仅依据 AllowedValues 判断业务可购性。
- `ProductType`：仅中国站需要设置为 `sas`，国际站不设置。官方资源定义的约束栏未给该属性列出 AllowedValues，这句站点适用说明不是取值白名单；不要据此为参数自造 `AllowedValues`（例如只留 `sas`），否则会让国际站不设置该属性的用法无法表达。确需限制取值时，先核对官方完整定义或明确的业务约束。

## 付费方式：两组别名，逐字映射

`PaymentType` 取预付费与按量付费两组大小写别名，拼写区分大小写，不要自造写法。同一字段有两类依据，用途不同：

- [官方实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-threatdetection-instance)描述栏按计费模式列举形式：按量付费含 `PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`POSTPAY`（常见示例 `PayAsYouGo`）；包年包月含 `Subscription`、`PrePaid`、`PrePay`、`Prepaid`、`PREPAY`（常见示例 `Subscription`）。这是描述性枚举，不当作模板参数校验白名单。
- 配套的 ROS `GetResourceType` 属性摘要中，`PaymentType` 约束栏 AllowedValues 在上述拼写之外还列出 `postPaid`、`prePaid`，合计 13 个取值：按量付费系为 `PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`POSTPAY`、`postPaid`；预付费系为 `Subscription`、`PrePaid`、`PrePay`、`Prepaid`、`PREPAY`、`prePaid`。

为模板参数声明 `AllowedValues` 时，按经核实的约束栏/schema 清单逐字映射；描述栏列举较少不代表约束栏多出的取值无效，不要据此裁剪。若后续官方资源定义与 `GetResourceType` 返回值仍不一致，先核对当前来源再定稿，不要把任一清单臆断成唯一全集。

## 计费模式选择与互斥

- 包年包月：按月或年一次性支付，成本固定，适合业务长期稳定、有固定预算的场景；创建时必须配 `Period`。
- 按量付费：按实际使用量结算，适合弹性伸缩、短期使用或频繁变更的场景。
- 混合计费（弹性防护）：以包年包月套餐为基础，超出额度部分按量结算、两者独立计费，适合长期稳定但偶有增量的场景；它是产品侧计费模式，不是 `PaymentType` 的第三个取值，ROS AllowedValues 仍只有上两组别名。
- 互斥规则：包年包月版本（防病毒版、高级版、企业版、旗舰版）与按量付费「主机及容器安全」服务只能二选一；同一增值功能也不能在包年包月与按量付费下同时叠加购买；不同功能模块可分别选择计费模式，不要为互斥能力重复建实例叠加购买。
- 计费模式不能直接互转：官方明确按量付费服务无法直接转为包年包月，需先关闭相关服务再新购包年包月。更新既有实例的完整决策见[迁移与更新既有云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-migration.md)。
- 资源包额度用尽或到期后，若未关闭对应按量付费开关，系统会自动转按量计费且不停止服务，注意此类计费变化（[计费说明](https://help.aliyun.com/zh/security-center/billing-overview)）。

## 预付费周期与自动续费

- `Period`（integer，条件必填）：创建包年包月实例时必须设置；单位为月，按年付费产品须填 12 的整数倍。按量付费不触发该条件必填。
- `RenewalStatus`：AllowedValues `AutoRenewal`（自动续费）/ `ManualRenewal`（手动续费），官方默认 `ManualRenewal`，不启用自动续费时无需显式写入。
- 设为 `AutoRenewal` 时必须同时设置 `RenewPeriod`（integer，官方描述单位为月）与 `RenewalPeriodUnit`（AllowedValues `M` 月 / `Y` 年），漏写任一项都会导致条件必填缺失。`RenewPeriod` 与 `RenewalPeriodUnit` 的组合语义以官方定义为准，不要自行推断年付时的换算。

## 变配与授权规模

- `ModifyType`：AllowedValues `Upgrade`（升配）/ `Downgrade`（降配），用于变配场景。产品级升降配限制见[官方升降配文档](https://help.aliyun.com/zh/security-center/upgrade-and-downgrade-security-center)（面向包年包月实例）：云安全中心版本与云蜜罐不支持直接降配，需降低时通过续费变配预约下一订单周期；升配按剩余有效时长补差价，降配按规则退款；同时需要升配与降配时须分别执行；账号存在未生效的续费变配订单时无法操作升降配。付费类型互切不是升降配，更新既有实例时先见[迁移与更新既有云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-migration.md)。
- `BuyNumber`（保有服务器台数）、`VCore`（核数）按需以 string 写入；官方实例定义未给出区间或步长，填写具体限制前核对官方资源定义，不要自造范围。官方降配规则还要求：保有服务器台数最少与已绑定授权数一致，全量购买方式下降配后台数与核数不低于账号下实际数量。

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
- 按描述栏或页面正文裁剪约束栏已列出的 `PaymentType` 别名，漏掉 `postPaid`、`prePaid`。
- 把 `ProductType` 的站点适用说明当作取值白名单，为参数自造 `AllowedValues`。
- 为同一功能同时创建包年包月与按量付费实例叠加购买，违反互斥规则。
- 对清单外的属性名使用 `Fn::GetAtt`，或把 `InstanceId` 当创建输入写入。
