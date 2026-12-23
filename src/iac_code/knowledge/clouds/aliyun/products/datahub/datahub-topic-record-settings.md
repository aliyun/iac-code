# 主题记录类型与存储配置

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。本页补充 `RecordSchema` 格式与切换、存储取值边界与容量指标；`RecordType` 与 `RecordSchema` 的配对结论以入口为准。

## 选择记录类型

`ALIYUN::DATAHUB::Topic` 的 `RecordType` 必填，官方资源文档给出两个取值（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）：`TUPLE` 为结构化数据，创建时必须指定 `RecordSchema`；`BLOB` 为非结构化数据，不传 `RecordSchema`。按业务数据形态选择：需要按字段结构写入和消费时用 `TUPLE`，字节流等非结构化数据用 `BLOB`。取值须在枚举内，经参数传入时可在参数层用 `AllowedValues` 收敛。

## RecordSchema 的条件约束

- `RecordSchema` 在 ROS 中是 string 属性而非嵌套对象；`RecordType=TUPLE` 时必填，`RecordType=BLOB` 时不传该属性（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 切换记录类型要同步增删 `RecordSchema`：由 `BLOB` 改 `TUPLE` 必须补充 schema，由 `TUPLE` 改 `BLOB` 必须移除该属性，否则与资源定义不符。
- 官方资源文档未给出其内容格式，需要时查询官方文档确认后再写入，不得凭记忆猜测格式。

## 生命周期与初始分片

- `Lifecycle`（integer，可选）：数据存储生命周期；已提供的 schema 摘要列最小值 1，官方正文摘录未写明计量单位，写入前按当前官方资源定义核实，不推断为天数（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- `ShardCount`（integer，可选）：初始 Shard 数目，不是吞吐上限；已提供的 schema 摘要列最小值 1，官方正文摘录未展开数值范围，写入前按当前资源定义核对。不可更新与既有主题扩缩、配置变更的评审按[保护既有 DataHub 主题配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-config-protection.md)核对。
- 两者仅在业务需要时写入，须为不小于 1 的整数，最终约束以官方当前定义为准；不主动为可选属性补齐默认值。

## 容量指标

官方产品概述给出单 Shard 每日最高 1.6 亿级写入量、每主题最高 256000 Records/s 的能力指标，并说明主题吞吐可动态扩展与减少（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)）。这些是产品能力说明，不是 ROS 属性约束，也不能证明模板属性可原位更新。
