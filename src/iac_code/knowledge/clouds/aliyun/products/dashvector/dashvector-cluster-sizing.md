# 选择 DashVector 集群规格与副本数

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。规格与副本的硬约束（必填、枚举、1–5 范围）见主入口「关键约束」与[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)。

## 规格族怎么选

`ClusterType` 取值分三族，必须逐字使用，不得自造规格名或大小写变体（如 `Standard` 非法）：

- **性能型 `P.*`**：查询 QPS 高、延迟低，写入效率最高；适合高并发、大流量、低延迟或写入密集场景。
- **存储型 `S.*`（官方推荐）**：存储容量约为性能型 5 倍，性价比最高，能满足大部分场景；大规模向量数据优先选它。
- **`Serverless`（先核实口径）**：产品文档的 Serverless 型不限数据容量、按用户数据自动扩缩、按实际请求计费，适合低频查询（QPS<2）、延迟不敏感场景，总体性能与存储型接近。但 ROS 资源文档把 `ClusterType=Serverless` 描述为「免费试用Cluster：采用Serverless架构，适用于快速体验产品」，与付费 Serverless 型是两种类型；通过 ROS 选 `Serverless` 前先按下文免费试用边界核实计费与到期释放，勿直接用于生产。

`S.*` 与 `P.*` 的档位后缀从 `small` 到 `16xlarge` 共七档，与前缀逐字组合（如 `S.2xlarge`、`P.small`），不同档位主要差异是存储容量；完整合法取值以资源文档的 `AllowedValues` 为准。规格语义与性能指标见[实例类型规格与性能指标](https://help.aliyun.com/zh/document_detail/2636861.html)。

## 免费试用边界

产品另提供免费试用实例，仅限测试、体验场景，勿用于线上生产；同一账户同一时间仅能有一个免费试用集群，有效期 1 个月，创建 30 个自然日后到期自动释放且数据全部删除，需保留数据或持续使用应在到期前迁移数据或升配为付费实例（[开通向量检索服务DashVector](https://help.aliyun.com/zh/document_detail/2568083.html)、[创建Cluster](https://help.aliyun.com/zh/document_detail/2631966.html)）。免费试用可升配为付费，付费不能变配为免费试用（[升配Cluster](https://help.aliyun.com/zh/document_detail/2636033.html)）。`ClusterType` 枚举没有名为免费试用的独立档位，资源文档把 `Serverless` 描述为免费试用集群；想通过 ROS 创建付费 Serverless 型，先经 `GetResourceType` 或官方文档核实对应取值，不臆造枚举值。

## 副本变配与 Serverless 边界

- 副本之间数据完全相同，增加副本近似线性地提升 QPS 与可用性；生产取值建议见主入口「核心选型」。
- 产品侧支持调整副本数，但 ROS 属性均「允许更新：否」（见主入口「关键约束」）；通过 ROS 变配前先确认更新行为（可能触发重建），或改用产品控制台/API 调整。
- **Serverless 边界**：[实例类型规格与性能指标](https://help.aliyun.com/zh/document_detail/2636861.html)说明 Serverless 无副本概念、由系统管理；但 ROS schema 仍把 `ReplicaCount` 列为必填。选 `Serverless` 时仍须按 schema 传入合法整数值，不要期望它改变 Serverless 的容量或计费；产品侧 Serverless 型暂不支持变配（[升配Cluster](https://help.aliyun.com/zh/document_detail/2636033.html)）。
