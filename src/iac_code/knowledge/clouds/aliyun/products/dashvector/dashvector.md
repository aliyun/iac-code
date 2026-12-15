# 向量检索服务 DashVector

DashVector 为 embedding 向量建索引并做相似检索，用于语义搜索、推荐与 RAG。`ALIYUN::DashVector::Cluster` 是创建类 ROS 资源，由栈新建并管理集群生命周期，不是只读查询或导入既有集群；Collection、API Key 属运行时对象。

## 选型与硬约束

- `ClusterType`（必填 String）：ROS 取值 `Serverless` 对应免费试用，仅体验勿生产；`S.*` 存储型大容量低 QPS；`P.*` 性能型高并发低延迟、写入密集。取值逐字匹配 `AllowedValues`，容量/QPS 见[实例规格](https://help.aliyun.com/zh/document_detail/2636861.html)。
- `ReplicaCount`（必填 integer，1–5）：高可用生产建议 ≥2；副本数据相同，QPS 线性增加、不增容量。`Serverless` 产品侧无副本概念，ROS 仍必填。
- `ClusterName`（必填 String）：字母/数字/`_`/`-`，3–32 位；同账号不允许同名集群同时存在，勿与 Collection 名混淆。
- `IgnoreExisting`（可选 boolean）：`true` 忽略现有集群，`false` 做唯一性检查、同名已存在即报错；默认值未明示，完整语义查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)。
- 不可更新与免费试用：`ClusterName`/`ClusterType`/`ReplicaCount`/`IgnoreExisting` 均不可更新；栈内变更需新建/替换，已释放或新建集群须重导数据并切新 `Endpoint`/`InstanceId`，沿用旧标识会连不上或查不到数据。免费试用同账号同期仅一个，满 30 自然日自动释放并删全部数据、不可恢复；到期或主动释放后才能再申请；到期前产品侧升配付费或迁入付费集群才能保留。Collection 上限付费 32、试用 2（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)、[创建 Cluster](https://help.aliyun.com/zh/document_detail/2631966.html)）。
- 依赖：schema 未声明必须依赖其他 ROS 资源，可独立声明；不凭 OpenAPI/SDK 补写 `VpcId`/`VSwitchId`/计费网络属性。

## 故障分诊：先条件，后连接

顺序：实例存续与试用期限 → 同账号试用占用 → 连接与数据核对。命中到期释放或试用占用时，停止改 `Endpoint`、API Key、SDK 参数或改名重试。

- 检索突然失败/数据消失：用既有 `InstanceId` 查控制台与栈事件（栈完成≠实例仍在）。试用已满 30 自然日且实例不在，优先按到期释放删数据处理，非网络/凭据故障；停改连接，重建导数并切新标识。付费或未满期消失查栈删除/替换/手动释放记录。
- 新建免费试用失败：账号已有试用（含其他栈/手工）＝账号级限制，改名无效；复用、等到期或释放（删数据）后申请，或改付费。无占用→同名冲突，非配额；换合法不重名，再核绑定。
- 实例仍在但查不到数据：生命周期不成立，转运行时；核 `Endpoint`/API Key 指向、网络、Collection 存在与写入（上限见上），修客户端/Collection，不改名称/规格。

逐步查记录、升配/迁移或运行时细查读[集群故障排查与生命周期处置](knowledge://clouds/aliyun/products/dashvector/cluster-troubleshooting.md)。

## 创建与输出核对

- 随栈创建还是复用：需栈管理生命周期时声明本资源并填三个必填属性；已有集群够用且不需栈管理时复用，连接标识取既有输出/记录，不臆造本栈引用。
- 类型与属性：`Type` 逐字 `ALIYUN::DashVector::Cluster`（双冒号 `::`）；属性原名 `ClusterName`/`ClusterType`/`ReplicaCount`，对应参数类型 `String`/`String`/`Number`；免费试用逐字 `Serverless`。
- 绑定与条件：名称、规格、副本分别引用各自参数，不误用其他资源或条件开关输入；若资源按条件创建，相关输出使用一致 `Condition`，避免资源不存在时引用失败（[ROS 条件](https://help.aliyun.com/zh/ros/user-guide/conditions)）。
- 返回属性：`Fn::GetAtt` 仅 `ClusterName`/`Endpoint`/`InstanceId`；实例 ID 用 `InstanceId`、地址用 `Endpoint`，勿写 `ClusterId`/`Id`/`Status`，勿用输入/伪参数代替返回值。资源级 `Ref` 语义未确认，优先 `Fn::GetAtt`。

完整枚举、schema 边界、绑定/输出争议或更新失败读[集群规格与模板核对](knowledge://clouds/aliyun/products/dashvector/cluster-template-checks.md)。
