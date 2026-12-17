# 迁移与更新既有云安全中心实例

返回[云安全中心产品入口](knowledge://clouds/aliyun/products/threatdetection/threatdetection.md)。新购、续费与升降配见[购买与续费云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-purchase.md)；增值模块开关与容量约束见[开通增值防护模块](knowledge://clouds/aliyun/products/threatdetection/security-modules.md)；只读复用见[查询与复用已有实例](knowledge://clouds/aliyun/products/threatdetection/instance-lookup.md)。更新性事实依据[官方实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-threatdetection-instance)；付费类型转换依据[官方购买说明](https://help.aliyun.com/zh/security-center/purchase-security-center)，退订影响依据[官方退订说明](https://help.aliyun.com/zh/security-center/refund-description)。

## 何时采用

需要把已有付费云安全中心实例的配置纳入 ROS 栈，或在已由 `ALIYUN::ThreatDetection::Instance` 管理的栈上调整配置时采用。决策目标是先分清哪些差异可随栈更新调整，哪些触及不可更新属性；避免把包年包月与按量付费互切当作普通变配，导致既有付费实例被替换、防护中断。栈内只引用已有实例而不改配置时，用数据源；需要新购或升降配时，先看购买专题。

## 官方更新性分界

官方实例定义中「必须」与「允许更新」是两列独立事实，不能互相推断：`PaymentType` 必填且不允许更新；`VersionCode` 必填但允许更新。官方页面只标注更新标志，未说明不可更新属性变化时 ROS 会拒绝、替换还是执行其他处理；执行前必须核对[ROS 更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)等变更预览和 ROS 官方文档，不要预设结论。

查证顺序：先以官方资源定义的「允许更新」列定位字段边界，再对照产品购买/退订文档确认业务影响，最后用 ROS 更改集核对本栈实际处理；三者冲突时，字段更新性以资源定义为准，具体保护行为以更改集和官方 ROS 文档为准。

按官方属性表的更新标志逐项归类：

- **不允许更新**：`PaymentType`、`ProductType`、`Period`、`ModifyType`。其中 `Period` 仅创建预付费实例时必填，`ModifyType` 只标注升配/降配；这些差异不能当作普通就地更新。
- **允许更新**：`VersionCode`、`BuyNumber`、`VCore`、`RenewalStatus`、`RenewPeriod`、`RenewalPeriodUnit`；以及 `ThreatAnalysis`、`ThreatAnalysisSwitch`、`SasSlsStorage`、`ContainerImageScan`、`ContainerImageScanNew`、`Honeypot`、`HoneypotSwitch`、`VulCount`、`VulSwitch`、`SasSdk`、`SasSdkSwitch`、`SasCspm`、`SasCspmSwitch`、`SasSc`、`SasWebguardOrderNum`、`SasWebguardBoolean`、`SasAntiRansomware`、`RaspCount`。
- 允许更新不等于可任意改：仍受版本限制、开关与数量配对、区间步长和自动续费联动约束；包年包月实例的版本与云蜜罐不支持直接降配，升降配须分别执行等产品级限制见购买专题；高级版自 2025-09-11 起新购与变更受官方限制，存量高级版实例不受影响。不要用产品文档反推具体字段的 ROS 更新标志。

## 迁移前检查清单

- **确认管理边界**：`ALIYUN::ThreatDetection::Instance` 会创建计费实例，不是只读导入工具；`DATASOURCE::ThreatDetection::Instances` 只读查询。若只需引用既有实例，不要为了取得输出而改用 Instance 新建；若要让栈管理配置，先确认现有栈资源和目标实例的对应关系。
- **记录现状**：核对 `InstanceId`、`PaymentType`、`VersionCode`、模块开关与容量、续费设置，并保留当前栈模板或控制台配置，便于逐项比较。
- **固定不可更新字段**：`PaymentType`、`ProductType`、`Period`、`ModifyType` 的模板值与实例当前状态保持一致（付费类型别名逐字使用）；迁移这一步不改变计费模式、站点与周期设置。
- **逐项标注差异**：按上一节把目标差异分为「允许更新」与「不允许更新」；官方页面未覆盖或后续修订的字段先查官方定义，核实前不提交栈更新。
- **可就地更新的差异**：核对模块开关与数量/容量配对、区间与步长、版本限制和自动续费联动；这些约束见模块与购买专题，不在迁移页重复。
- **触及不可更新字段的差异**：不要把包年包月与按量付费互切写成 `ModifyType` 升降配，也不要把站点或付费周期差异当作就地更新。先查看变更预览，再按下文核对产品侧的互斥和数据清理规则，确认变更路径。
- **提交前保护**：变更预览若显示会替换或删除既有付费实例，先确认防护、授权和计费的承接方案；不要直接提交普通栈更新。官方退订说明显示，统一售卖的版本与增值服务共用同一个实例 ID，退订该实例将失去全部统一售卖功能，且退订当天立即清除镜像安全扫描与 CI/CD 接入授权、日志分析数据、防勒索备份策略与备份数据，部分 SOC 数据在退订或到期 15 天后清除；规划任何可能释放原实例的路径时，先落实日志与备份的承接。更新后用 `Fn::GetAtt` 核对 `InstanceId` 与模块输出，若实例 ID 异常变化，停止后续清理并排查。

## 确认后的操作路径

- **只读复用**：既有实例满足需求且无需改配置时，使用数据源查询并引用 `InstanceIds` 或 `Instances`，不创建新实例。
- **仅调整允许更新字段**：保持实例资源逻辑 ID 不变，更新模板中相应属性，先执行变更预览确认没有替换，再提交栈更新；提交后核对 `InstanceId`。
- **既有实例尚未由栈管理**：不要用新建 Instance 资源冒充已有实例。先用数据源引用；若确需栈管理配置，按官方支持的迁移或导入能力评估，未核实前保持只读复用。

## 付费类型切换

- **互斥的按量付费功能转包年包月**：例如主机及容器安全，按[购买说明](https://help.aliyun.com/zh/security-center/purchase-security-center)与[计费 FAQ](https://help.aliyun.com/zh/security-center/billing-faq)先关闭相关按量服务，确认完全关闭后再新购。先核对受影响的功能和资产，落实所需日志与备份的承接、数据保留和防护空窗安排。确认关闭后，在购买页或已核实支持该目标配置的 ROS 创建路径开通包年包月，核对授权和受保护资产实际生效，再更新下游引用。关闭可能立即停止防护和清理数据，删除或替换旧 ROS 资源前也要检查更改集及清理影响。见[关闭按量付费服务](https://help.aliyun.com/zh/security-center/turn-off-pay-as-you-go-service)。
- **可分别计费的功能与产品自动切换**：不同且不互斥的功能可继续按原计费模式运行，按模块核对承接范围。官方购买说明列出的部分内置功能会在新购时自动关闭重叠的按量功能，按该功能的适用条件核对实际防护和计费结果，防止将此行为推广到其他功能或 ROS 创建路径。
- **包年包月转按量付费**：直接转换路径未核实。先按[退订说明](https://help.aliyun.com/zh/security-center/refund-description)确认授权、数据与计费的释放影响，再决定是否退订后新购。如果目标只是为峰值补足容量，可先评估购买专题中的混合计费方案。避免在既有实例上直接修改 `PaymentType`。

## 易错点

- 把 `PaymentType` 互切当作 `ModifyType` 升降配；`ModifyType` 只标注升配/降配，不覆盖付费类型转换。
- 只看「必须」列就推断更新性（必填的 `VersionCode` 允许更新，必填的 `PaymentType` 不允许）；以为只有 `PaymentType` 不可更新，漏看 `ProductType`、`Period`、`ModifyType` 同样标注为否。
- 跳过变更预览，直接在既有付费实例的模板上改不可更新属性。
- 转换付费类型期间让同一功能在包年包月与按量付费下叠加购买，违反官方互斥规则。
- 释放原实例前未规划防勒索备份与日志的承接；官方退订当天即清除相关数据。
- 用数据源「复用」却期待它能修改实例配置；数据源是只读资源。
- 把互斥功能的「先关闭、后新购」当成可并行迁移，或在未安排防护空窗、备份与恢复前关闭原服务。
