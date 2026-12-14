# 迁移改模板的最小改动与保留规则

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。在既有模板上做修改时阅读本页：已随栈创建的 `ALIYUN::DashVector::Cluster` 要换名、换规格或改副本数，或请求要求把某属性改用调用方提供的输入、把资源与输出改绑到已有条件、把未解析的资源类型补成真实类型。规则适用于对既有模板的任何修改，不限于迁移。迁移决策与下线顺序见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)；命名与必填属性见[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)；规格与副本数取舍见[集群选型与规格](knowledge://clouds/aliyun/products/dashvector/cluster-sizing.md)；输出与引用边界见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)。

核心判断：修改既有模板不是重写模板。只改本次请求涉及的字段与必要引用，未请求的资源、参数、条件、输出与既有配置逐项保持原样；改完以原始模板为基线逐项核对差异，对应不上本次请求的差异都视为误改，交付前还原。

## 先分清两类修改

- **在既有声明上按请求改**：不新增资源、不新增参数、不改逻辑 ID，允许的差异只有请求点名的那几处——把未解析/占位的 `Type` 填成请求指定的真实 ROS 类型、把某属性改绑到调用方已声明的参数、把资源与其输出的 `Condition` 改成请求指定的既有条件。补类型时，由栈新建并管理生命周期的集群用创建型 `ALIYUN::DashVector::Cluster`，只改 `Type` 一处，`Properties`、条件与输出表达式不动；不要换成只读查询型资源或改用产品查询接口取数（官方证据只覆盖创建型资源，见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)）。
- **迁移新增集群**：换名、换规格或改副本数时用新增资源承载新集群，旧声明原样保留。两类的保留清单与核对方式相同。

## 允许变更的范围

以原始模板为基线，允许出现的差异仅限于：

- **按请求改绑输入**：只把该属性的绑定（如 `Ref`）指向请求指定的参数；该参数已在 `Parameters` 中声明时直接引用，不新增同义参数、不改它的 `Type` 与取值约束。原参数定义保留，即使不再被引用也不删除。规格、副本数等其余属性继续引用各自原参数，不要顺手改指到新输入。
- **按请求改条件绑定**：资源与其输出的 `Condition` 只改成请求指定的、`Conditions` 中已声明的条件名（两者通常绑定同一条件，按请求同步改这两处）；不新造同义条件，不改条件表达式与操作数顺序，也不新增条件（除非请求要求）。
- **新增承载新集群的资源（迁移）**：用独立逻辑 ID 新增 `ALIYUN::DashVector::Cluster`，显式填写三个必填属性 `ClusterName`、`ClusterType`、`ReplicaCount`（官方均标注不允许更新）。并行期新集群名称必须与旧集群不同名（同账户不允许两个同名集群并存）。`IgnoreExisting` 可选且不允许更新，只在请求明确要求时写入，不能用它接管旧集群（语义见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)）。
- **新集群的输入是新增，不是改写（迁移）**：为新增集群新增参数，调用方明确指定的绑定按指定处理，未明确绑定时沿用原模板既有命名约定（如「逻辑 ID+属性原名」，见[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)），类型遵循资源定义（副本数为整数，用 `Number` 承载）；新增参数只写请求要求的字段，未请求的取值约束与元数据不加。新集群不得与旧集群共用名称参数或复用旧名称现值；规格、副本数也建议用独立新增参数承载——复用旧参数会让后续改值同时触发新旧两个集群的不可更新字段变更。不要为给新集群供值而改旧参数的 `Default`、取值或约束：旧资源仍引用旧参数，改值等于对旧集群的不可更新字段提出更新请求。
- **旧资源声明保持原样**：旧集群的 `Type`、`Properties`、`Condition`、`DeletionPolicy`、`Metadata` 及参数绑定在数据迁移与验证完成前不动，旧集群仍由原声明管理。不要在旧逻辑 ID 上改名称、规格或副本数，不要重命名既有逻辑 ID，也不要把旧声明改写成新集群；旧声明保留到验证后再按迁移专题第 5 步处理。
- **按请求切换指向旧集群的输出取值引用**：请求要求下游改用新集群时，交付的模板就应包含这些切换；未要求切换的输出保持指向旧集群，分类见下文。「先迁数据再切引用」是生产执行顺序（迁移专题第 3–4 步），约束何时执行更新，不是交付模板的内容限制。

属性约束、命名规则与输出定义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准。

## 必须逐项保留的既有配置

未请求即不动，逐项核对：

- 其他资源（含非 DashVector 资源）的 `Type`、`Properties`、`Condition`、`DependsOn`、`DeletionPolicy`、`Metadata`：不重命名逻辑 ID、不增删资源、不重写其属性。
- `Parameters` 中未请求的参数定义与元数据：名称、`Type`、`Default`、`AllowedValues`/`AllowedPattern`/`MinValue`/`MaxValue` 等取值约束，以及 `AssociationProperty`/`AssociationPropertyMetadata` 等元数据逐项保留。参数是模板对外接口的一部分，即使不再被任何资源引用也保留声明，删除会破坏调用方既有传参。参数侧前置校验不是本资源的产品级必填项，也不替代资源属性约束；不要为「补齐规范」给未请求参数新增或改写元数据，是否补充按调用方明确要求处理。
- `Conditions` 中未请求的条件定义，包括不再被引用的条件（如与启用条件互斥的另一个条件）也保留。
- `Outputs` 中未请求输出的逻辑 ID、`Value` 表达式与 `Condition`：不换名、不改表达式结构、不增删输出，也不改其条件。
- `ROSTemplateFormatVersion`、`Description`、`Mappings` 等顶层块，以及未请求字段的取值与写法。

## 换名后哪些引用要切、哪些必须不动

- **需要切换（请求要求下游改用新集群时，执行时序为数据验证通过后）**：取旧集群连接信息的 `Fn::GetAtt`，即第一个元素指向旧资源逻辑 ID 的 `Endpoint`（访问地址）、`InstanceId`（实例标识）、`ClusterName`（名称），只把第一个元素改为新资源逻辑 ID，如 `{"Fn::GetAtt": ["<旧集群逻辑ID>", "Endpoint"]}` 改为 `{"Fn::GetAtt": ["<新集群逻辑ID>", "Endpoint"]}`（`<...>` 为占位符）；下游消费这些输出的引用随输出一起切换，跨栈场景改指新栈输出。属性名仍限官方输出这三项，不得改用 `Status` 等未支持属性，也不要把产品查询接口的返回字段当作 ROS 输出（查询型资源是否存在未确认，见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)）。
- **必须不动**：指向参数与伪参数的 `Ref`（名称输入、规格、副本数等）、`Conditions` 的表达式与操作数、与旧集群无关的输出表达式、其他资源对参数或输出的引用、旧集群自身在保留期内的绑定；输出的逻辑 ID 与 `Condition` 不因换名而改。
- **禁止全局名称字符串替换**：换名只改新集群资源的 `ClusterName` 取值及指向新集群的名称输出，全局替换会误改参数名、逻辑 ID、输出名或其他资源中的同名引用。
- **逐资源核对绑定来源**：调用方明确指定的输入用指定绑定，其余属性沿用原参数命名与引用，检查是否误用了另一资源或另一参数的输入。
- **时序与收尾**：并行期不提前切换实际流量；交付模板按请求写入必要切换，既不以执行时序为由遗漏，也不超出请求范围提前切换其他引用。移除旧资源前确认没有残留指向旧逻辑 ID 的 `Fn::GetAtt`，避免悬空引用；旧集群下线与 `DeletionPolicy: Retain` 的保护顺序见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。

## 对照原始模板逐项核对差异

1. 按本次请求列出预期变更清单：既有声明上改的类型、输入绑定或条件绑定；迁移场景还包括新增资源及其三个必填属性、承载新集群输入的新增参数、请求要求切换的输出取值引用。
2. 以原始模板为基线，按 `Parameters`、`Resources`、`Conditions`、`Outputs` 及其他顶层键逐键比对结构与取值；优先用程序化方式（如 Python json 把两份模板展开为键路径与取值后逐路径比对），不靠目测。差异路径集合应与预期清单完全一致，多一项或少一项都回到请求确认，对应不上的差异一律还原。
3. 未请求的资源、参数、条件与输出必须在结构与取值上完全相同：名称、类型、值、表达式、条件与元数据一致，包括不再被引用的参数与条件定义。
4. 核对每个属性绑定的来源，以及每个 `Fn::GetAtt` 的目标逻辑 ID 与属性名（仅官方输出三项）；资源与输出引用的条件名须在 `Conditions` 中存在，且为请求指定的既有条件。
5. 属性取值按产品约束复核：`ClusterName` 命名规则与同账户唯一性、`ClusterType` 官方枚举、`ReplicaCount` 为 1–5 的整数（取值见[集群选型与规格](knowledge://clouds/aliyun/products/dashvector/cluster-sizing.md)）；执行前用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览是否会删除或替换资源，确认实际变更与差异清单一致再执行。

## 易错边界

- 重写整份模板、顺手改动未请求字段、删除不再被引用的原参数或条件定义、把未请求输出的 `Condition` 一并改掉。
- 名称输入与规格、副本数来源互相错指，或误用另一资源的输入；为改绑新增同义参数、改写已有参数定义；全局替换名称字符串，误改参数名、逻辑 ID、输出名或其他资源的同名引用。
- 为换名重命名既有逻辑 ID，或直接在旧声明上改规格、副本数并期望原地变配；新集群复用旧名称参数或改旧参数 `Default`，造成同名冲突或对旧集群不可更新字段的更新请求。
- 数据未验证就切换下游引用；换名后遗漏仍指向旧集群的输出取值引用，或切换时改用官方不支持的输出属性。
- 新造条件替代既有条件，或改动未请求的条件绑定；把「先迁数据再切引用」的执行顺序误当交付物限制而漏掉请求要求的切换，或把未请求切换的输出一并改指新集群。
- 目测比对两份模板，漏掉未请求字段被顺手改动的差异。

## 官方来源

- [ALIYUN::DashVector::Cluster ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)
- [资源（Resources）：DeletionPolicy](https://help.aliyun.com/zh/ros/user-guide/resources)
- [使用更改集预览更新影响](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)
