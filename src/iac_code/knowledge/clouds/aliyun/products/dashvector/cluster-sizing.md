# DashVector 集群选型与规格

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。为 `ALIYUN::DashVector::Cluster` 确定 `ClusterType` 规格档位与 `ReplicaCount` 副本数（含按容量、QPS、延迟/写入瓶颈的联合决策），或评估免费试用限制时阅读本页。

## 规格取值：逐字匹配官方枚举

`ClusterType` 为必填 string，取值必须逐字落在官方资源 schema 的 `AllowedValues` 内（当前共 15 项）：

`Serverless`、`S.small`、`S.large`、`S.xlarge`、`S.2xlarge`、`S.4xlarge`、`S.8xlarge`、`S.16xlarge`、`P.small`、`P.large`、`P.xlarge`、`P.2xlarge`、`P.4xlarge`、`P.8xlarge`、`P.16xlarge`。

`ClusterType` 一次只能取一个值；`Serverless`、`S.*`、`P.*` 是同一属性下的并列取值，不要另造类别字段，也不得改写大小写或点号。版本变化时以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准。

官方资源正文称存储型/性能型各提供 6 种规格，但当前 schema `AllowedValues` 每系列列出 7 档（含 `S.16xlarge`、`P.16xlarge`）。取值逐字以 `AllowedValues` 为准，不按正文数量删档；版本存疑查官方资源定义或 ROS `GetResourceType`。

实例规格表用于核对容量与 QPS，不是 ROS 合法取值清单：规格表中出现的其他档位名称，先按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)或 ROS `GetResourceType` 核对是否已支持，不要直接抄进 `ClusterType`。

参数级校验是否写入、如何逐字采用官方枚举，见[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)的参数化边界；本页只列产品取值与选型。

## 规格系列与产品形态差异

依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)、[实例规格文档](https://help.aliyun.com/zh/document_detail/2636861.html)与[创建 Cluster](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)：

- **`Serverless` / 免费试用**：ROS 资源文档将 `ClusterType=Serverless` 描述为采用 Serverless 架构的免费试用集群，适用于快速体验；免费试用仅用于测试、体验，请勿用于线上生产。产品规格表另列 **Serverless 型**：不限数据容量、按数据自动扩缩、按实际请求计费，适合低频查询与延迟不敏感场景，官方举例 QPS<2（场景示例而非硬性阈值）。不要把产品侧付费 Serverless 的计费/扩缩语义直接套到 ROS `Serverless` 取值；无论产品侧如何描述，ROS schema 仍要求填写 `ReplicaCount`，不要因此省略该必填属性。
- **存储型 `S.*`**：相较性能型有 5 倍存储容量优势，适合数据规模大、增长快、QPS 相对较低的场景；官方推荐其覆盖大部分场景且性价比最高。
- **性能型 `P.*`**：提供更高 QPS 与更低查询延迟，写入效率最高，适合高并发、大流量、延迟敏感或写入效率要求高的场景。

选型应结合数据规模、QPS、延迟与写入效率等业务指标，不能只看规格名称。

## 规格档位与副本数的联合决策

先定位瓶颈是容量、QPS、查询延迟还是写入效率，再选动作；四类瓶颈对应的手段不同，不能互相替代，可记为「升档买容量、加副本买 QPS 与可用性、换系列买延迟与写入特征」。官方资源正文说明，存储型与性能型同系列内各档位的主要差异是存储容量；[实例规格文档](https://help.aliyun.com/zh/document_detail/2636861.html)明确「副本数的增加和减少不会影响存储容量，仅影响 QPS 和可用性」。各档位的具体存储容量与 QPS 以该规格文档为准，不要凭规格名推断数值阈值。

- **容量不足 → 核对档位与系列**：按官方实例规格表核对当前档位容量能否覆盖数据规模与增长，升到满足容量的档位；存储型有容量优势（见上节），纯容量瓶颈通常优先在存储型内升档。副本之间数据完全相同，加副本不扩存储容量，不能用 `ReplicaCount` 解决容量瓶颈。已升到本系列顶档仍不够时，先按[实例规格文档](https://help.aliyun.com/zh/document_detail/2636861.html)与产品限制确认后续方案，不臆造扩容属性。
- **容量已满足、仅 QPS 不足，且延迟与写入不敏感 → 评估加副本**：可支持的 QPS 随副本数线性提升（官方资源正文），在 1–5 内增加 `ReplicaCount` 是官方给出的 QPS 扩展手段。此时不要默认同系列升档追 QPS：同系列档位的主要差异是存储容量，各档位 QPS 以官方规格表为准。
- **查询延迟或写入效率是硬约束 → 评估性能型 `P.*`**：官方给出的副本收益是 QPS 与可用性，不含降低查询延迟或提升写入效率；这两项硬约束应评估性能型的更低延迟与更高写入效率（见上节形态差异），不要把延迟/写入瓶颈交给加副本。
- **生产高可用**：官方建议对可用性有较高要求的生产环境副本数不小于 2。最终副本数取「满足 QPS 所需副本数」与「可用性下限 2」的较大值，且不超过 5；所需副本数按官方规格表在匹配测试条件下的 QPS 参考与副本线性关系核实，规格表未标明副本基准时不假设单副本阈值。加到上限仍不满足 QPS 时，回到官方规格表评估性能型档位，并确认新档位容量仍覆盖数据规模与增长。
- **多重瓶颈叠加**：容量与 QPS 同时不足，先按规格表把容量选够，再用副本补 QPS；若延迟/写入也是硬约束，直接评估满足容量的性能型档位，再按 QPS 补副本。

以上档位差异、副本语义与高可用建议来自[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)与[实例规格文档](https://help.aliyun.com/zh/document_detail/2636861.html)。免费试用集群仅用于测试，不走上述生产扩容路径。落地提醒：`ClusterType` 与 `ReplicaCount` 均不允许更新，已建集群调整档位或副本数不能按原地改属性预期；按量付费按副本数线性计费，加副本先确认预算与 QPS、可用性收益是否匹配。升配适用性、并行迁移顺序与计费公式见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。

## ReplicaCount 的产品约束

必填 integer，官方 `Range` 为 1–5（含端点）；参数化常用 `Number` 承载，传入值仍须是该范围内的整数。副本语义与升档/换系列的取舍见上文联合决策。

## 免费试用配额与到期删除

依据[创建 Cluster](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)与[实例规格文档](https://help.aliyun.com/zh/document_detail/2636861.html)：

- 免费试用集群采用 Serverless 架构，仅用于测试体验，请勿用于生产。
- 同一账户同一时间段仅能创建一个免费试用集群。
- 创建后 30 个自然日到期会自动释放并删除数据；需要保留数据应在到期前升级或迁移。升配与迁移路径的决策见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。
- Collection 配额：付费集群最多 32 个，免费试用集群最多 2 个。

## 易错边界

- 自造规格名或大小写、点号变体（如 `Standard` 不在枚举内）；把 `Serverless` 当作独立于 `ClusterType` 的字段，或与 `S.*`/`P.*` 当作互斥类别。
- 免费试用用于生产、到期前未处理导致数据删除，或忽视同账户试用数量与 Collection 配额。
- 把产品规格表的付费 Serverless 计费/自动扩缩语义套到 ROS `Serverless`（ROS 文档描述为免费试用），或据此断言免费试用按请求计费。
- 只看规格名称，不结合数据规模、QPS、延迟与写入效率选存储型或性能型。
- 容量已满足却默认同系列升档追 QPS（同系列档位差异主要是存储容量，应优先评估加副本）；或以为加副本能扩存储容量。
- 把查询延迟或写入效率瓶颈交给加副本（官方副本收益是 QPS 与可用性，硬约束应评估性能型）；或生产高可用环境仍用单副本。
- 臆造分片、节点数等属性承载扩容：资源属性只有 `ClusterName`、`ClusterType`、`ReplicaCount`、`IgnoreExisting`，不含分片/节点数字段，扩容只能通过档位与副本数表达。
- `ReplicaCount` 越界、传入非整数（`Number` 参数也可能收到小数，须核对为整数），或因 Serverless 无副本概念而省略该必填属性。
