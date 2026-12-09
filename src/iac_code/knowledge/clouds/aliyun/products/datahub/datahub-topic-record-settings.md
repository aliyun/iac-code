# 主题记录类型与存储配置

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。项目依赖与命名约束见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)。

## 选择记录类型

`ALIYUN::DATAHUB::Topic` 的 `RecordType` 必填，仅两个取值（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）：

- `TUPLE`：结构化数据，创建时必须指定 `RecordSchema`。
- `BLOB`：非结构化数据，不传 `RecordSchema`。

按业务数据形态选择：需要按字段结构写入和消费时用 `TUPLE`；字节流等非结构化数据用 `BLOB`。取值须在枚举内，经参数传入时可在参数层用 `AllowedValues` 收敛。

## RecordSchema 的条件约束

- `RecordSchema` 在 ROS 中是 string 属性而非嵌套对象；`RecordType=TUPLE` 时必填，`RecordType=BLOB` 时不传该参数（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 切换记录类型要同步增删 `RecordSchema`：由 `BLOB` 改 `TUPLE` 必须补充 schema，由 `TUPLE` 改 `BLOB` 必须移除该属性，否则与资源定义不符（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 官方资源文档未给出其内容格式，需要时查询官方文档或 `GetResourceType` 确认后再写入，不得凭记忆猜测格式。

## 生命周期与分片

- `Lifecycle`（integer，可选）：数据存储生命周期，最小值 1（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- `ShardCount`（integer，可选）：初始 shard 数，最小值 1（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 两者仅在用户要求或业务需要时写入，不主动为可选属性补齐默认值；写入时须为不小于 1 的整数。

以上为属性取值的离线核对，不代表云端部署结果；模板结构与引用校验见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 与[DataHub 模板引用与离线校验](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
