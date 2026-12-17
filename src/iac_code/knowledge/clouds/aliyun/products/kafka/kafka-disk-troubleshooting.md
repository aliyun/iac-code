# 排查 Kafka 实例磁盘容量不足与介质不符

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：`ALIYUN::KAFKA::Instance` 管理的实例磁盘容量吃紧（磁盘水位升高、消息被提前删除），或业务要求更换磁盘介质（高效云盘与 SSD 之间调整）时。先区分「容量不足」与「介质不符」，再决定走栈内扩容还是另行核实换盘方案；二者不是同一类栈更新，不要合并在一次属性变更里处理。创建时的磁盘选型见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；实例不在本栈管理时的扩容责任与硬冲突判定见[复用 Kafka 实例还是转新建](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)。

## 字段更新边界（决策依据）

依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)：

- `DiskSize`（Integer，允许更新，取值 500~96000 GB）：容量不足时可走栈内扩容的磁盘字段。
- `DiskType`（String，不允许更新，取值 `"0"` 高效云盘、`"1"` SSD）：既不能当扩容手段，也不能当栈内换盘开关。

## 排查顺序：先核对现状，再分流

1. 读当前容量与介质：经 `DATASOURCE::KAFKA::Instance` 的输出 `DiskSize`、`DiskType` 读取（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)，取值方式、命名与快照刷新见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)）；实例资源输出没有这两个字段。若目标是同栈 `ALIYUN::KAFKA::Instance`，可先取其 `InstanceId` 输出再作为数据源 `InstanceId`，建立“先实例、后查询”的依赖；数据源只读，不会因此扩容或换介质。它们是购买配置快照：`DiskSize` 是购买容量，不是当前用量或剩余量，数据源没有磁盘用量输出；不确定时以数据源实际返回或实例详情为准。
2. 核对容量是否不足：磁盘水位与实时吞吐查云监控（查询入口见[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)「需额外核实项与查询入口」）；磁盘水位达到 85% 时会提前删除旧消息（见[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)），「保留时间未到消息已被删除」也是容量吃紧的线索。
3. 核对介质是否不符：读数据源 `DiskType`，对照业务对介质的要求；实例创建属性取值为字符串 `"0"`（高效云盘）/`"1"`（SSD），数据源具体返回值以实际输出为准，不凭字段名或数字猜介质。
4. 确认快照足够新：默认 `RefreshOptions=Never` 栈更新不重读；实例侧已变更而输出未变时，先按[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)「栈更新」重读再判定。

## 分流一：容量不足 → 仅栈内扩容

- 判定：介质满足诉求，仅容量不足或水位逼近删除阈值。
- 模板动作：栈更新只修改 `ALIYUN::KAFKA::Instance` 的 `DiskSize`，保持 `DiskType` 与其他属性不变；`DiskSize` 官方标记允许更新。
- 核实边界：500~96000 GB 来自 ROS 属性表；实际可售规格、与流量/分区规格的组合、生效时间、是否影响收发与费用以[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)、实例详情与栈事件为准，本页不承诺未证实的云端结果。
- 实例不在本栈管理（复用场景）：栈无权修改该实例，扩容由实例归属方另行处理，模板保留数据源引用即可（见[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)）。

## 分流二：介质不符 → 另行核实换盘方案

- 判定：诉求是高效云盘与 SSD 之间的介质调整，不是单纯加容量。
- 官方边界：`DiskType` 不允许更新，不能与 `DiskSize` 一起修改来完成换盘；受阻原因是模板更新边界，不是实例故障。
- 正确去向：是否可经升配变更介质、适用系列、前提、费用与数据影响均未在本页资料中证实。先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)、[升降配管理](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/user-guide/lifting-and-distribution-management)、[云消息队列 Kafka 版文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)或控制台/支持渠道，核实后再执行；核实前不断言「必须重建」或「可直接换」。若复用判定中介质属硬冲突且无变更路径，按[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)「转新建」评估并保护原实例；经核实确定转新建时，新实例 `InstanceId` 与接入点会变化，下游引用与配置核对按[迁移既有实例配置到新建栈管实例](knowledge://clouds/aliyun/products/kafka/kafka-config-migration.md)同步。

## 常见误判与处理

- 误判链：把扩容与换盘当成同一类栈更新，同时修改 `DiskSize` 与 `DiskType` → 更新受阻 → 误判为实例故障并绕开真实原因。
- 正确顺序：先看栈事件/返回信息确认受阻属性 → 读数据源 `DiskSize`/`DiskType` 与云监控水位 → 区分容量不足或介质不符 → 容量不足仅更新 `DiskSize`，介质不符另行核实换盘方案。
- 两个诉求同时出现：先拆开处理，先按容量路径仅更新 `DiskSize`，再单独评估介质；已把 `DiskSize` 与 `DiskType` 放在同一次更新而受阻时，先拆成仅改 `DiskSize` 的重试，再单独核实换盘路径，不要原样重试同一组合。
- 更新受阻是更新边界信号，不等于实例故障；不要因受阻就新建计费实例替代，确需介质变更时按复用/迁移路径评估。
- 扩容后核对：栈更新完成只说明模板变更被接受，容量是否生效以实例详情与实际返回为准；控制台侧扩容不回写 ROS 模板，模板与实际规格可能漂移，需要把新配置读进栈输出时按查询专题重读数据源。

## 易错边界

- `DiskType` 是字符串 `"0"`/`"1"`，不是整数；`DiskSize` 是 GB 容量数值；字段类型与取值以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)为准。
- 数据源 `DiskSize`/`DiskType` 与实例创建属性同名，但数据源只读：改数据源参数或引用不会扩容、不会换介质。
- `DiskSize` 允许更新不等于任意取值可售、无中断、无费用变化；`DiskType` 不允许更新只说明栈内无换盘路径，不代表云端一定存在或不存在变更方案。
- 消息保留未到期即被删除时，先查磁盘水位再考虑容量调整，不要把调大保留时长当作扩容；保留时长等初始配置见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)。
- 用替换更新绕过 `DiskType` 限制：替换更新会删除并重建实例（见[替换更新说明](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)），`InstanceId` 与接入点改变，不是原位换盘；切换前按迁移专题同步下游。
- Serverless（V3）预留发送/消费容量调整不是本页磁盘容量或介质路径，见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。

选型结论与资源入口见[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。
