# 分区与Topic规格选择

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：新建 `ALIYUN::KAFKA::Instance` 或复用已有实例时，需要决定用 `PartitionNum` 还是旧字段 `TopicQuota`，或核对分区/Topic 上限是否满足业务需求。创建路径的其余字段见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；输出字段见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)，复用核对与容量余量入口见[复用 Kafka 实例还是转新建](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)。

## 二选一与双填的边界

依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)中 `PartitionNum`、`TopicQuota` 的约束原文：

| 填写组合 | 生效结果 |
| --- | --- |
| 都不填 | 不满足“至少填一项”，创建请求失败 |
| 只填 `PartitionNum` | 按分区数购买；官方推荐写法，新建模板一律用这种 |
| 只填 `TopicQuota` | 官方允许的二选一写法，属不推荐的旧字段，取值须落在 50~79；新建模板改用 `PartitionNum` |
| 两者同填（沿用旧模板常见） | 先按老的 Topic 售卖模型校验等价：**不等价返回失败；等价才按 `PartitionNum` 购买**，`TopicQuota` 不改变购买口径 |

判定边界与失败处理：

- 等价关系由官方旧 Topic 售卖模型给出，资源定义未列出换算表；需要精确口径时查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)属性表及其指向的《计费概述》（[产品文档入口](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)）。
- 不要自行推导「1 个 Topic 等于 N 个分区」之类的映射或配额换算，不要把 `TopicQuota`（Topic 数量）当作分区数上限，也不要把某个规格示例的分区上限当作等价依据；无法确认等价时只保留 `PartitionNum`，不要猜一个「看起来匹配」的数值。
- 与流量优先级规则不同：`IoMax`/`IoMaxSpec` 同填以 `IoMaxSpec` 为准；分区双填必须先过等价校验，不要把「以推荐字段为准」套到分区上。
- 失败定位：双填不等价属于取值/售卖模型校验失败，不是模板语法错误。JSON 解析或模板校验通过不代表双填等价，也不代表库存、权限或部署可用；报错后改写为只填分区数。
- GetResourceType 摘要在分区规则处截断时，完整判定以官方资源页属性表为准，不据截断推断约束缺失。
- 等价校验只解决「能否购买、按什么口径购买」，不放宽分区与 Topic 上限；上限随流量规格与版本变化，对照下节官方规格表。官方原文给出的是购买口径，栈更新路径是否执行同一等价校验资料未明确，更新前用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览核对。创建后可用数据源输出 `TopicNumLimit` 核对实际 Topic 配额，见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 上限联动

分区与 Topic 上限随流量规格和版本变化，选型时对照[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。常见示例（非完整表）：`alikafka.hw.2xlarge` 在标准版（高写）规格表中分区数上限为 1000。完整上限与计费口径以官方规格表为准，不要把示例数值当作校验白名单。

- `PartitionNum` 与 `TopicQuota` 均允许更新；`TopicQuota` 属不推荐的旧售卖字段，新建模板优先只填 `PartitionNum`。
- `TopicNumLimit` 是 Topic 数量上限，不是分区上限，也不是当前用量或剩余量；容量余量与运行状态需另行核实，入口见[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)。

## 易错边界

- 分区双填不等价属于取值/售卖模型校验失败，不是模板语法错误，也不是流量规格冲突。
- 不要把 `TopicQuota` 当作分区数上限，也不要用某个流量规格的分区上限反推 Topic 等价关系。
- 不要把「`IoMaxSpec` 优先」的流量同填规则套用到分区双填；分区双填先做等价校验，不等价即失败。
- 未列出的取值范围或换算关系查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与[实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)，不凭字段名推断。
