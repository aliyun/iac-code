# 主题记录类型与存储配置

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。项目依赖与命名约束见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)；参数与引用边界见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)；主题名迁移比对与既有资源保护见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。

## 选择记录类型

`ALIYUN::DATAHUB::Topic` 的 `RecordType` 必填，官方资源文档给出两个取值（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）：

- `TUPLE`：结构化数据，创建时必须指定 `RecordSchema`。
- `BLOB`：非结构化数据，不传 `RecordSchema`。

按业务数据形态选择：需要按字段结构写入和消费时用 `TUPLE`；字节流等非结构化数据用 `BLOB`。取值须在枚举内，经参数传入时可在参数层用 `AllowedValues` 收敛。

## RecordSchema 的条件约束

- `RecordSchema` 在 ROS 中是 string 属性而非嵌套对象；`RecordType=TUPLE` 时必填，`RecordType=BLOB` 时不传该属性（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 切换记录类型要同步增删 `RecordSchema`：由 `BLOB` 改 `TUPLE` 必须补充 schema，由 `TUPLE` 改 `BLOB` 必须移除该属性，否则与资源定义不符（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 官方资源文档未给出其内容格式，需要时查询官方文档确认后再写入，不得凭记忆猜测格式。

## 生命周期与分片

- `Lifecycle`（integer，可选）：数据存储生命周期，最小值 1；已引用摘录未写明计量单位，写入前按官方资源正文核实，不推断为天数（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- `ShardCount`（integer，可选）：初始 shard 数，最小值 1（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 两者仅在业务需要时写入，不主动为可选属性补齐默认值；写入时须为不小于 1 的整数。

## 迁移既有主题时的存储配置

- 现状查询：Topic 的 `Fn::GetAtt` 只返回 `ProjectName`、`TopicName`，不含 `RecordType`、`RecordSchema`、`Lifecycle`、`ShardCount`；既有主题的这些配置须按 [DataHub 产品文档](https://help.aliyun.com/zh/datahub/)的控制台或 API 查询入口核实，不能用模板参数、默认值或输出反推（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 取值对齐：上述属性官方均标记不允许更新，迁入模板时取值须与既有主题现状一致；改记录类型、schema、生命周期或分片数不能靠更新栈完成，按新建/替换评估对既有主题的影响，见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。
- 容量调整：`ShardCount` 是初始 Shard 数目，不是吞吐上限。官方产品概述说明主题吞吐可动态扩展与减少，并给出单 Shard 每日最高 1.6 亿级写入量、每主题最高 256000 Records/s 的能力指标（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)）；这些是产品能力说明，不是 ROS 属性约束。需要扩容时按 DataHub 官方文档中的分片/吞吐伸缩操作说明核实后再决定，不改模板 `ShardCount` 期望原地扩容。
