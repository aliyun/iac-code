# 向量检索服务 DashVector

向量检索服务 DashVector 基于阿里云自研向量引擎 Proxima 内核，提供全托管、云原生、可水平扩展的向量管理与检索服务，面向大模型检索增强（RAG）、AI 搜索等场景（[产品文档](https://help.aliyun.com/zh/product/2510217.html)）。在 ROS 中用 `ALIYUN::DashVector::Cluster` 创建集群（实例）；该资源只负责集群创建，应用拿到输出的 `Endpoint` 后再以 SDK/API 写入与检索向量，向量数据操作不在资源属性内。

## 直达索引与查阅顺序

目标 ROS 类型已定为 `ALIYUN::DashVector::Cluster` 时，先读本页；不要扫描 `knowledge://` 全库、先查其他产品资源，或为已在本页核实的字段重抓官方页面。

- **直接新建**：调用方已给定资源逻辑 ID、参数名或属性绑定时，本页「关键约束」已覆盖必填属性、名称/规格/副本约束与三个 `Fn::GetAtt` 输出；仅参数化细节有疑义时读[创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md#参数化)。
- **按环境条件新建**：只读[创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md#前置核对路径)，按第 1–4 步核对；不要为走完路径通读其他专题。
- **规格与副本深入**：需要规格族取舍、`ClusterType` 字面值清单、免费试用或变配边界时，读[选择集群规格与副本数](knowledge://clouds/aliyun/products/dashvector/dashvector-cluster-sizing.md)。
- **同名容忍与输出深入**：需要容忍同名集群、启用 `IgnoreExisting`，或输出引用判定超出本页「关键约束」时，读[复用已有集群与引用输出](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md)。

## 核心选型

- **规格 `ClusterType`**：大多数场景选官方推荐的存储型 `S.*`；高 QPS、低延迟或写入密集选性能型 `P.*`。写入模板的字面值必须逐字命中 ROS 枚举；官方正文「6 种」与枚举摘要在档位数量上不一致时，以 `GetResourceType`/`AllowedValues` 的核实清单为准，产品规格表或后缀规律不能替代判定。`Serverless` 口径有分歧：ROS 资源文档把它描述为免费试用集群（30 天到期自动释放），产品文档的按量付费 Serverless 型是另一种类型，选用前先核实。低频场景选型、合法字面值清单、档位冲突与变配边界见[选择集群规格与副本数](knowledge://clouds/aliyun/products/dashvector/dashvector-cluster-sizing.md)。
- **副本 `ReplicaCount`**：扩的是 QPS 与可用性，不是存储容量；生产高可用建议 ≥2。Serverless 的副本语义与变配限制见规格专题。
- **新建还是复用已有集群**：由栈负责新建或配置时选 `ALIYUN::DashVector::Cluster`；参数化与按环境条件创建见[创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)。容忍同名集群已存在、把连接信息交给下游见[复用已有集群与引用输出](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md)。
- **条件创建的下游边界**：集群条件为 false 时不创建集群；只给集群和 Output 条目绑条件，不会保护下游 Resources。直接 `Fn::GetAtt` 消费 `Endpoint`/`InstanceId`/`ClusterName` 的无条件下游资源判为**需修改**：共享等价或更严格条件，或改接经核实的替代输入。判定口径、条件组合、`DependsOn` 与空值兜底见[条件创建的下游依赖决策](knowledge://clouds/aliyun/products/dashvector/create-cluster.md#条件创建的下游依赖决策)。

## 关键约束

以下硬约束以[ALIYUN::DashVector::Cluster 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准：

- 必填属性只有 `ClusterName`、`ClusterType`、`ReplicaCount`：名称匹配 `^[-a-zA-Z0-9_]{3,32}$`（3–32 位字母、数字、`-`、`_`，不含中文），且同一账户中不允许两个相同 `ClusterName` 同时存在；规格逐字命中当前 ROS 枚举（完整清单与官方正文「6 种」口径的冲突处理见[选择集群规格与副本数](knowledge://clouds/aliyun/products/dashvector/dashvector-cluster-sizing.md)；不能把 `S.*` 当字面值，也不能按档位规律或产品规格表推断）；副本数为 1–5 的整数。
- `Fn::GetAtt` 仅支持 `ClusterName`、`Endpoint`、`InstanceId`；`Status` 等不在输出列表的属性名不可用。栈输出取值也须落在这些已声明属性上；资源文档未声明资源级 `Ref` 返回值，不要臆造裸 `Ref` 输出（判定见[复用已有集群与引用输出](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md)）。
- 四个属性（含可选 `IgnoreExisting`）均标注「允许更新：否」；不要假设可原地变配，调整规格或副本前先确认 ROS 更新行为。
- schema 只有上述四个顶层属性，未提供 `VpcId`、`VSwitchId`、`ChargeType` 或嵌套配置对象；不得凭 DashVector API/SDK 参数臆造 ROS 字段或层级。

## 操作与排查

- **工具选择**：目标类型已定时，用 `read_file` 按本页索引打开命中专题；不要用 `grep` 扫 `knowledge://` 根目录或读取无关产品页。输出与条件传播先读本页/创建专题，不做全库检索。
- **查阅顺序**：先核对本页字段与输出；涉及条件创建时按创建专题的前置核对路径走；只有对应决策确实缺信息时才打开规格、同名或输出专题。调用方明确指定的参数名、字段集、`Ref`/`Fn::GetAtt` 绑定按调用方约束逐项核对，不为这些已给定事实做全库检索。
- **重试边界**：本页与专题列出的必填属性、取值约束与输出属性已对照上述资源文档核实，直接采用即可；不因正文带有官方 URL 就重新抓取。只有遇到未覆盖的字段、默认值或更新行为时，才查 ROS `GetResourceType`（`ResourceType=ALIYUN::DashVector::Cluster`）或官方文档。同一官方 URL 出现 DNS/超时失败时不反复重试，改用已核实约束并标注待核实项，不臆造字段、枚举或输出属性。
- 通用 ROS 模板语法仅在当前指南未覆盖且调用方确需时查官方[模板结构](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)、[参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)。
