# 迁移 SelectDB 实例配置并保护既有实例

本专题适用于 `ALIYUN::SELECTDB::DBInstance` 实例已创建并承载数据或业务，想通过修改资源栈模板变更其规格、缓存、付费类型、引擎版本、网络、密码、白名单、连接地址或标签的场景。产品入口与症状分诊见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)；字段与计费条件见[配置 SelectDB 实例约束与生效条件](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)，规格与网络规划见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)，本专题不重复必填属性与计费内容。

## 结论：已核实属性不能按原地更新处理

按 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)的属性表，当前已展示属性的“允许更新”列均为“否”：必填的 `CacheSize`、`ChargeType`、`DBInstanceClass`、`EngineVersion`、`VpcId`、`VSwitchId`、`ZoneId`，以及可选的 `AccountPassword`、`SecurityIPList`、`ConnectionString`、`DBInstanceDescription`、`Engine`、`Period`、`ResourceGroupId`、`UsedTime`、`Tags`（整体及 `Tags` 内的 `Key`）。创建时能填写这些属性，不代表它们支持原地更新；修改模板中这些属性再发起资源栈更新，不是受支持的配置变更途径，不要据此对在用实例发起栈更新。

资源定义摘录在 `Tags` 子属性表的 `Value` 行处截断；`Tags.Value` 及截断处之后内容的更新能力不据此断言，需要变更时逐项回读当前官方资源定义的“允许更新”列，也不要把上述结论外推到其他资源类型。

## 决策步骤

1. **逐属性核对**：把本次要改的每个属性对照官方资源定义的“允许更新”列逐一确认，不凭“创建时支持该属性”或其他资源支持更新来类推。
2. **全部为“否”时不走栈更新**：先按下文“产品侧变更途径与限制”确认本次变更能否在实例或集群上直接完成；未列出的变更按[云数据库 SelectDB 版产品文档](https://help.aliyun.com/zh/selectdb/)核实，不要因 ROS 创建属性存在就假定产品侧支持。产品侧变更不会自动改写栈模板，后续栈操作前先评估模板记录与实例实态的偏差。
3. **确需更换实例时先迁移**：产品侧途径不能满足，或变更涉及网络、计费、版本等不可更新的创建输入时，按下文顺序走新建实例加迁移的路径，不要改原栈模板强行更新。
4. **已发起更新并失败时**：先核对资源栈与实例的实际状态（实例是否仍在、是否已回到更新前状态、连接是否可用），回滚结果与数据完整性以实际状态为准，不假定失败必然无损；再回到第 1 步逐属性核对，改走产品侧途径或新建实例加迁移，不要为让更新通过而开启替换更新、关闭删除保护或放宽资源栈策略，也不要对在用实例反复重试同一次更新。

## 产品侧变更途径与限制（已核实）

下列途径直接作用于实例或实例内集群，不经过资源栈更新；未列出的变更不要假定产品侧支持。

- **IP 白名单**：控制台「实例详情 > 数据安全 > 白名单分组」修改或新建分组，也可调用 [ModifySecurityIPList](https://help.aliyun.com/zh/selectdb/api-selectdb-2023-05-22-modifysecurityiplist)。按[设置白名单](https://help.aliyun.com/zh/selectdb/configure-ip-address-whitelist)：`default` 分组不可删除、初始仅含 `127.0.0.1`；单个实例最多 200 个 IP 地址或地址段，单个分组最多 50 个；新增、修改或删除约 1 分钟生效；官方说明设置白名单不影响实例正常运行；`0.0.0.0/0` 等于放通全部来源，属高风险设置。创建属性 `SecurityIPList` 的列表长度上限与该产品侧配额不是同一口径，白名单容量以白名单文档为准。
- **admin 密码**：控制台「实例详情」右上角「重置账号密码」，见[重置实例 admin 密码](https://help.aliyun.com/zh/selectdb/reset-the-instance-admin-password)；密码规则与 schema 差异见[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。该文档未说明重置对既有连接的影响，切换前同步下游凭据并自行验证。
- **计算资源与缓存**：产品侧对象是实例内的 BE 集群，不是 ROS 实例属性。按[变更集群配置](https://help.aliyun.com/zh/selectdb/cluster-configuration)在「实例详情 > 集群管理 > 目标集群 > 伸缩 > 手动伸缩」调整：计算资源与缓存空间可同时伸缩，也可单独伸缩（另一项保持当前规格）。前提为实例与目标集群均处于运行中、账号无未支付订单；每次伸缩约 10 分钟，集群状态由「变配中」回到「运行中」才算完成；过程中可能短暂不支持读写，建议业务低峰执行；缩容缓存会淘汰超出目标空间的缓存数据，部分请求响应时间可能抖动。分时弹性伸缩仅按量付费集群支持，策略开启时不支持手动伸缩，执行规则时缓存随计算资源同比例变化或取目标规格的缓存下限。
- **缓存口径**：集群缓存空间以 GB 计（4/8/16/32 核最小 100 GB，64 核及以上最小 `100 GB×核数/32`，最大为核数的 500 倍），与创建属性 `CacheSize`（现有资料未说明单位）不是同一口径，不要把产品侧目标值直接回填模板，也不要据此认为栈内原地更新可行。
- **网络、计费与版本**：`VpcId`、`VSwitchId`、`ZoneId`、`ChargeType`、`EngineVersion` 等创建输入没有已核实的产品侧原地变更途径，按下文新建实例加迁移处理。

## ROS 更新行为：已核实的通用结论

- 官方[更改集说明](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)明确：更改集不检查“是否将更新不支持更新的资源”，这类情况会导致资源栈更新失败；更新失败后 ROS 会尝试把资源回滚到原始状态。
- 替换更新须显式开启：[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 与 [CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset) 的 `ReplacementOption` 默认 `Disabled`（不允许替换更新），显式设为 `Enabled` 才允许替换更新，完整取值以官方 API 文档为准；该参数决定的正是“变化的属性不支持修改更新（资源物理 ID 不变）时，是否使用替换更新”。修改更新的优先级高于替换更新，`CreateChangeSet` 的该参数仅在更改集类型为 `UPDATE` 时生效；控制台更新流程也须显式开启「启用替换更新」开关。
- 综合上述官方结论：默认（`Disabled`）时，修改不可更新属性会使栈更新失败并尝试回滚，不会静默替换实例；只有显式开启替换更新，这类修改才触发删除重建。两种结果都不是原地配置变更，不要指望经栈更新原地生效，具体报错信息以实际返回为准。
- [替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)会删除资源后重新创建，新资源物理 ID 发生变化。对承载数据的实例，这意味着旧实例被删除，`DBInstanceId`、`VpcConnectionString` 随之变化并影响下游引用；不要把开启替换更新当作配置变更手段。
- 任何栈更新前，先用[更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)预览是否会删除或替换关键资源，确认影响后再执行，不要直接更新生产栈。

## 更换实例的迁移与既有实例保护顺序

1. **盘点与保护**：梳理既有实例的数据、账号、白名单、连接地址与下游依赖；迁移验证完成前保留既有实例与数据，不先删除或释放，也不在原栈上启用替换更新。
2. **并行新建目标实例**：必填属性与计费条件按[配置 SelectDB 实例约束与生效条件](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)核对，网络依赖与规格可售性按[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)核对，新旧实例并行存在。
3. **数据迁移**：按[产品操作文档](https://help.aliyun.com/zh/selectdb/)选择迁移或同步方式，并核对数据完整性。
4. **访问与连接切换**：新实例的密码与白名单按[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)配置；下游改用新实例的连接地址（输出 `VpcConnectionString`），业务验证通过后再切换流量。
5. **旧实例处置**：确认业务稳定并留存备份后再决定释放；预付费实例先核实产品计费与退订规则，不臆断退费结果。

## 删除保护与资源栈策略的通用写法

- **栈级**：`DeletionProtection` 取 `Enabled`（开启）或 `Disabled`（默认，关闭），创建资源栈时可设置；已有资源栈可在控制台开关，或通过 [SetDeletionProtection](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-setdeletionprotection) 修改。开启后资源栈删除操作被阻止；官方文档未说明它是否拦截替换更新导致的资源删除，不要把它当作替换保护。嵌套资源栈的删除保护由父资源栈决定，不能单独修改。操作见[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)。
- **资源级**：资源的 `DeletionPolicy` 设为 `Retain`，可在删除资源栈或从栈中移除资源时保留资源本身，见[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)与[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)（后者明确“使用DeletionPolicy属性，您可以选择在删除资源栈或移除资源时是否保留该资源”）；官方文档未证实 `Retain` 在替换更新中保留旧实例，不要把它当作替换更新的防删保证。
- **资源栈策略**：[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)仅在资源栈更新过程中生效，用于防止意外更新特定资源，不是访问控制；`Deny` 语句覆盖 `Allow`，策略未显式允许的更新默认拒绝。保护在用实例时对其逻辑 ID 写 `Deny`，动作如 `Update:Modify`、`Update:Delete` 或 `Update:*`；`Update:Replace` 为保留值，文档注明暂不支持替换功能，不要依赖它做保护。确需更新受保护资源时，在更新期间指定临时覆盖策略（`StackPolicyDuringUpdateBody` 或 `StackPolicyDuringUpdateURL`，见 [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)），临时策略仅在本次更新期间生效，不永久改变资源栈策略，不要为通过变更随手覆盖保护。
- 执行任何更新前，核对栈的删除保护与资源栈策略状态，确认承载数据实例的逻辑 ID 在保护范围内；变更过程中的创建、连接或引用报错按[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)处理，不要对在用实例反复重试更新。
- 保护措施不会把不可更新属性变成可原地更新；配置变更仍按上文分诊。
