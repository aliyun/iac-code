# DashVector 集群选型与规格

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。为 `ALIYUN::DashVector::Cluster` 确定 `ClusterType` 规格取值、`ReplicaCount` 副本数，或评估免费试用限制时阅读本页。

## 规格取值：逐字匹配官方枚举

`ClusterType` 为必填 string，取值必须逐字落在官方资源 schema 的 `AllowedValues` 内（当前共 15 项）：

`Serverless`、`S.small`、`S.large`、`S.xlarge`、`S.2xlarge`、`S.4xlarge`、`S.8xlarge`、`S.16xlarge`、`P.small`、`P.large`、`P.xlarge`、`P.2xlarge`、`P.4xlarge`、`P.8xlarge`、`P.16xlarge`。

不得自造规格名、改写大小写或点号；`Serverless` 与 `S.*`、`P.*` 是并列合法取值，不是互斥类别。版本变化时以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准。

上述枚举是资源属性的取值约束，用来核对传入值是否合法，本身不构成「把枚举抄进参数定义」的要求。判断规格参数是否写 `AllowedValues` 只看请求：请求为该参数明确列出允许取值（如限定只允许某几种规格）时，才把该列表写入参数的 `AllowedValues`；请求只要求类型遵循资源定义、未列出取值限制时，参数仅写 `Type`，不复制 schema 的 `AllowedValues`。把 schema 全量枚举抄进未被要求的参数属于新增未请求字段，扩大变更面；参数侧前置校验也不替代资源属性约束。

## 三种形态的场景差异

依据[实例规格文档](https://help.aliyun.com/zh/document_detail/2636861.html)：

- **Serverless**：不限数据容量、按数据自动扩缩、按实际请求计费，适合低频查询与延迟不敏感场景。官方举例 QPS<2，这是场景示例而非硬性阈值。产品说明中 Serverless 无副本概念，但 ROS schema 仍要求填写 `ReplicaCount`，不要因此省略该必填属性。
- **存储型 `S.*`**：相较性能型有 5 倍存储容量优势，适合数据规模大、增长快、QPS 相对较低的场景；官方推荐其覆盖大部分场景且性价比最高。
- **性能型 `P.*`**：提供更高 QPS 与更低查询延迟，写入效率最高，适合高并发、大流量、延迟敏感或写入效率要求高的场景。

选型应结合数据规模、QPS、延迟与写入效率等业务指标，不能只看规格名称。

## ReplicaCount：类型、取值与取舍

- 必填 integer，取值 1–5（含端点，官方 `Range` 约束）。
- 副本之间数据完全相同；副本数越大可支持的 QPS 越高、可用性越好，官方建议高可用生产环境不小于 2。副本数不影响存储容量。
- 参数化时常用 `Number` 参数承载。`Range` 1–5 同样是属性取值约束：仅当请求为该参数明确列出取值限制时才写 `MinValue`/`MaxValue` 或 `AllowedValues`，否则参数仅写 `Type`（判断标准同上文规格参数）。传入值仍须是该范围内的整数，参数侧约束不替代资源属性约束。

## 免费试用配额与到期删除

依据[创建 Cluster](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)与[实例规格文档](https://help.aliyun.com/zh/document_detail/2636861.html)：

- 免费试用集群采用 Serverless 架构，仅用于测试体验，请勿用于生产。
- 同一账户同一时间段仅能创建一个免费试用集群。
- 创建后 30 个自然日到期会自动释放并删除数据；需要保留数据应在到期前升级或迁移。升配与迁移路径的决策见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。
- Collection 配额：付费集群最多 32 个，免费试用集群最多 2 个。

## 易错边界

- 自造规格名或大小写、点号变体（如 `Standard` 不在枚举内）；把 `Serverless` 与 `S.*`/`P.*` 当作互斥类别。
- 免费试用用于生产、到期前未处理导致数据删除，或忽视同账户试用数量与 Collection 配额。
- 只看规格名称，不结合数据规模、QPS、延迟与写入效率选存储型或性能型。
- 请求未列出取值限制时，把 schema 的枚举或范围抄成参数 `AllowedValues`/`MinValue`/`MaxValue`，新增未请求字段。
- `ReplicaCount` 越界、传入非整数（`Number` 参数也可能收到小数，须核对为整数），或因 Serverless 无副本概念而省略该必填属性。

## 官方来源

- [ALIYUN::DashVector::Cluster ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)
- [DashVector 实例类型、规格与副本数](https://help.aliyun.com/zh/document_detail/2636861.html)
- [创建 Cluster 与实例限制](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)
