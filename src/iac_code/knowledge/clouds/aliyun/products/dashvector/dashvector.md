# 向量检索服务 DashVector

DashVector 用于存储向量数据并执行相似检索，适合为 embedding 结果建立索引，支撑语义搜索、推荐与 RAG 知识库等应用。在 ROS 模板中用 `ALIYUN::DashVector::Cluster` 创建集群：该资源可独立声明，官方 schema 未要求强制前置资源，名称、规格与副本数由必填属性确定。Collection、API Key 等运行时对象不属于 ROS 资源范围，请查 DashVector 官方产品文档。属性约束与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准。

## 核心选型：三种场景

形态由必填属性 `ClusterType` 决定，对比依据[实例规格文档](https://help.aliyun.com/zh/document_detail/2636861.html)：

- **Serverless / 免费试用**：按实际请求计费、随数据自动扩缩，适合快速体验、低频查询且延迟不敏感的场景。免费试用仅用于测试，**不得用于生产**。
- **存储型 `S.*`**：数据规模大、增长快、QPS 相对较低的场景，官方推荐其覆盖大部分场景且性价比最高。
- **性能型 `P.*`**：高并发、大流量、延迟敏感或写入效率要求高的场景。

规格取值与大小写规则、QPS 参考示例、试用数量/到期删除/Collection 配额、`ReplicaCount` 类型与取值及选型避坑，见[集群选型与规格](knowledge://clouds/aliyun/products/dashvector/cluster-sizing.md)。

## 新建还是复用

- **新建由当前栈管理**：需要新集群且生命周期由 ROS 栈管理时，在 `Resources` 中声明 `ALIYUN::DashVector::Cluster` 并显式填写必填属性。命名与同账号唯一性、逻辑 ID 与参数命名绑定、属性与结构核对、字段不可更新行为与部署结构见[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)。
- **存量优先复用**：已有集群满足要求且不需要本栈管理生命周期时优先复用，避免同名冲突与重复创建。栈外实例标识与连接地址来源、`IgnoreExisting` 同名校验语义、条件创建与 `Fn::GetAtt`/`Ref` 引用边界见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)。
- **存量集群配置不再满足要求**：已随栈创建的生产集群需要变更规格或副本数（均不允许更新）时，不要直接改属性提交栈更新；升配适用性、并行期换名、先迁数据再切输出引用、验证后才下线的决策清单见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。凡修改既有模板（迁移或普通编辑）都只改本次请求涉及的字段与必要引用，未请求的资源、参数、条件与输出逐项保留；可修改范围、保留清单与换名后的引用处理见[迁移改模板的最小改动与保留规则](knowledge://clouds/aliyun/products/dashvector/migration-template-changes.md)。

通用 ROS 模板语法（常用函数、条件部署、嵌套栈）见 [ROS 模板通用指南](knowledge://clouds/aliyun/products/ros/ros-template.md)；本页与专题只覆盖 DashVector 产品级知识。

## 字段与更新行为的核实顺序

属性约束、枚举与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准；仍不确定时按「官方资源定义 → ROS `GetResourceType`（`ResourceType=ALIYUN::DashVector::Cluster`）→ 涉及栈更新影响时用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览」的顺序核实，仍无法确认就明确说明缺口，不臆造取值或更新行为。官方文档检索或 `GetResourceType` 等 API 元数据临时不可用时，按提示原样重试一次；仍失败就记为临时故障，改用本页与专题已核实的约束并声明未确认缺口，不要据此判定 API 或资源类型不受支持，也不要反复重试；已确认的字段不必重复调 API。已知缺口按主题记录：`IgnoreExisting` 取 `true` 的行为与默认值、资源级 `Ref` 返回值见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)；本资源是否支持替换更新、`Retain` 在替换更新中是否保护旧集群见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。本页与专题给出的枚举、范围与正则是产品级约束；模板如何参数化由实际部署需求决定，不能把这些约束反推为对参数组织方式的额外限制。
