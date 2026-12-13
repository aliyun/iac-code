# 配置迁移与既有实例保护

面向已投产的 RocketMQ 5.x 实例：改 `ALIYUN::ROCKETMQ5::Instance` 配置前，先判定变更属于原地更新、新建实例并行迁移，还是先调整栈管理方式，再动模板。返回[消息队列RocketMQ版产品入口](knowledge://clouds/aliyun/products/rocketmq/rocketmq.md)；创建期选型见[创建 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/create-instance.md)，复用查询见[查询已有 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)。

## 何时采用

- 评估实例是否继续由当前 ROS 栈管理，还是保留实例、改由数据源或调用方传入 ID 复用。
- 任何可能触发实例替换的栈更新开始前，先完成本页的保护检查；生产实例不应随栈更新被替换释放。

## 属性更新矩阵与逐项判定

[官方 Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)给出属性级更新矩阵：

- **允许更新（可原地生效）**：`InternetInfo`（公网开关、带宽、白名单）、`ProductInfo`（消息收发规格、突发弹性、保留时长等）、`InstanceName`、`Remark`。
- **不允许更新（创建后固定）**：`SeriesCode`、`SubSeriesCode`、`VpcInfo`、`PaymentType`、`Period`、`PeriodUnit`、`AutoRenew`、`AutoRenewPeriod`、`ResourceGroupId`。

按业务变更判定：

- **公网开关、带宽、白名单（`InternetInfo`）**：原地更新。变更前核对客户端出口与公网下行费用。
- **消息规格、突发弹性、保留时长（`ProductInfo`）**：原地更新。目标规格先确认在该地域与该系列可售，弹性与存储费用随规格变化。产品侧升降配规则见[实例升降配](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/modify-instance-configurations)：包年包月升配按剩余周期补差价、降配退差价，按量付费变更后立即按新规格计费；生效时可能出现秒级瞬断与消息重复，客户端需有重试与幂等处理，变更期间避免创建/删除 Topic 等管理操作。Serverless 实例不支持修改主系列类型与消息收发规格。
- **实例名称、备注（`InstanceName`、`Remark`）**：原地更新，不影响客户端接入。
- **主系列升级**：官方定义说明主系列创建后只支持单向升级（`standard` → `professional` → `ultimate`，标准版 → 专业版 → 铂金版），不支持降级。ROS 矩阵将 `SeriesCode` 标为不允许更新，产品支持升配不等于改模板属性即可升配；产品侧变更后模板与现状不一致，后续栈更新前先用更改集确认动作，必要时把实例改为保留/复用管理，避免模板回改或替换实例。
- **主系列降级、更换子系列（`SubSeriesCode`，含 Serverless 与非 Serverless 互转）、更换 VPC/交换机（`VpcInfo`）**：栈内改参数无法完成，只能新建目标配置的实例并行迁移，切流后再释放旧实例。
- **按量付费与包年包月互切（`PaymentType`）**：不允许更新，栈内没有计费切换路径。产品侧仅支持按量付费转包年包月：实例须处于运行中，转换不改变实例 ID 与接入点、不影响消息收发；转换后消息收发计算规格转为预付，存储、公网访问与弹性 TPS 费用仍按量后付费，见[按量付费转包年包月](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/change-the-billing-method-from-pay-as-you-go-to-subscription)。包年包月转按量付费不支持，只能新建按量实例迁移或保留既有实例。
- **购买时长与续费（`Period`、`PeriodUnit`、`AutoRenew`、`AutoRenewPeriod`）**：不能靠栈更新调整；续费与自动续费在控制台续费管理入口处理，具体规则以官方计费与续费文档为准，不要试图改模板续期或退订。
- **资源组归属（`ResourceGroupId`）**：不允许更新，调整归属不要靠改模板该属性。

直接修改不可更新属性不会按普通更新生效。ROS 的[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)在属性不支持直接修改时删除资源后重新创建，物理 ID 随之变化：对实例意味着旧实例被释放、`InstanceId` 与接入点全部改变，旧实例上的消息与元数据随之丢失。生产实例不要用替换更新完成上述变更。

对任一变更逐项判定，三选一：

1. **原地更新**：目标属性在允许更新集合内（公网信息、消息规格、实例名称、备注）→ 直接栈更新，先预览确认无替换。
2. **新建实例并行迁移**：业务确实需要降级主系列、更换子系列、网络，或包年包月转按量 → 新建目标配置的实例，新旧并行运行，完成元数据与流量迁移后再释放旧实例。
3. **先调整栈管理方式**：实例必须保留且不能承受替换（如产品侧升配、按量转包月后继续复用）→ 先评估删除策略、把实例移出栈生命周期（改由数据源查询或调用方传入 ID 复用），再执行后续变更；不要先改不可更新属性再补救。

## 新建并行迁移，还是保留复用

- **新建并行迁移**：系列、子系列、网络或计费不满足要求且产品侧不支持该变更时，在同栈或新栈创建目标配置的新实例（可继续由 ROS 管理），新旧并行，客户端切换完成后再下线旧实例。
- **保留复用**：变更可由产品侧/费用侧完成（主系列升配、按量转包月、续费），或实例作为共享基础设施不应随栈释放时，保留既有实例，先按下节调整栈管理方式，再改用 `DATASOURCE::ROCKETMQ5::Instance` 只读查询或调用方传入实例 ID。
- **成本方案**：付费类型不能原地切换，“先按量试跑、再转包年包月”要么走产品侧转换并评估模板漂移，要么创建前定好计费方案。比较时计入新实例费用、双跑期开销、迁移与数据保留成本，以及包年包月的预付剩余时长；退订规则以官方计费文档为准，不要只比单价。

## 迁移前核对清单

- **目标组合可售**：在目标地域确认 `SeriesCode`/`SubSeriesCode` 组合与 `ProductInfo` 规格可售，`ultimate` 只能搭配 `cluster_ha`，Serverless 为独立子系列；完整组合与售卖状态以[实例规格与选型](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/instance-specifications)和售卖页为准。
- **现状与到期核对**：迁移窗口和旧实例释放时机按实例现状决定，用[查询专题](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)的数据源读取 `Status`（产品侧按量转包月要求实例运行中）、`SeriesCode`/`SubSeriesCode`/`PaymentType`（与模板声明比对漂移）、`ExpireTime` 与 `ReleaseTime`（包年包月旧实例的到期与释放安排），字段含义以[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-rocketmq5-instance)为准。
- **网络连通**：新实例的 VPC、交换机与客户端网络连通，公网接入与白名单按需配置。
- **元数据准备**：Topic、消费组、ACL 等不会随实例自动迁移，实例是元数据的隔离边界；需在新实例预先创建并逐项核对命名、权限与配额（本目录不覆盖这些资源类型，需另行编排）。
- **接入点切换**：新实例使用新的 `InstanceId` 与接入点，同栈创建时从实例资源的 `InternetEndpoint`、`VpcEndpoint` 输出获取；安排生产者、消费者分批切换、双跑观测与回退方案，不要复用旧接入点。
- **消息与位点**：历史消息与消费位点保留在旧实例，不会随新实例自动出现；确认旧实例堆积已消费完成，或业务可接受丢弃/重放。
- **旧实例释放时机**：确认客户端全部切换、无生产与消费流量、积压消费完成或满足消息保留期要求、监控告警与下游全部切换后再释放；旧实例释放后历史消息不可再读取；包年包月旧实例的到期与退订影响另核计费文档。
- **栈内引用同步**：引用旧实例 ID 的下游资源与输出改指新实例或外部参数，避免旧实例释放后引用悬空。

## 栈更新时保护既有生产实例

- **变更前先预览**：用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览本次更新是否会删除或替换实例，确认每项变更是修改还是替换；出现替换即停止直接更新，回到上面的判定。不要在生产栈上直接修改不可更新属性“试一试”，先在非生产栈或更改集验证。
- **删除策略**：`DeletionPolicy` 决定从栈中移除资源或删除资源栈时是否保留资源本体；未设置或为 `Delete` 时，把资源定义从模板移除会连同释放实例，设为 `Retain` 则仅移出栈、保留实例，见[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)。
- **保留实例的操作路径**：先把实例资源的 `DeletionPolicy` 更新为 `Retain`，再从模板移除实例资源及其引用，改用数据源或调用方传入 ID；直接删除资源定义会让生产实例随栈更新被释放。`Retain` 只防删除，不防替换本身：替换仍会新建实例、改变接入点，旧实例脱管后继续计费，需另行安排回收；不要把 `DeletionPolicy` 当作允许替换更新的理由。
- **栈级保护**：生产实例所在栈可评估[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)防止整栈误删，嵌套栈需在父栈上操作。也可评估[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)：未设置时允许更新所有资源，设置后默认拒绝未显式允许的更新，可在更新过程中保护关键资源。
- **条件开关不等于保护**：把资源的 `Condition` 从成立改为不成立，更新时可能按删除处理；用条件跳过生产实例前先确认删除策略与引用一致性。

## 易错边界

- 把 `SeriesCode` 升级、`PaymentType` 切换、`VpcInfo` 调整当成普通参数热更新。
- 产品侧升配/转包月后不核对模板漂移，后续栈更新可能把实例替换回旧配置；变更前先用数据源比对现状，见[查询专题](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)。

## 官方资料

- [ALIYUN::ROCKETMQ5::Instance 资源定义（属性更新矩阵）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)
- [DATASOURCE::ROCKETMQ5::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-rocketmq5-instance)
- [实例升降配](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/modify-instance-configurations)
- [按量付费转包年包月](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/change-the-billing-method-from-pay-as-you-go-to-subscription)
- [实例规格与选型](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/instance-specifications)
- [如何替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)
- [使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)
- [从资源栈中移除资源（DeletionPolicy）](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)
- [启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)
- [如何使用资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)
