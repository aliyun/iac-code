# 向量检索服务 DashVector

向量检索服务 DashVector 基于阿里云自研向量引擎 Proxima 内核，提供全托管、云原生、可水平扩展的向量管理与检索服务，面向大模型检索增强（RAG）、AI 搜索等场景（[产品文档](https://help.aliyun.com/zh/product/2510217.html)）。在 ROS 中用 `ALIYUN::DashVector::Cluster` 创建集群（实例）；该资源只负责集群创建，应用拿到输出的 `Endpoint` 后再以 SDK/API 写入与检索向量，向量数据操作不在资源属性内。

## 核心选型

- **规格 `ClusterType`**：大多数场景选官方推荐的存储型 `S.*`；高 QPS、低延迟或写入密集选性能型 `P.*`。写入模板前先逐字核对 ROS 枚举：官方资源文档正文称存储型与性能型各提供 6 种可选规格，而当前 `GetResourceType` 属性摘要的 `AllowedValues` 已核实合法枚举为 `Serverless` 加 `S.`/`P.` 两族各 7 档、共 15 个字面值；产品规格表或后缀规律不能替代枚举判定，正文「6 种」与枚举数量不一致时以 ROS 枚举核实结果为准。`Serverless` 口径有分歧：ROS 资源文档把它描述为免费试用集群（30 天到期自动释放），产品文档的按量付费 Serverless 型是另一种类型；低频场景选型、合法字面值清单、档位数量冲突与变配边界见[选择集群规格与副本数](knowledge://clouds/aliyun/products/dashvector/dashvector-cluster-sizing.md)。
- **副本 `ReplicaCount`**：扩的是 QPS 与可用性，不是存储容量；生产高可用建议 ≥2。Serverless 的副本语义与变配限制见规格专题。
- **新建还是复用已有集群**：新建的参数化（必填怎么表达、哪些参数字段该写）与按环境条件创建见[创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)；容忍同名集群已存在、把连接信息交给下游见[复用已有集群与引用输出](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md)。
- **条件创建的下游边界**：集群条件为 false 时不创建集群；只给集群和 Output 条目绑条件，不会保护下游 Resources。直接 `Fn::GetAtt` 消费 `Endpoint`/`InstanceId`/`ClusterName` 的无条件下游资源判为**需修改**：共享等价或更严格条件，或改接经核实的替代输入。判定口径、条件组合、`DependsOn` 与空值兜底见[创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)。

## 关键约束

以下硬约束以[ALIYUN::DashVector::Cluster 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准：

- 必填属性只有 `ClusterName`、`ClusterType`、`ReplicaCount`：名称匹配 `^[-a-zA-Z0-9_]{3,32}$`（3–32 位字母、数字、`-`、`_`，不含中文）；规格逐字命中当前 ROS 枚举（完整清单与官方正文「6 种」口径的冲突处理见[选择集群规格与副本数](knowledge://clouds/aliyun/products/dashvector/dashvector-cluster-sizing.md)；不能把 `S.*` 当字面值，也不能按档位规律或产品规格表推断）；副本数为 1–5 的整数。
- `Fn::GetAtt` 仅支持 `ClusterName`、`Endpoint`、`InstanceId`；`Status` 等不在输出列表的属性名不可用。栈输出取值也须落在这些已声明属性上；资源文档未声明资源级 `Ref` 返回值，不要臆造裸 `Ref` 输出（判定见[复用已有集群与引用输出](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md)）。
- 四个属性（含可选 `IgnoreExisting`）均标注「允许更新：否」；不要假设可原地变配，调整规格或副本前先确认 ROS 更新行为。
- schema 只有上述四个顶层属性，未提供 `VpcId`、`VSwitchId`、`ChargeType` 或嵌套配置对象；不得凭 DashVector API/SDK 参数臆造 ROS 字段或层级。

## 操作与排查

- **读取顺序**：本页已给出用途、硬约束与选型结论，按调用方给定的规格与副本直接建集群时本页足够；只在决策落到对应主题时读一个专题——规格族、字面值清单、免费试用与变配读规格专题，参数化、按环境条件创建与下游依赖决策读创建专题，同名冲突、`IgnoreExisting` 与输出引用读复用专题。先读专题结论，再决定改栈还是走产品控制台/API。
- **字段核实顺序**：本页与专题列出的必填属性、取值约束与输出属性已对照上述资源文档核实，直接采用即可，不必为复核这些已覆盖字段再抓取官方页面；只有遇到未覆盖的字段、默认值或更新行为时，才查 ROS `GetResourceType`（`ResourceType=ALIYUN::DashVector::Cluster`）或官方文档。同一官方 URL 出现 DNS/超时失败时不反复重试，改用已核实约束并标注待核实项，不臆造字段、枚举或输出属性。
- 通用 ROS 模板语法（结构、条件、函数）见官方[模板结构](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)与[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)。
