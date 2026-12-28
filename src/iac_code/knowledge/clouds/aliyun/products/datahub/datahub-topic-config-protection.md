# 保护既有 DataHub 主题配置

迁移前按[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)核对目标项目与主题名。

## 核对顺序

官方属性表对 Topic 列出的全部属性（`TopicName`、`ProjectName`、`RecordType`、`Comment`、`RecordSchema`、`Lifecycle`、`ShardCount`）均标记“允许更新：否”（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。按以下顺序核对：

1. **核对现状**：在控制台或 API 核对项目、主题及配置（[DataHub 产品文档](https://help.aliyun.com/zh/datahub/)）。按[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)逐字符比对两个名称。`Fn::GetAtt` 只返回 `ProjectName`、`TopicName`，记录类型、schema、生命周期和分片数须另查实际配置。
2. **核实接管方式**：`ALIYUN::DATAHUB::Topic` 用于创建主题。名称一致不代表导入成功。接管、冲突与替换行为查 ROS 栈更新及资源导入说明。只读资源类型和输出另查 ROS 资源目录。
3. **评估差异**：迁入模板时逐项对齐现状。不可更新属性有差异时，先评估新建或替换的影响。参数改绑见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
4. **区分伸缩与变更**：`ShardCount` 指初始分片数，不能通过栈更新原地扩缩。吞吐可动态伸缩（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)、[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)），服务操作见 [DataHub 产品文档](https://help.aliyun.com/zh/datahub/)，容量指标见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)。初始分片数变更按第 3 步评审，改名时重核归属与依赖。
