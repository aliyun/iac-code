# 向量检索服务 DashVector

DashVector 用于存储向量数据并执行相似检索，适合为 embedding 结果建立索引并支撑语义搜索、推荐、RAG 知识库等应用。在 ROS 模板中用 `ALIYUN::DashVector::Cluster` 声明集群；本页整理产品用途、核心选型、关键约束与实际操作判断。Collection、API Key 等运行时对象不属于 ROS 资源范围，请查官方产品文档。

## 核心选型与关键约束

- **实例形态**：`ClusterType` 决定集群形态，取 `Serverless`、存储型 `S.*` 或性能型 `P.*`，三者是并列取值。取值须逐字匹配资源 schema（GetResourceType）的 `AllowedValues`，不得自造规格或改大小写、点号；完整 15 项枚举与写入时的核对方法见[集群故障与配置排查](knowledge://clouds/aliyun/products/dashvector/cluster-troubleshooting.md)与[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)。
- **Serverless / 免费试用**：官方 ROS 文档将免费试用 Cluster 描述为采用 Serverless 架构，适合快速体验；实例规格文档另将 `Serverless` 型描述为不限数据容量、按数据自动扩缩、按实际请求计费，适合低频查询（官方举例 QPS<2）和延迟不敏感场景。免费试用仅用于测试，请勿用于生产；同一账户同一时间段仅能创建一个，创建后 30 个自然日到期会自动释放并删除数据，付费 Cluster 最多可创建 32 个 Collection，免费试用 Cluster 最多 2 个。来源见[实例规格](https://help.aliyun.com/zh/document_detail/2636861.html)与[创建 Cluster](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)。
- **存储型 `S.*`**：相较性能型有 5 倍存储容量优势，适合数据规模大、增长快、QPS 相对较低的场景；官方推荐其覆盖大部分场景且性价比最高。
- **性能型 `P.*`**：提供更高 QPS 与更低查询延迟，写入效率最高，适合高并发、大流量、延迟敏感或写入效率要求高的场景。
- **副本数**：`ReplicaCount` 为必填 integer，取值 1–5。副本之间数据完全相同，副本数越大可支持的 QPS 越高且可用性越好，官方建议高可用生产环境选择不小于 2；副本数不影响存储容量。`Serverless` 实例在产品说明中无副本概念，但 ROS schema 仍要求填写 `ReplicaCount`，不要因此省略属性。
- **集群名称**：`ClusterName` 必填，须由大小写字母、数字、下划线 `_` 或中划线 `-` 组成，长度 3–32 位；同一账户中不允许两个相同 Cluster 名称同时存在。不要把 `ClusterName` 与运行时 Collection 名称混淆。
- **更新行为**：官方 ROS 资源文档将 `ClusterName`、`ClusterType`、`ReplicaCount`、`IgnoreExisting` 均标记为“允许更新：否”。变更规格或副本数（含免费试用转付费）时，不要假设 ROS 会原地完成变更，需新建集群并重新导入数据或调整部署方案；到期前产品侧升配与到期后重建的判别见[集群故障与配置排查](knowledge://clouds/aliyun/products/dashvector/cluster-troubleshooting.md)。
- **资源依赖**：官方 schema 未声明 `ALIYUN::DashVector::Cluster` 必须依赖其他 ROS 资源，可独立声明；不要凭 DashVector OpenAPI/SDK 参数名补写 `VpcId`、`VSwitchId`、计费或网络类属性。

## 操作判断

- **何时随栈创建**：应用需要新的向量检索集群，且集群生命周期由 ROS 栈管理，或名称、规格、副本数需要由模板参数统一管理时，在 `Resources` 中声明 `ALIYUN::DashVector::Cluster`，并显式填写 `ClusterName`、`ClusterType`、`ReplicaCount` 三个必填属性。
- **何时复用已有集群**：已有集群的名称、`ClusterType` 与 `ReplicaCount` 已满足要求，且不需要本栈管理其生命周期时，优先复用，避免重复创建造成同名冲突或资源浪费。复用时不臆造本栈资源引用，`InstanceId`、`Endpoint` 等取值由既有栈输出、调用方或外部记录提供。
- **处理同名集群**：`IgnoreExisting` 为可选 boolean。官方摘录说明取 `False` 时 ROS 执行唯一性检查，集群已存在则报错；`True` 的完整语义与默认值未在当前证据中给出，使用前先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)。不要把该属性理解为导入、查询或修改既有集群的通用机制。
- **故障与配置排查**：突发连接失败、原有数据消失或新建免费试用失败时，先查实例存续与生命周期、账号级免费试用限制，再查连接配置或名称冲突；调整连接参数或改名重试不能绕过到期释放与配额限制。按序判别路径、每步结论与下一步动作，以及栈创建/更新失败时的属性绑定、参数类型与返回属性核对，见[集群故障与配置排查](knowledge://clouds/aliyun/products/dashvector/cluster-troubleshooting.md)。
- **条件创建**：是否创建由通用 ROS 条件控制，不是 DashVector 产品级限制；条件、函数与嵌套栈语法参考[ROS 条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- **引用结果**：`Fn::GetAtt` 可取的官方输出属性为 `ClusterName`、`Endpoint`、`InstanceId`；实例标识用 `InstanceId`，访问地址用 `Endpoint`，名称用 `ClusterName`；官方返回值描述中的“实例 ID”即 `InstanceId`，不要按中文语义写成 `ClusterId`、`Id`。下游需要实例 ID 时只能引用创建资源的 `InstanceId` 返回属性，不能用集群名称或输入参数代替。`Status` 等不在官方输出列表中的属性不要使用。资源级 `Ref` 返回值语义未在当前证据中确认，需要引用集群时优先使用 `Fn::GetAtt`。

## 容易踩什么坑

- 自造规格名或修改 `ClusterType` 大小写、点号；`Serverless` 与 `S.*`、`P.*` 是并列取值，不是互斥类别。
- 免费试用用于生产、到期前未转向付费规格，忽视同账号免费试用数量与 Collection 数限制，或把到期自动释放、配额限制误判为连接配置与名称问题。
- 只看规格名称不看业务指标；应结合数据规模、QPS、延迟与写入效率选择存储型或性能型。
- `ClusterName` 含中文或非法符号、长度越界，或与同账户已有集群重名。
- `ReplicaCount` 越界、传入非整数，或因 `Serverless` 无副本概念而省略该必填属性。
- 使用非官方输出属性，或把参数、伪参数当作 `Fn::GetAtt` 的资源目标。
- 凭 OpenAPI/SDK 字段名推断 ROS 属性、嵌套对象或列表结构；未确认字段先查官方资源定义。

## 官方来源

- [ALIYUN::DashVector::Cluster ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)
- [DashVector 实例类型、规格与副本数](https://help.aliyun.com/zh/document_detail/2636861.html)
- [创建 Cluster 与实例限制](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)
