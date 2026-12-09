# 向量检索服务 DashVector

向量检索服务 DashVector 基于阿里云自研向量引擎 Proxima 内核，提供全托管、云原生、可水平扩展的向量管理与检索服务，面向大模型检索增强（RAG）、AI 搜索等场景（[产品文档](https://help.aliyun.com/zh/product/2510217.html)）。在 ROS 中用 `ALIYUN::DashVector::Cluster` 创建集群（实例）；该资源只负责集群创建，应用拿到输出的 `Endpoint` 后再以 SDK/API 写入与检索向量，向量数据操作不在资源属性内。

## 核心选型

- **规格 `ClusterType`**：大多数场景选官方推荐的存储型 `S.*`；高 QPS、低延迟或写入密集选性能型 `P.*`。`Serverless` 口径有分歧：ROS 资源文档把它描述为免费试用集群（30 天到期自动释放），产品文档的按量付费 Serverless 型是另一种类型；低频场景选型、档位与变配边界见[选择集群规格与副本数](knowledge://clouds/aliyun/products/dashvector/dashvector-cluster-sizing.md)。
- **副本 `ReplicaCount`**：扩的是 QPS 与可用性，不是存储容量；生产高可用建议 ≥2。Serverless 的副本语义与变配限制见规格专题。
- **新建还是复用已有集群**：新建的参数化与按环境条件创建见[创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)；容忍同名集群已存在、把连接信息交给下游见[复用已有集群与引用输出](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md)。

## 关键约束

以下硬约束以[ALIYUN::DashVector::Cluster 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准：

- 必填属性只有 `ClusterName`、`ClusterType`、`ReplicaCount`：名称匹配 `^[-a-zA-Z0-9_]{3,32}$`（3–32 位字母、数字、`-`、`_`，不含中文）；规格逐字命中官方枚举（`Serverless`、`S.*`、`P.*`）；副本数为 1–5 的整数。
- `Fn::GetAtt` 仅支持 `ClusterName`、`Endpoint`、`InstanceId`；`Status` 等不在输出列表的属性名不可用。
- 四个属性（含可选 `IgnoreExisting`）均标注「允许更新：否」；不要假设可原地变配，调整规格或副本前先确认 ROS 更新行为。
- schema 只有上述四个顶层属性，未提供 `VpcId`、`VSwitchId`、`ChargeType` 或嵌套配置对象；不得凭 DashVector API/SDK 参数臆造 ROS 字段或层级。

## 操作与排查

- 字段或嵌套结构疑问：先查 ROS `GetResourceType`（`ResourceType=ALIYUN::DashVector::Cluster`）或上述资源文档，再决定写法；无法核实的字段不写臆测值。
- 规格/副本变配与免费试用边界进规格专题；同名冲突与 `IgnoreExisting` 取舍进复用专题；先读专题结论，再决定改栈还是走产品控制台/API。
- 通用 ROS 模板语法（结构、条件、函数）见官方[模板结构](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)与[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)。
