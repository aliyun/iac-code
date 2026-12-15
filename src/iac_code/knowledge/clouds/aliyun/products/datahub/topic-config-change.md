# DataHub 主题配置变更与扩容排查

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。创建时的记录形态与容量选型见[选择 DataHub Topic 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)；必填字段、项目归属与输出引用见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)；项目侧改名/改描述与既有项目保护见[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。本页依据 [Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)、[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)、[Shard操作](https://help.aliyun.com/zh/datahub/user-guide/manage-shards)、[Topic操作](https://help.aliyun.com/zh/datahub/user-guide/manage-topics)与[名词解释](https://help.aliyun.com/zh/datahub/product-overview/terms)；资料未覆盖的云端行为按待核实标注，不推断。

## 何时采用

`ALIYUN::DATAHUB::Topic` 已创建成功后，出现以下诉求：

- 吞吐不足，想增加 `ShardCount` 扩容；
- 想延长数据保存时间，调整 `Lifecycle`；
- 发现 `RecordType`、`RecordSchema` 或 `Comment` 写错，想修改。

主题尚未创建成功、在创建时校验失败的，属于创建时选型问题，按记录类型专题修正后重建，不走本页的建成后变更路径。

## 关键约束：全部主题属性均标注不允许更新

官方 Topic 资源定义对全部七个属性标注“允许更新：否”：`Comment`、`RecordType`、`ProjectName`、`RecordSchema`、`TopicName`、`ShardCount`、`Lifecycle`（出处见上方资源定义链接）。因此：

- 建成后修改上述任一属性，都不能规划成对既有主题的原地更新；在模板里调大 `ShardCount`、调大 `Lifecycle` 后直接提交栈更新，不构成可行的原地变更方案。“只改描述”“只扩容”不是低风险的元数据修改。
- 判断是否触发该约束看解析后的最终取值，而不是表达式写法：把某属性从一个参数引用改写成另一个引用或字面量，解析取值不变则属性值本身未变；取值一旦不同即落入不可更新约束。改写 `Ref` 目标不能绕过“允许更新：否”；云端对“解析后取值无差异的栈更新”如何处理未被现有资料覆盖（待核实）。
- “允许更新：否”只说明属性不支持更新；提交此类栈更新时云端的实际结果（报错拒绝、触发替换或其他行为）**待核实**，替换是否删除原主题、主题内数据与下游订阅是否保留同样**待核实**。规划前先经官方更新栈文档、变更预览或隔离的测试栈核实实际更新行为，不要拿承载数据与订阅的生产主题做验证对象。

## 服务侧动态伸缩 ≠ ROS 属性可更新

[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)明确：每个主题（Topic）的数据流吞吐能力可以动态扩展和减少，最高可达每主题 256000 Records/s。这是 DataHub 的**服务能力**，与 ROS 模板属性更新是两条前提各自独立的路径：

- **服务侧伸缩路径（官方渠道已核实）**：[Shard操作](https://help.aliyun.com/zh/datahub/user-guide/manage-shards)明确 DataHub 支持为 Topic 动态扩容/缩容，通过 `SplitShard`/`MergeShard` 实现；分裂一变二、最大可扩容至 256 个 Shard（该文档同时描述按当前流控可达 1280MB/s）。这些是服务能力描述，不是 `ShardCount` 的模板校验约束，使用前以当前页面为准。该路径不经过 ROS 栈属性更新；不要假设服务侧伸缩会回写模板属性，或两者自动保持一致。服务侧伸缩后模板 `ShardCount` 与实际 Shard 数的漂移是否影响后续栈更新，**待核实**，不要为对齐模板值而提交变更。
- **ROS 模板路径**：`ShardCount` 官方定义是“初始 Shard 数目”，约束创建时的初始规模，且标注不允许更新；建成后改模板取值进入下方建成后变更决策，而不是原地扩容。
- 吞吐波动类诉求优先核实并走服务侧伸缩路径；不要把扩容当作修改 `ShardCount` 的栈更新未经核实就提交。256000 Records/s 是吞吐能力上限描述，不是 `ShardCount` 的模板校验约束；不要据此反推 shard 数量，也不要把该数值写成属性取值上限。

### 服务侧伸缩的前提与下游影响

以下均来自[Shard操作](https://help.aliyun.com/zh/datahub/user-guide/manage-shards)与[Topic操作](https://help.aliyun.com/zh/datahub/user-guide/manage-topics)，操作前先确认：

- Shard 操作分**水平扩展**与**分裂合并**两种模式。水平扩展不允许合并 Shard，开启后 shard 数量只能增加、不可减少，不再支持“合并”和“分裂”；分裂合并方式则允许扩缩容。模式选择须结合消费与写入方式确定。
- 水平扩展模式在创建 Topic 时开启（控制台创建流程提供该选项）；开启后能否关闭该模式或改回分裂合并方式，现有官方资料未明确（**待核实**），不要按“可回退模式”规划缩容或模式切换。ROS `ALIYUN::DATAHUB::Topic` 资源定义未提供对应的模式属性；经 ROS 创建的主题如何开启该模式、已建成主题能否补开，现有资料未覆盖（**待核实**）。规划水平扩展或 kafka 消费前，先核实主题的创建方式与模式状态。
- 使用 kafka 方式消费 Topic 必须开启 Shard 水平扩展；开启水平扩展后 key range 无法使用，所有 Shard 的 BeginHashKey 与 EndHashKey 相同，无法按 HashKey/PartitionKey 方式写入数据，需要应用层自行 hash 取模，并注意扩容会导致写入 Shard 发生变化。
- Merge/Split 后原 Shard 被置为 CLOSED：可继续消费读取，但不可写入，也不可再次 Merge/Split；到达 Topic 的 lifecycle 后该 Shard 被回收。若配置了 Connector，对应任务在复制完该 Shard 数据后自动挂起，待 Shard 回收后自动删除任务。扩容前盘点写入方与 Connector/分发依赖；操作后新 Shard 需等待变为 ACTIVE（通常不超过 5 秒）再切换写入。

## 诉求分流

1. **创建时校验失败**（主题尚未建成）：按记录类型专题修正 `RecordType`/`RecordSchema` 配套、枚举取值、`Lifecycle`/`ShardCount` 不小于 1 及命名约束后重新创建；这是创建纠错，不进入变更路径。
2. **建成后吞吐不足**：优先走服务侧伸缩路径（`SplitShard`/`MergeShard`），操作前确认上一节的模式前提与下游消费、写入方式；不默认走改模板或新建主题迁移。确需走模板路径时不得按原地更新规划，先核实更新行为再决定是否新建主题。
3. **建成后要延长 `Lifecycle` 或修改 `Comment`**：ROS 属性不可更新，但服务侧有官方修改渠道——[Topic操作](https://help.aliyun.com/zh/datahub/user-guide/manage-topics)明确建成后可修改生命周期与描述（SDK `updateTopic`，参数含 `lifeCycle` 与 `comment`）。优先评估该模板外渠道；服务侧修改后模板 `Lifecycle`/`Comment` 与实际值出现漂移，漂移对后续栈更新的影响**待核实**，不要为对齐模板值而提交栈更新。
4. **建成后要改 `RecordType`、`RecordSchema` 或 `TopicName`**：均为不可更新属性，且现有官方操作资料未见服务侧修改渠道；先核实实际更新行为，确认无法原地变更后，评估新建主题迁移（见下）。其中仅调整 `TopicName` 大小写也属名称取值变化，新建/沿用分流与逐字符核对见[DataHub 主题名称大小写敏感与命名规范化](knowledge://clouds/aliyun/products/datahub/topic-name-case.md)。改 `RecordType` 意味着换记录形态，只能按正确形态新建主题实现，且下游消费方式随之变化，影响面不止模板本身。
5. **建成后要改 `ProjectName`**（换归属项目）：同为不可更新属性，且涉及项目级决策，见项目迁移专题。

## 延长 Lifecycle 的特别说明

ROS 属性 `Lifecycle` 标注“允许更新：否”，延长诉求不得按原地更新规划；服务侧在线修改渠道见上方诉求分流。单位与取值范围以[选择 DataHub Topic 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)为准：官方[名词解释](https://help.aliyun.com/zh/datahub/product-overview/terms)按天描述、最小值 1、最大值 7，ROS 资源定义与摘要未写明单位与上限，不要把 7 写成 ROS 校验上限；ROS 属性与服务侧名词语义是否完全一致未在资源定义中直接确认（**待核实**），规划延长幅度前按该专题与官方定义核对。

## 变更决策与新建主题迁移保护

1. **先核实再规划**：经变更预览或隔离测试栈核实云端实际更新行为与替换后果；未核实前不提交修改上述属性的栈更新，也不假设替换会保留数据与订阅。
2. **确需变更时在两条路径中二选一**：
   - **保留原主题**：变更收益不足以承担迁移成本与风险时维持现状；吞吐不足、延长生命周期与改描述的诉求优先评估上文已核实的服务侧渠道。
   - **新建主题并迁移**：适用于 `RecordType`、`RecordSchema`、`TopicName` 等未见服务侧修改渠道的诉求；按记录类型专题重新确定 `RecordType`、`RecordSchema` 与初始容量，命名与项目归属约束见创建与复用专题，再切换写入与订阅。
3. 新主题是新的数据单元，**不会自动继承**原主题的数据与订阅；ROS 模板本身不完成数据迁移。数据搬迁/回放与写入、订阅重建的方式**待核实**，须按 DataHub 官方操作文档确认后再纳入计划。
4. 切换前盘点原主题的写入方与下游订阅/分发依赖，确认影响面与迁移窗口；迁移后把模板内对旧主题的 `Fn::GetAtt` 引用（写法与可用输出见创建与复用专题）、参数默认值与外部消费方配置同步切换到新主题。
5. **切换确认前保留原主题**：新链路确认可用前，保留原主题及其数据；回退方案依赖原主题仍然可用，迁移期间避免对原主题做破坏性操作。

## 易错边界

- 把产品概述的“动态伸缩”读成 ROS `ShardCount` 可更新，直接提交扩容栈更新；或把 256000 Records/s、名词解释的 7 天生命周期上限、Shard操作文档的 256 个 Shard 写成 ROS 属性校验约束。
- 把改 `Comment` 或 `RecordSchema` 当作无影响的原地元数据修改，或把改 `RecordType` 当作可原地切换的选项。
- 反向据“允许更新：否”臆断栈更新必然报错不动资源，或必然替换重建且自动保留数据与订阅。
- 假设新主题自动继承数据与订阅；只迁移模板声明、不迁移数据与消费链路。
- 用承载数据与订阅的生产主题验证未核实的更新/替换行为；迁移未完成即删除、替换原主题或中断对它的引用，造成业务断流、危及存量数据。
- 扩缩容后继续向原 CLOSED Shard 写入，或未注意到 Connector 任务随 Shard 回收被挂起、删除，造成下游分发中断；新 Shard 未变为 ACTIVE 即切换写入。
- 开启 Shard 水平扩展后仍按 HashKey/PartitionKey 写入，或期望合并缩容；使用 kafka 消费却未开启水平扩展。
- 服务侧修改生命周期/描述后，以为模板属性已同步，或为对齐模板值而提交栈更新。
