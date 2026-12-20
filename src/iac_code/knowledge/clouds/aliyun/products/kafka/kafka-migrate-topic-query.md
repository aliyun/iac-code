# 迁移 Topic 查询基线与切换前核对

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：业务准备从既有 Kafka 实例迁到新实例，需要在切换客户端前比较同一业务 Topic 在源、目标实例的分区数、存储引擎与服务状态。本页只处理 `DATASOURCE::KAFKA::Topics` 在迁移核对中的只读绑定、返回字段与刷新边界；Topic 创建、分区修改、日志清理策略变更、数据迁移与客户端切换执行不是该数据源能力，须另查[官方产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)和支持的变更方式。

## 查询定位不是配置迁移

[官方 Topic 数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)要求 `InstanceId` 与 `Topic` 同时作为必填、允许更新的定位输入；`RefreshOptions` 可选，未写默认 `Never`，可选 `Always`。据此先固定边界：

- 更新 `InstanceId` 或 `Topic` 只改变数据源声明的查询定位；是否随栈更新重新读取还受 `RefreshOptions` 控制。它不会创建 Topic、修改分区、同步配置或复制消息，把旧查询的定位绑定直接改成新实例不等于完成 Topic 配置迁移。
- `RefreshOptions` 只决定栈更新时是否重新读取数据源。`Always` 会在栈更新时重新查询，但这不能证明配置或数据已经迁移；`Never` 下看到旧值只说明未刷新，不能推断云端未变化。
- 数据源是只读查询，不接管源实例、源 Topic、目标实例或目标 Topic 的生命周期。若源实例由 `ALIYUN::KAFKA::Instance` 或其他栈资源管理，生命周期仍由那些资源与明确变更决定；若源实例在栈外，仍归云端与既有管理流程。
- 输出经 `Fn::GetAtt` 读取本资源的 `Topics` 列表；`PartitionNum`、`LocalTopic`、`StatusName` 等是列表项返回字段，不能搬进 `Properties` 当输入，也不能把输入参数当作迁移后的返回值。

## 源与目标绑定分离

比较源、目标时保留两条明确、互不覆盖的查询定位，而不是把一个查询资源当成“先查源、后查目标”的开关：

- 源基线：保留原 `InstanceId` 与 `Topic` 绑定、资源逻辑 ID 和输出。源实例在栈外时继续绑定源实例 ID 参数；源实例在同栈时继续引用原实例资源输出。不要为了“迁移”直接把源查询的 `InstanceId` 改成目标 ID。
- 目标核对：单独声明目标实例 ID 与 Topic 名称，必要时使用独立的参数、逻辑 ID 与输出。目标实例为同栈新建实例时，可用 `Fn::GetAtt` 取该实例资源的 `InstanceId` 建立依赖；Topic 名称仍须显式给出，不能由实例资源输出推断。
- 即使源与目标使用同名 Topic，也分别写清两边绑定。不要用一个会随切换变化的“当前实例”参数同时充当源与目标，除非该参数就是明确设计的切换开关，且源基线已经另行保存。
- 同名 Topic 在不同实例中是不同对象。先核对两侧返回的 `InstanceId` 与 `Topic` 确认读到的确实是计划比较的源与目标，再比较其他字段。
- 源查询至少保留到比较、切换决策和回退窗口完成。仅把查询定位改到目标后，不应再把当前栈输出当作源基线；需要重新比较时应再次按源绑定查询，不能把目标输出当作历史源值。
- 实例不可原地更新字段的迁移规划见[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)；实例级配置、接入点与网络位置核对见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。本页的 Topic 查询核对不替代实例创建、变更、数据迁移或客户端切换。

## 切换前核对顺序

1. 固定源基线：确认源查询绑定包含源 `InstanceId` 与源 `Topic`，记录 `Topics` 列表中用于比对的返回字段；目标绑定尚未切换或覆盖该基线。
2. 单独读取目标：确认目标查询绑定包含目标 `InstanceId` 与同一业务 Topic 名称，读取其 `Topics` 列表，不把目标输入参数当作结果。
3. 比对会影响业务行为的返回字段：至少核对 `PartitionNum`（分区数量）、`LocalTopic`（存储引擎）与 `StatusName`（服务状态名称）。其他返回字段是否纳入迁移核对按业务影响决定，归属与完整列表见[核对已有 Topic 分区与存储引擎](knowledge://clouds/aliyun/products/kafka/kafka-query-topics.md)。
4. 明确刷新条件：若源或目标需要随本次栈更新读取最新查询值，按各自查询资源显式设 `RefreshOptions` 为 `Always`；否则保留默认 `Never`。刷新后仍须按字段比较，不把“已刷新”写成“已迁移”；比较应基于同一核对时刻的读数，源查询若设 `Always`，更新后的当前值须与初始基线分别记录并注明时刻。
5. 处理差异：目标分区数、存储引擎或服务状态与预期不符时，先查官方 Topic 创建与配置变更方式并验证目标实际状态，不能用修改查询定位、改输出或强行刷新来掩盖差异。
6. 切换与收尾：客户端切换、数据完整性、消息保留和源实例退役按官方迁移方案另行验证。确认源实例与 Topic 未被 `DATASOURCE::KAFKA::Topics` 接管生命周期；只有明确请求删除管理源实例的 `ALIYUN::KAFKA::Instance` 时才进入删除流程，并核对 `DeletionForce` 等破坏性开关。

`CompactTopic` 的字段语义缺口见[核对已有 Topic 分区与存储引擎](knowledge://clouds/aliyun/products/kafka/kafka-query-topics.md)。官方摘录仅说明 `LocalTopic` 配置为 true 时会配置日志清理策略，未给出完整日志清理语义、迁移后是否保留以及变更方式；迁移结论遇到该字段须标“需核实”，以[官方 Topic 数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)和[产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)为准。

## 复核清单

- 源、目标绑定是否分离：每侧都有明确的 `InstanceId` 与 `Topic`，未把源查询资源直接改成目标，也没有用同一可变绑定覆盖源基线。
- 核对字段是否明确：列出实际比较的 `PartitionNum`、`LocalTopic`、`StatusName` 及其他官方返回字段，并确认输出读取的是 `Topics` 列表而非输入参数。
- 刷新条件是否说明：写明源、目标各自的 `RefreshOptions` 是默认 `Never` 还是显式 `Always`，且未把刷新成功解释成配置或数据迁移成功。
- 生命周期是否受保护：确认 `DATASOURCE::KAFKA::Topics` 未创建、修改或接管源实例与 Topic；涉及删除源实例时另按实例资源与官方流程核对。
- 未证实结论是否标注：日志清理语义、数据迁移完整性与切换成功率未获官方资料支持时，保留“需核实”，不用查询结果替代验证。
