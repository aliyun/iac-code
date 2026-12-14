# DashVector 集群故障与配置排查

本页处理 `ALIYUN::DashVector::Cluster` 集群的突发故障与创建失败，给出按序判别路径：查什么、结论与下一步。产品用途、规格选型与属性约束见主入口[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。

## 何时采用

- 应用原本正常的向量检索突然连接失败，或查不到原有数据。
- 模板或控制台新建免费试用（`Serverless` 架构）集群失败，需判断改名重试是否有效。
- 栈创建或更新在集群属性上报错，需核对绑定、参数类型与下游引用。

判别顺序固定：实例存续与生命周期 → 账号配额 → 连接配置与模板绑定。实例已到期释放或免费试用配额已被占用时，调整 Endpoint、API Key、SDK 参数或集群名称都不会奏效。

## 症状一：原本正常的检索突然连接失败或查不到数据

按序检查，每步得出结论再进入下一步，不要先改连接参数：

1. **确认集群是否仍存在**：用既有栈输出或部署记录中的 `InstanceId` 在 DashVector 控制台集群列表核对实例是否还在；ROS 创建的集群同时查栈状态与资源事件。栈显示创建完成不代表实例此刻仍在服务侧存在。
   - 实例已不存在 → 进入第 2 步判别生命周期，结论不是网络或凭据故障。
   - 实例仍存在 → 生命周期解释不成立，跳到第 4 步排查连接与数据。
2. **确认是否为免费试用及创建时间**：核对实例形态与创建时间。官方口径：免费试用 Cluster 采用 Serverless 架构、仅用于快速体验，创建后 30 个自然日到期自动释放并删除数据（见[创建 Cluster 与实例限制](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)、[实例规格](https://help.aliyun.com/zh/document_detail/2636861.html)）。
   - 是免费试用且创建时间距今已满 30 个自然日 → 判定为到期自动释放，数据已随实例删除。这不是网络、API Key 或 SDK 配置问题，停止调整连接参数，进入第 3 步。
   - 付费实例消失，或免费试用未满 30 天 → 不适用到期口径，回查栈删除、资源替换或手动释放的操作记录后再定位。
3. **处置：重建集群并重新导入向量**：数据无法靠修改连接配置找回。生产改用付费规格（存储型 `S.*` 或性能型 `P.*`，选型见主入口），高可用场景副本数不小于 2。`ClusterName`、`ClusterType`、`ReplicaCount` 均不允许更新，在 ROS 内免费试用转付费不能原地改属性，需新建集群（见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)）。
   - 重建得到的是新实例：连接配置与下游引用改用新集群的 `Endpoint`、`InstanceId`（ROS 中经 `Fn::GetAtt` 获取），不要沿用旧实例取值，否则表现为“重建后仍连不上”；Collection 等运行时对象也需重建并重新写入数据。
4. **实例仍存在时的后续排查**：核对应用所用 `Endpoint` 与 API Key 是否对应当前集群、网络是否可达；实例在而查不到数据时，核对目标 Collection 是否存在、数据是否写入成功，注意免费试用 Cluster 的 Collection 数量上限（见主入口）。Collection、API Key 属运行时对象，不在 ROS 资源范围，按官方产品文档排查。

集群仍存在且接近 30 个自然日时提前处置：官方允许到期前将免费试用 Cluster 升配为付费以保留数据（见[创建 Cluster 与实例限制](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)）；升配在产品侧完成，ROS 中这些属性仍不可更新，栈内声明不变。不能升配时按第 3 步新建付费集群迁移数据；到期释放后数据不可恢复，只能重建重导（见[实例规格](https://help.aliyun.com/zh/document_detail/2636861.html)）。

## 症状二：新建免费试用集群失败

1. **先核对同账号免费试用数量限制**：官方限制同一账户同一时间段仅能创建一个免费试用实例（见[创建 Cluster 与实例限制](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)）。在控制台确认账号下是否已有免费试用实例，含其他栈或手工创建的。
   - 已有 → 失败原因是数量限制而非名称：**改名不能绕过该限制**，限制按账号计数。下一步三选一：复用现有免费试用实例完成测试；等其到期或主动释放后再申请（官方允许到期或主动释放后再创建一个；到期会删除其数据，先评估影响）；改用付费规格 `S.*`/`P.*` 新建集群。
2. **账号下没有免费试用实例时，再核对名称冲突**：`ClusterName` 的字符、长度与同账号唯一性规则见主入口，该唯一性适用于所有集群，不只免费试用。同名冲突可改名解决，与第 1 步的配额限制是两种失败，处置不同。`IgnoreExisting` 取 `False` 时 ROS 执行唯一性检查、集群已存在则报错，这属于同名冲突而非配额限制；`True` 的完整语义与默认值先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)。
3. **仍失败则按下节核对模板配置**：逐项确认三个必填属性的取值、类型与绑定，不要继续换名重试。

## 栈创建或更新失败的配置核对

核对顺序：调用方明确指定的绑定与字段 → 资源 schema 属性原名、类型与约束 → 官方返回属性；页面不可达时按本页事实与 GetResourceType 核对，不凭 OpenAPI/SDK 字段名补写取值。

- **逻辑 ID 与属性绑定**：资源逻辑 ID 用调用方明确给出的名称，不要改写成资源类型名 `Cluster` 或自造。逐属性核对 `Ref` 指向调用方为该属性准备的参数，不误用另一参数或资源的输入。`ClusterName` 绑定名称类 `String` 参数，`ClusterType`、`ReplicaCount` 各自绑定规格与副本数参数。控制是否创建的开关参数经资源 `Condition` 生效，不要当作业务属性传入——误绑未必报语法错，却会把开关取值写成实例名，造成非预期命名或同名冲突。属性原名逐字为 `ClusterName`、`ClusterType`、`ReplicaCount`；按“逻辑 ID 拼接属性原名”派生参数名时，前两个原名自带 `Cluster` 前缀，仍按原名逐字使用，不要缩写成 `Name`、`Type` 或自行去重。回读时把参数名、属性 `Ref` 与 `Fn::GetAtt` 第一个操作数一起核对，须同指模板中实际声明的集群资源（调用方指定的逻辑 ID）。
- **需求用语到属性的对应**：中文描述先按官方定义映射再落属性——“实例名称”→`ClusterName`，“实例规格/免费试用”→`ClusterType`（免费试用逐字写 `Serverless`），“副本数”→`ReplicaCount`；输出侧“Instance 的 ID / 实例 ID”→`Fn::GetAtt` 的 `InstanceId`，其余输出对应见主入口“引用结果”（见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)）。
- **参数类型**：与 schema 对齐，`ClusterName`、`ClusterType` 用 `String`，`ReplicaCount` 用 `Number` 且取 1–5 的整数值。
- **参数字段与取值限制**：先分清约束在哪一侧。资源 schema 侧：`ClusterName` 须匹配 `^[-a-zA-Z0-9_]{3,32}$`（模式与长度校验，不是枚举）；`ClusterType` 是规格枚举，完整 15 项为 `Serverless`、`S.small`、`S.large`、`S.xlarge`、`S.2xlarge`、`S.4xlarge`、`S.8xlarge`、`S.16xlarge`、`P.small`、`P.large`、`P.xlarge`、`P.2xlarge`、`P.4xlarge`、`P.8xlarge`、`P.16xlarge`；`ReplicaCount` 是 Min 1 / Max 5 的范围而非枚举（见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)）。以上是取值合法边界，不是参数字段清单。**触发条件判别**：“对指定取值限制的参数用 AllowedValues”这类条件式通用约定，本身不构成对任何参数的明确要求；只有调用方点名具体参数并给出取值列表，或点名要求 `AllowedValues`、`NoEcho`、`AssociationProperty` 等字段时才写入，且只用其列出的取值，整数枚举写数字不写字符串。把 schema 枚举或范围搬进参数、把 1–5 范围改写成枚举，都属添加未要求字段——JSON 语法合法但违反调用方最小字段约束。明确要求覆盖全部规格时逐字使用上方 15 项枚举，不凭常见示例缩小白名单、不改大小写或点号。未覆盖的事实查官方资源定义，不猜取值，不删减已明确要求的限制。
- **下游引用**：创建类资源 `ALIYUN::DashVector::Cluster` 的 `Fn::GetAtt` 只支持官方输出 `ClusterName`、`Endpoint`、`InstanceId`。只读查询类接口另有返回字段，以对应官方定义为准，不要把查询字段或自造属性当作创建资源的输出。
- **更新失败**：栈更新在名称、规格或副本数上报错时按主入口“更新行为”处理——这些属性不允许更新，正确路径是新建集群并迁移数据，不是重试原地更新；到期前的产品侧升配见症状一。

## 症状到检查项速查

| 症状 | 先查什么 | 结论 | 下一步 |
| --- | --- | --- | --- |
| 原本正常的检索突然连不上 | 控制台集群是否仍存在 | 实例已释放 | 查是否免费试用及创建时间，再决定重建 |
| 原有数据消失，实例已不在集群列表 | 是否免费试用且创建满 30 个自然日 | 到期释放并删除数据 | 重建集群、重新导入向量，生产改付费规格 |
| 实例仍在却查不到数据 | Endpoint/API Key 指向、Collection 存在与写入 | 运行时对象或配置问题 | 修正客户端配置或 Collection，不改集群规格 |
| 新建免费试用失败，账号已有免费实例 | 账号级免费试用数量限制 | 同一时间段仅一个 | 复用、等释放后再申请或改付费；改名无效 |
| 新建失败，账号无免费实例但名称重复 | 同账号同名冲突与名称规则 | 名称约束 | 换成合法且不重名的名称后重试 |
| 复核提示参数名或输出属性不符 | 属性原名、返回属性与逻辑 ID 是否为调用方指定 | 自造或缩写属性名、逻辑 ID 被改写，或引用目标与声明不一致 | 按官方原名与调用方指定逻辑 ID 逐字改正，回读绑定与引用 |
| 模板复核提示输入参数不符 | 调用方是否为该参数列出取值或点名要求字段；通用约定是否被当成明确要求 | schema 枚举/范围被写成参数 AllowedValues，或多了未要求字段 | 未获具体指定时参数只写 Type 与命名；明确要求的字段逐项保留 |

## 容易踩什么坑

- 把试用到期自动释放误判为网络、API Key 或 SDK 故障，反复调整连接参数。
- 同账号已有免费试用实例时，靠改名反复重试创建。
- 混淆“同名唯一性冲突”与“免费试用数量限制”两种创建失败。
- 期望在 ROS 中原地把 `ClusterType` 从免费试用改为付费规格。
- 重建集群后，下游仍引用旧实例的 `Endpoint`、`InstanceId`。
- 用免费试用承载生产数据，到期前未规划付费规格与数据重导。
- 把中文需求直译成 `ClusterId`、`Id`、`Name` 等不存在的属性，或擅自缩写自带 `Cluster` 前缀的属性原名。
- 把条件式通用约定当作对每个参数的明确要求，把 schema 枚举或范围抄进参数。

## 官方来源

- [ALIYUN::DashVector::Cluster ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)：属性约束、命名规则、副本范围、Serverless 架构、输出与更新限制。
- [创建 Cluster 与实例限制](https://www.alibabacloud.com/help/zh/vrs/latest/creating-a-cluster)：免费试用数量、30 个自然日到期释放、释放后再申请、升配与 Collection 上限。
- [DashVector 实例类型、规格与副本数](https://help.aliyun.com/zh/document_detail/2636861.html)：规格选型、副本建议与到期数据不可恢复。
