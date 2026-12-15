# 查询已有 RocketMQ 5.x 实例

产品入口与核心选择见[消息队列RocketMQ版（RocketMQ 5.x）产品入口](knowledge://clouds/aliyun/products/rocketmq/rocketmq.md)。

## 何时采用

- 只需要读取已有实例的状态、规格、网络、配额或计费信息，且不应创建新实例时，使用 `DATASOURCE::ROCKETMQ5::Instance`。
- 同一资源栈内先创建实例再查询时，数据源引用实例资源输出，形成“创建完成后再查询”的依赖；跨栈或复用外部实例时，由调用方提供实例 ID。
- 已投产实例需要变更配置但不应随栈释放，或需要把栈内创建改为复用既有实例（例如产品侧完成升配或转包年包月后保留实例）时，先按[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)完成变更判定并安全移出栈管理，再用本数据源或调用方传入实例 ID 承接引用。
- 资源栈更新时需要重新读取实例现状时，再评估 `RefreshOptions`；不需要刷新或希望结果保持固定快照时，不要盲目开启刷新。
- **变更前核对现状与漂移**：产品侧升配、转包年包月或续费后，模板声明可能与实例现状不一致。用本数据源读取 `SeriesCode`、`SubSeriesCode`、`PaymentType`、`ProductInfo`、`NetworkInfo`，与模板声明逐项比对，再判定属于原地更新、新建实例并行迁移还是先调整栈管理方式，判定见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)。数据源只读，不能据其输出修改实例；要在栈更新时重读现状需先评估 `RefreshOptions`。

## 输入与依赖

- `InstanceId` 必填，且必须指向已经存在的实例。
- 查询同栈创建的实例时，`InstanceId` 引用实例资源的 `InstanceId` 输出（`Fn::GetAtt`）。这会让数据源等待实例创建完成后再解析，适用于[创建 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/create-instance.md)后的观测与后续配置。
- 查询外部实例时，`InstanceId` 引用已声明的 String 参数（`Ref`）或使用字面量实例 ID。此时数据源不依赖栈内实例资源，也不会接管实例生命周期。
- `RefreshOptions` 常见取值为 `Never`、`Always`：`Never` 表示资源栈更新时不刷新数据源，`Always` 表示更新时重新查询。默认值和完整刷新语义以[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-rocketmq5-instance)为准；实例状态频繁变化时，应先明确是否需要更新时重读。

## 输出选择

官方资源定义给出的可用 `Fn::GetAtt` 输出按用途分组如下：

- 实例与系列：`InstanceId`、`InstanceName`、`SeriesCode`、`SubSeriesCode`。
- 状态与时间：`Status`、`CreateTime`、`StartTime`、`UpdateTime`、`ExpireTime`、`ReleaseTime`。
- 配置与容量：`ProductInfo`、`NetworkInfo`、`ExtConfig`、`Software`、`InstanceQuotas`、`TopicCount`、`GroupCount`。
- 计费与归属：`PaymentType`、`CommodityCode`、`ServiceCode`、`Bid`、`UserId`、`ResourceGroupId`、`Remark`、`Tags`。
- 访问控制与账号：`AclInfo`、`AccountInfo`。

`InternetEndpoint`、`VpcEndpoint` 只能从 `ALIYUN::ROCKETMQ5::Instance` 获取；`Status`、`Bid`、`NetworkInfo` 等查询字段只属于本数据源。端点用于客户端接入，状态与配额用于实例观测，两者来源不同，不能互相替代。

`AccountInfo`、`AclInfo`、`ExtConfig`、`InstanceQuotas`、`NetworkInfo`、`ProductInfo`、`Software`、`Tags` 为对象或列表。需要取子字段时，先查官方数据源定义确认完整属性路径，不要从 API 或 SDK 返回参数推断 ROS 层级。

## 易错边界

- 数据源不会创建实例，也不能修复不存在或已释放的实例；`InstanceId` 指向不存在资源时应先处理实例来源，而不是调整数据源。
- 实例资源与数据源的输出集合不同，引用前先确认属性属于目标资源类型的输出清单，避免把查询字段用于实例资源或从数据源取接入点域名。
- 使用条件跳过数据源时，引用该数据源的栈输出或后续资源应保持一致条件，避免资源被跳过后引用仍被解析。
- `AccountInfo`、`AclInfo`、`NetworkInfo` 等查询结果可能包含账号、访问控制或网络信息；直接暴露到栈输出前先确认不含敏感值。
- 完整嵌套结构、组合约束与版本差异以官方资源定义和 ROS schema 为准；摘录不完整时不要推断缺失字段。

## 官方资料

- [DATASOURCE::ROCKETMQ5::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-rocketmq5-instance)
- [ALIYUN::ROCKETMQ5::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)
