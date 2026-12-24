# 保护既有 DataHub 主题配置

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。本页处理配置迁移与既有资源保护；主题名命名、大小写与归属比对规则见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。

## 何时采用

迁移既有主题、参数改绑后保护既有资源，或吞吐增长时评估模板变更与服务伸缩，按本页核对。

## 核对顺序

官方属性表对 Topic 列出的全部属性（`TopicName`、`ProjectName`、`RecordType`、`Comment`、`RecordSchema`、`Lifecycle`、`ShardCount`）均标记“允许更新：否”（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。按以下顺序核对：

1. **确认目标与现状**：先经 DataHub 控制台或 API 查询入口核实既有主题现状（[DataHub 产品文档](https://help.aliyun.com/zh/datahub/)）。目标归属须按 `ProjectName` 与 `TopicName` 双字段最终值判定，逐字符精确匹配与大小写规则见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。Topic 的 `Fn::GetAtt` 只返回 `ProjectName`、`TopicName`，不含 `RecordType`、`RecordSchema`、`Lifecycle`、`ShardCount`；模板参数、默认值或输出不能反推既有配置。
2. **区分创建与接管**：`ALIYUN::DATAHUB::Topic` 是创建型资源（官方定义为“用于创建Topic”）；把既有主题名写进模板不等于导入栈管理，名称一致也只满足命名比对。只读查询型资源的类型名与返回属性未在已引用官方资料中确认，需要时按 ROS 官方资源目录核实。官方 Topic 正文未覆盖导入/接管语义；是否接管、名称冲突或替换重建须按 ROS 官方栈更新与资源导入说明核实，不推断可原地接管或具体替换行为。
3. **对齐不可更新配置**：迁入模板时上述属性须与目标主题现状一致；不一致先按不可更新配置评审、按新建/替换评估对既有主题的影响，不能指望更新栈原地改名、改描述、改记录类型、改生命周期或改初始分片数。参数改绑只改变取值来源，逐资源核对口径见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
4. **分开服务伸缩与模板变更**：官方 Topic 属性表把 `ShardCount`（初始 Shard 数目）标为“允许更新：否”，产品概述的“动态伸缩”说的是主题吞吐可动态扩展与减少的服务能力；两者不是同一层事实，服务可伸缩不能证明该模板属性可经栈更新原位扩缩（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)、[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)）。吞吐增长时，服务侧分片/吞吐伸缩按 [DataHub 产品文档](https://help.aliyun.com/zh/datahub/)的分片/吞吐伸缩操作说明核实；模板侧初始分片变更按第 3 步评审。容量指标见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)。未确认处理方式前，不承诺原地更新、替换/重建、接管或云端扩缩结果；确需变更时先确认对既有主题的影响，名称变化须按目标名称重新核对归属与依赖。
